"""Tsukiji -> Toyosu market move: 40 s vertical Shorts diorama (Blender 4.5).

Six eras on one Tokyo Bay diorama (west->east: Nihonbashi ~-18, Tsukiji ~-6,
Toyosu island ~+9 offshore):
  1. Present prologue : Toyosu market + Tsukiji outer market remain
  2. Edo              : Nihonbashi fish market, boats, machiya
  3. 1923->1935       : quake-burnt Nihonbashi -> temp market -> formal Tsukiji
  4. Postwar peak     : congested Tsukiji, market halls, trucks, rail
  5. 2001->2018       : Toyosu gas plant -> contaminated soil -> new market
  6. Present          : Toyosu market + Tsukiji outer market (loop pose)

Run inside Blender:
  blender -b --factory-startup -P scripts/build_tsukiji.py -- --mode build
  blender -b --factory-startup -P scripts/build_tsukiji.py -- --mode stills --frames 80,300,500,700,900,1150
  blender -b --factory-startup -P scripts/build_tsukiji.py -- --mode render --res 1080x1920 --outdir output/frames_tsukiji --samples 12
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
TSUKIJI_CUTS = {
    'PROLOGUE': (1, 156,   0.0, 5.2),
    'EDO':      (157, 396, 5.2, 13.2),
    'QUAKE':    (397, 606, 13.2, 20.2),
    'PEAK':     (607, 816, 20.2, 27.2),
    'TOYOSU':   (817, 1044, 27.2, 34.8),
    'PRESENT':  (1045, 1200, 34.8, 40.0),
}
CUT1 = (1, 156)

X0, X1 = -26.0, 26.0
YN = 18.0
ZT, ZB = 0.02, -0.85
NCOAST = 36

# Geography: west = Sumida mouth / bay (sea), shore rises toward Tsukiji.
# Tsukiji market sits ~(-6, 2.2); Nihonbashi ~(-17, 0.6); Toyosu island ~(+9,-3.6).
COAST = bt.coast_fn([(-26, -4.0), (-21, -3.4), (-16, -1.6), (-11, 0.4),
                     (-6, 1.8), (-1, 2.3), (4, 2.2), (9, 1.9), (14, 1.5),
                     (20, 1.3), (26, 1.4)])
TOYOSU = (9.0, -3.6)          # island centre
TOYOSU_RX, TOYOSU_RY = 5.4, 3.6
BRIDGE_A = (4.6, 1.4)         # shore end
BRIDGE_B = (6.4, -1.6)        # island edge


# ----------------------------------------------------------------------------
# Materials
# ----------------------------------------------------------------------------
def add_materials():
    extra = {
        'water_deep':    ('#39555f', 0.16, 0.28, None, 0, 0.0, 1.0, 0.0),
        'water_shallow': ('#5d8284', 0.20, 0.22, None, 0, 0.0, 1.0, 0.0),
        'foam':          ('#e2ebe6', 0.90, 0.0, None, 0, 0.10, 6.0, 0.04),
        # market halls
        'hall_wall':     ('#d9d2c2', 0.82, 0.0, None, 0, 0.20, 7.0, 0.05),
        'hall_roof':     ('#7d8a94', 0.70, 0.25, None, 0, 0.24, 10.0, 0.08),
        'hall_trim':     ('#4e6b52', 0.75, 0.05, None, 0, 0.22, 8.0, 0.06),
        'awning_red':    ('#a8443c', 0.85, 0.0, None, 0, 0.26, 8.0, 0.06),
        'awning_green':  ('#4e7a5a', 0.85, 0.0, None, 0, 0.26, 8.0, 0.06),
        # ground surfaces per era
        'ground_market': ('#b8b0a0', 0.92, 0.0, None, 0, 0.30, 9.0, 0.07),
        'ground_dirt':   ('#8a7a5c', 0.95, 0.0, None, 0, 0.32, 8.0, 0.08),
        'ground_rice':   ('#9aa860', 0.95, 0.0, None, 0, 0.30, 6.0, 0.08),
        'ground_concrete': ('#9a9a94', 0.90, 0.0, None, 0, 0.28, 9.0, 0.07),
        # vehicles / logistics
        'truck_body':    ('#e8e4da', 0.55, 0.15, None, 0, 0.18, 8.0, 0.04),
        'truck_cab':     ('#3c5a78', 0.60, 0.20, None, 0, 0.18, 8.0, 0.04),
        'container_red': ('#a8503f', 0.70, 0.10, None, 0, 0.26, 7.0, 0.06),
        'container_blue': ('#3f6a8a', 0.70, 0.10, None, 0, 0.26, 7.0, 0.06),
        'container_green': ('#4e7a5a', 0.70, 0.10, None, 0, 0.26, 7.0, 0.06),
        # gas plant / contamination
        'gas_tank':      ('#b8bcc0', 0.45, 0.55, None, 0, 0.16, 12.0, 0.05),
        'gas_pipe':      ('#6a7076', 0.50, 0.60, None, 0, 0.16, 12.0, 0.05),
        'soil_contam':   ('#4a3b28', 0.95, 0.0, None, 0, 0.34, 6.0, 0.10),
        'soil_bright':   ('#c9b98a', 0.95, 0.0, None, 0, 0.30, 6.0, 0.08),
        'warning':       ('#d9a83f', 0.70, 0.10, None, 0, 0.24, 8.0, 0.05),
        # fire / ruin
        'fire_glow':     ('#e07020', 0.60, 0.0, '#ff8830', 2.2, 0.30, 5.0, 0.05),
        'ruin_wall':     ('#6a5a48', 0.92, 0.0, None, 0, 0.34, 8.0, 0.10),
        'smoke':         ('#55504a', 0.95, 0.0, None, 0, 0.30, 4.0, 0.0),
        # people
        'coat_red':      ('#7a3b32', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_blue':     ('#3c5a78', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_gray':     ('#5c6066', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_brown':    ('#6b5138', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_green':    ('#47604c', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_black':    ('#2b2d30', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'coat_white':    ('#e8e4da', 0.85, 0.0, None, 0, 0.30, 8.0, 0.08),
        'skin':          ('#e6c3a0', 0.75, 0.0, None, 0, 0.25, 8.0, 0.05),
        'hair':          ('#2c2620', 0.90, 0.0, None, 0, 0.30, 8.0, 0.08),
        # edo extras
        'noren_indigo':  ('#2e3f66', 0.85, 0.0, None, 0, 0.30, 8.0, 0.06),
        'fish_silver':   ('#aebccb', 0.35, 0.65, None, 0, 0.14, 14.0, 0.04),
        'crane_yellow':  ('#d9a83f', 0.58, 0.18, None, 0, 0.12, 8.0, 0.03),
        'crane_dark':    ('#3f4446', 0.55, 0.25, None, 0, 0.12, 8.0, 0.03),
        'factory_wall':  ('#7d8a90', 0.85, 0.05, None, 0, 0.22, 6.0, 0.06),
        'stack_brick':   ('#8a5a48', 0.88, 0.0, None, 0, 0.28, 12.0, 0.10),
        'boat_hull':     ('#4c3b2e', 0.82, 0.0, None, 0, 0.26, 9.0, 0.08),
        'boat_deck':     ('#8a6c4e', 0.85, 0.0, None, 0, 0.26, 9.0, 0.08),
        'sail':          ('#e8e2d2', 0.90, 0.0, None, 0, 0.22, 6.0, 0.05),
    }
    for name, args in extra.items():
        if name not in MATS:
            MATS[name] = bs.make_mat(name, *args)


# ----------------------------------------------------------------------------
# Shared land / water (static coastline; eras differ by surface + buildings)
# ----------------------------------------------------------------------------
def ground_cap_mb(mat='ground_urban', z=0.024, inset=0.15):
    """Thin land skin following the coast (covers landmass top)."""
    mb = MB()
    pts = bt.coast_samples(COAST)
    for i in range(NCOAST):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        mb.quad([(x0, y0 - inset, z), (x1, y1 - inset, z), (x1, YN, z), (x0, YN, z)], mat)
    return mb


def toyosu_island_mb(top='ground_concrete', ztop=0.0):
    """Toyosu island: rectangular partitioned landfill (local coords centred 0,0)
    with a seawall rim and an internal road grid."""
    mb = MB()
    W, D = 5.6, 3.4
    # earth base, stepped like placed fill
    mb.box(-W * 0.84, W * 0.84, -D * 0.84, D * 0.84, -0.80, -0.32, 'earth_mid')
    mb.box(-W * 0.94, W * 0.94, -D * 0.94, D * 0.94, -0.32, -0.05, 'earth_mid')
    mb.box(-W, W, -D, D, -0.05, 0.02 + ztop, top)
    # seawall rim
    rim = 'concrete_dark'
    t = 0.24
    mb.box(-W - 0.12, W + 0.12, -D - 0.12, -D + t, 0.0, 0.16, rim)
    mb.box(-W - 0.12, W + 0.12, D - t, D + 0.12, 0.0, 0.16, rim)
    mb.box(-W - 0.12, -W + t, -D, D, 0.0, 0.16, rim)
    mb.box(W - t, W + 0.12, -D, D, 0.0, 0.16, rim)
    # internal roads
    for gx in (-2.3, 0.3):
        mb.box(gx - 0.13, gx + 0.13, -D + 0.5, D - 0.5, 0.02, 0.05, 'road_asphalt')
    for gy in (-1.1, 1.3):
        mb.box(-W + 0.5, W - 0.5, gy - 0.13, gy + 0.13, 0.02, 0.05, 'road_asphalt')
    return mb


def add_island(era, name, top='ground_concrete', **kw):
    return era.add(name, toyosu_island_mb(top=top), loc=(TOYOSU[0], TOYOSU[1], 0), **kw)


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
# Props
# ----------------------------------------------------------------------------
def make_market_hall_mb(w=4.2, d=2.6, h=1.5, rng=None):
    """Low market hall: wall box + roof slab + green trim band + door."""
    mb = MB()
    mb.box(-w / 2, w / 2, -d / 2, d / 2, 0.0, h, 'hall_wall')
    mb.box(-w / 2 - 0.08, w / 2 + 0.08, -d / 2 - 0.08, d / 2 + 0.08, h, h + 0.16, 'hall_roof')
    mb.box(-w / 2 - 0.02, w / 2 + 0.02, -d / 2 - 0.02, d / 2 - d * 0.30, h + 0.16, h + 0.30, 'hall_trim')
    # loading doors on the long side
    for i in range(max(2, int(w / 1.4))):
        dx = -w / 2 + (i + 0.5) * (w / max(2, int(w / 1.4)))
        mb.box(dx - 0.28, dx + 0.28, -d / 2 - 0.02, -d / 2 + 0.02, 0.15, 0.85, 'concrete_dark')
    # roof vents
    for i in range(3):
        dx = -w / 2 + (i + 1) * w / 4
        mb.box(dx - 0.12, dx + 0.12, -0.15, 0.15, h + 0.16, h + 0.42, 'steel_dark')
    return mb


def make_stall_mb(w=0.9, d=0.7, awning='awning_red'):
    """Market stall: counter box + awning slab + crates."""
    mb = MB()
    mb.box(-w / 2, w / 2, -d / 2, d / 2, 0.0, 0.42, 'wood_mid')
    mb.box(-w / 2 + 0.06, w / 2 - 0.06, -d / 2 + 0.06, d / 2 - 0.06, 0.42, 0.50, 'wood_light')
    # awning: sloped quad front + back posts
    mb.quad([(-w / 2 - 0.12, -d / 2 - 0.28, 0.78), (w / 2 + 0.12, -d / 2 - 0.28, 0.78),
             (w / 2 + 0.05, -d / 2 - 0.02, 0.95), (-w / 2 - 0.05, -d / 2 - 0.02, 0.95)], awning)
    mb.box(-w / 2 - 0.02, -w / 2 + 0.02, -d / 2 - 0.30, -d / 2 - 0.26, 0.42, 0.80, 'timber_dark')
    mb.box(w / 2 - 0.02, w / 2 + 0.02, -d / 2 - 0.30, -d / 2 - 0.26, 0.42, 0.80, 'timber_dark')
    mb.cyl_z(0.25, 0.15, 0.50, 0.09, 0.10, 'fish_silver', seg=6)
    return mb


def make_truck_mb():
    """Box truck: cargo box + cab + wheels."""
    mb = MB()
    mb.box(-0.85, 0.45, -0.42, 0.42, 0.18, 0.72, 'truck_body')
    mb.box(0.45, 0.85, -0.36, 0.36, 0.18, 0.55, 'truck_cab')
    mb.box(0.45, 0.85, -0.37, -0.35, 0.38, 0.50, 'glass_dark')
    for (wx, wy) in ((-0.55, -0.44), (-0.55, 0.44), (0.62, -0.44), (0.62, 0.44)):
        mb.cyl_z(wx, wy, 0.0, 0.13, 0.10, 'cavity_dark', seg=6)
    return mb


def make_container_mb(color='container_red'):
    mb = MB()
    mb.box(-0.75, 0.75, -0.33, 0.33, 0.0, 0.36, color)
    for i in range(4):
        mb.box(-0.75 + i * 0.40, -0.75 + i * 0.40 + 0.06, -0.34, -0.32, 0.05, 0.31, 'steel_dark')
        mb.box(-0.75 + i * 0.40, -0.75 + i * 0.40 + 0.06, 0.32, 0.34, 0.05, 0.31, 'steel_dark')
    return mb


def make_gas_tank_mb(r=0.55, h=1.5):
    mb = MB()
    mb.cyl_z(0, 0, 0.0, r, h, 'gas_tank', seg=12)
    mb.cyl_z(0, 0, h, r * 0.92, 0.18, 'gas_tank', seg=12)
    mb.cyl_z(0, 0, 0.0, r * 1.06, 0.10, 'concrete_dark', seg=12)
    return mb


def make_soil_pit_mb(w=3.2, d=2.2, depth=0.7):
    """Contamination cross-section: dark pit + pale soil layers + warning posts."""
    mb = MB()
    # pit walls
    mb.box(-w / 2, w / 2, -d / 2, -d / 2 + 0.06, -depth, 0.02, 'soil_contam')
    mb.box(-w / 2, w / 2, d / 2 - 0.06, d / 2, -depth, 0.02, 'soil_contam')
    mb.box(-w / 2, -w / 2 + 0.06, -d / 2, d / 2, -depth, 0.02, 'soil_contam')
    mb.box(w / 2 - 0.06, w / 2, -d / 2, d / 2, -depth, 0.02, 'soil_contam')
    # layered soil floor
    mb.box(-w / 2 + 0.06, w / 2 - 0.06, -d / 2 + 0.06, d / 2 - 0.06, -depth, -depth + 0.10, 'soil_bright')
    mb.box(-w / 2 + 0.06, w / 2 - 0.06, -d / 2 + 0.06, d / 2 - 0.06, -depth + 0.10, -depth + 0.16, 'soil_contam')
    # groundwater sheen
    mb.box(-w / 2 + 0.06, w / 2 - 0.06, -d / 2 + 0.06, d / 2 - 0.06, -depth + 0.20, -depth + 0.24, 'glass_blue')
    # warning posts
    for sx in (-w / 2 + 0.2, w / 2 - 0.2):
        mb.box(sx - 0.05, sx + 0.05, -d / 2 + 0.15, -d / 2 + 0.25, 0.0, 0.55, 'warning')
    return mb


def make_fire_mb(seed=0):
    """Burning ruin: charred box + emissive flame blocks + smoke column."""
    rng = random.Random(seed)
    mb = MB()
    mb.box(-0.5, 0.5, -0.35, 0.35, 0.0, 0.5, 'ruin_wall')
    mb.box(-0.3, 0.3, -0.2, 0.2, 0.5, 0.75, 'ruin_wall')
    for i in range(3):
        fx = rng.uniform(-0.25, 0.25)
        fy = rng.uniform(-0.18, 0.18)
        fh = rng.uniform(0.25, 0.5)
        mb.box(fx - 0.06, fx + 0.06, fy - 0.06, fy + 0.06, 0.4, 0.4 + fh, 'fire_glow')
    # smoke
    for i in range(3):
        sx = rng.uniform(-0.15, 0.15)
        sy = rng.uniform(-0.1, 0.1)
        sz = 0.9 + i * 0.35
        s = 0.22 + i * 0.10
        mb.box(sx - s, sx + s, sy - s, sy + s, sz, sz + s * 1.6, 'smoke')
    return mb


def make_machiya_mb(w=1.4, d=1.0, h=1.6):
    """Edo townhouse: plaster box + dark timber frame + tiled roof."""
    mb = MB()
    mb.box(-w / 2, w / 2, -d / 2, d / 2, 0.0, h, 'plaster_cream')
    mb.box(-w / 2 - 0.06, w / 2 + 0.06, -d / 2 - 0.06, d / 2 + 0.06, h, h + 0.14, 'roof_terracotta')
    mb.box(-w / 2 - 0.05, w / 2 + 0.05, -d / 2 - 0.05, d / 2 + 0.05, h + 0.14, h + 0.24, 'roof_charcoal')
    # timber frame strips
    mb.box(-w / 2, -w / 2 + 0.08, -d / 2, d / 2, 0.0, h, 'timber_dark')
    mb.box(w / 2 - 0.08, w / 2, -d / 2, d / 2, 0.0, h, 'timber_dark')
    mb.box(-w / 2, w / 2, -d / 2, -d / 2 + 0.08, 0.0, h, 'timber_dark')
    mb.box(-w / 2, w / 2, d / 2 - 0.08, d / 2, 0.0, h, 'timber_dark')
    # door + noren
    mb.box(-0.25, 0.25, -d / 2 - 0.02, -d / 2 + 0.02, 0.05, 0.75, 'timber_mid')
    mb.box(-0.28, 0.28, -d / 2 - 0.06, -d / 2 - 0.02, 0.55, 0.85, 'noren_indigo')
    return mb


def make_crate_mb():
    mb = MB()
    mb.box(-0.22, 0.22, -0.18, 0.18, 0.0, 0.30, 'wood_mid')
    mb.box(-0.24, 0.24, -0.20, -0.16, 0.0, 0.32, 'timber_dark')
    mb.box(-0.24, 0.24, 0.16, 0.20, 0.0, 0.32, 'timber_dark')
    return mb


# ----------------------------------------------------------------------------
# Shared stage
# ----------------------------------------------------------------------------
def build_shared_tsukiji():
    col = bs.get_collection('00_SHARED')

    def add(name, mb, loc=(0, 0, 0), bevel=0.0):
        me = bs.mb_to_mesh(mb, 'TSUKIJI__' + name)
        ob = bpy.data.objects.new('TSUKIJI__' + name, me)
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
    # deep bay water
    mb = MB()
    mb.box(-31.0, 31.0, -27.0, 21.5, -0.82, -0.56, 'water_deep')
    add('Sea', mb)
    # static landmass + shallows + foam (same coast every era)
    add('Land', bt.landmass_mb(COAST, top='earth_top', side='earth_mid'))
    add('Shallows', bt.shallows_mb(COAST))
    add('Foam', bt.foam_mb(COAST))
    return col


# ----------------------------------------------------------------------------
# Era builders
# ----------------------------------------------------------------------------
def _people_on_coast(era, rng, x0, x1, yoff=1.1, n=10, birth0=0.4, z=0.055):
    spots = []
    for i in range(n):
        x = x0 + (x1 - x0) * i / max(1, n - 1) + rng.uniform(-0.4, 0.4)
        y = COAST(x) + yoff + rng.uniform(-0.2, 0.2)
        spots.append((x, y))
    bt.add_people(era, rng, spots, z=z, birth0=birth0)


def build_present_prologue():
    """Cut1: present-day Toyosu market + remaining Tsukiji outer market."""
    fs, fe = TSUKIJI_CUTS['PROLOGUE'][:2]
    era = bs.Era('PROLOGUE', '01_Present_Prologue', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(31)
    era.add('Ground', ground_cap_mb('ground_concrete'), instant=True)

    # --- Toyosu island: market halls in rows + cranes ---
    add_island(era, 'Toyosu_Island', instant=False, birth=0.05, dur=0.8, style='grow_xy')
    halls = [(-2.9, 0.8, 4.4, 2.4, 1.5), (-0.6, 1.2, 5.0, 2.6, 1.7),
             (2.0, 0.7, 4.4, 2.2, 1.4), (-1.8, -1.4, 3.8, 2.0, 1.3),
             (1.6, -1.6, 3.6, 1.9, 1.2)]
    for i, (dx, dy, w, d, h) in enumerate(halls):
        hmb = make_market_hall_mb(w=w, d=d, h=h)
        era.add(f'Toyosu_Hall_{i}', hmb, loc=(TOYOSU[0] + dx, TOYOSU[1] + dy, 0.03),
                rot_z=rng.uniform(-0.05, 0.05), instant=False,
                birth=0.25 + i * 0.12, dur=0.55, style='uniform')
    for i, (dx, dy) in enumerate(((-4.2, 2.2), (3.6, 2.4), (-4.0, -2.6))):
        cmb = bt.make_crane_mb(h=3.0 + 0.3 * (i % 2), jib=2.6)
        era.add(f'Toyosu_Crane_{i}', cmb, loc=(TOYOSU[0] + dx, TOYOSU[1] + dy, 0.03),
                rot_z=math.pi + rng.uniform(-0.15, 0.15), instant=False,
                birth=0.5 + i * 0.18, dur=0.6, style='uniform')
    # pier edge + containers
    for i, (dx, dy, c) in enumerate(((-2.4, 2.3, 'container_red'), (0.4, 2.4, 'container_blue'),
                                     (3.0, 2.2, 'container_green'))):
        cmb = make_container_mb(c)
        era.add(f'Toyosu_Cont_{i}', cmb, loc=(TOYOSU[0] + dx, TOYOSU[1] + dy, 0.03),
                rot_z=rng.uniform(-0.4, 0.4), instant=False,
                birth=0.6 + i * 0.1, dur=0.5, style='uniform')

    # Rainbow Bridge shore -> island
    bmb = bt.make_rainbow_bridge_mb(BRIDGE_A[0], BRIDGE_A[1], BRIDGE_B[0], BRIDGE_B[1],
                                    deck_z=0.5, tower_h=3.2)
    era.add('Rainbow_Bridge', bmb, instant=False, birth=0.55, dur=0.8, style='uniform')

    # --- Tsukiji outer market: small shops along the coast ---
    shops = [(-9.5, 2.6, 1.8, 1.4, 1.1, 'bld_cream'), (-7.6, 2.4, 1.6, 1.3, 1.0, 'bld_sand'),
             (-5.6, 2.7, 1.9, 1.4, 1.2, 'bld_white'), (-3.4, 2.5, 1.5, 1.3, 0.9, 'bld_teal')]
    for i, (x, y, w, d, h, wall) in enumerate(shops):
        smb = bs.make_block_mb(w=w, d=d, h=h, wall=wall, win='window_dark', accent='roof_slate',
                               floors=1, cols_s=2, cols_e=2, rng=random.Random(60 + i),
                               shopfront=True, roofbox=False, sign=False, glass_band=False)
        era.add(f'Tsukiji_Shop_{i}', smb, loc=(x, y, 0.02), rot_z=rng.uniform(-0.06, 0.06),
                instant=False, birth=0.5 + i * 0.1, dur=0.5, style='uniform')
    # stalls in front of shops
    for i in range(6):
        x = -9.8 + i * 1.35 + rng.uniform(-0.2, 0.2)
        y = COAST(x) + 1.35 + rng.uniform(-0.1, 0.1)
        smb = make_stall_mb(awning=('awning_red', 'awning_green', 'awning_cream')[i % 3])
        era.add(f'Tsukiji_Stall_{i}', smb, loc=(x, y, 0.03), rot_z=rng.uniform(-0.3, 0.3),
                instant=False, birth=0.8 + i * 0.08, dur=0.45, style='uniform')
    # trucks on the quay road
    for i, (x, y, rz) in enumerate(((-4.2, 1.15, 0.1), (-1.8, 1.05, -0.05), (0.8, 1.2, 0.08))):
        tmb = make_truck_mb()
        era.add(f'Truck_{i}', tmb, loc=(x, y, 0.03), rot_z=rz,
                instant=False, birth=0.7 + i * 0.15, dur=0.5, style='uniform')

    _people_on_coast(era, rng, -10.5, 1.5, n=12, birth0=0.8)
    era.finalize()
    return era


def build_edo():
    """Cut2: Nihonbashi fish market — boats, stalls, machiya along the river."""
    fs, fe = TSUKIJI_CUTS['EDO'][:2]
    era = bs.Era('EDO', '02_Edo_Nihonbashi', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(1603)
    era.add('Ground', ground_cap_mb('ground_dirt'), instant=True)

    # stone quay wall along the shoreline (kawagishi embankment, x -18..-8)
    qb = MB()
    for i in range(9):
        x0 = -18.2 + i * 1.15
        xc = x0 + 0.575
        y = COAST(xc)
        qb.box(x0, x0 + 1.15, y - 0.38, y + 0.06, 0.02, 0.22, 'stone_gray')
    era.add('Quay_Wall', qb, instant=False, birth=0.15, dur=0.7, style='grow_x')

    # Nihonbashi bridge marker: arched wooden bridge over the water at x~-17.5
    bmb = MB()
    bmb.box(-18.7, -16.3, -0.55, 0.55, 0.02, 0.14, 'wood_mid')
    bmb.box(-18.5, -16.5, -0.42, 0.42, 0.14, 0.20, 'wood_mid')
    # railing posts + rails along both edges
    for i in range(6):
        bx = -18.4 + i * 0.48
        for sy in (-0.55, 0.55):
            bmb.box(bx - 0.04, bx + 0.04, sy - 0.04, sy + 0.04, 0.20, 0.42, 'timber_dark')
    bmb.box(-18.4, -16.6, -0.60, -0.50, 0.40, 0.46, 'timber_dark')
    bmb.box(-18.4, -16.6, 0.50, 0.60, 0.40, 0.46, 'timber_dark')
    # stone abutments
    bmb.box(-18.9, -18.5, -0.7, 0.7, -0.05, 0.30, 'stone_gray')
    bmb.box(-16.5, -16.1, -0.7, 0.7, -0.05, 0.30, 'stone_gray')
    era.add('Nihonbashi_Bridge', bmb, instant=False, birth=0.1, dur=0.6, style='uniform')

    # fish market stalls along shore x -15..-9
    for i in range(8):
        x = -14.6 + i * 0.85 + rng.uniform(-0.15, 0.15)
        y = COAST(x) + 0.9 + rng.uniform(-0.15, 0.15)
        smb = make_stall_mb(awning=('awning_red', 'awning_green', 'noren_indigo')[i % 3])
        era.add(f'Fish_Stall_{i}', smb, loc=(x, y, 0.03), rot_z=rng.uniform(-0.35, 0.35),
                instant=False, birth=0.2 + i * 0.12, dur=0.5, style='uniform')
    # crates + fish piles near stalls
    for i in range(6):
        x = -14.2 + i * 1.1 + rng.uniform(-0.3, 0.3)
        y = COAST(x) + 0.45 + rng.uniform(-0.15, 0.15)
        cmb = make_crate_mb()
        era.add(f'Crate_{i}', cmb, loc=(x, y, 0.03), rot_z=rng.uniform(0, 3),
                instant=False, birth=0.6 + i * 0.1, dur=0.45, style='uniform')

    # moored boats along the water edge (seaward of the quay wall)
    for i, (x, rz) in enumerate(((-16.5, 0.2), (-13.5, -0.15), (-11.2, 0.25),
                                 (-10.5, 0.3), (-8.0, -0.2))):
        y = COAST(x) - 0.85 + rng.uniform(-0.15, 0.15)
        bb = bt.make_boat_mb('fish' if i % 2 == 0 else 'ferry')
        era.add(f'Boat_{i}', bb, loc=(x, y, -0.42), rot_z=rz,
                instant=False, birth=0.5 + i * 0.18, dur=0.7, style='uniform')

    # machiya rows behind the market
    for i in range(5):
        x = -15.0 + i * 1.5 + rng.uniform(-0.2, 0.2)
        y = COAST(x) + 2.6 + rng.uniform(-0.3, 0.3)
        mmb = make_machiya_mb(w=rng.uniform(1.2, 1.7), d=rng.uniform(0.9, 1.2), h=rng.uniform(1.4, 1.9))
        era.add(f'Machiya_{i}', mmb, loc=(x, y, 0.02), rot_z=rng.uniform(-0.08, 0.08),
                instant=False, birth=0.8 + i * 0.15, dur=0.55, style='uniform')

    # a few trees
    for i in range(4):
        x = -13.0 + i * 2.2
        y = COAST(x) + 4.2
        tmb = bt.make_tree_tokyo_mb()
        era.add(f'Tree_{i}', tmb, loc=(x, y, 0.02), instant=False,
                birth=1.0 + i * 0.15, dur=0.6, style='uniform')

    _people_on_coast(era, rng, -15.5, -7.5, yoff=0.9, n=12, birth0=0.7)
    era.finalize()
    return era


def build_quake():
    """Cut3: 1923 quake -> burnt Nihonbashi, temp market at Tsukiji, 1935 formal."""
    fs, fe = TSUKIJI_CUTS['QUAKE'][:2]
    era = bs.Era('QUAKE', '03_1923_1935', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(1923)
    era.add('Ground', ground_cap_mb('ground_dirt'), instant=True)

    # burnt Nihonbashi market: charred stalls + fires at x -14..-9 (visible from start)
    fires = []
    for i in range(5):
        x = -14.0 + i * 1.2 + rng.uniform(-0.3, 0.3)
        y = COAST(x) + 0.9 + rng.uniform(-0.2, 0.2)
        fmb = make_fire_mb(seed=i)
        fires.append(era.add(f'Fire_{i}', fmb, loc=(x, y, 0.03), rot_z=rng.uniform(0, 3),
                             instant=True))
    for i in range(4):
        x = -13.6 + i * 1.5 + rng.uniform(-0.4, 0.4)
        y = COAST(x) + 2.0 + rng.uniform(-0.3, 0.3)
        mmb = make_machiya_mb(w=1.3, d=1.0, h=1.5)
        era.add(f'Ruin_{i}', mmb, loc=(x, y, 0.02), rot_z=rng.uniform(-0.1, 0.1),
                instant=True)
        # char the ruin: scale y slightly? keep simple

    # temporary market at Tsukiji (pops ~0.8s in = 1923-24)
    for i in range(6):
        x = -9.5 + i * 0.8 + rng.uniform(-0.15, 0.15)
        y = COAST(x) + 0.9 + rng.uniform(-0.15, 0.15)
        smb = make_stall_mb(awning=('awning_red', 'awning_green', 'noren_indigo')[i % 3])
        era.add(f'Temp_Stall_{i}', smb, loc=(x, y, 0.03), rot_z=rng.uniform(-0.3, 0.3),
                instant=False, birth=0.7 + i * 0.15, dur=0.5, style='uniform')

    # formal Tsukiji market hall (pops ~3.6s in = 1935)
    hmb = make_market_hall_mb(w=5.2, d=3.0, h=1.7)
    era.add('Tsukiji_Hall', hmb, loc=(-6.0, COAST(-6.0) + 2.4, 0.03),
            rot_z=0.03, instant=False, birth=3.4, dur=0.7, style='uniform')
    # second hall behind
    hmb2 = make_market_hall_mb(w=4.0, d=2.4, h=1.4)
    era.add('Tsukiji_Hall2', hmb2, loc=(-3.4, COAST(-3.4) + 3.4, 0.03),
            rot_z=-0.04, instant=False, birth=3.8, dur=0.6, style='uniform')
    # produce (aomono) hall west of fish hall
    hmb3 = make_market_hall_mb(w=3.6, d=2.2, h=1.3)
    era.add('Tsukiji_Hall3', hmb3, loc=(-8.8, COAST(-8.8) + 3.0, 0.03),
            rot_z=0.05, instant=False, birth=4.0, dur=0.6, style='uniform')

    # reconstruction cranes near Nihonbashi (appear as rebuilding starts)
    for i, (x, y) in enumerate(((-15.5, 3.4), (-12.5, 3.8))):
        cmb = bt.make_crane_mb(h=3.0, jib=2.6)
        era.add(f'Crane_{i}', cmb, loc=(x, y, 0.02), rot_z=math.pi + rng.uniform(-0.2, 0.2),
                instant=False, birth=1.9 + i * 0.5, dur=0.6, style='uniform')

    _people_on_coast(era, rng, -10.5, -2.5, n=10, birth0=4.2)
    era.finalize()
    # fires die down as the new market halls complete (~4.3s into the cut)
    for i, f in enumerate(fires):
        demolish(f, era, 4.1 + i * 0.15, dur_s=0.8)
    return era


def build_peak():
    """Cut4: postwar peak Tsukiji — dense halls, trucks, rail line, crowds."""
    fs, fe = TSUKIJI_CUTS['PEAK'][:2]
    era = bs.Era('PEAK', '04_Postwar_Peak', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(1955)
    era.add('Ground', ground_cap_mb('ground_market'), instant=True)

    # dense market halls (fish + produce + outer blocks)
    hall_specs = [(-9.5, 2.2, 4.6, 2.6, 1.6), (-6.0, 2.6, 5.4, 3.0, 1.8),
                  (-2.4, 2.2, 4.2, 2.4, 1.5), (1.2, 2.8, 3.8, 2.2, 1.4),
                  (-8.0, 4.2, 3.6, 2.0, 1.3), (-4.6, 4.4, 3.4, 2.0, 1.3),
                  (-1.0, 4.2, 3.2, 1.9, 1.2)]
    for i, (x, y, w, d, h) in enumerate(hall_specs):
        hmb = make_market_hall_mb(w=w, d=d, h=h)
        era.add(f'Hall_{i}', hmb, loc=(x, y, 0.03), rot_z=rng.uniform(-0.05, 0.05),
                instant=False, birth=0.15 + i * 0.10, dur=0.5, style='uniform')

    # truck queue on the quay road
    for i, (x, y, rz) in enumerate(((-10.5, 1.1, 0.06), (-8.0, 1.0, -0.04),
                                    (-5.5, 1.15, 0.05), (-3.0, 1.0, -0.03),
                                    (-0.5, 1.1, 0.04), (2.0, 1.0, -0.05))):
        tmb = make_truck_mb()
        era.add(f'Truck_{i}', tmb, loc=(x, y, 0.03), rot_z=rz,
                instant=False, birth=0.5 + i * 0.12, dur=0.5, style='uniform')
    # containers near halls
    for i, (x, y, c) in enumerate(((-7.4, 3.6, 'container_red'), (-5.2, 3.7, 'container_blue'),
                                   (-2.8, 3.5, 'container_green'), (0.6, 3.8, 'container_red'))):
        cmb = make_container_mb(c)
        era.add(f'Cont_{i}', cmb, loc=(x, y, 0.03), rot_z=rng.uniform(-0.5, 0.5),
                instant=False, birth=0.7 + i * 0.1, dur=0.5, style='uniform')

    # rail line along the back (x -11..3 at y~5.6) + small train
    rb = MB()
    rb.box(-11.5, 3.5, 5.55, 5.75, 0.02, 0.05, 'ballast_blue')
    for i in range(30):
        rx = -11.4 + i * 0.5
        rb.box(rx - 0.03, rx + 0.03, 5.60, 5.70, 0.05, 0.08, 'tie_brown')
    for ry in (5.62, 5.68):
        rb.box(-11.5, 3.5, ry - 0.02, ry + 0.02, 0.08, 0.12, 'rail_steel')
    era.add('Rail_Line', rb, instant=False, birth=0.3, dur=0.7, style='grow_x')
    tb = MB()
    tb.box(-0.7, 0.7, -0.28, 0.28, 0.12, 0.55, 'train_green')
    tb.box(-0.72, -0.55, -0.30, 0.30, 0.55, 0.80, 'train_roof')
    tb.box(0.55, 0.72, -0.30, 0.30, 0.55, 0.80, 'train_roof')
    era.add('Train', tb, loc=(-8.0, 5.65, 0.0), rot_z=0.0,
            instant=False, birth=0.9, dur=0.6, style='uniform')

    # dense crowds in front of halls
    _people_on_coast(era, rng, -10.5, 2.0, yoff=0.75, n=18, birth0=0.9, z=0.05)
    spots2 = []
    for i in range(10):
        x = -9.5 + i * 1.3 + rng.uniform(-0.3, 0.3)
        y = 3.4 + rng.uniform(-0.4, 0.5)
        spots2.append((x, y))
    bt.add_people(era, rng, spots2, prefix='Worker', z=0.055, birth0=1.0)
    era.finalize()
    return era


def build_toyosu():
    """Cut5: 2001 decision -> gas plant -> contaminated soil -> 2018 market."""
    fs, fe = TSUKIJI_CUTS['TOYOSU'][:2]
    era = bs.Era('TOYOSU', '05_2001_2018', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(2001)
    era.add('Ground', ground_cap_mb('ground_concrete'), instant=True)
    add_island(era, 'Toyosu_Island', top='ground_concrete', instant=False,
               birth=0.05, dur=0.8, style='grow_xy')

    # phase 1: Tokyo Gas plant on the former factory site (early in the cut)
    gas_objs = []
    for i, (dx, dy) in enumerate(((-3.0, 0.6), (-1.4, 1.0), (0.6, 0.8))):
        tmb = make_gas_tank_mb(r=0.5 + 0.08 * i, h=1.3 + 0.2 * i)
        gas_objs.append(era.add(f'GasTank_{i}', tmb, loc=(TOYOSU[0] + dx, TOYOSU[1] + dy, 0.03),
                                instant=False, birth=0.5 + i * 0.2, dur=0.6, style='uniform'))
    for i, (dx, dy, h) in enumerate(((-2.0, -0.6, 2.6), (1.8, -0.4, 2.2))):
        smb = bt.make_stack_mb(h=h, r=0.14)
        gas_objs.append(era.add(f'GasStack_{i}', smb, loc=(TOYOSU[0] + dx, TOYOSU[1] + dy, 0.03),
                                instant=False, birth=0.9 + i * 0.2, dur=0.6, style='uniform'))
    # pipes
    pb = MB()
    pb.box(-3.4, 2.2, -0.2, 0.2, 0.03, 0.10, 'gas_pipe')
    pb.box(-3.4, -3.0, -0.2, 0.2, 0.03, 0.10, 'gas_pipe')
    pb.box(2.2, 2.6, -0.2, 0.2, 0.03, 0.10, 'gas_pipe')
    gas_objs.append(era.add('GasPipes', pb, loc=(TOYOSU[0], TOYOSU[1], 0), instant=False,
                            birth=0.8, dur=0.6, style='grow_x'))

    # phase 2: contamination pit (pops ~mid cut = 汚染発覚・対策)
    pmb = make_soil_pit_mb()
    era.add('SoilPit', pmb, loc=(TOYOSU[0] - 0.5, TOYOSU[1] + 1.6, 0.02),
            instant=False, birth=3.2, dur=0.7, style='uniform')

    # phase 3: new market — multiple halls on the partitioned blocks (2018)
    hall_specs = [(-3.0, -1.5, 4.4, 2.4, 1.5), (-0.6, -1.3, 5.0, 2.6, 1.6),
                  (2.2, -1.6, 4.2, 2.2, 1.4), (-2.2, 0.6, 3.6, 2.0, 1.3),
                  (0.8, 0.9, 3.4, 1.9, 1.2), (3.4, 0.4, 3.0, 1.8, 1.2)]
    for i, (dx, dy, w, d, h) in enumerate(hall_specs):
        hmb = make_market_hall_mb(w=w, d=d, h=h)
        era.add(f'Market_{i}', hmb, loc=(TOYOSU[0] + dx, TOYOSU[1] + dy, 0.03),
                rot_z=rng.uniform(-0.05, 0.05), instant=False,
                birth=4.7 + i * 0.22, dur=0.55, style='uniform')
    # logistics: trucks + containers on the island roads
    for i, (dx, dy, rz) in enumerate(((-3.8, -2.5, 0.1), (1.2, -2.6, -0.06), (4.2, -2.4, 0.05))):
        tmb = make_truck_mb()
        era.add(f'Truck_{i}', tmb, loc=(TOYOSU[0] + dx, TOYOSU[1] + dy, 0.04), rot_z=rz,
                instant=False, birth=5.6 + i * 0.15, dur=0.5, style='uniform')
    for i, (dx, dy, c) in enumerate(((-4.3, 1.9, 'container_red'), (4.5, 1.9, 'container_blue'))):
        cmb = make_container_mb(c)
        era.add(f'Cont_{i}', cmb, loc=(TOYOSU[0] + dx, TOYOSU[1] + dy, 0.04),
                rot_z=rng.uniform(-0.4, 0.4), instant=False,
                birth=5.8 + i * 0.12, dur=0.5, style='uniform')
    for i, (dx, dy) in enumerate(((-4.0, -2.6), (4.6, -2.5))):
        cmb = bt.make_crane_mb(h=3.2, jib=2.8)
        era.add(f'Crane_{i}', cmb, loc=(TOYOSU[0] + dx, TOYOSU[1] + dy, 0.03),
                rot_z=math.pi + rng.uniform(-0.15, 0.15), instant=False,
                birth=5.4 + i * 0.3, dur=0.6, style='uniform')

    bmb = bt.make_rainbow_bridge_mb(BRIDGE_A[0], BRIDGE_A[1], BRIDGE_B[0], BRIDGE_B[1],
                                    deck_z=0.5, tower_h=3.2)
    era.add('Rainbow_Bridge', bmb, instant=False, birth=0.4, dur=0.8, style='uniform')
    era.finalize()
    # gas plant is demolished during the decontamination phase (~3.7-4.6s)
    for i, g in enumerate(gas_objs):
        demolish(g, era, 3.6 + i * 0.18, dur_s=0.9)
    return era


def build_present_final():
    """Cut6: present — Toyosu market full + Tsukiji outer market remains."""
    fs, fe = TSUKIJI_CUTS['PRESENT'][:2]
    era = bs.Era('PRESENT', '06_Present_Final', [(fs, fe)], cut_start_for_pops=fs)
    rng = random.Random(2018)
    era.add('Ground', ground_cap_mb('ground_concrete'), instant=True)

    add_island(era, 'Toyosu_Island', top='ground_concrete', instant=True)
    halls = [(-2.9, -1.4, 4.6, 2.6, 1.6), (0.2, -1.0, 5.2, 2.8, 1.7),
             (3.0, -1.6, 3.8, 2.2, 1.4), (-1.6, 0.9, 3.6, 2.0, 1.3),
             (1.8, 0.7, 3.4, 1.9, 1.2)]
    for i, (dx, dy, w, d, h) in enumerate(halls):
        hmb = make_market_hall_mb(w=w, d=d, h=h)
        era.add(f'Toyosu_Hall_{i}', hmb, loc=(TOYOSU[0] + dx, TOYOSU[1] + dy, 0.03),
                rot_z=rng.uniform(-0.05, 0.05), instant=False,
                birth=0.15 + i * 0.10, dur=0.5, style='uniform')
    for i, (dx, dy) in enumerate(((-4.2, 2.2), (4.4, 2.0), (-4.0, -2.4))):
        cmb = bt.make_crane_mb(h=3.2, jib=2.8)
        era.add(f'Toyosu_Crane_{i}', cmb, loc=(TOYOSU[0] + dx, TOYOSU[1] + dy, 0.03),
                rot_z=math.pi + rng.uniform(-0.15, 0.15), instant=False,
                birth=0.4 + i * 0.15, dur=0.6, style='uniform')
    bmb = bt.make_rainbow_bridge_mb(BRIDGE_A[0], BRIDGE_A[1], BRIDGE_B[0], BRIDGE_B[1],
                                    deck_z=0.5, tower_h=3.2)
    era.add('Rainbow_Bridge', bmb, instant=True)

    # Tsukiji outer market remains: shops + stalls (smaller than peak)
    shops = [(-9.5, 2.6, 1.8, 1.4, 1.1, 'bld_cream'), (-7.4, 2.4, 1.6, 1.3, 1.0, 'bld_sand'),
             (-5.4, 2.7, 1.7, 1.3, 1.1, 'bld_white'), (-3.2, 2.5, 1.5, 1.3, 0.9, 'bld_teal')]
    for i, (x, y, w, d, h, wall) in enumerate(shops):
        smb = bs.make_block_mb(w=w, d=d, h=h, wall=wall, win='window_dark', accent='roof_slate',
                               floors=1, cols_s=2, cols_e=2, rng=random.Random(70 + i),
                               shopfront=True, roofbox=False, sign=False, glass_band=False)
        era.add(f'Tsukiji_Shop_{i}', smb, loc=(x, y, 0.02), rot_z=rng.uniform(-0.06, 0.06),
                instant=False, birth=0.3 + i * 0.1, dur=0.5, style='uniform')
    for i in range(5):
        x = -9.4 + i * 1.5 + rng.uniform(-0.2, 0.2)
        y = COAST(x) + 1.3 + rng.uniform(-0.1, 0.1)
        smb = make_stall_mb(awning=('awning_red', 'awning_green', 'awning_cream')[i % 3])
        era.add(f'Tsukiji_Stall_{i}', smb, loc=(x, y, 0.03), rot_z=rng.uniform(-0.3, 0.3),
                instant=False, birth=0.6 + i * 0.08, dur=0.45, style='uniform')
    _people_on_coast(era, rng, -10.0, 0.5, n=12, birth0=0.7)
    era.finalize()
    return era


# ----------------------------------------------------------------------------
# Camera poses: (t, az_deg, el_deg, dist, tx, ty, tz, fx, fy, fz, fstop)
# Loop: cut6 end pose == cut1 start pose.
# ----------------------------------------------------------------------------
CUT_POSES_TSUKIJI = {
    # cut1: high wide over Toyosu + Tsukiji -> push toward the market
    'cut1': ((1, 156), [
        (0.00, 20.0, 50.0, 72.0, 2.0, -1.0, 0.5, 3.0, -2.0, 0.5, 0.66),
        (0.14, 17.0, 47.0, 64.0, 0.0, -0.5, 0.5, 1.5, -1.5, 0.5, 0.60),
        (0.45, 14.0, 45.0, 58.0, -1.5, 0.8, 0.6, -2.5, 1.0, 0.8, 0.55),
        (1.00, 12.0, 44.0, 55.0, -2.0, 1.0, 0.6, -3.0, 1.5, 1.0, 0.55),
    ], 'smooth'),
    # cut2: low over the water toward Nihonbashi (west)
    'cut2': ((157, 396), [
        (0.00, -14.0, 34.0, 46.0, -14.0, 0.5, 0.5, -15.0, 0.5, 0.6, 0.50),
        (1.00, -8.0, 30.0, 38.0, -12.0, 1.0, 0.5, -11.0, 1.0, 0.6, 0.46),
    ], 'smooth'),
    # cut3: drift from burnt Nihonbashi east to the new Tsukiji hall
    'cut3': ((397, 606), [
        (0.00, -12.0, 36.0, 48.0, -12.0, 0.8, 0.5, -12.0, 0.5, 0.8, 0.50),
        (1.00, 2.0, 34.0, 42.0, -5.0, 1.5, 0.6, -5.0, 2.0, 1.0, 0.48),
    ], 'smooth'),
    # cut4: oblique over the congested market interior
    'cut4': ((607, 816), [
        (0.00, -4.0, 40.0, 52.0, -5.0, 2.0, 0.6, -5.0, 2.5, 1.0, 0.52),
        (1.00, 6.0, 36.0, 44.0, -3.0, 2.5, 0.6, -3.0, 3.0, 1.0, 0.48),
    ], 'smooth'),
    # cut5: rise over the bay toward Toyosu island (gas plant -> market)
    'cut5': ((817, 1044), [
        (0.00, 20.0, 30.0, 50.0, 6.0, -1.0, 0.5, 8.0, -2.0, 1.0, 0.50),
        (0.55, 16.0, 38.0, 58.0, 3.0, 0.0, 0.6, 4.0, 0.0, 1.0, 0.56),
        (1.00, 14.0, 46.0, 62.0, 0.0, 0.5, 0.6, 1.0, 0.5, 1.0, 0.62),
    ], 'smooth'),
    # cut6: pull back over Toyosu + Tsukiji, land on cut1 start pose
    'cut6': ((1045, 1200), [
        (0.00, 14.0, 46.0, 62.0, 0.0, 0.5, 0.6, 1.0, 0.5, 1.0, 0.62),
        (0.55, 17.0, 50.0, 70.0, 1.5, -0.5, 0.5, 2.0, -1.0, 0.5, 0.66),
        (0.85, 20.0, 50.0, 72.0, 2.0, -1.0, 0.5, 3.0, -2.0, 0.5, 0.66),
        (1.00, 20.0, 50.0, 72.0, 2.0, -1.0, 0.5, 3.0, -2.0, 0.5, 0.66),
    ], 'smooth'),
}

ERA_GRADE = {
    1:    dict(sun_e=4.2, sun_c=(1.0, 0.70, 0.46), bg=(0.044, 0.024, 0.062, 1.0), bg_s=0.56),
    157:  dict(sun_e=5.0, sun_c=(1.0, 0.74, 0.50), bg=(0.052, 0.030, 0.020, 1.0), bg_s=0.54),
    397:  dict(sun_e=5.2, sun_c=(1.0, 0.78, 0.56), bg=(0.040, 0.030, 0.026, 1.0), bg_s=0.56),
    607:  dict(sun_e=5.4, sun_c=(0.96, 0.84, 0.64), bg=(0.028, 0.032, 0.042, 1.0), bg_s=0.58),
    817:  dict(sun_e=5.6, sun_c=(1.0, 0.90, 0.76), bg=(0.020, 0.034, 0.050, 1.0), bg_s=0.60),
    1045: dict(sun_e=4.2, sun_c=(1.0, 0.68, 0.46), bg=(0.044, 0.024, 0.062, 1.0), bg_s=0.56),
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


def build_all_tsukiji(res=(1080, 1920), samples=12):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bs.SCENE = bpy.context.scene
    bs.SCENE.name = 'Tsukiji_Shorts'
    random.seed(1935)
    bs.init_materials()
    add_materials()
    bs.setup_render_settings(res[0], res[1], samples)
    bs.setup_world_and_lights()
    setup_era_grading()
    build_shared_tsukiji()
    eras = [build_present_prologue(), build_edo(), build_quake(),
            build_peak(), build_toyosu(), build_present_final()]
    bs.CUT_POSES = CUT_POSES_TSUKIJI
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
    ap = argparse.ArgumentParser(description='Build / render the Tsukiji-Toyosu diorama in Blender 4.5.')
    ap.add_argument('--mode', choices=['build', 'info', 'stills', 'render'], default='build')
    ap.add_argument('--res', default='1080x1920')
    ap.add_argument('--samples', type=int, default=None)
    ap.add_argument('--frames', default='80,300,500,700,900,1100')
    ap.add_argument('--start', type=int, default=1)
    ap.add_argument('--end', type=int, default=1200)
    ap.add_argument('--step', type=int, default=1)
    ap.add_argument('--outdir', default=os.path.join(bs.ROOT_DIR, 'output', 'frames_tsukiji'))
    ap.add_argument('--prefix', default='frame_')
    ap.add_argument('--blend', default=os.path.join(bs.ROOT_DIR, 'output', 'tsukiji_diorama.blend'))
    ap.add_argument('--overwrite', action='store_true')
    ap.add_argument('--save-blend', action='store_true')
    return ap.parse_args(argv)


def main():
    args = parse_args()
    res = tuple(int(v) for v in args.res.lower().split('x'))
    samples = args.samples if args.samples is not None else (12 if res[0] >= 1000 else 8)
    scene, cam, stats = build_all_tsukiji(res=res, samples=samples)
    print('SCENE_READY', stats)
    if args.mode in ('build', 'info'):
        if args.mode == 'build':
            bs.save_blend(args.blend)
        return
    if args.mode == 'stills':
        frames = [int(x) for x in args.frames.split(',') if x.strip()]
        outdir = args.outdir if args.outdir != os.path.join(bs.ROOT_DIR, 'output', 'frames_tsukiji') \
            else os.path.join(bs.ROOT_DIR, 'output', 'previews_tsukiji')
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
