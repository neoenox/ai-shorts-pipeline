# -*- coding: utf-8 -*-
"""
postprocess.py -- narration assembly, subtitles, designed overlays, ambient BGM,
and final H.264/AAC mux for the Shinjuku Station Shorts project.

Stages (default: all):
  python scripts/postprocess.py --stage audio      # narration.wav, subtitles.srt, bgm.wav, timings
  python scripts/postprocess.py --stage overlays   # 1080x1920 RGBA overlay PNGs
  python scripts/postprocess.py --stage mux --frames-dir output/frames_final --out output/shinjuku_shorts_1080x1920.mp4
  python scripts/postprocess.py --stage all --frames-dir output/frames_final --out output/shinjuku_shorts_1080x1920.mp4

All text is composited here in post-production; no Japanese text exists in the
3D scene. Input frames are expected as frame_0001.png ... frame_1200.png (30 fps).
"""
import argparse
import json
import math
import os
import random
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
AUDIO = ROOT / 'audio'
PIECES = AUDIO / 'pieces'
OVER = ROOT / 'overlays'
OUT = ROOT / 'output'
FPS = 30
TOTAL_FRAMES = 1200
DURATION = 40.0
W, H = 1080, 1920

CUT_INFO = {
    'cut1': {'idx': 1, 'start': 0.0, 'end': 4.0},
    'cut2': {'idx': 2, 'start': 4.0, 'end': 10.5},
    'cut3': {'idx': 3, 'start': 10.5, 'end': 17.0},
    'cut4': {'idx': 4, 'start': 17.0, 'end': 23.0},
    'cut5': {'idx': 5, 'start': 23.0, 'end': 34.0},
    'cut6': {'idx': 6, 'start': 34.0, 'end': 40.0},
}

CAPTIONS = {
    'c1a': '世界一の駅。',
    'c1b': '始まりは、小さな停車場でした。',
    'c2a': 'その名は、新宿駅。',
    'c2b': '1885年、日本鉄道品川線の\n途中駅として開業。',
    'c3': '1889年、甲武鉄道が新宿〜立川間で開業。\n新宿は二つの鉄道を結ぶ駅に。',
    'c4': '京王・小田急が郊外と結び、\n震災後は西へ人が移動。\n駅前に商業が発展。',
    'c5a': '戦後は東京に人が集まり、\n1964年に駅ビルが完成。',
    'c5b': '西新宿では副都心開発で\n高層ビル街が形成されました。',
    'c6a': '鉄道が集まり、人が集まり、\n街が育つ。',
    'c6b': '小さな停車場は、世界一の\nターミナルへ。',
}

# Colours (RGBA)
IVORY = (245, 240, 230, 255)
IVORY_SOFT = (228, 226, 218, 235)
MUTED = (188, 201, 203, 235)
GOLD = (218, 181, 112, 255)
GOLD_SOFT = (218, 181, 112, 200)
INK = (11, 18, 22, 255)
LINE = (218, 181, 112, 120)
BLUE = (86, 153, 209, 255)
ORANGE = (246, 154, 75, 255)
MAGENTA = (213, 108, 158, 255)
SKY = (104, 177, 221, 255)


def run(cmd, check=True, capture=False):
    p = subprocess.run(cmd, stdout=subprocess.PIPE if capture else None, stderr=subprocess.STDOUT if capture else None,
                       text=True, encoding='utf-8', errors='replace')
    if check and p.returncode != 0:
        raise RuntimeError(f'command failed ({p.returncode}): {" ".join(map(str, cmd))}\n{p.stdout or ""}')
    return p


def ffprobe_duration(path):
    p = run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', str(path)], capture=True)
    return float(p.stdout.strip())


# ============================================================================
# AUDIO: trim narration pieces, assemble 40 s track, captions, BGM
# ============================================================================
def trim_piece(src, dst):
    af = ('silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,areverse,'
          'silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.04,areverse')
    run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(src), '-ac', '1', '-ar', '48000',
         '-af', af, '-c:a', 'pcm_s16le', str(dst)])


def read_wav_i16(path):
    with wave.open(str(path), 'rb') as w:
        assert w.getnchannels() == 1 and w.getsampwidth() == 2, path
        sr = w.getframerate()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float32)
    return data, sr


def write_wav_i16(path, data, sr=48000, channels=1):
    data = np.clip(data, -32768, 32767).astype('<i2')
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data.tobytes())


