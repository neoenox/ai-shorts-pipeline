# -*- coding: utf-8 -*-
"""
build_akihabara.py -- Akihabara transformation diorama for the 40 s Shorts.

Reuses the Shinjuku pipeline (scripts/build_shorts.py) for materials, mesh
helpers, the Era/pop-in system, camera and render plumbing, but replaces the
city content with six Akihabara eras:

  CUT1  (1-156)    1945  burnt ruins (yaki-no-hara)
  '1949' (157-396) 1949-50 black-market stalls moving under the rail guard
  '1960' (397-606) 1950-60s denki-gai (electric town)
  '1980' (607-786) 1970-80s appliance / AV town
  '1990' (787-1026) 1990s PC specialty shops
  'MODERN' (1027-1200) otaku town with neon signs

Usage (same as build_shorts.py):
  blender -b --factory-startup -P scripts/build_akihabara.py -- --mode stills --frames 80,300,500,700,900,1150 --res 540x960
  blender -b --factory-startup -P scripts/build_akihabara.py -- --mode render --res 1080x1920 --outdir output/frames_akiba --samples 12
"""
import math
import os
import random
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import bpy  # noqa: E402
import build_shorts as bs  # noqa: E402

FPS = bs.FPS
TOTAL_FRAMES = bs.TOTAL_FRAMES
MB = bs.MeshBuilder
MATS = bs.MATS

# New cut boundaries (seconds -> frames @30fps)
AKIBA_CUTS = {
    '1949':   (157, 396, 5.2, 13.2),
    '1960':   (397, 606, 13.2, 20.2),
    '1980':   (607, 786, 20.2, 26.2),
    '1990':   (787, 1026, 26.2, 34.2),
    'MODERN': (1027, 1200, 34.2, 40.0),
}
CUT1 = (1, 156)

TRN_X, TRN_Y = bs.TRN_X, bs.TRN_Y


