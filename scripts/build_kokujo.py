# -*- coding: utf-8 -*-
"""Kokujo / Imperial Palace (Edo-jo) tenshu story: 40 s vertical Shorts diorama.

Six eras on one castle diorama (no sea; garden/moat south, castle keep north):
  1. PROLOGUE : present Higashi-Gyoen garden (hook + loop end state)
  2. EDO_PEAK  : 1607-1638 — ishigaki, tenshu with golden shachi, goten, yagura
  3. FIRE      : 1657 Meireki fire — tenshu burns and collapses to tenshudai
  4. NO_TENSHU : 260 years without tenshu — base + small yagura + town roofs
  5. MEIJI_WAR : weather tower on tenshudai -> Meiji palace -> 1945 air raid
  6. PRESENT   : 1968 Higashi-Gyoen opens (same view as cut1)

Run inside Blender:
  blender -b --factory-startup -P scripts/build_kokujo.py -- --mode build
  blender -b --factory-startup -P scripts/build_kokujo.py -- --mode stills --frames 80,300,500,700,900,1150
  blender -b --factory-startup -P scripts/build_kokujo.py -- --mode render --res 1080x1920 --outdir output/frames_kokujo --samples 12
"""
import math
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
import build_shorts as bs  # noqa: E402
import build_tokyo as bt  # noqa: E402  (people, trees helpers)

FPS = bs.FPS
TOTAL_FRAMES = bs.TOTAL_FRAMES
MB = bs.MeshBuilder
MATS = bs.MATS

# Cut boundaries (frames @30fps) matching make_narration.py CUTS
KOKU_CUTS = {
    'PROLOGUE':  (1, 156,    0.0, 5.2),
    'EDO_PEAK':  (157, 396,  5.2, 13.2),
    'FIRE':      (397, 606, 13.2, 20.2),
    'NO_TENSHU': (607, 816, 20.2, 27.2),
    'MEIJI_WAR': (817, 1044, 27.2, 34.8),
    'PRESENT':   (1045, 1200, 34.8, 40.0),
}

# Geography: castle keep on the north side (y ~7), moat band y ~-1..2,
# garden / promenade toward -y (south). Camera looks north-ish.
MOAT = (-10.0, 10.0, -1.2, 1.6)          # x0, x1, y0, y1 water rect
WALL_Y = 2.1                             # ishigaki curtain wall line
TENSHU_POS = (0.0, 7.4)
GOTEN_POS = (0.0, 4.0)


def demolish(obj, era, start_s, dur_s=0.9):
    """Shrink an already-animated object to nothing (demolition / teardown)."""
    fs = era.cut_start - 1
    f0 = fs + int(round(start_s * FPS))
    f1 = f0 + max(2, int(round(dur_s * FPS)))
    cur = tuple(obj.scale)
    obj.scale = cur
    obj.keyframe_insert('scale', frame=f0)
    obj.scale = (0.001, 0.001, 0.001)
    obj.keyframe_insert('scale', frame=f1)
    obj.scale = cur