def srt_time(t):
    ms = int(round(max(0.0, t) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'


def assemble_narration():
    AUDIO.mkdir(exist_ok=True)
    raw = json.loads((AUDIO / 'timings_raw.json').read_text(encoding='utf-8'))
    sr = 48000
    track = np.zeros(int(sr * DURATION), dtype=np.float32)
    captions = []       # {id, text, start, end, cut}
    cut_report = []
    for cut in raw['cuts']:
        cid = cut['id']; c0 = cut['start']; c1 = cut['end']; gap = cut['gap']; lead = cut['lead']
        pieces = []
        for p in cut['pieces']:
            src = ROOT / p['file']
            dst = PIECES / (p['id'] + '_trim.wav')
            trim_piece(src, dst)
            data, _ = read_wav_i16(dst)
            pieces.append({'id': p['id'], 'text': p['text'], 'data': data, 'dur': len(data) / sr})
        total = sum(p['dur'] for p in pieces) + gap * (len(pieces) - 1)
        slot = c1 - c0
        # safety: if narration would run past the end of the cut, tighten the lead, then speed slightly
        if lead + total > slot - 0.20:
            lead = max(0.15, slot - 0.20 - total)
        if lead + total > slot - 0.15:
            factor = min(1.18, total / max(0.5, slot - 0.20 - lead))
            for p in pieces:
                tmp_in = PIECES / (p['id'] + '_trim.wav'); tmp_out = PIECES / (p['id'] + '_fit.wav')
                run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(tmp_in), '-af', f'atempo={factor:.5f}',
                     '-ac', '1', '-ar', '48000', '-c:a', 'pcm_s16le', str(tmp_out)])
                p['data'], _ = read_wav_i16(tmp_out); p['dur'] = len(p['data']) / sr
            total = sum(p['dur'] for p in pieces) + gap * (len(pieces) - 1)
        cursor = c0 + lead
        pos = []
        for i, p in enumerate(pieces):
            start = cursor; end = start + p['dur']
            s0 = int(round(start * sr)); s1 = min(len(track), s0 + len(p['data']))
            track[s0:s1] += p['data'][:s1 - s0]
            pos.append((start, end))
            cursor = end + (gap if i < len(pieces) - 1 else 0.0)
        # caption windows
        for i, p in enumerate(pieces):
            start, end = pos[i]
            nxt = pos[i + 1][0] if i + 1 < len(pieces) else None
            if len(pieces) > 1:
                if i < len(pieces) - 1:
                    cwin_end = min(end + 0.10, nxt - 0.04)
                else:
                    cwin_end = min(c1 - 0.16, end + 0.32)
                cwin_start = max(c0 + 0.05, start - 0.05)
                if i > 0:
                    prev_end = captions[-1]['end'] if captions else cwin_start
                    cwin_start = max(cwin_start, prev_end + 0.02)
            else:
                cwin_start = max(c0 + 0.12, start - 0.10)
                cwin_end = min(c1 - 0.18, end + 0.38)
            captions.append({'id': p['id'], 'text': CAPTIONS[p['id']], 'start': round(cwin_start, 3),
                             'end': round(cwin_end, 3), 'speech_start': round(start, 3), 'speech_end': round(end, 3),
                             'cut': cid})
        cut_report.append({'cut': cid, 'narration_start': round(pos[0][0], 3), 'narration_end': round(pos[-1][1], 3),
                           'total': round(total, 3), 'lead': round(lead, 3), 'slot': [c0, c1]})
        print(f'[audio] {cid}: narration {pos[0][0]:.2f}-{pos[-1][1]:.2f}s  (raw pieces {total:.2f}s, lead {lead:.2f}s)')
    # normalise narration softly (peak at ~ -1.5 dBFS)
    peak = float(np.max(np.abs(track))) or 1.0
    track = track * (0.84 / peak)
    write_wav_i16(AUDIO / 'narration.wav', track * 32767.0, sr)
    # also a clean narration-only mp3 for reference
    run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(AUDIO / 'narration.wav'), '-ac', '2',
         '-c:a', 'aac', '-b:a', '160k', str(AUDIO / 'narration.m4a')])
    # SRT
    srt = []
    for i, c in enumerate(captions, 1):
        srt.append(f'{i}\n{srt_time(c["start"])} --> {srt_time(c["end"])}\n{c["text"]}\n')
    srt_text = '\n'.join(srt)
    (ROOT / 'subtitles.srt').write_text(srt_text, encoding='utf-8')
    (OUT / 'subtitles.srt').parent.mkdir(exist_ok=True)
    (OUT / 'subtitles.srt').write_text(srt_text, encoding='utf-8')
    timing = {'cuts': cut_report, 'captions': captions, 'duration': DURATION}
    (AUDIO / 'narration_timing.json').write_text(json.dumps(timing, ensure_ascii=False, indent=2), encoding='utf-8')
    print('[audio] wrote audio/narration.wav, subtitles.srt, audio/narration_timing.json')
    return timing


