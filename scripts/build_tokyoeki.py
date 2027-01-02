# -*- coding: utf-8 -*-
"""Tokyo Station Marunouchi red-brick building: "the station born twice" (40 s vertical Shorts).

Six eras on one diorama (station on the south, plaza / road / park toward -y,
viaduct + yard tracks + city toward +y; camera looks north-ish):
  1. PROLOGUE  : present day, 3-storey brick station with two domes (hook + loop end state)
  2. OPEN_1914 : 1914 opening — 3 floors, north/south domes, steam trains, Meiji low town
  3. WAR_1945  : May 1945 air raid — 3rd floor & domes burn and collapse, 2-storey roof returns
  4. SHIN_1964 : 1964 Tokaido Shinkansen opens (0-series on the viaduct), mid-rise Marunouchi
  5. RESTORE   : 2007-2012 restoration — scaffolding comes off, 3rd floor + domes come back
  6. PRESENT   : same view as cut1 (loop)

Run inside Blender:
  blender -b --factory-startup -P scripts/build_tokyoeki.py -- --mode build
  blender -b --factory-startup -P scripts/build_tokyoeki.py -- --mode stills --frames 80,280,500,700,930,1150
  blender -b --factory-startup -P scripts/build_tokyoeki.py -- --mode render --res 1080x1920 --outdir output/frames_tokyoeki --samples 12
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
from build_kokujo import (add_ember, add_flame, add_puff, clean_keys, key_flame,  # noqa: E402
                          _people_static)

FPS = bs.FPS
MB = bs.MeshBuilder
MATS = bs.MATS

# Cut boundaries (frames @30fps) matching make_narration.py CUTS
TOKYO_CUTS = {
    'PROLOGUE':  (1, 156,    0.0, 5.2),
    'OPEN_1914': (157, 396,  5.2, 13.2),
    'WAR_1945':  (397, 606,  13.2, 20.2),
    'SHIN_1964': (607, 816,  20.2, 27.2),
    'RESTORE':   (817, 1044, 27.2, 34.8),
    'PRESENT':   (1045, 1200, 34.8, 40.0),
}

# ----------------------------------------------------------------------------
# Geography (world units)
# ----------------------------------------------------------------------------
GX0, GX1, GY0, GY1 = -12.5, 12.5, -8.4, 12.0     # diorama ground plate
SX0, SX1 = -6.0, 6.0                             # station footprint
SY_F, SY_B = -1.6, 0.9
Z_F1, Z_F2, Z_F3 = 1.32, 2.25, 3.05              # 1F/2F band, 2F top, 3F top (world)
DOME_X, DOME_Y, DOME_R = 4.95, -0.62, 1.10
TRACK_X0, TRACK_X1 = -12.2, 12.2
TRACK_Y = [3.25, 4.25, 5.25, 6.25]               # yard tracks (behind station)
VIA_Y0, VIA_Y1, VIA_TOP = 1.62, 2.62, 2.02       # shinkansen viaduct deck
VIA_CY = (VIA_Y0 + VIA_Y1) * 0.5
G_TOP = 0.022                                    # overlay ground top
RAIL_Z = 0.078                                   # yard rail top

PLAZA_TREES = [(-11.0, -7.3), (-9.2, -7.55), (-7.3, -7.35), (-5.2, -7.6), (-3.0, -7.35),
               (-0.8, -7.55), (1.4, -7.35), (3.6, -7.6), (5.8, -7.35), (8.0, -7.55),
               (10.2, -7.35), (11.6, -7.6),
               (-7.0, -1.15), (7.0, -1.15)]

# present-day Marunouchi towers: (x, y, w, d, h, wall, style)
TOWERS = [
    # back row (tall)
    (-9.8, 10.6, 2.1, 2.0, 8.6, 'tower_blue', 'slab'),
    (-7.2, 10.7, 2.2, 2.0, 10.4, 'tower_slate', 'tiered'),
    (-4.6, 10.6, 2.1, 2.0, 9.2, 'tower_steel', 'box60'),
    (-2.0, 10.7, 2.2, 2.0, 10.8, 'tower_blue', 'slab'),
    (0.6, 10.6, 2.1, 2.0, 9.6, 'tower_gray', 'tiered'),
    (3.2, 10.7, 2.2, 2.0, 10.6, 'tower_slate', 'ellipse'),
    (5.8, 10.6, 2.1, 2.0, 8.8, 'tower_beige', 'slab'),
    (8.4, 10.7, 2.1, 2.0, 9.8, 'tower_blue', 'tiered'),
    (10.9, 10.5, 1.9, 2.0, 8.9, 'tower_steel', 'box60'),
    # front row (lower, right behind the tracks)
    (-8.6, 7.9, 1.9, 1.7, 5.6, 'tower_beige', 'slab'),
    (-6.0, 7.85, 1.9, 1.7, 6.2, 'tower_gray', 'box60'),
    (-3.3, 7.9, 2.0, 1.7, 5.2, 'tower_white', 'slab'),
    (-0.6, 7.85, 1.9, 1.7, 6.4, 'tower_steel', 'tiered'),
    (2.1, 7.9, 2.0, 1.7, 5.4, 'tower_beige', 'slab'),
    (4.8, 7.85, 1.9, 1.7, 6.0, 'tower_blue', 'box60'),
    (7.5, 7.9, 1.9, 1.7, 5.0, 'tower_white', 'slab'),
    (10.0, 7.85, 1.8, 1.7, 5.8, 'tower_gray', 'tiered'),
    # flanks beside the station
    (-10.5, -0.3, 1.8, 1.7, 4.4, 'tower_beige', 'slab'),
    (10.5, -0.3, 1.8, 1.7, 4.9, 'tower_gray', 'box60'),
]

_MESH_CACHE = {}


def _shared_mesh(key, builder):
    me = _MESH_CACHE.get(key)
    if me is None:
        me = bs.mb_to_mesh(builder(), 'TOKYOEKI__' + key)
        _MESH_CACHE[key] = me
    return me


# ----------------------------------------------------------------------------
# Materials
# ----------------------------------------------------------------------------
def add_materials():
    extra = {
        # red-brick station / stone
        'brick_station':    ('#a44c36', 0.88, 0.0, None, 0, 0.30, 14.0, 0.14),
        'brick_station_dk': ('#8a3f2f', 0.88, 0.0, None, 0, 0.30, 14.0, 0.14),
        'stone_trim':       ('#e0d6bf', 0.86, 0.0, None, 0, 0.22, 8.0, 0.06),
        'dome_slate':       ('#5d6e78', 0.74, 0.10, None, 0, 0.26, 10.0, 0.08),
        'dome_rib':         ('#3f4d56', 0.72, 0.12, None, 0, 0.22, 10.0, 0.06),
        'scaffold_sheet':   ('#96a3a4', 0.84, 0.04, None, 0, 0.18, 8.0, 0.05),
        'gold':             ('#d9a83f', 0.35, 0.65, None, 0, 0.18, 10.0, 0.04),
        'shink_blue':       ('#2f66a8', 0.42, 0.18, None, 0, 0.08, 8.0, 0.02),
        'garden_path':      ('#b0a68e', 0.90, 0.0, None, 0, 0.30, 8.0, 0.07),
        # fire / ruin (v3: hue shifted toward yellow-orange so AgX renders orange, not salmon)
        'flame_a':          ('#f2912a', 0.50, 0.0, '#ff9a2e', 0.90, 0.0, 1.0, 0.0),
        'flame_b':          ('#d85c18', 0.55, 0.0, '#e85e10', 0.50, 0.0, 1.0, 0.0),
        'flame_c':          ('#8f2c0a', 0.60, 0.0, '#8a2808', 0.30, 0.20, 4.0, 0.0),
        'ember':            ('#ff9a2e', 0.50, 0.0, '#ff9a2e', 1.4, 0.0, 1.0, 0.0),
        'scorch':           ('#1d1815', 0.96, 0.0, None, 0, 0.30, 6.0, 0.04),
        'smoke_dark':       ('#000000', 1.0, 0.0, '#56524c', 1.0, 0.0, 1.0, 0.0),
        'smoke_pale':       ('#000000', 1.0, 0.0, '#8a867e', 1.0, 0.0, 1.0, 0.0),
        'charred':          ('#3a332c', 0.95, 0.0, None, 0, 0.34, 6.0, 0.10),
        'rubble':           ('#6a6258', 0.95, 0.0, None, 0, 0.36, 6.0, 0.10),
        # people
        'coat_red':         ('#7a3b32', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_blue':        ('#3c5a78', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_gray':        ('#5c6066', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_brown':       ('#6b5138', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_green':       ('#47604c', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_black':       ('#2b2d30', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'skin':             ('#e6c3a0', 0.75, 0.0, None, 0, 0.25, 8.0, 0.05),
        'hair':             ('#2c2620', 0.90, 0.0, None, 0, 0.30, 8.0, 0.08),
    }
    for name, args in extra.items():
        if name not in MATS:
            MATS[name] = bs.make_mat(name, *args)
    # translucent smoke for the 1945 cut (dithered alpha so overlapping puffs blend)
    for name, col, a, em, es in (('smoke_soft_dark', '#2f2d2a', 0.62, '#3a3835', 0.55),
                                 ('smoke_soft_pale', '#6e6a64', 0.46, '#6a665f', 0.60)):
        m = bs.make_mat(name, col, 1.0, 0.0, em, es, 0.0, 1.0, 0.0)
        bsdf = m.node_tree.nodes.get('Principled BSDF')
        if bsdf:
            bsdf.inputs['Alpha'].default_value = a
        try:
            m.surface_render_method = 'DITHERED'
        except Exception:
            pass
        m.use_backface_culling = True
        MATS[name] = m


def make_puff_soft_mb(mat='smoke_soft_dark', seed=0):
    """Smoother 4-lobe smoke billow (translucent material)."""
    rng = random.Random(seed)
    mb = MB()
    for ox, oy, oz, rr in ((0.0, 0.0, 0.0, 0.50), (0.22, 0.05, 0.12, 0.36),
                           (-0.24, -0.06, -0.04, 0.34), (0.05, 0.10, 0.26, 0.30)):
        rx = rr * rng.uniform(0.90, 1.10)
        ry = rr * rng.uniform(0.88, 1.08)
        rz = rr * 0.86 * rng.uniform(0.90, 1.10)
        mb.ellipsoid(ox + rng.uniform(-0.04, 0.04), oy + rng.uniform(-0.04, 0.04),
                     oz + rng.uniform(-0.03, 0.03), rx, ry, rz, mat, seg=10, rings=6)
    return mb


def add_puff_soft(era, name, mat, loc, t_birth, rise, drift, s_end, life=3.2, seed=0, squash=0.9,
                  cut_len=7.0):
    """Same animation as build_kokujo.add_puff, with the translucent billow mesh."""
    fs = era.cut_start
    rng = random.Random(seed)
    mb = make_puff_soft_mb(mat, seed)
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


def make_flame_v3_mb(w=1.0, h=1.0, seed=0):
    """Tall multi-tongue flame cluster (v3): narrow irregular spires instead of round blobs."""
    rng = random.Random(seed)
    mb = MB()
    for k in range(5):
        fx = rng.uniform(-0.44, 0.44) * w
        fy = rng.uniform(0.04, 0.24) * w
        top = rng.uniform(1.05, 1.55) * h
        base = rng.uniform(0.15, 0.45) * h
        rw = rng.uniform(0.09, 0.15) * w
        mb.ellipsoid(fx, fy, (top + base) * 0.5, rw, rw * 0.85, (top - base) * 0.5, 'flame_c',
                     seg=6, rings=4)
    for k in range(7):
        fx = (k - 3) * 0.125 * w + rng.uniform(-0.05, 0.05) * w
        fy = rng.uniform(-0.18, 0.06) * w
        top = rng.uniform(0.62, 1.18) * h * (1.0 - 0.07 * abs(k - 3))
        base = rng.uniform(0.05, 0.30) * h
        rw = rng.uniform(0.11, 0.18) * w
        mb.ellipsoid(fx, fy, (top + base) * 0.5, rw, rw * 0.88, (top - base) * 0.5, 'flame_b',
                     seg=6, rings=4)
    for k in range(5):
        fx = rng.uniform(-0.30, 0.30) * w
        fy = rng.uniform(-0.28, -0.12) * w
        top = rng.uniform(0.34, 0.62) * h
        base = rng.uniform(0.04, 0.18) * h
        rw = rng.uniform(0.07, 0.12) * w
        mb.ellipsoid(fx, fy, (top + base) * 0.5, rw, rw * 0.8, (top - base) * 0.5, 'flame_a',
                     seg=6, rings=4)
    if rng.random() < 0.7:
        fx = rng.uniform(-0.2, 0.2) * w
        top = rng.uniform(1.35, 1.65) * h
        bot = top - rng.uniform(0.18, 0.30) * h
        rw = rng.uniform(0.05, 0.08) * w
        mb.ellipsoid(fx, 0.06 * w, (top + bot) * 0.5, rw, rw, (top - bot) * 0.5, 'flame_c',
                     seg=6, rings=3)
    return mb


def add_flame_tok(era, name, loc, w, h, t_birth, t_end=7.0, seed=0, cut_len=7.0, wob=0.20):
    mb = make_flame_v3_mb(w, h, seed=seed)
    ob = era.add(name, mb, loc=loc, rot_z=0.0, instant=True)
    key_flame(ob, era.cut_start, t_birth, t_end=t_end, seed=seed * 7 + 3, cut_len=cut_len, wob=wob)
    return ob


# ----------------------------------------------------------------------------
# Shared stage (table + walnut plinth + earth block)
# ----------------------------------------------------------------------------
def build_shared_tokyoeki():
    col = bs.get_collection('00_SHARED')

    def add(name, mb, loc=(0, 0, 0), bevel=0.0):
        me = bs.mb_to_mesh(mb, 'TOKYOEKI__' + name)
        ob = bpy.data.objects.new('TOKYOEKI__' + name, me)
        col.objects.link(ob)
        ob.location = loc
        if bevel > 0:
            bs.add_bevel(ob, bevel, 1)
        return ob

    mb = MB()
    mb.box(-120, 120, -120, 120, bs.TABLE_Z - 0.25, bs.TABLE_Z, 'table_slate')
    add('Table', mb)
    mb = MB()
    mb.box(GX0 - 0.55, GX1 + 0.55, GY0 - 0.55, GY1 + 0.55, -3.62, -0.78, 'wood_walnut')
    add('Plinth', mb, bevel=0.05)
    mb = MB()
    mb.box(GX0, GX1, GY0, GY1, -0.9, -0.05, 'earth_mid')
    add('EarthBase', mb)
    return col


# ----------------------------------------------------------------------------
# Ground plate, overlays, tracks, viaduct
# ----------------------------------------------------------------------------
def ground_top_mb():
    mb = MB()
    mb.box(GX0, GX1, GY0, GY1, -0.05, 0.0, 'earth_top')
    return mb


def ground_tops_mb():
    mb = MB()
    t = G_TOP
    # Marunouchi plaza in front of the station
    mb.box(-7.7, 7.7, -3.70, SY_F + 0.06, 0.0, t, 'plaza')
    mb.box(-7.9, 7.9, -3.86, -3.70, 0.0, t + 0.035, 'sidewalk')
    # apron strip along the facade
    mb.box(SX0 - 0.7, SX1 + 0.7, SY_F - 0.0, SY_F + 0.06, 0.0, t + 0.012, 'sidewalk_warm')
    # road with lane dashes
    mb.box(-11.9, 11.9, -5.20, -3.86, 0.0, t, 'road_asphalt')
    k = 0
    while k < 18:
        x = -11.3 + k * 1.3
        mb.box(x, x + 0.62, -4.50, -4.44, t, t + 0.012, 'line_white')
        k += 1
    # south sidewalk + park strip
    mb.box(-11.9, 11.9, -6.70, -5.20, 0.0, t + 0.010, 'sidewalk_warm')
    mb.box(-11.9, 11.9, GY0 + 0.12, -6.70, 0.0, t + 0.016, 'park_grass')
    mb.box(-3.0, 3.0, -7.9, -7.1, t + 0.016, t + 0.026, 'garden_path')
    # side grounds beside the station
    mb.box(-11.9, -7.9, -6.70, 1.0, 0.0, t, 'ground_urban')
    mb.box(7.9, 11.9, -6.70, 1.0, 0.0, t, 'ground_urban')
    # station rear apron / platform strip
    mb.box(-11.9, 11.9, SY_B + 0.02, VIA_Y0 - 0.08, 0.0, t + 0.020, 'concrete')
    for px in (-9.6, -4.8, 0.0, 4.8, 9.6):
        mb.box(px - 2.0, px + 2.0, 1.20, 1.52, t + 0.020, t + 0.075, 'platform')
    # city ground behind the yard
    mb.box(-11.9, 11.9, TRACK_Y[-1] + 0.60, GY1 - 0.10, 0.0, t, 'ground_urban')
    mb.box(-11.9, 11.9, TRACK_Y[-1] + 0.60, 7.15, 0.0, t + 0.012, 'sidewalk')
    return mb


def tracks_mb():
    mb = MB()
    mb.box(TRACK_X0, TRACK_X1, TRACK_Y[0] - 0.42, TRACK_Y[-1] + 0.42, 0.0, 0.02, 'ballast_gray')
    for ty in TRACK_Y:
        x = TRACK_X0 + 0.14
        while x < TRACK_X1 - 0.10:
            mb.box(x, x + 0.07, ty - 0.20, ty + 0.20, 0.02, 0.045, 'tie_brown')
            x += 0.30
        for dy in (-0.075, 0.075):
            mb.box(TRACK_X0, TRACK_X1, ty + dy - 0.016, ty + dy + 0.016, 0.045, RAIL_Z, 'rail_steel')
    return mb


def viaduct_mb():
    mb = MB()
    y0, y1, zt = VIA_Y0, VIA_Y1, VIA_TOP
    mb.box(TRACK_X0, TRACK_X1, y0, y1, zt - 0.16, zt, 'concrete')
    # parapets
    mb.box(TRACK_X0, TRACK_X1, y0 - 0.05, y0, zt, zt + 0.15, 'concrete_light')
    mb.box(TRACK_X0, TRACK_X1, y1, y1 + 0.05, zt, zt + 0.15, 'concrete_light')
    # piers with caps
    for px in (-11.0, -7.6, -4.2, -0.8, 2.6, 6.0, 9.4, 11.6):
        mb.box(px - 0.15, px + 0.15, y0 + 0.22, y1 - 0.22, 0.0, zt - 0.30, 'concrete_dark')
        mb.box(px - 0.33, px + 0.33, y0 + 0.08, y1 - 0.08, zt - 0.30, zt - 0.16, 'concrete')
    # slab track rails
    for dy in (-0.075, 0.075):
        mb.box(TRACK_X0, TRACK_X1, VIA_CY + dy - 0.016, VIA_CY + dy + 0.016, zt, zt + 0.035, 'rail_steel')
    return mb


# ----------------------------------------------------------------------------
# Station parts
# ----------------------------------------------------------------------------
def _win_front(mb, xc, yf, z0, z1, w=0.27, mat='window_dark', trim='stone_trim'):
    mb.box(xc - w / 2, xc + w / 2, yf - 0.035, yf + 0.02, z0, z1, mat)
    if trim:
        hw = w / 2 + 0.055
        mb.box(xc - hw, xc + hw, yf - 0.07, yf + 0.02, z0 - 0.065, z0 - 0.005, trim)
        mb.box(xc - hw, xc + hw, yf - 0.07, yf + 0.02, z1 + 0.005, z1 + 0.075, trim)
        mb.box(xc - w / 2 - 0.015, xc + w / 2 + 0.015, yf - 0.055, yf + 0.02, z1 + 0.075, z1 + 0.12, trim)


def _win_side(mb, xf, sgn, yc, z0, z1, w=0.27, mat='window_dark', trim='stone_trim'):
    xa, xb = sorted((xf - sgn * 0.02, xf + sgn * 0.035))
    mb.box(xa, xb, yc - w / 2, yc + w / 2, z0, z1, mat)
    if trim:
        hw = w / 2 + 0.055
        ta, tb = sorted((xf - sgn * 0.02, xf + sgn * 0.075))
        mb.box(ta, tb, yc - hw, yc + hw, z0 - 0.065, z0 - 0.005, trim)
        mb.box(ta, tb, yc - hw, yc + hw, z1 + 0.005, z1 + 0.075, trim)
        la, lb = sorted((xf - sgn * 0.02, xf + sgn * 0.06))
        mb.box(la, lb, yc - w / 2 - 0.015, yc + w / 2 + 0.015, z1 + 0.075, z1 + 0.12, trim)


WING_X = [-3.72, -3.04, -2.36, -1.70]
PAV_X = [4.28, 4.95, 5.62]


def _bay_xs():
    return WING_X + [-x for x in WING_X][::-1] + [-x for x in PAV_X][::-1] + PAV_X


def make_station_base_mb():
    mb = MB()
    # ---- walls (floors 1-2) ----
    mb.box(SX0, SX1, SY_F, SY_B, 0.0, Z_F2, 'brick_station')
    # plinth + string courses
    mb.box(SX0 - 0.12, SX1 + 0.12, SY_F - 0.17, SY_B + 0.15, 0.0, 0.30, 'stone_gray')
    mb.box(SX0 - 0.12, SX1 + 0.12, SY_F - 0.17, SY_B + 0.15, 0.30, 0.38, 'stone_trim')
    mb.box(SX0 - 0.07, SX1 + 0.07, SY_F - 0.10, SY_B + 0.09, Z_F1 - 0.06, Z_F1 + 0.03, 'stone_trim')
    mb.box(SX0 - 0.09, SX1 + 0.09, SY_F - 0.13, SY_B + 0.11, Z_F2 - 0.14, Z_F2 - 0.02, 'stone_trim')
    # corner quoins
    for cx, sx in ((SX0, 1), (SX1, -1)):
        for cy, sy in ((SY_F, 1), (SY_B, -1)):
            xa, xb = sorted((cx, cx + sx * 0.16))
            ya, yb = sorted((cy, cy + sy * 0.16))
            mb.box(xa, xb, ya, yb, 0.38, Z_F2 - 0.14, 'stone_trim')
    # ---- front windows ----
    for xc in _bay_xs():
        _win_front(mb, xc, SY_F, 0.56, 1.12, 0.27)
        _win_front(mb, xc, SY_F, 1.50, 2.02, 0.27)
    # ---- side (end) windows ----
    for sgn, xf in ((-1, SX0), (1, SX1)):
        for yc in (-1.15, -0.55, 0.05, 0.62):
            _win_side(mb, xf, sgn, yc, 0.56, 1.12, 0.27)
            _win_side(mb, xf, sgn, yc, 1.50, 2.02, 0.27)
    # ---- rear windows (simple) ----
    for k in range(13):
        xc = -5.3 + k * 0.883
        for z0 in (0.56, 1.50):
            mb.box(xc - 0.12, xc + 0.12, SY_B - 0.02, SY_B + 0.03, z0, z0 + 0.52, 'window_dark')
    # ---- central portico ----
    mb.box(-1.5, 1.5, -2.12, SY_F + 0.02, 0.0, Z_F2, 'brick_station')
    mb.box(-1.62, 1.62, -2.22, -2.02, 0.0, 0.30, 'stone_gray')
    mb.box(-1.62, 1.62, -2.22, -2.02, 0.30, 0.38, 'stone_trim')
    mb.box(-1.58, 1.58, -2.24, -2.0, 1.88, 2.02, 'stone_trim')
    mb.box(-1.62, 1.62, -2.26, -2.0, 2.16, 2.25, 'stone_trim')
    # balustrade
    k = 0
    while k < 9:
        bx = -1.45 + k * 0.3625
        mb.box(bx - 0.036, bx + 0.036, -2.17, -2.11, 2.02, 2.17, 'stone_trim')
        k += 1
    mb.box(-1.5, 1.5, -2.18, -2.10, 2.14, 2.19, 'stone_trim')
    # pilasters
    for cx in (-1.36, -0.48, 0.48, 1.36):
        mb.box(cx - 0.075, cx + 0.075, -2.21, -2.10, 0.38, 1.88, 'stone_trim')
        mb.box(cx - 0.095, cx + 0.095, -2.23, -2.10, 0.38, 0.50, 'stone_trim')
        mb.box(cx - 0.095, cx + 0.095, -2.23, -2.10, 1.74, 1.88, 'stone_trim')
    # three tall doorways + windows over them
    for cx in (-0.88, 0.0, 0.88):
        mb.box(cx - 0.27, cx + 0.27, -2.15, -2.06, 0.38, 1.24, 'window_dark')
        mb.box(cx - 0.035, cx + 0.035, -2.165, -2.08, 0.38, 1.24, 'stone_trim')
        mb.box(cx - 0.33, cx + 0.33, -2.17, -2.06, 1.24, 1.38, 'stone_trim')
        mb.box(cx - 0.21, cx + 0.21, -2.17, -2.08, 1.38, 1.45, 'stone_trim')
        _win_front(mb, cx, -2.12, 1.52, 1.78, 0.24)
    # steps
    mb.box(-1.88, 1.88, -2.40, -2.14, 0.0, 0.13, 'stone_gray')
    mb.box(-2.02, 2.02, -2.54, -2.32, 0.0, 0.065, 'stone_gray')
    return mb


def make_station_floor3_mb():
    """Third floor + slate roof + pediment. Local z 0 == world Z_F2."""
    mb = MB()
    mb.box(SX0, SX1, SY_F, SY_B, 0.0, 0.80, 'brick_station')
    mb.box(SX0 - 0.14, SX1 + 0.14, SY_F - 0.19, SY_B + 0.17, 0.74, 0.86, 'stone_trim')
    mb.box(SX0 - 0.10, SX1 + 0.10, SY_F - 0.15, SY_B + 0.13, 0.86, 0.93, 'stone_trim')
    # 3F windows (wing bays + corner bays; the dome drums cover the pavilion bays)
    for xc in WING_X + [-x for x in WING_X][::-1] + [-5.5, 5.5]:
        _win_front(mb, xc, SY_F, 0.16, 0.62, 0.25)
    for sgn, xf in ((-1, SX0), (1, SX1)):
        for yc in (-1.15, -0.55, 0.05, 0.62):
            _win_side(mb, xf, sgn, yc, 0.16, 0.62, 0.25)
    for k in range(13):
        xc = -5.3 + k * 0.883
        mb.box(xc - 0.11, xc + 0.11, SY_B - 0.02, SY_B + 0.03, 0.16, 0.62, 'window_dark')
    # main roof (ridge along X)
    mb.gable(SX0 - 0.05, SX1 + 0.05, SY_F - 0.20, SY_B + 0.18, 0.93, 0.64, 'roof_slate', 'brick_station',
             ridge='x', ov=0.0, ovy=0.0)
    # small roof dormers
    for xc in (-3.36, -2.04, 2.04, 3.36):
        mb.box(xc - 0.24, xc + 0.24, SY_F - 0.07, SY_F + 0.26, 0.99, 1.21, 'roof_slate')
        mb.box(xc - 0.13, xc + 0.13, SY_F - 0.085, SY_F - 0.06, 1.03, 1.16, 'window_dark')
    # central upper block + big pediment (ridge along Y, gable face to -y)
    mb.box(-1.52, 1.52, -2.12, SY_F + 0.02, 0.0, 1.08, 'brick_station')
    for cx in (-0.88, 0.0, 0.88):
        _win_front(mb, cx, -2.12, 0.20, 0.68, 0.25)
    mb.box(-1.64, 1.64, -2.22, -2.0, 1.02, 1.12, 'stone_trim')
    mb.gable(-1.62, 1.62, -2.14, SY_F - 0.02, 1.12, 0.62, 'roof_slate', 'brick_station',
             ridge='y', ov=0.0, ovy=0.0)
    # pediment oculus + finial
    mb.box(-0.17, 0.17, -2.165, -2.12, 1.22, 1.50, 'stone_trim')
    mb.box(-0.10, 0.10, -2.175, -2.14, 1.27, 1.45, 'window_dark')
    mb.cyl_z(0, -1.58, 1.68, 0.035, 0.24, 'stone_trim', seg=6)
    return mb


def make_dome_mb(r=DOME_R, h_drum=1.70):
    """Octagonal brick drum + slate dome + lantern + gold finial. Local z 0 == world Z_F2."""
    mb = MB()
    mb.cyl_z(0, 0, 0.0, r + 0.08, 0.14, 'stone_trim', seg=8)
    mb.cyl_z(0, 0, 0.14, r, h_drum - 0.28, 'brick_station', seg=8)
    mb.cyl_z(0, 0, h_drum - 0.14, r + 0.10, 0.14, 'stone_trim', seg=8)
    # windows on the 8 faces (every second face) + pilasters on the corners
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        dx, dy = math.sin(a), -math.cos(a)
        mb.obox((r - 0.01) * dx, (r - 0.01) * dy, 0.0, 0.13, 0.32, 0.58, 'window_dark', rot=a, zc=0.94)
        mb.obox((r + 0.01) * dx, (r + 0.01) * dy, 0.0, 0.15, 0.42, 0.09, 'stone_trim', rot=a, zc=1.27)
        mb.obox((r + 0.01) * dx, (r + 0.01) * dy, 0.0, 0.15, 0.42, 0.09, 'stone_trim', rot=a, zc=0.60)
    for k in range(8):
        a = math.radians(45 * k)
        dx, dy = math.sin(a), -math.cos(a)
        mb.obox((r + 0.012) * dx, (r + 0.012) * dy, 0.14, 0.10, 0.12, h_drum - 0.28, 'stone_trim', rot=a)
    # dome shell
    mb.cyl_z(0, 0, h_drum, r + 0.12, 0.50, 'dome_slate', seg=8, r_top=r * 0.58)
    mb.cyl_z(0, 0, h_drum + 0.50, r * 0.58, 0.34, 'dome_slate', seg=8, r_top=0.17)
    # ribs
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        dx, dy = math.sin(a), -math.cos(a)
        mb.obox((r * 0.84) * dx, (r * 0.84) * dy, h_drum + 0.0, 0.06, 0.05, 0.56, 'dome_rib', rot=a)
    mb.cyl_z(0, 0, h_drum + 0.82, 0.33, 0.08, 'dome_rib', seg=8)
    # lantern
    mb.cyl_z(0, 0, h_drum + 0.90, 0.28, 0.38, 'stone_trim', seg=8)
    mb.cyl_z(0, 0, h_drum + 1.00, 0.295, 0.17, 'window_dark', seg=8)
    mb.cyl_z(0, 0, h_drum + 1.28, 0.33, 0.09, 'stone_trim', seg=8)
    mb.cyl_z(0, 0, h_drum + 1.37, 0.31, 0.26, 'dome_slate', seg=8, r_top=0.035)
    # finial
    mb.cyl_z(0, 0, h_drum + 1.63, 0.03, 0.26, 'gold', seg=6)
    mb.ellipsoid(0, 0, h_drum + 1.95, 0.055, 0.055, 0.055, 'gold', seg=6, rings=3)
    return mb


def make_roof2_mb():
    """2-storey postwar substitute: hipped slate roof + two low octagonal pavilion roofs."""
    mb = MB()
    mb.hip(SX0 - 0.22, SX1 + 0.22, SY_F - 0.28, SY_B + 0.22, 0.0, 0.66, 'roof_slate', inset=0.85, ridge='x')
    mb.box(SX0 - 0.24, SX1 + 0.24, SY_F - 0.30, SY_F - 0.22, -0.02, 0.07, 'stone_trim')
    mb.box(SX0 - 0.24, SX1 + 0.24, SY_B + 0.22, SY_B + 0.30, -0.02, 0.07, 'stone_trim')
    # low octagonal drums where the domes used to be
    for sx in (-1, 1):
        cx = sx * DOME_X
        mb.cyl_z(cx, DOME_Y, 0.0, 1.04, 0.34, 'brick_station', seg=8)
        mb.cyl_z(cx, DOME_Y, 0.34, 1.12, 0.08, 'stone_trim', seg=8)
        mb.cyl_z(cx, DOME_Y, 0.42, 1.20, 0.90, 'roof_slate', seg=8, r_top=0.10)
        mb.cyl_z(cx, DOME_Y, 1.32, 0.035, 0.26, 'gold', seg=6)
        for k in range(8):
            a = math.radians(45 * k)
            mb.obox(cx + 1.045 * math.sin(a), DOME_Y - 1.045 * math.cos(a), 0.0, 0.08, 0.09, 0.34,
                    'stone_trim', rot=a)
    return mb


def make_scaffold_mb():
    """Prefabricated scaffolding + grey sheet panels wrapping the 2-storey facade."""
    mb = MB()
    z0, z1 = 0.24, 3.62
    yf = -2.58
    xs = [-6.2 + i * 0.413 for i in range(31)]
    for x in xs:
        mb.box(x - 0.028, x + 0.028, yf - 0.03, yf + 0.03, z0, z1, 'steel_light')
    z = z0
    while z <= z1 + 0.01:
        mb.box(xs[0] - 0.03, xs[-1] + 0.03, yf - 0.03, yf + 0.03, z - 0.028, z + 0.028, 'steel_light')
        z += 0.48
    # sheet panels (checkerboard so brick peeks through)
    rows = 7
    for r in range(rows):
        za = z0 + r * 0.48 + 0.04
        for i in range(len(xs) - 1):
            if (i * 3 + r * 5 + (i // 4)) % 5 in (0, 1, 3):
                mb.box(xs[i] + 0.04, xs[i + 1] - 0.04, yf - 0.045, yf - 0.028, za, za + 0.40, 'scaffold_sheet')
    # return scaffolds at both ends
    for sgn in (-1, 1):
        xp = sgn * 6.34
        ys = [SY_F - 0.75 + i * 0.42 for i in range(6)]
        for y in ys:
            mb.box(xp - 0.03, xp + 0.03, y - 0.028, y + 0.028, z0, z1, 'steel_light')
        z = z0
        while z <= z1 + 0.01:
            mb.box(xp - 0.03, xp + 0.03, ys[0] - 0.03, ys[-1] + 0.03, z - 0.028, z + 0.028, 'steel_light')
            z += 0.48
        for r in range(rows):
            za = z0 + r * 0.48 + 0.04
            for i in range(len(ys) - 1):
                if (i * 2 + r * 3 + (r // 2)) % 4 != 0:
                    mb.box(xp - 0.02, xp + 0.02, ys[i] + 0.04, ys[i + 1] - 0.04, za, za + 0.40, 'scaffold_sheet')
    return mb


# ----------------------------------------------------------------------------
# Shinkansen (0-series style), built along +X with the nose at +X, z=0 at rail top
# ----------------------------------------------------------------------------
def make_shinkansen_mb(n_cars=4, body='train_white', stripe='shink_blue', roof='train_roof'):
    mb = MB()
    gap = 0.06
    car_len = 1.05
    L = n_cars * car_len + (n_cars - 1) * gap
    x0 = -L / 2
    wz = 0.30
    h = 0.48
    hw = 0.19
    for ci in range(n_cars):
        xa = x0 + ci * (car_len + gap)
        xb = xa + car_len
        xa += 0.01
        xb -= 0.01
        mb.box(xa, xb, -hw, hw, wz, wz + h, body)
        mb.box(xa + 0.05, xb - 0.05, -hw + 0.025, hw - 0.025, 0.11, wz, 'train_under')
        for sy in (-hw, hw):
            o = 0.010 if sy > 0 else -0.010
            # blue waist stripe
            mb.box(xa, xb, sy + min(o, 0), sy + max(o, 0), wz + 0.07, wz + 0.16, stripe)
            # window band + body couplers between the panes
            mb.box(xa + 0.05, xb - 0.05, sy + min(o * 0.7, 0), sy + max(o * 0.7, 0), wz + 0.25, wz + 0.39, 'window_dark')
            for k in range(5):
                px = xa + 0.13 + k * 0.195
                mb.box(px - 0.03, px + 0.03, sy + min(o * 1.25, 0), sy + max(o * 1.25, 0), wz + 0.24, wz + 0.40, body)
        # roof
        mb.box(xa + 0.02, xb - 0.02, -hw + 0.025, hw - 0.025, wz + h, wz + h + 0.04, roof)
        mb.box(xa + 0.22, xb - 0.22, -hw * 0.55, hw * 0.55, wz + h + 0.04, wz + h + 0.075, roof)
        # bogies + wheels (axles along Y)
        for bx in (xa + 0.24, xb - 0.24):
            mb.box(bx - 0.10, bx + 0.10, -hw + 0.02, hw - 0.02, 0.06, 0.12, 'train_under')
            for wy in (-hw + 0.01, hw - 0.01):
                mb.cyl_y(bx, wy, 0.10, 0.085, 0.045, 'train_black', seg=10)
    # streamlined nose on the +X end
    xf = x0 + L
    mb.ellipsoid(xf + 0.02, 0, wz + h * 0.48, 0.52, hw + 0.005, h * 0.50, body, seg=12, rings=6)
    mb.ellipsoid(xf + 0.14, 0, wz + h * 0.72, 0.26, hw * 0.72, h * 0.16, 'window_dark', seg=8, rings=4)
    mb.box(xf - 0.02, xf + 0.10, -hw - 0.006, hw + 0.006, wz + 0.07, wz + 0.16, stripe)
    mb.cyl_x(xf + 0.40, 0.0, wz + 0.16, 0.03, 0.03, 'light_warm', seg=8)
    # tapered tail on the -X end
    mb.ellipsoid(x0 - 0.01, 0, wz + h * 0.48, 0.30, hw + 0.003, h * 0.48, body, seg=10, rings=5)
    total = L + 0.72
    return mb, total


# ----------------------------------------------------------------------------
# Scenery helpers
# ----------------------------------------------------------------------------
def _plaza_spots(rng, n):
    spots = []
    tries = 0
    while len(spots) < n and tries < 4000:
        tries += 1
        if rng.random() < 0.78:
            x = rng.uniform(-6.6, 6.6)
            y = rng.uniform(-3.40, -1.95)
        else:
            x = rng.uniform(-7.2, 7.2)
            y = rng.uniform(-6.35, -5.45)
        if all((x - sx) ** 2 + (y - sy) ** 2 > 0.44 ** 2 for sx, sy in spots):
            spots.append((x, y))
    return spots


def add_trees(era, seed=515):
    leaves = ('leaf_mid', 'leaf_dark', 'leaf_light')
    rng = random.Random(seed)
    for i, (x, y) in enumerate(PLAZA_TREES):
        k = i % 3
        me = _shared_mesh(f'tree_{k}', lambda k=k: bs.make_tree_mb(
            leaf=leaves[k], style=0, trunk_h=0.50, crown_r=0.30))
        sc = rng.uniform(0.92, 1.18)
        rot = rng.uniform(0, 6.28)
        on_grass = y < -6.8
        era.add_instance(f'Tree_{i:02d}', me, loc=(x, y, G_TOP + (0.016 if on_grass else 0.0)),
                         rot_z=rot, scale=(sc, sc, sc), instant=True)


def add_present_towers(era, instant=True):
    for i, (x, y, w, d, h, wall, style) in enumerate(TOWERS):
        def _b(i=i, w=w, d=d, h=h, wall=wall, style=style):
            return bs.make_tower_mb(w=w, d=d, h=h, wall=wall, accent='tower_steel', win='window_blue',
                                    style=style, rng=random.Random(900 + i), lit_frac=0.18,
                                    crown=0.9, spire=(i % 4 == 1))
        me = _shared_mesh(f'tower_{i:02d}', _b)
        era.add_instance(f'Tower_{i:02d}', me, loc=(x, y, G_TOP), rot_z=((i % 2) * 0.06 - 0.03),
                         instant=instant)


def _add_ground(era):
    era.add_instance('Ground', _shared_mesh('ground', ground_top_mb), instant=True)
    era.add_instance('GroundTops', _shared_mesh('ground_tops', ground_tops_mb), instant=True)
    era.add_instance('Tracks', _shared_mesh('tracks', tracks_mb), instant=True)


def _add_viaduct(era, instant=True, birth=0.0):
    if instant:
        era.add_instance('Viaduct', _shared_mesh('viaduct', viaduct_mb), instant=True)
    else:
        era.add('Viaduct', viaduct_mb(), instant=False, birth=birth, dur=0.7, style='grow_x')


def _add_station_full(era):
    era.add_instance('StationBase', _shared_mesh('station_base', make_station_base_mb), instant=True)
    era.add_instance('Floor3', _shared_mesh('station_floor3', make_station_floor3_mb),
                     loc=(0, 0, Z_F2), instant=True)
    dme = _shared_mesh('station_dome', make_dome_mb)
    era.add_instance('DomeL', dme, loc=(-DOME_X, DOME_Y, Z_F2), instant=True)
    era.add_instance('DomeR', dme, loc=(DOME_X, DOME_Y, Z_F2), instant=True)


def _add_station_2f(era):
    era.add_instance('StationBase', _shared_mesh('station_base', make_station_base_mb), instant=True)
    return era.add_instance('Roof2', _shared_mesh('station_roof2', make_roof2_mb),
                            loc=(0, 0, Z_F2), instant=True)


MEIJI_TOWN_SPECS = [
    # (x, y, w, d, h)
    # back row: taller 3-4 storey brick offices / warehouses against the diorama edge
    (-9.8, 11.15, 2.6, 1.5, 3.10), (-6.9, 11.20, 2.4, 1.5, 2.65), (-3.9, 11.10, 2.6, 1.5, 3.35),
    (-0.9, 11.20, 2.6, 1.5, 2.85), (2.1, 11.15, 2.6, 1.5, 3.50), (5.1, 11.20, 2.4, 1.5, 2.95),
    (7.9, 11.10, 2.6, 1.5, 3.25), (10.5, 11.20, 2.0, 1.5, 2.75),
    # middle row
    (-9.6, 9.50, 2.5, 1.9, 2.10), (-6.6, 9.90, 2.4, 1.8, 1.75), (-3.6, 9.50, 2.7, 2.0, 2.35),
    (-0.5, 10.00, 2.5, 1.8, 1.85), (2.6, 9.60, 2.6, 2.0, 2.60), (5.7, 9.90, 2.4, 1.8, 1.95),
    (8.6, 9.50, 2.4, 1.9, 2.20), (10.9, 9.90, 1.8, 1.8, 1.70),
    # front row just behind the yard tracks
    (-10.2, 7.50, 1.9, 1.6, 1.25), (-7.6, 7.80, 2.0, 1.5, 1.50), (-4.9, 7.60, 2.1, 1.5, 1.20),
    (-2.0, 7.80, 2.1, 1.5, 1.45), (0.9, 7.60, 2.0, 1.5, 1.30), (3.7, 7.80, 2.1, 1.5, 1.55),
    (6.5, 7.60, 2.0, 1.5, 1.25), (9.3, 7.70, 2.0, 1.5, 1.40),
    # flanks beside the station
    (-10.4, -0.3, 1.8, 1.7, 1.35), (10.4, -0.4, 1.8, 1.7, 1.30),
]


def _add_town_meiji(era, seed=1908):
    rng = random.Random(seed)
    walls = ['bld_cream', 'bld_sand', 'bld_rose', 'bld_brown', 'bld_ochre', 'bld_white', 'timber_mid']
    acc = ['roof_slate', 'roof_charcoal', 'roof_rust', 'roof_gray', 'roof_brown', 'roof_slate']
    for i, (x, y, w, d, h) in enumerate(MEIJI_TOWN_SPECS):
        floors = max(2, min(5, int(round((h - 0.15) / 0.58))))
        wall = walls[i % len(walls)]
        if i < 8 and i % 3 == 1:
            wall = 'bld_rose'
        gable = (i >= 8 and i % 3 == 1) or (i < 8 and i % 4 == 2)

        def _b(i=i, w=w, d=d, h=h, wall=wall, floors=floors, gable=gable):
            return bs.make_block_mb(w=w, d=d, h=h, wall=wall, win='window_dark',
                                    accent=acc[i % len(acc)], floors=floors, cols_s=3, cols_e=2,
                                    rng=random.Random(300 + i), shopfront=False, roofbox=(i % 2 == 0),
                                    roof_kind=('gable' if gable else 'flat'), sign=False,
                                    base_mat='stone_gray', window_trim='stone_trim')
        me = _shared_mesh(f'town_{i:02d}', _b)
        era.add_instance(f'Town_{i:02d}', me, loc=(x, y, G_TOP), rot_z=rng.uniform(-0.05, 0.05),
                         instant=False, birth=0.15 + i * 0.04, dur=0.5, style='grow_z')


MIDRISE_1964_SPECS = [
    # back row (8-11 storey offices, the 1964 Marunouchi skyline)
    (-10.0, 11.20, 2.4, 1.5, 5.2, 'concrete_light'), (-7.0, 11.15, 2.4, 1.5, 4.6, 'bld_sand'),
    (-4.0, 11.20, 2.5, 1.5, 6.0, 'bld_teal'), (-0.9, 11.15, 2.5, 1.5, 5.0, 'bld_cream'),
    (2.2, 11.20, 2.5, 1.5, 5.8, 'bld_white'), (5.3, 11.15, 2.4, 1.5, 4.8, 'bld_rose'),
    (8.3, 11.20, 2.4, 1.5, 5.4, 'bld_ochre'), (10.6, 11.15, 1.9, 1.5, 4.4, 'bld_olivegray'),
    # middle row
    (-9.6, 9.40, 2.3, 2.0, 4.0, 'bld_cream'), (-6.4, 9.80, 2.2, 1.9, 3.4, 'bld_sand'),
    (-3.2, 9.50, 2.6, 2.1, 4.8, 'bld_teal'), (0.2, 10.00, 2.4, 2.0, 3.6, 'concrete_light'),
    (3.6, 9.60, 2.4, 2.0, 5.0, 'bld_white'), (7.0, 9.90, 2.3, 1.9, 4.0, 'bld_ochre'),
    (10.2, 9.50, 2.1, 2.0, 4.5, 'bld_rose'),
    # front row
    (-9.4, 7.80, 1.9, 1.5, 2.2, 'bld_olivegray'), (-4.6, 7.75, 1.9, 1.5, 2.6, 'bld_cream'),
    (0.4, 7.80, 1.9, 1.5, 2.1, 'bld_sand'), (5.2, 7.75, 1.9, 1.5, 2.5, 'bld_teal'),
    (9.6, 7.80, 1.8, 1.5, 2.3, 'bld_white'),
    # flanks
    (-10.4, -0.3, 1.8, 1.7, 2.6, 'bld_cream'), (10.4, -0.4, 1.8, 1.7, 2.8, 'bld_sand'),
]


def _add_midrise_1964(era, seed=1964):
    rng = random.Random(seed)
    for i, (x, y, w, d, h, wall) in enumerate(MIDRISE_1964_SPECS):
        def _b(i=i, w=w, d=d, h=h, wall=wall):
            return bs.make_block_mb(w=w, d=d, h=h, wall=wall, win='window_blue', accent='roof_gray',
                                    floors=max(3, int(h / 0.62)), cols_s=4, cols_e=2,
                                    rng=random.Random(400 + i), shopfront=False, roofbox=True,
                                    roof_kind='flat', sign=False, base_mat='concrete_dark',
                                    glass_band=False, crown=0.22)
        me = _shared_mesh(f'mid_{i:02d}', _b)
        era.add_instance(f'Mid_{i:02d}', me, loc=(x, y, G_TOP), rot_z=rng.uniform(-0.04, 0.04),
                         instant=False, birth=1.40 + i * 0.12, dur=0.7, style='grow_z')


def _add_cars(era, fs, fe, fwd_xs, back_xs, v=1.5):
    span = (fe - fs) / FPS
    colors = ['car_white', 'car_red', 'car_blue', 'car_yellow']
    specs = []
    for i, x in enumerate(fwd_xs):
        specs.append((f'CarFwd_{i}', x, -4.15, -math.pi / 2, v, colors[i % 4]))
    for i, x in enumerate(back_xs):
        specs.append((f'CarBack_{i}', x, -4.85, math.pi / 2, -v * 0.92, colors[(i + 2) % 4]))
    for i, (name, x0, y, rz, vx, col) in enumerate(specs):
        mb = bs.make_car_mb(color=col, kind=('taxi' if i == 1 else 'car'))
        ob = era.add(name, mb, loc=(x0, y, G_TOP + 0.012), rot_z=rz, instant=True)
        bs.key_axis(ob, 0, [(fs, x0), (fe, x0 + vx * span)], interp='LINEAR')


def _key_train(era, ob, fs, fe, x0, vx):
    span = (fe - fs) / FPS
    bs.key_axis(ob, 0, [(fs, x0), (fe, x0 + vx * span)], interp='LINEAR')
    return x0 + vx * span


def _add_present_trains(era, fs, fe, x_shink, x_comm):
    smb, _L = make_shinkansen_mb(n_cars=4)
    ob = era.add('Shinkansen', smb, loc=(x_shink, VIA_CY, VIA_TOP + 0.036), instant=True)
    _key_train(era, ob, fs, fe, x_shink, 1.10)
    cmb, _Lc = bs.make_commuter_train(stripe='train_yamanote', body='train_silver', roof='train_roof',
                                      door='train_silver', n_cars=3, car_len=0.88, width=0.30,
                                      height=0.40, era='modern')
    ob2 = era.add('Commuter', cmb, loc=(x_comm, TRACK_Y[1], RAIL_Z), rot_z=math.pi / 2, instant=True)
    _key_train(era, ob2, fs, fe, x_comm, -1.00)
    # a second commuter on the Chuo-style orange stripe, far track, heading +X
    cmb2, _Lc2 = bs.make_commuter_train(stripe='train_chuo', body='train_silver', roof='train_roof',
                                        door='train_silver', n_cars=3, car_len=0.88, width=0.30,
                                        height=0.40, era='modern')
    ob3 = era.add('CommuterB', cmb2, loc=(-x_comm * 0.6, TRACK_Y[2], RAIL_Z), rot_z=-math.pi / 2, instant=True)
    _key_train(era, ob3, fs, fe, -x_comm * 0.6, 1.20)


# ----------------------------------------------------------------------------
# Cut 1 / 6: present day
# ----------------------------------------------------------------------------
def _present_era(key, label, fs, fe, x_shink, x_comm, fwd_xs, back_xs):
    era = bs.Era(key, label, [(fs, fe)], cut_start_for_pops=fs)
    _add_ground(era)
    _add_viaduct(era, instant=True)
    _add_station_full(era)
    add_present_towers(era, instant=True)
    add_trees(era)
    bt.add_people(era, random.Random(78), _plaza_spots(random.Random(77), 16), prefix='Person',
                  z=G_TOP + 0.002, birth0=0.25)
    _add_present_trains(era, fs, fe, x_shink, x_comm)
    _add_cars(era, fs, fe, fwd_xs, back_xs)
    era.finalize()
    return era


def build_prologue():
    fs, fe = TOKYO_CUTS['PROLOGUE'][:2]
    return _present_era('PROLOGUE', '01_Present_Title', fs, fe,
                        x_shink=-3.6, x_comm=5.4, fwd_xs=(-6.0, 3.5), back_xs=(8.5, -2.0))


def build_present_final():
    fs, fe = TOKYO_CUTS['PRESENT'][:2]
    return _present_era('PRESENT', '06_Present_Final', fs, fe,
                        x_shink=-3.6 - 1.10 * 5.2, x_comm=5.4 + 1.00 * 5.2,
                        fwd_xs=(-6.0 - 1.5 * 5.2, 3.5 - 1.5 * 5.2),
                        back_xs=(8.5 + 1.38 * 5.2, -2.0 + 1.38 * 5.2))


# ----------------------------------------------------------------------------
# Cut 2: 1914 opening
# ----------------------------------------------------------------------------
def build_open_1914():
    fs, fe = TOKYO_CUTS['OPEN_1914'][:2]
    span = (fe - fs) / FPS
    era = bs.Era('OPEN_1914', '02_1914_Opening', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(1914)
    _add_ground(era)
    _add_station_full(era)
    _add_town_meiji(era)
    add_trees(era)
    bt.add_people(era, random.Random(79), _plaza_spots(random.Random(77), 18), prefix='Person',
                  z=G_TOP + 0.002, birth0=0.3)
    # ---- steam train A: enters right, heads -X on the far yard track ----
    sc = 0.82
    smb, L, chimney = bs.make_steam_train(route_band='route_nippon', loco='train_green', cab='train_green',
                                          car='train_cream', car_lower='train_red', n_cars=2,
                                          accent='train_brass')
    yA = TRACK_Y[2]
    xA = 10.6
    vA = -0.90
    ob = era.add('Steam_A', smb, loc=(xA, yA, RAIL_Z), rot_z=math.pi / 2, scale=(sc, sc, sc), instant=True)
    _key_train(era, ob, fs, fe, xA, vA)
    cy = chimney[1] * sc
    cz = RAIL_Z + chimney[2] * sc
    k = 0
    t = 0.10
    while t < span - 0.25:
        tx = xA + vA * t - cy
        add_puff(era, f'SmokeA_{k:02d}', ('smoke_dark' if k % 3 == 2 else 'smoke_pale'),
                 (tx, yA, cz + 0.10), t, rise=1.9 + (k % 3) * 0.3, drift=(0.55, 0.20),
                 s_end=0.58 + 0.10 * (k % 3), life=2.3, seed=3100 + k, squash=0.85, cut_len=span)
        k += 1
        t += 0.36
    # ---- steam train B: enters left, heads +X on the near yard track ----
    smb2, L2, chimney2 = bs.make_steam_train(route_band='route_nippon', loco='train_black', cab='train_black',
                                             car='train_cream', car_lower='train_green', n_cars=2,
                                             accent='train_brass')
    yB = TRACK_Y[0]
    xB = -11.6
    vB = 0.90
    ob2 = era.add('Steam_B', smb2, loc=(xB, yB, RAIL_Z), rot_z=-math.pi / 2, scale=(sc, sc, sc), instant=True)
    _key_train(era, ob2, fs, fe, xB, vB)
    cy2 = chimney2[1] * sc
    cz2 = RAIL_Z + chimney2[2] * sc
    k = 0
    t = 0.08
    while t < span - 0.25:
        tx = xB + vB * t + cy2
        add_puff(era, f'SmokeB_{k:02d}', ('smoke_dark' if k % 3 == 1 else 'smoke_pale'),
                 (tx, yB, cz2 + 0.10), t, rise=1.7 + (k % 3) * 0.28, drift=(-0.5, 0.18),
                 s_end=0.52 + 0.09 * (k % 3), life=2.1, seed=3200 + k, squash=0.85, cut_len=span)
        k += 1
        t += 0.40
    era.finalize()
    return era


# ----------------------------------------------------------------------------
# Cut 3: May 1945 air raid
# ----------------------------------------------------------------------------
def build_war_1945():
    fs, fe = TOKYO_CUTS['WAR_1945'][:2]
    span = (fe - fs) / FPS
    era = bs.Era('WAR_1945', '03_1945_AirRaid', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(1945)
    _add_ground(era)
    era.add_instance('StationBase', _shared_mesh('station_base', make_station_base_mb), instant=True)
    f3 = era.add_instance('Floor3', _shared_mesh('station_floor3', make_station_floor3_mb),
                          loc=(0, 0, Z_F2), instant=True)
    dme = _shared_mesh('station_dome', make_dome_mb)
    dl = era.add_instance('DomeL', dme, loc=(-DOME_X, DOME_Y, Z_F2), instant=True)
    dr = era.add_instance('DomeR', dme, loc=(DOME_X, DOME_Y, Z_F2), instant=True)
    _add_town_meiji(era)
    add_trees(era)
    spots = [(-6.7, -3.2), (-5.9, -3.45), (6.5, -3.1), (5.7, -3.5), (-6.9, -5.8), (6.8, -6.0),
             (-3.9, -5.9), (3.8, -6.1)]
    rngp = random.Random(80)
    _people_static(era, rngp, [(x, y) for x, y in spots[:4]], prefix='Person', z=G_TOP + 0.002)
    # the postwar 2-storey roof rises out of the smoke
    era.add('Roof2', make_roof2_mb(), loc=(0, 0, Z_F2), instant=False, birth=2.95, dur=0.55, style='grow_xy')
    # charred scorch patches on the emergency roof (appear with Roof2)
    smb = MB()
    for sx0, sy0, srx, sry in [(-4.55, -0.48, 0.86, 0.40), (-2.85, -0.32, 0.72, 0.34),
                               (-1.10, -0.55, 0.95, 0.42), (0.75, -0.38, 0.80, 0.36),
                               (2.50, -0.52, 0.88, 0.40), (4.35, -0.36, 0.80, 0.36)]:
        smb.ellipsoid(sx0, sy0, 0.63, srx, sry, 0.075, 'scorch', seg=10, rings=4)
    era.add('Scorch', smb, loc=(0, 0, Z_F2), instant=False, birth=2.98, dur=0.45, style='grow_xy')
    # ---- flames: roof line (two staggered rows), domes, upper facade ----
    seed = 1
    rf = random.Random(1944)
    roof_fire = [(-5.30, 1.00), (-4.40, 0.86), (-3.50, 1.04), (-2.60, 0.88), (-1.70, 1.00), (-0.80, 0.86),
                 (0.10, 1.02), (1.00, 0.90), (1.90, 1.00), (2.80, 0.86), (3.70, 1.04), (4.60, 0.88),
                 (5.25, 0.96)]
    for i, (x, w) in enumerate(roof_fire):
        tb = 0.16 + 0.05 * (i % 6) + rf.uniform(0.0, 0.08)
        add_flame_tok(era, f'FireRoof_{i:02d}', (x + rf.uniform(-0.14, 0.14), -1.00 + 0.34 * ((i * 7) % 3),
                                             3.26 + 0.26 * (i % 2)),
                  w, 0.74 + 0.26 * (i % 3), tb, t_end=2.40 + 0.14 * (i % 3), seed=seed, cut_len=span, wob=0.32)
        seed += 1
        if i % 2 == 0:
            add_flame_tok(era, f'FireBack_{i:02d}', (x + 0.42 + rf.uniform(-0.2, 0.2), 0.20 + 0.22 * (i % 2),
                                                 3.46 + 0.18 * (i % 2)),
                      w * 0.78, 0.66 + 0.20 * ((i + 1) % 3), tb + 0.14, t_end=2.34 + 0.12 * ((i + 1) % 3),
                      seed=seed, cut_len=span, wob=0.28)
            seed += 1
    for sx, nm in ((-1, 'L'), (1, 'R')):
        dome_flames = [
            ('A', (-0.62, -0.46, 4.30), 0.86, 1.10, 0.42, 2.30, 0.26),
            ('B', (0.58, 0.10, 4.18), 0.78, 0.96, 0.62, 2.26, 0.26),
            ('C', (-0.10, -0.34, 4.72), 0.82, 1.08, 0.86, 2.42, 0.28),
            ('D', (0.20, 0.22, 5.10), 0.58, 0.86, 1.10, 2.46, 0.26),
            ('E', (0.00, -0.06, 5.52), 0.46, 0.70, 1.38, 2.52, 0.24),
        ]
        for tag, (ox, oy, oz), w, h, tb, te, wb in dome_flames:
            add_flame_tok(era, f'FireDome{nm}_{tag}', (sx * (DOME_X + ox), DOME_Y + oy, oz), w, h, tb,
                      t_end=te, seed=seed, cut_len=span, wob=wb)
            seed += 1
    # a few fires along the 3rd-floor cornice (irregular, overlapping the eaves)
    for i, x in enumerate((-4.7, -2.4, 0.0, 2.4, 4.7)):
        add_flame_tok(era, f'Fire3F_{i:02d}', (x + rf.uniform(-0.12, 0.12), SY_F - 0.36, 3.14 + 0.05 * (i % 2)),
                  0.66 + 0.08 * (i % 2), 0.80 + 0.10 * (i % 2), 0.80 + 0.09 * (i % 3),
                  t_end=2.52 + 0.07 * (i % 3), seed=seed, cut_len=span, wob=0.30)
        seed += 1
    # ---- collapse: domes, then the whole third floor ----
    from build_kokujo import topple
    topple(dl, era, 1.95, dur_s=0.58, tilt=-0.16)
    topple(dr, era, 2.18, dur_s=0.58, tilt=0.16)
    topple(f3, era, 2.46, dur_s=0.72, tilt=0.045)
    # ---- burst flames where the roof caved in ----
    burst = [(-5.35, 1.18), (-4.45, 1.32), (-3.55, 1.20), (-2.65, 1.38), (-1.75, 1.26), (-0.85, 1.34),
             (0.05, 1.24), (0.95, 1.38), (1.85, 1.28), (2.75, 1.36), (3.65, 1.22), (4.55, 1.34), (5.35, 1.16)]
    for i, (x, w) in enumerate(burst):
        add_flame_tok(era, f'FireBurst_{i:02d}', (x + rf.uniform(-0.12, 0.12), -0.70 + 0.30 * (i % 3),
                                             2.46 + 0.12 * (i % 2)),
                  w, 1.06 + 0.24 * (i % 3), 2.38 + 0.05 * (i % 5), t_end=4.52 + 0.10 * (i % 3),
                  seed=seed, cut_len=span, wob=0.30)
        seed += 1
    for i, x in enumerate((-4.7, -1.9, 1.9, 4.7)):
        add_flame_tok(era, f'Fire2F_{i:02d}', (x + rf.uniform(-0.12, 0.12), SY_F - 0.44, 2.24 + 0.05 * (i % 2)),
                  0.70 + 0.08 * (i % 2), 0.80 + 0.10 * ((i + 1) % 2), 2.58 + 0.08 * (i % 3),
                  t_end=4.30 + 0.1 * (i % 2), seed=seed, cut_len=span, wob=0.30)
        seed += 1
    # distant town fires on the rooftops
    for i, (x, y, z) in enumerate([(-9.4, 9.5, 1.95), (-4.2, 9.9, 2.20), (2.3, 9.6, 2.45), (6.7, 9.9, 1.78),
                                   (9.7, 9.5, 2.02), (-7.0, 8.8, 1.65), (4.8, 9.2, 1.62)]):
        add_flame_tok(era, f'FireTown_{i}', (x, y, z), 0.88 + 0.10 * (i % 2), 1.00 + 0.12 * (i % 2), 0.7 + 0.20 * i,
                  t_end=5.6, seed=seed, cut_len=span, wob=0.26)
        seed += 1
    # ---- fire glow: flickering orange point lights on the burning facade ----
    rl = random.Random(1946)
    for li, (lx, ly, lz, peak) in enumerate([(-3.1, -2.2, 3.0, 820.0), (3.1, -2.2, 3.0, 820.0),
                                             (0.0, -2.9, 4.4, 600.0)]):
        ld = bpy.data.lights.new(f'WAR_1945__FireGlow_{li}', 'POINT')
        ld.color = (1.0, 0.42, 0.14)
        ld.energy = 0.0
        ld.shadow_soft_size = 1.6
        try:
            ld.use_shadow = False
        except Exception:
            pass
        lo = bpy.data.objects.new(f'WAR_1945__FireGlow_{li}', ld)
        era.col.objects.link(lo)
        lo.parent = era.root
        lo.location = (lx, ly, lz)
        keys = [(fs - 1, 0.0), (fs + 4, 0.0), (fs + 16, peak * 0.55), (fs + 26, peak)]
        f = fs + 30
        while f < fe - 12:
            keys.append((f, peak * rl.uniform(0.55, 1.05)))
            f += rl.randint(3, 6)
        keys.append((fe - 6, peak * 0.6))
        keys.append((fe + 1, 0.0))
        for fr, en in keys:
            ld.energy = en
            ld.keyframe_insert('energy', frame=fr)
        bs.set_fcurve_interp(ld, 'LINEAR')
    # ---- embers / debris ----
    re = random.Random(1945)
    for i in range(34):
        x = re.uniform(-5.4, 5.4)
        tb = re.uniform(1.90, 3.30)
        add_ember(era, f'Ember_{i:02d}', (x, re.uniform(-1.4, 0.4), 2.9 + re.uniform(0, 1.0)), tb,
                  dx=re.uniform(-2.2, 2.2), dy=re.uniform(-1.8, 0.9), apex=re.uniform(1.1, 2.4),
                  z_end=re.uniform(0.3, 2.4), size=re.uniform(0.055, 0.12), flight=re.uniform(0.9, 1.5),
                  seed=4000 + i)
    # ---- small smoke tufts right on the flames (grounds the fire) ----
    rs0 = random.Random(4400)
    k = 0
    t = 0.30
    while t < 4.7:
        x = rs0.choice(roof_fire)[0] + rs0.uniform(-0.3, 0.3)
        zt = (3.25 + rs0.uniform(0.0, 0.35)) if t < 2.5 else (2.45 + rs0.uniform(0.0, 0.3))
        add_puff_soft(era, f'SmokeLow_{k:02d}', ('smoke_soft_dark' if k % 3 else 'smoke_soft_pale'),
                      (x, rs0.uniform(-1.1, 0.2), zt), t, rise=rs0.uniform(0.9, 1.7),
                      drift=(rs0.uniform(0.4, 1.0), rs0.uniform(0.15, 0.4)),
                      s_end=rs0.uniform(0.50, 0.86), life=rs0.uniform(0.8, 1.3), seed=5300 + k, squash=0.82,
                      cut_len=span)
        k += 1
        t += 0.11
    # ---- smoke curtain over the roof as the 2-storey emergency roof rises (hides the pop-in) ----
    rt = random.Random(4700)
    k = 0
    t = 2.62
    while t < 3.62:
        add_puff_soft(era, f'SmokeCover_{k:02d}', ('smoke_soft_dark' if k % 3 else 'smoke_soft_pale'),
                      (rt.uniform(-5.3, 5.3), rt.uniform(-1.0, 0.35), 2.55 + rt.uniform(0.0, 0.35)), t,
                      rise=rt.uniform(0.7, 1.5), drift=(rt.uniform(0.3, 0.9), rt.uniform(0.1, 0.35)),
                      s_end=rt.uniform(0.95, 1.5), life=rt.uniform(0.75, 1.15), seed=5600 + k, squash=0.8,
                      cut_len=span)
        k += 1
        t += 0.065
    # ---- dense smoke column from the burning roof; after the collapse, from the burst seats ----
    rs = random.Random(4500)
    k = 0
    t = 0.06
    while t < span - 0.14:
        if t < 2.45:
            x = rs.choice(roof_fire)[0] + rs.uniform(-0.4, 0.4)
            y = rs.uniform(-1.15, 0.55)
            zbase = 3.32 + rs.uniform(0.0, 0.5)
            rise, drift, lf = rs.uniform(2.4, 3.8), (rs.uniform(0.7, 1.9), rs.uniform(0.3, 0.9)), rs.uniform(1.5, 2.3)
            s_end = rs.uniform(1.05, 1.75)
            mat = 'smoke_soft_dark' if k % 4 else 'smoke_soft_pale'
        else:
            x = rs.choice(burst)[0] + rs.uniform(-0.4, 0.4)
            y = rs.uniform(-1.2, 0.5)
            zbase = 2.42 + rs.uniform(0.0, 0.45)
            rise, drift, lf = rs.uniform(1.8, 3.0), (rs.uniform(0.5, 1.6), rs.uniform(0.1, 0.55)), rs.uniform(1.6, 2.4)
            s_end = rs.uniform(0.95, 1.66)
            mat = 'smoke_soft_dark' if k % 3 else 'smoke_soft_pale'
        add_puff_soft(era, f'Smoke_{k:03d}', mat, (x, y, zbase), t, rise=rise, drift=drift,
                      s_end=s_end, life=lf, seed=5000 + k, squash=0.82, cut_len=span)
        k += 1
        t += 0.085
    # a few embers near the end still glowing on the ruined roof
    for i, (x, w) in enumerate([(-3.4, 0.70), (-1.0, 0.56), (0.8, 0.62), (2.8, 0.68), (4.7, 0.60)]):
        add_flame_tok(era, f'FireLow_{i}', (x, -0.9, 2.62), w, 0.46, 3.9 + 0.1 * i, t_end=5.3 + 0.1 * i,
                  seed=seed + 10 + i, cut_len=span, wob=0.26)
    era.finalize()
    return era


# ----------------------------------------------------------------------------
# Cut 4: 1964 Tokaido Shinkansen opens
# ----------------------------------------------------------------------------
def build_shin_1964():
    fs, fe = TOKYO_CUTS['SHIN_1964'][:2]
    span = (fe - fs) / FPS
    era = bs.Era('SHIN_1964', '04_1964_Shinkansen', [(fs, fe)], cut_start_for_pops=fs)
    _add_ground(era)
    _add_station_2f(era)
    _add_viaduct(era, instant=False, birth=0.05)
    _add_midrise_1964(era)
    add_trees(era)
    bt.add_people(era, random.Random(81), _plaza_spots(random.Random(77), 16), prefix='Person',
                  z=G_TOP + 0.002, birth0=0.3)
    # 0-series shinkansen: left -> right on the viaduct
    smb, _L = make_shinkansen_mb(n_cars=4)
    xA = -13.2
    ob = era.add('Shinkansen', smb, loc=(xA, VIA_CY, VIA_TOP + 0.036), instant=True)
    _key_train(era, ob, fs, fe, xA, 3.05)
    # an old commuter EMU on the near yard track (cream + green)
    cmb, _Lc = bs.make_commuter_train(stripe='train_yamanote', body='train_cream', roof='train_roof',
                                      door='train_green', n_cars=3, car_len=0.88, width=0.30,
                                      height=0.40, era='showa')
    ob2 = era.add('Commuter', cmb, loc=(10.8, TRACK_Y[1], RAIL_Z), rot_z=math.pi / 2, instant=True)
    _key_train(era, ob2, fs, fe, 10.8, -2.2)
    _add_cars(era, fs, fe, (-6.0, 3.5, 9.0), (7.5, -3.0))
    era.finalize()
    return era


# ----------------------------------------------------------------------------
# Cut 5: 2007-2012 restoration
# ----------------------------------------------------------------------------
def build_restore():
    fs, fe = TOKYO_CUTS['RESTORE'][:2]
    era = bs.Era('RESTORE', '05_2012_Restoration', [(fs, fe)], cut_start_for_pops=fs)
    from build_kokujo import demolish
    _add_ground(era)
    _add_viaduct(era, instant=True)
    roof2 = _add_station_2f(era)
    f3 = era.add_instance('Floor3', _shared_mesh('station_floor3', make_station_floor3_mb),
                          loc=(0, 0, Z_F2), instant=False, birth=2.34, dur=0.88, style='grow_z')
    dme = _shared_mesh('station_dome', make_dome_mb)
    dl = era.add_instance('DomeL', dme, loc=(-DOME_X, DOME_Y, Z_F2), instant=False, birth=2.74, dur=0.80,
                          style='grow_z')
    dr = era.add_instance('DomeR', dme, loc=(DOME_X, DOME_Y, Z_F2), instant=False, birth=2.95, dur=0.80,
                          style='grow_z')
    scaff = era.add('Scaffold', make_scaffold_mb(), instant=True)
    demolish(scaff, era, 2.28, dur_s=0.44)
    demolish(roof2, era, 2.28, dur_s=0.44)
    add_present_towers(era, instant=True)
    add_trees(era)
    bt.add_people(era, random.Random(82), _plaza_spots(random.Random(77), 16), prefix='Person',
                  z=G_TOP + 0.002, birth0=0.35)
    _add_present_trains(era, fs, fe, x_shink=-8.0, x_comm=9.5)
    _add_cars(era, fs, fe, (3.0, -9.0), (7.0, -4.0))
    era.finalize()
    return era


# ----------------------------------------------------------------------------
# Camera poses: (t, az_deg, el_deg, dist, tx, ty, tz, fx, fy, fz, fstop)
# Portrait frame: lens 52mm, sensor 36 vertical -> visible height ~0.69*D, width ~0.39*D.
# Loop: cut6 end pose == cut1 start pose.
# ----------------------------------------------------------------------------
CUT_POSES_TOKYOEKI = {
    # cut1 (hook): opens tight on the south dome, drifts, then pulls back to the 1914 view
    'cut1': ((1, 156), [
        (0.00, 10.0, 14.0, 15.5, 4.75, -0.62, 3.95, 4.85, -0.80, 4.00, 0.48),
        (0.28, 7.0, 17.0, 18.0, 4.55, -0.65, 3.80, 4.70, -0.90, 3.85, 0.48),
        (0.55, 10.0, 21.5, 25.5, 2.6, -0.3, 3.4, 2.8, -1.3, 3.4, 0.52),
        (0.80, 6.0, 25.0, 32.0, 0.9, 0.1, 3.0, 1.0, -1.5, 3.1, 0.55),
        (1.00, 2.0, 27.0, 36.5, 0.0, 0.4, 2.8, 0.0, -1.7, 3.0, 0.58),
    ], 'smooth'),
    # cut2: 1914 daylight — sweep left over the low Meiji town, then across to the dome with steam
    'cut2': ((157, 396), [
        (0.00, 2.0, 27.0, 36.5, 0.0, 0.4, 2.8, 0.0, -1.7, 3.0, 0.58),
        (0.36, -13.0, 22.0, 32.0, -1.0, 1.1, 3.0, -0.8, -1.1, 3.1, 0.52),
        (0.70, 7.0, 25.0, 34.0, 0.2, 0.8, 3.0, 0.2, -1.3, 3.1, 0.54),
        (1.00, 22.0, 29.0, 38.0, 1.0, 0.2, 3.0, 1.0, -1.4, 3.2, 0.56),
    ], 'smooth'),
    # cut3: 1945 — hold while the roof burns, drift to a wider, higher look
    'cut3': ((397, 606), [
        (0.00, 22.0, 29.0, 38.0, 1.0, 0.2, 3.0, 1.0, -1.4, 3.2, 0.58),
        (0.55, 13.0, 31.5, 39.0, 0.4, 0.3, 2.8, 0.4, -1.5, 3.0, 0.60),
        (1.00, 5.0, 34.0, 42.5, 0.0, 0.5, 2.6, 0.0, -1.6, 2.8, 0.64),
    ], 'smooth'),
    # cut4: 1964 — from the left flank (viaduct visible) sweeping to the front
    'cut4': ((607, 816), [
        (0.00, -21.0, 34.0, 41.0, -0.2, 1.0, 2.6, -0.4, -0.8, 2.8, 0.62),
        (0.50, -10.0, 35.0, 41.0, 0.0, 1.3, 2.8, 0.0, -0.6, 3.0, 0.64),
        (1.00, 2.0, 35.0, 43.0, 0.2, 1.7, 2.9, 0.0, -0.4, 3.2, 0.66),
    ], 'smooth'),
    # cut5: 2012 — the scaffolding comes off; push in on the restored facade
    'cut5': ((817, 1044), [
        (0.00, 2.0, 34.0, 42.5, 0.2, 1.0, 2.8, 0.2, -1.4, 3.0, 0.64),
        (0.35, 7.0, 32.0, 40.5, 0.4, 0.7, 2.9, 0.4, -1.6, 3.1, 0.60),
        (0.70, 15.0, 30.0, 39.2, 0.8, 0.4, 3.1, 0.8, -1.4, 3.3, 0.58),
        (1.00, 20.0, 29.0, 37.8, 0.9, 0.2, 3.3, 1.0, -1.2, 3.4, 0.57),
    ], 'smooth'),
    # cut6: wide farewell, then push in on the south dome to loop into cut1's opening pose
    'cut6': ((1045, 1200), [
        (0.00, 20.0, 29.0, 37.8, 0.9, 0.2, 3.3, 1.0, -1.2, 3.4, 0.57),
        (0.38, 17.0, 31.0, 38.0, 0.6, 0.6, 3.0, 0.6, -1.4, 3.2, 0.60),
        (0.70, 13.0, 22.0, 27.0, 2.8, -0.2, 3.5, 3.0, -1.2, 3.5, 0.54),
        (1.00, 10.0, 14.0, 15.5, 4.75, -0.62, 3.95, 4.85, -0.80, 4.00, 0.48),
    ], 'smooth'),
}

ERA_GRADE = {
    # present (dusk, cut1 + cut6 + loop)
    1:    dict(sun_e=5.4, sun_c=(1.0, 0.80, 0.58), bg=(0.062, 0.078, 0.104, 1.0), bg_s=0.78),
    156:  dict(sun_e=5.4, sun_c=(1.0, 0.80, 0.58), bg=(0.062, 0.078, 0.104, 1.0), bg_s=0.78),
    # 1914: bright warm daylight (stays constant across the whole cut)
    157:  dict(sun_e=8.6, sun_c=(1.0, 0.90, 0.74), bg=(0.500, 0.610, 0.760, 1.0), bg_s=1.30),
    396:  dict(sun_e=8.6, sun_c=(1.0, 0.90, 0.74), bg=(0.500, 0.610, 0.760, 1.0), bg_s=1.30),
    # 1945: dim desaturated night — only the fire glow reads
    397:  dict(sun_e=1.9, sun_c=(1.0, 0.64, 0.50), bg=(0.018, 0.012, 0.010, 1.0), bg_s=0.40),
    606:  dict(sun_e=1.9, sun_c=(1.0, 0.64, 0.50), bg=(0.018, 0.012, 0.010, 1.0), bg_s=0.40),
    607:  dict(sun_e=5.0, sun_c=(0.98, 0.86, 0.66), bg=(0.034, 0.038, 0.044, 1.0), bg_s=0.58),
    817:  dict(sun_e=4.8, sun_c=(1.0, 0.80, 0.58), bg=(0.036, 0.042, 0.054, 1.0), bg_s=0.56),
    1045: dict(sun_e=5.4, sun_c=(1.0, 0.80, 0.58), bg=(0.062, 0.078, 0.104, 1.0), bg_s=0.78),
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


def build_all_tokyoeki(res=(1080, 1920), samples=12):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bs.SCENE = bpy.context.scene
    bs.SCENE.name = 'Tokyoeki_Shorts'
    random.seed(1914)
    bs.init_materials()
    bt.add_materials()
    add_materials()
    bs.setup_render_settings(res[0], res[1], samples)
    bs.setup_world_and_lights()
    setup_era_grading()
    build_shared_tokyoeki()
    eras = [build_prologue(), build_open_1914(), build_war_1945(),
            build_shin_1964(), build_restore(), build_present_final()]
    bs.CUT_POSES = CUT_POSES_TOKYOEKI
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
    print('[TOKYOEKI] BUILD STATS', stats)
    if '--save-blend' in sys.argv:
        out = os.path.join(bs.ROOT_DIR, 'output', 'tokyoeki_diorama.blend')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=out)
        print('[TOKYOEKI] saved', out)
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
            print(f'[TOKYOEKI] rendered {i + 1}/{len(frames)} frames, {el:.0f}s elapsed', flush=True)
    print(f'[TOKYOEKI] DONE {len(frames)} frames in {time.time() - t0:.0f}s -> {outdir}')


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
        print(f'[TOKYOEKI] still {f} -> {scene.render.filepath}', flush=True)


def parse_args():
    import argparse
    ap = argparse.ArgumentParser(description='Build / render the Tokyo Station diorama in Blender 4.5.')
    ap.add_argument('--mode', choices=['build', 'info', 'stills', 'render'], default='build')
    ap.add_argument('--res', default='1080x1920')
    ap.add_argument('--samples', type=int, default=None)
    ap.add_argument('--frames', default='80,280,500,700,930,1150')
    ap.add_argument('--start', type=int, default=1)
    ap.add_argument('--end', type=int, default=1200)
    ap.add_argument('--step', type=int, default=1)
    ap.add_argument('--outdir', default=os.path.join(bs.ROOT_DIR, 'output', 'frames_tokyoeki'))
    ap.add_argument('--prefix', default='frame_')
    ap.add_argument('--blend', default=os.path.join(bs.ROOT_DIR, 'output', 'tokyoeki_diorama.blend'))
    ap.add_argument('--overwrite', action='store_true')
    ap.add_argument('--save-blend', action='store_true')
    return ap.parse_args(sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else ap.parse_args([])


def main():
    args = parse_args()
    if args.mode == 'info':
        print('[TOKYOEKI] script loaded; run with --mode build/stills/render')
        return
    samples = args.samples
    if samples is None:
        samples = 12 if args.mode == 'render' else 4
    eras, cam, stats = build_all_tokyoeki(res=tuple(int(v) for v in args.res.split('x')), samples=samples)
    if args.mode == 'stills':
        render_stills(args)
    elif args.mode == 'render':
        render_frames(args)


if __name__ == '__main__':
    main()
