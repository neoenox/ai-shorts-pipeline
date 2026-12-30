# -*- coding: utf-8 -*-
"""Yokohama / Minato Mirai waterfront: 40 s vertical Shorts diorama (Blender 4.5).

Six eras on one Yokohama-bay diorama (sea toward -y, inland toward +y;
x runs west->east along the waterfront):
  1. PROLOGUE   : present Minato Mirai skyline (hook + loop end state)
  2. OPENING    : 1859 — a ~100-house village, one wooden pier, few boats
  3. MEIJI      : silk-export port — warehouses, brick customs warehouse, pier
  4. QUAKE      : 1923 quake damage -> postwar US military seizure
  5. INDUSTRIAL : shipyard + freight yard + warehouses (pre-MM21 waterfront)
  6. PRESENT    : 1983 MM21 start -> 1993 Landmark Tower -> present skyline

Run inside Blender:
  blender -b --factory-startup -P scripts/build_yokohama.py -- --mode build
  blender -b --factory-startup -P scripts/build_yokohama.py -- --mode stills --frames 80,300,500,700,900,1150
  blender -b --factory-startup -P scripts/build_yokohama.py -- --mode render --res 1080x1920 --outdir output/frames_yokohama --samples 12
"""
import math
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
import build_shorts as bs  # noqa: E402
import build_tokyo as bt  # noqa: E402  (reuse boats, cranes, people, coast helpers)

FPS = bs.FPS
TOTAL_FRAMES = bs.TOTAL_FRAMES
MB = bs.MeshBuilder
MATS = bs.MATS

# Cut boundaries (frames @30fps) matching make_narration.py CUTS
YOKO_CUTS = {
    'PROLOGUE':   (1, 156,    0.0, 5.2),
    'OPENING':    (157, 396,  5.2, 13.2),
    'MEIJI':      (397, 606, 13.2, 20.2),
    'QUAKE':      (607, 816, 20.2, 27.2),
    'INDUSTRIAL': (817, 1044, 27.2, 34.8),
    'PRESENT':    (1045, 1200, 34.8, 40.0),
}

X0, X1 = -26.0, 26.0
YN = 18.0
ZT, ZB = 0.02, -0.85
NCOAST = 36

# Gentle bay coast: waterfront promenade sits ~y 5-7, sea toward -y.
COAST = bt.coast_fn([(-26, 4.0), (-18, 4.6), (-10, 5.2), (-2, 5.7),
                     (6, 6.1), (14, 6.4), (26, 6.7)])


def shore_y(x, off=0.0):
    return COAST(x) + off