def midi(note):
    return 440.0 * (2.0 ** ((note - 69) / 12.0))


def synthesize_bgm():
    """A quiet, original ambient underscore (pad + sparse felt-piano-like notes).
    No samples or third-party audio are used."""
    sr = 48000
    dur = DURATION + 0.4
    n = int(sr * dur)
    t = np.arange(n, dtype=np.float64) / sr
    rng = random.Random(1885)
    L = np.zeros(n, dtype=np.float64)
    R = np.zeros(n, dtype=np.float64)
    # chord progression: Dm(add9) -> Bbmaj7 -> F(add9) -> C(add9)  (each 10 s, 2.6 s crossfade)
    chords = [
        (38, [50, 57, 62, 64, 65]),     # D2 + D3 A3 D4 E4 F4
        (34, [46, 53, 57, 60, 62]),     # Bb1 + Bb2 F3 A3 C4 D4
        (41, [53, 60, 64, 65, 67]),     # F2 + F3 C4 E4 F4 G4
        (36, [48, 55, 60, 62, 64]),     # C2 + C3 G3 C4 D4 E4
    ]
    seg = 10.0
    xf = 2.8

    def env_window(center, length, xfade):
        # returns smooth trapezoid envelope over time
        e = np.zeros_like(t)
        a = np.clip((t - (center - length / 2 - xfade)) / xfade, 0.0, 1.0)
        b = np.clip(((center + length / 2) - t) / xfade, 0.0, 1.0)
        e = np.minimum(a, b)
        return 0.5 - 0.5 * np.cos(np.pi * e)

    for ci, (bass, notes) in enumerate(chords):
        center = 5.0 + ci * 10.0 if ci < 3 else 35.0
        length = 10.0 if ci < 3 else 10.0
        e = env_window(center, length, xf)
        if ci == 3:
            # last chord: fade out at the end
            e *= np.clip((40.3 - t) / 2.2, 0.0, 1.0)
        partials = [bass] + notes
        for pi, m in enumerate(partials):
            f = midi(m)
            amp = (0.115 if pi == 0 else 0.070 if pi == 1 else 0.048) * (1.0 + (ci * 7 + pi * 3) % 5 * 0.04)
            # slightly detuned L/R pair, slow amplitude breathing
            lfoL = 0.80 + 0.20 * np.sin(2 * np.pi * (0.055 + 0.013 * pi + 0.01 * ci) * t + pi * 0.7 + ci)
            lfoR = 0.80 + 0.20 * np.sin(2 * np.pi * (0.047 + 0.011 * pi + 0.01 * ci) * t + 0.4 + ci)
            ph = 2 * np.pi * f * t
            L += amp * e * lfoL * (np.sin(ph * 1.0015) + 0.18 * np.sin(2 * ph + 0.4) + 0.06 * np.sin(3 * ph))
            R += amp * e * lfoR * (np.sin(ph * 0.9988 + 0.6) + 0.18 * np.sin(2 * ph + 1.1) + 0.06 * np.sin(3 * ph + 0.3))
    # sparse high "felt piano" notes
    scale = [62, 65, 67, 69, 72, 74, 77, 79, 81, 84]
    melody_times = [1.2, 3.9, 6.4, 8.7, 11.6, 14.2, 16.8, 19.5, 22.1, 24.9, 27.4, 30.2, 32.7, 35.1, 37.6, 39.1]
    for i, tm in enumerate(melody_times):
        ci = min(3, int(tm // 10))
        root_notes = chords[ci][1]
        base = rng.choice([m for m in root_notes if m >= 57] + [m + 12 for m in root_notes]) + 12
        f = midi(base)
        start_i = int(tm * sr)
        ln = int(2.8 * sr)
        if start_i + ln > n:
            ln = n - start_i
        tt = np.arange(ln, dtype=np.float64) / sr
        env = (1 - np.exp(-tt * 70.0)) * np.exp(-tt * 1.85)
        # soft attack, felt-piano-ish harmonics
        tone = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * 2 * f * tt + 0.2) * np.exp(-tt * 2.0)
                + 0.12 * np.sin(2 * np.pi * 3 * f * tt) * np.exp(-tt * 3.5))
        tone *= env * (0.045 if i % 3 else 0.058)
        pan = 0.35 + 0.3 * rng.random()
        L[start_i:start_i + ln] += tone * (1.0 - pan)
        R[start_i:start_i + ln] += tone * pan
    # gentle low-pass via FFT (roll off above 4 kHz) to keep the pad soft
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    for ch in (L, R):
        spec = np.fft.rfft(ch)
        spec *= 1.0 / (1.0 + (freqs / 3800.0) ** 4)
        ch[:] = np.fft.irfft(spec, n=n)
    # fades in/out
    fade_in = np.clip(t / 1.8, 0, 1) ** 1.5
    fade_out = np.clip((40.25 - t) / 2.0, 0, 1) ** 1.3
    fade = fade_in * fade_out
    L *= fade; R *= fade
    stereo = np.stack([L, R], axis=1)
    peak = float(np.max(np.abs(stereo))) or 1.0
    stereo = stereo * (0.34 / peak)
    stereo = stereo[:int(sr * DURATION)]
    write_wav_i16(AUDIO / 'bgm.wav', stereo * 32767.0, sr, channels=2)