# ----------------------------------------------------------------------------
# Materials
# ----------------------------------------------------------------------------
def add_materials():
    extra = {
        # castle stone / plaster / tile
        'castle_stone':  ('#8a8178', 0.95, 0.0, None, 0, 0.30, 8.0, 0.10),
        'castle_stone2': ('#6f6a60', 0.95, 0.0, None, 0, 0.30, 8.0, 0.10),
        'tenshu_white':  ('#ece5d4', 0.80, 0.0, None, 0, 0.22, 7.0, 0.05),
        'tenshu_black':  ('#2e2a26', 0.82, 0.0, None, 0, 0.28, 8.0, 0.06),
        'roof_tile':     ('#3c4a5e', 0.62, 0.15, None, 0, 0.26, 9.0, 0.08),
        'gold':          ('#d9a83f', 0.35, 0.65, None, 0, 0.18, 10.0, 0.04),
        'moat_water':    ('#33505c', 0.22, 0.35, None, 0, 0.0, 1.0, 0.0),
        # fire / ruin
        'fire_glow':     ('#e07020', 0.60, 0.0, '#ff8830', 2.2, 0.30, 5.0, 0.05),
        'smoke':         ('#55504a', 0.95, 0.0, None, 0, 0.30, 4.0, 0.0),
        # 1657 Meireki fire (cut3): flame layers are separate materials so the
        # 'smoke' name from build_shorts (pale puff grey) does not leak in here.
        # AgX washes out strong emission (bright orange turns salmon), so the
        # flames keep moderate emission strengths and saturated emit colours.
        'flame_a':       ('#ffb030', 0.50, 0.0, '#ffb428', 2.2, 0.0, 1.0, 0.0),
        'flame_b':       ('#e84a0a', 0.55, 0.0, '#ff3c00', 1.4, 0.0, 1.0, 0.0),
        'flame_c':       ('#a82408', 0.60, 0.0, '#c82800', 0.9, 0.20, 4.0, 0.0),
        'ember':         ('#ff9a28', 0.50, 0.0, '#ffa030', 2.4, 0.0, 1.0, 0.0),
        # smoke is flat self-lit grey (black base + emission) so the low-poly
        # puffs read as soft billows instead of lit "boulders".
        'smoke_dark':    ('#000000', 1.0, 0.0, '#56524c', 1.0, 0.0, 1.0, 0.0),
        'smoke_pale':    ('#000000', 1.0, 0.0, '#77726b', 1.0, 0.0, 1.0, 0.0),
        'charred':       ('#3a332c', 0.95, 0.0, None, 0, 0.34, 6.0, 0.10),
        'rubble':        ('#6a6258', 0.95, 0.0, None, 0, 0.36, 6.0, 0.10),
        # garden / palace
        'pond_water':    ('#3d6a72', 0.20, 0.40, None, 0, 0.0, 1.0, 0.0),
        'garden_path':   ('#b0a68e', 0.90, 0.0, None, 0, 0.30, 8.0, 0.07),
        'palace_wall':   ('#e6dfcf', 0.82, 0.0, None, 0, 0.20, 7.0, 0.05),
        'palace_roof':   ('#4a5258', 0.68, 0.15, None, 0, 0.24, 10.0, 0.08),
        'weather_brick': ('#9a4a3a', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'weather_pale':  ('#c9b8a0', 0.88, 0.0, None, 0, 0.30, 8.0, 0.08),
        'azalea_pink':   ('#c4486a', 0.80, 0.0, None, 0, 0.30, 8.0, 0.06),
        'flower_white':  ('#e8e2d0', 0.80, 0.0, None, 0, 0.30, 8.0, 0.06),
        'flower_yellow': ('#d8b83a', 0.80, 0.0, None, 0, 0.30, 8.0, 0.06),
        # people
        'coat_red':      ('#7a3b32', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_blue':     ('#3c5a78', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_gray':     ('#5c6066', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_brown':    ('#6b5138', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_green':    ('#47604c', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_black':    ('#2b2d30', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'skin':          ('#e6c3a0', 0.75, 0.0, None, 0, 0.25, 8.0, 0.05),
        'hair':          ('#2c2620', 0.90, 0.0, None, 0, 0.30, 8.0, 0.08),
    }
    for name, args in extra.items():
        if name not in MATS:
            MATS[name] = bs.make_mat(name, *args)


# ----------------------------------------------------------------------------
# Shared stage (land, no sea)
# ----------------------------------------------------------------------------
def ground_box_mb(mat='earth_top', z=0.024):
    mb = MB()
    mb.box(-31.0, 31.0, -24.5, 19.5, -3.0, z, mat)
    return mb


def lawn_patch_mb(cx, cy, w, d):
    mb = MB()
    mb.box(cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, 0.026, 0.034, 'park_grass')
    return mb


def make_bush_mb(seed=0, flower='azalea_pink', r=0.30):
    """Flowering shrub: lumpy leaf mound dotted with small blossoms."""
    rng = random.Random(seed)
    mb = MB()
    mb.ellipsoid(0.0, 0.0, 0.55 * r, 1.0 * r, 0.9 * r, 0.62 * r, 'leaf_mid', seg=8, rings=4)
    mb.ellipsoid(0.55 * r, 0.15 * r, 0.45 * r, 0.62 * r, 0.6 * r, 0.45 * r, 'leaf_dark', seg=7, rings=4)
    mb.ellipsoid(-0.5 * r, -0.1 * r, 0.42 * r, 0.58 * r, 0.55 * r, 0.42 * r, 'leaf_dark', seg=7, rings=4)
    mb.ellipsoid(0.1 * r, -0.35 * r, 0.42 * r, 0.5 * r, 0.45 * r, 0.36 * r, 'leaf_light', seg=7, rings=4)
    for k in range(7):
        a = rng.uniform(0, 6.28)
        rr = rng.uniform(0.15, 0.72) * r
        zz = (0.62 + 0.42 * (1 - (rr / r) ** 2)) * r
        mb.ellipsoid(rr * math.cos(a), rr * math.sin(a) * 0.9, zz,
                     0.14 * r, 0.14 * r, 0.10 * r, flower, seg=5, rings=3)
    return mb


def build_shared_kokujo():
    col = bs.get_collection('00_SHARED')

    def add(name, mb, loc=(0, 0, 0), bevel=0.0):
        me = bs.mb_to_mesh(mb, 'KOKU__' + name)
        ob = bpy.data.objects.new('KOKU__' + name, me)
        col.objects.link(ob)
        ob.location = loc
        if bevel > 0:
            bs.add_bevel(ob, bevel, 1)
        return ob

    mb = MB()
    mb.box(-120, 120, -120, 120, bs.TABLE_Z - 0.25, bs.TABLE_Z, 'table_slate')
    add('Table', mb)
    mb = MB()
    mb.box(-31.5, 31.5, -25.0, 20.0, -3.62, -0.78, 'wood_walnut')
    add('Plinth', mb, bevel=0.05)
    # base earth block under the diorama ground
    mb = MB()
    mb.box(-31.0, 31.0, -24.5, 19.5, -0.9, -0.05, 'earth_mid')
    add('EarthBase', mb)
    return col


# ----------------------------------------------------------------------------
# Castle props
# ----------------------------------------------------------------------------
def make_moat_mb():
    """Inner-moat water band + low stone curbs along both long edges."""
    x0, x1, y0, y1 = MOAT
    mb = MB()
    mb.box(x0, x1, y0, y1, -0.02, 0.012, 'moat_water')
    for yy in (y0, y1):
        mb.box(x0 - 0.15, x1 + 0.15, yy - 0.09, yy + 0.09, 0.0, 0.10, 'castle_stone2')
    return mb


def make_ishigaki_mb(x0, x1, y, h=0.85, mat='castle_stone'):
    """Curtain wall along x at fixed y: battered stone segments + coping."""
    mb = MB()
    n = max(3, int((x1 - x0) / 1.4))
    for i in range(n):
        xa = x0 + (x1 - x0) * i / n
        xb = x0 + (x1 - x0) * (i + 1) / n
        xc = (xa + xb) / 2
        hh = h * (0.94 + 0.06 * math.sin(i * 2.3))
        mb.box(xa, xb, y - 0.22, y + 0.22, 0.0, hh, mat if i % 2 == 0 else 'castle_stone2')
        mb.box(xa, xb, y - 0.26, y + 0.26, hh, hh + 0.07, 'castle_stone2')
    return mb


def make_tenshudai_mb(w=4.8, d=3.8, h=1.05):
    """Stone podium the tenshu stands on (rebuilt by Kaga after 1657)."""
    mb = MB()
    mb.box(-w / 2, w / 2, -d / 2, d / 2, 0.0, h * 0.55, 'castle_stone2')
    mb.box(-w / 2 + 0.18, w / 2 - 0.18, -d / 2 + 0.18, d / 2 - 0.18, h * 0.55, h, 'castle_stone')
    # stair hint on the south face
    mb.box(-0.4, 0.4, -d / 2 - 0.05, -d / 2 + 0.15, 0.0, h * 0.5, 'castle_stone2')
    return mb


def _tier(mb, w, d, z0, h, wall, frame, roof, trim_z=None):
    """One tenshu tier: plaster body + dark corner frames + tiled roof."""
    mb.box(-w / 2, w / 2, -d / 2, d / 2, z0, z0 + h, wall)
    # dark timber frame strips at corners + mid
    t = 0.07
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.box(sx * w / 2 - t / 2 if sx > 0 else -w / 2 - t / 2,
                   sx * w / 2 + t / 2 if sx > 0 else -w / 2 + t / 2,
                   sy * d / 2 - t / 2 if sy > 0 else -d / 2 - t / 2,
                   sy * d / 2 + t / 2 if sy > 0 else -d / 2 + t / 2,
                   z0, z0 + h, frame)
    # horizontal band at top of body
    mb.box(-w / 2 - 0.02, w / 2 + 0.02, -d / 2 - 0.02, d / 2 + 0.02, z0 + h - 0.09, z0 + h, frame)
    # roof: shallow pyramid approximated by 4 slanted quads -> use gable twice? use slab + skirt
    rw, rd = w + 0.55, d + 0.55
    mb.box(-rw / 2, rw / 2, -rd / 2, rd / 2, z0 + h, z0 + h + 0.16, roof)
    # upturned eave hint: thin dark strip under roof edge
    mb.box(-rw / 2 - 0.05, rw / 2 + 0.05, -rd / 2 - 0.05, rd / 2 + 0.05, z0 + h - 0.03, z0 + h + 0.02, frame)
    return z0 + h + 0.16


def make_tenshu_mb(wall='tenshu_white', frame='tenshu_black', roof='roof_tile', burnt=False):
    """Five-tier tenshu silhouette with golden shachi on top."""
    mb = MB()
    # stone podium
    mb.box(-1.9, 1.9, -1.6, 1.6, 0.0, 0.35, 'castle_stone2')
    tiers = [(3.3, 2.7, 0.95), (2.75, 2.25, 0.85), (2.2, 1.8, 0.75),
             (1.7, 1.4, 0.65), (1.25, 1.05, 0.6)]
    z = 0.35
    for i, (w, d, h) in enumerate(tiers):
        z = _tier(mb, w, d, z, h, wall, frame, roof)
    # top finial + two golden shachi
    mb.cyl_z(0, 0, z, 0.05, 0.35, 'gold', seg=6)
    mb.obox(0.0, 0.55, z + 0.55, 0.10, 0.34, 0.5, 'gold', rot=0.0)
    mb.obox(0.0, -0.55, z + 0.55, 0.10, 0.34, 0.5, 'gold', rot=0.0)
    mb.obox(0.0, 0.0, z + 0.35, 0.5, 0.12, 0.22, 'gold', rot=0.0, zc=z + 0.62)
    return mb


def make_yagura_mb(wall='tenshu_white', frame='tenshu_black', roof='roof_tile', scale=1.0):
    """Small two-tier turret (Sangari-yagura style)."""
    mb = MB()
    mb.box(-0.55 * scale, 0.55 * scale, -0.5 * scale, 0.5 * scale, 0.0, 0.3 * scale, 'castle_stone2')
    z = 0.3 * scale
    z = _tier(mb, 1.15 * scale, 1.0 * scale, z, 0.7 * scale, wall, frame, roof)
    z = _tier(mb, 0.85 * scale, 0.75 * scale, z, 0.55 * scale, wall, frame, roof)
    mb.cyl_z(0, 0, z, 0.04 * scale, 0.22 * scale, 'gold', seg=6)
    return mb


def make_goten_mb(w=7.0, d=2.0, h=0.75):
    """Honmaru goten: long white hall, dark hipped roof, engawa strip."""
    mb = MB()
    mb.box(-w / 2, w / 2, -d / 2, d / 2, 0.0, h, 'tenshu_white')
    # engawa (veranda) on south face
    mb.box(-w / 2 + 0.2, w / 2 - 0.2, -d / 2 - 0.35, -d / 2, 0.0, 0.28, 'timber_mid')
    # roof with overhang
    mb.gable(-w / 2 - 0.35, w / 2 + 0.35, -d / 2 - 0.45, d / 2 + 0.45,
             h, 0.5, 'palace_roof', 'tenshu_white', ridge='x', ov=0.1, ovy=0.08)
    # window strip
    for i in range(6):
        wx = -w / 2 + 0.8 + i * (w - 1.6) / 5
        mb.box(wx - 0.18, wx + 0.18, -d / 2 - 0.02, -d / 2 + 0.02, 0.3, 0.62, 'window_dark')
    return mb


def make_weather_tower_mb():
    """1882-1920s: 5-storey brick weather-observation tower on tenshudai."""
    mb = MB()
    w, d, h = 0.85, 0.85, 2.3
    mb.box(-w / 2, w / 2, -d / 2, d / 2, 0.0, h, 'weather_brick')
    # pale string courses
    for i in range(1, 5):
        z = h * i / 5
        mb.box(-w / 2 - 0.04, w / 2 + 0.04, -d / 2 - 0.04, d / 2 + 0.04, z - 0.05, z + 0.02, 'weather_pale')
    # window slits per floor, 4 sides
    for fl in range(5):
        z0 = h * fl / 5 + 0.15
        for side, (x0, x1, y0, y1) in {
            'S': (-0.07, 0.07, -d / 2 - 0.03, -d / 2 + 0.01),
            'N': (-0.07, 0.07, d / 2 - 0.01, d / 2 + 0.03),
            'E': (w / 2 - 0.01, w / 2 + 0.03, -0.07, 0.07),
            'W': (-w / 2 - 0.03, -w / 2 + 0.01, -0.07, 0.07)}.items():
            mb.box(x0, x1, y0, y1, z0, z0 + 0.28, 'window_dark')
    # top cabin + small dome
    mb.box(-0.42, 0.42, -0.42, 0.42, h, h + 0.3, 'weather_pale')
    mb.cyl_z(0, 0, h + 0.3, 0.3, 0.12, 'roof_charcoal', seg=8)
    return mb


def make_palace_block_mb(w=3.6, d=2.4, h=1.5, rng=None):
    """Meiji-era palace block: plaster walls + dark tile hip roof."""
    mb = MB()
    mb.box(-w / 2, w / 2, -d / 2, d / 2, 0.0, h, 'palace_wall')
    mb.gable(-w / 2 - 0.15, w / 2 + 0.15, -d / 2 - 0.15, d / 2 + 0.15,
             h, 0.55, 'palace_roof', 'palace_wall', ridge='x', ov=0.08, ovy=0.06)
    for i in range(4):
        wx = -w / 2 + 0.6 + i * (w - 1.2) / 3
        mb.box(wx - 0.16, wx + 0.16, -d / 2 - 0.02, -d / 2 + 0.02, 0.35, h - 0.25, 'window_dark')
    return mb


def make_fire_mb():
    """Glow + smoke column props for the 1657 fire / 1945 raid."""
    glow = MB()
    for i in range(5):
        x = -0.9 + i * 0.45
        glow.box(x - 0.22, x + 0.22, -0.5 + (i % 2) * 0.3, -0.5 + (i % 2) * 0.3 + 0.5,
                 0.0, 0.5 + 0.3 * (i % 3), 'fire_glow')
    smoke = MB()
    for i in range(4):
        s = 0.35 + i * 0.22
        smoke.box(-s / 2 + i * 0.06, s / 2 + i * 0.06, -s / 2, s / 2,
                  0.5 + i * 0.5, 0.5 + i * 0.5 + 0.4, 'smoke')
    return glow, smoke


def make_rubble_mb(seed=0):
    rng = random.Random(seed)
    mb = MB()
    for i in range(7):
        x = rng.uniform(-0.5, 0.5)
        y = rng.uniform(-0.4, 0.4)
        s = rng.uniform(0.10, 0.28)
        mb.box(x - s, x + s, y - s, y + s, 0.0, s * 1.6, 'rubble')
    return mb


def make_pine_mb():
    """Garden pine: trunk + flattened dark-green crown."""
    mb = MB()
    mb.cyl_z(0, 0, 0.0, 0.05, 0.5, 'timber_dark', seg=6)
    mb.ellipsoid(0, 0, 0.75, 0.42, 0.42, 0.30, 'leaf_dark', seg=8, rings=4)
    mb.ellipsoid(0.18, 0.1, 0.95, 0.28, 0.28, 0.20, 'leaf_mid', seg=7, rings=3)
    return mb


def _people(era, rng, spots, prefix='Person', z=0.05, birth0=0.3):
    bt.add_people(era, rng, spots, prefix=prefix, z=z, birth0=birth0)


# ----------------------------------------------------------------------------
# Era builders
# ----------------------------------------------------------------------------
def _castle_core(era, rng, tenshu=True, burnt=False, yagura_n=3, wall_mat='castle_stone', instant=False):
    """Shared castle assembly: moat, walls, tenshudai+tenshu/goten/yagura."""
    era.add('Moat', make_moat_mb(), instant=True)
    era.add('Wall_F', make_ishigaki_mb(-6.8, 6.8, WALL_Y + 0.55, h=0.8),
            instant=instant, birth=0.1, dur=0.5, style='grow_x')
    era.add('Wall_W', make_ishigaki_mb_side(WALL_Y + 0.55, 8.8, -6.95, 1),
            instant=instant, birth=0.15, dur=0.5, style='grow_y')
    era.add('Wall_E', make_ishigaki_mb_side(WALL_Y + 0.55, 8.8, 6.95, -1),
            instant=instant, birth=0.2, dur=0.5, style='grow_y')
    era.add('Tenshudai', make_tenshudai_mb(), loc=(TENSHU_POS[0], TENSHU_POS[1], 0.0), instant=instant,
            birth=0.2, dur=0.7, style='uniform')
    if tenshu:
        if burnt:
            tmb = make_tenshu_mb(wall='charred', frame='charred', roof='charred')
        else:
            tmb = make_tenshu_mb()
        era.add('Tenshu', tmb, loc=(TENSHU_POS[0], TENSHU_POS[1], 1.05),
                instant=instant, birth=0.5, dur=0.9, style='uniform')
    # goten only in the glory era; later eras get palace blocks or nothing
    era.add('Goten', make_goten_mb(), loc=(GOTEN_POS[0], GOTEN_POS[1], 0.0),
            instant=instant, birth=0.45, dur=0.6, style='uniform')
    yag_pos = [(-4.6, 5.0), (4.6, 5.0), (-4.6, 8.6)]
    for i, (x, y) in enumerate(yag_pos[:yagura_n]):
        ymb = make_yagura_mb(scale=rng.uniform(0.9, 1.15))
        era.add(f'Yagura_{i}', ymb, loc=(x, y, 0.0), rot_z=rng.uniform(-0.08, 0.08),
                instant=instant, birth=0.7 + i * 0.15, dur=0.5, style='uniform')
    # pines inside the bailey
    for i, (x, y) in enumerate(((-6.0, 9.0), (6.0, 9.0), (-7.2, 4.6), (7.2, 4.6))):
        pmb = make_pine_mb()
        era.add(f'Pine_{i}', pmb, loc=(x, y, 0.02), rot_z=rng.uniform(0, 6.28),
                instant=instant, birth=1.0 + i * 0.1, dur=0.4, style='uniform')
    return era


def make_ishigaki_mb_side(y0, y1, x, direction):
    """Curtain wall along y at fixed x."""
    mb = MB()
    n = max(3, int((y1 - y0) / 1.4))
    for i in range(n):
        ya = y0 + (y1 - y0) * i / n
        yb = y0 + (y1 - y0) * (i + 1) / n
        hh = 0.8 * (0.94 + 0.06 * math.sin(i * 1.7))
        mb.box(x - 0.22, x + 0.22, ya, yb, 0.0, hh,
               'castle_stone' if i % 2 == 0 else 'castle_stone2')
        mb.box(x - 0.26, x + 0.26, ya, yb, hh, hh + 0.07, 'castle_stone2')
    return mb


def _garden(era, rng):
    """Present-day Higashi-Gyoen garden. Cut1 and cut6 share this exact layout so the loop matches:
    two ponds, crossing paths, 26 trees, 6 pines, flowering shrubs, palace blocks and offices."""
    grng = random.Random(1968)
    era.add('Ground', ground_box_mb('park_grass'), instant=True)

    # lawn patches (south half)
    for i, (cx, cy, w, d) in enumerate(((-6, -6.5, 8, 5), (5, -7.0, 9, 5),
                                        (-1, -4.0, 10, 4), (8, -3.5, 5, 3),
                                        (-9.0, -9.2, 5, 2.6), (1.5, -10.0, 8, 2.4))):
        era.add(f'Lawn_{i}', lawn_patch_mb(cx, cy, w, d), instant=True)
    # main pond (west) + small east pond
    pond = MB()
    pond.box(-7.5, -3.5, -7.5, -4.5, 0.02, 0.05, 'pond_water')
    pond.box(-8.0, -3.0, -8.0, -4.0, 0.02, 0.045, 'pond_water')
    pond.box(-6.8, -4.2, -7.9, -5.9, 0.02, 0.05, 'pond_water')
    era.add('Pond', pond, instant=False, birth=0.15, dur=0.6, style='grow_xy')
    pond2 = MB()
    pond2.box(4.4, 7.6, -5.1, -4.3, 0.02, 0.045, 'pond_water')
    pond2.box(4.9, 6.7, -5.45, -4.05, 0.02, 0.05, 'pond_water')
    era.add('Pond2', pond2, instant=False, birth=0.20, dur=0.6, style='grow_xy')
    # paths: approach walk + crossing walk
    path = MB()
    path.box(-1.2, 1.2, -9.6, -1.5, 0.03, 0.05, 'garden_path')
    path.box(-9.6, 9.6, -6.55, -5.95, 0.03, 0.048, 'garden_path')
    era.add('Path', path, instant=False, birth=0.2, dur=0.6, style='grow_y')

    # moat + stone walls (still present inside the palace grounds)
    era.add('Moat', make_moat_mb(), instant=True)
    era.add('Wall_F', make_ishigaki_mb(-6.8, 6.8, WALL_Y + 0.55, h=0.8),
            instant=False, birth=0.1, dur=0.5, style='grow_x')
    era.add('Wall_W', make_ishigaki_mb_side(WALL_Y + 0.55, 8.8, -6.95, 1),
            instant=False, birth=0.15, dur=0.5, style='grow_y')
    era.add('Wall_E', make_ishigaki_mb_side(WALL_Y + 0.55, 8.8, 6.95, -1),
            instant=False, birth=0.2, dur=0.5, style='grow_y')
    # tenshudai remains (visible low stone base, no tenshu) — subtle hero
    era.add('Tenshudai', make_tenshudai_mb(), loc=(TENSHU_POS[0], TENSHU_POS[1], 0.0), instant=False,
            birth=0.4, dur=0.7, style='uniform')

    # trees scattered through the garden (kept off the paths and ponds)
    def _free(x, y, trees):
        if abs(x) < 1.9:
            return False
        if -8.5 < x < -2.9 and -6.4 < y < -3.3:
            return False
        if 4.0 < x < 8.0 and -5.7 < y < -3.9:
            return False
        return all((x - tx) ** 2 + (y - ty) ** 2 > 2.5 ** 2 for tx, ty in trees)

    trees = []
    tries = 0
    while len(trees) < 26 and tries < 4000:
        tries += 1
        x = grng.uniform(-11.6, 11.6)
        y = grng.uniform(-10.3, -1.7)
        if _free(x, y, trees):
            trees.append((x, y))
    for i, (x, y) in enumerate(trees):
        tmb = bt.make_tree_tokyo_mb(leaf=('leaf_dark', 'leaf_mid', 'leaf_light')[i % 3],
                                     trunk_h=grng.uniform(0.55, 0.9),
                                     crown_r=grng.uniform(0.32, 0.50))
        era.add(f'Tree_{i}', tmb, loc=(x, y, 0.03), rot_z=grng.uniform(0, 6.28),
                instant=False, birth=0.45 + i * 0.045, dur=0.45, style='uniform')
    # pines near the walls
    for i, (x, y) in enumerate(((-6.0, 9.0), (6.0, 9.0), (-7.4, 4.4), (7.4, 4.4),
                                (-7.6, 7.0), (7.6, 7.0))):
        era.add(f'Pine_{i}', make_pine_mb(), loc=(x, y, 0.02), rot_z=grng.uniform(0, 6.28),
                instant=False, birth=0.8 + i * 0.08, dur=0.4, style='uniform')
    # flowering shrubs along the walks, pond rims and lawn edges
    for i, (x, y, r) in enumerate((
            (-2.2, -2.2, 0.30), (-1.9, -4.5, 0.26), (2.0, -3.0, 0.32), (2.2, -5.8, 0.26),
            (2.1, -8.0, 0.30), (-2.3, -7.2, 0.28), (-3.3, -2.0, 0.26), (3.4, -2.1, 0.30),
            (-8.6, -3.5, 0.28), (-8.4, -6.7, 0.26), (-4.0, -7.1, 0.24), (4.3, -3.7, 0.28),
            (8.6, -2.6, 0.30), (9.8, -5.2, 0.26), (-10.2, -2.0, 0.28), (10.6, -8.6, 0.30),
            (-5.6, -9.8, 0.26), (5.2, -9.9, 0.28))):
        bmb = make_bush_mb(seed=300 + i, flower=('azalea_pink', 'flower_white', 'flower_yellow')[i % 3], r=r)
        era.add(f'Bush_{i}', bmb, loc=(x, y, 0.03), rot_z=grng.uniform(0, 6.28),
                instant=False, birth=0.9 + i * 0.03, dur=0.35, style='grow_z')

    # palace-side low buildings at the back (Sanno storage / palace hint)
    for i, (x, y, w, d, h) in enumerate((
            (-4.5, 11.5, 3.2, 1.8, 1.2), (4.8, 11.8, 3.6, 2.0, 1.3))):
        bmb = make_palace_block_mb(w=w, d=d, h=h)
        era.add(f'Palace_{i}', bmb, loc=(x, y, 0.02), rot_z=grng.uniform(-0.04, 0.04),
                instant=False, birth=0.9 + i * 0.15, dur=0.6, style='uniform')
    # a couple of modern-ish blocks far back (imperial household offices hint)
    for i, (x, w, h) in enumerate(((-8.5, 2.2, 2.2), (8.0, 2.4, 2.6))):
        bmb = bs.make_block_mb(w=w, d=1.8, h=h, wall=('bld_white', 'concrete_light')[i],
                               win='window_cool', accent='roof_gray', floors=2,
                               cols_s=2, cols_e=2, rng=random.Random(700 + i),
                               shopfront=False, roofbox=True, sign=False, glass_band=False)
        era.add(f'Office_{i}', bmb, loc=(x, 14.0, 0.02), rot_z=grng.uniform(-0.05, 0.05),
                instant=False, birth=1.1 + i * 0.15, dur=0.6, style='uniform')

    spots = []
    while len(spots) < 12:
        x = rng.uniform(-10, 10)
        y = rng.uniform(-9.5, -2.6)
        if abs(x) < 1.6 or (-8.5 < x < -2.9 and -6.4 < y < -3.3) or (4.0 < x < 8.0 and -5.7 < y < -3.9):
            continue
        spots.append((x, y))
    _people(era, rng, spots, birth0=1.2)


def build_prologue():
    """Cut1: present Higashi-Gyoen — lawn, ponds, trees, palace blocks."""
    fs, fe = KOKU_CUTS['PROLOGUE'][:2]
    era = bs.Era('PROLOGUE', '01_Present_Prologue', [(fs, fe)], cut_start_for_pops=fs)
    _garden(era, random.Random(1968))
    era.finalize()
    return era


def build_edo_peak():
    """Cut2: 1607-1638 glory — tenshu with golden shachi over the bailey."""
    fs, fe = KOKU_CUTS['EDO_PEAK'][:2]
    era = bs.Era('EDO_PEAK', '02_Edo_Peak', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(1638)
    era.add('Ground', ground_box_mb('earth_top'), instant=True)
    _castle_core(era, rng, tenshu=True, yagura_n=3)
    # packed-earth apron in front of the wall
    apr = MB()
    apr.box(-7.0, 7.0, -1.2, WALL_Y - 0.1, 0.02, 0.045, 'garden_path')
    era.add('Apron', apr, instant=False, birth=0.3, dur=0.5, style='grow_x')
    spots = []
    for i in range(7):
        spots.append((rng.uniform(-5, 5), rng.uniform(-0.8, 1.4)))
    _people(era, rng, spots, birth0=1.6)
    era.finalize()
    return era


# ----------------------------------------------------------------------------
# Cut3 (1657 Meireki fire) props & animation helpers
# ----------------------------------------------------------------------------
def make_flame_mb(w=1.0, h=1.0, seed=0):
    """Low-poly flame cluster: bright yellow core, orange body, deep-red tongues."""
    rng = random.Random(seed)
    mb = MB()
    # body + side licks
    mb.ellipsoid(0.0, 0.0, 0.52 * h, 0.40 * w, 0.36 * w, 0.60 * h, 'flame_b', seg=8, rings=5)
    mb.ellipsoid(-0.34 * w, 0.05 * w, 0.46 * h, 0.20 * w, 0.18 * w, 0.34 * h, 'flame_b', seg=7, rings=4)
    mb.ellipsoid(0.34 * w, -0.03 * w, 0.42 * h, 0.18 * w, 0.17 * w, 0.30 * h, 'flame_b', seg=7, rings=4)
    # deep-red tongues on top
    mb.ellipsoid(0.10 * w + rng.uniform(-0.04, 0.04) * w, 0.02 * w, 1.08 * h, 0.22 * w, 0.20 * w, 0.42 * h,
                 'flame_c', seg=7, rings=4)
    mb.ellipsoid(-0.22 * w, -0.04 * w, 0.92 * h, 0.16 * w, 0.15 * w, 0.30 * h, 'flame_c', seg=7, rings=4)
    # bright core on the camera-facing (-y) side
    mb.ellipsoid(-0.04 * w, -0.16 * w, 0.40 * h, 0.20 * w, 0.16 * w, 0.34 * h, 'flame_a', seg=7, rings=4)
    mb.ellipsoid(0.10 * w, -0.14 * w, 0.66 * h, 0.12 * w, 0.10 * w, 0.24 * h, 'flame_a', seg=6, rings=3)
    return mb


def make_puff_mb(mat='smoke_dark'):
    """Lumpy smoke billow: three overlapping low-poly ellipsoids."""
    mb = MB()
    mb.ellipsoid(0.0, 0.0, 0.0, 0.50, 0.48, 0.42, mat, seg=8, rings=4)
    mb.ellipsoid(0.20, 0.06, 0.12, 0.34, 0.32, 0.30, mat, seg=8, rings=4)
    mb.ellipsoid(-0.22, -0.05, -0.05, 0.30, 0.30, 0.28, mat, seg=8, rings=4)
    return mb


def clean_keys(keys):
    """Sort by frame and drop duplicates (the later value wins)."""
    out = []
    for fr, val in sorted(keys, key=lambda k: k[0]):
        if out and out[-1][0] == fr:
            out[-1] = (fr, val)
        else:
            out.append((fr, val))
    return out


def key_flame(ob, fs, t_birth, t_end=7.0, seed=0, wob=0.20, fade_in=0.28, fade_out=0.22, cut_len=7.0):
    """Flicker: hidden until t_birth, blooms in, wobbles, fades out after t_end."""
    rng = random.Random(seed)
    fe_cut = fs + int(round(cut_len * FPS))
    fb = fs + int(round(t_birth * FPS))
    f_end = fs + int(round(t_end * FPS))
    keys = [(fs - 1, (0.001, 0.001, 0.001)), (fb, (0.001, 0.001, 0.001))]
    f1 = min(f_end, fb + max(3, int(round(fade_in * FPS))))
    keys.append((f1, (1.04, 1.04, 1.16)))
    f = f1
    while True:
        nf = f + rng.randint(3, 6)
        if nf >= f_end or nf >= fe_cut + 2:
            break
        f = nf
        s = rng.uniform(1.0 - wob, 1.0 + wob)
        sz = rng.uniform(1.0 - wob * 1.4, 1.0 + wob * 1.5)
        keys.append((f, (s, s, sz)))
    if f_end <= fe_cut + 2:
        keys.append((f_end, (0.96, 0.96, 1.05)))
        keys.append((f_end + max(3, int(round(fade_out * FPS))), (0.001, 0.001, 0.001)))
    else:
        keys.append((fe_cut + 4, (0.98, 0.98, 0.72)))
    bs.key_scale(ob, clean_keys(keys), interp='BEZIER')


def add_flame(era, name, loc, w, h, t_birth, t_end=7.0, seed=0, cut_len=7.0, wob=0.20):
    mb = make_flame_mb(w, h, seed=seed)
    ob = era.add(name, mb, loc=loc, rot_z=0.0, instant=True)
    key_flame(ob, era.cut_start, t_birth, t_end=t_end, seed=seed * 7 + 3, cut_len=cut_len, wob=wob)
    return ob


def add_puff(era, name, mat, loc, t_birth, rise, drift, s_end, life=3.2, seed=0, squash=0.9, cut_len=7.0):
    """Smoke puff: blooms while rising, then hangs/drifts for the rest of the cut."""
    fs = era.cut_start
    rng = random.Random(seed)
    mb = make_puff_mb(mat)
    ob = era.add(name, mb, loc=loc, rot_z=rng.uniform(0, 6.28), instant=True)
    fb = fs + int(round(t_birth * FPS))
    f_cut = fs + int(round(cut_len * FPS)) + 4
    f_fe = min(fb + max(6, int(round(life * FPS))), f_cut)
    sx = s_end * rng.uniform(0.86, 1.14)
    sy = s_end * rng.uniform(0.86, 1.14)
    sz = s_end * squash * rng.uniform(0.86, 1.14)
    grow_f = max(4, int(round((f_fe - fb) * 0.5)))
    x0, y0, z0 = loc
    dx, dy = drift
    bs.key_scale(ob, clean_keys([
        (fs - 1, (0.001, 0.001, 0.001)), (fb, (0.001, 0.001, 0.001)),
        (fb + grow_f, (0.60 * sx, 0.60 * sy, 0.60 * sz)),
        (f_fe, (sx, sy, sz)), (f_cut, (1.12 * sx, 1.12 * sy, 1.08 * sz))]), interp='BEZIER')
    bs.key_axis(ob, 0, clean_keys([(fs - 1, x0), (fb, x0), (f_cut, x0 + dx)]),
                interp='BEZIER', auto_clamped=True)
    bs.key_axis(ob, 1, clean_keys([(fs - 1, y0), (fb, y0), (f_cut, y0 + dy)]),
                interp='BEZIER', auto_clamped=True)
    bs.key_axis(ob, 2, clean_keys([(fs - 1, z0), (fb, z0),
                                   (fb + int((f_fe - fb) * 0.40), z0 + 0.46 * rise),
                                   (fb + int((f_fe - fb) * 0.82), z0 + 0.92 * rise),
                                   (f_cut, z0 + rise * 1.10)]),
                interp='BEZIER', auto_clamped=True)
    return ob


def add_ember(era, name, loc, t_birth, dx, dy, apex, z_end, size, flight=1.1, seed=0):
    """Emissive spark/debris chip: thrown out, arcs up, then falls and burns out."""
    fs = era.cut_start
    rng = random.Random(seed)
    x0, y0, z0 = loc
    mb = MB()
    mb.box(-size / 2, size / 2, -size / 2, size / 2, 0.0, size, 'ember')
    ob = era.add(name, mb, loc=loc, rot_z=rng.uniform(0, 3.14), instant=True)
    fb = fs + int(round(t_birth * FPS))
    f1 = fb + max(5, int(round(flight * FPS)))
    fmid = fb + int((f1 - fb) * 0.42)
    bs.key_axis(ob, 0, [(fs - 1, x0), (fb, x0), (fmid, x0 + 0.62 * dx), (f1, x0 + dx)],
                interp='BEZIER', auto_clamped=True)
    bs.key_axis(ob, 1, [(fs - 1, y0), (fb, y0), (fmid, y0 + 0.62 * dy), (f1, y0 + dy)],
                interp='BEZIER', auto_clamped=True)
    bs.key_axis(ob, 2, [(fs - 1, z0), (fb, z0), (fmid, z0 + apex), (f1, z_end)],
                interp='BEZIER', auto_clamped=True)
    bs.key_scale(ob, clean_keys([(fs - 1, (0.001,) * 3), (fb, (0.001,) * 3), (fb + 2, (1.0,) * 3),
                                 (fmid, (1.0, 1.0, 0.85)), (f1 - 3, (0.75, 0.75, 0.55)),
                                 (f1, (0.001,) * 3)]), interp='BEZIER')
    return ob


def topple(obj, era, start_s, dur_s=0.58, tilt=0.17):
    """Crumbling collapse: the tower sinks into its base while leaning slightly."""
    fs = era.cut_start - 1
    f0 = fs + int(round(start_s * FPS))
    f1 = f0 + max(3, int(round(dur_s * FPS)))
    fm = f0 + int((f1 - f0) * 0.45)
    b = tuple(obj.scale)
    bs.key_scale(obj, [(f0, b), (fm, (b[0] * 1.06, b[1] * 1.06, b[2] * 0.58)),
                       (f1, (b[0] * 0.90, b[1] * 0.90, 0.001))], interp='BEZIER')
    obj.rotation_euler[1] = 0.0
    obj.keyframe_insert('rotation_euler', index=1, frame=f0)
    obj.rotation_euler[1] = tilt * 0.35
    obj.keyframe_insert('rotation_euler', index=1, frame=fm)
    obj.rotation_euler[1] = tilt
    obj.keyframe_insert('rotation_euler', index=1, frame=f1)
    ad = obj.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path == 'rotation_euler' and fc.array_index == 1:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'BEZIER'
                    kp.handle_left_type = 'AUTO_CLAMPED'
                    kp.handle_right_type = 'AUTO_CLAMPED'
                fc.update()


def _people_static(era, rng, spots, prefix='Person', z=0.05):
    """People already standing when the cut opens (same rng draws as bt.add_people)."""
    coats = ['coat_red', 'coat_blue', 'coat_gray', 'coat_brown', 'coat_green',
             'coat_black', 'coat_blue', 'coat_gray']
    meshes = {}
    for i, (x, y) in enumerate(spots):
        coat = coats[i % len(coats)]
        if coat not in meshes:
            meshes[coat] = bs.mb_to_mesh(bt.make_person_mb(coat), f'{era.key}__VAR_person_{coat}')
        sc = rng.uniform(0.85, 1.1)
        era.add_instance(f'{prefix}_{i:02d}', meshes[coat], loc=(x, y, z),
                         rot_z=rng.uniform(0, 6.28), scale=(sc, sc, sc), instant=True)


def build_fire():
    """Cut3: 1657 Meireki fire — the 1638 keep catches fire and collapses onto its base.

    Opens on the exact end state of EDO_PEAK (same seed/rng draws, instant=True),
    so the cut continues the castle instead of rebuilding it.
    """
    fs, fe = KOKU_CUTS['FIRE'][:2]
    era = bs.Era('FIRE', '03_1657_Fire', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(1638)
    era.add('Ground', ground_box_mb('earth_top'), instant=True)
    _castle_core(era, rng, tenshu=True, yagura_n=3, instant=True)
    apr = MB()
    apr.box(-7.0, 7.0, -1.2, WALL_Y - 0.1, 0.02, 0.045, 'garden_path')
    era.add('Apron', apr, instant=True)
    spots = [(rng.uniform(-5, 5), rng.uniform(-0.8, 1.4)) for _ in range(7)]
    _people_static(era, rng, spots)
    tenshu = bpy.data.objects.get('FIRE__Tenshu')
    goten = bpy.data.objects.get('FIRE__Goten')
    yagura_rl = bpy.data.objects.get('FIRE__Yagura_2')

    TX, TY = TENSHU_POS
    GX, GY = GOTEN_POS
    COLLAPSE_T = 3.55
    COLLAPSE_D = 0.58

    # --- flames on the keep: ignition at the lower tiers, climbing to the top ---
    tenshu_flames = [
        ('Fl_T1a', TX - 1.25, TY - 1.42, 1.58, 0.52, 0.88, 0.95, 3.76),
        ('Fl_T1b', TX + 1.28, TY - 1.42, 1.62, 0.56, 0.92, 1.15, 3.78),
        ('Fl_T2a', TX - 0.62, TY - 1.22, 2.48, 0.58, 0.95, 1.35, 3.82),
        ('Fl_T2b', TX + 0.85, TY - 1.22, 2.44, 0.52, 0.82, 1.50, 3.84),
        ('Fl_T2W', TX - 1.72, TY - 0.70, 2.42, 0.46, 0.74, 1.70, 3.84),
        ('Fl_T3a', TX + 0.08, TY - 1.02, 3.40, 0.56, 0.95, 1.80, 3.88),
        ('Fl_T3b', TX - 0.92, TY - 0.98, 3.36, 0.44, 0.72, 1.95, 3.88),
        ('Fl_T3E', TX + 1.25, TY - 0.68, 3.36, 0.42, 0.70, 2.10, 3.88),
        ('Fl_T4a', TX + 0.42, TY - 0.86, 4.22, 0.50, 0.86, 2.20, 3.92),
        ('Fl_T4b', TX - 0.52, TY - 0.84, 4.22, 0.42, 0.70, 2.35, 3.92),
        ('Fl_T5a', TX - 0.02, TY - 0.70, 4.98, 0.52, 0.92, 2.45, 3.96),
        ('Fl_T5b', TX + 0.34, TY - 0.66, 5.20, 0.38, 0.66, 2.60, 3.96),
        ('Fl_T1W', TX - 1.74, TY - 0.05, 1.58, 0.42, 0.74, 1.90, 3.76),
        ('Fl_T1E', TX + 1.74, TY - 0.05, 1.62, 0.42, 0.74, 2.05, 3.78),
    ]
    # --- flames on the goten roof (fire arrives from the city side first) ---
    goten_flames = [
        ('Fl_Ga', GX - 2.40, GY - 0.50, 0.92, 0.52, 0.82, 0.45, 2.78),
        ('Fl_Gb', GX + 0.25, GY - 0.55, 0.96, 0.56, 0.90, 0.60, 2.82),
        ('Fl_Gc', GX + 2.50, GY - 0.50, 0.94, 0.50, 0.84, 0.75, 2.86),
        ('Fl_Gd', GX - 1.25, GY - 0.20, 1.10, 0.46, 0.74, 0.95, 2.80),
        ('Fl_Ge', GX + 1.35, GY - 0.18, 1.10, 0.46, 0.74, 1.10, 2.84),
        ('Fl_Gf', GX + 3.25, GY + 0.05, 1.08, 0.40, 0.64, 1.25, 2.88),
    ]
    # --- flames on the rear-left yagura (the two front turrets survive) ---
    yagura_flames = [
        ('Fl_Ya', -4.42, 7.98, 0.95, 0.36, 0.60, 1.75, 3.00),
        ('Fl_Yb', -4.80, 8.08, 1.36, 0.32, 0.52, 1.95, 3.02),
        ('Fl_Yc', -4.62, 8.12, 1.98, 0.30, 0.55, 2.15, 3.04),
    ]
    # --- bursts at the moment of collapse ---
    burst_flames = [
        ('Fl_Burst0', TX, TY - 1.15, 1.25, 1.30, 2.00, 3.62, 4.46),
        ('Fl_Burst1', TX - 1.35, TY - 1.05, 1.25, 0.85, 1.25, 3.80, 4.34),
        ('Fl_Burst2', TX + 1.30, TY - 1.05, 1.25, 0.90, 1.30, 3.92, 4.40),
    ]
    # --- aftermath: the keep keeps burning on its base + fallen stones ---
    heap_flames = [
        ('Fl_Ha', TX - 0.95, TY - 0.95, 1.86, 0.56, 0.95, 4.00, 7.0),
        ('Fl_Hb', TX + 0.92, TY - 1.05, 1.90, 0.62, 1.02, 4.10, 7.0),
        ('Fl_Hc', TX + 0.05, TY - 1.15, 2.00, 0.72, 1.16, 4.24, 7.0),
        ('Fl_Hd', TX + 1.38, TY - 1.55, 1.07, 0.44, 0.68, 4.18, 7.0),
        ('Fl_He', TX - 1.52, TY - 1.45, 1.07, 0.42, 0.64, 4.30, 7.0),
        ('Fl_Hf', TX + 0.55, TY - 1.45, 1.08, 0.40, 0.60, 4.40, 7.0),
        # low fires on the burnt goten and the burnt yagura
        ('Fl_Gh1', GX - 1.60, GY - 0.55, 0.44, 0.40, 0.62, 3.24, 7.0),
        ('Fl_Gh2', GX + 0.30, GY - 0.62, 0.44, 0.44, 0.68, 3.30, 7.0),
        ('Fl_Gh3', GX + 1.90, GY - 0.45, 0.44, 0.38, 0.58, 3.36, 7.0),
        ('Fl_Yd', -4.55, 8.20, 0.34, 0.30, 0.46, 3.38, 7.0),
    ]
    for i, (nm, x, y, z, w, h, tb, te) in enumerate(tenshu_flames + goten_flames + yagura_flames
                                                   + burst_flames + heap_flames):
        add_flame(era, nm, (x, y, z), w, h, tb, t_end=te, seed=20 + i)

    # --- teardown of the wooden structures ---
    if goten:
        demolish(goten, era, 2.78, dur_s=0.50)
    if yagura_rl:
        demolish(yagura_rl, era, 3.02, dur_s=0.42)
    if tenshu:
        topple(tenshu, era, COLLAPSE_T, dur_s=COLLAPSE_D, tilt=0.17)

    # --- burnt remains ---
    gb = MB()
    gb.box(-2.6, 2.6, -0.8, 0.8, 0.0, 0.36, 'charred')
    gb.box(-2.8, 2.8, -0.9, 0.9, 0.36, 0.44, 'charred')
    gb.box(-1.9, -1.3, 0.1, 0.75, 0.44, 0.62, 'charred')
    gb.box(-0.9, 0.3, -0.8, -0.25, 0.44, 0.66, 'charred')
    gb.box(1.4, 2.0, 0.15, 0.75, 0.44, 0.58, 'charred')
    gb.obox(-0.4, -0.4, 0.44, 1.9, 0.16, 0.12, 'charred', rot=0.35)
    gb.obox(1.1, 0.3, 0.46, 1.6, 0.15, 0.11, 'charred', rot=-0.5)
    era.add('BurntGoten', gb, loc=(GX, GY, 0.0), instant=False, birth=3.22, dur=0.3, style='uniform')

    yb = MB()
    yb.box(-0.48, 0.48, -0.42, 0.42, 0.0, 0.42, 'charred')
    yb.box(-0.3, 0.22, -0.26, 0.28, 0.42, 0.62, 'charred')
    era.add('BurntYagura', yb, loc=(-4.6, 8.6, 0.0), instant=False, birth=3.36, dur=0.3, style='uniform')

    hb = MB()
    hb.box(-1.25, 1.25, -0.95, 0.95, 0.0, 0.42, 'charred')
    hb.box(-0.95, 0.75, -0.72, 0.62, 0.42, 0.74, 'charred')
    hb.box(-0.35, 0.55, -0.4, 0.36, 0.74, 1.02, 'charred')
    hb.box(-1.6, -1.15, -0.5, 0.35, 0.0, 0.30, 'charred')
    hb.box(1.1, 1.55, 0.2, 0.8, 0.0, 0.34, 'charred')
    hb.obox(-0.2, -0.5, 0.42, 2.3, 0.17, 0.13, 'charred', rot=0.28)
    hb.obox(0.7, 0.1, 0.72, 1.5, 0.14, 0.12, 'charred', rot=-0.62)
    hb.obox(-0.6, 0.3, 0.74, 1.1, 0.13, 0.11, 'charred', rot=1.1)
    # the two golden shachi lie fallen on the heap
    hb.ellipsoid(0.86, -0.62, 0.72, 0.11, 0.26, 0.13, 'gold', seg=7, rings=4)
    hb.ellipsoid(-0.92, -0.35, 0.66, 0.11, 0.24, 0.12, 'gold', seg=7, rings=4)
    era.add('BurntTenshu', hb, loc=(TX, TY, 1.05), instant=False,
            birth=COLLAPSE_T + 0.46, dur=0.34, style='uniform')

    # rubble on the tenshudai top and around its foot
    for i in range(5):
        rmb = make_rubble_mb(seed=100 + i)
        x = TX + rng.uniform(-2.3, 2.3)
        y = TY + rng.uniform(-1.8, 1.8)
        on_top = abs(x) < 2.2 and abs(y - TY) < 1.7
        era.add(f'Rubble_{i}', rmb, loc=(x, y, 1.05 if on_top else 0.02), rot_z=rng.uniform(0, 3),
                instant=False, birth=4.02 + i * 0.06, dur=0.3, style='uniform')

    # --- embers thrown out by the collapse ---
    emb = random.Random(1657)
    for i in range(18):
        x0 = TX + emb.uniform(-1.1, 1.1)
        y0 = TY + emb.uniform(-1.0, 0.5)
        z0 = emb.uniform(2.2, 4.6)
        dx = emb.uniform(-2.8, 3.2)
        dy = emb.uniform(-3.0, -0.6)
        apex = emb.uniform(0.9, 2.6)
        z_end = emb.uniform(0.06, 1.3)
        add_ember(era, f'Ember_{i:02d}', (x0, y0, z0), COLLAPSE_T + emb.uniform(0.02, 0.55),
                  dx, dy, apex, z_end, emb.uniform(0.07, 0.14), flight=emb.uniform(0.9, 1.5), seed=i)
    # slow sparks rising from the burning keep (during and after the collapse)
    for i in range(20):
        if i < 8:
            tb = emb.uniform(1.3, 3.4)
            x0 = TX + emb.uniform(-0.7, 0.7); y0 = TY - 0.75 + emb.uniform(-0.3, 0.3)
            z0 = emb.uniform(2.4, 5.0); apex = emb.uniform(1.4, 2.8)
        else:
            tb = emb.uniform(4.3, 6.4)
            x0 = TX + emb.uniform(-1.0, 1.0); y0 = TY - 0.9 + emb.uniform(-0.3, 0.3)
            z0 = emb.uniform(2.0, 2.5); apex = emb.uniform(1.6, 3.0)
        add_ember(era, f'Spark_{i:02d}', (x0, y0, z0), tb, emb.uniform(-0.7, 0.9), emb.uniform(-0.5, 0.3),
                  apex, z0 + apex * 0.85, emb.uniform(0.055, 0.10), flight=emb.uniform(1.3, 1.8), seed=100 + i)

    # --- smoke: keep plume, goten / yagura smoke, then the big plume off the ruin ---
    srng = random.Random(16570)
    puff_id = [0]

    def puff(mat, x, y, z, tb, rise, dx, dy, s_end, life, squash=0.9):
        i = puff_id[0]
        puff_id[0] += 1
        add_puff(era, f'Smoke_{i:02d}', mat, (x, y, z), tb, rise, (dx, dy), s_end,
                 life=life, seed=500 + i, squash=squash)

    # keep top plume while it stands (1.25 s -> collapse): dense, overlapping
    tb = 1.25
    k = 0
    while tb <= 3.56:
        puff('smoke_pale' if k % 4 == 0 else 'smoke_dark',
             TX + srng.uniform(-0.3, 0.35), TY - 0.35 + srng.uniform(-0.25, 0.25), srng.uniform(5.05, 5.3),
             tb, srng.uniform(1.5, 2.1), srng.uniform(1.1, 1.7), srng.uniform(-0.7, -0.3),
             srng.uniform(1.15, 1.55), life=srng.uniform(2.8, 3.4))
        tb += 0.22
        k += 1
    # west side of the keep
    tb = 1.62
    while tb <= 3.5:
        puff('smoke_dark', TX + srng.uniform(-1.9, -1.2), TY - 0.9 + srng.uniform(-0.3, 0.3),
             srng.uniform(2.5, 3.2), tb, srng.uniform(2.4, 3.1), srng.uniform(1.6, 2.2),
             srng.uniform(-0.8, -0.3), srng.uniform(1.25, 1.65), life=srng.uniform(2.7, 3.3))
        tb += 0.32
    # goten fire smoke
    for ex in (-2.2, 0.5, 2.6):
        tb = 0.62 + srng.uniform(0.0, 0.25)
        while tb <= 2.95:
            puff(('smoke_dark', 'smoke_pale')[srng.randint(0, 1)],
                 GX + ex + srng.uniform(-0.35, 0.35), GY - 0.45 + srng.uniform(-0.25, 0.25),
                 srng.uniform(1.0, 1.25), tb, srng.uniform(1.7, 2.3), srng.uniform(1.0, 1.5),
                 srng.uniform(-0.5, -0.2), srng.uniform(0.85, 1.15), life=srng.uniform(2.4, 3.0), squash=0.8)
            tb += srng.uniform(0.30, 0.38)
    # main plume off the collapsed keep (dense column to the end of the cut)
    tb = 3.95
    while tb <= 6.88:
        puff(('smoke_pale' if srng.random() < 0.4 else 'smoke_dark'),
             TX + srng.uniform(-0.5, 0.55), TY - 0.9 + srng.uniform(-0.3, 0.3), srng.uniform(2.0, 2.3),
             tb, srng.uniform(3.1, 4.1), srng.uniform(1.2, 2.0), srng.uniform(-0.8, -0.35),
             srng.uniform(1.4, 1.95), life=2.8, squash=0.9)
        tb += srng.uniform(0.19, 0.24)
    # side smoke of the ruin
    for ex in (-1.15, 1.15):
        tb = 4.2 + srng.uniform(0.0, 0.2)
        while tb <= 6.8:
            puff('smoke_dark', TX + ex + srng.uniform(-0.25, 0.25), TY - 0.8 + srng.uniform(-0.2, 0.2),
                 srng.uniform(1.6, 1.95), tb, srng.uniform(2.6, 3.3), srng.uniform(1.2, 1.8),
                 srng.uniform(-0.6, -0.2), srng.uniform(1.05, 1.45), life=2.6)
            tb += srng.uniform(0.30, 0.36)
    era.finalize()
    return era


def build_no_tenshu():
    """Cut4: 260 years without tenshu — base, small yagura, town roofs."""
    fs, fe = KOKU_CUTS['NO_TENSHU'][:2]
    era = bs.Era('NO_TENSHU', '04_No_Tenshu', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(1700)
    era.add('Ground', ground_box_mb('earth_top'), instant=True)
    era.add('Moat', make_moat_mb(), instant=True)
    era.add('Wall_F', make_ishigaki_mb(-6.8, 6.8, WALL_Y + 0.55, h=0.8),
            instant=False, birth=0.1, dur=0.5, style='grow_x')
    era.add('Wall_W', make_ishigaki_mb_side(WALL_Y + 0.55, 8.8, -6.95, 1),
            instant=False, birth=0.15, dur=0.5, style='grow_y')
    era.add('Wall_E', make_ishigaki_mb_side(WALL_Y + 0.55, 8.8, 6.95, -1),
            instant=False, birth=0.2, dur=0.5, style='grow_y')
    era.add('Tenshudai', make_tenshudai_mb(), loc=(TENSHU_POS[0], TENSHU_POS[1], 0.0), instant=False,
            birth=0.25, dur=0.6, style='uniform')
    # two modest yagura remain; the skyline stays empty
    for i, (x, y) in enumerate(((-4.6, 5.0), (4.6, 5.0))):
        ymb = make_yagura_mb(scale=0.85)
        era.add(f'Yagura_{i}', ymb, loc=(x, y, 0.0), instant=False,
                birth=0.6 + i * 0.15, dur=0.5, style='uniform')
    for i, (x, y) in enumerate(((-6.0, 9.0), (6.0, 9.0))):
        era.add(f'Pine_{i}', make_pine_mb(), loc=(x, y, 0.02), rot_z=rng.uniform(0, 6.28),
                instant=False, birth=0.9 + i * 0.1, dur=0.4, style='uniform')
    # sparse town rooftops south of the moat (outside the castle)
    for i in range(8):
        x = -11.0 + i * 3.0 + rng.uniform(-0.6, 0.6)
        y = -5.5 - rng.uniform(0.0, 2.5)
        hmb = bs.make_house_mb(wall=('plaster_cream', 'bld_sand', 'plaster_white')[i % 3],
                               roof=('roof_thatch', 'roof_brown', 'roof_gray')[i % 3],
                               trim='timber_dark', w=rng.uniform(0.9, 1.2),
                               d=rng.uniform(0.8, 1.1), h=rng.uniform(0.5, 0.65),
                               rh=rng.uniform(0.35, 0.5), two_story=False, farm=True,
                               win_mat='window_dark')
        era.add(f'Town_{i}', hmb, loc=(x, y, 0.02), rot_z=rng.uniform(-0.1, 0.1),
                instant=False, birth=0.8 + i * 0.12, dur=0.5, style='uniform')
    spots = []
    for i in range(6):
        spots.append((rng.uniform(-8, 8), rng.uniform(-4.5, -2.8)))
    _people(era, rng, spots, birth0=1.8)
    era.finalize()
    return era


def build_meiji_war():
    """Cut5: weather tower on the tenshudai -> tower gone, Meiji palace blocks on the bailey ->
    1945 air raid burns the palace only; the stone tenshudai stays empty."""
    fs, fe = KOKU_CUTS['MEIJI_WAR'][:2]
    CUT_LEN = (fe - fs + 1) / FPS
    era = bs.Era('MEIJI_WAR', '05_Meiji_War', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(1945)
    # static castle frame (no pop-in at the cut open)
    era.add('Ground', ground_box_mb('earth_top'), instant=True)
    era.add('Moat', make_moat_mb(), instant=True)
    era.add('Wall_F', make_ishigaki_mb(-6.8, 6.8, WALL_Y + 0.55, h=0.8), instant=True)
    era.add('Wall_W', make_ishigaki_mb_side(WALL_Y + 0.55, 8.8, -6.95, 1), instant=True)
    era.add('Wall_E', make_ishigaki_mb_side(WALL_Y + 0.55, 8.8, 6.95, -1), instant=True)
    era.add('Tenshudai', make_tenshudai_mb(), loc=(TENSHU_POS[0], TENSHU_POS[1], 0.0), instant=True)
    # two surviving turrets set back at the rear corners (bailey stays clear for the palace)
    for i, (x, y) in enumerate(((-5.7, 8.6), (5.7, 8.6))):
        era.add(f'Yagura_{i}', make_yagura_mb(scale=0.85), loc=(x, y, 0.0), instant=True)
    for i, (x, y) in enumerate(((-6.3, 9.7), (6.3, 9.7))):
        era.add(f'Pine_{i}', make_pine_mb(), loc=(x, y, 0.02), rot_z=rng.uniform(0, 6.28), instant=True)

    # 0.3s: brick weather tower rises on the empty tenshudai ("明治になると天守台に観測塔")
    wt = era.add('WeatherTower', make_weather_tower_mb(),
                 loc=(TENSHU_POS[0], TENSHU_POS[1], 1.05), instant=False,
                 birth=0.30, dur=0.55, style='grow_z')

    # 1.5s: Meiji palace blocks rise on the bailey IN FRONT of the podium, not on it
    #       (wings y 3.50-5.20, front hall y 3.28-4.83; tenshudai foot starts at y 5.5)
    palace_objs = []
    for i, (x, y, w, d, h) in enumerate((
            (-4.3, 4.35, 3.0, 1.7, 1.25), (4.3, 4.35, 3.0, 1.7, 1.25),
            (0.0, 4.05, 3.2, 1.55, 0.95))):
        bmb = make_palace_block_mb(w=w, d=d, h=h)
        palace_objs.append(era.add(f'Palace_{i}', bmb, loc=(x, y, 0.0),
                                   rot_z=rng.uniform(-0.04, 0.04), instant=False,
                                   birth=1.50 + i * 0.14, dur=0.55, style='grow_z'))
    # tower comes down during "その後は宮殿が置かれ" (1.80-2.82s), well before the air raid
    demolish(wt, era, 1.95, dur_s=0.45)

    # --- 1945 air raid: flames on the palace roofs (local 2.95s onward) ---
    roof_flames = [
        ('Fl_Pa', -5.30, 4.05, 1.08, 0.58, 0.86, 2.96, 3.80),
        ('Fl_Pb', -4.30, 3.80, 1.22, 0.66, 0.98, 3.05, 3.84),
        ('Fl_Pc', -3.30, 4.02, 1.10, 0.56, 0.84, 3.12, 3.84),
        ('Fl_Pd', 3.30, 4.02, 1.10, 0.58, 0.88, 3.00, 3.92),
        ('Fl_Pe', 4.30, 3.88, 1.20, 0.66, 0.96, 3.08, 3.94),
        ('Fl_Pf', 5.30, 4.05, 1.08, 0.54, 0.82, 3.16, 3.92),
        ('Fl_Pg', -0.90, 3.62, 0.86, 0.52, 0.78, 3.20, 4.02),
        ('Fl_Ph', 0.05, 3.58, 0.90, 0.58, 0.86, 3.28, 4.02),
        ('Fl_Pi', 0.95, 3.62, 0.86, 0.50, 0.76, 3.34, 4.02),
    ]
    burst_flames = [
        ('Fl_Ba', -4.3, 3.70, 0.55, 1.25, 1.55, 3.50, 4.36),
        ('Fl_Bb', 4.3, 3.70, 0.55, 1.25, 1.55, 3.60, 4.40),
        ('Fl_Bc', 0.0, 3.45, 0.45, 1.15, 1.35, 3.70, 4.44),
    ]
    heap_flames = [
        ('Fl_Ha', -5.00, 4.05, 0.24, 0.50, 0.72, 3.96, CUT_LEN + 1.0),
        ('Fl_Hb', -4.20, 3.70, 0.28, 0.56, 0.82, 4.06, CUT_LEN + 1.0),
        ('Fl_Hc', -3.40, 4.00, 0.24, 0.48, 0.70, 4.14, CUT_LEN + 1.0),
        ('Fl_Hd', 3.40, 4.00, 0.24, 0.50, 0.72, 4.02, CUT_LEN + 1.0),
        ('Fl_He', 4.20, 3.70, 0.28, 0.58, 0.86, 4.10, CUT_LEN + 1.0),
        ('Fl_Hf', 5.00, 4.05, 0.24, 0.48, 0.68, 4.20, CUT_LEN + 1.0),
        ('Fl_Hg', -0.85, 3.48, 0.20, 0.48, 0.70, 4.10, CUT_LEN + 1.0),
        ('Fl_Hh', 0.05, 3.42, 0.22, 0.52, 0.76, 4.22, CUT_LEN + 1.0),
        ('Fl_Hi', 0.95, 3.48, 0.20, 0.46, 0.66, 4.30, CUT_LEN + 1.0),
    ]
    for i, (nm, x, y, z, w, h, tb, te) in enumerate(roof_flames + burst_flames + heap_flames):
        add_flame(era, nm, (x, y, z), w, h, tb, t_end=te, seed=60 + i, cut_len=CUT_LEN)

    # --- teardown: the three palace blocks collapse onto the bailey (podium untouched) ---
    for i, p in enumerate(palace_objs):
        topple(p, era, 3.45 + i * 0.10, dur_s=0.55, tilt=(0.05, -0.05, 0.03)[i])

    # --- charred remains of the palace (born under the burst flames) ---
    burnt = []
    for i, (x, y, w, d, h) in enumerate((
            (-4.3, 4.35, 3.0, 1.7, 1.25), (4.3, 4.35, 3.0, 1.7, 1.25),
            (0.0, 4.05, 3.2, 1.55, 0.95))):
        gb = MB()
        gb.box(-w / 2 + 0.1, w / 2 - 0.1, -d / 2 + 0.05, d / 2 - 0.05, 0.0, 0.26, 'charred')
        gb.box(-w / 2 + 0.45, w / 2 - 0.55, -d / 2 + 0.15, d / 2 - 0.2, 0.26, 0.34, 'charred')
        gb.box(-0.55, 0.35, -0.3, 0.25, 0.34, 0.5, 'charred')
        gb.obox(-0.9, -0.35, 0.32, 1.2, 0.13, 0.1, 'charred', rot=0.32)
        gb.obox(0.8, 0.2, 0.34, 1.0, 0.12, 0.1, 'charred', rot=-0.55)
        gb.box(w / 2 - 0.5, w / 2 - 0.05, -0.35, 0.4, 0.0, 0.42, 'charred')
        era.add(f'BurntPalace_{i}', gb, loc=(x, y, 0.0), rot_z=rng.uniform(-0.04, 0.04),
                instant=False, birth=3.72 + i * 0.10, dur=0.36, style='grow_y')
        burnt.append((x, y))

    # rubble scattered over the bailey (kept off the podium)
    for i in range(7):
        rmb = make_rubble_mb(seed=200 + i)
        x = rng.uniform(-6.0, 6.0)
        y = rng.uniform(2.9, 5.15)
        era.add(f'Rubble_{i}', rmb, loc=(x, y, 0.03), rot_z=rng.uniform(0, 3),
                instant=False, birth=3.95 + i * 0.08, dur=0.32, style='grow_y')

    # --- embers thrown out by the collapse ---
    emb = random.Random(19450)
    for i in range(18):
        bx, by = burnt[i % 3]
        x0 = bx + emb.uniform(-1.2, 1.2)
        y0 = by + emb.uniform(-0.6, 0.5)
        z0 = emb.uniform(0.8, 1.6)
        dx = emb.uniform(-2.4, 2.4)
        dy = emb.uniform(-2.6, -0.4)
        apex = emb.uniform(0.7, 2.0)
        z_end = emb.uniform(0.05, 0.9)
        add_ember(era, f'Ember_{i:02d}', (x0, y0, z0), 3.50 + emb.uniform(0.0, 0.55),
                  dx, dy, apex, z_end, emb.uniform(0.07, 0.13), flight=emb.uniform(0.9, 1.45), seed=i)
    # slow sparks rising from the burning palace (during and after the collapse)
    for i in range(18):
        bx, by = burnt[i % 3]
        if i < 8:
            tb = emb.uniform(3.05, 3.9)
            z0 = emb.uniform(1.2, 1.55); apex = emb.uniform(1.1, 2.2)
        else:
            tb = emb.uniform(4.3, 6.8)
            z0 = emb.uniform(0.45, 0.7); apex = emb.uniform(1.5, 2.8)
        add_ember(era, f'Spark_{i:02d}', (bx + emb.uniform(-1.1, 1.1), by - 0.2 + emb.uniform(-0.4, 0.3), z0),
                  tb, emb.uniform(-0.7, 0.9), emb.uniform(-0.5, 0.3), apex, z0 + apex * 0.85,
                  emb.uniform(0.055, 0.095), flight=emb.uniform(1.3, 1.8), seed=100 + i)

    # --- smoke: roof fires -> burning palace -> three plumes rising over the ruins ---
    srng = random.Random(19451)
    puff_id = [0]

    def puff(mat, x, y, z, tb, rise, dx, dy, s_end, life, squash=0.9):
        i = puff_id[0]
        puff_id[0] += 1
        add_puff(era, f'Smoke_{i:02d}', mat, (x, y, z), tb, rise, (dx, dy), s_end,
                 life=life, seed=700 + i, squash=squash, cut_len=CUT_LEN)

    for (bx, by) in burnt:
        # roof-fire smoke while the block still stands
        tb = 3.08 + srng.uniform(0.0, 0.2)
        while tb <= 3.55:
            puff(('smoke_dark', 'smoke_pale')[srng.randint(0, 1)],
                 bx + srng.uniform(-0.5, 0.5), by - 0.3 + srng.uniform(-0.2, 0.2),
                 srng.uniform(1.3, 1.55), tb, srng.uniform(1.5, 2.0), srng.uniform(0.8, 1.2),
                 srng.uniform(-0.5, -0.2), srng.uniform(0.8, 1.05), life=srng.uniform(2.2, 2.7), squash=0.82)
            tb += srng.uniform(0.20, 0.26)
        # main plume off the burning ruin to the end of the cut
        tb = 3.98 + srng.uniform(0.0, 0.15)
        while tb <= 6.92:
            puff(('smoke_pale' if srng.random() < 0.36 else 'smoke_dark'),
                 bx + srng.uniform(-0.55, 0.55), by - 0.35 + srng.uniform(-0.25, 0.25),
                 srng.uniform(0.55, 0.85), tb, srng.uniform(2.5, 3.4), srng.uniform(0.9, 1.6),
                 srng.uniform(-0.7, -0.3), srng.uniform(0.98, 1.38), life=2.8, squash=0.88)
            tb += srng.uniform(0.20, 0.26)

    spots = []
    for i in range(6):
        spots.append((rng.uniform(-6.0, 6.0), rng.uniform(-4.4, -2.8)))
    _people(era, rng, spots, birth0=1.2)
    era.finalize()
    return era


def build_present_final():
    """Cut6: 1968 Higashi-Gyoen opens — same garden as the prologue (shared layout, loop)."""
    fs, fe = KOKU_CUTS['PRESENT'][:2]
    era = bs.Era('PRESENT', '06_Present_Final', [(fs, fe)], cut_start_for_pops=fs)
    _garden(era, random.Random(2026))
    era.finalize()
    return era


# ----------------------------------------------------------------------------
# Camera poses: (t, az_deg, el_deg, dist, tx, ty, tz, fx, fy, fz, fstop)
# Loop: cut6 end pose == cut1 start pose.
# ----------------------------------------------------------------------------
CUT_POSES_KOKUJO = {
    # cut1: wide over the garden -> push toward the castle walls
    'cut1': ((1, 156), [
        (0.00, 12.0, 50.0, 78.0, 0.0, 5.0, 0.5, 0.0, 5.5, 0.8, 0.68),
        (0.16, 8.0, 44.0, 66.0, 0.0, 4.5, 0.5, 0.0, 5.0, 0.8, 0.60),
        (0.50, 4.0, 38.0, 56.0, 0.0, 4.0, 0.5, 0.0, 5.0, 0.8, 0.55),
        (1.00, -2.0, 34.0, 48.0, 0.0, 4.5, 0.5, 0.0, 6.0, 1.0, 0.52),
    ], 'smooth'),
    # cut2: keep pushing toward the tenshu (glory era)
    'cut2': ((157, 396), [
        (0.00, -2.0, 34.0, 48.0, 0.0, 4.5, 0.5, 0.0, 6.0, 1.0, 0.52),
        (0.55, -6.0, 30.0, 42.0, 0.0, 5.5, 0.6, 0.0, 7.0, 1.5, 0.50),
        (1.00, -8.0, 27.0, 38.0, 0.0, 6.0, 0.6, 0.0, 7.4, 2.5, 0.48),
    ], 'smooth'),
    # cut3: hold near the burning tenshu, slight drift
    'cut3': ((397, 606), [
        (0.00, -8.0, 27.0, 38.0, 0.0, 6.0, 0.6, 0.0, 7.4, 2.5, 0.48),
        (1.00, -12.0, 30.0, 42.0, -0.5, 5.8, 0.5, -0.5, 7.0, 2.0, 0.50),
    ], 'smooth'),
    # cut4: pull back high — the empty skyline + town
    'cut4': ((607, 816), [
        (0.00, -12.0, 30.0, 42.0, -0.5, 5.8, 0.5, -0.5, 7.0, 2.0, 0.50),
        (1.00, 10.0, 46.0, 66.0, 0.0, 4.5, 0.5, 0.0, 5.5, 0.8, 0.62),
    ], 'smooth'),
    # cut5: drift down toward tenshudai / weather tower
    'cut5': ((817, 1044), [
        (0.00, 10.0, 46.0, 66.0, 0.0, 4.5, 0.5, 0.0, 5.5, 0.8, 0.62),
        (0.60, 2.0, 36.0, 50.0, 0.0, 5.5, 0.5, 0.0, 6.5, 1.0, 0.54),
        (1.00, -4.0, 32.0, 44.0, 0.0, 6.0, 0.5, 0.0, 7.0, 1.2, 0.50),
    ], 'smooth'),
    # cut6: pull back out to the garden = cut1 start pose
    'cut6': ((1045, 1200), [
        (0.00, -4.0, 32.0, 44.0, 0.0, 6.0, 0.5, 0.0, 7.0, 1.2, 0.50),
        (0.55, 6.0, 42.0, 60.0, 0.0, 5.0, 0.5, 0.0, 5.5, 0.8, 0.60),
        (0.85, 11.0, 48.0, 72.0, 0.0, 5.0, 0.5, 0.0, 5.0, 0.8, 0.66),
        (1.00, 12.0, 50.0, 78.0, 0.0, 5.0, 0.5, 0.0, 5.5, 0.8, 0.68),
    ], 'smooth'),
}

ERA_GRADE = {
    1:    dict(sun_e=4.4, sun_c=(1.0, 0.72, 0.48), bg=(0.040, 0.046, 0.034, 1.0), bg_s=0.56),
    157:  dict(sun_e=5.0, sun_c=(1.0, 0.80, 0.55), bg=(0.050, 0.040, 0.026, 1.0), bg_s=0.55),
    397:  dict(sun_e=4.4, sun_c=(1.0, 0.62, 0.38), bg=(0.055, 0.030, 0.020, 1.0), bg_s=0.58),
    607:  dict(sun_e=4.6, sun_c=(0.88, 0.84, 0.70), bg=(0.036, 0.036, 0.034, 1.0), bg_s=0.56),
    817:  dict(sun_e=5.0, sun_c=(0.96, 0.86, 0.66), bg=(0.034, 0.036, 0.040, 1.0), bg_s=0.58),
    1045: dict(sun_e=4.4, sun_c=(1.0, 0.72, 0.48), bg=(0.040, 0.046, 0.034, 1.0), bg_s=0.56),
}


def setup_era_grading():
    sun = bpy.data.objects.get('Key_Sun_Warm')
    world = bpy.context.scene.world
    bg = world.node_tree.nodes.get('Background') if world and world.use_nodes else None
    for f in sorted(ERA_GRADE):
        g = ERA_GRADE[f]
        if sun:
            sun.data.energy = g['sun_e']
            sun.data.color = g['sun_c']
            sun.data.keyframe_insert('energy', frame=f)
            sun.data.keyframe_insert('color', frame=f)
        if bg:
            bg.inputs[0].default_value = g['bg']
            bg.inputs[1].default_value = g['bg_s']
            bg.inputs[0].keyframe_insert('default_value', frame=f)
            bg.inputs[1].keyframe_insert('default_value', frame=f)
    if sun:
        sun.data.keyframe_insert('energy', frame=1200)
        sun.data.keyframe_insert('color', frame=1200)
    if bg:
        bg.inputs[0].keyframe_insert('default_value', frame=1200)
        bg.inputs[1].keyframe_insert('default_value', frame=1200)
    if sun:
        bs.set_fcurve_interp(sun.data, 'LINEAR')
    if bg:
        bs.set_fcurve_interp(world.node_tree, 'LINEAR')


def build_all_kokujo(res=(1080, 1920), samples=12):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bs.SCENE = bpy.context.scene
    bs.SCENE.name = 'Kokujo_Shorts'
    random.seed(1657)
    bs.init_materials()
    bt.add_materials()
    add_materials()
    bs.setup_render_settings(res[0], res[1], samples)
    bs.setup_world_and_lights()
    setup_era_grading()
    build_shared_kokujo()
    eras = [build_prologue(), build_edo_peak(), build_fire(),
            build_no_tenshu(), build_meiji_war(), build_present_final()]
    bs.CUT_POSES = CUT_POSES_KOKUJO
    cam = bs.setup_camera()
    bs.SCENE.frame_set(1)
    n_obj = len(bpy.data.objects)
    n_mesh = len(bpy.data.meshes)
    n_mat = len(bpy.data.materials)
    tris = 0
    for me in bpy.data.meshes:
        try:
            tris += sum(max(1, len(p.vertices) - 2) for p in me.polygons)
        except Exception:
            pass
    stats = {'build_seconds': round(time.time() - t0, 2), 'objects': n_obj, 'meshes': n_mesh,
             'materials': n_mat, 'triangles_estimate': tris}
    print('[KOKUJO] BUILD STATS', stats)
    if '--save-blend' in sys.argv:
        out = os.path.join(bs.ROOT_DIR, 'output', 'kokujo_diorama.blend')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=out)
        print('[KOKUJO] saved', out)
    return eras, cam, stats


def render_frames(args):
    res = tuple(int(v) for v in args.res.split('x'))
    outdir = args.outdir
    os.makedirs(outdir, exist_ok=True)
    scene = bs.SCENE
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    frames = list(range(args.start, args.end + 1, args.step))
    t0 = time.time()
    for i, f in enumerate(frames):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(outdir, f'{args.prefix}{f:04d}.png')
        bpy.ops.render.render(write_still=True)
        if (i + 1) % 20 == 0:
            el = time.time() - t0
            print(f'[KOKUJO] rendered {i + 1}/{len(frames)} frames, {el:.0f}s elapsed', flush=True)
    print(f'[KOKUJO] DONE {len(frames)} frames in {time.time() - t0:.0f}s -> {outdir}')


def render_stills(args):
    res = tuple(int(v) for v in args.res.split('x'))
    outdir = args.outdir
    os.makedirs(outdir, exist_ok=True)
    scene = bs.SCENE
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    frames = [int(v) for v in args.frames.split(',') if v.strip()]
    for f in frames:
        scene.frame_set(f)
        scene.render.filepath = os.path.join(outdir, f'preview_{f:04d}.png')
        bpy.ops.render.render(write_still=True)
        print(f'[KOKUJO] still {f} -> {scene.render.filepath}', flush=True)


def parse_args():
    import argparse
    ap = argparse.ArgumentParser(description='Build / render the Kokujo diorama in Blender 4.5.')
    ap.add_argument('--mode', choices=['build', 'info', 'stills', 'render'], default='build')
    ap.add_argument('--res', default='1080x1920')
    ap.add_argument('--samples', type=int, default=None)
    ap.add_argument('--frames', default='80,300,500,700,900,1100')
    ap.add_argument('--start', type=int, default=1)
    ap.add_argument('--end', type=int, default=1200)
    ap.add_argument('--step', type=int, default=1)
    ap.add_argument('--outdir', default=os.path.join(bs.ROOT_DIR, 'output', 'frames_kokujo'))
    ap.add_argument('--prefix', default='frame_')
    ap.add_argument('--blend', default=os.path.join(bs.ROOT_DIR, 'output', 'kokujo_diorama.blend'))
    ap.add_argument('--overwrite', action='store_true')
    ap.add_argument('--save-blend', action='store_true')
    return ap.parse_args(sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else ap.parse_args([])


def main():
    args = parse_args()
    if args.mode == 'info':
        print('[KOKUJO] script loaded; run with --mode build/stills/render')
        return
    samples = args.samples
    if samples is None:
        samples = 12 if args.mode == 'render' else 4
    eras, cam, stats = build_all_kokujo(res=tuple(int(v) for v in args.res.split('x')), samples=samples)
    if args.mode == 'stills':
        render_stills(args)
    elif args.mode == 'render':
        render_frames(args)


if __name__ == '__main__':
    main()
