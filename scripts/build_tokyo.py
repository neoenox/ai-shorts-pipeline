# -*- coding: utf-8 -*-
"""
build_tokyo.py -- Tokyo Bay reclamation diorama for the 40 s Shorts.

Reuses the Shinjuku pipeline (scripts/build_shorts.py) for materials, mesh
helpers, the Era/pop-in system, camera and render plumbing, but replaces the
city content with a stylised Tokyo Bay shoreline that advances southward
over six eras:

  'PROLOGUE' (1-156)    present-day waterfront (hook + loop end state)
  'Edo1590' (157-396)   1590 Ieyasu enters Edo; Hibiya inlet still open sea
  'Edo1655' (397-606)   1655 Nagare-jima / Eitaura refuse site; garbage boats
  'EdoLate' (607-786)   shinden fields push the east coast south
  'Showa'   (787-1026)  bakumatsu batteries + Meiji/Showa industry
  'PRESENT' (1027-1200) modern bay: towers, Odaiba, Rainbow Bridge

Geography is deliberately stylised (not a measured chart): x runs west->east
along the shore, the sea lies toward -y, and each era owns a coastline
function coast_y(x). The shared stage carries one deep-water plane; each era
adds its own landmass, shallows, foam line and props.

Usage (same as build_shorts.py):
  blender -b --factory-startup -P scripts/build_tokyo.py -- --mode stills --frames 80,300,500,700,900,1150 --res 540x960
  blender -b --factory-startup -P scripts/build_tokyo.py -- --mode render --res 1080x1920 --outdir output/frames_tokyo --samples 12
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

# New cut boundaries (seconds -> frames @30fps), same slots as the other films
TOKYO_CUTS = {
    'Edo1590': (157, 396, 5.2, 13.2),
    'Edo1655': (397, 606, 13.2, 20.2),
    'EdoLate': (607, 786, 20.2, 26.2),
    'Showa':   (787, 1026, 26.2, 34.2),
    'PRESENT': (1027, 1200, 34.2, 40.0),
}
CUT1 = (1, 156)

X0, X1 = -26.0, 26.0          # shoreline span (west -> east)
YN = 18.0                     # north (inland) edge of every landmass
ZT, ZB = 0.02, -0.85          # land top / cliff bottom
NCOAST = 36                   # coastline samples


# ----------------------------------------------------------------------------
# Extra materials (Tokyo-specific)
# ----------------------------------------------------------------------------
def add_materials():
    extra = {
        # sea
        'water_deep':     ('#39555f', 0.16, 0.28, None, 0, 0.0, 1.0, 0.0),
        'water_shallow':  ('#5d8284', 0.20, 0.22, None, 0, 0.0, 1.0, 0.0),
        'foam':           ('#e2ebe6', 0.90, 0.0, None, 0, 0.10, 6.0, 0.04),
        # edo / fields
        'field_paddy':    ('#86a860', 0.95, 0.0, None, 0, 0.30, 5.0, 0.08),
        'field_wet':      ('#6d8f5e', 0.95, 0.0, None, 0, 0.30, 5.0, 0.08),
        'hill':           ('#7c8a58', 0.95, 0.0, None, 0, 0.32, 7.0, 0.10),
        # castle
        'keep_wall':      ('#e2d7ba', 0.86, 0.0, None, 0, 0.20, 6.0, 0.06),
        'keep_roof':      ('#3a4854', 0.78, 0.05, None, 0, 0.24, 10.0, 0.08),
        'castle_stone':   ('#9a938a', 0.90, 0.0, None, 0, 0.24, 8.0, 0.08),
        # boats / port
        'boat_hull':      ('#4c3b2e', 0.82, 0.0, None, 0, 0.26, 9.0, 0.08),
        'boat_deck':      ('#8a6c4e', 0.85, 0.0, None, 0, 0.26, 9.0, 0.08),
        'sail':           ('#e8e2d2', 0.90, 0.0, None, 0, 0.22, 6.0, 0.05),
        'crane_yellow':   ('#d9a83f', 0.58, 0.18, None, 0, 0.12, 8.0, 0.03),
        'crane_dark':     ('#3f4446', 0.55, 0.25, None, 0, 0.12, 8.0, 0.03),
        'factory_wall':   ('#7d8a90', 0.85, 0.05, None, 0, 0.22, 6.0, 0.06),
        'stack_brick':    ('#8a5a48', 0.88, 0.0, None, 0, 0.28, 12.0, 0.10),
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
# Coastline machinery
# ----------------------------------------------------------------------------
def coast_fn(points):
    """Smooth (cosine) interpolation through (x, coast_y) control points."""
    pts = sorted(points)

    def f(x):
        if x <= pts[0][0]:
            return pts[0][1]
        if x >= pts[-1][0]:
            return pts[-1][1]
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            if x0 <= x <= x1:
                t = (x - x0) / (x1 - x0)
                s = 0.5 - 0.5 * math.cos(math.pi * t)
                return y0 + (y1 - y0) * s
        return pts[-1][1]
    return f


# Era coastlines: larger y = coastline further north = less reclaimed land.
COAST_PRESENT = coast_fn([(-26, 3.0), (-18, 1.8), (-10, 0.8), (-2, -0.2),
                          (4, -0.6), (10, 0.2), (16, 1.2), (22, 2.2), (26, 3.0)])
COAST_EDO = coast_fn([(-26, 10.0), (-18, 10.6), (-10, 11.2), (-4, 13.2),
                      (2, 10.4), (8, 9.0), (14, 8.0), (20, 7.4), (26, 8.4)])
COAST_LATE = coast_fn([(-26, 10.0), (-16, 10.2), (-8, 11.0), (-2, 10.2),
                       (4, 7.0), (10, 4.0), (16, 2.6), (22, 2.0), (26, 3.0)])
COAST_SHOWA = coast_fn([(-26, 6.0), (-16, 5.6), (-8, 5.0), (-2, 4.0),
                        (4, 3.0), (10, 2.0), (16, 1.6), (22, 1.2), (26, 2.0)])


def coast_samples(coast, n=NCOAST):
    return [(X0 + (X1 - X0) * i / n, coast(X0 + (X1 - X0) * i / n)) for i in range(n + 1)]


def landmass_mb(coast, top='earth_top', side='earth_mid'):
    """Extruded land strip: top at ZT, cliff face down to ZB, sea at -y."""
    mb = MB()
    pts = coast_samples(coast)
    for i in range(NCOAST):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        mb.quad([(x0, y0, ZT), (x1, y1, ZT), (x1, YN, ZT), (x0, YN, ZT)], top)
    for i in range(NCOAST):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        mb.quad([(x0, y0, ZT), (x1, y1, ZT), (x1, y1, ZB), (x0, y0, ZB)], side)
    x0, y0 = pts[0]
    x1, y1 = pts[-1]
    mb.quad([(x0, y0, ZT), (x0, YN, ZT), (x0, YN, ZB), (x0, y0, ZB)], side)
    mb.quad([(x1, y1, ZB), (x1, y1, ZT), (x1, YN, ZT), (x1, YN, ZB)], side)
    return mb


def shallows_mb(coast, width=2.6, z=-0.545):
    """Lighter water band just off the coast."""
    mb = MB()
    pts = coast_samples(coast)
    for i in range(NCOAST):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        mb.quad([(x0, y0, z), (x1, y1, z), (x1, y1 - width, z), (x0, y0 - width, z)],
                'water_shallow')
    return mb


def foam_mb(coast, width=0.5, z=-0.528):
    """Thin foam line hugging the waterline."""
    mb = MB()
    pts = coast_samples(coast)
    for i in range(NCOAST):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        mb.quad([(x0, y0 + 0.10, z), (x1, y1 + 0.10, z),
                 (x1, y1 - width, z), (x0, y0 - width, z)], 'foam')
    return mb


def coast_road_mb(coast, offset=1.0, width=0.9, mat='road_dirt', z=0.026, step=3.4):
    """Segmented road/ promenade following the coastline."""
    mb = MB()
    x = X0 + step * 0.5
    while x < X1 - step * 0.3:
        eps = 0.4
        y = coast(x) + offset
        slope = (coast(x + eps) - coast(x - eps)) / (2 * eps)
        ang = math.atan(slope)
        mb.obox(x, y, z, step * 1.18, width, 0.03, mat, rot=ang)
        x += step
    return mb


def add_coast(era, coast, top='earth_top', side='earth_mid', instant=True, name='Land'):
    era.add(name, landmass_mb(coast, top, side), instant=instant)
    era.add(name + '_Shallows', shallows_mb(coast), instant=instant)
    era.add(name + '_Foam', foam_mb(coast), instant=instant)


# ----------------------------------------------------------------------------
# Morphing coastline: one shared land/shallows/foam mesh set whose coast-edge
# vertices are re-positioned every frame from coast_at(x, frame). The coastline
# matches each era's shape exactly at every cut start, then visibly advances
# seaward during the second half of cuts 3-5 (reclamation in progress).
# ----------------------------------------------------------------------------
COAST_KEYS = [
    (1,    COAST_PRESENT),
    (156,  COAST_PRESENT),
    (157,  COAST_EDO),
    (430,  COAST_EDO),
    (607,  COAST_LATE),
    (640,  COAST_LATE),
    (787,  COAST_SHOWA),
    (850,  COAST_SHOWA),
    (1027, COAST_PRESENT),
    (1200, COAST_PRESENT),
]
MORPH_XS = [X0 + (X1 - X0) * i / NCOAST for i in range(NCOAST + 1)]
MORPH_MESHES = []          # (mesh, base_co_flat, dyn) dyn = [(vert_index, sample_i, y_offset)]


def coast_at(x, f):
    """Coastline y at world x and frame f: piecewise hold + smooth morphs."""
    f = max(1.0, min(1200.0, float(f)))
    for i in range(len(COAST_KEYS) - 1):
        f0, fn0 = COAST_KEYS[i]
        f1, fn1 = COAST_KEYS[i + 1]
        if f0 <= f < f1 or (i == len(COAST_KEYS) - 2 and f <= f1):
            if fn0 is fn1:
                return fn0(x)
            t = (f - f0) / (f1 - f0)
            s = t * t * (3.0 - 2.0 * t)
            return fn0(x) * (1.0 - s) + fn1(x) * s
    return COAST_KEYS[-1][1](x)


def _morph_mesh(name, verts, faces, mats, mi, dyn):
    me = bpy.data.meshes.new(name + '_mesh')
    me.from_pydata(verts, [], faces)
    for mname in mats:
        me.materials.append(MATS[mname])
    me.polygons.foreach_set('material_index', mi)
    me.update()
    base = []
    for v in verts:
        base.extend(v)
    MORPH_MESHES.append((me, base, dyn))
    return me


def build_morph_coast():
    """Builds the shared morphing coastline meshes in the 00_SHARED collection."""
    col = bs.get_collection('00_SHARED')
    n = NCOAST + 1
    yc = [COAST_EDO(x) for x in MORPH_XS]   # placeholder; handler fixes per frame

    # --- landmass: top strip + cliff face + end caps (mirrors landmass_mb) ---
    verts = ([(x, yc[i], ZT) for i, x in enumerate(MORPH_XS)] +
             [(x, YN, ZT) for x in MORPH_XS] +
             [(x, yc[i], ZB) for i, x in enumerate(MORPH_XS)] +
             [(x, YN, ZB) for x in MORPH_XS])
    faces, mi = [], []
    for i in range(NCOAST):
        faces.append((i, i + 1, NCOAST + 1 + i + 1, NCOAST + 1 + i))
        mi.append(0)
    for i in range(NCOAST):
        faces.append((i, i + 1, 2 * n + i + 1, 2 * n + i))
        mi.append(1)
    faces.append((0, n, 3 * n - 1, 2 * n))
    mi.append(1)
    faces.append((3 * n - 1, n - 1, 2 * n - 1, 4 * n - 1))
    mi.append(1)
    dyn = [(i, i, 0.0) for i in range(n)] + [(2 * n + i, i, 0.0) for i in range(n)]
    me = _morph_mesh('TOKYO__Coast_Land', verts, faces, ['earth_top', 'earth_mid'], mi, dyn)
    ob = bpy.data.objects.new('TOKYO__Coast_Land', me)
    col.objects.link(ob)

    # --- shallows band (width 2.6 at z=-0.545) ---
    z = -0.545
    verts = ([(x, yc[i], z) for i, x in enumerate(MORPH_XS)] +
             [(x, yc[i] - 2.6, z) for i, x in enumerate(MORPH_XS)])
    faces = [(i, i + 1, n + i + 1, n + i) for i in range(NCOAST)]
    dyn = [(i, i, 0.0) for i in range(n)] + [(n + i, i, -2.6) for i in range(n)]
    me = _morph_mesh('TOKYO__Coast_Shallows', verts, faces, ['water_shallow'], [0] * NCOAST, dyn)
    ob = bpy.data.objects.new('TOKYO__Coast_Shallows', me)
    col.objects.link(ob)

    # --- foam line (width 0.5 at z=-0.528, near row pushed +0.10 inland) ---
    z = -0.528
    verts = ([(x, yc[i] + 0.10, z) for i, x in enumerate(MORPH_XS)] +
             [(x, yc[i] - 0.5, z) for i, x in enumerate(MORPH_XS)])
    faces = [(i, i + 1, n + i + 1, n + i) for i in range(NCOAST)]
    dyn = [(i, i, 0.10) for i in range(n)] + [(n + i, i, -0.5) for i in range(n)]
    me = _morph_mesh('TOKYO__Coast_Foam', verts, faces, ['foam'], [0] * NCOAST, dyn)
    ob = bpy.data.objects.new('TOKYO__Coast_Foam', me)
    col.objects.link(ob)


def _update_morph_coast(scene, depsgraph=None):
    f = scene.frame_current
    yc = [coast_at(x, f) for x in MORPH_XS]
    for me, base, dyn in MORPH_MESHES:
        co = list(base)
        for vi, i, off in dyn:
            co[vi * 3 + 1] = yc[i] + off
        me.vertices.foreach_set('co', co)
        me.update()


def _coast_handler_registered():
    return any(getattr(h, '__name__', '') == '_update_morph_coast'
               for h in bpy.app.handlers.frame_change_post)


def urban_cap_mb(coast, z=ZT + 0.004):
    """Thin urban-paved skin over the present-day landmass top."""
    mb = MB()
    pts = coast_samples(coast)
    for i in range(NCOAST):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        mb.quad([(x0, y0, z), (x1, y1, z), (x1, YN, z), (x0, YN, z)], 'ground_urban')
    return mb


# ----------------------------------------------------------------------------
# Shared prop factories
# ----------------------------------------------------------------------------
def make_person_mb(coat='coat_blue', scale=1.0):
    mb = MB()
    mb.cyl_z(0, 0, 0.015, 0.052 * scale, 0.24 * scale, coat, seg=7)
    mb.ellipsoid(0, 0, 0.335 * scale, 0.047 * scale, 0.047 * scale, 0.055 * scale, 'skin', seg=7, rings=4)
    mb.ellipsoid(0, 0, 0.385 * scale, 0.042 * scale, 0.042 * scale, 0.035 * scale, 'hair', seg=7, rings=4)
    return mb


def add_people(era, rng, spots, prefix='Person', z=0.05, birth0=0.3):
    coats = ['coat_red', 'coat_blue', 'coat_gray', 'coat_brown', 'coat_green',
             'coat_black', 'coat_blue', 'coat_gray']
    meshes = {}
    for i, (x, y) in enumerate(spots):
        coat = coats[i % len(coats)]
        if coat not in meshes:
            meshes[coat] = bs.mb_to_mesh(make_person_mb(coat), f'{era.key}__VAR_person_{coat}')
        sc = rng.uniform(0.85, 1.1)
        era.add_instance(f'{prefix}_{i:02d}', meshes[coat], loc=(x, y, z),
                         rot_z=rng.uniform(0, 6.28), scale=(sc, sc, sc),
                         instant=False, birth=birth0 + rng.uniform(0, 0.5), dur=0.45,
                         style='uniform')


def make_boat_mb(kind='fish'):
    """Small wooden boat. kind: fish / barge(garbage) / ferry."""
    mb = MB()
    if kind == 'barge':
        mb.box(-1.5, 1.5, -0.5, 0.5, -0.05, 0.12, 'boat_deck')
        mb.box(-1.6, 1.6, -0.56, 0.56, -0.22, -0.05, 'boat_hull')
        # refuse heap
        mb.ellipsoid(0.1, 0.0, 0.34, 1.05, 0.34, 0.24, 'earth_mid', seg=8, rings=4)
        mb.ellipsoid(-0.7, 0.1, 0.26, 0.5, 0.26, 0.16, 'stone_gray', seg=7, rings=3)
        return mb
    if kind == 'ferry':
        mb.box(-1.7, 1.7, -0.55, 0.55, -0.18, 0.16, 'boat_hull')
        mb.box(-1.5, 1.5, -0.45, 0.45, 0.16, 0.30, 'boat_deck')
        mb.box(-0.7, 0.2, -0.25, 0.1, 0.30, 0.95, 'sign_white')
        mb.box(-0.62, 0.12, -0.20, 0.05, 0.95, 1.25, 'window_blue')
        mb.cyl_z(0.9, 0.1, 0.30, 0.05, 0.7, 'crane_dark', seg=6)
        return mb
    # fishing boat
    mb.box(-1.0, 1.0, -0.30, 0.30, -0.14, 0.10, 'boat_hull')
    mb.box(-0.85, 0.85, -0.22, 0.22, 0.10, 0.20, 'boat_deck')
    mb.box(-0.35, 0.05, -0.18, 0.05, 0.20, 0.62, 'timber_mid')
    mb.quad([(-0.85, -0.26, 0.55), (0.45, -0.26, 0.55), (0.45, -0.26, 0.18),
             (-0.85, -0.26, 0.18)], 'sail')
    return mb


def make_battery_mb(seed=0):
    """Odaiba-style sea battery: low island + parapet + cannon."""
    rng = random.Random(seed)
    mb = MB()
    mb.cyl_z(0, 0, -0.75, 0.85, 0.78, 'stone_gray', seg=12, r_top=0.78)
    mb.loft_ellipse(0, 0, -0.02, 0.03, 0.80, 0.80, 0.78, 0.78, 'concrete', seg=12)
    mb.ring(0, 0, 0.03, 0.72, 0.80, 'castle_stone', seg=16, thick=0.10)
    # two cannons aimed seaward (-y local)
    for sx in (-0.28, 0.28):
        mb.box(sx - 0.09, sx + 0.09, 0.28, 0.62, 0.03, 0.16, 'timber_dark')
        mb.cyl_y(sx, 0.42, 0.22, 0.055, 0.85, 'crane_dark', seg=8)
        mb.cyl_y(sx, 0.90, 0.22, 0.085, 0.10, 'crane_dark', seg=8)
    return mb


def make_crane_mb(h=3.4, jib=3.0):
    """Port crane silhouette: A-frame tower + horizontal jib + hanging cable."""
    mb = MB()
    # tower
    mb.box(-0.16, 0.16, -0.16, 0.16, 0.02, h, 'crane_yellow')
    mb.box(-0.24, 0.24, -0.24, 0.24, h - 0.28, h - 0.05, 'crane_dark')
    # jib (sea side, -y) and counter-jib (+y)
    mb.box(-0.07, 0.07, -jib, 0.30, h + 0.10, h + 0.24, 'crane_yellow')
    mb.box(-0.07, 0.07, 0.30, jib * 0.45, h + 0.10, h + 0.24, 'crane_yellow')
    mb.box(-0.20, 0.20, jib * 0.30, jib * 0.34, h + 0.02, h + 0.42, 'crane_dark')
    # cable + hook block near jib tip
    mb.slanted((0, -jib + 0.15, h + 0.16), (0, -jib + 0.15, h - 0.9), 0.05, 0.05, 'crane_dark')
    mb.box(-0.10, 0.10, -jib + 0.05, -jib + 0.25, h - 1.05, h - 0.85, 'crane_dark')
    # base
    mb.box(-0.45, 0.45, -0.45, 0.45, 0.02, 0.12, 'concrete_dark')
    return mb


def make_ferris_mb(r=1.45, seg=22):
    """Ferris wheel in the XZ plane, axis along Y (faces the sea)."""
    mb = MB()
    cz = r + 0.45
    # rim segments + cabins
    for k in range(seg):
        a = 2 * math.pi * k / seg
        x, z = r * math.cos(a), cz + r * math.sin(a)
        mb.box(x - 0.035, x + 0.035, -0.03, 0.03, z - 0.035, z + 0.035, 'steel_light')
    for k in range(0, seg, 4):
        a = 2 * math.pi * k / seg
        x, z = r * math.cos(a), cz + r * math.sin(a)
        mat = ['sign_red', 'sign_teal', 'crane_yellow', 'sign_white'][k // 4 % 4]
        mb.box(x - 0.10, x + 0.10, -0.12, 0.12, z - 0.10, z + 0.10, mat)
    # spokes
    for k in range(0, seg, 2):
        a = 2 * math.pi * k / seg
        mb.slanted((0, 0, cz), (r * math.cos(a), 0, cz + r * math.sin(a)), 0.045, 0.045, 'steel_dark')
    # hub + A-frame legs
    mb.cyl_y(0, 0, cz, 0.10, 0.55, 'steel_dark', seg=8)
    mb.slanted((-1.15, 0, 0.05), (0, 0, cz * 0.55), 0.10, 0.10, 'steel_dark')
    mb.slanted((1.15, 0, 0.05), (0, 0, cz * 0.55), 0.10, 0.10, 'steel_dark')
    mb.box(-1.3, 1.3, -0.5, 0.5, 0.02, 0.10, 'concrete_dark')
    return mb


def make_rainbow_bridge_mb(ax, ay, bx, by, deck_z=0.42, tower_h=3.3):
    """Suspension-bridge silhouette from (ax,ay) coast to (bx,by) island edge."""
    mb = MB()
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy)
    ang = math.atan2(dy, dx)
    ux, uy = dx / L, dy / L
    px, py = -uy, ux                      # perpendicular (deck width dir)

    def P(t, z=deck_z):
        return (ax + dx * t, ay + dy * t, z)

    # deck: three obox segments
    for (t0, t1) in ((0.0, 0.38), (0.38, 0.62), (0.62, 1.0)):
        mx, my = (P(t0)[0] + P(t1)[0]) / 2, (P(t0)[1] + P(t1)[1]) / 2
        seg = L * (t1 - t0) * 1.06
        mb.obox(mx, my, deck_z - 0.10, seg, 0.55, 0.14, 'steel_light', rot=ang)
    # towers at t=0.38 / 0.62
    for t in (0.38, 0.62):
        tx, ty = ax + dx * t, ay + dy * t
        for s in (-0.42, 0.42):
            mb.box(tx + px * s - 0.07, tx + px * s + 0.07,
                   ty + py * s - 0.07, ty + py * s + 0.07,
                   deck_z - 0.05, deck_z + tower_h, 'bridge_white' if 'bridge_white' in MATS else 'steel_light')
        for zz in (deck_z + tower_h * 0.45, deck_z + tower_h * 0.8):
            mb.obox(tx, ty, zz, 0.16, 1.05, 0.14, 'steel_light', rot=ang)
        mb.obox(tx, ty, deck_z + tower_h - 0.05, 0.18, 1.15, 0.16, 'crane_yellow', rot=ang)
    # main cables: tower tops -> deck ends / centre low point
    for t in (0.38, 0.62):
        tx, ty = ax + dx * t, ay + dy * t
        zt = deck_z + tower_h + 0.05
        for (te, sgn) in ((0.02, -1), (1.0 if t < 0.5 else 0.0, 1)):
            ex, ey = P(te)[0], P(te)[1]
            mb.slanted((tx, ty, zt), (ex, ey, deck_z + 0.05), 0.045, 0.045, 'steel_dark')
        # backstay to the nearer abutment
        ex, ey = P(0.0 if t < 0.5 else 1.0)[0], P(0.0 if t < 0.5 else 1.0)[1]
        mb.slanted((tx, ty, zt), (ex, ey, deck_z + 0.05), 0.045, 0.045, 'steel_dark')
    return mb


def make_keep_mb():
    """Small castle keep silhouette: stone base + 3 plaster tiers + dark roofs."""
    mb = MB()
    tiers = [(1.7, 1.5, 0.55), (1.15, 1.05, 0.5), (0.72, 0.66, 0.45)]
    z = 0.02
    mb.box(-0.95, 0.95, -0.85, 0.85, 0.0, 0.30, 'castle_stone')
    for i, (w, d, h) in enumerate(tiers):
        mb.box(-w / 2, w / 2, -d / 2, d / 2, z, z + h, 'keep_wall')
        mb.gable(-w / 2, w / 2, -d / 2, d / 2, z + h, h * 0.55, 'keep_roof', 'keep_wall',
                 ridge='y', ov=0.12, ovy=0.10)
        mb.box(-0.05, 0.05, -d / 2 - 0.12, d / 2 + 0.12, z + h + h * 0.55 - 0.03,
               z + h + h * 0.55 + 0.05, 'keep_roof')
        z += h + h * 0.55
    mb.box(-0.04, 0.04, -0.04, 0.04, z, z + 0.5, 'keep_roof')
    return mb


def make_factory_mb(w=2.6, d=2.0, h=1.6, wall='factory_wall', seed=0):
    rng = random.Random(seed)
    mb = MB()
    mb.box(-w / 2, w / 2, -d / 2, d / 2, 0.02, h, wall)
    mb.gable(-w / 2, w / 2, -d / 2, d / 2, h, h * 0.28, 'roof_slate', wall, ridge='y', ov=0.08, ovy=0.07)
    # window strips + a door
    for zz in (h * 0.35, h * 0.68):
        mb.box(-w / 2 + 0.1, w / 2 - 0.1, -d / 2 - 0.02, -d / 2 + 0.02, zz, zz + h * 0.16, 'window_dark')
    mb.box(-0.3, 0.3, -d / 2 - 0.03, -d / 2 + 0.03, 0.02, h * 0.5, 'steel_dark')
    # rooftop clutter
    for _ in range(rng.randint(1, 3)):
        mb.box(rng.uniform(-w * 0.3, w * 0.3), rng.uniform(-w * 0.3, w * 0.3) + 0.3,
               rng.uniform(-d * 0.2, d * 0.2), rng.uniform(-d * 0.2, d * 0.2) + 0.3,
               h + h * 0.28, h + h * 0.28 + rng.uniform(0.15, 0.4), 'concrete_dark')
    return mb


def make_stack_mb(h=2.6, r=0.16):
    mb = MB()
    mb.cyl_z(0, 0, 0.02, r, h, 'stack_brick', seg=8, r_top=r * 0.8)
    mb.cyl_z(0, 0, h + 0.02, r * 0.85, 0.10, 'concrete_dark', seg=8)
    return mb


def make_paddy_mb(w=1.7, d=1.3, mat='field_paddy'):
    mb = MB()
    mb.box(-w / 2, w / 2, -d / 2, d / 2, 0.0, 0.05, mat)
    # bund lines
    mb.box(-w / 2, w / 2, -0.03, 0.03, 0.05, 0.075, 'field_wet')
    mb.box(-w / 2, w / 2, -d / 2, -d / 2 + 0.05, 0.05, 0.075, 'field_wet')
    mb.box(-w / 2, w / 2, d / 2 - 0.05, d / 2, 0.05, 0.075, 'field_wet')
    return mb


def make_pagoda_mb(tiers=5, w0=0.9):
    """Five-storey pagoda silhouette for the Edo shoreline."""
    mb = MB()
    z = 0.0
    w = w0
    for i in range(tiers):
        h = 0.42 - i * 0.045
        mb.box(-w / 2, w / 2, -w / 2, w / 2, z, z + h, 'keep_wall')
        mb.gable(-w / 2 - 0.16, w / 2 + 0.16, -w / 2 - 0.16, w / 2 + 0.16,
                 z + h, 0.22 - i * 0.02, 'keep_roof', 'keep_wall', ridge='y', ov=0.10, ovy=0.10)
        z += h + 0.20 - i * 0.02
        w *= 0.82
    mb.box(-0.03, 0.03, -0.03, 0.03, z, z + 0.45, 'keep_roof')
    return mb


def make_tree_tokyo_mb(leaf='leaf_dark', trunk_h=0.7, crown_r=0.4):
    return bs.make_tree_mb(leaf=leaf, trunk_h=trunk_h, crown_r=crown_r)


# ----------------------------------------------------------------------------
# Era: present-day waterfront (used for PROLOGUE and PRESENT)
# ----------------------------------------------------------------------------
def build_present_era(key, label, fs, fe):
    era = bs.Era(key, label, [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(2024 + fs)
    era.add('UrbanCap', urban_cap_mb(COAST_PRESENT), instant=True)
    era.add('Promenade', coast_road_mb(COAST_PRESENT, offset=1.0, width=1.2, mat='sidewalk_warm', z=0.030),
            instant=True)
    era.add('Esplanade', coast_road_mb(COAST_PRESENT, offset=2.8, width=2.0, mat='plaza', z=0.026),
            instant=True)

    # --- tower cluster (west/centre, set back from the quay) ---
    towers = [
        (-15.5, 5.5, 2.4, 2.1, 9.5, 'tower_blue', 'slab'),
        (-12.5, 6.5, 2.8, 2.4, 12.5, 'tower_slate', 'tiered'),
        (-9.5, 5.0, 2.1, 1.9, 8.0, 'tower_beige', 'slab'),
        (-6.5, 6.0, 2.5, 2.1, 10.5, 'tower_gray', 'tiered'),
        (-3.5, 4.8, 1.9, 1.7, 7.0, 'tower_white', 'box60'),
        (-0.5, 5.6, 2.3, 2.0, 9.0, 'tower_blue', 'ellipse'),
        (2.5, 5.0, 2.0, 1.8, 8.5, 'tower_slate', 'slab'),
    ]
    for i, (x, y, w, d, h, wall, style) in enumerate(towers):
        tmb = bs.make_tower_mb(w=w, d=d, h=h, wall=wall, accent='tower_steel', win='window_blue',
                               style=style, rng=random.Random(50 + i), lit_frac=0.22)
        era.add(f'Tower_{i:02d}', tmb, loc=(x, y, 0.02), rot_z=rng.uniform(-0.06, 0.06),
                instant=False, birth=0.15 + i * 0.10, dur=0.6, style='uniform')

    # --- mid blocks along the quay ---
    blocks = [(-1.0, 2.6, 2.0, 1.8, 3.2, 'bld_teal'), (3.0, 2.4, 2.2, 1.9, 4.2, 'bld_sand'),
              (7.0, 3.0, 2.4, 2.0, 3.6, 'bld_white'), (10.5, 2.2, 2.0, 1.8, 4.8, 'bld_rose'),
              (13.5, 3.2, 2.3, 2.0, 3.4, 'bld_slate')]
    for i, (x, y, w, d, h, wall) in enumerate(blocks):
        bmb = bs.make_block_mb(w=w, d=d, h=h, wall=wall, win='window_dark', accent='roof_slate',
                               floors=max(2, int(h / 0.9)), cols_s=3, cols_e=3,
                               rng=random.Random(80 + i), shopfront=(i % 2 == 0),
                               roofbox=True, sign=False, glass_band=False)
        era.add(f'Block_{i:02d}', bmb, loc=(x, y, 0.02), rot_z=rng.uniform(-0.05, 0.05),
                instant=False, birth=0.3 + i * 0.08, dur=0.5, style='uniform')

    # --- Odaiba island ---
    ox, oy = 6.0, -8.2
    imb = MB()
    imb.cyl_z(ox, oy, -0.78, 4.6, 0.80, 'earth_mid', seg=16, r_top=4.35)
    imb.loft_ellipse(ox, oy, -0.01, 0.035, 4.3, 2.9, 4.15, 2.75, 'ground_urban', seg=16)
    era.add('Odaiba_Island', imb, instant=False, birth=0.05, dur=0.8, style='grow_xy')
    # island blocks + ferris wheel
    for i, (dx, dy, w, d, h, wall) in enumerate([
            (-2.2, 0.6, 1.8, 1.6, 3.4, 'tower_white'), (0.4, 1.2, 2.0, 1.7, 4.2, 'bld_teal'),
            (2.4, 0.4, 1.7, 1.5, 3.0, 'bld_sand'), (-0.6, -1.2, 1.9, 1.6, 5.0, 'tower_gray')]):
        bmb = bs.make_block_mb(w=w, d=d, h=h, wall=wall, win='window_blue', accent='roof_slate',
                               floors=max(2, int(h / 0.9)), cols_s=3, cols_e=3,
                               rng=random.Random(90 + i), shopfront=False, roofbox=True,
                               sign=False, glass_band=True)
        era.add(f'Odaiba_Blk_{i}', bmb, loc=(ox + dx, oy + dy, 0.02),
                instant=False, birth=0.4 + i * 0.12, dur=0.55, style='uniform')
    fmb = make_ferris_mb(r=1.5)
    era.add('Ferris', fmb, loc=(ox - 3.4, oy + 0.4, 0.02), instant=False,
            birth=0.5, dur=0.7, style='uniform')

    # --- Rainbow Bridge: coast (11.8,0.6) -> Odaiba edge (7.6,-5.6) ---
    bmb = make_rainbow_bridge_mb(11.8, 0.4, 7.6, -5.4, deck_z=0.55, tower_h=3.4)
    era.add('Rainbow_Bridge', bmb, instant=False, birth=0.55, dur=0.8, style='uniform')

    # --- port cranes on the east quay ---
    for i, (x, y) in enumerate(((16.5, 2.0), (19.5, 2.6), (22.5, 2.2))):
        cmb = make_crane_mb(h=3.2 + 0.3 * (i % 2), jib=2.8)
        era.add(f'Crane_{i}', cmb, loc=(x, y, 0.02), rot_z=math.pi + rng.uniform(-0.1, 0.1),
                instant=False, birth=0.5 + i * 0.15, dur=0.6, style='uniform')

    # --- boats in the bay ---
    boat_specs = [(-4.0, -7.5, 'ferry', 0.4), (-11.0, -9.0, 'ferry', 2.6),
                  (14.0, -4.5, 'fish', 0.8), (-18.0, -6.0, 'fish', 1.4)]
    for i, (x, y, kind, rot) in enumerate(boat_specs):
        bb = make_boat_mb(kind)
        era.add(f'Boat_{i}', bb, loc=(x, y, -0.42), rot_z=rot,
                instant=False, birth=0.6 + i * 0.2, dur=0.7, style='uniform')

    # --- people on the promenade ---
    spots = []
    for i in range(14):
        x = -8.0 + i * 1.35 + rng.uniform(-0.3, 0.3)
        y = COAST_PRESENT(x) + 1.05 + rng.uniform(-0.15, 0.15)
        spots.append((x, y))
    add_people(era, rng, spots, z=0.062, birth0=0.7)
    era.finalize()
    return era


# ----------------------------------------------------------------------------
# Era: 1590 / 1655 Edo waterfront (mostly sea, castle + machiya on a thin coast)
# ----------------------------------------------------------------------------
def build_edo_base(era, rng, refuse=False):
    era.add('Dirt_Road', coast_road_mb(COAST_EDO, offset=1.6, width=1.0, mat='road_dirt', z=0.026),
            instant=True)

    # castle on a rise at the west end
    hx, hy = -16.0, 14.2
    hmb = MB()
    hmb.ellipsoid(0, 0, -0.15, 2.6, 2.1, 0.55, 'hill', seg=12, rings=5)
    era.add('Castle_Hill', hmb, loc=(hx, hy, 0.0), instant=True)
    kmb = make_keep_mb()
    era.add('Castle_Keep', kmb, loc=(hx, hy, 0.36), scale=(1.7, 1.7, 1.7),
            instant=False, birth=0.1, dur=0.7, style='uniform')
    # landmark pagoda on the east shore
    pmb = make_pagoda_mb(tiers=5, w0=1.0)
    era.add('Pagoda', pmb, loc=(21.5, COAST_EDO(21.5) + 2.2, 0.02), scale=(1.6, 1.6, 1.6),
            instant=False, birth=0.5, dur=0.7, style='uniform')

    # machiya rows along the coast (avoid the castle hill)
    houses = []
    xs = [-22, -19, -13, -10, -7, -3, 1, 5, 9, 13, 17, 21, 24]
    for i, x in enumerate(xs):
        if abs(x - hx) < 4.0:
            continue
        y = COAST_EDO(x) + rng.uniform(1.8, 3.0)
        w = rng.uniform(1.4, 2.1)
        d = rng.uniform(1.1, 1.6)
        h = rng.uniform(0.6, 0.95)
        hmb2 = bs.make_house_mb(wall=rng.choice(['plaster_cream', 'plaster_white', 'bld_sand']),
                                roof=rng.choice(['roof_thatch', 'roof_brown', 'roof_gray']),
                                trim='timber_dark', w=w, d=d, h=h,
                                rh=rng.uniform(0.35, 0.5), two_story=(rng.random() < 0.25),
                                win_mat='window_dark')
        era.add(f'House_{i:02d}', hmb2, loc=(x, y, 0.02),
                rot_z=rng.uniform(-0.12, 0.12) + (math.pi if rng.random() < 0.4 else 0),
                instant=False, birth=0.25 + i * 0.06 + rng.uniform(0, 0.1), dur=0.5, style='uniform')
        houses.append((x - w / 2 - 0.1, x + w / 2 + 0.1, y - d / 2 - 0.1, y + d / 2 + 0.1))

    # a few pines / trees
    for i, (x, y) in enumerate(((-20, 12.8), (-8, 13.5), (3, 12.5), (12, 11.5), (20, 10.5))):
        if COAST_EDO(x) + 1.0 > y:
            continue
        tmb = make_tree_tokyo_mb(leaf='leaf_dark', trunk_h=0.8, crown_r=0.45)
        era.add(f'Pine_{i}', tmb, loc=(x, y, 0.02), instant=False,
                birth=0.4 + i * 0.1, dur=0.5, style='uniform')

    # fishing boats off the river mouth (east); parked far enough seaward to
    # stay afloat while the coastline advances to COAST_LATE during cut 3
    for i, (x, y, rot) in enumerate(((16.5, 2.2, 0.3), (20.5, 1.7, -0.5))):
        bb = make_boat_mb('fish')
        era.add(f'Boat_{i}', bb, loc=(x, y, -0.42), rot_z=rot,
                instant=False, birth=0.5 + i * 0.2, dur=0.7, style='uniform')

    if refuse:
        # 1655: designated refuse site at Eitaura -> garbage barges + first islets
        for i, (x, y, rot) in enumerate(((11.5, 3.2, 0.2), (15.0, 2.3, -0.3),
                                         (18.5, 1.9, 0.5), (22.0, 1.5, -0.2))):
            bb = make_boat_mb('barge')
            era.add(f'Barge_{i}', bb, loc=(x, y, -0.44), rot_z=rot,
                    instant=False, birth=0.35 + i * 0.18, dur=0.7, style='uniform')
        # first small reclaimed patches appear offshore (grow anim)
        for i, (x, y) in enumerate(((13.0, 3.4), (17.5, 3.0), (22.0, 3.6))):
            pmb = MB()
            pmb.loft_ellipse(0, 0, -0.75, 0.02, 1.15, 0.8, 1.0, 0.68, 'field_wet', seg=10)
            era.add(f'Islet_{i}', pmb, loc=(x, y, 0.0), instant=False,
                    birth=0.75 + i * 0.25, dur=0.9, style='grow_xy')
    era.finalize()
    return era


def build_era_edo1590():
    fs, fe = TOKYO_CUTS['Edo1590'][:2]
    era = bs.Era('Edo1590', '02_1590_Edo', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(1590)
    build_edo_base(era, rng, refuse=False)
    return era


def build_era_edo1655():
    fs, fe = TOKYO_CUTS['Edo1655'][:2]
    era = bs.Era('Edo1655', '03_1655_Edo', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(1655)
    build_edo_base(era, rng, refuse=True)
    return era


# ----------------------------------------------------------------------------
# Era: Edo late -- shinden fields reclaim the east bay
# ----------------------------------------------------------------------------
def build_era_edolate():
    fs, fe = TOKYO_CUTS['EdoLate'][:2]
    era = bs.Era('EdoLate', '04_Edo_Fields', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(1780)
    era.add('Dirt_Road', coast_road_mb(COAST_LATE, offset=1.4, width=1.0, mat='road_dirt', z=0.026),
            instant=True)

    # castle + town on the west (unchanged)
    hx, hy = -16.0, 14.2
    hmb = MB()
    hmb.ellipsoid(0, 0, -0.15, 2.6, 2.1, 0.55, 'hill', seg=12, rings=5)
    era.add('Castle_Hill', hmb, loc=(hx, hy, 0.0), instant=True)
    era.add('Castle_Keep', make_keep_mb(), loc=(hx, hy, 0.36), scale=(1.7, 1.7, 1.7), instant=False,
            birth=0.1, dur=0.7, style='uniform')
    pmb = make_pagoda_mb(tiers=5, w0=1.0)
    era.add('Pagoda', pmb, loc=(21.5, COAST_LATE(21.5) + 2.2, 0.02), scale=(1.6, 1.6, 1.6),
            instant=False, birth=0.5, dur=0.7, style='uniform')
    for i, x in enumerate([-22, -19, -13, -10, -7, -3, 1]):
        if abs(x - hx) < 4.0:
            continue
        y = COAST_LATE(x) + rng.uniform(1.8, 2.8)
        hmb2 = bs.make_house_mb(wall=rng.choice(['plaster_cream', 'plaster_white', 'bld_sand']),
                                roof=rng.choice(['roof_thatch', 'roof_brown']),
                                trim='timber_dark', w=rng.uniform(1.4, 2.0),
                                d=rng.uniform(1.1, 1.6), h=rng.uniform(0.6, 0.9),
                                rh=rng.uniform(0.35, 0.5), win_mat='window_dark')
        era.add(f'House_{i:02d}', hmb2, loc=(x, y, 0.02),
                rot_z=rng.uniform(-0.12, 0.12), instant=False,
                birth=0.2 + i * 0.05, dur=0.5, style='uniform')

    # --- shinden field grid on the reclaimed east bay ---
    # new land = between COAST_LATE (south edge) and COAST_EDO (old shoreline)
    paddy_mats = ['field_paddy', 'field_wet', 'field_olive', 'field_young', 'field_green']
    idx = 0
    for gx in range(6):
        x = 3.5 + gx * 3.1 + rng.uniform(-0.3, 0.3)
        for gy in range(4):
            # y between new coast and old coast, clipped to land
            y_new = COAST_LATE(x)
            y_old = COAST_EDO(x)
            if y_old - y_new < 1.2:
                continue
            y = y_new + 0.9 + gy * ((y_old - y_new - 1.4) / 3.0) + rng.uniform(-0.15, 0.15)
            if y > y_old - 0.5 or y < y_new + 0.4:
                continue
            pmb = make_paddy_mb(w=rng.uniform(1.5, 2.1), d=rng.uniform(1.1, 1.5),
                                mat=paddy_mats[idx % len(paddy_mats)])
            # stagger birth west->east like the frontier advancing
            birth = 0.35 + (x - 3.0) * 0.055 + gy * 0.05 + rng.uniform(0, 0.08)
            era.add(f'Paddy_{idx:02d}', pmb, loc=(x, y, 0.02),
                    rot_z=rng.uniform(-0.06, 0.06), instant=False,
                    birth=birth, dur=0.6, style='grow_xy')
            idx += 1
    # farmhouses among the fields
    for i, (x, y) in enumerate(((6.0, 8.6), (12.5, 6.4), (18.5, 4.6))):
        fmb = bs.make_house_mb(wall='plaster_cream', roof='roof_thatch', trim='timber_dark',
                               w=1.5, d=1.3, h=0.7, rh=0.45, farm=True, win_mat='window_dark')
        era.add(f'Farm_{i}', fmb, loc=(x, y, 0.02), rot_z=rng.uniform(-0.2, 0.2),
                instant=False, birth=0.8 + i * 0.25, dur=0.55, style='uniform')
    # a couple of boats on the remaining water (kept seaward of COAST_SHOWA)
    for i, (x, y, rot) in enumerate(((8.0, 1.8, 0.4), (15.0, 1.1, -0.4))):
        bb = make_boat_mb('fish')
        era.add(f'Boat_{i}', bb, loc=(x, y, -0.42), rot_z=rot, instant=False,
                birth=0.6 + i * 0.2, dur=0.7, style='uniform')
    era.finalize()
    return era


# ----------------------------------------------------------------------------
# Era: bakumatsu -> Showa (batteries offshore, industry on the new land)
# ----------------------------------------------------------------------------
def build_era_showa():
    fs, fe = TOKYO_CUTS['Showa'][:2]
    era = bs.Era('Showa', '05_Showa_Bay', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(1900)
    era.add('Waterfront_Road', coast_road_mb(COAST_SHOWA, offset=1.2, width=1.4, mat='road_asphalt', z=0.028),
            instant=True)

    # --- Odaiba batteries: six sea forts off the shore ---
    batt_pos = [(-3.5, -4.6), (-0.5, -5.8), (2.5, -4.4), (5.5, -5.6),
                (8.5, -4.2), (11.5, -5.4)]
    for i, (x, y) in enumerate(batt_pos):
        bb = make_battery_mb(seed=200 + i)
        era.add(f'Battery_{i}', bb, loc=(x, y, 0.0), rot_z=rng.uniform(-0.2, 0.2),
                instant=False, birth=0.15 + i * 0.12, dur=0.7, style='uniform')

    # --- industrial zone on the reclaimed east shore ---
    fac_specs = [(9.0, 3.4, 2.8, 2.2, 1.7), (13.0, 4.2, 3.2, 2.4, 2.1),
                 (17.0, 3.6, 2.6, 2.0, 1.8), (21.0, 4.4, 3.0, 2.2, 2.3)]
    for i, (x, y, w, d, h) in enumerate(fac_specs):
        fmb = make_factory_mb(w=w, d=d, h=h, wall=rng.choice(['factory_wall', 'bld_slate']),
                              seed=300 + i)
        era.add(f'Factory_{i}', fmb, loc=(x, y, 0.02), rot_z=rng.uniform(-0.08, 0.08),
                instant=False, birth=0.3 + i * 0.12, dur=0.6, style='uniform')
    for i, (x, y, h) in enumerate(((10.5, 5.0, 2.4), (14.5, 5.4, 3.0), (18.5, 5.0, 2.6))):
        smb = make_stack_mb(h=h, r=0.15 + 0.03 * (i % 2))
        era.add(f'Stack_{i}', smb, loc=(x, y, 0.02), instant=False,
                birth=0.7 + i * 0.15, dur=0.6, style='uniform')

    # --- mid-rise blocks pressing on the west shore ---
    blk_specs = [(-15.0, 7.0, 2.2, 2.0, 4.5, 'bld_ochre'), (-11.5, 8.0, 2.4, 2.1, 5.5, 'bld_slate'),
                 (-8.0, 7.2, 2.0, 1.8, 3.8, 'bld_brown'), (-4.5, 8.2, 2.3, 2.0, 5.0, 'bld_olivegray')]
    for i, (x, y, w, d, h, wall) in enumerate(blk_specs):
        bmb = bs.make_block_mb(w=w, d=d, h=h, wall=wall, win='window_dark', accent='roof_slate',
                               floors=max(3, int(h / 0.85)), cols_s=3, cols_e=3,
                               rng=random.Random(400 + i), shopfront=False, roofbox=True,
                               sign=False, glass_band=False)
        era.add(f'Block_{i}', bmb, loc=(x, y, 0.02), rot_z=rng.uniform(-0.06, 0.06),
                instant=False, birth=0.45 + i * 0.1, dur=0.55, style='uniform')

    # port cranes (2) + a couple of ships
    for i, (x, y) in enumerate(((14.5, 1.4), (20.5, 1.8))):
        cmb = make_crane_mb(h=3.0, jib=2.6)
        era.add(f'Crane_{i}', cmb, loc=(x, y, 0.02), rot_z=math.pi,
                instant=False, birth=0.8 + i * 0.15, dur=0.6, style='uniform')
    for i, (x, y, rot) in enumerate(((-8.0, -3.0, 0.5), (3.0, -8.0, 2.2))):
        bb = make_boat_mb('ferry' if i == 0 else 'fish')
        era.add(f'Boat_{i}', bb, loc=(x, y, -0.42), rot_z=rot, instant=False,
                birth=0.9 + i * 0.2, dur=0.7, style='uniform')

    # workers / pedestrians sparse
    spots = [(-6.0, COAST_SHOWA(-6.0) + 1.2), (-2.0, COAST_SHOWA(-2.0) + 1.3),
             (6.0, COAST_SHOWA(6.0) + 1.2), (12.0, COAST_SHOWA(12.0) + 1.2),
             (18.0, COAST_SHOWA(18.0) + 1.3)]
    add_people(era, rng, spots, z=0.062, birth0=0.9)
    era.finalize()
    return era


# ----------------------------------------------------------------------------
# Camera: poses per cut (same slot layout as the Akihabara film)
# ----------------------------------------------------------------------------
CUT_POSES_TOKYO = {
    # present prologue: high wide over the bay -> medium push on the quay
    'cut1': ((1, 156), [
        (0.00, 20.0, 50.0, 82.0, 0.0, 2.0, 0.6, 0.0, 4.0, 0.8, 0.70),
        (1.00, 14.0, 42.0, 58.0, 0.0, 3.0, 0.6, 2.0, 2.0, 0.8, 0.55),
    ], 'smooth'),
    # 1590: vast sea, low angle, drift toward the castle hill (west)
    'cut2': ((157, 396), [
        (0.00, 26.0, 30.0, 55.0, -2.0, 9.0, 0.5, -6.0, 12.0, 1.0, 0.55),
        (1.00, 12.0, 26.0, 42.0, -8.0, 11.0, 0.6, -14.0, 13.0, 1.2, 0.50),
    ], 'smooth'),
    # 1655: drift east toward the refuse barges at the river mouth
    'cut3': ((397, 606), [
        (0.00, 18.0, 28.0, 50.0, 4.0, 8.0, 0.5, 8.0, 10.0, 0.6, 0.50),
        (1.00, 8.0, 25.0, 40.0, 10.0, 7.0, 0.5, 15.0, 8.0, 0.8, 0.45),
    ], 'smooth'),
    # Edo late: oblique over the new shinden fields (east)
    'cut4': ((607, 786), [
        (0.00, 22.0, 30.0, 52.0, 6.0, 6.0, 0.5, 10.0, 7.0, 0.6, 0.50),
        (1.00, 14.0, 27.0, 44.0, 12.0, 5.0, 0.5, 14.0, 6.0, 0.6, 0.45),
    ], 'smooth'),
    # Showa: low over the water toward the batteries, then rise to the industry
    'cut5': ((787, 1026), [
        (0.00, 14.0, 30.0, 55.0, 2.0, -1.0, 0.5, 3.0, -3.0, 0.8, 0.50),
        (0.50, 18.0, 36.0, 60.0, 8.0, 2.0, 0.6, 12.0, 3.0, 1.0, 0.55),
        (1.00, 16.0, 42.0, 66.0, 4.0, 1.0, 0.6, 6.0, 0.0, 1.0, 0.60),
    ], 'smooth'),
    # present: push past the bridge/towers, crane up, land on cut1 start pose
    'cut6': ((1027, 1200), [
        (0.00, 12.0, 36.0, 52.0, 4.0, 0.0, 0.8, 8.0, -2.0, 1.5, 0.50),
        (0.50, 16.0, 44.0, 64.0, 0.0, 2.0, 0.8, 2.0, 1.0, 1.2, 0.58),
        (0.82, 20.0, 50.0, 82.0, 0.0, 2.0, 0.6, 0.0, 4.0, 0.8, 0.70),
        (1.00, 20.0, 50.0, 82.0, 0.0, 2.0, 0.6, 0.0, 4.0, 0.8, 0.70),
    ], 'smooth'),
}


# Per-era lighting mood: Edo = clear warm daylight, Showa = hazy, present = dusk
ERA_GRADE = {
    1:    dict(sun_e=4.2, sun_c=(1.0, 0.72, 0.50), bg=(0.040, 0.026, 0.060, 1.0), bg_s=0.58),
    157:  dict(sun_e=5.8, sun_c=(1.0, 0.90, 0.76), bg=(0.024, 0.036, 0.046, 1.0), bg_s=0.60),
    397:  dict(sun_e=5.8, sun_c=(1.0, 0.90, 0.76), bg=(0.024, 0.036, 0.046, 1.0), bg_s=0.60),
    607:  dict(sun_e=6.0, sun_c=(1.0, 0.88, 0.70), bg=(0.026, 0.036, 0.044, 1.0), bg_s=0.62),
    787:  dict(sun_e=5.4, sun_c=(0.98, 0.84, 0.66), bg=(0.028, 0.034, 0.042, 1.0), bg_s=0.60),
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


# ----------------------------------------------------------------------------
# Shared stage: table, walnut plinth, deep-water plane
# ----------------------------------------------------------------------------
def build_shared_tokyo():
    col = bs.get_collection('00_SHARED')

    def add(name, mb, loc=(0, 0, 0), bevel=0.0):
        me = bs.mb_to_mesh(mb, 'TOKYO__' + name)
        ob = bpy.data.objects.new('TOKYO__' + name, me)
        col.objects.link(ob)
        ob.location = loc
        if bevel > 0:
            bs.add_bevel(ob, bevel, 1)
        return ob

    # studio table
    mb = MB()
    mb.box(-120, 120, -120, 120, bs.TABLE_Z - 0.25, bs.TABLE_Z, 'table_slate')
    add('Table', mb)

    # walnut plinth tray
    mb = MB()
    mb.box(-31.5, 31.5, -27.5, 22.5, -3.62, -0.78, 'wood_walnut')
    add('Plinth', mb, bevel=0.05)

    # deep water plane (shared by every era; land sits on top)
    mb = MB()
    mb.box(-31.0, 31.0, -27.0, 21.5, -0.82, -0.56, 'water_deep')
    add('Sea', mb)
    return col


def build_all_tokyo(res=(1080, 1920), samples=12):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bs.SCENE = bpy.context.scene
    bs.SCENE.name = 'TokyoBay_Shorts'
    random.seed(2026)
    bs.init_materials()
    add_materials()
    bs.setup_render_settings(res[0], res[1], samples)
    bs.setup_world_and_lights()
    setup_era_grading()
    build_shared_tokyo()
    build_morph_coast()
    if not _coast_handler_registered():
        bpy.app.handlers.frame_change_post.append(_update_morph_coast)
    eras = [build_present_era('PROLOGUE', '01_Present_Prologue', *CUT1),
            build_era_edo1590(), build_era_edo1655(), build_era_edolate(),
            build_era_showa(),
            build_present_era('PRESENT', '06_Present_Bay', 1027, 1200)]
    bs.CUT_POSES = CUT_POSES_TOKYO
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
    ap = argparse.ArgumentParser(description='Build / render the Tokyo Bay diorama in Blender 4.5.')
    ap.add_argument('--mode', choices=['build', 'info', 'stills', 'render'], default='build')
    ap.add_argument('--res', default='1080x1920')
    ap.add_argument('--samples', type=int, default=None)
    ap.add_argument('--frames', default='80,300,500,700,900,1150')
    ap.add_argument('--start', type=int, default=1)
    ap.add_argument('--end', type=int, default=1200)
    ap.add_argument('--step', type=int, default=1)
    ap.add_argument('--outdir', default=os.path.join(bs.ROOT_DIR, 'output', 'frames_tokyo'))
    ap.add_argument('--prefix', default='frame_')
    ap.add_argument('--blend', default=os.path.join(bs.ROOT_DIR, 'output', 'tokyo_diorama.blend'))
    ap.add_argument('--overwrite', action='store_true')
    ap.add_argument('--save-blend', action='store_true')
    return ap.parse_args(argv)


def main():
    args = parse_args()
    res = tuple(int(v) for v in args.res.lower().split('x'))
    samples = args.samples if args.samples is not None else (12 if res[0] >= 1000 else 8)
    scene, cam, stats = build_all_tokyo(res=res, samples=samples)
    print('SCENE_READY', stats)
    if args.mode in ('build', 'info'):
        if args.mode == 'build':
            bs.save_blend(args.blend)
        return
    if args.mode == 'stills':
        frames = [int(x) for x in args.frames.split(',') if x.strip()]
        outdir = args.outdir if args.outdir != os.path.join(bs.ROOT_DIR, 'output', 'frames_tokyo') \
            else os.path.join(bs.ROOT_DIR, 'output', 'previews_tokyo')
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
