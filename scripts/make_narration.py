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

# Tokyo v2 (ChatGPT review applied): present-day Tokyo waterfront -> 1590 Ieyasu
# fills Hibiya inlet -> 1655 Eitai garbage ground -> shinden development ->
# late-Edo batteries + Meiji/Showa reclamation -> present-day totals.
# Cut boundaries (s): 0-5.2 / 5.2-13.2 / 13.2-20.2 / 20.2-26.2 / 26.2-34.2 / 34.2-40.0
CUTS = [
    ('cut1', 0.0, 5.2, [
        ('c1a', '今の東京湾岸。', 40),
        ('c1b', 'ここは、かつて海でした。', 30),
    ], 0.14, 0.12),
    ('cut2', 5.2, 13.2, [
        ('c2a', '1590年、家康が江戸に入府。', 60),
        ('c2b', '城下町を広げるため、', 40),
        ('c2c', '堀と山の土で、日比谷入江を埋め立てました。', 60),
    ], 0.14, 0.18),
    ('cut3', 13.2, 20.2, [
        ('c3a', '1655年、幕府は永代浦をごみ捨て場に指定。', 60),
        ('c3b', 'ごみや火事の残土は、土地の造成に使われました。', 60),
    ], 0.14, 0.20),
    ('cut4', 20.2, 26.2, [
        ('c4a', '江戸の東では新田開発が進み、', 40),
        ('c4b', '海は農地へ変わりました。', 40),
    ], 0.14, 0.20),
    ('cut5', 26.2, 34.2, [
        ('c5a', '黒船来航で、品川沖に砲台築造。', 50),
        ('c5b', '明治以降は港や工場へ拡大。', 50),
        ('c5c', '高度成長で、さらに加速。', 40),
    ], 0.14, 0.20),
    ('cut6', 34.2, 40.0, [
        ('c6a', '東京湾の埋立地は累計約250平方キロ。', 70),
        ('c6b', '湾の水面の約2割。海岸線は人が変えてきた。', 70),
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