def build_mix():
    """Narration (mono dupl. to stereo) + low ambient pad -> audio/mix.wav (AAC-ready 48k stereo)."""
    run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
         '-i', str(AUDIO / 'narration.wav'), '-i', str(AUDIO / 'bgm.wav'),
         '-filter_complex',
         '[0:a]aformat=channel_layouts=stereo,volume=1.0[n];'
         '[1:a]aformat=channel_layouts=stereo,volume=0.30[b];'
         '[n][b]amix=inputs=2:duration=longest:normalize=0,atrim=0:40.0,asetpts=PTS-STARTPTS,'
         'loudnorm=I=-15.5:TP=-1.5:LRA=11:print_format=summary[m]',
         '-map', '[m]', '-ar', '48000', '-ac', '2', '-c:a', 'pcm_s16le', str(AUDIO / 'mix.wav')])
    print('[audio] wrote audio/mix.wav')


# ============================================================================
# OVERLAYS (PIL, 1080 x 1920 RGBA)
# ============================================================================
FONT_SERIF = 'C:/Windows/Fonts/NotoSerifJP-VF.ttf'
FONT_SANS = 'C:/Windows/Fonts/NotoSansJP-VF.ttf'
_font_cache = {}


def get_font(kind, size, weight='Bold'):
    key = (kind, size, weight)
    if key not in _font_cache:
        path = FONT_SERIF if kind == 'serif' else FONT_SANS
        f = ImageFont.truetype(path, size)
        try:
            f.set_variation_by_name(weight)
        except Exception:
            try:
                f.set_variation_by_name(weight.encode('utf-8'))
            except Exception:
                pass
        _font_cache[key] = f
    return _font_cache[key]


def text_width(text, fnt, stroke=0):
    d = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
    b = d.textbbox((0, 0), text, font=fnt, stroke_width=stroke)
    return b[2] - b[0]


def draw_text(base, xy, text, fnt, fill=IVORY, anchor='la', stroke=0, stroke_fill=(7, 12, 15, 235),
              shadow=(0, 4, 9, 185), align='left', spacing=10, line_spacing=0):
    """Draws text with a soft drop shadow onto an RGBA image."""
    layer = Image.new('RGBA', base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.multiline_text(xy, text, font=fnt, fill=fill, anchor=anchor, align=align, spacing=spacing + line_spacing,
                     stroke_width=stroke, stroke_fill=stroke_fill)
    if shadow:
        alpha = layer.split()[3]
        blurred = alpha.filter(ImageFilter.GaussianBlur(shadow[2]))
        sh = Image.new('RGBA', base.size, (0, 0, 0, 0))
        sh.putalpha(blurred.point(lambda a: int(a * shadow[3] / 255.0)))
        base.alpha_composite(sh, (shadow[0], shadow[1]))
    base.alpha_composite(layer)


def add_scrims(img, top_h=700, top_alpha=235, bottom_start=1230, bottom_alpha=238, top_solid=390):
    """Dark gradient scrims at top and bottom of a 1080x1920 RGBA overlay.
    The top is nearly opaque behind the header block and fades out by top_h."""
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    yy = np.arange(H, dtype=np.float32)
    ta = top_alpha * np.clip((top_h - yy) / max(1.0, top_h - top_solid), 0, 1) ** 1.25
    arr[:, :, 0] = 8; arr[:, :, 1] = 13; arr[:, :, 2] = 16
    arr[:, :, 3] = ta[:, None].astype(np.uint8)
    img.alpha_composite(Image.fromarray(arr, 'RGBA'))
    # bottom: build up from bottom_start to bottom
    arr2 = np.zeros((H, W, 4), dtype=np.uint8)
    ba = np.clip((yy - bottom_start) / (H - bottom_start), 0, 1) ** 1.35 * bottom_alpha
    arr2[:, :, 0] = 7; arr2[:, :, 1] = 12; arr2[:, :, 2] = 15
    arr2[:, :, 3] = ba[:, None].astype(np.uint8)
    img.alpha_composite(Image.fromarray(arr2, 'RGBA'))
    # subtle side vignette
    xx = np.arange(W, dtype=np.float32)
    side = (np.clip((np.abs(xx - W / 2) - W * 0.35) / (W * 0.15), 0, 1) ** 1.6) * 90
    arr3 = np.zeros((H, W, 4), dtype=np.uint8)
    arr3[:, :, 0] = 5; arr3[:, :, 1] = 9; arr3[:, :, 2] = 12
    arr3[:, :, 3] = side[None, :].astype(np.uint8)
    img.alpha_composite(Image.fromarray(arr3, 'RGBA'))


def rounded_card(img, box, radius=22, fill=(10, 17, 21, 196), outline=(218, 181, 112, 105), width=2):
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)
    img.alpha_composite(layer)


