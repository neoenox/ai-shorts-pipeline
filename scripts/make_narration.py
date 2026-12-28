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

# (cut_id, slot_start, slot_end, [(piece_id, text, edge_rate_percent), ...], gap_seconds, lead_seconds)
# Akihabara v2.1 (ChatGPT v2 applied + length-tuned): 1945 ruins -> 1949-50 market
# -> 1950-60s denki-gai -> 1970-80s appliance/AV -> 1990s PC -> otaku town.
# Cut boundaries (s): 0-5.2 / 5.2-13.2 / 13.2-20.2 / 20.2-26.2 / 26.2-34.2 / 34.2-40.0
CUTS = [
    ('cut1', 0.0, 5.2, [
        ('c1a', 'オタクの聖地、秋葉原。', 0),
        ('c1b', '80年前は、焼け野原でした。', 40),
    ], 0.08, 0.12),
    ('cut2', 5.2, 13.2, [
        ('c2a', '神田に集まった露天商。', 0),
        ('c2b', 'ラジオ部品を売る店が増え、', 30),
        ('c2c', '露店の撤廃令で、ガード下へ移転。', 30),
    ], 0.14, 0.18),
    ('cut3', 13.2, 20.2, [
        ('c3a', 'ガード下に部品の店が並び、', 30),
        ('c3b', '家電も普及。', 0),
        ('c3c', '全国から客が集まる電気街へ。', 30),
    ], 0.14, 0.20),
    ('cut4', 20.2, 26.2, [
        ('c4a', '家電に加え、オーディオやビデオも人気に。', 30),
        ('c4b', '日本を代表する家電の街に。', 30),
    ], 0.14, 0.20),
    ('cut5', 26.2, 34.2, [
        ('c5a', '郊外の量販店に押されるなか、', 30),
        ('c5b', 'パソコンが新たな主役に。', 20),
        ('c5c', '専門店にはマニアが集まりました。', 30),
    ], 0.14, 0.20),
    ('cut6', 34.2, 40.0, [
        ('c6a', 'やがてアニメやゲームの店も増加。', 20),
        ('c6b', '世界に知られるオタク文化の聖地へ。', 30),
    ], 0.14, 0.14),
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