# ----------------------------------------------------------------------------
# Extra materials (Akihabara-specific)
# ----------------------------------------------------------------------------
def add_materials():
    extra = {
        # ruins / ash
        'ash_ground':   ('#5d564d', 0.96, 0.0, None, 0, 0.30, 7.0, 0.10),
        'rubble':       ('#6e675d', 0.95, 0.0, None, 0, 0.34, 9.0, 0.12),
        'rubble_light': ('#857d6f', 0.95, 0.0, None, 0, 0.34, 9.0, 0.12),
        'burnt_wood':   ('#332a20', 0.90, 0.0, None, 0, 0.30, 10.0, 0.10),
        'char_red':     ('#5e3a2c', 0.90, 0.0, None, 0, 0.30, 10.0, 0.10),
        'paper_white':  ('#e6dfcc', 0.90, 0.0, None, 0, 0.20, 6.0, 0.05),
        # market canvas
        'canvas_cream': ('#d9cbae', 0.88, 0.0, None, 0, 0.26, 8.0, 0.08),
        'canvas_red':   ('#a34f3f', 0.88, 0.0, None, 0, 0.26, 8.0, 0.08),
        'canvas_blue':  ('#3e6a86', 0.88, 0.0, None, 0, 0.26, 8.0, 0.08),
        'canvas_green': ('#52705a', 0.88, 0.0, None, 0, 0.26, 8.0, 0.08),
        # electronics / appliances
        'tube_glass':   ('#c8b490', 0.30, 0.1, None, 0, 0.10, 8.0, 0.02),
        'pc_beige':     ('#cfc4a8', 0.80, 0.0, None, 0, 0.22, 6.0, 0.06),
        'screen_dark':  ('#16202b', 0.25, 0.3, None, 0, 0.06, 8.0, 0.0),
        'screen_glow':  ('#9fd4ff', 0.30, 0.1, '#bfe2ff', 1.4, 0.0, 1.0, 0.0),
        'appliance_w':  ('#e9e7de', 0.55, 0.10, None, 0, 0.14, 8.0, 0.04),
        'appliance_g':  ('#9aa0a2', 0.55, 0.15, None, 0, 0.14, 8.0, 0.04),
        'appliance_k':  ('#2c2f31', 0.60, 0.10, None, 0, 0.14, 8.0, 0.04),
        # neon (emissive)
        'neon_pink':    ('#ff5fa8', 0.40, 0.0, '#ff5fa8', 9.0, 0.0, 1.0, 0.0),
        'neon_cyan':    ('#46e0ff', 0.40, 0.0, '#46e0ff', 8.0, 0.0, 1.0, 0.0),
        'neon_yellow':  ('#ffe066', 0.40, 0.0, '#ffe066', 8.0, 0.0, 1.0, 0.0),
        'neon_green':   ('#7dff9e', 0.40, 0.0, '#7dff9e', 7.0, 0.0, 1.0, 0.0),
        'neon_purple':  ('#b06bff', 0.40, 0.0, '#b06bff', 8.0, 0.0, 1.0, 0.0),
        'neon_white':   ('#fff2d8', 0.40, 0.0, '#fff4dd', 7.0, 0.0, 1.0, 0.0),
        # people
        'coat_red':     ('#7a3b32', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_blue':    ('#3c5a78', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_gray':    ('#5c6066', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_brown':   ('#6b5138', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_green':   ('#47604c', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_black':   ('#2b2d30', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'skin':         ('#e6c3a0', 0.75, 0.0, None, 0, 0.25, 8.0, 0.05),
        'hair':         ('#2c2620', 0.90, 0.0, None, 0, 0.30, 8.0, 0.08),
    }
    for name, args in extra.items():
        if name not in MATS:
            MATS[name] = bs.make_mat(name, *args)


# ----------------------------------------------------------------------------
# Small prop factories
# ----------------------------------------------------------------------------
def make_person_mb(coat='coat_blue', scale=1.0):
    """Tiny stylised pedestrian, ~0.5 units tall."""
    mb = MB()
    mb.cyl_z(0, 0, 0.015, 0.052 * scale, 0.24 * scale, coat, seg=7)
    mb.ellipsoid(0, 0, 0.335 * scale, 0.047 * scale, 0.047 * scale, 0.055 * scale, 'skin', seg=7, rings=4)
    mb.ellipsoid(0, 0, 0.385 * scale, 0.042 * scale, 0.042 * scale, 0.035 * scale, 'hair', seg=7, rings=4)
    return mb


def make_stall_mb(aw='canvas_red', w=0.85, d=0.62, h=0.46):
    """Market stall: 4 posts, counter, sloped canvas awning."""
    mb = MB()
    x0, x1, y0, y1 = -w / 2, w / 2, -d / 2, d / 2
    for px in (x0 + 0.03, x1 - 0.03):
        for py in (y0 + 0.03, y1 - 0.03):
            mb.cyl_z(px, py, 0.02, 0.018, h, 'timber_dark', seg=6)
    mb.box(x0 + 0.02, x1 - 0.02, y0 + 0.02, y1 - 0.02, 0.02, 0.16, 'timber_mid')
    # goods on the counter
    mb.box(x0 + 0.08, x0 + 0.30, y0 + 0.06, y1 - 0.06, 0.16, 0.20, 'tube_glass')
    mb.box(x0 + 0.36, x1 - 0.10, y0 + 0.08, y1 - 0.08, 0.16, 0.235, 'paper_white')
    # sloped canvas awning (front lower than back)
    zb, zt = h + 0.02, h + 0.085
    yfront = y0 - 0.16
    mb.quad([(x0 - 0.04, yfront, zb - 0.035), (x1 + 0.04, yfront, zb - 0.035),
             (x1 + 0.04, y1 + 0.04, zt), (x0 - 0.04, y1 + 0.04, zt)], aw)
    mb.box(x0 - 0.04, x1 + 0.04, yfront - 0.02, yfront + 0.01, zb - 0.045, zb - 0.01, aw)
    return mb


def make_crate_mb(w=0.22, h=0.20):
    mb = MB()
    mb.box(-w / 2, w / 2, -w / 2, w / 2, 0.02, h, 'timber_mid')
    mb.box(-w / 2, w / 2, -w / 2, w / 2, h - 0.015, h + 0.01, 'timber_dark')
    return mb


def make_tube_cluster_mb(seed=0, n=9):
    """Loose vacuum tubes / radio parts on a small table."""
    rng = random.Random(seed)
    mb = MB()
    mb.box(-0.34, 0.34, -0.22, 0.22, 0.02, 0.075, 'timber_mid')
    for _ in range(n):
        x = rng.uniform(-0.28, 0.28); y = rng.uniform(-0.16, 0.16)
        r = rng.uniform(0.018, 0.032)
        if rng.random() < 0.35:
            mb.cyl_z(x, y, 0.075, r, rng.uniform(0.05, 0.11), 'tube_glass', seg=7)
        else:
            mb.box(x - r, x + r, y - r * 0.8, y + r * 0.8, 0.075, 0.075 + rng.uniform(0.03, 0.07),
                   rng.choice(['pc_beige', 'appliance_g', 'paper_white']))
    return mb


def make_radio_parts_mb(seed=1, n=12):
    """Denser parts tray for the 1950s-60s shops."""
    rng = random.Random(seed)
    mb = MB()
    mb.box(-0.42, 0.42, -0.30, 0.30, 0.02, 0.085, 'timber_dark')
    for _ in range(n):
        x = rng.uniform(-0.36, 0.36); y = rng.uniform(-0.24, 0.24)
        r = rng.uniform(0.016, 0.030)
        kind = rng.random()
        if kind < 0.4:
            mb.cyl_z(x, y, 0.085, r, rng.uniform(0.05, 0.12), 'tube_glass', seg=7)
        elif kind < 0.7:
            mb.box(x - r * 1.4, x + r * 1.4, y - r, y + r, 0.085, 0.085 + rng.uniform(0.04, 0.09),
                   rng.choice(['pc_beige', 'appliance_g', 'sign_teal']))
        else:
            mb.cyl_z(x, y, 0.085, r * 0.7, rng.uniform(0.02, 0.05), 'steel_dark', seg=6)
    return mb


def make_monitor_mb(screen='screen_dark', w=0.30, h=0.26):
    """CRT-ish monitor on a small desk."""
    mb = MB()
    mb.box(-w / 2 - 0.015, w / 2 + 0.015, -0.10, 0.10, 0.02, 0.115, 'appliance_k')
    mb.box(-w / 2 - 0.03, w / 2 + 0.03, -0.02, 0.02, 0.02, 0.26 + 0.10, 'appliance_g')
    mb.box(-w / 2, w / 2, -0.015, 0.015, 0.36, 0.36 + h, 'appliance_k')
    mb.quad([(-w / 2 + 0.02, -0.012, 0.375), (w / 2 - 0.02, -0.012, 0.375),
             (w / 2 - 0.02, -0.012, 0.375 + h - 0.04), (-w / 2 + 0.02, -0.012, 0.375 + h - 0.04)], screen)
    mb.box(-0.05, 0.05, 0.09, 0.13, 0.115, 0.15, 'pc_beige')
    return mb


def make_appliance_display_mb(kind=0):
    """Sidewalk display of a white-goods appliance."""
    mb = MB()
    if kind == 0:  # washer
        mb.box(-0.16, 0.16, -0.14, 0.14, 0.02, 0.42, 'appliance_w')
        mb.cyl_z(0, -0.145, 0.16, 0.075, 0.02, 'screen_dark', seg=10)
    elif kind == 1:  # TV
        mb.box(-0.20, 0.20, -0.05, 0.05, 0.28, 0.62, 'appliance_k')
        mb.quad([(-0.17, -0.062, 0.33), (0.17, -0.062, 0.33), (0.17, -0.062, 0.57), (-0.17, -0.062, 0.57)],
                'screen_dark')
        mb.box(-0.07, 0.07, -0.03, 0.03, 0.02, 0.28, 'appliance_g')
    else:  # fridge
        mb.box(-0.14, 0.14, -0.12, 0.12, 0.02, 0.58, 'appliance_w')
        mb.box(-0.145, -0.135, -0.125, 0.125, 0.30, 0.33, 'appliance_g')
    return mb


def make_neon_mb(color='neon_pink', w=0.16, h=1.1, vertical=True):
    """Iconic Akihabara vertical neon sign: pole + glowing blade."""
    mb = MB()
    if vertical:
        mb.box(-w / 2 - 0.025, w / 2 + 0.025, -0.025, 0.025, 0.02, h + 0.12, 'steel_dark')
        mb.box(-w / 2, w / 2, -0.045, 0.045, 0.10, h, color)
        # second shorter blade below the main one (classic double-blade look)
        mb.box(-w / 2 * 0.8, w / 2 * 0.8, -0.045, 0.045, 0.10, h * 0.55, color)
        mb.box(-w / 2 - 0.02, -w / 2, -0.055, 0.055, 0.08, h + 0.05, 'sign_dark')
        mb.box(w / 2, w / 2 + 0.02, -0.055, 0.055, 0.08, h + 0.05, 'sign_dark')
    else:
        mb.box(-w / 2 - 0.025, w / 2 + 0.025, -0.025, 0.025, h - 0.12, h + 0.02, 'steel_dark')
        mb.box(-w / 2, w / 2, -0.045, 0.045, 0.02, h - 0.12, color)
        mb.box(-w / 2 * 0.8, w / 2 * 0.8, -0.045, 0.045, 0.02, (h - 0.12) * 0.55, color)
    return mb


def make_kanban_mb(color='neon_pink', w=0.9, h=0.28, z0=1.15):
    """Horizontal shopfront neon board with a mounting pole (faces -y)."""
    mb = MB()
    # mounting pole at the right end, rising from the sidewalk
    mb.box(w / 2 - 0.02, w / 2 + 0.06, -0.03, 0.03, 0.02, z0 + h + 0.10, 'steel_dark')
    mb.box(-w / 2 - 0.03, w / 2 + 0.03, -0.05, 0.05, z0, z0 + h + 0.06, 'sign_dark')
    mb.box(-w / 2, w / 2, -0.065, 0.065, z0 + 0.03, z0 + h + 0.03, color)
    # small vertical tick marks like painted signage
    for k in range(3):
        mb.box(-w / 2 + 0.08 + k * (w - 0.2) / 2, -w / 2 + 0.13 + k * (w - 0.2) / 2,
               -0.075, 0.075, z0 + 0.05, z0 + h - 0.02, 'sign_dark')
    return mb


def make_neon_panel_mb(color='neon_cyan', s=0.42, z0=2.0):
    """Square facade neon panel (building-mounted, multi-color layer)."""
    mb = MB()
    mb.box(-s / 2 - 0.03, s / 2 + 0.03, -0.04, 0.04, z0, z0 + s + 0.06, 'sign_dark')
    mb.box(-s / 2, s / 2, -0.055, 0.055, z0 + 0.03, z0 + s + 0.03, color)
    return mb


def make_roofband_mb(w=1.0, color='neon_white'):
    """Horizontal rooftop sign band (faces -y); era marker for skyline reads."""
    mb = MB()
    mb.box(-w / 2, w / 2, -0.05, 0.05, 0.0, 0.24, 'sign_dark')
    mb.box(-w / 2 + 0.04, w / 2 - 0.04, -0.075, 0.075, 0.04, 0.20, color)
    return mb


def make_vending_mb(color='appliance_w'):
    mb = MB()
    mb.box(-0.20, 0.20, -0.16, 0.16, 0.02, 0.92, color)
    mb.box(-0.17, 0.17, -0.175, -0.15, 0.60, 0.84, 'screen_glow')
    mb.box(-0.17, 0.17, -0.175, -0.155, 0.30, 0.55, 'sign_teal')
    mb.box(-0.20, 0.20, -0.165, -0.145, 0.86, 0.92, 'appliance_k')
    return mb


def make_rubble_mb(seed=0, count=14, spread=0.9):
    rng = random.Random(seed)
    mb = MB()
    for _ in range(count):
        x = rng.uniform(-spread, spread); y = rng.uniform(-spread, spread)
        r = rng.uniform(0.05, 0.20)
        mat = rng.choice(['rubble', 'rubble_light', 'burnt_wood', 'char_red', 'stone_gray'])
        mb.ellipsoid(x, y, r * 0.35, r, r * rng.uniform(0.7, 1.1), r * rng.uniform(0.4, 0.7), mat,
                     seg=6, rings=3)
    return mb


def make_ruined_bldg_mb(seed=0, w=1.0, d=1.0, h=0.9):
    """Burnt-out wooden frame: corner posts + low charred walls, no roof."""
    rng = random.Random(seed)
    mb = MB()
    x0, x1, y0, y1 = -w / 2, w / 2, -d / 2, d / 2
    for px in (x0, x1):
        for py in (y0, y1):
            hh = h * rng.uniform(0.45, 1.0)
            mb.box(px - 0.035, px + 0.035, py - 0.035, py + 0.035, 0.02, hh, 'burnt_wood')
    # partial walls (some sides collapsed)
    for side in ('S', 'N', 'E', 'W'):
        if rng.random() < 0.35:
            continue
        wh = h * rng.uniform(0.15, 0.55)
        if side == 'S':
            mb.box(x0, x1, y0 - 0.02, y0 + 0.05, 0.02, wh, rng.choice(['char_red', 'brick_dark', 'burnt_wood']))
        elif side == 'N':
            mb.box(x0, x1, y1 - 0.05, y1 + 0.02, 0.02, wh, rng.choice(['char_red', 'brick_dark', 'burnt_wood']))
        elif side == 'E':
            mb.box(x1 - 0.05, x1 + 0.02, y0, y1, 0.02, wh, rng.choice(['char_red', 'brick_dark', 'burnt_wood']))
        else:
            mb.box(x0 - 0.02, x0 + 0.05, y0, y1, 0.02, wh, rng.choice(['char_red', 'brick_dark', 'burnt_wood']))
    # fallen roof beam
    if rng.random() < 0.7:
        mb.obox(rng.uniform(-w * 0.2, w * 0.2), rng.uniform(-d * 0.2, d * 0.2), 0.10,
                w * rng.uniform(0.5, 0.9), 0.07, 0.07, 'burnt_wood', rot=rng.uniform(-0.4, 0.4))
    return mb


def make_station_block_mb(w=1.5, d=1.6, h=1.5, wall='bld_cream', sign_mat='sign_teal', seed=0):
    """Small station-building-like block with a blank sign band."""
    mb = bs.make_block_mb(w=w, d=d, h=h, wall=wall, win='window_dark', accent='roof_slate',
                          floors=2, cols_s=2, cols_e=2, rng=random.Random(seed), shopfront=True,
                          roofbox=True, sign=False, glass_band=False)
    x0, x1, y0 = -w / 2, w / 2, -d / 2
    mb.box(-w * 0.36, w * 0.36, y0 - 0.10, y0 - 0.04, h - 0.02, h + 0.22, sign_mat)
    mb.box(-w * 0.30, w * 0.30, y0 - 0.115, y0 - 0.10, h + 0.04, h + 0.18, 'sign_white')
    return mb


# ----------------------------------------------------------------------------
# Shared district layout helpers
# ----------------------------------------------------------------------------
def ground_mb(mat='ground_asphalt'):
    mb = MB()
    mb.box(-TRN_X + .02, TRN_X - .02, -TRN_Y + .02, TRN_Y - .02, 0.004, 0.018, mat)
    return mb


def roads_mb(kind='modern'):
    """Roads + sidewalks. Main EW street at y=-6, NS street x=4.6, rail forecourt."""
    mb = MB()
    # main street (EW) y -6.9..-5.1
    mb.box(-7.55, 7.55, -6.90, -5.10, 0.030, 0.043, 'road_asphalt')
    mb.box(-7.55, 7.55, -5.10, -4.92, 0.030, 0.058, 'sidewalk')
    mb.box(-7.55, 7.55, -7.08, -6.90, 0.030, 0.058, 'sidewalk')
    # NS street x 4.3..5.1
    mb.box(4.30, 5.10, -11.30, 11.60, 0.030, 0.043, 'road_asphalt_l')
    mb.box(4.10, 4.30, -11.30, 11.60, 0.030, 0.058, 'sidewalk')
    mb.box(5.10, 5.30, -11.30, 11.60, 0.030, 0.058, 'sidewalk')
    # plaza in front of the station (x 3.4..4.3, y -3..2)
    mb.box(3.40, 4.30, -3.00, 2.00, 0.030, 0.047, 'plaza')
    # dashed centre line on main street
    for k in range(14):
        xx = -6.8 + k * 1.05
        mb.box(xx - .20, xx + .20, -6.00, -5.96, 0.043, 0.046, 'line_white')
    return mb


def rail_atgrade_mb(era, modern_stripe='route_chuo', z=0.03):
    """At-grade twin track along Y around x=0.4..1.6 (1945 ruins era)."""
    for i, xx in enumerate((0.45, 1.15)):
        tmb = bs.track_mb([(0.0, 0.0), (0.0, 22.6)], gauge=.29, ballast_w=.55,
                          ballast_mat='ballast_gray', tie_mat='tie_brown' if modern_stripe is None else 'tie_concrete',
                          stripe_mat=modern_stripe, z=0.0, tie_spacing=.36)
        era.add(f'Track_{i+1}', tmb, loc=(xx, -11.30, z), instant=True)


def rail_elevated_mb(era, tag='', stripe='route_chuo', ties='tie_concrete'):
    """Elevated guard deck (the 'guard-shita' roof) with twin tracks on top.
    Deck: x 1.75..3.45, y -11..11, slab at z 1.50-1.66, pillars every ~2.3."""
    emb = MB()
    x0, x1 = 1.75, 3.45
    emb.box(x0, x1, -11.30, 11.60, 1.50, 1.66, 'concrete')
    emb.box(x0 - 0.03, x1 + 0.03, -11.30, 11.60, 1.66, 1.70, 'concrete_light')
    # edge beams
    emb.box(x0 - 0.02, x0 + 0.10, -11.30, 11.60, 1.70, 1.86, 'concrete_dark')
    emb.box(x1 - 0.10, x1 + 0.02, -11.30, 11.60, 1.70, 1.86, 'concrete_dark')
    # pillars
    for yy in (-10.4, -8.1, -5.8, -3.5, -1.2, 1.1, 3.4, 5.7, 8.0, 10.3):
        for xx in (1.95, 3.25):
            emb.box(xx - 0.11, xx + 0.11, yy - 0.11, yy + 0.11, 0.03, 1.50, 'concrete_dark')
            emb.box(xx - 0.16, xx + 0.16, yy - 0.16, yy + 0.16, 0.03, 0.10, 'concrete')
    era.add(f'GuardDeck_{tag}', emb, instant=True)
    # tracks on the deck
    for i, xx in enumerate((2.15, 2.85)):
        tmb = bs.track_mb([(0.0, 0.0), (0.0, 22.9)], gauge=.28, ballast_w=.50,
                          ballast_mat='ballast_modern', tie_mat=ties, stripe_mat=stripe,
                          z=0.0, tie_spacing=.34)
        era.add(f'TrackElev_{tag}_{i+1}', tmb, loc=(xx, -11.35, 1.72), instant=True)
    # a couple of trains for life
    return


def add_people(era, rng, spots, prefix='Person', z=0.05, birth0=0.3, scale_range=(0.85, 1.1)):
    coats = ['coat_red', 'coat_blue', 'coat_gray', 'coat_brown', 'coat_green', 'coat_black',
             'coat_blue', 'coat_gray', 'coat_red']
    meshes = {}
    for i, (x, y) in enumerate(spots):
        coat = coats[i % len(coats)]
        if coat not in meshes:
            meshes[coat] = bs.mb_to_mesh(make_person_mb(coat), f'{era.key}__VAR_person_{coat}')
        sc = rng.uniform(*scale_range)
        era.add_instance(f'{prefix}_{i:02d}', meshes[coat], loc=(x, y, z), rot_z=rng.uniform(0, 6.28),
                         scale=(sc, sc, sc),
                         instant=False, birth=birth0 + rng.uniform(0, 0.5), dur=0.45, style='uniform')
    return


def scatter_avoid_blocks(era, rng, variants, count, avoid, z=0.048, birth0=0.05, spacing=0.14, **kw):
    return bs.scatter_instances(era, 'Block', rng, variants, avoid, count=count, z=z,
                                birth_base=birth0, birth_radius=kw.pop('birth_radius', 0.05),
                                birth_center=kw.pop('birth_center', (0.5, 0.0)),
                                birth_jitter=kw.pop('birth_jitter', 0.2), dur=kw.pop('dur', 0.42),
                                spacing=spacing, max_tries=kw.pop('max_tries', 20000), **kw)


# ----------------------------------------------------------------------------
# CUT 1: 1945 burnt ruins
# ----------------------------------------------------------------------------
def build_era_ruins():
    fs, fe = CUT1
    era = bs.Era('RUINS', '01_1945_Ruins', [(fs, fe)], cut_start_for_pops=fs)
    bs.add_cover(era, 'Cover_Earth')
    era.add('Ground_Ash', ground_mb('ash_ground'), instant=True)
    # ash drifts / dirt patches
    rng = random.Random(1945)
    mb = MB()
    for _ in range(40):
        x = rng.uniform(-7.4, 7.4); y = rng.uniform(-11.4, 11.4)
        r = rng.uniform(0.25, 0.8)
        mb.ellipsoid(x, y, 0.035, r, r * rng.uniform(0.6, 1.0), 0.028,
                     rng.choice(['rubble_light', 'road_dirt', 'ash_ground']), seg=7, rings=3)
    era.add('Ash_Drifts', mb, instant=True)
    # broken rail embankment (the old line survived as a scar)
    for i, xx in enumerate((0.45, 1.15)):
        tmb = bs.track_mb([(0.0, 0.0), (0.0, 22.6)], gauge=.29, ballast_w=.55,
                          ballast_mat='rubble', tie_mat='burnt_wood', stripe_mat=None,
                          z=0.0, tie_spacing=.5)
        era.add(f'Track_Broken_{i+1}', tmb, loc=(xx, -11.30, 0.03), instant=True)
    # ruined building frames scattered through the district
    ruins_specs = [
        (-5.6, -7.6, 1.0, 0.85), (-3.4, -8.4, 1.15, 0.95), (-1.2, -7.2, 0.9, 0.8),
        (0.2, -9.6, 1.1, 0.9), (2.4, -8.2, 0.95, 0.85), (4.6, -7.8, 1.05, 0.9),
        (-6.2, -3.6, 1.0, 0.9), (-4.0, -2.4, 0.9, 0.8), (-2.0, -4.2, 1.1, 0.95),
        (0.4, -2.6, 0.85, 0.75), (2.6, -4.0, 1.0, 0.85), (5.0, -3.4, 0.95, 0.8),
        (-5.4, 0.8, 0.95, 0.85), (-3.0, 1.6, 1.05, 0.9), (-0.6, 0.6, 0.9, 0.8),
        (1.8, 1.8, 1.0, 0.85), (4.2, 0.8, 0.95, 0.8), (6.0, -0.6, 1.05, 0.9),
        (-4.8, 4.6, 0.95, 0.85), (-1.8, 5.2, 1.0, 0.9), (0.8, 4.4, 0.9, 0.8),
        (3.0, 5.6, 1.05, 0.85), (5.4, 4.8, 0.95, 0.8), (-6.0, 8.2, 0.9, 0.8),
        (-3.4, 8.8, 1.0, 0.85), (0.2, 8.4, 0.95, 0.85), (3.8, 9.0, 0.9, 0.8),
        (6.0, 8.0, 1.0, 0.85), (-5.0, 10.6, 0.9, 0.8), (1.0, 10.8, 0.95, 0.85),
    ]
    # build a few ruin variants and reuse
    variants = []
    for i in range(4):
        mbb = make_ruined_bldg_mb(seed=100 + i, w=rng.uniform(0.85, 1.15), d=rng.uniform(0.8, 1.1),
                                  h=rng.uniform(0.75, 1.05))
        variants.append({'mesh': bs.mb_to_mesh(mbb, f'VAR_ruin_{i}'), 'w': 1.25, 'd': 1.25, 'h': 1.1})
    avoid = [(-1.4, 3.9, -11.6, 11.6), (4.0, 5.6, -11.6, 11.6)]
    placed, prects = bs.scatter_instances(era, 'Ruin', rng, variants, avoid, count=len(ruins_specs),
                                          z=0.045, instant=True, spacing=0.10, rot_choices=(0.0, math.pi / 2),
                                          max_tries=8000)
    # rubble piles (denser for a stronger burnt-skyline silhouette)
    for i in range(26):
        x = rng.uniform(-6.8, 6.8); y = rng.uniform(-10.8, 10.8)
        if bs.rects_overlap((x - .5, x + .5, y - .5, y + .5), (-1.4, 3.9, -11.6, 11.6)):
            continue
        rmb = make_rubble_mb(seed=300 + i, count=rng.randint(10, 20), spread=rng.uniform(0.4, 0.8))
        era.add(f'Rubble_{i:02d}', rmb, loc=(x, y, 0.04), instant=True)
    # a few upright burnt poles / wires
    for i, (x, y) in enumerate(((-5.8, -5.4), (-0.8, -5.2), (3.4, -5.6), (5.8, 2.2), (-5.2, 3.4))):
        pmb = MB()
        pmb.cyl_z(0, 0, 0.02, 0.03, rng.uniform(0.7, 1.3), 'burnt_wood', seg=6)
        pmb.obox(0.0, 0.0, 0.55, rng.uniform(0.3, 0.7), 0.03, 0.03, 'burnt_wood',
                 rot=rng.uniform(-0.5, 0.5))
        era.add(f'BurntPole_{i}', pmb, loc=(x, y, 0.04), rot_z=rng.uniform(0, 3.14), instant=True)
    # smoke columns (slow rise over the cut)
    for i, (x, y, h) in enumerate(((-3.2, -6.4, 2.2), (1.2, -4.0, 2.8), (4.8, -1.5, 2.4))):
        smb = MB()
        smb.ellipsoid(0, 0, 0, 0.16, 0.16, 0.30, 'smoke', seg=7, rings=4)
        ob = era.add(f'Smoke_{i}', smb, loc=(x, y, 0.5), instant=True)
        era.objects[-1].scale = (0.001, 0.001, 0.001)
        key_scale = bs.key_scale
        key_scale(ob, [(fs - 1, (0.001, 0.001, 0.001)), (fs + 10, (0.5, 0.5, 0.5)),
                       (fs + int((fe - fs) * 0.7), (1.0, 1.0, 1.0)),
                       (fe, (1.15, 1.15, 1.15))], interp='BEZIER')
        bs.key_axis(ob, 2, [(fs - 1, 0.4), (fe, 0.4 + h)], interp='BEZIER', auto_clamped=True)
        bs.key_axis(ob, 0, [(fs - 1, x), (fe, x + 0.4)], interp='BEZIER', auto_clamped=True)
    era.finalize()
    return era


# ----------------------------------------------------------------------------
# Shared post-war district builder (1949 / 1960 / 1980 / 1990 / MODERN)
# ----------------------------------------------------------------------------
def build_postwar_base(era, rng, opts):
    """Ground, roads, elevated rail guard, station block. opts tune density."""
    era.add('Ground_Base', ground_mb('ground_asphalt' if opts.get('modern') else 'ground_field'), instant=True)
    era.add('Roads', roads_mb(), instant=True)
    rail_elevated_mb(era, tag=era.key, stripe=opts.get('stripe', 'route_chuo'),
                     ties=opts.get('ties', 'tie_concrete'))
    # station building near the forecourt
    st = make_station_block_mb(w=opts.get('st_w', 1.5), d=opts.get('st_d', 1.6),
                               h=opts.get('st_h', 1.5), wall=opts.get('st_wall', 'bld_cream'),
                               sign_mat=opts.get('st_sign', 'sign_teal'), seed=opts.get('seed', 7))
    era.add('Station_Block', st, loc=(4.0, -0.6, 0.048), instant=True, bevel=0.015)


def add_guard_shops(era, rng, n_stalls, n_shops, stall_specs=None, shop_z=0.048):
    """Market stalls + tiny shops tucked under the elevated guard (y -4.5..4.5)."""
    canvases = ['canvas_red', 'canvas_blue', 'canvas_green', 'canvas_cream']
    stall_variants = []
    for i, aw in enumerate(canvases):
        smb = make_stall_mb(aw=aw, w=rng.uniform(0.60, 0.74), d=rng.uniform(0.48, 0.60),
                            h=rng.uniform(0.40, 0.50))
        stall_variants.append({'mesh': bs.mb_to_mesh(smb, f'VAR_stall_{i}'), 'w': 0.8, 'd': 0.65, 'h': 0.55})
    spots = []
    # guard-shita market: dense columns running north-south under the deck
    for col_x in (1.95, 2.45, 2.95, 3.38):
        for k in range(16):
            y = -4.55 + k * 0.60 + rng.uniform(-0.05, 0.05)
            spots.append((col_x + rng.uniform(-0.05, 0.05), y))
    # front row spilling out from under the deck's south edge (market crowdedness)
    for k in range(6):
        spots.append((-0.7 + k * 0.72 + rng.uniform(-0.04, 0.04), -5.15 + rng.uniform(-0.05, 0.05)))
    rng.shuffle(spots)
    for i, (x, y) in enumerate(spots[:n_stalls]):
        v = stall_variants[i % len(stall_variants)]
        era.add_instance(f'Stall_{i:02d}', v['mesh'], loc=(x, y, 0.048 + v.get('zoff', 0)),
                         rot_z=rng.uniform(-0.08, 0.08),
                         instant=False, birth=0.15 + i * 0.05 + rng.uniform(0, 0.2), dur=0.4,
                         style='uniform')
    # crates & parts tables between stalls (market era only)
    if n_stalls > 0:
        crate_mesh = bs.mb_to_mesh(make_crate_mb(), 'VAR_crate')
        tube_meshes = [bs.mb_to_mesh(make_tube_cluster_mb(seed=s), f'VAR_tubes_{s}') for s in range(3)]
        for i, (x, y) in enumerate(spots[n_stalls:n_stalls + 16]):
            if i % 2 == 0:
                era.add_instance(f'Crate_{i:02d}', crate_mesh, loc=(x + 0.1, y - 0.15, 0.048),
                                 rot_z=rng.uniform(0, 3), instant=False,
                                 birth=0.3 + rng.uniform(0, 0.4), dur=0.35, style='uniform')
            else:
                era.add_instance(f'Tubes_{i:02d}', tube_meshes[i % 3], loc=(x - 0.05, y + 0.18, 0.048),
                                 rot_z=rng.uniform(0, 3), instant=False,
                                 birth=0.3 + rng.uniform(0, 0.4), dur=0.35, style='uniform')
    # permanent small shops under the guard (for later eras; they replace the stalls)
    if n_shops > 0:
        shop_variants = []
        specs = [
            dict(w=.62, d=.68, h=.85, wall='bld_cream', accent='awning_red', sign=True),
            dict(w=.68, d=.72, h=1.0, wall='bld_sand', accent='awning_green', sign=True),
            dict(w=.58, d=.65, h=.8, wall='timber_mid', accent='awning_blue', sign=False),
            dict(w=.65, d=.70, h=.95, wall='bld_teal', accent='awning_cream', sign=True),
        ]
        for i, s in enumerate(specs):
            mbk = bs.make_block_mb(w=s['w'], d=s['d'], h=s['h'], wall=s['wall'], win='window_dark',
                                   accent=s['accent'], floors=1, cols_s=1, cols_e=1,
                                   rng=random.Random(50 + i), shopfront=True, roofbox=True,
                                   sign=s['sign'], base_mat='concrete_dark')
            shop_variants.append({'mesh': bs.mb_to_mesh(mbk, f'VAR_guardshop_{i}'),
                                  'w': s['w'] + .08, 'd': s['d'] + .06, 'h': s['h']})
        shop_spots = []
        for col_x in (1.95, 2.68, 3.38):
            for k in range(12):
                shop_spots.append((col_x + rng.uniform(-0.04, 0.04),
                                   -4.4 + k * 0.80 + rng.uniform(-0.05, 0.05)))
        rng.shuffle(shop_spots)
        for i, (x, y) in enumerate(shop_spots[:n_shops]):
            v = shop_variants[i % len(shop_variants)]
            era.add_instance(f'GuardShop_{i:02d}', v['mesh'], loc=(x, y, shop_z),
                             rot_z=rng.uniform(-0.06, 0.06),
                             instant=False, birth=0.4 + i * 0.06, dur=0.45, style='uniform')


def add_city_rows(era, rng, variants, rows, avoid, z=0.048, birth0=0.1):
    """Place shop/block variants along explicit rows (street walls)."""
    placed_rects = []
    idx = 0
    for (x, y, rot) in rows:
        v = variants[idx % len(variants)]
        idx += 1
        ob = era.add_instance(f'Row_{idx:02d}', v['mesh'], loc=(x, y, z), rot_z=rot,
                              instant=False, birth=birth0 + idx * 0.05 + rng.uniform(0, 0.1),
                              dur=0.42, style='uniform')
        w = v['w'] if abs(math.sin(rot)) < 0.5 else v['d']
        d = v['d'] if abs(math.sin(rot)) < 0.5 else v['w']
        placed_rects.append((x - w / 2 - .1, x + w / 2 + .1, y - d / 2 - .1, y + d / 2 + .1))
    return placed_rects


# ----------------------------------------------------------------------------
# Era builders
# ----------------------------------------------------------------------------
def build_era_1949():
    fs, fe, _, _ = AKIBA_CUTS['1949']
    era = bs.Era('1949', '02_1949_Market', [(fs, fe)], cut_start_for_pops=fs)
    bs.add_cover(era, 'Cover_Earth')
    rng = random.Random(1949)
    build_postwar_base(era, rng, dict(st_h=1.3, st_wall='timber_mid', st_sign='sign_red', seed=11))
    add_guard_shops(era, rng, n_stalls=38, n_shops=0)
    # low wooden shops along the main street (south side faces camera)
    vshop = []
    for i, s in enumerate([
        dict(w=.9, d=1.0, h=.8, wall='timber_mid', accent='awning_red', sign=True),
        dict(w=1.0, d=1.1, h=.9, wall='plaster_cream', accent='awning_blue', sign=True),
        dict(w=.85, d=.95, h=.75, wall='timber_light', accent='awning_green', sign=False),
        dict(w=.95, d=1.05, h=.85, wall='bld_sand', accent='awning_red', sign=True)]):
        mbk = bs.make_block_mb(w=s['w'], d=s['d'], h=s['h'], wall=s['wall'], win='window_dark',
                               accent=s['accent'], floors=1, cols_s=1, cols_e=1,
                               rng=random.Random(60 + i), shopfront=True, roofbox=False,
                               sign=s['sign'], base_mat='concrete_dark')
        vshop.append({'mesh': bs.mb_to_mesh(mbk, f'VAR_1949shop_{i}'), 'w': s['w'] + .12,
                      'd': s['d'] + .08, 'h': s['h']})
    rows = []
    for i, x in enumerate((-6.6, -5.6, -4.6, -3.6, -2.6, -1.6, -0.6, 0.6, 1.6, 6.8, 7.4)):
        rows.append((x, -4.35, 0.0))
    for i, x in enumerate((-6.8, -5.4, -3.8, 6.4, 7.2)):
        rows.append((x, -7.75, math.pi))
    avoid = [(-1.4, 3.9, -11.6, 11.6), (4.0, 5.6, -11.6, 11.6), (3.3, 4.4, -3.2, 2.2)]
    prects = add_city_rows(era, rng, vshop, rows, avoid, birth0=0.3)
    # scatter a few more small blocks in the north
    placed, _ = scatter_avoid_blocks(era, rng, vshop, 6, avoid + prects, z=0.048, birth0=0.5,
                                     spacing=0.14, max_tries=12000)
    # people: market crowd
    spots = [(-5.5, -5.6), (-4.2, -5.4), (-2.9, -5.7), (-1.4, -5.5), (0.2, -5.6), (1.4, -5.4),
             (2.4, -2.8), (2.6, -0.6), (2.4, 1.6), (3.6, -1.8), (-3.4, -5.5), (5.6, -5.5),
             (6.4, -2.0), (-0.5, 3.4), (1.4, 3.6), (5.0, 1.0),
             # crowd packed under the guard deck
             (2.3, -3.6), (2.5, -1.2), (2.2, 0.7), (3.0, 2.6), (1.9, -2.3), (3.2, -0.6),
             (2.6, 3.5), (1.8, 1.3), (3.3, -3.1), (2.1, 4.1), (2.9, -4.0)]
    add_people(era, rng, spots, prefix='P49', birth0=0.5)
    # a truck and a car on the main street
    for i, (col, kind, x, y, rot) in enumerate((('car_dark', 'truck', -2.0, -6.45, 0.0),
                                              ('car_white', 'car', 5.4, -5.75, math.pi))):
        cm = bs.make_car_mb(color=col, kind=kind)
        car = era.add(f'Vehicle_{i}', cm, loc=(x, y, 0.048), rot_z=rot, instant=True)
        axis = 0
        v0, v1 = (x - 1.5, x + 1.5) if rot == 0 else (x + 1.5, x - 1.5)
        bs.key_axis(car, axis, [(fs, v0), (fe, v1)], interp='LINEAR', auto_clamped=False)
    era.finalize()
    return era


def build_era_1960():
    fs, fe, _, _ = AKIBA_CUTS['1960']
    era = bs.Era('1960', '03_1960s_Denki', [(fs, fe)], cut_start_for_pops=fs)
    bs.add_cover(era, 'Cover_Earth')
    rng = random.Random(1960)
    build_postwar_base(era, rng, dict(st_h=1.8, st_wall='bld_cream', st_sign='sign_teal', seed=21))
    add_guard_shops(era, rng, n_stalls=0, n_shops=14)
    # mid-rise blocks along both sides of the main street + north district
    variants = bs.make_midrise_variants_1960(1960)
    # force a couple of taller blocks near the station for the 'electric town' skyline
    rows = []
    xs_s = [-6.9, -5.9, -4.9, -3.9, -2.9, -1.9, -0.9, 0.4, 7.6]
    for i, x in enumerate(xs_s):
        rows.append((x, -4.45, 0.0))
    xs_n = [-6.6, -5.2, -3.6, 6.6, 7.4]
    for x in xs_n:
        rows.append((x, -7.8, math.pi))
    # north side of rail: a second row behind the guard
    for i, x in enumerate((-5.6, -3.4, -1.2, 6.6, 7.5)):
        rows.append((x, 6.4 + (i % 2) * 1.1, 0.0))
    avoid = [(-1.4, 3.9, -11.6, 11.6), (4.0, 5.6, -11.6, 11.6), (3.3, 4.4, -3.2, 2.2)]
    prects = add_city_rows(era, rng, variants, rows, avoid, birth0=0.15)
    placed, _ = scatter_avoid_blocks(era, rng, variants, 10, avoid + prects, z=0.048,
                                     birth0=0.3, spacing=0.13, max_tries=20000)
    # radio antenna tower (skyline accent, west side)
    at = MB()
    at.box(-0.05, 0.05, -0.05, 0.05, 0.02, 3.4, 'steel_dark')
    for k in range(4):
        z = 0.8 + k * 0.62
        at.box(-0.34 + k * 0.05, 0.34 - k * 0.05, -0.03, 0.03, z, z + 0.04, 'steel_dark')
    era.add('Radio_Antenna', at, loc=(-5.9, -1.5, 0.05), instant=False, birth=0.6, dur=0.7,
            style='grow_xy')
    # parts stalls on the sidewalk (radio parts still sold openly)
    parts_meshes = [bs.mb_to_mesh(make_radio_parts_mb(seed=s), f'VAR_parts_{s}') for s in range(3)]
    for i, (x, y) in enumerate(((-5.9, -5.0), (-4.7, -5.2), (-3.4, -4.9), (0.4, -5.1), (1.8, -5.0),
                                (6.2, -5.2), (-1.8, 5.6), (2.2, 6.2))):
        era.add_instance(f'Parts_{i:02d}', parts_meshes[i % 3], loc=(x, y, 0.048),
                         rot_z=rng.uniform(0, 3.14), instant=False,
                         birth=0.5 + rng.uniform(0, 0.5), dur=0.4, style='uniform')
    spots = [(-5.8, -5.5), (-4.4, -5.3), (-2.8, -5.6), (-1.2, -5.4), (0.6, -5.5), (2.0, -5.3),
             (3.4, -5.4), (5.8, -5.6), (-3.0, -8.3), (-5.8, -8.4), (6.8, -8.2), (2.4, -2.6),
             (2.6, 0.8), (2.4, 2.8), (-0.6, 4.6), (1.8, 5.4), (5.2, 2.4), (-4.4, 4.2)]
    add_people(era, rng, spots, prefix='P60', birth0=0.5)
    # vehicles: cars + a bus on the main street, one on the expressway-ish NS road
    veh = [
        ('car_white', 'car', -5.0, -6.45, 0.0, -5.0, 5.0),
        ('car_blue', 'taxi', 3.4, -5.75, math.pi, 3.4, -3.4),
        ('car_red', 'car', -1.0, -6.45, 0.0, -1.0, 4.5),
        ('bus_green', 'bus', 6.4, -6.45, 0.0, 6.4, -6.4),
        ('car_yellow', 'taxi', 4.7, -8.6, math.pi / 2, -8.6, 8.6),
        ('car_dark', 'car', 4.9, 6.0, -math.pi / 2, 6.0, -6.0),
        ('car_white', 'car', 4.7, -2.0, math.pi / 2, -2.0, 7.0),
    ]
    for i, (col, kind, x, y, rot, v0, v1) in enumerate(veh):
        cm = bs.make_car_mb(color=col, kind=kind)
        car = era.add(f'Vehicle_{i:02d}', cm, loc=(x, y, 0.048 if abs(y) < 7 else 0.048),
                      rot_z=rot, instant=True)
        axis = 1 if (abs(rot - math.pi / 2) < 0.6 or abs(rot + math.pi / 2) < 0.6) else 0
        bs.key_axis(car, axis, [(fs, v0), (fe, v1)], interp='LINEAR', auto_clamped=False)
    # one commuter train passing on the elevated deck
    tg, _Lg = bs.make_commuter_train(stripe='train_chuo', body='train_cream', roof='train_roof',
                                     door='train_silver', n_cars=3, car_len=1.0, width=.34,
                                     height=.44, era='1960')
    t1 = era.add('Train_Chuo_1960s', tg, loc=(2.15, -10.5, 1.78), instant=True)
    bs.key_axis(t1, 1, [(fs, -10.5), (fe, 10.5)], interp='LINEAR', auto_clamped=False)
    era.finalize()
    return era


def build_era_1980():
    fs, fe, _, _ = AKIBA_CUTS['1980']
    era = bs.Era('1980', '04_1980s_Appliance', [(fs, fe)], cut_start_for_pops=fs)
    bs.add_cover(era, 'Cover_Earth')
    rng = random.Random(1980)
    build_postwar_base(era, rng, dict(st_h=2.1, st_wall='bld_white', st_sign='sign_teal', seed=31))
    add_guard_shops(era, rng, n_stalls=0, n_shops=12)
    # bigger department-store style blocks flanking the street
    big_specs = [
        dict(w=1.5, d=1.5, h=2.6, wall='bld_white', win='window_dark', accent='awning_red',
             floors=5, cols_s=3, cols_e=3, sign=True, glass_band=True),
        dict(w=1.4, d=1.4, h=2.3, wall='bld_cream', win='window_dark', accent='awning_blue',
             floors=4, cols_s=3, cols_e=3, sign=True, glass_band=True),
        dict(w=1.3, d=1.3, h=2.0, wall='bld_sand', win='window_dark', accent='awning_green',
             floors=4, cols_s=2, cols_e=2, sign=False, glass_band=False),
        dict(w=1.5, d=1.5, h=2.9, wall='tower_beige', win='window_blue', accent='tower_steel',
             floors=6, cols_s=3, cols_e=3, sign=True, glass_band=True),
    ]
    big_locs = [(-6.7, -4.5, 0.048), (-5.2, -4.5, 0.048), (-3.7, -4.5, 0.048), (-2.2, -4.5, 0.048)]
    for i, s in enumerate(big_specs):
        mbk = bs.make_block_mb(w=s['w'], d=s['d'], h=s['h'], wall=s['wall'], win=s['win'],
                               accent=s['accent'], floors=s['floors'], cols_s=s['cols_s'],
                               cols_e=s['cols_e'], rng=random.Random(80 + i), shopfront=True,
                               roofbox=True, sign=s['sign'], glass_band=s['glass_band'],
                               lit_frac=0.12, base_mat='concrete_dark')
        era.add(f'BigStore_{i}', mbk, loc=big_locs[i], instant=False,
                birth=0.2 + i * 0.15, dur=0.55, style='uniform')
    # rooftop sign bands on the tall buildings (era marker, bigger for readability)
    roof80 = [((-6.7, -5.32, 2.62, 'sign_teal', 0.0), 1.35),
              ((-2.2, -5.32, 2.92, 'awning_red', 0.0), 1.35),
              ((7.6, -5.30, 3.60, 'sign_red', 0.0), 1.15),
              ((-5.4, -7.05, 4.35, 'sign_teal', math.pi), 1.15),
              ((7.4, -7.05, 3.60, 'awning_red', math.pi), 1.15),
              ((-4.4, 6.74, 4.35, 'sign_red', 0.0), 1.15)]
    for i, ((x, y, z, col, flip), w) in enumerate(roof80):
        era.add(f'RoofBand_{i}', make_roofband_mb(w=w, color=col),
                loc=(x, y, 0.048 + z), rot_z=flip,
                instant=False, birth=0.6 + i * 0.15, dur=0.45, style='uniform')
    # appliance displays on the sidewalk in front of the big stores
    app_meshes = [bs.mb_to_mesh(make_appliance_display_mb(kind=k), f'VAR_app_{k}') for k in range(3)]
    for i, (x, y) in enumerate(((-6.3, -5.7), (-5.0, -5.5), (-3.7, -5.8), (-2.4, -5.6),
                                (0.2, -5.7), (1.6, -5.5), (6.6, -5.8), (7.2, -5.4))):
        era.add_instance(f'Appliance_{i:02d}', app_meshes[i % 3], loc=(x, y, 0.048),
                         rot_z=rng.uniform(-0.3, 0.3), instant=False,
                         birth=0.5 + rng.uniform(0, 0.5), dur=0.4, style='uniform')
    # city fill with modern-ish mid blocks
    variants = bs.make_modern_variants(1980)
    variants = variants[:4] + variants[6:]
    rows = [(0.5, -4.45, 0.0), (7.6, -4.45, 0.0)]
    for i, x in enumerate((-6.8, -5.4, -3.6, -1.8, 6.6, 7.4)):
        rows.append((x, -7.9, math.pi))
    for i, x in enumerate((-6.4, -4.4, -2.4, 6.4, 7.5)):
        rows.append((x, 6.6 + (i % 2), 0.0))
    avoid = [(-8.4, 8.6, -6.6, -3.9), (-1.4, 3.9, -11.6, 11.6), (4.0, 5.6, -11.6, 11.6),
             (3.3, 4.4, -3.2, 2.2)]
    prects = add_city_rows(era, rng, variants, rows, avoid, birth0=0.2)
    placed, _ = scatter_avoid_blocks(era, rng, variants, 8, avoid + prects, z=0.048,
                                     birth0=0.4, spacing=0.13, max_tries=20000)
    # two towers rising late in the cut (skyline growth)
    for i, (tx, ty, kw) in enumerate((
            (-6.3, 9.6, dict(w=1.3, d=1.3, h=8.5, wall='tower_beige', accent='tower_steel',
                             win='window_blue', style='slab', crown=1.0, spire=True, podium=True)),
            (6.9, -9.4, dict(w=1.2, d=1.2, h=7.2, wall='tower_gray', accent='tower_steel',
                             win='window_blue', style='slab', crown=.8, spire=False, podium=True)))):
        mbt = bs.make_tower_mb(rng=random.Random(90 + i), lit_frac=0.08, podium_mat='podium_stone', **kw)
        era.add(f'Tower_{i}', mbt, loc=(tx, ty, 0.048), birth=0.8 + i * 0.4, dur=0.8)
    spots = [(-6.0, -5.9), (-4.6, -5.7), (-3.0, -5.8), (-1.4, -5.5), (0.4, -5.9), (2.0, -5.6),
             (3.6, -5.7), (5.8, -5.8), (-5.0, -8.4), (-2.0, -8.3), (1.0, -8.5), (6.8, -8.3),
             (2.5, -1.8), (2.6, 1.4), (-0.8, 3.6), (1.6, 4.4), (5.2, 0.6), (-4.0, 4.0),
             (4.4, 5.4)]
    add_people(era, rng, spots, prefix='P80', birth0=0.5)
    veh = [
        ('car_white', 'car', -4.0, -6.45, 0.0, -4.0, 4.0),
        ('car_blue', 'car', 2.0, -5.75, math.pi, 2.0, -2.0),
        ('car_red', 'car', -0.4, -6.45, 0.0, -0.4, 5.2),
        ('car_yellow', 'taxi', 5.6, -5.75, math.pi, 5.6, -5.6),
        ('car_dark', 'car', 4.7, 3.0, -math.pi / 2, 3.0, -4.0),
        ('bus_green', 'bus', 4.9, -7.5, math.pi / 2, -7.5, 7.5),
    ]
    for i, (col, kind, x, y, rot, v0, v1) in enumerate(veh):
        cm = bs.make_car_mb(color=col, kind=kind)
        car = era.add(f'Vehicle_{i:02d}', cm, loc=(x, y, 0.048), rot_z=rot, instant=True)
        axis = 1 if (abs(rot - math.pi / 2) < 0.6 or abs(rot + math.pi / 2) < 0.6) else 0
        bs.key_axis(car, axis, [(fs, v0), (fe, v1)], interp='LINEAR', auto_clamped=False)
    tg, _Lg = bs.make_commuter_train(stripe='train_chuo', body='train_silver', roof='train_roof',
                                     door='train_silver', n_cars=3, car_len=1.0, width=.34,
                                     height=.44, era='1980')
    t1 = era.add('Train_Chuo_1980s', tg, loc=(2.85, 10.5, 1.78), instant=True)
    bs.key_axis(t1, 1, [(fs, 10.5), (fe, -10.5)], interp='LINEAR', auto_clamped=False)
    era.finalize()
    return era


def build_era_1990():
    fs, fe, _, _ = AKIBA_CUTS['1990']
    era = bs.Era('1990', '05_1990s_PC', [(fs, fe)], cut_start_for_pops=fs)
    bs.add_cover(era, 'Cover_Earth')
    rng = random.Random(1990)
    build_postwar_base(era, rng, dict(st_h=2.3, st_wall='bld_white', st_sign='sign_teal', seed=41))
    add_guard_shops(era, rng, n_stalls=0, n_shops=16)
    # PC specialty shops: dense small signage blocks + monitor props
    # (kept low along the street, but taller blocks fill the skyline so the
    # district does not look emptied out vs the 1980s)
    pc_specs = [
        dict(w=.95, d=1.0, h=1.5, floors=3, wall='bld_cream', accent='awning_blue', sign=True),
        dict(w=1.05, d=1.1, h=1.7, floors=3, wall='bld_sand', accent='awning_red', sign=True),
        dict(w=.9, d=.95, h=1.4, floors=3, wall='bld_teal', accent='awning_green', sign=True),
        dict(w=1.0, d=1.05, h=1.6, floors=3, wall='bld_rose', accent='awning_blue', sign=True),
        dict(w=1.15, d=1.2, h=2.5, floors=5, wall='bld_white', accent='awning_blue', sign=True),
        dict(w=1.25, d=1.3, h=3.1, floors=6, wall='tower_beige', accent='tower_steel',
             sign=False, win='window_blue'),
    ]
    pc_variants = []
    for i, s in enumerate(pc_specs):
        mbk = bs.make_block_mb(w=s['w'], d=s['d'], h=s['h'], wall=s['wall'],
                               win=s.get('win', 'window_dark'),
                               accent=s['accent'], floors=s['floors'],
                               cols_s=2 if s['floors'] <= 3 else 3,
                               cols_e=2 if s['floors'] <= 3 else 3,
                               rng=random.Random(120 + i), shopfront=True, roofbox=True,
                               sign=s['sign'], glass_band=False, lit_frac=0.15,
                               base_mat='concrete_dark')
        pc_variants.append({'mesh': bs.mb_to_mesh(mbk, f'VAR_pcshop_{i}'), 'w': s['w'] + .12,
                            'd': s['d'] + .08, 'h': s['h']})
    rows = []
    for i, x in enumerate((-6.9, -5.9, -4.9, -3.9, -2.9, -1.9, -0.9, 0.4, 7.6)):
        rows.append((x, -4.45, 0.0))
    for i, x in enumerate((-6.8, -5.4, -3.6, 6.5, 7.4)):
        rows.append((x, -7.8, math.pi))
    for i, x in enumerate((-5.8, -3.6, -1.4, 1.8, 4.2, 6.6, 7.5)):
        rows.append((x, 6.5 + (i % 2) * 1.1, 0.0))
    avoid = [(-1.4, 3.9, -11.6, 11.6), (4.0, 5.6, -11.6, 11.6), (3.3, 4.4, -3.2, 2.2)]
    prects = add_city_rows(era, rng, pc_variants, rows, avoid, birth0=0.15)
    placed, _ = scatter_avoid_blocks(era, rng, pc_variants, 14, avoid + prects, z=0.048,
                                     birth0=0.3, spacing=0.13, max_tries=20000)
    # CRT monitor stacks on the sidewalk (the 'PC street' look)
    mon_meshes = [bs.mb_to_mesh(make_monitor_mb(screen='screen_glow' if k == 1 else 'screen_dark'),
                                f'VAR_mon_{k}') for k in range(2)]
    for i, (x, y) in enumerate(((-5.6, -5.6), (-4.2, -5.3), (-2.6, -5.7), (-1.0, -5.4), (0.8, -5.6),
                                (2.2, -5.3), (6.4, -5.7), (7.1, -5.4), (-3.4, 5.9), (1.8, 6.4))):
        era.add_instance(f'Monitor_{i:02d}', mon_meshes[i % 2], loc=(x, y, 0.048),
                         rot_z=rng.uniform(-0.4, 0.4), instant=False,
                         birth=0.5 + rng.uniform(0, 0.5), dur=0.4, style='uniform')
    # rising towers (1990s skyline)
    for i, (tx, ty, kw) in enumerate((
            (-6.4, 9.8, dict(w=1.3, d=1.3, h=9.5, wall='tower_gray', accent='tower_steel',
                             win='window_blue', style='slab', crown=1.1, spire=True, podium=True)),
            (6.8, -9.6, dict(w=1.2, d=1.2, h=8.0, wall='tower_beige', accent='tower_steel',
                             win='window_blue', style='slab', crown=.9, spire=False, podium=True)))):
        mbt = bs.make_tower_mb(rng=random.Random(130 + i), lit_frac=0.10, podium_mat='podium_stone', **kw)
        era.add(f'Tower_{i}', mbt, loc=(tx, ty, 0.048), birth=0.6 + i * 0.4, dur=0.8)
    spots = [(-5.6, -5.7), (-4.0, -5.5), (-2.4, -5.8), (-0.8, -5.5), (0.8, -5.7), (2.4, -5.5),
             (4.0, -5.6), (5.8, -5.8), (-6.4, -8.4), (-4.0, -8.3), (-1.6, -8.5), (1.2, -8.4),
             (2.6, -2.2), (2.7, 0.6), (2.5, 2.4), (-0.6, 4.4), (1.4, 5.2), (4.8, 1.8),
             (-3.6, 4.6), (6.0, -2.0)]
    add_people(era, rng, spots, prefix='P90', birth0=0.5)
    veh = [
        ('car_white', 'car', -3.0, -6.45, 0.0, -3.0, 3.0),
        ('car_blue', 'car', 1.0, -5.75, math.pi, 1.0, -1.0),
        ('car_dark', 'car', -1.0, -6.45, 0.0, -1.0, 5.4),
        ('car_yellow', 'taxi', 4.6, -5.75, math.pi, 4.6, -4.6),
        ('car_red', 'car', 4.7, -4.0, -math.pi / 2, -4.0, 5.0),
        ('car_white', 'car', 4.9, 2.0, math.pi / 2, 2.0, -5.0),
    ]
    for i, (col, kind, x, y, rot, v0, v1) in enumerate(veh):
        cm = bs.make_car_mb(color=col, kind=kind)
        car = era.add(f'Vehicle_{i:02d}', cm, loc=(x, y, 0.048), rot_z=rot, instant=True)
        axis = 1 if (abs(rot - math.pi / 2) < 0.6 or abs(rot + math.pi / 2) < 0.6) else 0
        bs.key_axis(car, axis, [(fs, v0), (fe, v1)], interp='LINEAR', auto_clamped=False)
    tg, _Lg = bs.make_commuter_train(stripe='train_chuo', body='train_silver', roof='train_roof',
                                     door='train_silver', n_cars=4, car_len=1.0, width=.34,
                                     height=.44, era='1990')
    t1 = era.add('Train_Chuo_1990s', tg, loc=(2.15, -10.5, 1.78), instant=True)
    bs.key_axis(t1, 1, [(fs, -10.5), (fe, 10.5)], interp='LINEAR', auto_clamped=False)
    era.finalize()
    return era


def build_era_modern():
    fs, fe, _, _ = AKIBA_CUTS['MODERN']
    era = bs.Era('MODERN', '06_Modern_Otaku', [(fs, fe)], cut_start_for_pops=fs)
    bs.add_cover(era, 'Cover_Earth')
    rng = random.Random(2026)
    build_postwar_base(era, rng, dict(st_h=2.6, st_wall='tower_white', st_sign='sign_teal',
                                      seed=51, modern=True))
    # ground stays asphalt; add a lighter plaza touch
    add_guard_shops(era, rng, n_stalls=0, n_shops=10)
    # dense shop blocks + neon signs (the otaku town look)
    neon_colors = ['neon_pink', 'neon_cyan', 'neon_yellow', 'neon_green', 'neon_purple', 'neon_white']
    shop_variants = bs.make_modern_variants(2026)
    rows = []
    for i, x in enumerate((-6.9, -5.9, -4.9, -3.9, -2.9, -1.9, -0.9, 0.4, 7.6)):
        rows.append((x, -4.45, 0.0))
    for i, x in enumerate((-6.8, -5.4, -3.6, 6.5, 7.4)):
        rows.append((x, -7.8, math.pi))
    for i, x in enumerate((-5.8, -3.6, -1.4, 6.6, 7.5)):
        rows.append((x, 6.5 + (i % 2) * 1.1, 0.0))
    avoid = [(-1.4, 3.9, -11.6, 11.6), (4.0, 5.6, -11.6, 11.6), (3.3, 4.4, -3.2, 2.2)]
    prects = add_city_rows(era, rng, shop_variants, rows, avoid, birth0=0.1)
    placed, _ = scatter_avoid_blocks(era, rng, shop_variants, 14, avoid + prects, z=0.048,
                                     birth0=0.25, spacing=0.13, max_tries=20000)
    # neon signs mounted ON building facades (no floating pillars):
    # south row fronts ~y=-5.3, far row fronts ~y=-6.9, north row fronts ~y=5.6/6.7
    neon_spots = [(-6.6, -5.38), (-4.2, -5.38), (-1.8, -5.38), (0.6, -5.38), (7.4, -5.38),
                  (-6.8, -6.92), (-5.4, -6.92), (-3.6, -6.92), (6.5, -6.92), (7.4, -6.92),
                  (-5.8, 5.62), (-1.4, 5.62), (7.5, 5.62), (-3.6, 6.72), (6.6, 6.72)]
    neon_meshes = {}
    for i, (x, y) in enumerate(neon_spots):
        col = neon_colors[i % len(neon_colors)]
        key = (col, i % 3)
        if key not in neon_meshes:
            h = rng.uniform(1.2, 2.0)
            neon_meshes[key] = bs.mb_to_mesh(make_neon_mb(color=col, w=rng.uniform(0.18, 0.26),
                                                           h=h, vertical=(i % 4 != 3)),
                                             f'VAR_neon_{col}_{i%3}')
        era.add_instance(f'Neon_{i:02d}', neon_meshes[key], loc=(x, y, 0.048),
                         rot_z=rng.uniform(-0.06, 0.06), instant=False,
                         birth=0.3 + i * 0.07 + rng.uniform(0, 0.2), dur=0.45, style='uniform')
    # small square neon panels on upper facades (multi-color layered look)
    panel_spots = [(-6.2, -5.33, 2.6), (-3.4, -5.33, 3.1), (-0.6, -5.33, 2.3),
                   (7.2, -5.33, 3.4), (-6.4, -6.87, 2.9), (-4.6, -6.87, 2.4),
                   (6.9, -6.87, 3.2), (-5.4, 5.57, 2.7), (-1.0, 5.57, 3.3),
                   (7.2, 6.67, 2.5), (-3.6, 6.72, 3.6), (-5.8, 5.57, 3.4)]
    panel_meshes = {}
    for i, (x, y, z0) in enumerate(panel_spots):
        col = neon_colors[(i * 2 + 3) % len(neon_colors)]
        key = (col, i % 2)
        if key not in panel_meshes:
            panel_meshes[key] = bs.mb_to_mesh(
                make_neon_panel_mb(color=col, s=rng.uniform(0.36, 0.5), z0=0.0),
                f'VAR_panel_{col}_{i%2}')
        # panel mb is built at z0=0 and shifted via object location z
        ob = era.add_instance(f'Panel_{i:02d}', panel_meshes[key],
                              loc=(x, y, 0.048 + z0), rot_z=rng.uniform(-0.04, 0.04),
                              instant=False, birth=0.4 + i * 0.05 + rng.uniform(0, 0.15),
                              dur=0.4, style='uniform')
    # horizontal kanban signs across shopfronts (mounted with poles, two heights)
    kanban_spots = [(-6.5, -5.30, 0.85), (-5.5, -5.30, 1.35), (-4.5, -5.30, 0.9),
                    (-3.5, -5.30, 1.4), (-2.5, -5.30, 0.95), (-1.5, -5.30, 1.3),
                    (-0.5, -5.30, 0.9), (0.2, -5.30, 1.35), (7.5, -5.30, 1.1),
                    (-6.5, -6.87, 1.2), (-5.0, -6.87, 0.9), (-3.9, -6.87, 1.4),
                    (6.7, -6.87, 1.0), (7.3, -6.87, 1.45),
                    (-5.5, 5.57, 1.0), (-1.5, 5.57, 1.35), (7.3, 6.67, 0.95),
                    (6.6, 6.67, 1.2), (7.5, 5.57, 0.9)]
    for i, (x, y, z0) in enumerate(kanban_spots):
        col = neon_colors[(i * 2 + 1) % len(neon_colors)]
        kmb = bs.mb_to_mesh(make_kanban_mb(color=col, w=rng.uniform(0.7, 1.0),
                                          h=rng.uniform(0.22, 0.32), z0=z0),
                            f'VAR_kanban_{i}')
        era.add_instance(f'Kanban_{i:02d}', kmb, loc=(x, y, 0.048),
                         rot_z=rng.uniform(-0.05, 0.05), instant=False,
                         birth=0.4 + i * 0.06 + rng.uniform(0, 0.15), dur=0.4, style='uniform')
    # rooftop sign bands on the tall shop blocks (era marker; replaces the
    # old free-standing hero towers that read as giant light pillars)
    roof_spots = [(-5.9, -5.30, 3.60, 'neon_white', 0.0), (-3.9, -5.30, 4.35, 'neon_cyan', 0.0),
                  (-1.9, -5.30, 3.00, 'neon_pink', 0.0), (0.4, -5.30, 3.60, 'neon_yellow', 0.0),
                  (-6.8, -6.98, 3.60, 'neon_green', math.pi), (-3.6, -6.98, 4.35, 'neon_purple', math.pi),
                  (7.4, -6.98, 3.00, 'neon_white', math.pi)]
    for i, (x, y, z, col, flip) in enumerate(roof_spots):
        rb = bs.mb_to_mesh(make_roofband_mb(w=rng.uniform(0.8, 1.1), color=col),
                           f'VAR_roofband_{i}')
        era.add_instance(f'RoofBand_{i:02d}', rb, loc=(x, y, 0.048 + z),
                         rot_z=flip + rng.uniform(-0.04, 0.04), instant=False,
                         birth=0.5 + i * 0.08 + rng.uniform(0, 0.15), dur=0.4, style='uniform')
    # vending machine row on the plaza edge
    vend_mesh = bs.mb_to_mesh(make_vending_mb('appliance_k'), 'VAR_vend')
    for i in range(4):
        era.add_instance(f'Vend_{i}', vend_mesh, loc=(3.55 + i * 0.46, -2.9, 0.048),
                         rot_z=0.0, instant=False, birth=0.6 + i * 0.08, dur=0.4, style='uniform')
    # crowds (biggest of all eras)
    spots = []
    for k in range(40):
        x = rng.uniform(-6.8, 7.4)
        y = rng.choice([-5.5, -5.9, -4.6, -4.0, -3.0, -1.5, 0.5, 2.0, 4.5, 6.0]) + rng.uniform(-0.3, 0.3)
        spots.append((x, y))
    add_people(era, rng, spots, prefix='PM', birth0=0.5, scale_range=(0.8, 1.15))
    # vehicles
    veh = [
        ('car_white', 'car', -4.0, -6.45, 0.0, -4.0, 4.0),
        ('car_blue', 'car', 2.0, -5.75, math.pi, 2.0, -2.0),
        ('car_red', 'car', -1.0, -6.45, 0.0, -1.0, 5.4),
        ('car_yellow', 'taxi', 5.6, -5.75, math.pi, 5.6, -5.6),
        ('car_dark', 'car', 4.7, -3.0, -math.pi / 2, -3.0, 4.5),
        ('car_white', 'car', 4.9, 5.0, math.pi / 2, 5.0, -5.0),
        ('bus_cream', 'car', -5.5, -6.45, 0.0, -5.5, 5.5),
        ('car_blue', 'car', 1.5, -5.75, math.pi, 1.5, -1.5),
    ]
    for i, (col, kind, x, y, rot, v0, v1) in enumerate(veh):
        cm = bs.make_car_mb(color=col, kind=kind)
        car = era.add(f'Vehicle_{i:02d}', cm, loc=(x, y, 0.048), rot_z=rot, instant=True)
        axis = 1 if (abs(rot - math.pi / 2) < 0.6 or abs(rot + math.pi / 2) < 0.6) else 0
        bs.key_axis(car, axis, [(fs, v0), (fe, v1)], interp='LINEAR', auto_clamped=False)
    tg, _Lg = bs.make_commuter_train(stripe='train_chuo', body='train_silver', roof='train_roof',
                                     door='train_silver', n_cars=4, car_len=1.05, width=.35,
                                     height=.45, era='MODERN')
    t1 = era.add('Train_Chuo_Modern', tg, loc=(2.15, 10.5, 1.78), instant=True)
    bs.key_axis(t1, 1, [(fs, 10.5), (fe, -10.5)], interp='LINEAR', auto_clamped=False)
    era.finalize()
    return era


# ----------------------------------------------------------------------------
# Camera poses (Akihabara layout; no underground dive)
# ----------------------------------------------------------------------------
CUT_POSES_AKIBA = {
    # ruins: high desolate orbit, ends low near the burnt tracks
    'cut1': ((1, 156), [
        (0.00, 20.0, 40.0, 62.0, 0.6, -0.6, 1.0, 0.9, -0.7, 0.8, 0.60),
        (1.00, 15.0, 33.0, 42.0, 0.9, -0.9, 0.8, 1.3, -0.9, 0.7, 0.50),
    ], 'smooth'),
    # 1949 market: low street-level push, then a closer peek under the deck
    'cut2': ((157, 396), [
        (0.00, 6.0, 16.0, 30.0, 2.6, -0.5, 0.5, 2.5, -1.5, 0.5, 0.44),
        (0.45, 14.0, 20.0, 25.0, 2.4, -2.0, 0.5, 2.5, -3.0, 0.5, 0.40),
        (0.70, 10.0, 14.0, 16.0, 2.3, -0.6, 1.3, 2.5, -1.2, 1.1, 0.40),
        (1.00, 22.0, 24.0, 28.0, 1.8, -1.0, 0.7, 2.4, -2.5, 0.6, 0.44),
    ], 'smooth'),
    # 1960s denki-gai: lateral track along the main street (west->east swing)
    'cut3': ((397, 606), [
        (0.00, -8.0, 30.0, 34.0, -0.5, -5.0, 1.0, 0.5, -5.5, 1.0, 0.46),
        (1.00, 16.0, 34.0, 30.0, 0.5, -4.0, 1.0, 0.0, -5.0, 1.1, 0.44),
    ], 'smooth'),
    # 1980s appliance town: high oblique looking down on the big stores
    'cut4': ((607, 786), [
        (0.00, 24.0, 50.0, 46.0, 0.0, -2.0, 1.8, 0.5, -2.5, 1.6, 0.50),
        (1.00, 14.0, 44.0, 38.0, 0.8, -3.0, 1.6, 1.0, -3.5, 1.5, 0.46),
    ], 'smooth'),
    # 1990s PC shops: slow push-in toward the monitor-lined storefronts
    'cut5': ((787, 1026), [
        (0.00, 10.0, 32.0, 38.0, 1.0, -4.0, 1.2, 1.5, -4.5, 1.1, 0.52),
        (0.50, 14.0, 28.0, 33.0, 1.8, -4.5, 1.1, 2.0, -5.0, 1.0, 0.50),
        (1.00, 18.0, 24.0, 28.0, 2.2, -5.0, 1.0, 2.5, -5.5, 0.9, 0.46),
    ], 'smooth'),
    # modern: neon street push then crane up; lands on the cut1 pose by t=0.82
    # and holds ~0.9s so the loop match is actually visible
    'cut6': ((1027, 1200), [
        (0.00, 12.0, 26.0, 30.0, 1.5, -4.0, 1.6, 2.0, -4.5, 1.4, 0.48),
        (0.45, 16.0, 40.0, 44.0, 0.8, -2.0, 2.4, 0.5, -2.5, 2.0, 0.56),
        (0.82, 20.0, 40.0, 62.0, 0.6, -0.6, 1.0, 0.9, -0.7, 0.8, 0.60),
        (1.00, 20.0, 40.0, 62.0, 0.6, -0.6, 1.0, 0.9, -0.7, 0.8, 0.60),
    ], 'smooth'),
}


# Per-era lighting mood: ruins = cold ash, postwar = warm daylight, modern = dusk neon
ERA_GRADE = {
    1:    dict(sun_e=4.0, sun_c=(0.82, 0.86, 0.95), bg=(0.020, 0.026, 0.034, 1.0), bg_s=0.55),
    157:  dict(sun_e=5.8, sun_c=(1.0, 0.88, 0.74), bg=(0.022, 0.034, 0.041, 1.0), bg_s=0.60),
    397:  dict(sun_e=5.8, sun_c=(1.0, 0.88, 0.74), bg=(0.022, 0.034, 0.041, 1.0), bg_s=0.60),
    607:  dict(sun_e=6.1, sun_c=(1.0, 0.86, 0.68), bg=(0.024, 0.034, 0.042, 1.0), bg_s=0.62),
    787:  dict(sun_e=6.1, sun_c=(0.92, 0.96, 1.05), bg=(0.026, 0.034, 0.046, 1.0), bg_s=0.62),
    1027: dict(sun_e=4.2, sun_c=(1.0, 0.70, 0.50), bg=(0.040, 0.026, 0.060, 1.0), bg_s=0.58),
}


def setup_era_grading():
    sun = bpy.data.objects.get('Key_Sun_Warm')
    world = bpy.context.scene.world
    bg = world.node_tree.nodes.get('Background') if world and world.use_nodes else None
    keys = sorted(ERA_GRADE)
    for f in keys:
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
    # hold last grade to the end
    g = ERA_GRADE[keys[-1]]
    if sun:
        sun.data.keyframe_insert('energy', frame=1200)
        sun.data.keyframe_insert('color', frame=1200)
    if bg:
        bg.inputs[0].keyframe_insert('default_value', frame=1200)
        bg.inputs[1].keyframe_insert('default_value', frame=1200)
    bs.set_fcurve_interp(sun.data, 'LINEAR') if sun else None
    if bg:
        bs.set_fcurve_interp(world.node_tree, 'LINEAR')


def build_all_akiba(res=(1080, 1920), samples=12):
    global SCENE
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bs.SCENE = bpy.context.scene
    bs.SCENE.name = 'Akihabara_Shorts'
    random.seed(1945)
    bs.init_materials()
    add_materials()
    bs.setup_render_settings(res[0], res[1], samples)
    bs.setup_world_and_lights()
    setup_era_grading()
    bs.build_shared()
    eras = [build_era_ruins(), build_era_1949(), build_era_1960(), build_era_1980(),
            build_era_1990(), build_era_modern()]
    bs.CUT_POSES = CUT_POSES_AKIBA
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
             'materials': n_mat, 'triangles_estimate': tris,
             'eras': {e.key: {'objects': len(e.objects), 'collection': e.col.name} for e in eras}}
    print('BUILD_STATS', stats)
    return bs.SCENE, cam, stats


