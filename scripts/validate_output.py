# -*- coding: utf-8 -*-
"""Automated delivery checks for the Shinjuku Station Shorts project.

Usage:
  python scripts/validate_output.py
  python scripts/validate_output.py --video output/shinjuku_shorts_1080x1920.mp4 --frames-dir output/frames_final
Outputs docs/validation_report.json and validation preview frames under output/validation/.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent


def run(cmd, capture=True):
    p = subprocess.run(cmd, stdout=subprocess.PIPE if capture else None, stderr=subprocess.STDOUT if capture else None,
                       text=True, encoding='utf-8', errors='replace')
    return p


def parse_srt(text):
    entries = []
    blocks = re.split(r'\n\s*\n', text.strip())
    for b in blocks:
        lines = [l for l in b.splitlines() if l.strip()]
        if len(lines) < 3:
            continue
        m = re.match(r'(\d+):(\d+):(\d+),(\d+) --> (\d+):(\d+):(\d+),(\d+)', lines[1])
        if not m:
            continue
        v = [int(x) for x in m.groups()]
        start = v[0] * 3600 + v[1] * 60 + v[2] + v[3] / 1000.0
        end = v[4] * 3600 + v[5] * 60 + v[6] + v[7] / 1000.0
        entries.append({'index': int(lines[0]), 'start': start, 'end': end, 'text': '\n'.join(lines[2:])})
    return entries


def speech_bounds(samples, sr, lo, hi, mode='first', thr_db=-40.0):
    """First/last 10-ms RMS window above threshold within [lo, hi] seconds."""
    a = max(0, int(lo * sr)); b = min(len(samples), int(hi * sr))
    seg = samples[a:b].astype(np.float64)
    win = max(1, int(0.010 * sr))
    if len(seg) < win:
        return None
    thr = 10 ** (thr_db / 20.0)
    c = np.cumsum(np.concatenate([[0.0], seg * seg]))
    rms = np.sqrt(np.maximum(0, (c[win:] - c[:-win]) / win))
    idx = np.where(rms > thr)[0]
    if len(idx) == 0:
        return None
    if mode == 'first':
        return (a + idx[0]) / sr
    return (a + idx[-1] + win) / sr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--video', default=str(ROOT / 'output' / 'shinjuku_shorts_1080x1920.mp4'))
    ap.add_argument('--frames-dir', default=str(ROOT / 'output' / 'frames_final'))
    ap.add_argument('--width', type=int, default=1080)
    ap.add_argument('--height', type=int, default=1920)
    a = ap.parse_args()
    video = Path(a.video); frames_dir = Path(a.frames_dir)
    report = {'video': str(video), 'checks': {}, 'errors': [], 'warnings': []}
    ok = lambda k, cond, detail: (report['checks'].__setitem__(k, {'ok': bool(cond), 'detail': detail}),
                                  (None if cond else report['errors'].append(f'{k}: {detail}')))
    # ---- file presence ----
    deliverables = {
        'blender_script': ROOT / 'scripts' / 'build_shorts.py',
        'blender_project': ROOT / 'output' / 'shinjuku_diorama.blend',
        'video': video,
        'narration_script': ROOT / 'narration.txt',
        'subtitles_srt': ROOT / 'subtitles.srt',
        'sources_credits': ROOT / 'sources_and_credits.txt',
        'readme': ROOT / 'README.md',
        'history_research': ROOT / 'docs' / 'history_research.md',
    }
    missing_deliv = [k for k, v in deliverables.items() if not v.exists()]
    ok('deliverables_exist', len(missing_deliv) == 0, {'missing': missing_deliv})
    # ---- frames ----
    frame_files = sorted(frames_dir.glob('frame_*.png'))
    missing_frames = [i for i in range(1, 1201) if not (frames_dir / f'frame_{i:04d}.png').exists()]
    ok('frames_complete', len(missing_frames) == 0, {'count': len(frame_files), 'missing_first': missing_frames[:5]})
    # ---- video probe ----
    p = run(['ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json', str(video)])
    if p.returncode != 0:
        ok('ffprobe', False, p.stdout[-500:])
        print('\n'.join(report['errors']))
        sys.exit(1)
    info = json.loads(p.stdout)
    vstreams = [s for s in info['streams'] if s['codec_type'] == 'video']
    astreams = [s for s in info['streams'] if s['codec_type'] == 'audio']
    vs = vstreams[0]; as_ = astreams[0] if astreams else {}
    dur = float(info['format']['duration'])
    report['media'] = {
        'duration': dur, 'size_bytes': int(info['format']['size']), 'bit_rate': int(info['format'].get('bit_rate', 0)),
        'video': {k: vs.get(k) for k in ('codec_name', 'width', 'height', 'pix_fmt', 'r_frame_rate', 'avg_frame_rate', 'nb_frames', 'profile')},
        'audio': {k: as_.get(k) for k in ('codec_name', 'sample_rate', 'channels', 'bit_rate')},
    }
    ok('duration_40s', abs(dur - 40.0) <= 0.08, f'{dur:.3f}s')
    ok('resolution_1080x1920', int(vs.get('width', 0)) == a.width and int(vs.get('height', 0)) == a.height,
       f"{vs.get('width')}x{vs.get('height')}")
    ok('fps_30', vs.get('r_frame_rate') == '30/1', vs.get('r_frame_rate'))
    ok('video_codec_h264', vs.get('codec_name') == 'h264', vs.get('codec_name'))
    ok('pixel_format_yuv420p', vs.get('pix_fmt') == 'yuv420p', vs.get('pix_fmt'))
    ok('audio_aac_48k_stereo', as_.get('codec_name') == 'aac' and int(as_.get('sample_rate', 0)) == 48000 and int(as_.get('channels', 0)) == 2,
       {k: as_.get(k) for k in ('codec_name', 'sample_rate', 'channels')})
    # decode test
    p = run(['ffmpeg', '-v', 'error', '-i', str(video), '-f', 'null', '-'])
    ok('full_decode_clean', p.returncode == 0 and not p.stdout.strip(), p.stdout.strip()[-400:] or 'no decode errors')
    # frame count from probe
    try:
        nbf = int(vs.get('nb_frames', 0))
    except Exception:
        nbf = 0
    ok('video_frames_1200', nbf == 1200 or abs(dur - 40.0) < 0.05, f'nb_frames={nbf}, duration={dur:.3f}')
    # ---- subtitles ----
    srt_path = ROOT / 'subtitles.srt'
    entries = parse_srt(srt_path.read_text(encoding='utf-8'))
    timing = json.loads((ROOT / 'audio' / 'narration_timing.json').read_text(encoding='utf-8'))
    caps = timing['captions']
    max_srt_diff = 0.0
    text_match = True
    for e, c in zip(entries, caps):
        max_srt_diff = max(max_srt_diff, abs(e['start'] - c['start']), abs(e['end'] - c['end']))
        if e['text'].strip() != c['text'].strip():
            text_match = False
    ok('srt_entries_match', len(entries) == len(caps),
       {'srt_entries': len(entries), 'expected': len(caps)})
    ok('srt_matches_overlay_timing', max_srt_diff <= 0.02 and text_match, {'max_time_diff_s': round(max_srt_diff, 4), 'text_match': text_match})
    # ---- narration sync (energy onset/offset vs expected speech windows) ----
    with wave.open(str(ROOT / 'audio' / 'narration.wav'), 'rb') as w:
        sr = w.getframerate(); samples = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2')
    sync = []
    for i, c in enumerate(caps):
        # restrict detection windows to this utterance (midpoint to neighbours when the gap is short)
        on_lo = c['speech_start'] - 0.15
        if i > 0:
            on_lo = max(on_lo, (caps[i - 1]['speech_end'] + c['speech_start']) / 2.0)
        on_hi = c['speech_start'] + 0.20
        off_hi = c['speech_end'] + 0.20
        if i + 1 < len(caps):
            off_hi = min(off_hi, (c['speech_end'] + caps[i + 1]['speech_start']) / 2.0)
        off_lo = c['speech_end'] - 0.25
        on = speech_bounds(samples, sr, on_lo, on_hi, 'first')
        off = speech_bounds(samples, sr, off_lo, off_hi, 'last')
        if on is None or off is None:
            sync.append({'id': c['id'], 'ok': False, 'detected_start': on, 'detected_end': off})
            continue
        sync.append({'id': c['id'], 'expected_start': c['speech_start'], 'detected_start': round(float(on), 3),
                     'start_err': round(float(on - c['speech_start']), 3), 'expected_end': c['speech_end'],
                     'detected_end': round(float(off), 3), 'end_err': round(float(off - c['speech_end']), 3)})
    max_err = max([max(abs(s['start_err']), abs(s['end_err'])) for s in sync if 'start_err' in s] or [99])
    ok('narration_detected_within_0.2s', len(sync) == len(caps) and all('start_err' in s for s in sync) and max_err <= 0.20,
       {'max_abs_error_s': round(max_err, 3), 'segments': sync})
    # cut narration inside its slot
    cut_ok = True
    for cc in timing['cuts']:
        s, e = cc['slot']
        if not (s <= cc['narration_start'] and cc['narration_end'] <= e - 0.15):
            cut_ok = False
    ok('narration_inside_cut_slots', cut_ok, timing['cuts'])
    # ---- loudness ----
    p = run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(video), '-map', '0:a:0', '-af', 'loudnorm=print_format=json', '-f', 'null', '-'])
    txt = p.stdout
    m = re.search(r'\{[^{}]*"input_i"[^{}]*\}', txt, re.S)
    if m:
        ld = json.loads(m.group(0))
        ii, tp = float(ld['input_i']), float(ld['input_tp'])
        report['media']['loudness'] = {'integrated_lufs': ii, 'true_peak_dbtp': tp, 'lra': float(ld['input_lra'])}
        ok('loudness_reasonable', -19.0 <= ii <= -13.0 and tp <= -1.0, f'I={ii} LUFS, TP={tp} dBTP')
    else:
        report['warnings'].append('loudness analysis unavailable')
    # ---- visual checks on final frames ----
    sample_frames = [1, 60, 120, 121, 220, 315, 316, 420, 510, 511, 620, 690, 691, 800, 900, 1000, 1020, 1021, 1100, 1200]
    val_dir = ROOT / 'output' / 'validation'; val_dir.mkdir(parents=True, exist_ok=True)
    lum = []
    for f in sample_frames:
        fp = frames_dir / f'frame_{f:04d}.png'
        if not fp.exists():
            continue
        im = Image.open(fp).convert('RGB').resize((90, 160))
        arr = np.asarray(im, dtype=np.float32) / 255.0
        lum.append(float(arr.mean()))
    ok('sampled_frames_not_black', len(lum) > 0 and min(lum) > 0.05, {'min_mean_luminance': round(min(lum), 3) if lum else None})
    # contact sheet from the final MP4 (with overlays/audio already baked)
    sheet = val_dir / 'final_contact_sheet.jpg'
    p = run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(video),
             '-vf', 'fps=1/2.5,scale=270:480,tile=4x4', '-frames:v', '1', str(sheet)])
    ok('final_contact_sheet_created', sheet.exists(), str(sheet))
    # extract a few full-size stills from the final MP4 for quick inspection
    for t in (1.8, 5.8, 13.5, 19.0, 25.0, 31.8, 36.0, 39.5):
        out = val_dir / f'final_t{t:04.1f}.jpg'
        run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', f'{t}', '-i', str(video), '-frames:v', '1', '-q:v', '2', str(out)])
    report['status'] = 'PASS' if not report['errors'] else 'FAIL'
    (ROOT / 'docs' / 'validation_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'status': report['status'], 'errors': report['errors'], 'media': report['media'],
                      'checks': {k: v['ok'] for k, v in report['checks'].items()}}, ensure_ascii=False, indent=2))
    if report['errors']:
        sys.exit(1)


if __name__ == '__main__':
    main()
