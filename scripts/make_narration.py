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

# Yokohama/Minato Mirai v2 (ChatGPT review applied): present industrial past
# -> 1859 opening of a ~100-house village -> silk export + red-brick warehouse
# -> 1923 quake + US military seizure -> postwar industrial waterfront ->
# 1983 MM21 start + 1993 Landmark Tower -> present towers.
# Cut boundaries (s): 0-5.2 / 5.2-13.2 / 13.2-20.2 / 20.2-27.2 / 27.2-34.8 / 34.8-40.0
CUTS = [
    ('cut1', 0.0, 5.2, [
        ('c1a', '高層ビルが並ぶ、横浜・みなとみらい。', 65),
        ('c1b', 'かつて造船所と貨物線路のあった場所です。', 75),
    ], 0.14, 0.12),
    ('cut2', 5.2, 13.2, [
        ('c2a', '1859年、横浜が開港。', 75),
        ('c2b', '約100戸の小さな村でした。', 80),
        ('c2c', '幕府は外国人を遠ざけるため、', 85),
        ('c2d', '神奈川宿を避け、横浜を開港場に。', 90),
    ], 0.12, 0.18),
    ('cut3', 13.2, 20.2, [
        ('c3a', '横浜は生糸などの輸出で発展。', 70),
        ('c3b', '近代的な埠頭や倉庫が整備され、', 70),
        ('c3c', '1911年、赤レンガ倉庫2号館が完成。', 75),
    ], 0.12, 0.20),
    ('cut4', 20.2, 27.2, [
        ('c4a', '1923年、震災で横浜港は壊滅的な被害に。', 70),
        ('c4b', '終戦後、港湾施設の約9割が米軍に接収。', 75),
    ], 0.12, 0.20),
    ('cut5', 27.2, 34.8, [
        ('c5a', '高度成長期、造船所や貨物ヤード、港湾倉庫が。', 65),
        ('c5b', '横浜の物流と工業を支える場所でした。', 65),
    ], 0.14, 0.20),
    ('cut6', 34.8, 40.0, [
        ('c6a', '1983年、再開発開始。', 95),
        ('c6b', 'ランドマークタワー開業で街は一変。', 95),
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