# ----------------------------------------------------------------------------
# Materials
# ----------------------------------------------------------------------------
def add_materials():
    extra = {
        'water_deep':      ('#39555f', 0.16, 0.28, None, 0, 0.0, 1.0, 0.0),
        'water_shallow':   ('#5d8284', 0.20, 0.22, None, 0, 0.0, 1.0, 0.0),
        'foam':            ('#e2ebe6', 0.90, 0.0, None, 0, 0.10, 6.0, 0.04),
        'ground_dirt':     ('#8a7a5c', 0.95, 0.0, None, 0, 0.32, 8.0, 0.08),
        'ground_market':   ('#b8b0a0', 0.92, 0.0, None, 0, 0.30, 9.0, 0.07),
        'ground_concrete': ('#9a9a94', 0.90, 0.0, None, 0, 0.28, 9.0, 0.07),
        'ground_plaza':    ('#c9c4b8', 0.90, 0.0, None, 0, 0.26, 9.0, 0.06),
        'pier_wood':       ('#7a5c3e', 0.85, 0.0, None, 0, 0.28, 8.0, 0.08),
        'pier_dark':       ('#4c3826', 0.88, 0.0, None, 0, 0.28, 8.0, 0.08),
        'brick_red':       ('#9a4a3a', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'brick_pale':      ('#c9b8a0', 0.88, 0.0, None, 0, 0.30, 8.0, 0.08),
        'military_olive':  ('#5c5a48', 0.88, 0.05, None, 0, 0.30, 8.0, 0.08),
        'tent_canvas':     ('#8a7a5c', 0.92, 0.0, None, 0, 0.30, 6.0, 0.08),
        'flag_red':        ('#b03a30', 0.80, 0.0, None, 0, 0.30, 8.0, 0.06),
        'flag_white':      ('#e8e4da', 0.85, 0.0, None, 0, 0.30, 8.0, 0.06),
        'rubble':          ('#6a6258', 0.95, 0.0, None, 0, 0.36, 6.0, 0.10),
        'ship_hull':       ('#4c3b2e', 0.82, 0.0, None, 0, 0.26, 9.0, 0.08),
        'ship_deck':       ('#8a6c4e', 0.85, 0.0, None, 0, 0.26, 9.0, 0.08),
        'funnel_red':      ('#a83c30', 0.70, 0.15, None, 0, 0.24, 8.0, 0.06),
        'funnel_black':    ('#2b2d30', 0.70, 0.20, None, 0, 0.24, 8.0, 0.06),
        'glass_blue':      ('#7fa8c0', 0.25, 0.40, None, 0, 0.10, 14.0, 0.06),
        'tower_glass':     ('#9fc4d8', 0.30, 0.45, None, 0, 0.14, 12.0, 0.05),
        'awning_cream':    ('#e8ddc0', 0.85, 0.0, None, 0, 0.26, 8.0, 0.06),
        'container_red':   ('#a8503f', 0.70, 0.10, None, 0, 0.26, 7.0, 0.06),
        'container_blue':  ('#3f6a8a', 0.70, 0.10, None, 0, 0.26, 7.0, 0.06),
        'container_green': ('#4e7a5a', 0.70, 0.10, None, 0, 0.26, 7.0, 0.06),
        'train_boxcar':    ('#7a5c3e', 0.80, 0.05, None, 0, 0.30, 8.0, 0.08),
        'coal_black':      ('#2b2d30', 0.90, 0.0, None, 0, 0.32, 6.0, 0.08),
    }
    for name, args in extra.items():
        if name not in MATS:
            MATS[name] = bs.make_mat(name, *args)


# ----------------------------------------------------------------------------
# Shared stage
# ----------------------------------------------------------------------------
def ground_cap_mb(mat='ground_urban', z=0.024, inset=0.15):
    mb = MB()
    pts = bt.coast_samples(COAST)
    for i in range(NCOAST):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        mb.quad([(x0, y0 - inset, z), (x1, y1 - inset, z), (x1, YN, z), (x0, YN, z)], mat)
    return mb


def build_shared_yokohama():
    col = bs.get_collection('00_SHARED')

    def add(name, mb, loc=(0, 0, 0), bevel=0.0):
        me = bs.mb_to_mesh(mb, 'YOKO__' + name)
        ob = bpy.data.objects.new('YOKO__' + name, me)
        col.objects.link(ob)
        ob.location = loc
        if bevel > 0:
            bs.add_bevel(ob, bevel, 1)
        return ob

    mb = MB()
    mb.box(-120, 120, -120, 120, bs.TABLE_Z - 0.25, bs.TABLE_Z, 'table_slate')
    add('Table', mb)
    mb = MB()
    mb.box(-31.5, 31.5, -27.5, 22.5, -3.62, -0.78, 'wood_walnut')
    add('Plinth', mb, bevel=0.05)
    mb = MB()
    mb.box(-31.0, 31.0, -27.0, 21.5, -0.82, -0.56, 'water_deep')
    add('Sea', mb)
    add('Land', bt.landmass_mb(COAST, top='earth_top', side='earth_mid'))
    add('Shallows', bt.shallows_mb(COAST))
    add('Foam', bt.foam_mb(COAST))
    return col


# ----------------------------------------------------------------------------
# Props
# ----------------------------------------------------------------------------
def make_pier_mb(length=3.0, width=0.9):
    """Wooden pier reaching seaward (-y local) from the shoreline."""
    mb = MB()
    # deck planks
    mb.box(-width / 2, width / 2, -length, 0.15, 0.02, 0.14, 'pier_wood')
    # plank seams
    for i in range(int(length / 0.5)):
        py = -0.25 - i * 0.5
        mb.box(-width / 2, width / 2, py - 0.02, py + 0.02, 0.14, 0.155, 'pier_dark')
    # piles into the water
    for i in range(int(length / 0.75) + 1):
        py = -0.3 - i * 0.75
        for sx in (-width / 2 + 0.08, width / 2 - 0.08):
            mb.cyl_z(sx, py, -0.55, 0.07, 0.72, 'pier_dark', seg=6)
    # end platform
    mb.box(-width / 2 - 0.25, width / 2 + 0.25, -length - 0.35, -length + 0.15, 0.02, 0.14, 'pier_wood')
    return mb


def make_warehouse_mb(w=3.0, d=1.8, h=1.1, wall='bld_sand', roof='roof_slate'):
    mb = MB()
    mb.box(-w / 2, w / 2, -d / 2, d / 2, 0.0, h, wall)
    mb.gable(-w / 2, w / 2, -d / 2, d / 2, h, h * 0.5, roof, wall, ridge='x', ov=0.10, ovy=0.06)
    # loading door on the sea face (-y local)
    mb.box(-0.5, 0.5, -d / 2 - 0.02, -d / 2 + 0.05, 0.1, 0.85, 'timber_dark')
    # window band
    for i in range(max(2, int(w / 0.9))):
        wx = -w / 2 + (i + 0.5) * (w / max(2, int(w / 0.9)))
        mb.box(wx - 0.16, wx + 0.16, -d / 2 + 0.02, -d / 2 + 0.05, h * 0.55, h * 0.8, 'window_dark')
    return mb


def make_brick_wh_mb():
    """Red-brick customs warehouse (Aka Renga style): arched doors + pale trim."""
    mb = MB()
    w, d, h = 3.4, 2.0, 1.6
    mb.box(-w / 2, w / 2, -d / 2, d / 2, 0.0, h, 'brick_red')
    # pale stone base + cornice
    mb.box(-w / 2 - 0.05, w / 2 + 0.05, -d / 2 - 0.05, d / 2 + 0.05, 0.0, 0.18, 'brick_pale')
    mb.box(-w / 2 - 0.06, w / 2 + 0.06, -d / 2 - 0.06, d / 2 + 0.06, h, h + 0.12, 'brick_pale')
    mb.gable(-w / 2, w / 2, -d / 2, d / 2, h + 0.12, 0.55, 'roof_gray', 'brick_red', ridge='x', ov=0.08, ovy=0.05)
    # arched-ish doors (recessed dark + lintel)
    for dx in (-0.8, 0.8):
        mb.box(dx - 0.35, dx + 0.35, -d / 2 - 0.03, -d / 2 + 0.03, 0.05, 0.95, 'timber_dark')
        mb.box(dx - 0.42, dx + 0.42, -d / 2 - 0.05, -d / 2 - 0.01, 0.95, 1.08, 'brick_pale')
    # small windows
    for dx in (-1.5, 0, 1.5):
        mb.box(dx - 0.14, dx + 0.14, -d / 2 - 0.02, -d / 2 + 0.02, 1.15, 1.45, 'window_dark')
    return mb


def make_ship_mb(kind='cargo'):
    """Steamship silhouette: hull + deckhouse + funnel."""
    mb = MB()
    mb.box(-1.9, 1.9, -0.42, 0.42, -0.10, 0.18, 'ship_hull')
    # bow taper
    mb.slanted((-1.9, 0, 0.18), (-2.5, 0, 0.02), 0.5, 0.10, 'ship_hull')
    mb.slanted((1.9, 0, 0.18), (2.5, 0, 0.02), 0.5, 0.10, 'ship_hull')
    mb.box(-1.8, 1.8, -0.36, 0.36, 0.18, 0.30, 'ship_deck')
    mb.box(-0.9, 0.5, -0.28, 0.05, 0.30, 0.62, 'bld_white')
    mb.box(-0.85, 0.45, -0.30, 0.03, 0.50, 0.58, 'window_blue')
    mb.cyl_z(0.15, -0.05, 0.30, 0.10, 0.55, 'funnel_red', seg=8)
    mb.box(-1.6, -1.2, -0.3, 0.3, 0.30, 0.45, 'train_boxcar')
    return mb


def make_ship_hull_mb(L=4.2, W=1.0):
    """Bare ship hull on the ways (shipyard)."""
    mb = MB()
    mb.box(-L / 2, L / 2, -W / 2, W / 2, 0.0, 0.55, 'ship_hull')
    mb.slanted((-L / 2, 0, 0.55), (-L / 2 - 0.8, 0, 0.1), W * 0.9, 0.08, 'ship_hull')
    mb.slanted((L / 2, 0, 0.55), (L / 2 + 0.8, 0, 0.1), W * 0.9, 0.08, 'ship_hull')
    # keel blocks / ways
    for i in range(4):
        bx = -L / 2 + 0.5 + i * (L - 1.0) / 3
        mb.box(bx - 0.12, bx + 0.12, -W / 2 - 0.15, W / 2 + 0.15, -0.35, 0.0, 'concrete_dark')
    # frames
    for i in range(6):
        fx = -L / 2 + 0.4 + i * (L - 0.8) / 5
        mb.box(fx - 0.05, fx + 0.05, -W / 2, W / 2, 0.55, 1.0, 'timber_dark')
    return mb


def make_gantry_mb(span=3.2, h=2.6):
    """Shipyard gantry crane: two legs + beam + trolley."""
    mb = MB()
    for sx in (-span / 2, span / 2):
        mb.box(sx - 0.09, sx + 0.09, -0.09, 0.09, 0.0, h, 'crane_dark')
        mb.box(sx - 0.16, sx + 0.16, -0.16, 0.16, 0.0, 0.18, 'concrete_dark')
    mb.box(-span / 2 - 0.15, span / 2 + 0.15, -0.12, 0.12, h, h + 0.16, 'crane_yellow')
    mb.box(-0.18, 0.18, -0.16, 0.16, h - 0.9, h + 0.1, 'crane_dark')
    mb.box(-0.02, 0.02, -0.02, 0.02, 0.1, h - 0.9, 'cable_gray' if 'cable_gray' in MATS else 'steel_dark')
    return mb


def make_wagon_mb():
    mb = MB()
    mb.box(-0.55, 0.55, -0.22, 0.22, 0.12, 0.55, 'train_boxcar')
    mb.box(-0.55, 0.55, -0.24, 0.24, 0.55, 0.62, 'roof_gray')
    for wx in (-0.35, 0.35):
        for wy in (-0.24, 0.24):
            mb.cyl_z(wx, wy, 0.0, 0.09, 0.10, 'coal_black', seg=6)
    return mb


def make_fence_mb(length=4.0, h=0.5):
    """Military chain-link-ish fence: posts + mesh strips."""
    mb = MB()
    n = max(2, int(length / 0.8))
    for i in range(n + 1):
        fx = -length / 2 + i * length / n
        mb.box(fx - 0.03, fx + 0.03, -0.02, 0.02, 0.0, h, 'steel_dark')
    mb.box(-length / 2, length / 2, -0.025, -0.015, h - 0.10, h - 0.04, 'steel_dark')
    mb.box(-length / 2, length / 2, -0.025, -0.015, h * 0.5, h * 0.5 + 0.04, 'steel_dark')
    mb.box(-length / 2, length / 2, 0.015, 0.025, h - 0.10, h - 0.04, 'steel_dark')
    mb.box(-length / 2, length / 2, 0.015, 0.025, h * 0.5, h * 0.5 + 0.04, 'steel_dark')
    # semi-transparent mesh suggestion: thin panel
    mb.box(-length / 2, length / 2, -0.008, 0.008, 0.06, h - 0.14, 'glass_dark')
    return mb


def make_watchtower_mb():
    mb = MB()
    for sx in (-0.3, 0.3):
        for sy in (-0.3, 0.3):
            mb.box(sx - 0.05, sx + 0.05, sy - 0.05, sy + 0.05, 0.0, 1.5, 'timber_dark')
    mb.box(-0.45, 0.45, -0.45, 0.45, 1.5, 1.9, 'military_olive')
    mb.gable(-0.45, 0.45, -0.45, 0.45, 1.9, 0.3, 'roof_gray', 'military_olive', ridge='x', ov=0.06, ovy=0.04)
    mb.box(-0.08, 0.08, -0.47, -0.44, 1.62, 1.78, 'window_dark')
    return mb


def make_flagpole_mb(h=1.6):
    mb = MB()
    mb.cyl_z(0, 0, 0.0, 0.025, h, 'steel_light', seg=6)
    # japanese flag: white field + red disc approximated by small red box cluster
    mb.box(0.02, 0.02 + 0.5, -0.02, 0.30, h - 0.42, h - 0.12, 'flag_white')
    mb.cyl_z(0.27, 0.14, h - 0.33, 0.09, 0.02, 'flag_red', seg=8)
    return mb


def make_us_flag_mb(h=1.5):
    """US flag on a pole: white field + blue canton (simplified)."""
    mb = MB()
    mb.cyl_z(0, 0, 0.0, 0.022, h, 'steel_light', seg=6)
    mb.box(0.02, 0.02 + 0.55, -0.02, 0.26, h - 0.40, h - 0.14, 'flag_white')
    mb.box(0.02, 0.02 + 0.20, -0.02, 0.10, h - 0.38, h - 0.16, 'flag_blue' if 'flag_blue' in MATS else 'window_blue')
    for i in range(3):
        rz = h - 0.36 + i * 0.07
        mb.box(0.02, 0.02 + 0.55, -0.02, 0.26, rz, rz + 0.02, 'flag_red')
    return mb


def make_ferris_mb(r=1.5):
    """Cosmo-Clock-style ferris wheel in the XZ plane (facing -y/+y)."""
    mb = MB()
    n = 16
    for i in range(n):
        a0 = 2 * math.pi * i / n
        a1 = 2 * math.pi * (i + 1) / n
        p0 = (r * math.cos(a0), 0, r * math.sin(a0) + r + 0.25)
        p1 = (r * math.cos(a1), 0, r * math.sin(a1) + r + 0.25)
        mb.slanted(p0, p1, 0.05, 0.03, 'steel_light')
        mb.slanted((p0[0], 0.16, p0[2]), (p1[0], 0.16, p1[2]), 0.05, 0.03, 'steel_light')
    # spokes
    for i in range(8):
        a = 2 * math.pi * i / 8
        mb.slanted((0, 0, r + 0.25), (r * 0.96 * math.cos(a), 0, r + 0.25 + r * 0.96 * math.sin(a)),
                   0.03, 0.03, 'steel_dark')
    # hub + support legs + cabins
    mb.cyl_y(0, 0, r + 0.25, 0.14, 0.3, 'steel_dark', seg=8)
    for sx in (-0.5, 0.5):
        mb.slanted((sx, 0, 0.0), (0, 0, r + 0.25), 0.07, 0.07, 'steel_dark')
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.2
        cx, cz = r * 0.96 * math.cos(a), r + 0.25 + r * 0.96 * math.sin(a)
        mb.box(cx - 0.07, cx + 0.07, -0.06, 0.10, cz - 0.07, cz + 0.07, 'awning_red')
    return mb


def make_rubble_mb(seed=0):
    rng = random.Random(seed)
    mb = MB()
    for i in range(7):
        x = rng.uniform(-0.5, 0.5)
        y = rng.uniform(-0.4, 0.4)
        s = rng.uniform(0.10, 0.28)
        mb.box(x - s, x + s, y - s, y + s, 0.0, s * 1.6, 'rubble')
    return mb


def make_quay_wall_mb(x0, x1, n=8):
    """Stone quay wall segments following the coast between x0..x1."""
    mb = MB()
    for i in range(n):
        xa = x0 + (x1 - x0) * i / n
        xb = x0 + (x1 - x0) * (i + 1) / n
        xc = (xa + xb) / 2
        yc = COAST(xc)
        mb.box(xa, xb, yc - 0.35, yc + 0.05, 0.02, 0.22, 'stone_gray')
        mb.box(xa, xb, yc - 0.38, yc - 0.33, -0.2, 0.22, 'concrete_dark')
    return mb


def _people(era, rng, spots, prefix='Person', z=0.05, birth0=0.3):
    bt.add_people(era, rng, spots, prefix=prefix, z=z, birth0=birth0)


def _people_on_coast(era, rng, x0, x1, yoff=1.0, n=10, birth0=0.4, z=0.055):
    spots = []
    for i in range(n):
        x = x0 + (x1 - x0) * i / max(1, n - 1) + rng.uniform(-0.4, 0.4)
        y = COAST(x) + yoff + rng.uniform(-0.2, 0.2)
        spots.append((x, y))
    _people(era, rng, spots, z=z, birth0=birth0)


# ----------------------------------------------------------------------------
# Era builders
# ----------------------------------------------------------------------------
def build_prologue():
    """Cut1: present Minato Mirai — towers, plaza, ferris wheel, harbor."""
    fs, fe = YOKO_CUTS['PROLOGUE'][:2]
    era = bs.Era('PROLOGUE', '01_Present_Prologue', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(21)
    era.add('Ground', ground_cap_mb('ground_plaza'), instant=True)

    # Landmark Tower (hero, centre-north)
    tmb = bs.make_tower_mb(w=1.9, d=1.9, h=9.6, wall='tower_glass', accent='tower_steel',
                           win='window_blue', style='slab', rng=rng, podium=True,
                           podium_mat='podium_stone', spire=True)
    era.add('Landmark', tmb, loc=(0.5, shore_y(0.5) + 4.2, 0.02),
            instant=False, birth=0.15, dur=0.9, style='uniform')
    # mid-rise blocks
    for i, (x, y, w, d, h, wall) in enumerate((
            (-5.5, shore_y(-5.5) + 4.5, 2.2, 1.6, 4.6, 'tower_slate'),
            (6.0, shore_y(6.0) + 4.8, 2.4, 1.7, 5.2, 'tower_beige'),
            (-8.5, shore_y(-8.5) + 5.5, 2.0, 1.5, 3.8, 'tower_gray'),
            (9.5, shore_y(9.5) + 6.0, 1.9, 1.4, 3.4, 'tower_white'))):
        tmb = bs.make_tower_mb(w=w, d=d, h=h, wall=wall, accent='tower_steel',
                               win='window_cool', style='slab', rng=rng,
                               podium=True, podium_mat='concrete_light', spire=False)
        era.add(f'Tower_{i}', tmb, loc=(x, y, 0.02), rot_z=rng.uniform(-0.04, 0.04),
                instant=False, birth=0.3 + i * 0.12, dur=0.7, style='uniform')

    # waterfront promenade + planters
    pmb = MB()
    pmb.box(-14.0, 14.0, -1.0, 14.0, 0.0, 0.02, 'ground_plaza')  # handled by cap; skip
    # ferris wheel on the east pier
    fmb = make_ferris_mb(r=1.5)
    era.add('Ferris', fmb, loc=(10.5, shore_y(10.5) + 0.4, 0.05), rot_z=0.0,
            instant=False, birth=0.5, dur=0.8, style='uniform')
    # pier + boats
    era.add('Pier', make_pier_mb(2.6, 0.8), loc=(-11.0, shore_y(-11.0) + 0.4, 0.0),
            instant=False, birth=0.4, dur=0.6, style='grow_y')
    for i, (x, rz) in enumerate(((-9.0, 0.15), (-4.0, -0.1), (4.5, 0.1), (13.5, -0.2))):
        bb = bt.make_boat_mb('ferry' if i == 1 else 'fish')
        era.add(f'Boat_{i}', bb, loc=(x, shore_y(x) - 1.6, -0.42), rot_z=rz,
                instant=False, birth=0.7 + i * 0.12, dur=0.6, style='uniform')
    # trees along promenade
    for i in range(6):
        x = -12.0 + i * 4.6
        tmb = bt.make_tree_tokyo_mb()
        era.add(f'Tree_{i}', tmb, loc=(x, shore_y(x) + 1.5, 0.02),
                instant=False, birth=0.8 + i * 0.1, dur=0.5, style='uniform')
    _people_on_coast(era, rng, -12.0, 12.0, n=14, birth0=0.9)
    era.finalize()
    return era


def build_opening():
    """Cut2: 1859 — tiny village (~100 houses -> a dozen visible), one pier."""
    fs, fe = YOKO_CUTS['OPENING'][:2]
    era = bs.Era('OPENING', '02_1859_Village', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(1859)
    era.add('Ground', ground_cap_mb('ground_dirt'), instant=True)

    # sparse village houses inland (a dozen stands in for ~100戸)
    for i in range(11):
        x = -9.0 + i * 1.7 + rng.uniform(-0.5, 0.5)
        y = shore_y(x) + 4.5 + rng.uniform(0.0, 3.5)
        hmb = bs.make_house_mb(wall=('plaster_cream', 'bld_sand', 'plaster_white')[i % 3],
                               roof=('roof_thatch', 'roof_brown', 'roof_gray')[i % 3],
                               trim='timber_dark', w=rng.uniform(0.9, 1.3),
                               d=rng.uniform(0.8, 1.1), h=rng.uniform(0.5, 0.7),
                               rh=rng.uniform(0.35, 0.5), two_story=False, farm=True,
                               win_mat='window_dark')
        era.add(f'House_{i}', hmb, loc=(x, y, 0.02), rot_z=rng.uniform(-0.15, 0.15),
                instant=False, birth=0.25 + i * 0.22, dur=0.6, style='uniform')
    # one modest pier + a couple of boats (象の鼻)
    era.add('Pier', make_pier_mb(2.2, 0.8), loc=(-4.0, shore_y(-4.0) + 0.3, 0.0),
            instant=False, birth=0.5, dur=0.7, style='grow_y')
    for i, (x, rz) in enumerate(((-6.5, 0.2), (-2.0, -0.15), (3.0, 0.1))):
        bb = bt.make_boat_mb('fish')
        era.add(f'Boat_{i}', bb, loc=(x, shore_y(x) - 1.3, -0.42), rot_z=rz,
                instant=False, birth=1.2 + i * 0.25, dur=0.6, style='uniform')
    # a few trees / fields hint
    for i in range(4):
        x = -7.0 + i * 4.5
        tmb = bt.make_tree_tokyo_mb()
        era.add(f'Tree_{i}', tmb, loc=(x, shore_y(x) + 7.5, 0.02),
                instant=False, birth=1.6 + i * 0.2, dur=0.5, style='uniform')
    _people_on_coast(era, rng, -8.0, 8.0, yoff=1.2, n=8, birth0=2.0)
    era.finalize()
    return era


def build_meiji():
    """Cut3: silk-export port — grid town, warehouses, brick customs house."""
    fs, fe = YOKO_CUTS['MEIJI'][:2]
    era = bs.Era('MEIJI', '03_Meiji_Port', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(1889)
    era.add('Ground', ground_cap_mb('ground_urban'), instant=True)

    # town blocks inland (2-3 floors)
    specs = [(-9.0, 4.0, 1.8, 1.4, 2.6), (-6.2, 4.4, 1.9, 1.5, 3.0),
             (-3.4, 4.1, 1.7, 1.4, 2.4), (-0.6, 4.6, 2.0, 1.5, 3.2),
             (2.4, 4.2, 1.8, 1.4, 2.6), (5.4, 4.8, 1.9, 1.5, 3.0),
             (8.4, 4.3, 1.7, 1.3, 2.4)]
    for i, (x, y, w, d, h) in enumerate(specs):
        bmb = bs.make_block_mb(w=w, d=d, h=h, wall=('bld_cream', 'bld_sand', 'bld_white')[i % 3],
                               win='window_dark', accent='roof_slate', floors=2,
                               cols_s=2, cols_e=2, rng=random.Random(300 + i),
                               shopfront=True, roofbox=False, sign=False,
                               glass_band=False)
        era.add(f'Block_{i}', bmb, loc=(x, y, 0.02), rot_z=rng.uniform(-0.05, 0.05),
                instant=False, birth=0.15 + i * 0.10, dur=0.55, style='uniform')

    # warehouse row along the waterfront
    for i, x in enumerate((-10.5, -7.0, -3.5, 0.5, 4.0, 7.5)):
        wmb = make_warehouse_mb(w=rng.uniform(2.4, 3.2), d=1.7, h=rng.uniform(0.9, 1.3),
                                wall=('bld_sand', 'bld_ochre', 'brick_pale')[i % 3],
                                roof='roof_slate')
        era.add(f'Wh_{i}', wmb, loc=(x, shore_y(x) + 1.3, 0.02), rot_z=0.02,
                instant=False, birth=0.5 + i * 0.12, dur=0.55, style='uniform')

    # red-brick customs warehouse — hero, appears ~mid cut (1911), with a smaller annex
    era.add('BrickWH', make_brick_wh_mb(), loc=(9.5, shore_y(9.5) + 1.5, 0.02),
            rot_z=-0.03, instant=False, birth=2.6, dur=0.8, style='uniform')
    wh2 = make_warehouse_mb(w=2.2, d=1.6, h=1.0, wall='brick_pale', roof='roof_slate')
    era.add('BrickAnnex', wh2, loc=(12.6, shore_y(12.6) + 1.6, 0.02), rot_z=0.05,
            instant=False, birth=2.9, dur=0.7, style='uniform')

    # long pier + steamship
    era.add('Pier', make_pier_mb(4.2, 1.0), loc=(-13.0, shore_y(-13.0) + 0.3, 0.0),
            instant=False, birth=0.4, dur=0.7, style='grow_y')
    smb = make_ship_mb()
    era.add('Ship', smb, loc=(-8.0, shore_y(-8.0) - 2.2, -0.30), rot_z=0.12,
            instant=False, birth=0.9, dur=0.8, style='uniform')
    # small sail/fishing boats
    for i, (x, rz) in enumerate(((1.5, 0.2), (6.0, -0.15), (12.0, 0.25))):
        bb = bt.make_boat_mb('fish')
        era.add(f'Boat_{i}', bb, loc=(x, shore_y(x) - 1.5, -0.42), rot_z=rz,
                instant=False, birth=1.4 + i * 0.2, dur=0.6, style='uniform')

    # rail hint inland + a couple of trees
    for i in range(4):
        x = -10.0 + i * 6.0
        tmb = bt.make_tree_tokyo_mb()
        era.add(f'Tree_{i}', tmb, loc=(x, shore_y(x) + 6.8, 0.02),
                instant=False, birth=1.8 + i * 0.15, dur=0.5, style='uniform')
    _people_on_coast(era, rng, -11.0, 12.0, n=12, birth0=1.0)
    era.finalize()
    return era


def build_quake():
    """Cut4: 1923 quake damage -> 1945 US military seizure."""
    fs, fe = YOKO_CUTS['QUAKE'][:2]
    era = bs.Era('QUAKE', '04_Quake_Seizure', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(1945)
    era.add('Ground', ground_cap_mb('ground_market'), instant=True)

    # damaged waterfront: broken quay segments + rubble + tilted warehouse
    qb = MB()
    for i in range(6):
        xa = -12.0 + i * 2.0
        xc = xa + 1.0
        yc = COAST(xc)
        # tilted/broken wall pieces
        qb.box(xa, xa + 1.4, yc - 0.30, yc + 0.05, 0.02, 0.10 + (i % 3) * 0.05, 'stone_gray')
        qb.box(xa + 0.9, xa + 1.4, yc - 0.35, yc - 0.28, -0.15, 0.12, 'concrete_dark')
    era.add('Broken_Quay', qb, instant=False, birth=0.1, dur=0.6, style='grow_x')
    for i in range(6):
        x = -11.0 + i * 3.6 + rng.uniform(-0.4, 0.4)
        y = shore_y(x) + 0.9 + rng.uniform(-0.2, 0.2)
        rmb = make_rubble_mb(seed=i)
        era.add(f'Rubble_{i}', rmb, loc=(x, y, 0.02), rot_z=rng.uniform(0, 3),
                instant=False, birth=0.3 + i * 0.12, dur=0.5, style='uniform')
    # one listing warehouse (tilted via rot_z on the object)
    wmb = make_warehouse_mb(w=2.8, d=1.7, h=1.0, wall='bld_ochre', roof='roof_slate')
    era.add('Listing_WH', wmb, loc=(2.0, shore_y(2.0) + 1.5, 0.02), rot_z=0.18,
            instant=False, birth=0.5, dur=0.6, style='uniform')
    # charred block remains
    for i in range(3):
        x = -6.0 + i * 4.0
        y = shore_y(x) + 4.0
        bmb = bs.make_block_mb(w=1.6, d=1.4, h=2.0, wall='rubble', win='window_dark',
                               accent='roof_charcoal', floors=2, cols_s=1, cols_e=1,
                               rng=random.Random(400 + i), shopfront=False, roofbox=False,
                               sign=False, glass_band=False)
        era.add(f'Ruin_{i}', bmb, loc=(x, y, 0.02), rot_z=rng.uniform(-0.08, 0.08),
                instant=False, birth=0.7 + i * 0.15, dur=0.6, style='uniform')
    # beached damaged boat
    bb = bt.make_boat_mb('fish')
    era.add('Damaged_Boat', bb, loc=(-2.0, shore_y(-2.0) + 0.5, 0.0), rot_z=0.7,
            instant=False, birth=0.9, dur=0.6, style='uniform')

    # --- postwar: US military base pops in mid-cut (1945) ---
    base_objs = []
    for i, (x, y, w, d, h) in enumerate((
            (-8.0, shore_y(-8.0) + 3.0, 2.2, 1.5, 1.4),
            (-4.5, shore_y(-4.5) + 3.2, 2.4, 1.6, 1.5),
            (1.5, shore_y(1.5) + 3.4, 2.0, 1.4, 1.3))):
        bmb = bs.make_block_mb(w=w, d=d, h=h, wall='military_olive', win='window_dark',
                               accent='roof_gray', floors=1, cols_s=2, cols_e=2,
                               rng=random.Random(500 + i), shopfront=False, roofbox=True,
                               sign=False, glass_band=False)
        base_objs.append(era.add(f'Barracks_{i}', bmb, loc=(x, y, 0.02),
                                 rot_z=rng.uniform(-0.05, 0.05), instant=False,
                                 birth=3.4 + i * 0.25, dur=0.7, style='uniform'))
    # watchtower + fences + flag
    era.add('Watchtower', make_watchtower_mb(), loc=(5.5, shore_y(5.5) + 1.2, 0.02),
            instant=False, birth=3.8, dur=0.6, style='uniform')
    era.add('Fence_A', make_fence_mb(5.0), loc=(-1.0, shore_y(-1.0) + 1.0, 0.02),
            instant=False, birth=3.7, dur=0.5, style='grow_x')
    era.add('Fence_B', make_fence_mb(4.0), loc=(7.5, shore_y(7.5) + 1.0, 0.02),
            rot_z=math.pi / 2, instant=False, birth=3.9, dur=0.5, style='grow_y')
    era.add('Flag', make_flagpole_mb(), loc=(-5.5, shore_y(-5.5) + 2.0, 0.02),
            instant=False, birth=4.0, dur=0.5, style='uniform')
    era.add('USFlag', make_us_flag_mb(), loc=(1.0, shore_y(1.0) + 2.6, 0.02),
            instant=False, birth=4.1, dur=0.5, style='uniform')
    # commandeered freight cars / supply crates near the base
    for i, (x, y) in enumerate(((-7.0, shore_y(-7.0) + 1.6), (-2.5, shore_y(-2.5) + 1.4))):
        cmb = MB()
        cmb.box(-0.45, 0.45, -0.30, 0.30, 0.10, 0.55, 'military_olive')
        cmb.box(-0.48, 0.48, -0.33, 0.33, 0.55, 0.62, 'roof_gray')
        for wx in (-0.28, 0.28):
            for wy in (-0.32, 0.32):
                cmb.cyl_z(wx, wy, 0.0, 0.08, 0.09, 'coal_black', seg=6)
        era.add(f'Boxcar_{i}', cmb, loc=(x, y, 0.02), rot_z=rng.uniform(-0.06, 0.06),
                instant=False, birth=4.2 + i * 0.15, dur=0.5, style='uniform')
    # tents
    for i, (x, y) in enumerate(((-10.5, shore_y(-10.5) + 4.5), (-6.8, shore_y(-6.8) + 5.0))):
        tmb = MB()
        tmb.box(-0.5, 0.5, -0.35, 0.35, 0.0, 0.08, 'concrete_dark')
        tmb.gable(-0.5, 0.5, -0.35, 0.35, 0.08, 0.45, 'tent_canvas', 'tent_canvas',
                  ridge='y', ov=0.05, ovy=0.04)
        era.add(f'Tent_{i}', tmb, loc=(x, y, 0.02), rot_z=rng.uniform(-0.2, 0.2),
                instant=False, birth=3.6 + i * 0.2, dur=0.6, style='uniform')

    _people_on_coast(era, rng, -10.0, 10.0, n=8, birth0=4.3)
    era.finalize()
    return era


def build_industrial():
    """Cut5: postwar industrial waterfront — shipyard, freight yard, warehouses."""
    fs, fe = YOKO_CUTS['INDUSTRIAL'][:2]
    era = bs.Era('INDUSTRIAL', '05_Industrial', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(1970)
    era.add('Ground', ground_cap_mb('ground_concrete'), instant=True)

    # shipyard on the west: slipway + hull + gantry cranes
    era.add('Quay', make_quay_wall_mb(-14.0, -4.0, n=8), instant=False, birth=0.1, dur=0.6, style='grow_x')
    # slipway rails into water
    swb = MB()
    swb.box(-12.6, -8.4, -0.6, -0.2, 0.0, 0.05, 'concrete_dark')
    swb.box(-12.6, -8.4, -0.5, -0.42, 0.05, 0.09, 'rail_steel')
    swb.box(-12.6, -8.4, -0.3, -0.22, 0.05, 0.09, 'rail_steel')
    era.add('Slipway', swb, instant=False, birth=0.3, dur=0.6, style='grow_x')
    era.add('Hull', make_ship_hull_mb(L=4.4, W=1.1), loc=(-10.5, shore_y(-10.5) - 1.4, 0.0),
            rot_z=0.04, instant=False, birth=0.5, dur=0.8, style='uniform')
    for i, (x, y) in enumerate(((-11.8, shore_y(-11.8) - 1.2), (-9.2, shore_y(-9.2) - 1.5))):
        gmb = make_gantry_mb(span=3.0, h=2.8)
        era.add(f'Gantry_{i}', gmb, loc=(x, y, 0.0), rot_z=math.pi / 2,
                instant=False, birth=0.8 + i * 0.3, dur=0.6, style='uniform')
    # stacks + tanks behind shipyard
    for i, (x, h) in enumerate(((-13.5, 3.0), (-12.2, 2.4))):
        smb = bt.make_stack_mb(h=h, r=0.15)
        era.add(f'Stack_{i}', smb, loc=(x, shore_y(x) + 3.4, 0.02),
                instant=False, birth=1.2 + i * 0.2, dur=0.6, style='uniform')

    # freight yard mid: parallel tracks + wagons + containers
    fb = MB()
    fb.box(-2.0, 10.0, 4.2, 4.4, 0.02, 0.05, 'ballast_blue')
    for gy in (4.35, 4.75):
        fb.box(-2.0, 10.0, gy - 0.02, gy + 0.02, 0.05, 0.09, 'rail_steel')
    for i in range(24):
        rx = -1.9 + i * 0.5
        fb.box(rx - 0.03, rx + 0.03, 4.35, 4.75, 0.09, 0.12, 'tie_brown')
    era.add('Freight_Rails', fb, instant=False, birth=0.6, dur=0.8, style='grow_x')
    for i, x in enumerate((0.5, 2.0, 3.5, 5.0)):
        wmb = make_wagon_mb()
        era.add(f'Wagon_{i}', wmb, loc=(x, 4.55, 0.02), rot_z=0.0,
                instant=False, birth=1.4 + i * 0.15, dur=0.5, style='uniform')
    # container stacks
    for i, (x, y, c) in enumerate(((7.5, shore_y(7.5) + 1.0, 'container_red'),
                                   (9.0, shore_y(9.0) + 1.2, 'container_blue'),
                                   (8.2, shore_y(8.2) + 1.0, 'container_green'),
                                   (10.5, shore_y(10.5) + 1.5, 'container_red'))):
        cmb = bt.make_container_mb(c) if hasattr(bt, 'make_container_mb') else None
        if cmb is None:
            cmb = MB()
            cmb.box(-0.7, 0.7, -0.3, 0.3, 0.0, 0.34, c)
            cmb.box(-0.7, 0.7, -0.32, -0.28, 0.05, 0.30, 'steel_dark')
            cmb.box(-0.7, 0.7, 0.28, 0.32, 0.05, 0.30, 'steel_dark')
        era.add(f'Cont_{i}', cmb, loc=(x, y, 0.02), rot_z=rng.uniform(-0.3, 0.3),
                instant=False, birth=1.6 + i * 0.15, dur=0.5, style='uniform')

    # warehouse row east + port cranes
    for i, x in enumerate((4.0, 7.0, 11.0, 14.5)):
        wmb = make_warehouse_mb(w=rng.uniform(2.6, 3.4), d=1.9, h=rng.uniform(1.2, 1.8),
                                wall=('bld_ochre', 'bld_slate', 'brick_pale', 'bld_sand')[i % 4],
                                roof='roof_slate')
        era.add(f'Wh_{i}', wmb, loc=(x, shore_y(x) + 2.2, 0.02), rot_z=0.02,
                instant=False, birth=0.8 + i * 0.12, dur=0.55, style='uniform')
    for i, (x, y) in enumerate(((6.0, shore_y(6.0) - 0.8), (12.0, shore_y(12.0) - 1.0))):
        cmb = bt.make_crane_mb(h=3.4, jib=3.0)
        era.add(f'Crane_{i}', cmb, loc=(x, y, 0.0), rot_z=math.pi,
                instant=False, birth=1.8 + i * 0.3, dur=0.6, style='uniform')
    # trucks on quay road
    for i, (x, y, rz) in enumerate((( -3.0, shore_y(-3.0) + 0.9, 0.05),
                                    (2.0, shore_y(2.0) + 0.9, -0.04),
                                    (9.0, shore_y(9.0) + 0.9, 0.06))):
        tmb = MB()
        tmb.box(-0.7, 0.4, -0.35, 0.35, 0.15, 0.6, 'bld_white')
        tmb.box(0.4, 0.75, -0.30, 0.30, 0.15, 0.5, 'truck_cab' if 'truck_cab' in MATS else 'bld_teal')
        for wx in (-0.45, 0.55):
            for wy in (-0.37, 0.37):
                tmb.cyl_z(wx, wy, 0.0, 0.11, 0.09, 'coal_black', seg=6)
        era.add(f'Truck_{i}', tmb, loc=(x, y, 0.02), rot_z=rz,
                instant=False, birth=2.0 + i * 0.15, dur=0.5, style='uniform')

    _people_on_coast(era, rng, -11.0, 13.0, yoff=0.9, n=12, birth0=2.4)
    era.finalize()
    return era


def build_present_final():
    """Cut6: MM21 completion — skyline assembles on the cleared industrial land."""
    fs, fe = YOKO_CUTS['PRESENT'][:2]
    era = bs.Era('PRESENT', '06_Present_Final', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(1993)
    era.add('Ground', ground_cap_mb('ground_plaza'), instant=True)

    # Landmark Tower first (1993), then the rest of the skyline
    tmb = bs.make_tower_mb(w=1.9, d=1.9, h=9.8, wall='tower_glass', accent='tower_steel',
                           win='window_blue', style='slab', rng=rng, podium=True,
                           podium_mat='podium_stone', spire=True)
    era.add('Landmark', tmb, loc=(0.5, shore_y(0.5) + 4.2, 0.02),
            instant=False, birth=0.2, dur=1.0, style='uniform')
    for i, (x, y, w, d, h, wall) in enumerate((
            (-5.5, shore_y(-5.5) + 4.5, 2.2, 1.6, 4.8, 'tower_slate'),
            (6.0, shore_y(6.0) + 4.8, 2.4, 1.7, 5.4, 'tower_beige'),
            (-8.5, shore_y(-8.5) + 5.5, 2.0, 1.5, 4.0, 'tower_gray'),
            (9.5, shore_y(9.5) + 6.0, 1.9, 1.4, 3.6, 'tower_white'),
            (-11.0, shore_y(-11.0) + 6.5, 1.8, 1.4, 3.2, 'tower_blue'))):
        tmb = bs.make_tower_mb(w=w, d=d, h=h, wall=wall, accent='tower_steel',
                               win='window_cool', style='slab', rng=rng,
                               podium=True, podium_mat='concrete_light', spire=False)
        era.add(f'Tower_{i}', tmb, loc=(x, y, 0.02), rot_z=rng.uniform(-0.04, 0.04),
                instant=False, birth=0.5 + i * 0.15, dur=0.7, style='uniform')
    # plaza ground detail + ferris + pier + boats (match prologue)
    fmb = make_ferris_mb(r=1.5)
    era.add('Ferris', fmb, loc=(10.5, shore_y(10.5) + 0.4, 0.05),
            instant=False, birth=0.8, dur=0.7, style='uniform')
    era.add('Pier', make_pier_mb(2.6, 0.8), loc=(-11.0, shore_y(-11.0) + 0.4, 0.0),
            instant=False, birth=0.6, dur=0.6, style='grow_y')
    for i, (x, rz) in enumerate(((-9.0, 0.15), (-4.0, -0.1), (4.5, 0.1), (13.5, -0.2))):
        bb = bt.make_boat_mb('ferry' if i == 1 else 'fish')
        era.add(f'Boat_{i}', bb, loc=(x, shore_y(x) - 1.6, -0.42), rot_z=rz,
                instant=False, birth=1.0 + i * 0.12, dur=0.6, style='uniform')
    for i in range(6):
        x = -12.0 + i * 4.6
        tmb = bt.make_tree_tokyo_mb()
        era.add(f'Tree_{i}', tmb, loc=(x, shore_y(x) + 1.5, 0.02),
                instant=False, birth=1.2 + i * 0.1, dur=0.5, style='uniform')
    _people_on_coast(era, rng, -12.0, 12.0, n=14, birth0=1.3)
    era.finalize()
    return era


# ----------------------------------------------------------------------------
# Camera poses: (t, az_deg, el_deg, dist, tx, ty, tz, fx, fy, fz, fstop)
# Loop: cut6 end pose == cut1 start pose.
# ----------------------------------------------------------------------------
CUT_POSES_YOKOHAMA = {
    # cut1: high wide over the present waterfront -> push toward towers
    'cut1': ((1, 156), [
        (0.00, 18.0, 48.0, 70.0, 0.0, 4.0, 0.5, 0.5, 3.0, 0.5, 0.66),
        (0.14, 15.0, 45.0, 62.0, 0.0, 4.5, 0.5, 0.5, 3.5, 0.5, 0.60),
        (0.45, 12.0, 42.0, 54.0, 0.5, 5.0, 0.6, 0.5, 4.0, 0.8, 0.55),
        (1.00, -10.0, 32.0, 44.0, 0.0, 4.5, 0.4, 0.0, 4.0, 0.5, 0.50),
    ], 'smooth'),
    # cut2: low over the sea toward the village (1859)
    'cut2': ((157, 396), [
        (0.00, -10.0, 32.0, 44.0, 0.0, 4.5, 0.4, 0.0, 4.0, 0.5, 0.50),
        (1.00, -8.0, 36.0, 48.0, -4.0, 4.5, 0.5, -4.0, 4.0, 0.6, 0.50),
    ], 'smooth'),
    # cut3: drift along the port — warehouses -> brick customs house
    'cut3': ((397, 606), [
        (0.00, -8.0, 36.0, 48.0, -4.0, 4.5, 0.5, -4.0, 4.0, 0.6, 0.50),
        (1.00, -12.0, 38.0, 50.0, -6.0, 4.0, 0.5, -6.0, 3.8, 0.6, 0.52),
    ], 'smooth'),
    # cut4: over damaged quay -> military base
    'cut4': ((607, 816), [
        (0.00, -12.0, 38.0, 50.0, -6.0, 4.0, 0.5, -6.0, 3.8, 0.6, 0.52),
        (1.00, -16.0, 42.0, 56.0, -8.0, 3.5, 0.5, -8.0, 3.0, 0.6, 0.54),
    ], 'smooth'),
    # cut5: high oblique over shipyard + freight yard
    'cut5': ((817, 1044), [
        (0.00, -16.0, 42.0, 56.0, -8.0, 3.5, 0.5, -8.0, 3.0, 0.6, 0.54),
        (1.00, -6.0, 40.0, 50.0, 2.0, 4.0, 0.5, 2.0, 3.8, 0.6, 0.50),
    ], 'smooth'),
    # cut6: pull back as the skyline assembles -> land on cut1 start pose
    'cut6': ((1045, 1200), [
        (0.00, -6.0, 40.0, 50.0, 2.0, 4.0, 0.5, 2.0, 3.8, 0.6, 0.50),
        (0.55, 10.0, 46.0, 62.0, 0.0, 4.5, 0.5, 0.5, 3.8, 0.5, 0.60),
        (0.85, 16.0, 48.0, 68.0, 0.0, 4.0, 0.5, 0.5, 3.2, 0.5, 0.64),
        (1.00, 18.0, 48.0, 70.0, 0.0, 4.0, 0.5, 0.5, 3.0, 0.5, 0.66),
    ], 'smooth'),
}

ERA_GRADE = {
    1:    dict(sun_e=4.2, sun_c=(1.0, 0.70, 0.46), bg=(0.044, 0.024, 0.062, 1.0), bg_s=0.56),
    157:  dict(sun_e=5.0, sun_c=(1.0, 0.74, 0.50), bg=(0.050, 0.034, 0.018, 1.0), bg_s=0.54),
    397:  dict(sun_e=5.2, sun_c=(1.0, 0.78, 0.56), bg=(0.042, 0.032, 0.024, 1.0), bg_s=0.56),
    607:  dict(sun_e=4.6, sun_c=(0.90, 0.82, 0.66), bg=(0.036, 0.034, 0.030, 1.0), bg_s=0.56),
    817:  dict(sun_e=5.4, sun_c=(0.96, 0.86, 0.68), bg=(0.030, 0.034, 0.042, 1.0), bg_s=0.58),
    1045: dict(sun_e=4.2, sun_c=(1.0, 0.68, 0.46), bg=(0.044, 0.024, 0.062, 1.0), bg_s=0.56),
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


def build_all_yokohama(res=(1080, 1920), samples=12):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bs.SCENE = bpy.context.scene
    bs.SCENE.name = 'Yokohama_Shorts'
    random.seed(1993)
    bs.init_materials()
    bt.add_materials()
    add_materials()
    bs.setup_render_settings(res[0], res[1], samples)
    bs.setup_world_and_lights()
    setup_era_grading()
    build_shared_yokohama()
    eras = [build_prologue(), build_opening(), build_meiji(),
            build_quake(), build_industrial(), build_present_final()]
    bs.CUT_POSES = CUT_POSES_YOKOHAMA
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
    print('[YOKOHAMA] BUILD STATS', stats)
    if '--save-blend' in sys.argv:
        out = os.path.join(bs.ROOT_DIR, 'output', 'yokohama_diorama.blend')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=out)
        print('[YOKOHAMA] saved', out)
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
    scene.render.filepath = os.path.join(outdir, args.prefix)
    frames = list(range(args.start, args.end + 1, args.step))
    t0 = time.time()
    for i, f in enumerate(frames):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(outdir, f'{args.prefix}{f:04d}.png')
        bpy.ops.render.render(write_still=True)
        if (i + 1) % 20 == 0:
            el = time.time() - t0
            print(f'[YOKOHAMA] rendered {i + 1}/{len(frames)} frames, {el:.0f}s elapsed', flush=True)
    print(f'[YOKOHAMA] DONE {len(frames)} frames in {time.time() - t0:.0f}s -> {outdir}')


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
        print(f'[YOKOHAMA] still {f} -> {scene.render.filepath}', flush=True)


def parse_args():
    import argparse
    ap = argparse.ArgumentParser(description='Build / render the Yokohama diorama in Blender 4.5.')
    ap.add_argument('--mode', choices=['build', 'info', 'stills', 'render'], default='build')
    ap.add_argument('--res', default='1080x1920')
    ap.add_argument('--samples', type=int, default=None)
    ap.add_argument('--frames', default='80,300,500,700,900,1100')
    ap.add_argument('--start', type=int, default=1)
    ap.add_argument('--end', type=int, default=1200)
    ap.add_argument('--step', type=int, default=1)
    ap.add_argument('--outdir', default=os.path.join(bs.ROOT_DIR, 'output', 'frames_yokohama'))
    ap.add_argument('--prefix', default='frame_')
    ap.add_argument('--blend', default=os.path.join(bs.ROOT_DIR, 'output', 'yokohama_diorama.blend'))
    ap.add_argument('--overwrite', action='store_true')
    ap.add_argument('--save-blend', action='store_true')
    return ap.parse_args(sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else ap.parse_args([])


def main():
    args = parse_args()
    if args.mode == 'info':
        print('[YOKOHAMA] script loaded; run with --mode build/stills/render')
        return
    samples = args.samples
    if samples is None:
        samples = 12 if args.mode == 'render' else 4
    eras, cam, stats = build_all_yokohama(res=tuple(int(v) for v in args.res.split('x')), samples=samples)
    if args.mode == 'stills':
        render_stills(args)
    elif args.mode == 'render':
        render_frames(args)
    # 'build' mode just builds and prints stats


if __name__ == '__main__':
    main()