def draw_brand(img, cut_no):
    """Top-left series mark. Cut 1 deliberately hides the station name."""
    d = ImageDraw.Draw(img)
    d.rectangle((64, 60, 108, 66), fill=GOLD)
    label = '巨大ターミナル化の物語' if cut_no == 1 else '新宿駅 巨大ターミナル化の物語'
    draw_text(img, (122, 44), label, get_font('serif', 30, 'SemiBold'), IVORY_SOFT, shadow=(0, 3, 6, 160))
    if cut_no == 1:
        draw_text(img, (1016, 46), 'PROLOGUE', get_font('sans', 24, 'Bold'), GOLD, anchor='ra',
                  shadow=(0, 3, 6, 170))


def draw_footer(img, cut_no):
    txt = '※ 模型・配置・配色は模式表現です。史実は資料に基づきます。'
    if cut_no == 6:
        txt = '※ 模型・配置・配色は模式表現です。史実：JR東日本「駅の情報」・国立国会図書館サーチ ほか'
        draw_text(img, (W // 2, 1806), txt, get_font('sans', 19, 'Medium'), (222, 228, 226, 195), anchor='ma',
                  shadow=(0, 2, 4, 150))
    else:
        draw_text(img, (W // 2, 1800), txt, get_font('sans', 22, 'Medium'), (222, 228, 226, 190), anchor='ma',
                  shadow=(0, 2, 4, 150))


def draw_era_header(img, kicker, era, sub, fact, era_size=100, era_is_japanese=False, sub_size=35, fact_chars=30):
    x = 64
    y = 132
    draw_text(img, (x, y), kicker, get_font('sans', 25, 'Bold'), GOLD, shadow=(0, 3, 6, 170))
    if era_is_japanese:
        draw_text(img, (x, y + 32), era, get_font('serif', era_size, 'Bold'), IVORY, shadow=(0, 5, 10, 190))
        sy = y + 32 + int(era_size * 1.30) + 2
    else:
        draw_text(img, (x, y + 28), era, get_font('serif', era_size, 'Bold'), IVORY, shadow=(0, 5, 10, 190))
        sy = y + 28 + int(era_size * 1.18) + 14
    sub_lines = sub.split('\n')
    sline_h = int(sub_size * 1.30)
    for i, line in enumerate(sub_lines):
        draw_text(img, (x, sy + i * sline_h), line, get_font('serif', sub_size, 'SemiBold'), IVORY,
                  shadow=(0, 4, 8, 190))
    fy = sy + sub_size + (len(sub_lines) - 1) * sline_h + 16
    for raw in fact.split('\n'):
        for line in wrap_japanese(raw, fact_chars):
            draw_text(img, (x, fy), line, get_font('sans', 24, 'Medium'), MUTED, shadow=(0, 3, 6, 170))
            fy += 33


def wrap_japanese(text, max_chars):
    """Wraps at the last natural punctuation within the first max_chars+2 characters."""
    out = []
    cur = text
    while len(cur) > max_chars:
        limit = min(len(cur), max_chars + 2)
        cands = [i + 1 for i, ch in enumerate(cur[:limit]) if ch in '、。／ ・']
        if cands:
            k = cands[-1]
            if k < 4:  # avoid a tiny first fragment
                k = max_chars
        else:
            k = max_chars
        out.append(cur[:k])
        cur = cur[k:]
    if cur:
        out.append(cur)
    return out

def overlay_cut3_legend(img):
    rounded_card(img, (56, 430, 590, 652), radius=20, fill=(9, 16, 20, 202))
    d = ImageDraw.Draw(img)
    draw_text(img, (80, 448), '路線の色分け（模式）', get_font('sans', 23, 'Bold'), GOLD, shadow=(0, 2, 4, 130))
    rows = [(BLUE, '日本鉄道 品川線（1885年）'), (ORANGE, '甲武鉄道 新宿〜立川（1889年）')]
    y = 494
    for col, label in rows:
        d.rounded_rectangle((82, y + 8, 106, y + 32), radius=5, fill=col)
        draw_text(img, (124, y), label, get_font('sans', 29, 'SemiBold'), IVORY, shadow=(0, 2, 5, 150))
        y += 46
    draw_text(img, (80, 604), '※ 配線・接続形状は模式表現です',
              get_font('sans', 19, 'Medium'), MUTED, shadow=(0, 2, 4, 130))


def overlay_cut4_legend(img):
    rounded_card(img, (56, 438, 590, 690), radius=20, fill=(9, 16, 20, 202))
    d = ImageDraw.Draw(img)
    draw_text(img, (80, 456), '鉄道網の色分け（模式）', get_font('sans', 23, 'Bold'), GOLD, shadow=(0, 2, 4, 130))
    rows = [(BLUE, '山手線', 82, 502), (ORANGE, '中央線', 82, 548),
            (MAGENTA, '京王', 392, 502), (SKY, '小田急', 392, 548)]
    for col, label, x, y in rows:
        d.rounded_rectangle((x, y + 8, x + 24, y + 32), radius=5, fill=col)
        draw_text(img, (x + 36, y), label, get_font('sans', 25, 'SemiBold'), IVORY, shadow=(0, 2, 5, 150))
    draw_text(img, (80, 648), '※ 路線配置・街並みは概括的な模型表現です', get_font('sans', 20, 'Medium'), MUTED,
              shadow=(0, 2, 4, 130))


def make_title_card():
    """Cut 1 (0.0-4.0 s): mystery opening. The station name is NOT shown here."""
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    add_scrims(img, top_h=700, top_alpha=215, bottom_start=1230, bottom_alpha=238)
    draw_brand(img, 1)
    rounded_card(img, (44, 138, 844, 612), radius=26, fill=(9, 16, 20, 214), outline=(218, 181, 112, 138), width=2)
    d = ImageDraw.Draw(img)
    d.rectangle((84, 170, 132, 175), fill=GOLD)
    draw_text(img, (146, 154), '歴史ドキュメンタリー・ショート', get_font('sans', 24, 'Bold'), GOLD,
              shadow=(0, 2, 4, 140))
    title = '巨大ターミナルは、\nなぜ生まれたのか？'
    draw_text(img, (78, 208), title, get_font('serif', 80, 'Bold'), IVORY, spacing=16, line_spacing=4,
              shadow=(0, 6, 12, 200))
    d.rectangle((84, 484, 300, 487), fill=GOLD)
    draw_text(img, (84, 504), '始まりは、小さな停車場だった。', get_font('serif', 31, 'SemiBold'), IVORY_SOFT,
              shadow=(0, 3, 6, 180))
    draw_text(img, (84, 560), 'A MINIATURE HISTORY OF A MEGA-TERMINAL', get_font('sans', 19, 'SemiBold'),
              (210, 214, 207, 230), shadow=(0, 2, 4, 140))
    draw_text(img, (84, 606), '1日 約350万人が行き交う、世界一の駅', get_font('sans', 24, 'Bold'), GOLD_SOFT,
              shadow=(0, 2, 4, 140))
    draw_footer(img, 1)
    return img


def make_ui(cut_no):
    if cut_no == 1:
        return make_title_card()
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    add_scrims(img)
    if cut_no == 2:
        draw_brand(img, 2)
        draw_era_header(img, '1885 ｜ 明治18年', '新宿駅、開業', '日本鉄道 品川線の途中駅として',
                        '1885年3月1日 品川線（品川〜赤羽）開業／後に山手線の一部', era_size=88,
                        era_is_japanese=True)
        draw_footer(img, 2)
    elif cut_no == 3:
        draw_brand(img, 3)
        draw_era_header(img, '1889 ｜ 明治22年', '二つの鉄道が接続', '甲武鉄道が新宿〜立川間で開業',
                        '1889年4月11日／新宿駅で日本鉄道と接続。乗り換えの駅に', era_size=84,
                        era_is_japanese=True)
        overlay_cut3_legend(img)
        draw_footer(img, 3)
    elif cut_no == 4:
        draw_brand(img, 4)
        draw_era_header(img, '1920s–1930s ｜ 大正〜昭和初期', '駅前が商業地に',
                        '京王・小田急が郊外と結び、\n震災後は西へ人が移り駅前に商業が発展',
                        '京王1915年・小田急1927年・百貨店の進出／街並みは概括模型', era_size=82,
                        era_is_japanese=True, sub_size=33)
        overlay_cut4_legend(img)
        draw_footer(img, 4)
    elif cut_no == 5:
        draw_brand(img, 5)
        draw_era_header(img, '1950s–1970s ｜ 戦後・高度成長期', '駅はさらに巨大化',
                        '人口集中と再開発が、街を変えた',
                        '1964年 東口に駅ビル／1970年代 西新宿の副都心開発で高層ビル街（概括）',
                        era_size=86, era_is_japanese=True)
        draw_footer(img, 5)
    elif cut_no == 6:
        draw_brand(img, 6)
        x = 64; y = 132
        draw_text(img, (x, y), 'PRESENT ｜ 現代', get_font('sans', 25, 'Bold'), GOLD, shadow=(0, 3, 6, 170))
        draw_text(img, (x, y + 32), '現代', get_font('serif', 108, 'Bold'), IVORY, shadow=(0, 5, 10, 190))
        draw_text(img, (x + 260, y + 100), 'PRESENT DAY', get_font('sans', 26, 'Bold'), GOLD_SOFT, shadow=(0, 3, 6, 170))
        sy = y + 32 + int(108 * 1.30) + 8
        draw_text(img, (x, sy), '鉄道が集まり、人が集まり、街が育つ', get_font('serif', 36, 'SemiBold'), IVORY,
                  shadow=(0, 4, 8, 190))
        draw_text(img, (x, sy + 56), 'JR・京王・小田急・東京メトロ・都営の5社局が乗り入れる（模型）',
                  get_font('sans', 24, 'Medium'), MUTED, shadow=(0, 3, 6, 170))
        draw_text(img, (x, sy + 100), 'あなたは新宿駅で迷ったことがありますか？',
                  get_font('sans', 26, 'SemiBold'), GOLD_SOFT, shadow=(0, 3, 6, 170))
        draw_footer(img, 6)
    return img


def draw_caption(img, text, special=False):
    lines = text.split('\n')
    size = 66
    while size > 46:
        fnt = get_font('sans', size, 'Bold')
        line_h = int(size * 1.34)
        total_h = line_h * len(lines)
        if max(text_width(l, fnt) for l in lines) <= 900 and total_h <= 250:
            break
        size -= 2
    fnt = get_font('sans', size, 'Bold')
    line_h = int(size * 1.34)
    total_h = line_h * len(lines)
    cy = 1605
    y0 = cy - total_h / 2
    d = ImageDraw.Draw(img)
    d.rectangle((W // 2 - 27, y0 - 26, W // 2 + 27, y0 - 22), fill=GOLD)
    for i, line in enumerate(lines):
        draw_text(img, (W // 2, y0 + i * line_h), line, fnt, (252, 248, 239, 255), anchor='ma', stroke=5,
                  stroke_fill=(7, 12, 16, 225), shadow=(0, 5, 9, 210))


def make_underground_label():
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    box = (58, 1080, 462, 1198)
    rounded_card(img, box, radius=18, fill=(8, 15, 19, 214), outline=(218, 181, 112, 180), width=2)
    d.rectangle((82, 1100, 100, 1103), fill=GOLD)
    draw_text(img, (82, 1108), '地下断面（模式）', get_font('sans', 33, 'Bold'), GOLD, shadow=(0, 3, 6, 170))
    draw_text(img, (82, 1154), 'B1 コンコース ／ B2・B3 地下鉄', get_font('sans', 22, 'Medium'), IVORY_SOFT,
              shadow=(0, 2, 4, 140))
    # leader line into the cutaway
    d.line((104, 1198, 132, 1244), fill=(218, 181, 112, 230), width=3)
    d.ellipse((126, 1238, 140, 1252), outline=(218, 181, 112, 245), width=3)
    return img


def build_overlays():
    OVER.mkdir(exist_ok=True)
    uis = {}
    for cno in (1, 2, 3, 4, 5, 6):
        img = make_ui(cno)
        p = OVER / f'ui_cut{cno}.png'
        img.save(p)
        uis[f'cut{cno}'] = p
    title = make_title_card(); title.save(OVER / 'ui_cut1_title.png')
    ug = make_underground_label(); ug.save(OVER / 'label_underground.png')
    # captions: rendered later from timing json (needs audio stage)
    timing = json.loads((AUDIO / 'narration_timing.json').read_text(encoding='utf-8'))
    for c in timing['captions']:
        img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        draw_caption(img, c['text'])
        img.save(OVER / f"sub_{c['id']}.png")
    print(f'[overlays] wrote {len(list(OVER.glob("*.png")))} PNGs to overlays/')


# ============================================================================
# MUX
# ============================================================================
def mux_video(frames_dir, out_path, size=(1080, 1920), crf=17, preset='slow', audio_path=None, timeline_frames=1200):
    frames_dir = Path(frames_dir)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # verify input sequence
    missing = [i for i in range(1, timeline_frames + 1) if not (frames_dir / f'frame_{i:04d}.png').exists()]
    if missing:
        raise RuntimeError(f'Missing {len(missing)} frames in {frames_dir}, first missing: {missing[:5]}')
    timing = json.loads((AUDIO / 'narration_timing.json').read_text(encoding='utf-8'))
    if audio_path is None:
        audio_path = AUDIO / 'mix.wav'
    w, h = size
    # ---- build the ffmpeg filter graph ----
    inputs = ['-framerate', '30', '-start_number', '1', '-i', str(frames_dir / 'frame_%04d.png'),
              '-i', str(audio_path)]
    fc = []
    # base grade + vignette
    fc.append(f'[0:v]scale={w}:{h}:flags=lanczos,eq=contrast=1.045:saturation=1.055:gamma=0.985,'
              f'vignette=angle=PI/4.6:mode=forward,format=rgba[base]')
    cur = 'base'
    ov_idx = 2

    def add_overlay(png, start, end, label, fade=None, enable_expr=None):
        nonlocal cur, ov_idx
        inputs.extend(['-loop', '1', '-framerate', '5', '-t', '40', '-i', str(png)])
        fc.append(f'[{ov_idx}:v]scale={w}:{h}:flags=lanczos,format=rgba[ov{ov_idx}]')
        en = enable_expr or f"between(t,{start:.3f},{end:.3f})"
        fc.append(f'[{cur}][ov{ov_idx}]overlay=0:0:enable=\'{en}\':format=auto[{label}]')
        cur = label
        ov_idx += 1

    # UI per cut (Cut 1 is the mystery prologue title card; no station name is shown)
    add_overlay(OVER / 'ui_cut1_title.png', 0.0, 4.0, 'v1')
    add_overlay(OVER / 'ui_cut2.png', 4.0, 10.5, 'v2')
    add_overlay(OVER / 'ui_cut3.png', 10.5, 17.0, 'v3')
    add_overlay(OVER / 'ui_cut4.png', 17.0, 23.0, 'v4')
    add_overlay(OVER / 'ui_cut5.png', 23.0, 34.0, 'v5')
    add_overlay(OVER / 'ui_cut6.png', 34.0, 40.0, 'v6')
    # underground label: shown once, after the cover opens and the camera reaches the cutaway (Cut 5)
    add_overlay(OVER / 'label_underground.png', 31.40, 34.0, 'v7', enable_expr="between(t,31.40,33.999)")
    # subtitles, exactly on narration windows
    for c in timing['captions']:
        add_overlay(OVER / f"sub_{c['id']}.png", c['start'], c['end'], f"vsub_{c['id']}")
    fc.append(f'[{cur}]format=yuv420p[vout]')
    fg = ';'.join(fc)
    filter_path = OUT / 'ffmpeg_filter_graph.txt'
    filter_path.parent.mkdir(exist_ok=True)
    filter_path.write_text(fg, encoding='utf-8')
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'warning', '-stats', '-y'] + inputs + [
        '-/filter_complex', str(filter_path), '-map', '[vout]', '-map', '1:a',
        '-c:v', 'libx264', '-preset', preset, '-crf', str(crf), '-pix_fmt', 'yuv420p', '-r', '30',
        '-profile:v', 'high', '-level', '4.2', '-movflags', '+faststart',
        '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2',
        '-t', '40.0', '-metadata', 'title=巨大ターミナルは、なぜ生まれたのか？',
        '-metadata', 'comment=Procedural Blender 4.5 diorama; history sources in README/sources_and_credits.txt',
        str(out_path)]
    print('[mux] ffmpeg inputs:', len(inputs) // 2, 'overlay windows:', ov_idx - 2)
    run(cmd)
    print('[mux] wrote', out_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', choices=['audio', 'overlays', 'mux', 'all'], default='all')
    ap.add_argument('--frames-dir', default=str(OUT / 'frames_final'))
    ap.add_argument('--out', default=str(OUT / 'shinjuku_shorts_1080x1920.mp4'))
    ap.add_argument('--res', default='1080x1920')
    ap.add_argument('--crf', type=int, default=17)
    ap.add_argument('--preset', default='slow')
    a = ap.parse_args()
    if a.stage in ('audio', 'all'):
        assemble_narration()
        synthesize_bgm()
        build_mix()
    if a.stage in ('overlays', 'all'):
        build_overlays()
    if a.stage in ('mux', 'all'):
        w, h = [int(v) for v in a.res.lower().split('x')]
        mux_video(a.frames_dir, a.out, size=(w, h), crf=a.crf, preset=a.preset)


if __name__ == '__main__':
    main()
