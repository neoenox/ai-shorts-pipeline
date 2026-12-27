"""Generate YouTube channel branding images for ミニ雑学ラボ.

Outputs:
  output/brand_icon.png    800x800  (profile picture)
  output/brand_banner.png  2560x1440 (channel banner; safe area ~1546x423 centered)
"""
import math, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'output')
FONT_SERIF = 'C:/Windows/Fonts/NotoSerifJP-VF.ttf'
FONT_SANS = 'C:/Windows/Fonts/NotoSansJP-VF.ttf'

INK = (8, 14, 19)
INK2 = (13, 24, 32)
GOLD = (212, 175, 106)
GOLD_SOFT = (190, 158, 105)
IVORY = (244, 239, 229)
MUTED = (150, 165, 170)

_cache = {}

def font(path, size, weight):
    key = (path, size, weight)
    if key not in _cache:
        f = ImageFont.truetype(path, size)
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
        _cache[key] = f
    return _cache[key]


def vgrad(size, top, bottom):
    w, h = size
    base = Image.new('RGB', (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        base.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return base.resize((w, h))


def make_icon():
    S = 800
    img = vgrad((S, S), (18, 32, 42), (6, 11, 15)).convert('RGBA')
    d = ImageDraw.Draw(img)

    # subtle radial glow behind center
    glow = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((140, 140, 660, 660), fill=(212, 175, 106, 26))
    glow = glow.filter(ImageFilter.GaussianBlur(60))
    img = Image.alpha_composite(img, glow)
    d = ImageDraw.Draw(img)

    # gold ring
    d.ellipse((70, 70, 730, 730), outline=GOLD + (255,), width=6)
    d.ellipse((96, 96, 704, 704), outline=GOLD_SOFT + (90,), width=2)

    # corner ticks
    for (x, y, dx, dy) in [(70, 70, 1, 1), (730, 70, -1, 1), (70, 730, 1, -1), (730, 730, -1, -1)]:
        d.line((x, y, x + 46 * dx, y), fill=GOLD + (255,), width=5)
        d.line((x, y, x, y + 46 * dy), fill=GOLD + (255,), width=5)

    # main kanji
    f_big = font(FONT_SERIF, 400, 'Bold')
    d.text((S / 2, 330), '雑', font=f_big, fill=IVORY + (255,), anchor='mm')
    # gold underline bar
    d.rectangle((250, 520, 550, 528), fill=GOLD + (255,))
    # channel name
    f_name = font(FONT_SANS, 62, 'Bold')
    d.text((S / 2, 610), 'ミニ雑学ラボ', font=f_name, fill=IVORY + (255,), anchor='mm')
    f_en = font(FONT_SANS, 30, 'SemiBold')
    d.text((S / 2, 690), 'MINI ZATSUGAKU LAB', font=f_en, fill=GOLD_SOFT + (255,), anchor='mm')

    img.convert('RGB').save(os.path.join(OUT, 'brand_icon.png'))
    print('icon saved')


def make_banner():
    W, H = 2560, 1440
    img = vgrad((W, H), (16, 30, 40), (7, 12, 16)).convert('RGBA')
    d = ImageDraw.Draw(img)

    # faint diagonal hatch pattern on right half
    pat = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pat)
    for x in range(-H, W, 90):
        pd.line((x, H, x + H, 0), fill=(212, 175, 106, 7), width=2)
    img = Image.alpha_composite(img, pat)
    d = ImageDraw.Draw(img)

    # decorative concentric rings right side
    cx, cy = 2050, 720
    for r, alpha in [(420, 26), (340, 34), (260, 46), (180, 70)]:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=GOLD + (alpha,), width=3)
    d.ellipse((cx - 60, cy - 60, cx + 60, cy + 60), fill=GOLD + (200,))

    # left text block (inside 1546x423 safe area)
    x = 500
    f_kick = font(FONT_SANS, 44, 'Bold')
    d.text((x, 560), 'MINI ZATSUGAKU LAB', font=f_kick, fill=GOLD + (255,))
    f_title = font(FONT_SERIF, 190, 'Bold')
    d.text((x, 650), 'ミニ雑学ラボ', font=f_title, fill=IVORY + (255,))
    d.rectangle((x, 900, x + 340, 912), fill=GOLD + (255,))
    f_sub = font(FONT_SANS, 58, 'Medium')
    d.text((x, 960), '40秒でわかる、身近な雑学と歴史', font=f_sub, fill=(205, 212, 210, 255))
    f_en2 = font(FONT_SANS, 36, 'SemiBold')
    d.text((x, 1060), 'Short history & trivia, explained in 40 seconds', font=f_en2, fill=MUTED + (255,))

    # bottom-right small mark
    d.text((W - 500, H - 160), 'AI GENERATED SHORTS', font=font(FONT_SANS, 30, 'SemiBold'),
           fill=MUTED + (180,), anchor='ra')

    img.convert('RGB').save(os.path.join(OUT, 'brand_banner.png'))
    print('banner saved')


if __name__ == '__main__':
    make_icon()
    make_banner()