def parse_args():
    argv = sys.argv
    if '--' in argv:
        argv = argv[argv.index('--') + 1:]
    else:
        argv = []
    import argparse
    ap = argparse.ArgumentParser(description='Build / render the Akihabara diorama in Blender 4.5.')
    ap.add_argument('--mode', choices=['build', 'info', 'stills', 'render'], default='build')
    ap.add_argument('--res', default='1080x1920')
    ap.add_argument('--samples', type=int, default=None)
    ap.add_argument('--frames', default='80,300,500,700,900,1150')
    ap.add_argument('--start', type=int, default=1)
    ap.add_argument('--end', type=int, default=1200)
    ap.add_argument('--step', type=int, default=1)
    ap.add_argument('--outdir', default=os.path.join(bs.ROOT_DIR, 'output', 'frames_akiba'))
    ap.add_argument('--prefix', default='frame_')
    ap.add_argument('--blend', default=os.path.join(bs.ROOT_DIR, 'output', 'akihabara_diorama.blend'))
    ap.add_argument('--overwrite', action='store_true')
    ap.add_argument('--save-blend', action='store_true')
    return ap.parse_args(argv)


def main():
    args = parse_args()
    res = tuple(int(v) for v in args.res.lower().split('x'))
    samples = args.samples if args.samples is not None else (12 if res[0] >= 1000 else 8)
    scene, cam, stats = build_all_akiba(res=res, samples=samples)
    print('SCENE_READY', stats)
    if args.mode in ('build', 'info'):
        if args.mode == 'build':
            bs.save_blend(args.blend)
        return
    if args.mode == 'stills':
        frames = [int(x) for x in args.frames.split(',') if x.strip()]
        outdir = args.outdir if args.outdir != os.path.join(bs.ROOT_DIR, 'output', 'frames_akiba') \
            else os.path.join(bs.ROOT_DIR, 'output', 'previews_akiba')
        bs.render_frames(frames, outdir, res=res, samples=samples, prefix=args.prefix,
                         overwrite=True,
                         save_blend_path=args.blend if args.save_blend else None)
        return
    if args.mode == 'render':
        frames = list(range(args.start, args.end + 1, args.step))
        bs.render_frames(frames, args.outdir, res=res, samples=samples, prefix=args.prefix,
                         overwrite=args.overwrite,
                         save_blend_path=args.blend if args.save_blend else None)
        return


if __name__ == '__main__':
    main()
