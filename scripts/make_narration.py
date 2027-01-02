"""Japanese narration generator for the Shinjuku Shorts project.

Engines:
  edge  : Microsoft Edge online neural TTS (default; free, requires internet)
  voicevox : local VOICEVOX engine (http://127.0.0.1:50021), if installed separately
  sapi  : Windows built-in Japanese voice (offline fallback, via PowerShell)

Pieces are generated separately for sentence-level subtitle sync.
Outputs: audio/pieces/* and audio/timings_raw.json
"""
import argparse, asyncio, json, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'audio', 'pieces')

# Tokyo Station red-brick building ("twice-born station"): present -> 1914
# opening by Tatsuno Kingo -> 1945 air raid burns the 3rd floor and domes ->
# 1964 Tokaido Shinkansen opens, Marunouchi grows into high-rises -> 2007-2012
# restoration (fukugen) -> present, the gateway of Tokyo.
# Cut boundaries (s): 0-5.2 / 5.2-13.2 / 13.2-20.2 / 20.2-27.2 / 27.2-34.8 / 34.8-40.0
CUTS = [
    ('cut1', 0.0, 5.2, [
        ('c1a', 'この赤レンガの駅舎。', 80),
        ('c1b', '実は、二度生まれた姿です。', 82),
    ], 0.14, 0.12),
    ('cut2', 5.2, 13.2, [
        ('c2a', '1914年、東京駅が開業。', 78),
        ('c2b', '設計は辰野金吾。', 84),
        ('c2c', '鉄骨レンガの3階建てに、南北のドーム。', 86),
    ], 0.12, 0.14),
    ('cut3', 13.2, 20.2, [
        ('c3a', '1945年5月、空襲で', 84),
        ('c3b', '3階とドームが焼け落ち、', 86),
        ('c3c', '2階建てで復旧しました。', 84),
    ], 0.10, 0.14),
    ('cut4', 20.2, 27.2, [
        ('c4a', '1964年、東海道新幹線が開業。', 82),
        ('c4b', '東京駅は、その起点に。', 84),
        ('c4c', '丸の内は高層ビル街へ。', 84),
    ], 0.22, 0.16),
    ('cut5', 27.2, 34.8, [
        ('c5a', '2007年、復原工事が始まり、', 82),
        ('c5b', '2012年、赤レンガとドームが', 84),
        ('c5c', 'よみがえりました。', 78),
    ], 0.22, 0.26),
    ('cut6', 34.8, 40.0, [
        ('c6a', '二度生まれた赤レンガの駅舎は、', 88),
        ('c6b', '今も東京の玄関口です。', 86),
    ], 0.12, 0.14),
]

async def edge_one(text, voice, rate, out):
    import edge_tts
    kw = {'voice': voice}
    if rate:
        kw['rate'] = f'{rate:+d}%'
    last = None
    for k in range(4):
        try:
            await edge_tts.Communicate(text, **kw).save(out)
            if os.path.getsize(out) > 1000:
                return
        except Exception as e:
            last = e
            await asyncio.sleep(1.5 * (k + 1))
    raise RuntimeError(f'edge-tts failed: {last}')

def duration(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', path],
                       capture_output=True, text=True)
    return float(r.stdout.strip())

def sapi_one(text, out_wav):
    txt = out_wav + '.txt'
    open(txt, 'w', encoding='utf-8').write(text)
    ps = r'''
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoice('Microsoft Haruka Desktop')
$s.Rate = 2
$text = Get-Content -Encoding UTF8 -Raw -LiteralPath '%s'
$s.SetOutputToWaveFile('%s')
$s.Speak($text)
$s.Dispose()
''' % (txt.replace("'", "''"), out_wav.replace("'", "''"))
    subprocess.run(['powershell.exe', '-NoProfile', '-Command', ps], check=True)

def voicevox_one(text, out_wav, url, speaker, rate):
    import requests
    q = requests.post(url + '/audio_query', params={'text': text, 'speaker': speaker}, timeout=60).json()
    q['speedScale'] = 1.0 + max(-50, min(100, rate)) / 100.0
    r = requests.post(url + '/synthesis', params={'speaker': speaker}, json=q, timeout=120)
    r.raise_for_status()
    open(out_wav, 'wb').write(r.content)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--engine', choices=['edge', 'voicevox', 'sapi'], default='edge')
    ap.add_argument('--voice', choices=['nanami', 'keita'], default='nanami')
    ap.add_argument('--voicevox-url', default='http://127.0.0.1:50021')
    ap.add_argument('--voicevox-speaker', type=int, default=3)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    result = []
    for cid, s, e, pieces, gap, lead in CUTS:
        cut = {'id': cid, 'start': s, 'end': e, 'gap': gap, 'lead': lead, 'pieces': []}
        for pid, text, rate in pieces:
            base = os.path.join(OUT, pid)
            if a.engine == 'edge':
                path = base + '.mp3'
                voice = 'ja-JP-NanamiNeural' if a.voice == 'nanami' else 'ja-JP-KeitaNeural'
                asyncio.run(edge_one(text, voice, rate, path))
            elif a.engine == 'voicevox':
                path = base + '.wav'
                voicevox_one(text, path, a.voicevox_url, a.voicevox_speaker, rate)
            else:
                path = base + '.wav'
                sapi_one(text, path)
            dur = duration(path)
            cut['pieces'].append({'id': pid, 'text': text, 'file': os.path.relpath(path, ROOT).replace('\\', '/'),
                                  'duration': round(dur, 3), 'rate': rate})
            print(f'{pid}: {dur:.2f}s  rate={rate:+d}%  {text}')
        total = sum(p['duration'] for p in cut['pieces']) + gap * (len(cut['pieces']) - 1)
        print(f'  {cid}: raw pieces total {total:.2f}s  slot {e - s:.1f}s  lead {lead}s  -> available {e - s - lead - 0.18:.2f}s')
        result.append(cut)
    json.dump({'engine': a.engine, 'voice': a.voice, 'cuts': result}, open(os.path.join(ROOT, 'audio', 'timings_raw.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print('saved audio/timings_raw.json')

if __name__ == '__main__':
    main()
