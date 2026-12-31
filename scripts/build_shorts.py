# -*- coding: utf-8 -*-
"""
build_shorts.py  --  Shinjuku Station: Why did it become a mega-terminal?
================================================================================
A complete, procedural Blender 4.5 LTS (Eevee Next) project for a 40-second,
1080x1920, 30 fps YouTube Shorts video.

Everything in the 3D world (terrain plinth, rails, stations, trains, houses,
towers, trees, underground cutaway, lighting, camera and animation) is built by
this script. No external models, textures or paid assets are required.

Usage (from the project root):
  blender -b --factory-startup -P scripts/build_shorts.py -- --mode build
  blender -b --factory-startup -P scripts/build_shorts.py -- --mode stills --frames 1,120 --res 540x960
  blender -b --factory-startup -P scripts/build_shorts.py -- --mode render --res 360x640 --outdir output/preview_360 --samples 6
  blender -b --factory-startup -P scripts/build_shorts.py -- --mode render --res 1080x1920 --outdir output/frames_final --samples 12
  (see README.md for the full pipeline, narration, post-processing and validation)

Historical note: dates (1885-03-01 Nippon Railway Shinagawa Line intermediate
station; 1889-04-11 Kobu Railway Shinjuku-Tachikawa opening and connection)
are documented in docs/history_research.md. All buildings, liveries, track
geometry and the underground cutaway are stylised miniature interpretations,
not measured reconstructions. Route colours are explanatory, not historical
livery. Japanese text is never created as 3D geometry; captions are composited
in post-production.
"""
import bpy
import sys
import os
import math
import random
import time
import argparse
from mathutils import Vector

# ----------------------------------------------------------------------------
# Global constants
# ----------------------------------------------------------------------------
FPS = 30
TOTAL_FRAMES = 1200                 # 40.0 s exactly
CUTS = {
    # name: (first_frame, last_frame, slot_start_s, slot_end_s)
    '1885':  (121, 315, 4.0, 10.5),
    '1889':  (316, 510, 10.5, 17.0),
    '1920':  (511, 690, 17.0, 23.0),
    '1960':  (691, 1020, 23.0, 34.0),
    'MODERN': (1021, 1200, 34.0, 40.0),
}
CUT1 = (1, 120)                      # mystery opening (0-4 s)
HIDDEN_Z = -220.0
BASE_X, BASE_Y = 7.8, 12.3
TRN_X, TRN_Y = 7.6, 12.0
TERRAIN_TOP = 0.0
TERRAIN_BOT = -0.35
PLINTH_BOT = -3.65
CAV_HALF = 4.7
CAV_BOT, CAV_TOP = -3.25, -0.4
CAV_Y0, CAV_Y1 = -12.3, -11.4
TABLE_Z = -3.67

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (os.getcwd(), ROOT_DIR, os.path.dirname(ROOT_DIR)):
    if os.path.isdir(os.path.join(_p, 'scripts')) and _p not in sys.path:
        sys.path.insert(0, _p)

# ----------------------------------------------------------------------------
# Colour / materials
# ----------------------------------------------------------------------------
def _s2l(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_lin(h):
    h = h.lstrip('#')
    return tuple(_s2l(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4))


MATS = {}
# name: (hex, roughness, metallic, emission_hex, emission_strength, grain, noise_scale, bump)
MAT_DEFS = {
    # stage / base
    'wood_walnut':   ('#4a3528', 0.62, 0.0, None, 0, 0.30, 3.0, 0.12),
    'wood_mid':      ('#684a34', 0.70, 0.0, None, 0, 0.28, 5.0, 0.10),
    'wood_light':    ('#9a7b58', 0.72, 0.0, None, 0, 0.24, 5.0, 0.08),
    'brass':         ('#b28b52', 0.34, 0.72, None, 0, 0.10, 12.0, 0.02),
    'table_slate':   ('#222b30', 0.86, 0.0, None, 0, 0.26, 1.5, 0.06),
    'cavity_dark':   ('#24282c', 0.88, 0.0, None, 0, 0.14, 6.0, 0.03),
    'earth_top':     ('#655642', 0.95, 0.0, None, 0, 0.35, 9.0, 0.16),
    'earth_mid':     ('#8a6c50', 0.95, 0.0, None, 0, 0.35, 8.0, 0.16),
    'earth_low':     ('#56483e', 0.95, 0.0, None, 0, 0.32, 7.0, 0.14),
    # ground overlays
    'ground_field':  ('#88936f', 0.93, 0.0, None, 0, 0.30, 3.5, 0.08),
    'ground_urban':  ('#999582', 0.92, 0.0, None, 0, 0.28, 3.5, 0.07),
    'ground_asphalt':('#686b6a', 0.90, 0.0, None, 0, 0.26, 3.0, 0.06),
    'field_green':   ('#8a986a', 0.94, 0.0, None, 0, 0.30, 5.0, 0.08),
    'field_olive':   ('#a1a474', 0.94, 0.0, None, 0, 0.30, 5.0, 0.08),
    'field_ochre':   ('#bfab77', 0.94, 0.0, None, 0, 0.28, 5.0, 0.08),
    'field_dry':     ('#b5a381', 0.94, 0.0, None, 0, 0.28, 5.0, 0.08),
    'field_dark':    ('#768863', 0.94, 0.0, None, 0, 0.30, 5.0, 0.08),
    'field_young':   ('#a8b379', 0.94, 0.0, None, 0, 0.28, 5.0, 0.08),
    'hedge':         ('#435a40', 0.92, 0.0, None, 0, 0.30, 8.0, 0.10),
    'road_dirt':     ('#c0af92', 0.95, 0.0, None, 0, 0.30, 6.0, 0.09),
    'road_asphalt':  ('#5d6062', 0.88, 0.0, None, 0, 0.25, 4.0, 0.05),
    'road_asphalt_l':('#6e7071', 0.88, 0.0, None, 0, 0.24, 4.0, 0.05),
    'sidewalk':      ('#9a978d', 0.90, 0.0, None, 0, 0.25, 6.0, 0.06),
    'sidewalk_warm': ('#b0a998', 0.90, 0.0, None, 0, 0.24, 6.0, 0.06),
    'plaza':         ('#8d8b83', 0.88, 0.0, None, 0, 0.26, 5.0, 0.05),
    'line_white':    ('#d9d5c6', 0.85, 0.0, None, 0, 0.08, 10.0, 0.0),
    'line_yellow':   ('#c9a653', 0.85, 0.0, None, 0, 0.08, 10.0, 0.0),
    'park_grass':    ('#6d7c5e', 0.94, 0.0, None, 0, 0.28, 5.0, 0.08),
    'water':         ('#4d6d70', 0.15, 0.2, None, 0, 0.0, 1.0, 0.0),
    # station / buildings
    'plaster_cream': ('#d8ccb4', 0.86, 0.0, None, 0, 0.20, 6.0, 0.06),
    'plaster_white': ('#ddd8cb', 0.86, 0.0, None, 0, 0.16, 6.0, 0.05),
    'stone_sand':    ('#b9ad97', 0.88, 0.0, None, 0, 0.24, 7.0, 0.08),
    'stone_gray':    ('#8d8b84', 0.86, 0.0, None, 0, 0.22, 7.0, 0.07),
    'timber_dark':   ('#4c392c', 0.80, 0.0, None, 0, 0.26, 9.0, 0.08),
    'timber_mid':    ('#6f523a', 0.82, 0.0, None, 0, 0.26, 9.0, 0.08),
    'timber_light':  ('#8f6e4e', 0.82, 0.0, None, 0, 0.24, 9.0, 0.08),
    'roof_slate':    ('#5b6870', 0.80, 0.0, None, 0, 0.24, 10.0, 0.08),
    'roof_charcoal': ('#454b4e', 0.82, 0.0, None, 0, 0.24, 10.0, 0.08),
    'roof_terracotta':('#995b46', 0.84, 0.0, None, 0, 0.24, 10.0, 0.08),
    'roof_brown':    ('#6d5140', 0.86, 0.0, None, 0, 0.28, 10.0, 0.10),
    'roof_thatch':   ('#aa9165', 0.95, 0.0, None, 0, 0.36, 14.0, 0.16),
    'roof_gray':     ('#747978', 0.82, 0.0, None, 0, 0.26, 10.0, 0.08),
    'roof_green':    ('#4c665b', 0.84, 0.0, None, 0, 0.24, 10.0, 0.08),
    'roof_rust':     ('#8b5a48', 0.88, 0.0, None, 0, 0.26, 9.0, 0.08),
    'brick_red':     ('#8c5b49', 0.88, 0.0, None, 0, 0.28, 12.0, 0.10),
    'brick_dark':    ('#6e4b40', 0.88, 0.0, None, 0, 0.28, 12.0, 0.10),
    'concrete':      ('#a5a29a', 0.88, 0.0, None, 0, 0.22, 5.0, 0.06),
    'concrete_dark': ('#777773', 0.88, 0.0, None, 0, 0.22, 5.0, 0.06),
    'concrete_light':('#c2beb2', 0.88, 0.0, None, 0, 0.20, 5.0, 0.05),
    'steel':         ('#8c9497', 0.42, 0.55, None, 0, 0.12, 8.0, 0.03),
    'steel_dark':    ('#4c5457', 0.48, 0.50, None, 0, 0.12, 8.0, 0.03),
    'steel_light':   ('#b8bfc1', 0.38, 0.55, None, 0, 0.10, 8.0, 0.03),
    'window_dark':   ('#354d59', 0.22, 0.25, None, 0, 0.06, 8.0, 0.0),
    'window_blue':   ('#486a80', 0.20, 0.30, None, 0, 0.05, 8.0, 0.0),
    'window_teal':   ('#466768', 0.22, 0.28, None, 0, 0.05, 8.0, 0.0),
    'window_warm':   ('#d8c087', 0.40, 0.0, '#ffd489', 0.45, 0.0, 1.0, 0.0),
    'window_cool':   ('#b9cbd0', 0.30, 0.1, '#cfe4ee', 0.7, 0.0, 1.0, 0.0),
    'glass_light':   ('#a9c1c4', 0.18, 0.30, None, 0, 0.04, 8.0, 0.0),
    'glass_blue':    ('#5f8498', 0.20, 0.32, None, 0, 0.06, 8.0, 0.0),
    'glass_dark':    ('#425e6c', 0.20, 0.34, None, 0, 0.05, 8.0, 0.0),
    'glass_green':   ('#537b77', 0.22, 0.28, None, 0, 0.06, 8.0, 0.0),
    'awning_red':    ('#88483f', 0.86, 0.0, None, 0, 0.22, 8.0, 0.06),
    'awning_green':  ('#476655', 0.86, 0.0, None, 0, 0.22, 8.0, 0.06),
    'awning_cream':  ('#cfc0a0', 0.88, 0.0, None, 0, 0.22, 8.0, 0.06),
    'awning_blue':   ('#425e70', 0.86, 0.0, None, 0, 0.22, 8.0, 0.06),
    # building palettes
    'bld_cream':     ('#d4cab3', 0.88, 0.0, None, 0, 0.22, 5.0, 0.06),
    'bld_sand':      ('#c7b89c', 0.88, 0.0, None, 0, 0.24, 5.0, 0.06),
    'bld_rose':      ('#bf9889', 0.88, 0.0, None, 0, 0.24, 5.0, 0.06),
    'bld_brown':     ('#8c7362', 0.88, 0.0, None, 0, 0.24, 5.0, 0.06),
    'bld_white':     ('#e1dfd6', 0.86, 0.0, None, 0, 0.18, 5.0, 0.05),
    'bld_teal':      ('#739196', 0.84, 0.0, None, 0, 0.20, 5.0, 0.05),
    'bld_slate':     ('#6d7b85', 0.84, 0.0, None, 0, 0.20, 5.0, 0.05),
    'bld_olivegray': ('#9d9c88', 0.88, 0.0, None, 0, 0.22, 5.0, 0.06),
    'bld_ochre':     ('#c2a97c', 0.88, 0.0, None, 0, 0.24, 5.0, 0.06),
    'tower_steel':   ('#a7b1b5', 0.32, 0.38, None, 0, 0.10, 4.0, 0.03),
    'tower_blue':    ('#648095', 0.24, 0.28, None, 0, 0.08, 4.0, 0.03),
    'tower_slate':   ('#506573', 0.24, 0.30, None, 0, 0.08, 4.0, 0.03),
    'tower_gray':    ('#8e989e', 0.28, 0.30, None, 0, 0.10, 4.0, 0.03),
    'tower_beige':   ('#d0c4ac', 0.42, 0.15, None, 0, 0.14, 4.0, 0.03),
    'tower_white':   ('#e1dfd6', 0.36, 0.18, None, 0, 0.10, 4.0, 0.03),
    'tower_dark':    ('#515b63', 0.30, 0.28, None, 0, 0.10, 4.0, 0.03),
    'podium_stone':  ('#9d978a', 0.82, 0.0, None, 0, 0.22, 5.0, 0.06),
    # railway
    'ballast_blue':  ('#58646b', 0.94, 0.0, None, 0, 0.32, 12.0, 0.12),
    'ballast_orange':('#796657', 0.94, 0.0, None, 0, 0.32, 12.0, 0.12),
    'ballast_gray':  ('#6b6861', 0.94, 0.0, None, 0, 0.32, 12.0, 0.12),
    'ballast_modern':('#5d5b57', 0.92, 0.0, None, 0, 0.30, 12.0, 0.10),
    'tie_brown':     ('#5a4535', 0.92, 0.0, None, 0, 0.30, 14.0, 0.10),
    'tie_concrete':  ('#9d9b93', 0.90, 0.0, None, 0, 0.25, 14.0, 0.06),
    'rail_steel':    ('#8c8d8a', 0.36, 0.65, None, 0, 0.08, 10.0, 0.0),
    'rail_dark':     ('#4e4e4a', 0.42, 0.55, None, 0, 0.08, 10.0, 0.0),
    'route_nippon':  ('#4a8fc7', 0.55, 0.05, None, 0, 0.12, 8.0, 0.02),
    'route_kobu':    ('#ff9a3f', 0.55, 0.05, None, 0, 0.12, 8.0, 0.02),
    'route_keio':    ('#d76b9c', 0.55, 0.05, None, 0, 0.12, 8.0, 0.02),
    'route_odakyu':  ('#5fa5d2', 0.55, 0.05, None, 0, 0.12, 8.0, 0.02),
    'route_chuo':    ('#ff9445', 0.55, 0.05, None, 0, 0.12, 8.0, 0.02),
    'route_modern':  ('#8b8f90', 0.65, 0.05, None, 0, 0.16, 8.0, 0.03),
    'platform':      ('#b6b2a7', 0.90, 0.0, None, 0, 0.22, 8.0, 0.06),
    'platform_yellow':('#c7a84f', 0.86, 0.0, None, 0, 0.12, 10.0, 0.02),
    'platform_roof': ('#5c6a70', 0.72, 0.1, None, 0, 0.18, 8.0, 0.05),
    'platform_roof_modern': ('#7f9299', 0.38, 0.35, None, 0, 0.10, 8.0, 0.03),
    # trains
    'train_black':   ('#22272b', 0.52, 0.28, None, 0, 0.12, 8.0, 0.04),
    'train_green':   ('#2d463b', 0.48, 0.20, None, 0, 0.10, 8.0, 0.03),
    'train_cream':   ('#d7c8a3', 0.55, 0.10, None, 0, 0.12, 8.0, 0.03),
    'train_red':     ('#8c4437', 0.52, 0.15, None, 0, 0.10, 8.0, 0.03),
    'train_brass':   ('#b58f56', 0.34, 0.65, None, 0, 0.08, 10.0, 0.02),
    'train_silver':  ('#b9bdc0', 0.34, 0.46, None, 0, 0.08, 8.0, 0.02),
    'train_white':   ('#d8d8d2', 0.42, 0.15, None, 0, 0.08, 8.0, 0.02),
    'train_roof':    ('#7d8487', 0.55, 0.25, None, 0, 0.10, 8.0, 0.04),
    'train_under':   ('#303437', 0.70, 0.15, None, 0, 0.10, 8.0, 0.04),
    'train_yamanote':('#74ad5d', 0.50, 0.08, None, 0, 0.10, 8.0, 0.03),
    'train_chuo':    ('#d97b38', 0.50, 0.08, None, 0, 0.10, 8.0, 0.03),
    'train_keio':    ('#c95c8d', 0.50, 0.08, None, 0, 0.10, 8.0, 0.03),
    'train_odakyu':  ('#4d93c0', 0.50, 0.08, None, 0, 0.10, 8.0, 0.03),
    'train_metro':   ('#bd4b45', 0.50, 0.08, None, 0, 0.10, 8.0, 0.03),
    'train_toei':    ('#b64686', 0.50, 0.08, None, 0, 0.10, 8.0, 0.03),
    'train_blue':    ('#3d6f9e', 0.50, 0.08, None, 0, 0.10, 8.0, 0.03),
    'train_gold':    ('#c7a14e', 0.46, 0.25, None, 0, 0.08, 8.0, 0.03),
    # street / landscape
    'trunk':         ('#594534', 0.92, 0.0, None, 0, 0.30, 12.0, 0.10),
    'leaf_dark':     ('#3f5944', 0.94, 0.0, None, 0, 0.34, 10.0, 0.14),
    'leaf_mid':      ('#56744f', 0.94, 0.0, None, 0, 0.34, 10.0, 0.14),
    'leaf_light':    ('#7b9160', 0.94, 0.0, None, 0, 0.32, 10.0, 0.14),
    'leaf_autumn':   ('#9a8054', 0.94, 0.0, None, 0, 0.32, 10.0, 0.14),
    'smoke':         ('#c6c7c1', 0.95, 0.0, None, 0, 0.25, 6.0, 0.10),
    'car_red':       ('#98483f', 0.45, 0.20, None, 0, 0.06, 8.0, 0.0),
    'car_white':     ('#d4d2ca', 0.45, 0.20, None, 0, 0.06, 8.0, 0.0),
    'car_blue':      ('#45667f', 0.45, 0.20, None, 0, 0.06, 8.0, 0.0),
    'car_yellow':    ('#c7a24a', 0.45, 0.20, None, 0, 0.06, 8.0, 0.0),
    'car_dark':      ('#3b4248', 0.45, 0.20, None, 0, 0.06, 8.0, 0.0),
    'bus_green':     ('#4b6c5b', 0.48, 0.15, None, 0, 0.06, 8.0, 0.0),
    'bus_cream':     ('#c9c0a6', 0.48, 0.15, None, 0, 0.06, 8.0, 0.0),
    'sign_white':    ('#e1ded2', 0.62, 0.0, None, 0, 0.06, 12.0, 0.0),
    'sign_dark':     ('#343b3f', 0.58, 0.0, None, 0, 0.06, 12.0, 0.0),
    'sign_red':      ('#a6483d', 0.60, 0.0, None, 0, 0.08, 12.0, 0.0),
    'sign_teal':     ('#4c7a7c', 0.60, 0.0, None, 0, 0.08, 12.0, 0.0),
    # emissive / underground
    'light_warm':    ('#ffe1a6', 0.4, 0.0, '#ffd28a', 5.0, 0.0, 1.0, 0.0),
    'light_cool':    ('#d7ecf2', 0.4, 0.0, '#cfe9f5', 4.0, 0.0, 1.0, 0.0),
    'light_orange':  ('#f0b273', 0.4, 0.0, '#ffb56a', 3.5, 0.0, 1.0, 0.0),
    'light_magenta': ('#d58ab1', 0.4, 0.0, '#ff8fc7', 3.0, 0.0, 1.0, 0.0),
    'light_blue':    ('#9cc0d6', 0.4, 0.0, '#8fcaff', 3.0, 0.0, 1.0, 0.0),
    'light_white':   ('#e9e7de', 0.4, 0.0, '#fff4dd', 4.5, 0.0, 1.0, 0.0),
    'glow_kobu':     ('#ffc27a', 0.4, 0.0, '#ffb45a', 7.0, 0.0, 1.0, 0.0),
    'ug_floor':      ('#9b978d', 0.80, 0.0, None, 0, 0.18, 8.0, 0.04),
    'ug_wall':       ('#3a3f43', 0.85, 0.0, None, 0, 0.18, 8.0, 0.04),
    'ug_tunnel':     ('#16191c', 0.95, 0.0, None, 0, 0.05, 8.0, 0.0),
    'ug_column':     ('#c2bbab', 0.82, 0.0, None, 0, 0.16, 8.0, 0.04),
    'ug_shop_a':     ('#be9a5e', 0.70, 0.0, None, 0, 0.14, 8.0, 0.03),
    'ug_shop_b':     ('#5f8682', 0.70, 0.0, None, 0, 0.14, 8.0, 0.03),
    'ug_shop_c':     ('#a85a4c', 0.70, 0.0, None, 0, 0.14, 8.0, 0.03),
    'ug_shop_d':     ('#c9bea6', 0.70, 0.0, None, 0, 0.14, 8.0, 0.03),
}


def make_mat(name, hx, rough=0.8, metal=0.0, emit_hex=None, emit_strength=0.0,
             grain=0.2, noise_scale=5.0, bump=0.06):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = nodes.get('Principled BSDF')
    col = hex_lin(hx)
    bsdf.inputs['Base Color'].default_value = (*col, 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.35 if metal > 0.2 else 0.5
    if emit_hex:
        bsdf.inputs['Emission Color'].default_value = (*hex_lin(emit_hex), 1.0)
        bsdf.inputs['Emission Strength'].default_value = emit_strength
    if grain > 0.0:
        tc = nodes.new('ShaderNodeTexCoord')
        tc.location = (-620, 60)
        noise = nodes.new('ShaderNodeTexNoise')
        noise.location = (-420, 60)
        noise.inputs['Scale'].default_value = noise_scale
        noise.inputs['Detail'].default_value = 2.0
        noise.inputs['Roughness'].default_value = 0.62
        ramp = nodes.new('ShaderNodeValToRGB')
        ramp.location = (-230, 100)
        e0, e1 = ramp.color_ramp.elements[0], ramp.color_ramp.elements[1]
        e0.position, e1.position = 0.30, 0.72
        e0.color = (*(max(0.0, c * (1.0 - grain * 0.62)) for c in col), 1.0)
        e1.color = (*(min(1.0, c * (1.0 + grain * 0.50)) for c in col), 1.0)
        links.new(tc.outputs['Generated'], noise.inputs['Vector'])
        links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
        links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
        if bump > 0.0:
            bmp = nodes.new('ShaderNodeBump')
            bmp.location = (-230, -220)
            bmp.inputs['Strength'].default_value = bump
            bmp.inputs['Distance'].default_value = 0.025
            links.new(noise.outputs['Fac'], bmp.inputs['Height'])
            links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    return m


def init_materials():
    MATS.clear()
    for name, args in MAT_DEFS.items():
        MATS[name] = make_mat(name, *args)


# ----------------------------------------------------------------------------
# Procedural low-poly mesh builder
# ----------------------------------------------------------------------------
class MeshBuilder:
    """Accumulates primitives into one mesh with per-face material slots."""
    __slots__ = ('v', 'f', 'mi', 'mats', 'midx')

    def __init__(self):
        self.v = []
        self.f = []
        self.mi = []
        self.mats = []
        self.midx = {}

    def _mi(self, mat):
        if mat not in self.midx:
            self.midx[mat] = len(self.mats)
            self.mats.append(mat)
        return self.midx[mat]

    def _addf(self, idxs, mat):
        self.f.append(tuple(idxs))
        self.mi.append(self._mi(mat))

    def box(self, x0, x1, y0, y1, z0, z1, mat):
        if x1 < x0: x0, x1 = x1, x0
        if y1 < y0: y0, y1 = y1, y0
        if z1 < z0: z0, z1 = z1, z0
        b = len(self.v)
        self.v.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                       (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
        for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                  (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self._addf([b + i for i in q], mat)

    def cbox(self, cx, cy, z0, sx, sy, sz, mat, rot=0.0):
        self.obox(cx, cy, z0, sx, sy, sz, mat, rot)

    def obox(self, cx, cy, z0, sx, sy, sz, mat, rot=0.0, zc=None):
        """Oriented box. z0 = bottom (or zc = centre if zc is not None)."""
        if zc is not None:
            zz = zc - sz * 0.5
        else:
            zz = z0
        c, s = math.cos(rot), math.sin(rot)
        hx, hy = sx * 0.5, sy * 0.5
        base = len(self.v)
        for (lx, ly, lz) in [(-hx, -hy, zz), (hx, -hy, zz), (hx, hy, zz), (-hx, hy, zz),
                             (-hx, -hy, zz + sz), (hx, -hy, zz + sz), (hx, hy, zz + sz), (-hx, hy, zz + sz)]:
            self.v.append((cx + lx * c - ly * s, cy + lx * s + ly * c, lz))
        for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                  (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self._addf([base + i for i in q], mat)

    def quad(self, pts, mat):
        b = len(self.v)
        self.v.extend(pts)
        self._addf([b, b + 1, b + 2, b + 3], mat)

    def tri(self, pts, mat):
        b = len(self.v)
        self.v.extend(pts)
        self._addf([b, b + 1, b + 2], mat)


# Roof and other primitive builders (attached to MeshBuilder below).
def _mb_gable(self, x0, x1, y0, y1, zb, rh, mateave, matgable, ridge='y', ov=0.10, ovy=0.08):
    xm = (x0 + x1) * 0.5
    ym = (y0 + y1) * 0.5
    zr = zb + rh
    if ridge == 'y':
        A = (x0 - ov, y0 - ovy, zb); B = (x1 + ov, y0 - ovy, zb)
        C = (x1 + ov, y1 + ovy, zb); D = (x0 - ov, y1 + ovy, zb)
        R0 = (xm, y0 - ovy, zr); R1 = (xm, y1 + ovy, zr)
        # west slope (A,D,R1,R0) normal up/west ; CCW seen from outside
        b = len(self.v); self.v.extend([A, D, R1, R0]); self._addf([b, b + 1, b + 2, b + 3], mateave)
        # east slope
        b = len(self.v); self.v.extend([C, B, R0, R1]); self._addf([b, b + 1, b + 2, b + 3], mateave)
        # gable triangles at y0 / y1
        b = len(self.v); self.v.extend([(x0, y0, zb), (x1, y0, zb), (xm, y0, zr)]); self._addf([b, b + 1, b + 2], matgable)
        b = len(self.v); self.v.extend([(x1, y1, zb), (x0, y1, zb), (xm, y1, zr)]); self._addf([b, b + 1, b + 2], matgable)
    else:
        A = (x0 - ov, y0 - ovy, zb); B = (x1 + ov, y0 - ovy, zb)
        C = (x1 + ov, y1 + ovy, zb); D = (x0 - ov, y1 + ovy, zb)
        R0 = (x0 - ov, ym, zr); R1 = (x1 + ov, ym, zr)
        # south slope
        b = len(self.v); self.v.extend([A, B, R1, R0]); self._addf([b, b + 1, b + 2, b + 3], mateave)
        # north slope
        b = len(self.v); self.v.extend([C, D, R0, R1]); self._addf([b, b + 1, b + 2, b + 3], mateave)
        # gable triangles at x0 / x1
        b = len(self.v); self.v.extend([(x0, y1, zb), (x0, y0, zb), (x0, ym, zr)]); self._addf([b, b + 1, b + 2], matgable)
        b = len(self.v); self.v.extend([(x1, y0, zb), (x1, y1, zb), (x1, ym, zr)]); self._addf([b, b + 1, b + 2], matgable)


def _mb_hip(self, x0, x1, y0, y1, zb, rh, mat, inset=0.35, ridge='y'):
    xm, ym, zr = (x0 + x1) * 0.5, (y0 + y1) * 0.5, zb + rh
    if ridge == 'y':
        ins = min(inset, (y1 - y0) * 0.45)
        R0 = (xm, y0 + ins, zr); R1 = (xm, y1 - ins, zr)
        A = (x0, y0, zb); B = (x1, y0, zb); C = (x1, y1, zb); D = (x0, y1, zb)
        b = len(self.v); self.v.extend([A, D, R1, R0]); self._addf([b, b + 1, b + 2, b + 3], mat)
        b = len(self.v); self.v.extend([C, B, R0, R1]); self._addf([b, b + 1, b + 2, b + 3], mat)
        b = len(self.v); self.v.extend([B, A, R0]); self._addf([b, b + 1, b + 2], mat)
        b = len(self.v); self.v.extend([D, C, R1]); self._addf([b, b + 1, b + 2], mat)
    else:
        ins = min(inset, (x1 - x0) * 0.45)
        R0 = (x0 + ins, ym, zr); R1 = (x1 - ins, ym, zr)
        A = (x0, y0, zb); B = (x1, y0, zb); C = (x1, y1, zb); D = (x0, y1, zb)
        b = len(self.v); self.v.extend([A, B, R1, R0]); self._addf([b, b + 1, b + 2, b + 3], mat)
        b = len(self.v); self.v.extend([C, D, R0, R1]); self._addf([b, b + 1, b + 2, b + 3], mat)
        b = len(self.v); self.v.extend([B, C, R1]); self._addf([b, b + 1, b + 2], mat)
        b = len(self.v); self.v.extend([D, A, R0]); self._addf([b, b + 1, b + 2], mat)


def _mb_cyl_z(self, cx, cy, z0, r, h, mat, seg=8, r_top=None, cap=True):
    if r_top is None:
        r_top = r
    b = len(self.v)
    for i in range(seg):
        a = 2 * math.pi * i / seg
        self.v.append((cx + r * math.cos(a), cy + r * math.sin(a), z0))
    for i in range(seg):
        a = 2 * math.pi * i / seg
        self.v.append((cx + r_top * math.cos(a), cy + r_top * math.sin(a), z0 + h))
    for i in range(seg):
        j = (i + 1) % seg
        self._addf([b + i, b + j, b + seg + j, b + seg + i], mat)
    if cap:
        self._addf([b + seg + i for i in range(seg)], mat)
        self._addf([b + i for i in reversed(range(seg))], mat)


def _mb_cyl_x(self, cx, cy, cz, r, length, mat, seg=10):
    """Cylinder along X, centred at (cx,cy,cz)."""
    b = len(self.v)
    for s in (-0.5, 0.5):
        for i in range(seg):
            a = 2 * math.pi * i / seg
            self.v.append((cx + s * length, cy + r * math.cos(a), cz + r * math.sin(a)))
    for i in range(seg):
        j = (i + 1) % seg
        self._addf([b + i, b + j, b + seg + j, b + seg + i], mat)
    self._addf([b + seg + i for i in range(seg)], mat)
    self._addf([b + i for i in reversed(range(seg))], mat)


def _mb_cyl_y(self, cx, cy, cz, r, length, mat, seg=10):
    """Cylinder along Y, centred at (cx,cy,cz)."""
    b = len(self.v)
    for s in (-0.5, 0.5):
        for i in range(seg):
            a = 2 * math.pi * i / seg
            self.v.append((cx + r * math.cos(a), cy + s * length, cz + r * math.sin(a)))
    for i in range(seg):
        j = (i + 1) % seg
        self._addf([b + i, b + j, b + seg + j, b + seg + i], mat)
    self._addf([b + seg + i for i in range(seg)], mat)
    self._addf([b + i for i in reversed(range(seg))], mat)


def _mb_ellipsoid(self, cx, cy, cz, rx, ry, rz, mat, seg=8, rings=5):
    b = len(self.v)
    # bottom pole + rings + top pole
    self.v.append((cx, cy, cz - rz))
    for r in range(1, rings):
        phi = math.pi * r / rings
        z = cz - rz * math.cos(phi)
        rr = math.sin(phi)
        for i in range(seg):
            a = 2 * math.pi * i / seg
            self.v.append((cx + rx * rr * math.cos(a), cy + ry * rr * math.sin(a), z))
    self.v.append((cx, cy, cz + rz))
    top = len(self.v) - 1
    # bottom fan
    for i in range(seg):
        j = (i + 1) % seg
        self._addf([b, b + 1 + j, b + 1 + i], mat)
    # bands
    for r in range(rings - 2):
        base0 = b + 1 + r * seg
        base1 = base0 + seg
        for i in range(seg):
            j = (i + 1) % seg
            self._addf([base0 + i, base0 + j, base1 + j, base1 + i], mat)
    # top fan
    last = b + 1 + (rings - 2) * seg
    for i in range(seg):
        j = (i + 1) % seg
        self._addf([last + i, last + j, top], mat)


def _mb_loft_ellipse(self, cx, cy, z0, z1, rx0, ry0, rx1, ry1, mat, seg=12, cap=True, mid=None):
    """Loft between elliptical rings. mid: optional list of (t, rx, ry) profile points."""
    profile = [(0.0, rx0, ry0), (1.0, rx1, ry1)] if mid is None else mid
    b = len(self.v)
    for (t, rx, ry) in profile:
        z = z0 + (z1 - z0) * t
        for i in range(seg):
            a = 2 * math.pi * i / seg
            self.v.append((cx + rx * math.cos(a), cy + ry * math.sin(a), z))
    for k in range(len(profile) - 1):
        r0 = b + k * seg
        r1 = r0 + seg
        for i in range(seg):
            j = (i + 1) % seg
            self._addf([r0 + i, r0 + j, r1 + j, r1 + i], mat)
    if cap:
        self._addf([b + (len(profile) - 1) * seg + i for i in range(seg)], mat)
        self._addf([b + i for i in reversed(range(seg))], mat)


def _mb_ring(self, cx, cy, z, r_in, r_out, mat, seg=24, thick=0.03):
    b = len(self.v)
    for i in range(seg):
        a = 2 * math.pi * i / seg
        ca, sa = math.cos(a), math.sin(a)
        self.v.extend([(cx + r_in * ca, cy + r_in * sa, z), (cx + r_out * ca, cy + r_out * sa, z),
                       (cx + r_out * ca, cy + r_out * sa, z + thick), (cx + r_in * ca, cy + r_in * sa, z + thick)])
    for i in range(seg):
        j = (i + 1) % seg
        a0, a1 = b + i * 4, b + j * 4
        self._addf([a0 + 2, a1 + 2, a1 + 3, a0 + 3], mat)       # top
        self._addf([a0 + 1, a1 + 1, a1 + 2, a0 + 2], mat)       # outer
        self._addf([a0, a0 + 3, a1 + 3, a1], mat)               # inner
        self._addf([a0, a1, a1 + 1, a0 + 1], mat)               # bottom


def _mb_slanted_box(self, p_bottom, p_top, width, thick, mat):
    """A sloped slab from p_bottom to p_top (centre line), width along Y, thick along X."""
    x0, y0, z0 = p_bottom
    x1, y1, z1 = p_top
    dx, dz = x1 - x0, z1 - z0
    ln = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / ln, dx / ln
    hw, ht = width * 0.5, thick * 0.5
    pts = []
    for (px, py, pz) in ((x0, y0, z0), (x1, y1, z1)):
        for (sx, sy) in ((-ht, -hw), (ht, -hw), (ht, hw), (-ht, hw)):
            pts.append((px + nx * sx, py + sy, pz + nz * sx))
    b = len(self.v); self.v.extend(pts)
    # 0..3 bottom quad, 4..7 top quad
    for q in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        self._addf([b + i for i in q], mat)


MeshBuilder.gable = _mb_gable
MeshBuilder.hip = _mb_hip
MeshBuilder.cyl_z = _mb_cyl_z
MeshBuilder.cyl_x = _mb_cyl_x
MeshBuilder.cyl_y = _mb_cyl_y
MeshBuilder.ellipsoid = _mb_ellipsoid
MeshBuilder.loft_ellipse = _mb_loft_ellipse
MeshBuilder.ring = _mb_ring
MeshBuilder.slanted = _mb_slanted_box


def mb_to_mesh(mb, name):
    me = bpy.data.meshes.new(name + '_mesh')
    me.from_pydata(mb.v, [], mb.f)
    for mname in mb.mats:
        me.materials.append(MATS[mname])
    if len(mb.mi) == len(me.polygons):
        me.polygons.foreach_set('material_index', mb.mi)
    me.update()
    return me


# ----------------------------------------------------------------------------
# Scene / object helpers and animation
# ----------------------------------------------------------------------------
SCENE = None


def get_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        SCENE.collection.children.link(col)
    return col


def set_fcurve_interp(idblock, interp, auto_clamped=False):
    ad = getattr(idblock, 'animation_data', None)
    if not ad or not ad.action:
        return
    try:
        fcurves = ad.action.fcurves
    except Exception:
        return
    for fc in fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = interp
            if auto_clamped:
                kp.handle_left_type = 'AUTO_CLAMPED'
                kp.handle_right_type = 'AUTO_CLAMPED'
        fc.update()


def add_bevel(obj, width=0.03, segments=1):
    mod = obj.modifiers.new('SoftEdges', 'BEVEL')
    mod.width = width
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    mod.angle_limit = math.radians(38)
    mod.miter_outer = 'MITER_ARC'


def key_axis(obj, index, keys, interp='BEZIER', auto_clamped=True):
    """keys: list of (frame, value). Sets one location axis."""
    for fr, val in keys:
        obj.location[index] = val
        obj.keyframe_insert(data_path='location', index=index, frame=fr)
    # only modify the fcurve for this axis
    ad = obj.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path == 'location' and fc.array_index == index:
                for kp in fc.keyframe_points:
                    kp.interpolation = interp
                    if auto_clamped and interp == 'BEZIER':
                        kp.handle_left_type = 'AUTO_CLAMPED'
                        kp.handle_right_type = 'AUTO_CLAMPED'
                fc.update()


def key_scale(obj, keys, interp='BEZIER'):
    """keys: list of (frame, (sx,sy,sz))."""
    for fr, sc in keys:
        obj.scale = sc
        obj.keyframe_insert(data_path='scale', frame=fr)
    ad = obj.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path == 'scale':
                for kp in fc.keyframe_points:
                    kp.interpolation = interp
                    if interp == 'BEZIER':
                        kp.handle_left_type = 'AUTO_CLAMPED'
                        kp.handle_right_type = 'AUTO_CLAMPED'
                fc.update()


class Era:
    """One historical period: its own collection, root empty and animation set."""

    def __init__(self, key, label, ranges, cut_start_for_pops=None):
        self.key = key
        self.label = label
        self.ranges = ranges                      # active (first,last) frame ranges
        self.col = get_collection(label)
        self.root = bpy.data.objects.new('ROOT_' + key, None)
        self.root.empty_display_type = 'PLAIN_AXES'
        self.root.empty_display_size = 0.5
        self.col.objects.link(self.root)
        self.root.location = (0, 0, 0)
        self.scale_anims = []                     # (obj, birth_s, dur, style, target, instant)
        self.cut_start = cut_start_for_pops if cut_start_for_pops is not None else ranges[0][0]
        self.objects = []

    def add(self, name, mb, loc=(0, 0, 0), rot_z=0.0, scale=(1, 1, 1), instant=False,
            birth=0.0, dur=0.55, style='uniform', bevel=0.0, bevel_seg=1, mat_override=None):
        mesh = mb_to_mesh(mb, f'{self.key}__{name}')
        obj = bpy.data.objects.new(f'{self.key}__{name}', mesh)
        self.col.objects.link(obj)
        obj.parent = self.root
        obj.location = loc
        obj.rotation_euler[2] = rot_z
        obj.scale = scale
        if bevel > 0.0:
            add_bevel(obj, bevel, bevel_seg)
        self.objects.append(obj)
        if not instant:
            self.scale_anims.append((obj, birth, dur, style, scale))
        return obj

    def add_instance(self, name, mesh, loc=(0, 0, 0), rot_z=0.0, scale=(1, 1, 1), instant=False,
                     birth=0.0, dur=0.55, style='uniform'):
        obj = bpy.data.objects.new(f'{self.key}__{name}', mesh)
        self.col.objects.link(obj)
        obj.parent = self.root
        obj.location = loc
        obj.rotation_euler[2] = rot_z
        obj.scale = scale
        self.objects.append(obj)
        if not instant:
            self.scale_anims.append((obj, birth, dur, style, scale))
        return obj

    def add_empty(self, name, loc=(0, 0, 0), rot_z=0.0):
        obj = bpy.data.objects.new(f'{self.key}__{name}', None)
        obj.empty_display_size = 0.25
        self.col.objects.link(obj)
        obj.parent = self.root
        obj.location = loc
        obj.rotation_euler[2] = rot_z
        self.objects.append(obj)
        return obj

    def finalize(self):
        fs = self.cut_start
        for (obj, birth_s, dur_s, style, target) in self.scale_anims:
            if style == 'none':
                obj.scale = target
                continue
            f0 = fs - 1
            fb = max(fs, fs + int(round(birth_s * FPS)))
            dur_f = max(2, int(round(dur_s * FPS)))
            fm = fb + max(1, int(round(dur_f * 0.62)))
            fe = fb + dur_f
            if style == 'uniform':
                z = (0.001, 0.001, 0.001); m = (1.055, 1.055, 1.055); o = (1.0, 1.0, 1.0)
            elif style == 'grow_x':
                z = (0.001, 1.0, 1.0); m = (1.015, 1.0, 1.0); o = (1.0, 1.0, 1.0)
            elif style == 'grow_y':
                z = (1.0, 0.001, 1.0); m = (1.0, 1.015, 1.0); o = (1.0, 1.0, 1.0)
            elif style == 'grow_xy':
                z = (0.001, 0.001, 1.0); m = (1.03, 1.03, 1.0); o = (1.0, 1.0, 1.0)
            elif style == 'grow_z':
                z = (1.0, 1.0, 0.001); m = (1.0, 1.0, 1.025); o = (1.0, 1.0, 1.0)
            else:
                z = (0.001, 0.001, 0.001); m = (1.055, 1.055, 1.055); o = (1.0, 1.0, 1.0)
            keys = [(f0, tuple(z[i] * target[i] for i in range(3))),
                    (fb, tuple(z[i] * target[i] for i in range(3))),
                    (fm, tuple(m[i] * target[i] for i in range(3))),
                    (fe, tuple(o[i] * target[i] for i in range(3)))]
            key_scale(obj, keys, interp='BEZIER')
        # root visibility: constant keys, hidden below the table outside active ranges
        self.root.location = (0, 0, HIDDEN_Z)
        keys = []
        # always hide at frame 1 if the first range starts later
        if self.ranges[0][0] > 1:
            keys.append((1, HIDDEN_Z))
        else:
            keys.append((1, 0.0))
        for (a, b) in self.ranges:
            if a > 1:
                keys.append((a - 1, HIDDEN_Z))
                keys.append((a, 0.0))
            else:
                keys.append((a, 0.0))
            keys.append((b + 1, HIDDEN_Z))
        # dedupe / sort
        clean = []
        for fr, z in sorted(keys, key=lambda k: k[0]):
            if clean and clean[-1][0] == fr:
                clean[-1] = (fr, z)
            else:
                clean.append((fr, z))
        # smooth corners: make sure boundaries are exact (constant interpolation does this)
        for fr, z in clean:
            self.root.location.z = z
            self.root.keyframe_insert(data_path='location', index=2, frame=fr)
        set_fcurve_interp(self.root, 'CONSTANT')


# ----------------------------------------------------------------------------
# Basic mesh factories: houses, blocks, towers
# ----------------------------------------------------------------------------
def facade_windows(mb, x0, x1, y0, y1, zlo, zhi, cols, rows, win_mat='window_dark', lit_mat=None,
                   lit_frac=0.0, rng=None, trim_mat=None, wfrac=0.60, hfrac=0.55, sides='SNEW',
                   ground_offset=0.0):
    """Adds simple window quads to the four sides of an axis-aligned box."""
    zlo = zlo + ground_offset
    if zhi - zlo <= 0.05:
        return
    ch = (zhi - zlo) / rows
    for side in sides:
        if side in ('S', 'N'):
            a0, a1 = x0, x1
            n = cols
            cw = (a1 - a0) / n
            ww, wh = cw * wfrac, ch * hfrac
            yfix = y0 if side == 'S' else y1
            sgn = -1.0 if side == 'S' else 1.0
            for r in range(rows):
                zc = zlo + (r + 0.5) * ch
                for c in range(n):
                    xc = a0 + (c + 0.5) * cw
                    mat = win_mat
                    if lit_mat and rng is not None and rng.random() < lit_frac:
                        mat = lit_mat
                    xx0, xx1 = xc - ww * 0.5, xc + ww * 0.5
                    yy = yfix + sgn * 0.012
                    if trim_mat:
                        mb.quad([(xx0 - .025, yy, zc - wh * .5 - .025), (xx1 + .025, yy, zc - wh * .5 - .025),
                                 (xx1 + .025, yy, zc + wh * .5 + .025), (xx0 - .025, yy, zc + wh * .5 + .025)], trim_mat)
                        yy2 = yfix + sgn * 0.016
                    else:
                        yy2 = yy
                    pts = [(xx0, yy2, zc - wh * .5), (xx1, yy2, zc - wh * .5), (xx1, yy2, zc + wh * .5), (xx0, yy2, zc + wh * .5)]
                    if side == 'N':
                        pts = [pts[1], pts[0], pts[3], pts[2]]
                    mb.quad(pts, mat)
        else:
            a0, a1 = y0, y1
            n = cols
            cw = (a1 - a0) / n
            ww, wh = cw * wfrac, ch * hfrac
            xfix = x1 if side == 'E' else x0
            sgn = 1.0 if side == 'E' else -1.0
            for r in range(rows):
                zc = zlo + (r + 0.5) * ch
                for c in range(n):
                    yc = a0 + (c + 0.5) * cw
                    mat = win_mat
                    if lit_mat and rng is not None and rng.random() < lit_frac:
                        mat = lit_mat
                    yy0, yy1 = yc - ww * 0.5, yc + ww * 0.5
                    xx = xfix + sgn * 0.012
                    if trim_mat:
                        mb.quad([(xx, yy0 - .025, zc - wh * .5 - .025), (xx, yy0 - .025, zc + wh * .5 + .025),
                                 (xx, yy1 + .025, zc + wh * .5 + .025), (xx, yy1 + .025, zc - wh * .5 - .025)], trim_mat)
                        xx2 = xfix + sgn * 0.016
                    else:
                        xx2 = xx
                    pts = [(xx2, yy0, zc - wh * .5), (xx2, yy0, zc + wh * .5), (xx2, yy1, zc + wh * .5), (xx2, yy1, zc - wh * .5)]
                    if side == 'W':
                        pts = [pts[3], pts[2], pts[1], pts[0]]
                    mb.quad(pts, mat)


def make_house_mb(wall='plaster_cream', roof='roof_brown', trim='timber_dark', w=1.0, d=1.2, h=0.62,
                  rh=0.44, ridge='y', two_story=False, farm=False, awning=None, chimney=False,
                  win_mat='window_dark', stone_base=True, door=True):
    mb = MeshBuilder()
    x0, x1, y0, y1 = -w / 2, w / 2, -d / 2, d / 2
    if stone_base:
        mb.box(x0 - .04, x1 + .04, y0 - .04, y1 + .04, 0.0, 0.07, 'stone_gray' if farm else 'concrete_dark')
    zb = 0.06
    mb.box(x0, x1, y0, y1, zb, h, wall)
    # timber framing for farmhouses / shops
    if trim:
        t = 0.055
        for (cx, cy) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            mb.box(cx - t / 2, cx + t / 2, cy - t / 2, cy + t / 2, zb, h + 0.02, trim)
        for zz in (zb + 0.01, h - 0.07):
            for yy in (y0 - .012, y1 - .012):
                mb.box(x0 - .012, x1 + .012, yy, yy + .024, zz, zz + t, trim)
            for xx in (x0 - .012, x1 - .012):
                mb.box(xx, xx + .024, y0 - .012, y1 + .012, zz, zz + t, trim)
        # horizontal mid beam on front/back for 2-storey
        if two_story:
            zm = zb + (h - zb) * 0.52
            for yy in (y0 - .012, y1 - .012):
                mb.box(x0 - .012, x1 + .012, yy, yy + .024, zm, zm + t * 0.8, trim)
    # roof
    mb.gable(x0, x1, y0, y1, h, rh, roof, wall, ridge=ridge, ov=0.11, ovy=0.09)
    # ridge cap
    if ridge == 'y':
        mb.box(-0.055, 0.055, y0 - 0.10, y1 + 0.10, h + rh - 0.02, h + rh + 0.045, roof if roof != 'roof_thatch' else 'timber_dark')
    else:
        mb.box(x0 - 0.10, x1 + 0.10, -0.055, 0.055, h + rh - 0.02, h + rh + 0.045, roof if roof != 'roof_thatch' else 'timber_dark')
    # windows (skip for farmhouses with just 1-2 small ones)
    storeys = 2 if two_story else 1
    zlo_win = zb + 0.10
    zhi_win = h - 0.07
    if farm:
        # two small south-facing windows and a door
        yfix = y0 - 0.016
        for xc in (-w * 0.24, w * 0.20):
            ww, wh = 0.17, 0.16
            zc = zb + 0.30
            pts = [(xc - ww / 2, yfix, zc - wh / 2), (xc + ww / 2, yfix, zc - wh / 2),
                   (xc + ww / 2, yfix, zc + wh / 2), (xc - ww / 2, yfix, zc + wh / 2)]
            mb.quad(pts, win_mat)
            for dx in (-ww / 2, ww / 2):
                mb.box(xc + dx - .012, xc + dx + .012, yfix - .005, y0 - .012, zc - wh / 2 - .015, zc + wh / 2 + .015, trim or 'timber_dark')
        # door
        if door:
            mb.box(-0.15, 0.01, y0 - 0.03, y0 - 0.005, zb, zb + 0.34, 'timber_dark')
    else:
        cols = max(1, int(round(w / 0.42)))
        cols = min(cols, 3)
        rows_upper = max(1, storeys)
        zband0 = zb + (h - zb) * (0.42 if two_story else 0.0)
        zband1 = h - 0.06
        rows = 2 if two_story else 1
        for side in ('S', 'N', 'E', 'W'):
            if side in ('S', 'N'):
                a0, a1, fixed, sgn = x0, x1, (y0 if side == 'S' else y1), (-1 if side == 'S' else 1)
            else:
                a0, a1, fixed, sgn = y0, y1, (x1 if side == 'E' else x0), (1 if side == 'E' else -1)
            nc = cols if side in ('S', 'N') else max(1, min(2, int(round(d / 0.55))))
            cw = (a1 - a0) / nc
            for r in range(rows):
                if rows == 1:
                    zc0, zc1 = zb + 0.14, h - 0.08
                else:
                    span = (h - zb - 0.08)
                    if r == 0:
                        zc0, zc1 = zb + span * 0.12, zb + span * 0.40
                    else:
                        zc0, zc1 = zb + span * 0.58, zb + span * 0.90
                wh = (zc1 - zc0) * 0.58
                for c in range(nc):
                    if side == 'S' and r == 0 and c == 0 and door and not two_story:
                        continue
                    cc = a0 + (c + 0.5) * cw
                    ww = min(0.26, cw * 0.52)
                    zc = (zc0 + zc1) * 0.5
                    if side in ('S', 'N'):
                        yy = fixed + sgn * 0.014
                        pts = [(cc - ww / 2, yy, zc - wh / 2), (cc + ww / 2, yy, zc - wh / 2),
                               (cc + ww / 2, yy, zc + wh / 2), (cc - ww / 2, yy, zc + wh / 2)]
                        if side == 'N':
                            pts = [pts[1], pts[0], pts[3], pts[2]]
                        mb.quad(pts, win_mat)
                    else:
                        xx = fixed + sgn * 0.014
                        pts = [(xx, cc - ww / 2, zc - wh / 2), (xx, cc - ww / 2, zc + wh / 2),
                               (xx, cc + ww / 2, zc + wh / 2), (xx, cc + ww / 2, zc - wh / 2)]
                        if side == 'W':
                            pts = [pts[3], pts[2], pts[1], pts[0]]
                        mb.quad(pts, win_mat)
        if door:
            mb.box(-0.15, 0.10, y0 - 0.03, y0 - 0.004, zb, zb + 0.36, trim or 'timber_dark')
            mb.box(-0.17, 0.12, y0 - 0.04, y0 - 0.03, zb + 0.36, zb + 0.40, trim or 'stone_gray')
    if awning:
        z_aw = 0.36 if not two_story else 0.42
        mb.obox(0.0, y0 - 0.10, z_aw, w * 0.9, 0.26, 0.045, awning, rot=0.0)
        mb.box(-w * 0.43, w * 0.43, y0 - 0.235, y0 - 0.21, z_aw - 0.03, z_aw, awning)
    if chimney:
        mb.box(w * 0.22, w * 0.22 + 0.12, d * 0.12, d * 0.12 + 0.12, h + 0.05, h + rh + 0.16, 'brick_dark')
    return mb


def make_block_mb(w=1.4, d=1.4, h=2.2, wall='bld_cream', win='window_dark', accent='roof_slate',
                  floors=4, cols_s=2, cols_e=2, rng=None, lit_frac=0.0, shopfront=True, roofbox=True,
                  roof_kind='flat', sign=False, base_mat='concrete_dark', window_trim=None, spire=False,
                  glass_band=False, crown=0.0, lit_mat='window_warm'):
    mb = MeshBuilder()
    lit_frac = lit_frac * 0.45
    x0, x1, y0, y1 = -w / 2, w / 2, -d / 2, d / 2
    # ground floor plinth
    g0 = 0.06
    gh = min(0.40, h * 0.25) if shopfront else 0.10
    mb.box(x0, x1, y0, y1, 0.02, g0, base_mat)
    mb.box(x0 - .035, x1 + .035, y0 - .035, y1 + .035, g0, g0 + gh * 0.62, accent if shopfront else wall)
    if shopfront:
        # shop windows (south and north)
        zc = g0 + gh * 0.36
        for side, yy, sgn in (('S', y0 - .037, -1), ('N', y1 + .037, 1)):
            n = max(1, cols_s)
            cw = w / n
            for c in range(n):
                xc = x0 + (c + .5) * cw
                ww = cw * .62
                pts = [(xc - ww / 2, yy + sgn * 0.006, zc - gh * .22), (xc + ww / 2, yy + sgn * 0.006, zc - gh * .22),
                       (xc + ww / 2, yy + sgn * 0.006, zc + gh * .22), (xc - ww / 2, yy + sgn * 0.006, zc + gh * .22)]
                if side == 'N':
                    pts = [pts[1], pts[0], pts[3], pts[2]]
                mb.quad(pts, 'glass_dark' if side == 'S' else win)
        # awning / fascia
        mb.box(x0 - .08, x1 + .08, y0 - .22, y0 - .02, g0 + gh * 0.72, g0 + gh * 0.86, accent)
        mb.box(x0 - .05, x1 + .05, y1 + .02, y1 + .16, g0 + gh * 0.72, g0 + gh * 0.86, accent)
    else:
        mb.box(x0, x1, y0, y1, g0, g0 + gh, wall)
    # main shaft
    mb.box(x0, x1, y0, y1, g0 + gh, h, wall)
    # vertical pilasters on corners for a crafted model look (subtle)
    pw = 0.07
    if wall not in ('tower_steel',):
        for (cx, cy) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            mb.box(cx - pw * .35, cx + pw * .35, cy - pw * .35, cy + pw * .35, g0 + gh, h, accent if not shopfront else wall)
    # windows above ground floor
    zlo = g0 + gh + 0.08
    if glass_band:
        # horizontal glazing bands
        bands = max(1, floors)
        for r in range(bands):
            z0 = zlo + (h - zlo - 0.07) * r / bands
            z1 = zlo + (h - zlo - 0.07) * (r + 1) / bands
            zc = (z0 + z1) * 0.5
            bh = (z1 - z0) * 0.55
            for side in ('S', 'N', 'E', 'W'):
                if side in ('S', 'N'):
                    yy = (y0 - .012) if side == 'S' else (y1 + .012)
                    pts = [(x0 + .06, yy, zc - bh / 2), (x1 - .06, yy, zc - bh / 2), (x1 - .06, yy, zc + bh / 2), (x0 + .06, yy, zc + bh / 2)]
                    if side == 'N':
                        pts = [pts[1], pts[0], pts[3], pts[2]]
                else:
                    xx = (x1 + .012) if side == 'E' else (x0 - .012)
                    pts = [(xx, y0 + .06, zc - bh / 2), (xx, y0 + .06, zc + bh / 2), (xx, y1 - .06, zc + bh / 2), (xx, y1 - .06, zc - bh / 2)]
                    if side == 'W':
                        pts = [pts[3], pts[2], pts[1], pts[0]]
                mb.quad(pts, win)
    else:
        facade_windows(mb, x0, x1, y0, y1, zlo, h - 0.07, cols_s, max(1, floors), win_mat=win, lit_mat=lit_mat if lit_frac > 0 else None,
                       lit_frac=lit_frac, rng=rng, trim_mat=window_trim, wfrac=0.58, hfrac=0.52)
    # roof / parapet
    if roof_kind == 'gable':
        mb.gable(x0, x1, y0, y1, h, 0.45 * d + 0.2, accent, wall, ridge='y', ov=0.09, ovy=0.07)
    else:
        # parapet rim
        ph = 0.11
        t = 0.07
        mb.box(x0 - .035, x1 + .035, y0 - .035, y0 + t, h, h + ph, accent)
        mb.box(x0 - .035, x1 + .035, y1 - t, y1 + .035, h, h + ph, accent)
        mb.box(x0 - .035, x0 + t, y0 - .035, y1 + .035, h, h + ph, accent)
        mb.box(x1 - t, x1 + .035, y0 - .035, y1 + .035, h, h + ph, accent)
        mb.box(x0 + t, x1 - t, y0 + t, y1 - t, h - 0.01, h + 0.02, 'roof_charcoal' if wall != 'bld_cream' else 'roof_slate')
        if roofbox:
            mb.box(-w * .22, w * .10, d * .12, d * .30, h + 0.02, h + 0.16, 'concrete_dark')
            mb.cyl_z(w * .22, -d * .16, h + 0.02, 0.13, 0.24, 'steel_dark', seg=8)
        if spire:
            mb.box(-.035, .035, -.035, .035, h + 0.02, h + 0.95, 'steel_dark')
        if crown > 0:
            # stepped setback crown
            cw, cd = w * .72, d * .72
            mb.box(-cw / 2, cw / 2, -cd / 2, cd / 2, h, h + crown * .55, wall)
            mb.box(-cw * .32, cw * .32, -cd * .32, cd * .32, h + crown * .55, h + crown, accent)
    if sign:
        # blank signboard frame (no Japanese text in 3D)
        mb.box(-w * .32, w * .32, y0 - .10, y0 - .04, h - .05, h + .28, 'sign_white')
        mb.box(-w * .28, w * .28, y0 - .115, y0 - .10, h - .01, h + .24, 'sign_teal')
    return mb


def make_tower_mb(w=1.4, d=1.4, h=11.0, wall='tower_blue', accent='tower_steel', win='window_blue',
                  style='slab', rng=None, lit_frac=0.16, lit_mat='window_warm', floors=None,
                  podium=True, podium_mat='podium_stone', crown=1.0, spire=True, top_mat=None, band_mat=None):
    """A stylised low-poly high-rise. style: slab, tiered, ellipse, twin, box60."""
    if rng is None:
        rng = random.Random(1)
    lit_frac = lit_frac * 0.45
    top_mat = top_mat or accent
    band_mat = band_mat or wall
    mb = MeshBuilder()
    x0, x1, y0, y1 = -w / 2, w / 2, -d / 2, d / 2
    ph = h * 0.13 if podium else 0.12
    if podium:
        px, py = w * 0.68, d * 0.68
        mb.box(-px, px, -py, py, 0.02, ph, podium_mat)
        # podium glazing band
        facade_windows(mb, -px, px, -py, py, 0.12, ph - 0.06, 3, 1, win_mat='glass_dark',
                       sides='SNEW', wfrac=0.80, hfrac=0.62)
        mb.box(-px - .03, px + .03, -py - .03, py + .03, ph - .05, ph + .05, accent)
    else:
        mb.box(x0, x1, y0, y1, 0.02, 0.18, accent)
    if style == 'ellipse':
        mb.loft_ellipse(0, 0, 0.0, h, w * .52, d * .52, w * .30, d * .30, wall, seg=16,
                        mid=[(0.0, w * .52, d * .52), (0.10, w * .50, d * .50), (0.45, w * .55, d * .55),
                             (0.78, w * .46, d * .46), (0.94, w * .34, d * .34), (1.0, w * .28, d * .28)])
        # horizontal floor bands
        for k in range(1, 16):
            t = k / 16.0
            # interpolate radius approximately from profile
            prof = [(0.0, .52), (.10, .50), (.45, .55), (.78, .46), (.94, .34), (1.0, .28)]
            rr = .5
            for i in range(len(prof) - 1):
                if prof[i][0] <= t <= prof[i + 1][0]:
                    f = (t - prof[i][0]) / (prof[i + 1][0] - prof[i][0])
                    rr = prof[i][1] + (prof[i + 1][1] - prof[i][1]) * f
                    break
            z = 0.02 + (h - .1) * t
            mb.loft_ellipse(0, 0, z, z + 0.035, w * rr + 0.025, d * rr + 0.025, w * rr + 0.025, d * rr + 0.025, band_mat, seg=16, cap=False)
        mb.loft_ellipse(0, 0, h - .04, h + .10, w * .28, d * .28, w * .22, d * .22, top_mat, seg=16)
        mb.box(-.035, .035, -.035, .035, h + .10, h + .55, accent)
        return mb
    # rectangular shafts
    zbase = ph if podium else 0.10
    if style == 'tiered':
        hs = [0.56, 0.26, 0.18]
        ws = [1.0, 0.82, 0.64]
        z = zbase
        for frac, sc in zip(hs, ws):
            hh = (h - zbase) * frac
            ww, dd = w * sc, d * sc
            mb.box(-ww / 2, ww / 2, -dd / 2, dd / 2, z, z + hh, wall)
            fl = max(6, int((hh / max(h, 0.1)) * (floors or int(h * 2.0))))
            facade_windows(mb, -ww / 2, ww / 2, -dd / 2, dd / 2, z + 0.08, z + hh - 0.07,
                           max(2, int(round(ww / 0.34))), fl, win_mat=win, lit_mat=lit_mat if lit_frac > 0 else None,
                           lit_frac=lit_frac, rng=rng, wfrac=0.64, hfrac=0.50)
            # thin corner bands / ledges
            mb.box(-ww / 2 - .035, ww / 2 + .035, -dd / 2 - .035, dd / 2 + .035, z + hh - .045, z + hh + .025, accent)
            z += hh
        mb.box(-w * .20, w * .20, -d * .20, d * .20, h, h + crown * .55, top_mat)
        if spire:
            mb.box(-.04, .04, -.04, .04, h + crown * .55, h + crown * .55 + 0.85, accent)
        return mb
    # slab / twin / box60
    ztop = h
    mb.box(-w / 2, w / 2, -d / 2, d / 2, zbase, ztop, wall)
    fl = floors or max(4, int((h - zbase) * 1.9))
    rows = max(3, int(round(fl)))
    cs = max(2, int(round(w / 0.32)))
    ce = max(2, int(round(d / 0.32)))
    # limit total rows for small buildings
    if style == 'box60':
        cs = max(2, int(round(w / 0.40)))
        ce = max(2, int(round(d / 0.40)))
        rows = max(2, int(round((h - zbase) / 0.46)))
        facade_windows(mb, -w / 2, w / 2, -d / 2, d / 2, zbase + 0.08, ztop - 0.06, cs, rows,
                       win_mat=win, lit_mat=lit_mat if lit_frac > 0 else None, lit_frac=lit_frac, rng=rng, wfrac=0.56, hfrac=0.50)
    else:
        # separate cols for S/N and E/W via two calls (same z range)
        facade_windows(mb, -w / 2, w / 2, -d / 2, d / 2, zbase + 0.08, ztop - 0.05, cs, rows,
                       win_mat=win, lit_mat=lit_mat if lit_frac > 0 else None, lit_frac=lit_frac, rng=rng,
                       wfrac=0.66, hfrac=0.48, sides='SN')
        facade_windows(mb, -w / 2, w / 2, -d / 2, d / 2, zbase + 0.08, ztop - 0.05, ce, rows,
                       win_mat=win, lit_mat=lit_mat if lit_frac > 0 else None, lit_frac=lit_frac, rng=rng,
                       wfrac=0.66, hfrac=0.48, sides='EW')
    # vertical spine / corner trim
    if style != 'box60':
        mb.box(-w / 2 - .035, -w / 2 + .045, -d / 2 - .035, d / 2 + .035, zbase, ztop, accent)
        mb.box(w / 2 - .045, w / 2 + .035, -d / 2 - .035, d / 2 + .035, zbase, ztop, accent)
        mb.box(-w / 2 - .035, w / 2 + .035, -d / 2 - .035, d / 2 + .035, ztop - .06, ztop + .04, accent)
    # crown / setbacks
    zc = ztop
    if crown > 0:
        cw = w * 0.70 if style != 'twin' else w * 0.76
        cd = d * 0.70 if style != 'twin' else d * 0.82
        ch = crown * 0.55
        mb.box(-cw / 2, cw / 2, -cd / 2, cd / 2, zc, zc + ch, band_mat)
        # crown windows as a dark band
        facade_windows(mb, -cw / 2, cw / 2, -cd / 2, cd / 2, zc + 0.06, zc + ch - 0.04, max(2, int(cw / .3)), 2,
                       win_mat=win, sides='SNEW', wfrac=0.72, hfrac=0.56)
        zc += ch
        mb.box(-cw * .45, cw * .45, -cd * .45, cd * .45, zc, zc + crown * .38, top_mat)
        mb.box(-cw * .24, cw * .24, -cd * .24, cd * .24, zc + crown * .38, zc + crown * .62, accent)
        zc += crown * .62
    if spire:
        mb.box(-.045, .045, -.045, .045, zc, zc + 0.95, accent)
        mb.box(-.02, .02, -.02, .02, zc + .95, zc + 1.25, accent)
    return mb


def make_cocoon_mb(w=1.35, d=1.35, h=10.8):
    return make_tower_mb(w=w, d=d, h=h, wall='tower_steel', accent='tower_white', win='window_blue',
                         style='ellipse', podium=False, spire=False, top_mat='tower_white', band_mat='tower_slate')


# ----------------------------------------------------------------------------
# Tracks, platforms, trains, cars, trees
# ----------------------------------------------------------------------------
def track_mb(points, gauge=0.31, ballast_w=0.60, ballast_mat='ballast_gray', tie_mat='tie_brown',
             stripe_mat=None, z=0.030, sleepers=True, tie_spacing=0.34, rail_mat='rail_steel',
             stripe=True, sleeper_scale=1.0):
    """Builds a track along a 2D polyline (world/local coordinates) in one mesh.
    Rail top is at z + .11."""
    mb = MeshBuilder()
    # cumulative segment info
    segs = []
    total = 0.0
    for i in range(len(points) - 1):
        p0, p1 = points[i], points[i + 1]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        ln = math.hypot(dx, dy)
        if ln < 1e-6:
            continue
        segs.append((p0, p1, ln, total, math.atan2(dy, dx)))
        total += ln
    for (p0, p1, ln, s0, ang) in segs:
        mx, my = (p0[0] + p1[0]) * .5, (p0[1] + p1[1]) * .5
        mb.obox(mx, my, z, ln + 0.02, ballast_w, 0.045, ballast_mat, rot=ang)
        # rails
        for off in (-gauge / 2, gauge / 2):
            ox, oy = -math.sin(ang) * off, math.cos(ang) * off
            mb.obox(mx + ox, my + oy, z + 0.060, ln + 0.02, 0.030, 0.050, rail_mat, rot=ang)
        # coloured route strips on the ballast shoulders
        if stripe and stripe_mat:
            for off in (-(ballast_w / 2 - 0.045), (ballast_w / 2 - 0.045)):
                ox, oy = -math.sin(ang) * off, math.cos(ang) * off
                mb.obox(mx + ox, my + oy, z + 0.044, ln + 0.02, 0.066, 0.022, stripe_mat, rot=ang)
    if sleepers:
        if total > tie_spacing * 0.5:
            n = max(1, int(total / tie_spacing))
            step = total / n
            s = step * 0.5
            while s < total - 0.01:
                # locate segment
                for (p0, p1, ln, s0, ang) in segs:
                    if s0 <= s <= s0 + ln:
                        t = (s - s0) / ln
                        px = p0[0] + (p1[0] - p0[0]) * t
                        py = p0[1] + (p1[1] - p0[1]) * t
                        mb.obox(px, py, z + 0.036, 0.070 * sleeper_scale, ballast_w * 0.86, 0.026, tie_mat, rot=ang)
                        break
                s += step
    return mb


def arc_points(cx, cy, r, a0, a1, n=14):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def platform_mb(xc, y0, y1, w, top=0.20, bottom=0.035, mat='platform', edge_mat='platform_yellow', edge=True):
    mb = MeshBuilder()
    mb.box(xc - w / 2, xc + w / 2, y0, y1, bottom, top, mat)
    if edge:
        ew = 0.045
        for xx in (xc - w / 2 + ew / 2, xc + w / 2 - ew / 2):
            mb.box(xx - ew / 2, xx + ew / 2, y0 + 0.06, y1 - 0.06, top, top + 0.008, edge_mat)
    return mb


def canopy_mb(xc, y0, y1, w, eave_z=1.38, rh=0.22, roof_mat='platform_roof', post_mat='steel_dark',
              post_xs=None, post_ys=None, base_z=0.20, ridge='y', thick_posts=0.06, glass_strip=False, valance=True):
    mb = MeshBuilder()
    x0, x1 = xc - w / 2, xc + w / 2
    mb.gable(x0, x1, y0, y1, eave_z, rh, roof_mat, roof_mat, ridge=ridge, ov=0.10, ovy=0.08)
    if valance:
        mb.box(x0 - .10, x0 - .06, y0 - .08, y1 + .08, eave_z - .10, eave_z + .01, roof_mat)
        mb.box(x1 + .06, x1 + .10, y0 - .08, y1 + .08, eave_z - .10, eave_z + .01, roof_mat)
    if glass_strip:
        mb.box(xc - 0.08, xc + 0.08, y0 + 0.08, y1 - 0.08, eave_z + rh - 0.005, eave_z + rh + 0.035, 'glass_light')
    if post_xs is None:
        post_xs = [x0 + 0.18, x1 - 0.18]
    if post_ys is None:
        n = max(2, int(round((y1 - y0) / 2.2)) + 1)
        post_ys = [y0 + (y1 - y0) * i / (n - 1) for i in range(n)]
    for px in post_xs:
        for py in post_ys:
            mb.box(px - thick_posts / 2, px + thick_posts / 2, py - thick_posts / 2, py + thick_posts / 2, base_z, eave_z, post_mat)
            # small bracket
            mb.box(px - thick_posts * .9, px + thick_posts * .9, py - thick_posts * .35, py + thick_posts * .35, eave_z - .07, eave_z, post_mat)
    return mb


def make_steam_train(route_band='route_nippon', loco='train_green', cab='train_green', car='train_cream',
                     car_lower='train_red', n_cars=2, accent='train_brass'):
    """Steam locomotive + tender + passenger cars. Local +Y is forward, z=0 at wheel bottom."""
    mb = MeshBuilder()
    loco_len = 1.55
    tender_len = 0.62
    car_len = 1.18
    gap = 0.075
    L = loco_len + gap + tender_len + gap + n_cars * car_len + (n_cars - 1) * gap
    front = L / 2
    lf = front - loco_len      # rear of loco
    # ---- locomotive ----
    mb.box(-0.25, 0.25, lf + 0.05, front - 0.05, 0.10, 0.23, 'train_under')
    # wheels (3 driving axles)
    for wy in (lf + 0.38, lf + 0.74, lf + 1.10):
        for wx in (-0.265, 0.265):
            mb.cyl_x(wx, wy, 0.155, 0.145, 0.055, 'train_black', seg=10)
            mb.cyl_x(wx * 1.02, wy, 0.155, 0.055, 0.070, accent, seg=8)
        mb.box(-0.24, 0.24, wy - 0.035, wy + 0.035, 0.13, 0.19, 'train_under')
    # boiler
    mb.cyl_y(0.0, lf + 0.70, 0.52, 0.205, 1.02, loco, seg=12)
    for by in (lf + 0.36, lf + 0.78, lf + 1.08):
        mb.cyl_y(0.0, by, 0.52, 0.218, 0.045, accent, seg=12)
    mb.cyl_y(0.0, front - 0.08, 0.52, 0.235, 0.07, 'train_black', seg=12)      # smokebox front
    mb.cyl_y(0.0, front - 0.045, 0.52, 0.10, 0.04, 'train_brass', seg=10)      # smokebox door boss
    # cab
    mb.box(-0.26, 0.26, lf + 0.0, lf + 0.42, 0.22, 0.90, cab)
    mb.box(-0.30, 0.30, lf - 0.04, lf + 0.46, 0.90, 0.955, 'train_black')
    # cab side windows
    for sx in (-0.262, 0.262):
        mb.box(min(sx, sx + 0.01), max(sx, sx + 0.01), lf + 0.10, lf + 0.33, 0.62, 0.82, 'window_dark')
    # roof over boiler front half
    mb.box(-0.20, 0.20, lf + 0.42, lf + 1.04, 0.70, 0.735, 'train_black')
    # chimney & dome
    cy = front - 0.23
    mb.cyl_z(0.0, cy, 0.68, 0.085, 0.25, 'train_black', seg=10, r_top=0.105)
    mb.cyl_z(0.0, cy, 0.93, 0.125, 0.045, 'train_black', seg=10)
    mb.cyl_z(0.0, lf + 0.64, 0.705, 0.075, 0.10, accent, seg=8, r_top=0.055)
    # headlamp & buffer beam
    mb.cyl_y(0.0, front - 0.01, 0.70, 0.060, 0.07, 'light_warm', seg=8)
    mb.box(-0.27, 0.27, front, front + 0.07, 0.13, 0.27, 'train_red')
    mb.box(-0.27, 0.27, front + 0.01, front + 0.025, 0.235, 0.32, 'sign_white')
    # cowcatcher (sloped wedge)
    mb.slanted((0.0, front + 0.01, 0.11), (0.0, front + 0.22, 0.26), 0.46, 0.06, 'train_black')
    # route band on loco cab side
    for sx in (-0.267, 0.267):
        mb.box(sx - .005, sx + .005, lf + 0.02, lf + 0.40, 0.34, 0.39, route_band)
    # ---- tender ----
    ty0 = lf - gap - tender_len
    ty1 = lf - gap
    mb.box(-0.24, 0.24, ty0, ty1, 0.12, 0.20, 'train_under')
    mb.box(-0.25, 0.25, ty0 + 0.02, ty1 - 0.02, 0.20, 0.64, 'train_black')
    mb.box(-0.235, 0.235, ty0 + 0.06, ty1 - 0.06, 0.64, 0.67, 'train_under')
    mb.ellipsoid(0, (ty0 + ty1) / 2, 0.67, 0.19, 0.22, 0.10, 'train_black', seg=8, rings=4)
    for wy in (ty0 + 0.20, ty0 + 0.44):
        for wx in (-0.255, 0.255):
            mb.cyl_x(wx, wy, 0.145, 0.135, 0.050, 'train_black', seg=10)
        mb.box(-0.225, 0.225, wy - 0.14, wy + 0.14, 0.09, 0.135, 'train_under')
    # ---- passenger cars ----
    y_hi = ty0 - gap
    for ci in range(n_cars):
        c1 = y_hi
        c0 = c1 - car_len
        cyc = (c0 + c1) / 2
        mb.box(-0.23, 0.23, c0 + 0.02, c1 - 0.02, 0.11, 0.21, 'train_under')
        mb.box(-0.245, 0.245, c0, c1, 0.21, 0.79, car)
        mb.box(-0.248, 0.248, c0, c1, 0.21, 0.37, car_lower)
        mb.box(-0.248, 0.248, c0, c1, 0.355, 0.39, route_band)
        # roof
        mb.box(-0.265, 0.265, c0 - 0.03, c1 + 0.03, 0.79, 0.82, 'roof_charcoal')
        mb.box(-0.19, 0.19, c0 + 0.04, c1 - 0.04, 0.82, 0.875, 'roof_slate')
        # end platforms & buffers
        for yy in (c0, c1):
            mb.box(-0.245, 0.245, yy - 0.02, yy + 0.02, 0.18, 0.78, 'train_under')
            for bx in (-0.16, 0.16):
                mb.cyl_y(bx, yy + (0.035 if yy == c1 else -0.035), 0.24, 0.035, 0.07, 'train_black', seg=8)
        # bogies
        for by in (c0 + 0.24, c1 - 0.24):
            mb.box(-0.22, 0.22, by - 0.12, by + 0.12, 0.055, 0.12, 'train_under')
            for wx in (-0.245, 0.245):
                mb.cyl_x(wx, by, 0.125, 0.115, 0.050, 'train_black', seg=10)
        # windows and doors on both sides
        for sx in (-0.250, 0.250):
            xa, xb = (sx - 0.008, sx + 0.008)
            for wi in range(4):
                wy = c0 + 0.16 + wi * 0.25
                mb.box(xa, xb, wy, wy + 0.17, 0.48, 0.71, 'window_dark')
            for dy in (c0 + 0.05, c1 - 0.17):
                mb.box(xa - 0.002 if sx < 0 else xa, xb + 0.002 if sx > 0 else xb, dy, dy + 0.12, 0.23, 0.78, 'timber_dark' if car_lower != 'train_green' else cab)
                mb.box(xa, xb, dy + 0.025, dy + 0.095, 0.54, 0.71, 'window_dark')
        y_hi = c0 - gap
    chimney = (0.0, cy, 0.97)
    return mb, L, chimney


def make_emu_mb(body='train_green', lower='train_cream', stripe='route_nippon', roof='roof_slate', n_cars=2,
                car_len=1.05, width=0.46, height=0.72, front_style='boxy'):
    """Early 20th-century electric multiple unit (stylised). +Y forward."""
    mb = MeshBuilder()
    gap = 0.08
    L = n_cars * car_len + (n_cars - 1) * gap
    front = L / 2
    y_hi = front
    hw = width / 2
    for ci in range(n_cars):
        c1, c0 = y_hi, y_hi - car_len
        cyc = (c0 + c1) / 2
        # underframe & bogies
        mb.box(-hw + .03, hw - .03, c0 + .03, c1 - .03, 0.10, 0.21, 'train_under')
        for by in (c0 + 0.24, c1 - 0.24):
            mb.box(-hw + .07, hw - .07, by - 0.12, by + 0.12, 0.055, 0.12, 'train_under')
            for wx in (-hw + .01, hw - .01):
                mb.cyl_x(wx, by, 0.125, 0.115, 0.045, 'train_black', seg=10)
        # body
        mb.box(-hw, hw, c0, c1, 0.21, 0.21 + height * .55, lower)
        mb.box(-hw, hw, c0, c1, 0.21 + height * .55, 0.21 + height, body)
        # belt stripe
        for sx in (-hw - .006, hw + .006):
            mb.box(sx - .006, sx + .006, c0 + .01, c1 - .01, 0.21 + height * .50, 0.21 + height * .57, stripe)
        # clerestory roof (two stepped boxes)
        zt = 0.21 + height
        mb.box(-hw - .03, hw + .03, c0 - .025, c1 + .025, zt - .02, zt + .045, roof)
        mb.box(-hw * .62, hw * .62, c0 + .06, c1 - .06, zt + .04, zt + .11, roof)
        # windows & doors
        nwin = max(3, int(car_len / 0.22))
        span = (car_len - 0.26) / nwin
        for sx in (-hw - .011, hw + .011):
            for wi in range(nwin):
                wy = c0 + 0.14 + wi * span
                mb.box(sx - .007, sx + .007, wy + .015, wy + span - .04, 0.21 + height * .64, 0.21 + height * .88, 'window_dark')
            for dy in (c0 + 0.025, c1 - 0.125):
                mb.box(sx - .009, sx + .009, dy, dy + 0.09, 0.22, zt - .03, 'timber_dark')
                mb.box(sx - .006, sx + .006, dy + .022, dy + .068, 0.21 + height * .60, 0.21 + height * .86, 'window_dark')
        # roof equipment
        mb.box(-hw * .38, hw * .38, cyc - .18, cyc + .18, zt + .10, zt + .17, 'train_roof')
        if ci == 0:
            # pantograph
            mb.box(-.02, .02, cyc - .22, cyc - .18, zt + .10, zt + .38, 'steel_dark')
            mb.box(-.16, .16, cyc - .24, cyc - .21, zt + .36, zt + .39, 'steel_dark')
            mb.box(-.25, .25, cyc - .05, cyc + .05, zt + .10, zt + .15, 'steel_dark')
        # front mask on leading car
        if ci == 0:
            mb.box(-hw + .02, hw - .02, c1, c1 + .035, 0.23, zt - .02, body)
            mb.box(-hw + .06, hw - .06, c1 + .035, c1 + .047, 0.21 + height * .62, 0.21 + height * .90, 'window_dark')
            mb.box(-hw + .05, hw - .05, c1, c1 + .045, 0.21 + height * .50, 0.21 + height * .56, stripe)
            mb.cyl_y(0.0, c1 + .045, 0.36, 0.045, 0.04, 'light_warm', seg=8)
            mb.box(-.22, .22, c1 + .035, c1 + .06, 0.12, 0.19, 'train_red')
            # cowcatcher-like pilot
            mb.slanted((0.0, c1 + .03, 0.09), (0.0, c1 + .15, 0.20), width * .75, 0.04, 'train_under')
        # rear end
        if ci == n_cars - 1:
            mb.box(-hw + .02, hw - .02, c0 - .035, c0, 0.23, zt - .02, body)
            mb.box(-hw + .06, hw - .06, c0 - .047, c0 - .035, 0.21 + height * .62, 0.21 + height * .90, 'window_dark')
        y_hi = c0 - gap
    return mb, L


def make_tram_mb(body='train_cream', lower='train_green', stripe='route_keio', roof='roof_slate', length=0.95, width=0.36, height=0.62):
    mb, _L = make_emu_mb(body=body, lower=lower, stripe=stripe, roof=roof, n_cars=1, car_len=length, width=width, height=height)
    return mb, length


def make_commuter_train(stripe='train_yamanote', body='train_silver', roof='train_roof', door='train_silver',
                        n_cars=4, car_len=1.12, width=0.36, height=0.46, era='modern'):
    """Modern / late-20th-century commuter EMU. +Y forward, z=0 at wheel bottom."""
    mb = MeshBuilder()
    gap = 0.065
    L = n_cars * car_len + (n_cars - 1) * gap
    front = L / 2
    hw = width / 2
    y_hi = front
    z0 = 0.10
    for ci in range(n_cars):
        c1, c0 = y_hi, y_hi - car_len
        cyc = (c0 + c1) / 2
        # bogies
        for by in (c0 + 0.20, c1 - 0.20):
            mb.box(-hw + .05, hw - .05, by - .12, by + .12, 0.035, 0.095, 'train_under')
            for wx in (-hw + .025, hw - .025):
                mb.cyl_x(wx, by, 0.105, 0.100, 0.045, 'train_black', seg=10)
        # underfloor equipment
        mb.box(-hw + .05, hw - .05, c0 + .12, c1 - .12, 0.06, z0, 'train_under')
        # body lower + upper
        mb.box(-hw, hw, c0, c1, z0, z0 + height * .52, body)
        mb.box(-hw, hw, c0, c1, z0 + height * .52, z0 + height, body)
        # roof rounded-ish with two steps
        zt = z0 + height
        mb.box(-hw - .015, hw + .015, c0 + .01, c1 - .01, zt, zt + .035, roof)
        mb.box(-hw * .72, hw * .72, c0 + .035, c1 - .035, zt + .032, zt + .078, roof)
        # coloured waist stripe
        for sx in (-hw - .007, hw + .007):
            mb.box(sx - .007, sx + .007, c0 + .015, c1 - .015, z0 + height * .42, z0 + height * .56, stripe)
            # continuous window band
            mb.box(sx - .006, sx + .006, c0 + .10, c1 - .10, z0 + height * .64, z0 + height * .86, 'window_dark')
            # doors (two per side per car), thin panels slightly outside
            for dy in (c0 + .12, c1 - .34):
                mb.box(sx - .011, sx + .011, dy, dy + 0.22, z0 + .035, zt - .025, door)
                mb.box(sx - .014, sx + .014, dy + .045, dy + .085, z0 + height * .62, z0 + height * .87, 'window_blue')
                mb.box(sx - .014, sx + .014, dy + .135, dy + .175, z0 + height * .62, z0 + height * .87, 'window_blue')
                mb.box(sx - .013, sx + .013, dy + .09, dy + .13, z0 + .06, z0 + .13, 'window_dark')
        # roof AC units
        mb.box(-hw * .55, hw * .55, cyc - .21, cyc + .02, zt + .075, zt + .125, 'train_roof')
        mb.box(-hw * .40, hw * .40, cyc + .08, cyc + .24, zt + .075, zt + .12, 'train_roof')
        # gangway ends
        for yy in (c0 - .012, c1 - .045):
            mb.box(-hw * .55, hw * .55, yy, yy + .057, z0 + .06, zt - .03, 'train_under')
        # front cab (leading car, +Y)
        if ci == 0:
            mb.box(-hw + .015, hw - .015, c1, c1 + .035, z0 + .01, zt - .02, body)
            mb.box(-hw + .05, hw - .05, c1 + .031, c1 + .046, z0 + height * .64, z0 + height * .86, 'window_dark')
            for sx in (-hw - .006, hw + .006):
                mb.box(sx - .006, sx + .006, c1 - .12, c1 + .03, z0 + height * .44, z0 + height * .56, stripe)
            for lx in (-hw + .075, hw - .075):
                mb.cyl_y(lx, c1 + .045, z0 + .13, 0.032, 0.03, 'light_warm', seg=8)
            mb.box(-hw + .03, hw - .03, c1 + .02, c1 + .05, 0.04, 0.095, 'train_under')
        # rear cab lights
        if ci == n_cars - 1:
            mb.box(-hw + .015, hw - .015, c0 - .032, c0, z0 + .01, zt - .02, body)
            mb.box(-hw + .05, hw - .05, c0 - .045, c0 - .03, z0 + height * .64, z0 + height * .86, 'window_dark')
            for lx in (-hw + .075, hw - .075):
                mb.cyl_y(lx, c0 - .04, z0 + .13, 0.026, 0.02, 'sign_red', seg=8)
        y_hi = c0 - gap
    return mb, L


def make_subway_train(stripe='train_metro', body='train_silver', n_cars=3, car_len=0.64, width=0.28, height=0.32):
    """Small cutaway subway train, built along +X (front +X), z=0 at rail top."""
    mb = MeshBuilder()
    gap = 0.035
    L = n_cars * car_len + (n_cars - 1) * gap
    x_left = -L / 2
    hw = width / 2
    for ci in range(n_cars):
        x0 = x_left + ci * (car_len + gap)
        x1 = x0 + car_len
        mb.box(x0 + .02, x1 - .02, -hw + .02, hw - .02, .03, .07, 'train_under')
        mb.box(x0, x1, -hw, hw, .07, .07 + height, body)
        mb.box(x0 + .015, x1 - .015, -hw - .008, hw + .008, .07 + height, .07 + height + .035, 'train_roof')
        # waist stripe (both sides, long axis X)
        for sy in (-hw - .006, hw + .006):
            mb.box(x0 + .015, x1 - .015, sy - .006, sy + .006, .07 + height * .42, .07 + height * .58, stripe)
            # windows
            for k in range(3):
                wx0 = x0 + .07 + k * (car_len - .12) / 3
                mb.box(wx0 + .025, wx0 + (car_len - .12) / 3 - .035, sy - .007, sy + .007, .07 + height * .62, .07 + height * .83, 'window_dark')
            # doors
            for dx in (x0 + .045, x1 - .12):
                mb.box(dx, dx + .075, sy - .010, sy + .010, .085, .07 + height - .03, stripe)
                mb.box(dx + .018, dx + .057, sy - .012, sy + .012, .07 + height * .62, .07 + height * .83, 'window_dark')
        # front face
        if ci == n_cars - 1:
            mb.box(x1, x1 + .028, -hw + .02, hw - .02, .085, .07 + height - .02, body)
            mb.box(x1 + .028, x1 + .040, -hw + .055, hw - .055, .07 + height * .58, .07 + height * .86, 'window_dark')
            for yy in (-hw + .07, hw - .07):
                mb.box(x1 + .028, x1 + .05, yy - .025, yy + .025, .11, .15, 'light_warm')
    return mb, L


def make_car_mb(color='car_white', kind='car', length=0.34, width=0.16):
    """Tiny road vehicle; +Y forward; z=0 at ground."""
    mb = MeshBuilder()
    hw = width / 2
    if kind == 'bus':
        length, width = 0.64, 0.21
        hw = width / 2
        mb.box(-hw, hw, -length / 2, length / 2, 0.035, 0.23, color)
        mb.box(-hw - .006, hw + .006, -length / 2 + .04, length / 2 - .04, 0.095, 0.20, 'window_dark')
        mb.box(-hw - .004, hw + .004, -length / 2 + .02, length / 2 - .02, 0.23, 0.255, 'bus_cream' if color != 'bus_cream' else 'bus_green')
        for wy in (-length * 0.28, length * 0.28):
            for wx in (-hw, hw):
                mb.cyl_x(wx, wy, 0.05, 0.05, 0.035, 'train_black', seg=8)
        return mb
    if kind == 'truck':
        length, width = 0.42, 0.17
        hw = width / 2
        mb.box(-hw, hw, -length / 2, 0.02, 0.035, 0.12, color)
        mb.box(-hw, hw, 0.02, length / 2, 0.035, 0.16, color)
        mb.box(-hw + .02, hw - .02, 0.07, length / 2 - .025, 0.10, 0.145, 'window_dark')
        mb.box(-hw - .004, hw + .004, -length / 2, -0.06, 0.12, 0.21, 'bus_cream')
        for wy in (-length * .28, length * .28):
            for wx in (-hw, hw):
                mb.cyl_x(wx, wy, 0.045, 0.045, 0.03, 'train_black', seg=8)
        return mb
    # car / taxi / van
    h = 0.105 if kind != 'van' else 0.14
    mb.box(-hw, hw, -length / 2, length / 2, 0.03, 0.03 + h, color)
    cab_l = length * 0.50
    mb.box(-hw + .014, hw - .014, -cab_l / 2, cab_l / 2, 0.03 + h, 0.03 + h + 0.075, color if kind != 'taxi' or True else 'car_dark')
    mb.box(-hw + .006, hw - .006, -cab_l / 2 + .025, cab_l / 2 - .025, 0.03 + h + 0.012, 0.03 + h + 0.068, 'window_dark')
    if kind == 'taxi':
        mb.box(-.035, .035, -.03, .03, 0.03 + h + 0.075, 0.03 + h + 0.115, 'sign_white')
    for wy in (-length * 0.28, length * 0.28):
        for wx in (-hw, hw):
            mb.cyl_x(wx, wy, 0.04, 0.04, 0.025, 'train_black', seg=8)
    return mb


def make_tree_mb(leaf='leaf_mid', style=0, trunk_h=0.55, crown_r=0.34, trunk_mat='trunk'):
    mb = MeshBuilder()
    if style == 2:
        # conifer
        mb.cyl_z(0, 0, 0, 0.06, trunk_h * 0.65, trunk_mat, seg=6)
        mb.cyl_z(0, 0, trunk_h * 0.45, crown_r * 0.9, 0.45, leaf, seg=7, r_top=0.03)
        mb.cyl_z(0, 0, trunk_h * 0.45 + 0.30, crown_r * 0.72, 0.38, leaf, seg=7, r_top=0.02)
        mb.cyl_z(0, 0, trunk_h * 0.45 + 0.58, crown_r * 0.50, 0.32, leaf, seg=7, r_top=0.015)
        return mb
    mb.cyl_z(0, 0, 0, 0.065, trunk_h, trunk_mat, seg=6, r_top=0.045)
    if style == 0:
        mb.ellipsoid(0.0, 0.0, trunk_h + crown_r * 0.55, crown_r, crown_r * 0.95, crown_r * 0.85, leaf, seg=8, rings=4)
        mb.ellipsoid(crown_r * 0.45, crown_r * 0.15, trunk_h + crown_r * 0.95, crown_r * 0.66, crown_r * 0.62, crown_r * 0.6, leaf, seg=7, rings=3)
        mb.ellipsoid(-crown_r * 0.38, -crown_r * 0.20, trunk_h + crown_r * 0.82, crown_r * 0.60, crown_r * 0.58, crown_r * 0.55, leaf, seg=7, rings=3)
    elif style == 1:
        mb.ellipsoid(0.0, 0.0, trunk_h + crown_r * 0.7, crown_r * 0.9, crown_r * 0.9, crown_r * 1.05, leaf, seg=8, rings=4)
    else:
        mb.ellipsoid(0.0, 0.0, trunk_h + crown_r * 0.5, crown_r * 1.15, crown_r * 0.9, crown_r * 0.75, leaf, seg=8, rings=4)
    return mb


# ----------------------------------------------------------------------------
# Shared stage (table, plinth, terrain plate, brass trim)
# ----------------------------------------------------------------------------
def build_shared():
    col = get_collection('00_SHARED')

    def add(name, mb, loc=(0, 0, 0), bevel=0.0):
        me = mb_to_mesh(mb, 'SHARED__' + name)
        ob = bpy.data.objects.new('SHARED__' + name, me)
        col.objects.link(ob)
        ob.location = loc
        if bevel > 0:
            add_bevel(ob, bevel, 1)
        return ob

    # dark studio table
    mb = MeshBuilder()
    mb.box(-220, 220, -220, 220, TABLE_Z - 0.25, TABLE_Z, 'table_slate')
    add('Table', mb)

    # terrain plate: same coordinate frame for every era
    mb = MeshBuilder()
    mb.box(-TRN_X, TRN_X, -TRN_Y, TRN_Y, TERRAIN_BOT, TERRAIN_TOP, 'ground_field')
    add('Terrain_Plate', mb)

    # plinth blocks (walnut) with front cutaway cavity
    mb = MeshBuilder()
    mb.box(-BASE_X, -CAV_HALF, -BASE_Y, BASE_Y, PLINTH_BOT, TERRAIN_BOT, 'wood_walnut')
    mb.box(CAV_HALF, BASE_X, -BASE_Y, BASE_Y, PLINTH_BOT, TERRAIN_BOT, 'wood_walnut')
    mb.box(-CAV_HALF, CAV_HALF, CAV_Y1, BASE_Y, PLINTH_BOT, TERRAIN_BOT, 'wood_walnut')
    mb.box(-CAV_HALF, CAV_HALF, -BASE_Y, CAV_Y1, PLINTH_BOT, CAV_BOT, 'wood_walnut')
    mb.box(-CAV_HALF, CAV_HALF, -BASE_Y, -TRN_Y, CAV_TOP, TERRAIN_BOT, 'wood_walnut')
    add('Plinth_Walnut', mb, bevel=0.06)

    # cavity walls (dark neutral) so no wood noise shows inside the cutaway
    mb = MeshBuilder()
    mb.box(-CAV_HALF - .01, CAV_HALF + .01, CAV_Y1 - .02, CAV_Y1 + .01, CAV_BOT, CAV_TOP, 'cavity_dark')
    add('Cavity_Back', mb, bevel=0.0)

    # brass trim bands
    mb = MeshBuilder()
    for z0 in (-0.90, PLINTH_BOT + 0.06):
        z1 = z0 + 0.065
        mb.box(-BASE_X - .035, -BASE_X, -BASE_Y - .035, BASE_Y + .035, z0, z1, 'brass')
        mb.box(BASE_X, BASE_X + .035, -BASE_Y - .035, BASE_Y + .035, z0, z1, 'brass')
        mb.box(-BASE_X - .035, BASE_X + .035, -BASE_Y - .035, -BASE_Y, z0, z1, 'brass')
        mb.box(-BASE_X - .035, BASE_X + .035, BASE_Y, BASE_Y + .035, z0, z1, 'brass')
    # small blank brass plaque + rivets (no text)
    mb.box(-0.90, 0.90, -BASE_Y - .065, -BASE_Y - .035, PLINTH_BOT + .22, PLINTH_BOT + .38, 'brass')
    for sx in (-0.80, 0.80):
        mb.cyl_y(sx, -BASE_Y - .072, PLINTH_BOT + .30, 0.030, 0.02, 'steel_dark', seg=8)
    add('Brass_Trim', mb, bevel=0.012)
    return col


# ----------------------------------------------------------------------------
# Earth-strata cover for the cutaway (front face)
# ----------------------------------------------------------------------------
def cover_mb(rng, strata=True):
    """Local coords: x in [-CAV_HALF-.02, +], z 0..(CAV_TOP-CAV_BOT), y +/-0.03.
    Origin is at the bottom of the cover so scaling z shrinks it downward."""
    H = CAV_TOP - CAV_BOT
    mb = MeshBuilder()
    w = CAV_HALF + 0.025
    # three strata
    h1 = H * 0.34
    h2 = H * 0.33
    mb.box(-w, w, -0.028, 0.030, 0.0, h1, 'earth_low')
    mb.box(-w, w, -0.028, 0.030, h1, h1 + h2, 'earth_mid')
    mb.box(-w, w, -0.028, 0.030, h1 + h2, H, 'earth_top')
    # a dark top-soil cap strip
    mb.box(-w, w, -0.032, 0.030, H - 0.045, H, 'timber_dark')
    # pebbles / roots on the front face for a handcrafted section look
    for i in range(26):
        x = rng.uniform(-w + .15, w - .15)
        z = rng.uniform(.06, H - .08)
        r = rng.uniform(0.025, 0.065)
        mat = 'earth_low' if z < h1 else ('earth_mid' if z < h1 + h2 else 'earth_top')
        if rng.random() < .35:
            mat = 'stone_gray' if rng.random() < .5 else 'roof_brown'
        mb.ellipsoid(x, -0.035, z, r, 0.020, r * rng.uniform(.55, .9), mat, seg=6, rings=3)
    return mb


def add_cover(era, name='Cover_Earth', shrink_at=None, shrink_dur=1.0, modern=False):
    """Adds the earth cover for an era.
    shrink_at: seconds relative to cut start when the cover starts shrinking (None = stays).
    modern=True: closed during Cut 1, collapsed during Cut 6 (constant switch while hidden)."""
    rng = random.Random(77)
    mb = cover_mb(rng)
    H = CAV_TOP - CAV_BOT
    obj = era.add(name, mb, loc=(0, -12.30, CAV_BOT), instant=True)
    fs = era.cut_start
    if shrink_at is not None:
        f0 = fs + int(round(shrink_at * FPS))
        f1 = f0 + int(round(shrink_dur * FPS))
        keys = [(fs, (1, 1, 1)), (f0, (1, 1, 1)), (f1, (1, 1, 0.002))]
        # hold at the end
        fe = era.ranges[0][1]
        if f1 < fe:
            keys.append((fe, (1, 1, 0.002)))
        key_scale(obj, keys, interp='BEZIER')
    if modern:
        # constant keys: full during Cut 1 (frames 1..CUT1[1]), collapsed from the next frame onward
        keys = [(1, (1, 1, 1)), (CUT1[1], (1, 1, 1)), (CUT1[1] + 1, (1, 1, 0.002))]
        key_scale(obj, keys, interp='CONSTANT')
        # remove auto handles issues (interpolation CONSTANT is enough)
    return obj


# ----------------------------------------------------------------------------
# Underground cutaway interior
# ----------------------------------------------------------------------------
CAV_B1 = -1.58
CAV_B2F = -2.50
CAV_B3F = -3.38


def build_underground(era, modern=False, tag=''):
    """Builds the three-level cutaway diorama at the front (south) of the plinth.
    B1 concourse, B2 metro tunnel, B3 deep tunnel. Returns point-light objects (for modern keying)."""
    rng = random.Random(1885 + (6 if modern else 5))
    mb = MeshBuilder()
    x0, x1 = -CAV_HALF, CAV_HALF
    yb, yf = CAV_Y1 - .06, CAV_Y0 + .06
    # --- shell: back walls & floor slabs ---
    # B1 back wall with warm panel, B2/B3 tunnel dark
    mb.box(x0, x1, yb - .03, yb + .025, CAV_TOP - .02, CAV_B1, 'ug_wall')
    mb.box(x0, x1, yb - .03, yb + .025, CAV_B1 - .02, CAV_B2F, 'ug_tunnel')
    mb.box(x0, x1, yb - .03, yb + .025, CAV_B2F - .02, CAV_B3F, 'ug_tunnel')
    # floor slabs (top surfaces = CAV_B1 / CAV_B2F / CAV_B3F)
    mb.box(x0, x1, -12.28, CAV_Y1, CAV_B1 - .085, CAV_B1, 'ug_floor')
    mb.box(x0, x1, -12.28, CAV_Y1, CAV_B2F - .085, CAV_B2F, 'ug_floor')
    mb.box(x0, x1, -12.28, CAV_Y1, CAV_B3F - .06, CAV_B3F, 'ug_floor')
    # dark underside strip below bottom
    mb.box(x0, x1, -12.285, CAV_Y1, CAV_B3F - .10, CAV_B3F - .06, 'cavity_dark')
    # coloured line headers on the cut edges of slabs (front faces slightly proud)
    mb.box(x0, x1, -12.292, -12.278, CAV_B1 - .085, CAV_B1, 'train_metro')
    mb.box(x0, x1, -12.292, -12.278, CAV_B2F - .085, CAV_B2F, 'train_toei')
    # edge frame strips
    for zz in (CAV_TOP - .05, CAV_B1 - .10, CAV_B2F - .10, CAV_B3F - .06):
        pass
    # --- B1 concourse (floor CAV_B1, ceiling CAV_TOP) ---
    zf = CAV_B1
    # ceiling light strips
    for xc in (-3.35, -1.12, 1.12, 3.35):
        mb.box(xc - .50, xc + .50, -12.06, -11.58, CAV_TOP - .035, CAV_TOP, 'light_warm')
        mb.box(xc - .56, xc + .56, -12.10, -11.54, CAV_TOP - .055, CAV_TOP - .03, 'steel_dark')
    # columns
    for xc in (-3.75, -2.35, -0.8, 0.8, 2.35, 3.75):
        mb.box(xc - .065, xc + .065, -11.94, -11.81, zf, CAV_TOP - .05, 'ug_column')
        mb.box(xc - .11, xc + .11, -11.975, -11.775, zf, zf + .045, 'steel_dark')
    # shopfronts along back wall (left & right)
    shops = [(-4.45, -3.00, 'ug_shop_a', 'sign_white'), (-2.85, -1.30, 'ug_shop_b', 'light_warm'),
             (1.25, 2.75, 'ug_shop_c', 'sign_white'), (2.90, 4.45, 'ug_shop_d', 'ug_shop_b')]
    for (sx0, sx1, mat, sign) in shops:
        z0 = zf
        mb.box(sx0, sx1, yb + .02, yb + .17, z0, z0 + .48, mat)
        mb.box(sx0 + .07, sx1 - .07, yb + .17, yb + .18, z0 + .10, z0 + .41, 'glass_dark')
        mb.box(sx0, sx1, yb + .02, yb + .20, z0 + .48, z0 + .58, sign)
        mb.box(sx0 + .09, sx1 - .09, yb + .20, yb + .215, z0 + .505, z0 + .555, mat if mat != 'sign_white' else 'ug_shop_b')
    # ticket gate row (small posts with warm/blue lamps)
    for gx in (-1.05, -0.72, -0.39, -0.06, 0.27, 0.60):
        mb.box(gx - .035, gx + .035, -12.10, -11.93, zf, zf + .34, 'steel_dark')
        mb.box(gx - .04, gx + .04, -12.105, -12.095, zf + .22, zf + .27, 'light_orange' if gx < 0 else 'light_blue')
    # stairs down to B2 at far left and far right (stepped cutaway)
    for side in (-1, 1):
        xs = (-3.95, -3.05) if side < 0 else (3.05, 3.95)
        for k in range(6):
            xa = xs[0] + (xs[1] - xs[0]) * k / 6
            xb = xs[0] + (xs[1] - xs[0]) * (k + 1) / 6
            zt = zf - (k + 1) * 0.145
            mb.box(xa, xb, -12.22, -11.62, zt - .06, zt, 'concrete_dark' if k % 2 == 0 else 'ug_floor')
        # handrail
        mb.box(xs[0] - .02, xs[1] + .02, -12.24, -12.20, zf - .95, zf - .90, 'steel')
    # wayfinding panels
    mb.box(-.55, .55, -11.60, -11.56, zf + .54, zf + .78, 'sign_dark')
    mb.box(-.45, .45, -11.60, -11.555, zf + .63, zf + .69, 'light_blue')
    # --- B2 / B3 tunnel tracks ---
    for (ztop, yc) in ((CAV_B2F, -11.84), (CAV_B3F, -11.88)):
        # ballast bed
        mb.box(x0, x1, yc - .20, yc + .20, ztop, ztop + .035, 'ballast_modern')
        for off in (-.13, .13):
            mb.box(x0, x1, yc + off - .020, yc + off + .020, ztop + .035, ztop + .065, 'rail_steel')
        # small cable trough
        mb.box(x0, x1, yc + .26, yc + .31, ztop, ztop + .04, 'steel_dark')
    # tunnel ceiling lights (thin glowing strips under the slab above)
    mb.box(x0 + .1, x1 - .1, -12.03, -11.99, CAV_B1 - .12, CAV_B1 - .09, 'light_cool')
    mb.box(x0 + .1, x1 - .1, -12.03, -11.99, CAV_B2F - .12, CAV_B2F - .09, 'light_cool')
    # tunnel portal ribs on the back wall for depth
    for xc in (-3.15, 0.0, 3.15):
        mb.box(xc - .07, xc + .07, yb + .02, yb + .07, CAV_B1 - .02, CAV_B2F - .085, 'concrete_dark')
        mb.box(xc - .07, xc + .07, yb + .02, yb + .07, CAV_B2F - .02, CAV_B3F - .06, 'concrete_dark')
    era.add(f'UG_Shell_{tag}', mb, instant=True)

    # --- moving subway trains ---
    fs = era.cut_start
    fe = era.ranges[-1][1]
    mb2, L2 = make_subway_train(stripe='train_metro', body='train_silver', n_cars=3)
    tr2 = era.add(f'UG_MetroTrain_{tag}', mb2, loc=(-3.9, -11.84, CAV_B2F + .066), instant=True)
    key_axis(tr2, 0, [(fs, -4.9), (fe, 1.55)], interp='LINEAR', auto_clamped=False)
    mb3, L3 = make_subway_train(stripe='train_toei', body='train_silver', n_cars=3)
    tr3 = era.add(f'UG_ToeiTrain_{tag}', mb3, loc=(3.9, -11.88, CAV_B3F + .066), instant=True)
    key_axis(tr3, 0, [(fs, 4.30), (fe, -1.35)], interp='LINEAR', auto_clamped=False)

    # --- cutaway lights ---
    lights = []
    defs = [((-2.6, -11.85, -1.12), 34.0, (1.0, 0.80, 0.58)),
            ((2.6, -11.85, -1.12), 34.0, (1.0, 0.80, 0.58)),
            ((-2.4, -11.80, -2.02), 26.0, (0.70, 0.85, 1.0)),
            ((2.4, -11.82, -2.02), 24.0, (1.0, 0.70, 0.72)),
            ((-2.4, -11.80, -2.92), 26.0, (1.0, 0.72, 0.90)),
            ((2.4, -11.80, -2.92), 22.0, (0.80, 0.82, 1.0))]
    for i, ((lx, ly, lz), en, col) in enumerate(defs):
        ld = bpy.data.lights.new(f'{era.key}_UG_Light_{tag}_{i}', 'POINT')
        ld.energy = en
        ld.color = col
        ld.shadow_soft_size = 0.22
        ld.use_shadow = False
        lo = bpy.data.objects.new(f'{era.key}_UG_Light_{tag}_{i}', ld)
        era.col.objects.link(lo)
        lo.parent = era.root
        lo.location = (lx, ly, lz)
        era.objects.append(lo)
        lights.append((lo, en))
    if modern:
        for (lo, en) in lights:
            ld = lo.data
            for fr, val in ((1, 0.0), (CUT1[1], 0.0), (CUT1[1] + 1, 0.0), (1020, 0.0), (1021, en), (1200, en)):
                ld.energy = val
                ld.keyframe_insert(data_path='energy', frame=fr)
            set_fcurve_interp(ld, 'CONSTANT')
    return lights


# ----------------------------------------------------------------------------
# Era station buildings
# ----------------------------------------------------------------------------
def station_1885_mb():
    w, d, h, rh = 1.45, 2.20, 0.80, 0.46
    mb = make_house_mb(wall='plaster_cream', roof='roof_slate', trim='timber_dark', w=w, d=d, h=h, rh=rh,
                       ridge='y', farm=False, awning=None, stone_base=True, door=False, chimney=True)
    x0, x1, y0, y1 = -w / 2, w / 2, -d / 2, d / 2
    # covered entrance porch facing the platform (west, -X)
    px0 = x0 - .30
    mb.slanted((px0, 0.0, 0.66), (x0 + .02, 0.0, 0.76), d * 0.80, 0.050, 'roof_slate')
    for py in (-d * .36, d * .36):
        mb.box(px0 + .03, px0 + .09, py - .03, py + .03, 0.05, 0.67, 'timber_dark')
    # braces
    for py in (-d * .36, d * .36):
        mb.box(px0 + .08, x0, py - .02, py + .02, 0.61, 0.65, 'timber_dark')
    # entrance door on west wall
    mb.box(x0 - .025, x0 + .005, -.20, .20, 0.06, 0.48, 'timber_dark')
    mb.box(x0 - .035, x0 - .02, -.24, .24, 0.48, 0.53, 'timber_mid')
    # blank name board (no 3D Japanese text) + small eaves board
    mb.box(x0 - .055, x0 - .008, -.36, .36, 0.50, 0.64, 'sign_white')
    mb.box(x0 - .065, x0 - .05, -.40, .40, 0.47, 0.50, 'timber_dark')
    mb.box(x0 - .065, x0 - .05, -.40, .40, 0.64, 0.67, 'timber_dark')
    # small platform-side bench
    mb.box(x0 - .15, x0 - .02, 0.52, 0.92, 0.05, 0.16, 'timber_mid')
    return mb


def station_1920_mb():
    w, d, h = 1.65, 3.9, 1.30
    x0, x1, y0, y1 = -w / 2, w / 2, -d / 2, d / 2
    mb = MeshBuilder()
    mb.box(x0 - .05, x1 + .05, y0 - .05, y1 + .05, 0.02, 0.17, 'stone_gray')
    mb.box(x0, x1, y0, y1, 0.12, h, 'plaster_cream')
    # string course and cornice
    for zz, hh in ((0.70, 0.055), (h - .07, 0.10)):
        mb.box(x0 - .04, x1 + .04, y0 - .04, y1 + .04, zz, zz + hh, 'stone_gray')
    mb.box(x0 - .07, x1 + .07, y0 - .07, y1 + .07, h - .03, h + .045, 'stone_sand')
    # hipped terracotta roof
    mb.hip(x0 - .08, x1 + .08, y0 - .08, y1 + .08, h + .04, 0.42, 'roof_terracotta', inset=0.62, ridge='y')
    mb.box(x0 - .12, x1 + .12, y0 - .12, y1 + .12, h + .02, h + .075, 'roof_brown')
    # windows: both storeys
    facade_windows(mb, x0, x1, y0, y1, 0.20, h - 0.12, 3, 2, win_mat='window_dark', trim_mat='plaster_white',
                   wfrac=0.46, hfrac=0.52, sides='SN')
    facade_windows(mb, x0, x1, y0, y1, 0.20, h - 0.12, 6, 2, win_mat='window_dark', trim_mat='plaster_white',
                   wfrac=0.44, hfrac=0.52, sides='EW')
    # central west portico facing the platforms
    mb.box(-1.06, -0.80, -0.62, 0.62, 0.02, 0.13, 'stone_gray')
    for py in (-0.48, 0.48):
        mb.cyl_z(-1.00, py, 0.12, 0.055, 0.50, 'stone_sand', seg=8)
        mb.box(-1.065, -0.935, py - .065, py + .065, 0.58, 0.64, 'stone_sand')
    mb.box(-1.12, -0.80, -0.72, 0.72, 0.62, 0.70, 'stone_sand')
    mb.box(-1.06, -0.78, -0.24, 0.24, 0.12, 0.54, 'timber_dark')
    mb.box(-1.10, -1.06, -0.30, 0.30, 0.50, 0.58, 'sign_white')
    # small roof pediment over entrance
    mb.gable(-1.14, -0.78, -0.74, 0.74, 0.70, 0.16, 'roof_terracotta', 'stone_sand', ridge='x', ov=0.04, ovy=0.03)
    # blank sign board on west roof slope / facade
    mb.box(-0.90, -0.84, -0.55, 0.55, 1.15, 1.27, 'roof_green')
    # small flag pole (no flag)
    mb.box(-.03, .03, -.03, .03, h + .04 + .40, h + .04 + .40 + .55, 'steel_dark')
    return mb


def station_1960_mb(tag='1960'):
    # 1964 station building, stylised: horizontal ribbon windows, blank rooftop sign frames
    mb = make_block_mb(w=1.40, d=6.1, h=2.32, wall='bld_cream', win='window_dark', accent='roof_slate',
                       floors=4, cols_s=2, cols_e=9, shopfront=False, glass_band=True, roofbox=True, base_mat='concrete_dark')
    x0, x1, y0, y1 = -0.70, 0.70, -3.05, 3.05
    # west-facing entrance glazing + canopy strip (toward platforms)
    mb.box(x0 - .04, x0 + .02, -1.7, 1.7, 0.12, 0.62, 'glass_dark')
    mb.box(x0 - .36, x0, -1.9, 1.9, 0.66, 0.74, 'concrete_light')
    for py in (-1.75, -0.6, 0.6, 1.75):
        mb.box(x0 - .32, x0 - .25, py - .04, py + .04, 0.02, 0.66, 'steel')
    # blank rooftop sign frame facing west/south
    mb.box(x0 - .04, x0 + .03, -2.2, 2.2, 2.34, 3.10, 'sign_white')
    mb.box(x0 - .055, x0 - .04, -2.05, 2.05, 2.46, 2.95, 'sign_red')
    for py in (-2.25, -1.0, 0.0, 1.0, 2.25):
        mb.box(x0 - .08, x0 - .04, py - .035, py + .035, 2.32, 3.14, 'steel_dark')
    # roof plant boxes
    for yy in (-1.6, 0.4, 1.9):
        mb.box(-.35, .30, yy - .35, yy + .35, 2.32, 2.54, 'concrete_dark')
    # south facade vertical stair tower
    mb.box(x1 - .12, x1 + .10, y0 - .10, y0 + .9, 0.02, 2.55, 'concrete')
    mb.box(x1 + .02, x1 + .095, y0 + .05, y0 + .75, 0.35, 2.35, 'window_dark')
    return mb


def station_modern_east_mb():
    """East station building (glass bands, blank signs). Local origin at base centre."""
    w, d, h = 1.55, 7.7, 2.75
    mb = make_block_mb(w=w, d=d, h=h, wall='tower_beige', win='window_blue', accent='tower_steel',
                       floors=5, cols_s=2, cols_e=12, shopfront=True, glass_band=True, roofbox=True,
                       base_mat='podium_stone', roof_kind='flat')
    x0, x1, y0, y1 = -w / 2, w / 2, -d / 2, d / 2
    # south glass curtain wall
    mb.box(x0 + .08, x1 - .08, y0 - .045, y0 - .005, 0.35, h - .22, 'glass_blue')
    for k in range(6):
        z = 0.35 + (h - .60) * k / 5.0
        mb.box(x0 + .04, x1 - .04, y0 - .065, y0 - .04, z - .022, z + .022, 'tower_steel')
    for xx in (x0 + .08, 0.0, x1 - .08):
        mb.box(xx - .025, xx + .025, y0 - .07, y0 - .04, 0.35, h - .22, 'tower_steel')
    # entrance canopy on the west side toward the platforms
    mb.box(x0 - .55, x0 + .02, -2.1, 1.9, 1.12, 1.20, 'tower_steel')
    mb.box(x0 - .50, x0 - .04, -2.0, 1.8, 1.195, 1.215, 'glass_light')
    for py in (-2.0, -0.7, 0.7, 1.8):
        mb.box(x0 - .50, x0 - .44, py - .04, py + .04, 0.03, 1.12, 'steel')
    # large blank vertical sign strip on SE corner
    mb.box(x1 - .25, x1 - .07, y0 - .075, y0 - .045, 1.25, 2.55, 'sign_white')
    mb.box(x1 - .23, x1 - .09, y0 - .088, y0 - .072, 1.32, 1.48, 'sign_red')
    mb.box(x1 - .23, x1 - .09, y0 - .088, y0 - .072, 1.58, 2.10, 'sign_teal')
    return mb


# ----------------------------------------------------------------------------
# Scatter / variants
# ----------------------------------------------------------------------------
def rects_overlap(a, b, gap=0.0):
    return not (a[1] + gap <= b[0] or b[1] + gap <= a[0] or a[3] + gap <= b[2] or b[3] + gap <= a[2])


def _inside_base(x0, x1, y0, y1, margin=0.08):
    return x0 >= -TRN_X + margin and x1 <= TRN_X - margin and y0 >= -TRN_Y + margin and y1 <= TRN_Y - margin


def scatter_instances(era, prefix, rng, variants, avoid, count, z=0.045, birth_base=0.20, birth_radius=0.08,
                      birth_center=(0.5, 0.0), birth_jitter=0.40, dur=0.55, spacing=0.16,
                      rot_choices=(0.0, math.pi / 2, math.pi, -math.pi / 2), birth_scale=None, max_tries=5000,
                      rect_extra=None, custom_birth=None, instant=False):
    """Places instanced building/tree variants without overlaps.
    variants: list of dict(mesh, w, d, h[, birth])."""
    placed = []
    placed_rects = []
    tries = 0
    extra_avoid = list(avoid)
    if rect_extra:
        extra_avoid += list(rect_extra)
    while len(placed) < count and tries < max_tries:
        tries += 1
        x = rng.uniform(-TRN_X + 0.5, TRN_X - 0.5)
        y = rng.uniform(-TRN_Y + 0.5, TRN_Y - 0.5)
        v = rng.choice(variants)
        rot = rng.choice(rot_choices)
        w, d = v['w'] * (v.get('scale', 1.0)), v['d'] * (v.get('scale', 1.0))
        if abs(math.sin(rot)) > 0.7:
            w, d = d, w
        rect = (x - w / 2, x + w / 2, y - d / 2, y + d / 2)
        if not _inside_base(*rect, margin=0.10):
            continue
        rect_sp = (rect[0] - spacing, rect[1] + spacing, rect[2] - spacing, rect[3] + spacing)
        bad = False
        for al in extra_avoid:
            if rects_overlap(rect_sp, al):
                bad = True
                break
        if bad:
            continue
        for pr in placed_rects:
            if rects_overlap(rect_sp, pr):
                bad = True
                break
        if bad:
            continue
        dist = math.hypot(x - birth_center[0], y - birth_center[1])
        if custom_birth is not None:
            birth = custom_birth(x, y, v, rng)
        elif birth_scale is not None:
            birth = birth_scale[0] + birth_scale[1] * rng.random() + birth_scale[2] * dist
        else:
            birth = birth_base + birth_radius * dist + rng.uniform(0.0, birth_jitter)
        nm = f'{prefix}_{len(placed):02d}'
        obj = era.add_instance(nm, v['mesh'], loc=(x, y, z + v.get('zoff', 0.0)), rot_z=rot + v.get('rot_fix', 0.0),
                               instant=instant, birth=birth, dur=v.get('dur', dur), style=v.get('style', 'uniform'))
        placed.append(obj)
        placed_rects.append(rect)
    return placed, placed_rects


def make_farm_variants():
    specs = [
        dict(wall='plaster_cream', roof='roof_thatch', trim='timber_dark', w=1.22, d=1.42, h=0.50, rh=0.58, ridge='y', farm=True, chimney=False),
        dict(wall='timber_mid', roof='roof_thatch', trim='timber_dark', w=1.02, d=1.30, h=0.48, rh=0.54, ridge='y', farm=True, chimney=False),
        dict(wall='plaster_cream', roof='roof_brown', trim='timber_dark', w=0.98, d=1.18, h=0.54, rh=0.40, ridge='x', farm=True, chimney=True),
        dict(wall='timber_light', roof='roof_charcoal', trim='timber_dark', w=0.88, d=1.10, h=0.50, rh=0.36, ridge='y', farm=True, chimney=False),
        dict(wall='plaster_cream', roof='roof_thatch', trim='timber_dark', w=1.16, d=1.02, h=0.50, rh=0.50, ridge='x', farm=True, chimney=False),
    ]
    out = []
    for i, s in enumerate(specs):
        mb = make_house_mb(**s)
        out.append({'mesh': mb_to_mesh(mb, f'VAR_farm_{i}'), 'w': s['w'] + .12, 'd': s['d'] + .12, 'h': s['h'] + s['rh']})
    return out


def make_tree_variants():
    specs = [('leaf_dark', 0, .55, .36), ('leaf_mid', 0, .62, .40), ('leaf_light', 1, .50, .32),
             ('leaf_dark', 2, .40, .30), ('leaf_autumn', 0, .52, .34), ('leaf_mid', 3, .58, .34)]
    out = []
    for i, (leaf, style, th, cr) in enumerate(specs):
        mb = make_tree_mb(leaf=leaf, style=style, trunk_h=th, crown_r=cr)
        out.append({'mesh': mb_to_mesh(mb, f'VAR_tree_{i}'), 'w': cr * 1.3, 'd': cr * 1.3, 'h': th + cr * 1.6})
    return out


def make_town_variants_1920(rng_seed=1920):
    rng = random.Random(rng_seed)
    out = []
    # two-storey shop dwellings (flat roofs, awning, blank sign)
    specs = [
        dict(w=.86, d=1.05, h=.88, wall='bld_cream', accent='awning_red', sign=True, roofbox=False),
        dict(w=.92, d=1.12, h=.98, wall='bld_rose', accent='awning_green', sign=False, roofbox=True),
        dict(w=.82, d=1.00, h=.84, wall='bld_sand', accent='awning_blue', sign=True, roofbox=False),
        dict(w=.96, d=1.10, h=1.02, wall='timber_mid', accent='awning_cream', sign=False, roofbox=True),
        dict(w=.88, d=1.16, h=.94, wall='bld_olivegray', accent='awning_red', sign=True, roofbox=False),
    ]
    for i, s in enumerate(specs):
        mb = make_block_mb(w=s['w'], d=s['d'], h=s['h'], wall=s['wall'], win='window_dark', accent=s['accent'],
                           floors=1, cols_s=1, cols_e=1, rng=random.Random(rng_seed + i), shopfront=True,
                           roofbox=s['roofbox'], sign=s['sign'], base_mat='concrete_dark')
        out.append({'mesh': mb_to_mesh(mb, f'VAR_town_1920_{i}'), 'w': s['w'] + .12, 'd': s['d'] + .08, 'h': s['h']})
    # two-storey gabled houses
    hspecs = [
        dict(wall='plaster_cream', roof='roof_slate', w=.84, d=1.08, h=.82, rh=.28, ridge='y', trim='timber_dark'),
        dict(wall='timber_mid', roof='roof_terracotta', w=.92, d=1.16, h=.86, rh=.30, ridge='x', trim='timber_dark'),
        dict(wall='plaster_white', roof='roof_gray', w=.88, d=1.04, h=.80, rh=.27, ridge='y', trim=None),
        dict(wall='bld_sand', roof='roof_brown', w=.96, d=1.18, h=.88, rh=.31, ridge='y', trim='timber_dark'),
    ]
    for i, s in enumerate(hspecs):
        mb = make_house_mb(two_story=True, stone_base=True, awning=None, **s)
        out.append({'mesh': mb_to_mesh(mb, f'VAR_house_1920_{i}'), 'w': s['w'] + .14, 'd': s['d'] + .14, 'h': s['h'] + s['rh']})
    # small commercial blocks
    cspecs = [
        dict(w=1.05, d=1.25, h=1.42, wall='bld_cream', accent='awning_green', floors=2, sign=True, glass_band=False),
        dict(w=1.15, d=1.30, h=1.62, wall='bld_rose', accent='awning_red', floors=3, sign=False, glass_band=False),
        dict(w=1.00, d=1.20, h=1.30, wall='bld_olivegray', accent='awning_blue', floors=2, sign=True, glass_band=True),
    ]
    for i, s in enumerate(cspecs):
        mb = make_block_mb(w=s['w'], d=s['d'], h=s['h'], wall=s['wall'], win='window_dark', accent=s['accent'],
                           floors=s['floors'], cols_s=2, cols_e=2, rng=random.Random(rng_seed + 20 + i),
                           shopfront=True, roofbox=True, sign=s['sign'], glass_band=s['glass_band'])
        out.append({'mesh': mb_to_mesh(mb, f'VAR_block_1920_{i}'), 'w': s['w'] + .12, 'd': s['d'] + .08, 'h': s['h']})
    return out


def make_midrise_variants_1960(rng_seed=1960):
    out = []
    specs = [
        dict(w=1.25, d=1.30, h=2.15, wall='bld_cream', accent='roof_charcoal', floors=5, sign=False, glass_band=False),
        dict(w=1.40, d=1.35, h=2.75, wall='bld_sand', accent='roof_slate', floors=6, sign=False, glass_band=True),
        dict(w=1.18, d=1.28, h=1.92, wall='bld_rose', accent='roof_charcoal', floors=4, sign=True, glass_band=False),
        dict(w=1.48, d=1.40, h=3.10, wall='concrete_light', accent='tower_steel', floors=7, sign=False, glass_band=True),
        dict(w=1.30, d=1.34, h=2.42, wall='bld_olivegray', accent='roof_slate', floors=5, sign=True, glass_band=False),
        dict(w=1.22, d=1.25, h=1.60, wall='bld_brown', accent='awning_red', floors=3, sign=True, glass_band=False),
    ]
    for i, s in enumerate(specs):
        mb = make_block_mb(w=s['w'], d=s['d'], h=s['h'], wall=s['wall'], win='window_dark',
                           accent=s['accent'], floors=s['floors'], cols_s=2, cols_e=2, rng=random.Random(rng_seed + i),
                           shopfront=True, roofbox=True, sign=s['sign'], glass_band=s['glass_band'],
                           base_mat='concrete_dark')
        out.append({'mesh': mb_to_mesh(mb, f'VAR_mid_1960_{i}'), 'w': s['w'] + .12, 'd': s['d'] + .08, 'h': s['h']})
    # low shops
    lspecs = [
        dict(w=1.00, d=1.08, h=1.05, wall='bld_cream', accent='awning_red', floors=2),
        dict(w=1.10, d=1.22, h=1.22, wall='bld_teal', accent='awning_cream', floors=2),
        dict(w=.96, d=1.08, h=1.00, wall='bld_sand', accent='awning_blue', floors=1),
    ]
    for i, s in enumerate(lspecs):
        mb = make_block_mb(w=s['w'], d=s['d'], h=s['h'], wall=s['wall'], win='window_dark', accent=s['accent'],
                           floors=s['floors'], cols_s=1, cols_e=1, rng=random.Random(rng_seed + 30 + i),
                           shopfront=True, roofbox=False, sign=False)
        out.append({'mesh': mb_to_mesh(mb, f'VAR_shop_1960_{i}'), 'w': s['w'] + .12, 'd': s['d'] + .08, 'h': s['h']})
    return out


def make_modern_variants(rng_seed=2024):
    out = []
    specs = [
        dict(w=1.28, d=1.45, h=2.55, wall='tower_gray', win='window_blue', accent='tower_slate', floors=6, glass_band=True, sign=True),
        dict(w=1.38, d=1.58, h=3.55, wall='tower_beige', win='window_blue', accent='tower_steel', floors=8, glass_band=False, sign=False),
        dict(w=1.22, d=1.36, h=2.15, wall='bld_teal', win='window_blue', accent='tower_slate', floors=5, glass_band=False, sign=True),
        dict(w=1.42, d=1.62, h=4.30, wall='tower_white', win='window_blue', accent='tower_steel', floors=10, glass_band=True, sign=False),
        dict(w=1.30, d=1.40, h=1.85, wall='bld_white', win='window_blue', accent='awning_red', floors=4, glass_band=False, sign=True),
        dict(w=1.34, d=1.50, h=2.95, wall='bld_sand', win='window_blue', accent='awning_green', floors=7, glass_band=False, sign=True),
    ]
    for i, s in enumerate(specs):
        mb = make_block_mb(w=s['w'], d=s['d'], h=s['h'], wall=s['wall'], win=s['win'], accent=s['accent'],
                           floors=s['floors'], cols_s=3, cols_e=3, rng=random.Random(rng_seed + i),
                           lit_frac=0.20, shopfront=True, roofbox=True, sign=s['sign'], glass_band=s['glass_band'],
                           spire=False, base_mat='podium_stone')
        out.append({'mesh': mb_to_mesh(mb, f'VAR_modern_{i}'), 'w': s['w'] + .10, 'd': s['d'] + .08, 'h': s['h']})
    # small low modern shops
    lspecs = [
        dict(w=1.08, d=1.15, h=1.15, wall='bld_cream', accent='awning_teal' if False else 'awning_blue', floors=2, glass_band=False),
        dict(w=1.16, d=1.24, h=1.36, wall='bld_sand', accent='awning_red', floors=3, glass_band=True),
    ]
    for i, s in enumerate(lspecs):
        mb = make_block_mb(w=s['w'], d=s['d'], h=s['h'], wall=s['wall'], win='window_blue', accent=s['accent'],
                           floors=s['floors'], cols_s=2, cols_e=2, rng=random.Random(rng_seed + 30 + i),
                           lit_frac=0.20, shopfront=True, roofbox=False, sign=False, glass_band=s['glass_band'],
                           base_mat='podium_stone')
        out.append({'mesh': mb_to_mesh(mb, f'VAR_modern_low_{i}'), 'w': s['w'] + .10, 'd': s['d'] + .08, 'h': s['h']})
    return out


# ----------------------------------------------------------------------------
# Smoke puffs (parented to a moving train, local coords in train space)
# ----------------------------------------------------------------------------
def add_smoke_puffs(era, train, prefix, chimney, fs, start_frame, count, interval, life=44, drift=(0.0, -0.42, 0.86)):
    mb = MeshBuilder()
    mb.ellipsoid(0, 0, 0, 0.19, 0.19, 0.17, 'smoke', seg=8, rings=4)
    mesh = mb_to_mesh(mb, f'{era.key}__SmokePuff_{prefix}')
    cx, cy, cz = chimney
    for i in range(count):
        ob = bpy.data.objects.new(f'{era.key}__Smoke_{prefix}_{i:02d}', mesh)
        era.col.objects.link(ob)
        ob.parent = train
        ob.location = (cx, cy, cz)
        ob.scale = (0.001, 0.001, 0.001)
        era.objects.append(ob)
        fb = start_frame + int(i * interval)
        scl = [(fb - 1, (0.001, 0.001, 0.001)), (fb, (0.001, 0.001, 0.001)),
               (fb + 9, (0.9, 0.9, 0.9)), (fb + life * 0.55, (1.35, 1.35, 1.35)),
               (fb + life, (0.001, 0.001, 0.001))]
        key_scale(ob, scl, interp='BEZIER')
        for ax, start, end in ((0, cx, cx + drift[0]), (1, cy, cy + drift[1]), (2, cz, cz + drift[2])):
            key_axis(ob, ax, [(fb, start), (fb + life, end)], interp='BEZIER', auto_clamped=True)
    return


# ----------------------------------------------------------------------------
# Meiji common world (1885 and 1889 share the same terrain, fields and village)
# ----------------------------------------------------------------------------
def meiji_fields_mb(seed=1885):
    rng = random.Random(seed)
    mb = MeshBuilder()
    fmats = ['field_green', 'field_olive', 'field_ochre', 'field_dry', 'field_dark', 'field_young']
    rects = []

    def add_rect(x0, x1, y0, y1, mat=None):
        mat = mat or rng.choice(fmats)
        mb.box(x0, x1, y0, y1, 0.018, 0.029, mat)
        rects.append((x0, x1, y0, y1))
        # hedges on south / east edges (partial, varied)
        if rng.random() < 0.72:
            mb.box(x0, x1, y0 - .055, y0 + .045, 0.029, 0.044, 'hedge')
        if rng.random() < 0.55:
            mb.box(x1 - .055, x1 + .045, y0, y1, 0.029, 0.042, 'hedge')

    # south of the east-west dirt road
    xs = [-7.45, -5.08, -2.72, -0.34, 2.04, 4.42, 7.45]
    for band in ((-11.66, -9.05), (-8.95, -6.40)):
        for i in range(len(xs) - 1):
            gx0, gx1 = xs[i] + .035, xs[i + 1] - .035
            # tiny jitter in band boundary
            add_rect(gx0, gx1, band[0] + rng.uniform(0, .10), band[1] - rng.uniform(0, .12))
    # mid-west and mid-east blocks beside the station clearing
    for (xa, xb) in ((-7.45, -5.16), (-5.06, -2.86)):
        for (ya, yb) in ((-3.95, -0.12), (-0.02, 3.90)):
            add_rect(xa, xb, ya, yb)
    for (xa, xb) in ((4.38, 5.86), (5.96, 7.45)):
        for (ya, yb) in ((-3.95, -1.72), (-1.62, 0.95), (1.05, 3.90)):
            add_rect(xa, xb, ya, yb)
    # north of the village
    xs2 = [-7.45, -4.92, -2.38, 0.16, 2.70, 5.08, 7.45]
    for band in ((4.32, 6.65), (6.75, 9.18), (9.28, 11.66)):
        for i in range(len(xs2) - 1):
            add_rect(xs2[i] + .035, xs2[i + 1] - .035, band[0] + rng.uniform(0, .08), band[1] - rng.uniform(0, .10))
    return mb, rects


def add_meiji_common(era, grow=False):
    rng_h = random.Random(1885)
    # ground base
    mb = MeshBuilder()
    mb.box(-TRN_X + .02, TRN_X - .02, -TRN_Y + .02, TRN_Y - .02, 0.004, 0.018, 'ground_field')
    era.add('Ground_Base', mb, instant=True)
    # fields & hedges
    fmb, _ = meiji_fields_mb(1885)
    era.add('Fields_Hedges', fmb, instant=True)
    # dirt roads: east-west, station-to-north, forecourt
    mb = MeshBuilder()
    mb.box(-7.48, 7.48, -5.05, -4.15, 0.030, 0.043, 'road_dirt')
    mb.box(3.55, 4.15, -4.20, 11.7, 0.030, 0.043, 'road_dirt')
    mb.box(2.72, 4.35, -1.75, 1.75, 0.030, 0.043, 'road_dirt')
    # trackbed strip lightly raised under the future railway corridor
    mb.box(-0.15, 0.55, -11.55, 11.65, 0.018, 0.027, 'road_dirt')
    era.add('Roads_Dirt', mb, instant=True)
    # blue Nippon Railway Shinagawa Line (schematic, N-S)
    L = 23.0
    tmb = track_mb([(0.0, 0.0), (0.0, L)], gauge=.29, ballast_w=.58, ballast_mat='ballast_blue',
                   tie_mat='tie_brown', stripe_mat='route_nippon', z=0.0, tie_spacing=.36)
    if grow:
        era.add('Track_Nippon_Shinagawa', tmb, loc=(0.20, -11.45, 0.03), birth=0.0, dur=0.95, style='grow_y')
    else:
        era.add('Track_Nippon_Shinagawa', tmb, loc=(0.20, -11.45, 0.03), instant=True)
    # platform
    pmb = platform_mb(xc=.755, y0=-2.12, y1=1.95, w=.52, top=.17, bottom=.035)
    era.add('Platform_1885', pmb, loc=(0, 0, .03), instant=not grow, birth=.10, dur=.40, style='grow_y')
    # small platform shelter
    smb = canopy_mb(xc=.755, y0=-1.22, y1=1.32, w=.52, eave_z=1.00, rh=.14, roof_mat='roof_slate',
                    post_mat='timber_dark', post_xs=[.56, .95], post_ys=[-1.18, -0.05, 1.28],
                    base_z=.17, thick_posts=.05, glass_strip=False, valance=False)
    era.add('Platform_Shelter_1885', smb, loc=(0, 0, .03), instant=not grow, birth=.52, dur=.44)
    # station
    era.add('Station_1885_Wooden', station_1885_mb(), loc=(1.95, -0.10, 0.045), instant=not grow, birth=.16,
            dur=.52, bevel=0.012)
    # station yard props (crates / barrels / lamp posts)
    prop = MeshBuilder()
    for (px, py, sx, sy, sz, mat) in ((2.95, 1.35, .22, .26, .22, 'wood_light'), (2.98, 1.62, .18, .20, .18, 'timber_mid'),
                                       (1.15, -1.95, .20, .20, .26, 'timber_mid'), (3.15, -1.55, .26, .22, .18, 'wood_light')):
        prop.box(px - sx / 2, px + sx / 2, py - sy / 2, py + sy / 2, 0.045, 0.045 + sz, mat)
    for (lx, ly) in ((.52, -2.05), (.52, 1.9), (1.08, -.9)):
        prop.cyl_z(lx, ly, 0.045, .022, .95, 'timber_dark', seg=6)
        prop.box(lx - .055, lx + .055, ly - .055, ly + .055, .93, 1.00, 'sign_white')
    era.add('Station_Yard_Props', prop, instant=not grow, birth=.55, dur=.42)
    # farmhouses
    farm = make_farm_variants()
    avoid = [(-0.32, 0.70, -11.9, 11.9), (-1.10, -0.15, -0.65, 4.05), (0.42, 3.30, -2.45, 2.25), (-7.6, 7.6, -5.25, -3.95),
             (3.35, 4.35, -4.3, 11.9), (2.6, 4.45, -1.95, 1.95)]
    if grow:
        houses, hrects = scatter_instances(era, 'Farmhouse', rng_h, farm, avoid, count=17, z=0.046,
                                           birth_base=.12, birth_radius=.045, birth_center=(1.2, -0.3),
                                           birth_jitter=.30, dur=.45, spacing=.30, max_tries=6000)
    else:
        houses, hrects = scatter_instances(era, 'Farmhouse', rng_h, farm, avoid, count=17, z=0.046,
                                           custom_birth=lambda x, y, v, r: 0.0, dur=.50, spacing=.30, max_tries=6000,
                                           instant=True)
    # trees
    rng_t = random.Random(1886)
    trees = make_tree_variants()
    avoid_t = avoid + hrects
    tree_objs, _ = scatter_instances(era, 'Tree', rng_t, trees, avoid_t, count=42, z=0.046,
                                     birth_base=.08, birth_radius=.03, birth_center=(1.0, 0.0),
                                     birth_jitter=.52, dur=.42, spacing=.08, max_tries=9000, instant=not grow)
    return {'houses': houses, 'trees': tree_objs}


def build_era_1885():
    fs, fe, _, _ = CUTS['1885']
    era = Era('1885', '01_1885_Meiji18', [(fs, fe)], cut_start_for_pops=fs)
    add_cover(era)
    add_meiji_common(era, grow=True)
    # steam train arriving from the south and stopping at the little station
    smb, L, chimney = make_steam_train(route_band='route_nippon', loco='train_green', cab='train_green',
                                       car='train_cream', car_lower='train_red', n_cars=2)
    tr = era.add('Train_1885_Steam', smb, loc=(0.20, -16.0, 0.14), instant=True)
    key_axis(tr, 1, [(fs, -16.0), (fs + 60, -1.55), (fe, -1.55)], interp='BEZIER', auto_clamped=True)
    add_smoke_puffs(era, tr, 'Blue', chimney, fs, start_frame=fs + 63, count=9, interval=12, life=42)
    era.finalize()
    return era


def build_era_1889():
    fs, fe, _, _ = CUTS['1889']
    era = Era('1889', '02_1889_Meiji22', [(fs, fe)], cut_start_for_pops=fs)
    add_cover(era)
    add_meiji_common(era, grow=False)
    # --- Kobu Railway: new line from the west, curving to join the Nippon Railway at Shinjuku ---
    # Straight section y=-1.6 until x=-1.2, then arc centre (-1.2,-0.2) radius 1.4 to (0.2,-0.2).
    jx, jy = 0.20, -0.20
    # The Kobu line approaches from the west, curves north and runs PARALLEL to the Nippon line
    # alongside Shinjuku station, with a crossover between the two (schematic, not a measured track plan).
    pts_w = ([(-7.62, -1.60), (-5.0, -1.60), (-1.88, -1.60)]
             + arc_points(-1.88, -0.20, 1.4, -math.pi / 2, 0.0, 16)
             + [(-0.48, 1.60), (-0.48, 3.70)])
    pts_l = [(px - jx, py - jy) for (px, py) in pts_w]
    kmb = track_mb(pts_l, gauge=.29, ballast_w=.58, ballast_mat='ballast_orange', tie_mat='tie_brown',
                   stripe_mat='route_kobu', z=0.0, tie_spacing=.34)
    era.add('Track_Kobu_1889', kmb, loc=(jx, jy, 0.03), birth=0.15, dur=1.30, style='grow_x')
    # short crossover linking the parallel Kobu line to the Nippon line north of the platforms
    cross_l = [(-0.68, 0.72), (0.0, 1.55)]
    cmb = track_mb(cross_l, gauge=.27, ballast_w=.32, ballast_mat='ballast_orange', tie_mat='tie_brown',
                   stripe_mat='route_kobu', z=0.0, tie_spacing=.30, stripe=False)
    era.add('Track_Kobu_Crossover', cmb, loc=(jx, jy, 0.03), birth=1.05, dur=.55, style='grow_x')
    # Kobu platform south of the new line
    pmb = MeshBuilder()
    px0, px1, py0, py1 = -5.10, -1.38, -2.36, -1.95
    pmb.box(px0, px1, py0, py1, .035, .17, 'platform')
    pmb.box(px0 + .05, px1 - .05, py1 - .055, py1 - .01, .17, .178, 'platform_yellow')
    pmb.box(px0 + .05, px1 - .05, py0 + .01, py0 + .055, .17, .178, 'platform_yellow')
    era.add('Platform_Kobu_1889', pmb, loc=(0, 0, .03), birth=.80, dur=.45, style='grow_x')
    # small timber shelter on the Kobu platform
    smb = MeshBuilder()
    sx0, sx1, sy0, sy1 = -2.78, -1.62, -2.33, -1.98
    for (cx, cy) in ((sx0 + .08, sy0 + .07), (sx1 - .08, sy0 + .07), (sx0 + .08, sy1 - .06), (sx1 - .08, sy1 - .06)):
        smb.box(cx - .035, cx + .035, cy - .035, cy + .035, .17, 1.02, 'timber_dark')
    smb.gable(sx0, sx1, sy0, sy1, 1.02, .16, 'roof_slate', 'plaster_cream', ridge='x', ov=.06, ovy=.09)
    smb.box(sx0 + .05, sx1 - .05, sy1 - .10, sy1 - .04, .17, .52, 'wood_mid')   # bench / low screen
    smb.box(sx0 + .10, sx0 + .50, sy0 + .09, sy0 + .115, .62, .80, 'sign_white')  # blank board
    era.add('Shelter_Kobu_1889', smb, loc=(0, 0, .03), birth=1.05, dur=.45)
    # link highlight ring + switch stand (midpoint of the crossover / west of the orange line)
    gx, gy = jx - 0.34, jy + 1.15
    rmb = MeshBuilder()
    rmb.ring(gx, gy, 0.155, .32, .44, 'glow_kobu', seg=28, thick=.035)
    jr = era.add('Junction_Glow_1889', rmb, instant=False, birth=1.62, dur=.50)
    sw = MeshBuilder()
    sw.box(-1.06, -.94, .76, .88, .12, .34, 'steel_dark')
    sw.box(-1.04, -.96, .78, .86, .34, .46, 'sign_white')
    era.add('Junction_Switch_1889', sw, instant=False, birth=1.50, dur=.42)
    # parked blue steam train (persistent 1885 train)
    smb_b, Lb, chimney_b = make_steam_train(route_band='route_nippon', loco='train_green', cab='train_green',
                                            car='train_cream', car_lower='train_red', n_cars=2)
    trb = era.add('Train_Nippon_Steam', smb_b, loc=(0.20, -1.55, 0.14), instant=True)
    add_smoke_puffs(era, trb, 'Blue1889', chimney_b, fs, start_frame=fs + 22, count=8, interval=13, life=40)
    # orange Kobu steam train arriving from the west
    smb_o, Lo, chimney_o = make_steam_train(route_band='route_kobu', loco='train_green', cab='train_green',
                                            car='train_cream', car_lower='train_red', n_cars=2)
    tro = era.add('Train_Kobu_Steam', smb_o, loc=(-11.2, -1.60, 0.14), rot_z=-math.pi / 2, instant=True)
    key_axis(tro, 0, [(fs, -11.2), (fs + 88, -3.82), (fe, -3.82)], interp='BEZIER', auto_clamped=True)
    add_smoke_puffs(era, tro, 'Orange1889', chimney_o, fs, start_frame=fs + 89, count=7, interval=12, life=40)
    # couple of newly built farmhouses near the line (pop during the cut)
    farm = make_farm_variants()
    extra = []
    for i, (x, y, rot, vi) in enumerate(((-5.9, -3.35, 0.0, 0), (-4.4, 2.6, math.pi / 2, 2), (-6.4, 2.9, 0.0, 3))):
        extra.append(era.add_instance(f'NewFarmhouse_{i}', farm[vi]['mesh'], loc=(x, y, .046), rot_z=rot, instant=False,
                                      birth=1.35 + i * .24, dur=.45))
    era.finalize()
    return era


# ----------------------------------------------------------------------------
# Cut 4: 1920s - early 1930s (Taisho / early Showa)
# ----------------------------------------------------------------------------
def build_era_1920():
    fs, fe, _, _ = CUTS['1920']
    era = Era('1920', '03_1920s_Taisho_Showa', [(fs, fe)], cut_start_for_pops=fs)
    add_cover(era)
    rng = random.Random(1920)
    # ground base
    mb = MeshBuilder()
    mb.box(-TRN_X + .02, TRN_X - .02, -TRN_Y + .02, TRN_Y - .02, 0.004, 0.018, 'ground_urban')
    era.add('Ground_Base', mb, instant=True)
    # leftover fields at the edges of the growing town
    fmb = MeshBuilder()
    for (x0, x1, y0, y1, mat) in ((-7.45, -5.65, -11.65, -10.55, 'field_olive'), (3.2, 5.3, 9.9, 11.6, 'field_green'),
                                   (6.05, 7.45, -11.65, -10.9, 'field_dry'), (-7.45, -6.15, 10.4, 11.6, 'field_green')):
        fmb.box(x0, x1, y0, y1, 0.018, 0.029, mat)
    era.add('Fields_Remnant', fmb, instant=True)
    # roads / plaza / sidewalks
    mb = MeshBuilder()
    mb.box(-7.55, 7.55, -5.95, -4.58, 0.030, 0.043, 'road_asphalt_l')
    mb.box(-7.55, 7.55, -4.58, -4.38, 0.030, 0.056, 'sidewalk_warm')
    mb.box(-7.55, 7.55, -6.15, -5.95, 0.030, 0.056, 'sidewalk_warm')
    mb.box(-7.55, 7.55, 4.86, 5.44, 0.030, 0.043, 'road_asphalt_l')
    mb.box(3.44, 4.04, -4.35, 11.6, 0.030, 0.043, 'road_asphalt_l')
    mb.box(3.04, 4.42, -2.35, 2.85, 0.030, 0.047, 'plaza')
    mb.box(-3.35, -2.50, -1.15, 1.65, 0.030, 0.047, 'sidewalk_warm')
    mb.box(-7.55, -3.35, -0.48, 0.92, 0.030, 0.040, 'road_dirt')
    era.add('Roads_1920s', mb, instant=True)
    # ---- railway lines (schematic colours) ----
    # Yamanote (formerly Nippon Railway) double track, N-S
    for i, xx in enumerate((-0.35, 0.75)):
        tmb = track_mb([(0.0, 0.0), (0.0, 22.95)], gauge=.29, ballast_w=.56, ballast_mat='ballast_blue',
                       tie_mat='tie_brown', stripe_mat='route_nippon', z=0.0, tie_spacing=.36)
        era.add(f'Track_Yamanote_{i+1}', tmb, loc=(xx, -11.42, 0.03), instant=True)
    # Chuo (formerly Kobu Railway) double track, E-W
    for i, yy in enumerate((-2.85, -3.62)):
        tmb = track_mb([(-7.55, 0.0), (7.55, 0.0)], gauge=.29, ballast_w=.54, ballast_mat='ballast_orange',
                       tie_mat='tie_brown', stripe_mat='route_chuo', z=0.0, tie_spacing=.36)
        era.add(f'Track_Chuo_{i+1}', tmb, loc=(0.0, yy, 0.03), instant=True)
    # Keio electric tramway along the southern avenue
    kmb = track_mb([(-7.55, 0.0), (7.55, 0.0)], gauge=.25, ballast_w=.42, ballast_mat='ballast_gray',
                   tie_mat='tie_brown', stripe_mat='route_keio', z=0.0, tie_spacing=.40)
    era.add('Track_Keio_Tram', kmb, loc=(0.0, -5.18, 0.03), instant=True)
    # Odakyu terminus from the west
    omb = track_mb([(-7.55, 0.0), (-2.74, 0.0)], gauge=.27, ballast_w=.46, ballast_mat='ballast_gray',
                   tie_mat='tie_brown', stripe_mat='route_odakyu', z=0.0, tie_spacing=.38)
    era.add('Track_Odakyu', omb, loc=(0.0, 0.18, 0.03), instant=True)
    # platforms
    y_plat = platform_mb(xc=.20, y0=-1.80, y1=4.30, w=.44, top=.17, bottom=.035)
    era.add('Platform_Yamanote', y_plat, loc=(0, 0, .03), instant=True)
    y_can = canopy_mb(xc=.20, y0=-1.45, y1=3.92, w=.50, eave_z=1.24, rh=.14, roof_mat='platform_roof',
                      post_mat='steel_dark', post_xs=[.02, .38], base_z=.17, thick_posts=.05, glass_strip=False)
    era.add('Canopy_Yamanote_1920s', y_can, loc=(0, 0, .03), instant=True)
    o_plat = platform_mb(xc=-2.92, y0=-1.02, y1=1.45, w=.48, top=.17, bottom=.035)
    era.add('Platform_Odakyu', o_plat, loc=(0, 0, .03), instant=True)
    o_can = canopy_mb(xc=-2.92, y0=-.82, y1=1.24, w=.50, eave_z=1.05, rh=.12, roof_mat='roof_slate',
                      post_mat='timber_dark', post_xs=[-3.10, -2.74], post_ys=[-.72, .2, 1.16],
                      base_z=.17, thick_posts=.05, glass_strip=False)
    era.add('Canopy_Odakyu_1920s', o_can, loc=(0, 0, .03), instant=True)
    # Keio tram stop
    kmb2 = MeshBuilder()
    kmb2.box(-.20, 1.15, -5.66, -5.42, .03, .16, 'platform')
    kmb2.box(-.12, 1.07, -5.47, -5.43, .16, .168, 'platform_yellow')
    kmb2.box(-.35, -.22, -5.68, -5.40, .045, .82, 'timber_dark')
    kmb2.box(-.42, -.18, -5.72, -5.37, .82, .88, 'roof_slate')
    era.add('Tram_Stop_Keio', kmb2, loc=(0, 0, 0), instant=True)
    # 3rd generation station building (1925, RC two-storey, stylised)
    era.add('Station_1925_RC', station_1920_mb(), loc=(2.12, 0.15, 0.046), instant=True, bevel=0.018)
    # ---- landmark commercial buildings (blank signs, no readable 3D text) ----
    landmarks = []
    specs_l = [
        ('DeptStore_A', 4.98, 2.12, dict(w=1.52, d=2.72, h=2.25, wall='bld_cream', win='window_dark', accent='roof_slate',
                                         floors=3, cols_s=2, cols_e=4, shopfront=True, roofbox=True, sign=True, glass_band=False)),
        ('DeptStore_B', 6.62, 2.15, dict(w=1.45, d=2.72, h=2.05, wall='bld_rose', win='window_dark', accent='roof_terracotta',
                                         floors=3, cols_s=2, cols_e=4, shopfront=True, roofbox=True, sign=True, glass_band=False)),
        ('Commercial_A', 4.96, -1.92, dict(w=1.46, d=2.92, h=1.58, wall='bld_sand', win='window_dark', accent='awning_green',
                                           floors=2, cols_s=2, cols_e=4, shopfront=True, roofbox=True, sign=True, glass_band=False)),
        ('Commercial_B', 6.60, -1.90, dict(w=1.42, d=2.92, h=1.78, wall='bld_olivegray', win='window_dark', accent='awning_red',
                                           floors=3, cols_s=2, cols_e=4, shopfront=True, roofbox=True, sign=False, glass_band=True)),
    ]
    avoid_l = []
    for i, (nm, lx, ly, kw) in enumerate(specs_l):
        r = random.Random(1920 + 50 + i)
        mb = make_block_mb(rng=r, lit_frac=0.0, base_mat='concrete_dark', **kw)
        ob = era.add(nm, mb, loc=(lx, ly, 0.046), birth=.12 + i * .12, dur=.50, bevel=0.015)
        w, d = kw['w'], kw['d']
        avoid_l.append((lx - w / 2 - .12, lx + w / 2 + .12, ly - d / 2 - .12, ly + d / 2 + .12))
        landmarks.append(ob)
    # ---- town scatter ----
    variants = make_town_variants_1920(1920)
    avoid = [(-1.08, 1.28, -11.7, 11.7), (-1.35, 3.28, -4.38, 5.12), (-7.6, 7.6, -4.06, -2.42),
             (-7.6, 7.6, -6.22, -4.46), (-7.6, 7.6, 4.78, 5.55), (3.34, 4.16, -4.4, 11.7),
             (-7.6, -2.36, -0.50, 1.72), (-3.34, -2.50, -1.25, 1.72), (-.46, 1.27, -5.80, -5.28),
             (-1.1, 4.45, -2.45, 2.95)] + avoid_l
    placed, prects = scatter_instances(era, 'TownBuilding', rng, variants, avoid, count=60, z=0.048,
                                       birth_base=.0, birth_radius=.05, birth_center=(0.8, 0.0),
                                       birth_jitter=.24, dur=.43, spacing=.20, max_tries=9000)
    # street/park trees
    rng_t = random.Random(1921)
    trees = make_tree_variants()
    scatter_instances(era, 'Tree', rng_t, trees, avoid + prects, count=16, z=0.050,
                      birth_base=.22, birth_radius=.06, birth_center=(0.8, 0.0), birth_jitter=.5,
                      dur=.45, spacing=.10, max_tries=9000)
    # ---- trains / tram / cars ----
    emu, Ley = make_emu_mb(body='train_green', lower='train_cream', stripe='route_nippon', roof='roof_slate', n_cars=2)
    t1 = era.add('Train_Yamanote_Electric', emu, loc=(.75, -9.5, 0.14), instant=True)
    key_axis(t1, 1, [(fs, -9.5), (fe, 8.5)], interp='LINEAR', auto_clamped=False)
    emu2, Lex = make_emu_mb(body='train_cream', lower='train_red', stripe='route_chuo', roof='roof_charcoal', n_cars=2)
    t2 = era.add('Train_Chuo_Electric', emu2, loc=(-7.3, -2.85, 0.14), rot_z=-math.pi / 2, instant=True)
    key_axis(t2, 0, [(fs, -7.3), (fe, 7.3)], interp='LINEAR', auto_clamped=False)
    trmb, _ = make_tram_mb(body='train_cream', lower='train_green', stripe='route_keio', roof='roof_slate')
    tr = era.add('Tram_Keio', trmb, loc=(7.0, -5.18, 0.14), rot_z=math.pi / 2, instant=True)
    key_axis(tr, 0, [(fs, 7.0), (fe, -7.0)], interp='LINEAR', auto_clamped=False)
    od, Lod = make_emu_mb(body='train_green', lower='train_cream', stripe='route_odakyu', roof='roof_slate', n_cars=2)
    to = era.add('Train_Odakyu', od, loc=(-6.4, 0.18, 0.14), rot_z=-math.pi / 2, instant=True)
    key_axis(to, 0, [(fs, -6.4), (fs + 42, -6.4), (fs + 100, -4.32), (fe, -4.32)], interp='BEZIER', auto_clamped=True)
    # small road vehicles
    for i, (col, kind, x0, y0, axis, v0, v1, rot) in enumerate((
            ('car_dark', 'car', -7.0, -4.94, 0, -7.0, 7.0, -math.pi / 2),
            ('car_white', 'taxi', 7.0, -5.48, 0, 7.0, -7.0, math.pi / 2),
            ('car_blue', 'truck', 3.74, -4.3, 1, -4.3, 10.6, 0.0))):
        cm = make_car_mb(color=col, kind=kind)
        car = era.add(f'RoadVehicle_{i+1}', cm, loc=(x0, y0, 0.048), rot_z=rot, instant=True)
        key_axis(car, axis, [(fs, v0), (fe, v1)], interp='LINEAR', auto_clamped=False)
    era.finalize()
    return era


# ----------------------------------------------------------------------------
# Cut 5: Postwar / high-growth era (1950s-1970s)
# ----------------------------------------------------------------------------
def build_era_1960():
    fs, fe, _, _ = CUTS['1960']
    era = Era('1960', '04_1960s_Postwar', [(fs, fe)], cut_start_for_pops=fs)
    add_cover(era, shrink_at=0.85, shrink_dur=1.05)
    rng = random.Random(1960)
    # ground
    mb = MeshBuilder()
    mb.box(-TRN_X + .02, TRN_X - .02, -TRN_Y + .02, TRN_Y - .02, 0.004, 0.018, 'ground_asphalt')
    era.add('Ground_Base', mb, instant=True)
    # roads / sidewalks / plazas with dashed lane markings
    mb = MeshBuilder()
    mb.box(-7.55, 7.55, -6.30, -5.10, 0.030, 0.043, 'road_asphalt')
    mb.box(-7.55, 7.55, -5.10, -4.92, 0.030, 0.058, 'sidewalk')
    mb.box(-7.55, 7.55, -6.48, -6.30, 0.030, 0.058, 'sidewalk')
    mb.box(-7.55, 7.55, -11.20, -10.40, 0.030, 0.043, 'road_asphalt')
    mb.box(-7.55, 7.55, -10.40, -10.24, 0.030, 0.058, 'sidewalk')
    mb.box(-7.55, 7.55, -11.36, -11.20, 0.030, 0.058, 'sidewalk')
    mb.box(4.55, 5.55, -11.36, 11.64, 0.030, 0.043, 'road_asphalt_l')
    mb.box(4.25, 4.55, -11.36, 11.64, 0.030, 0.058, 'sidewalk')
    mb.box(2.75, 4.58, -4.92, -3.05, 0.030, 0.047, 'plaza')
    mb.box(2.75, 4.58, 3.05, 4.82, 0.030, 0.047, 'plaza')
    mb.box(-4.32, -3.88, 2.55, 11.5, 0.030, 0.043, 'road_asphalt')
    mb.box(-3.88, -3.78, 2.55, 11.5, 0.030, 0.056, 'sidewalk')
    # dashed centre lines
    for k in range(15):
        xx = -7.0 + k * 1.0
        mb.box(xx - .22, xx + .22, -5.72, -5.68, 0.043, 0.046, 'line_white')
        mb.box(xx - .22, xx + .22, -10.82, -10.78, 0.043, 0.046, 'line_white')
    # crosswalk near the station south plaza
    for k in range(5):
        yy = -11.08 + k * .14
        mb.box(1.2, 2.2, yy - .04, yy + .04, 0.043, 0.046, 'line_white')
    era.add('Roads_1960s', mb, instant=True)
    # ---- JR tracks (5) ----
    tr_x = [-0.85, 0.05, 0.68, 1.53, 2.18]
    for i, xx in enumerate(tr_x):
        tmb = track_mb([(0.0, 0.0), (0.0, 22.75)], gauge=.29, ballast_w=.55, ballast_mat='ballast_modern',
                       tie_mat='tie_concrete', stripe_mat=None, z=0.0, tie_spacing=.34, stripe=False)
        era.add(f'Track_JR_{i+1}', tmb, loc=(xx, -11.30, 0.03), instant=True)
    # terminal private railway tracks in the south-west
    for i, xx in enumerate((-3.66, -3.28)):
        tmb = track_mb([(0.0, 0.0), (0.0, 8.42)], gauge=.27, ballast_w=.46, ballast_mat='ballast_gray',
                       tie_mat='tie_concrete', stripe_mat='route_keio', z=0.0, tie_spacing=.36)
        era.add(f'Track_Keio_{i+1}', tmb, loc=(xx, -11.30, 0.03), instant=True)
    for i, xx in enumerate((-2.52, -2.12)):
        tmb = track_mb([(0.0, 0.0), (0.0, 8.50)], gauge=.27, ballast_w=.46, ballast_mat='ballast_gray',
                       tie_mat='tie_concrete', stripe_mat='route_odakyu', z=0.0, tie_spacing=.36)
        era.add(f'Track_Odakyu_{i+1}', tmb, loc=(xx, -11.30, 0.03), instant=True)
    # platforms and canopies
    for i, (xc, w) in enumerate(((-0.40, .42), (1.105, .42))):
        era.add(f'Platform_JR_{i+1}', platform_mb(xc=xc, y0=-4.80, y1=4.22, w=w, top=.17, bottom=.035),
                loc=(0, 0, .03), instant=True)
    side_plat = MeshBuilder()
    side_plat.box(2.40, 2.75, -4.80, 4.22, .065, .20, 'platform')
    side_plat.box(2.695, 2.735, -4.72, 4.14, .20, .208, 'platform_yellow')
    era.add('Platform_JR_Side', side_plat, loc=(0, 0, 0), instant=True)
    for i, xc in enumerate((-0.40, 1.105)):
        can = canopy_mb(xc=xc, y0=-4.45, y1=3.86, w=.50, eave_z=1.32, rh=.17, roof_mat='platform_roof',
                        post_mat='steel_dark', post_xs=[xc - .18, xc + .18], base_z=.17, thick_posts=.055,
                        glass_strip=False)
        era.add(f'Canopy_JR_{i+1}', can, loc=(0, 0, .03), instant=True)
    can_side = canopy_mb(xc=2.58, y0=-4.40, y1=3.82, w=.38, eave_z=1.28, rh=.12, roof_mat='platform_roof',
                         post_mat='steel_dark', post_xs=[2.47, 2.69], base_z=.20, thick_posts=.045, glass_strip=False)
    era.add('Canopy_JR_Side', can_side, loc=(0, 0, 0), instant=True)
    # station building (1964)
    era.add('Station_1964_Building', station_1960_mb(), loc=(3.55, 0.0, 0.047), instant=True, bevel=0.022)
    # terminal department stores west
    term_kw = dict(w=1.00, d=5.20, h=3.35, wall='concrete_light', win='window_dark', accent='roof_slate',
                   floors=7, cols_s=2, cols_e=7, shopfront=True, roofbox=True, glass_band=True)
    mbk = make_block_mb(rng=random.Random(1961), base_mat='concrete_dark', **term_kw)
    era.add('Terminal_Keio_DeptStore', mbk, loc=(-3.47, -0.15, 0.047), instant=True, bevel=0.02)
    term_o = dict(w=1.35, d=5.40, h=2.98, wall='bld_cream', win='window_dark', accent='roof_slate',
                  floors=6, cols_s=3, cols_e=8, shopfront=True, roofbox=True, sign=True, glass_band=True)
    mbo = make_block_mb(rng=random.Random(1962), base_mat='concrete_dark', **term_o)
    era.add('Terminal_Odakyu_DeptStore', mbo, loc=(-2.225, 0.0, 0.047), instant=True, bevel=0.02)
    # ---- elevated expressway (Shuto-like, stylised) ----
    emb = MeshBuilder()
    emb.box(4.72, 5.38, -11.55, 11.55, 2.55, 2.82, 'concrete')
    emb.box(4.815, 5.285, -11.55, 11.55, 2.82, 2.832, 'road_asphalt')
    emb.box(4.72, 4.82, -11.55, 11.55, 2.82, 2.98, 'concrete_light')
    emb.box(5.28, 5.38, -11.55, 11.55, 2.82, 2.98, 'concrete_light')
    for yy in (-10.6, -8.0, -5.4, -2.8, -.2, 2.4, 5.0, 7.6, 10.2):
        emb.box(4.92, 5.18, yy - .15, yy + .15, 0.03, 2.55, 'concrete')
        emb.box(4.74, 5.36, yy - .16, yy + .16, 2.34, 2.55, 'concrete')
    for k in range(18):
        yy = -11.0 + k * 1.28
        emb.box(5.035, 5.065, yy, yy + .55, 2.832, 2.836, 'line_white')
    era.add('Expressway_Elevated', emb, loc=(0, 0, 0), birth=.25, dur=.60, bevel=0.0)
    # ---- west high-rise towers (rise late in the cut) ----
    tower_specs = [
        ('Tower60_A', -6.25, 7.0, dict(w=1.35, d=1.35, h=11.0, wall='tower_gray', accent='tower_steel', win='window_dark', style='box60', crown=1.2, spire=True, podium=True), 0.72, .82),
        ('Tower60_B', -6.35, 3.4, dict(w=1.50, d=1.25, h=12.0, wall='tower_beige', accent='tower_steel', win='window_dark', style='box60', crown=1.3, spire=True, podium=True), 0.95, .82),
        ('Tower60_C', -5.15, 5.2, dict(w=1.20, d=1.20, h=8.6, wall='tower_white', accent='tower_steel', win='window_dark', style='box60', crown=.9, spire=False, podium=True), 1.22, .80),
        ('Tower60_D', -6.25, -1.55, dict(w=1.38, d=1.30, h=9.6, wall='tower_slate', accent='tower_steel', win='window_dark', style='box60', crown=1.0, spire=False, podium=True), 1.08, .80),
        ('Tower60_E', -5.10, -7.55, dict(w=1.20, d=1.25, h=7.4, wall='tower_gray', accent='tower_steel', win='window_dark', style='box60', crown=.8, spire=False, podium=True), 1.36, .78),
        ('Tower60_F', -6.30, -8.45, dict(w=1.32, d=1.20, h=6.6, wall='tower_beige', accent='tower_steel', win='window_dark', style='box60', crown=.7, spire=False, podium=True), 1.50, .76),
        ('Tower60_G', -6.25, 10.05, dict(w=1.20, d=1.05, h=5.9, wall='tower_gray', accent='tower_steel', win='window_dark', style='box60', crown=.7, spire=False, podium=True), 1.64, .74),
    ]
    tower_rects = []
    for i, (nm, tx, ty, kw, birth, dd) in enumerate(tower_specs):
        mb = make_tower_mb(rng=random.Random(1960 + 10 + i), lit_frac=0.05, podium_mat='podium_stone', **kw)
        era.add(nm, mb, loc=(tx, ty, 0.048), birth=birth, dur=dd)
        w, d = kw['w'], kw['d']
        tower_rects.append((tx - w * .72 - .14, tx + w * .72 + .14, ty - d * .72 - .14, ty + d * .72 + .14))
    # ---- scattered mid-rise city blocks ----
    variants = make_midrise_variants_1960(1960)
    avoid = [(-1.30, 4.62, -11.65, 11.65), (4.40, 5.72, -11.65, 11.65), (-4.10, -1.26, -11.65, 2.74),
             (-4.44, -3.74, 2.55, 11.65), (-7.6, 7.6, -6.58, -4.84), (-7.6, 7.6, -11.65, -10.18),
             (-4.10, -1.50, -3.0, 2.8)] + tower_rects
    # dense east-side street wall (explicit row so the right half of the diorama reads as a city)
    east_avoid = []
    row_idx = [0, 1, 5, 2, 0, 3, 4, 1, 5, 2, 0, 3, 4]
    for i, yy in enumerate([-9.0, -7.36, -5.72, -4.08, -2.44, -.80, .84, 2.48, 4.12, 5.76, 7.40, 9.04, 10.68]):
        v = variants[row_idx[i] % len(variants)]
        bx = 6.68
        ob = era.add_instance(f'EastRow1960_{i+1:02d}', v['mesh'], loc=(bx, yy, 0.048), rot_z=0.0, instant=False,
                              birth=.02 + .055 * i + rng.uniform(0, .07), dur=.40, style='uniform')
        east_avoid.append((5.72, 7.6, yy - v['d'] / 2 - .06, yy + v['d'] / 2 + .06))
    placed, prects = scatter_instances(era, 'CityBlock1960', rng, variants, avoid + east_avoid, count=8, z=0.048,
                                       birth_base=.0, birth_radius=.04, birth_center=(1.0, 0.0),
                                       birth_jitter=.14, dur=.40, spacing=.12, max_tries=40000)
    # a few street trees
    rng_t = random.Random(1963)
    trees = make_tree_variants()
    scatter_instances(era, 'Tree', rng_t, trees, avoid + east_avoid + prects, count=10, z=0.050,
                      birth_base=.35, birth_radius=.07, birth_center=(1.0, 0.0), birth_jitter=.6,
                      dur=.45, spacing=.08, max_tries=12000)
    # ---- trains ----
    t_g, Lg = make_commuter_train(stripe='train_yamanote', body='train_cream', roof='train_roof', door='train_silver',
                                  n_cars=3, car_len=1.12, width=.36, height=.46, era='1960')
    t1 = era.add('Train_JNR_Yamanote', t_g, loc=(.05, -10.1, 0.14), instant=True)
    key_axis(t1, 1, [(fs, -10.1), (fe, 10.1)], interp='LINEAR', auto_clamped=False)
    t_o, Lo = make_commuter_train(stripe='train_chuo', body='train_silver', roof='train_roof', door='train_silver',
                                  n_cars=3, car_len=1.12, width=.36, height=.46, era='1960')
    t2 = era.add('Train_JNR_Chuo', t_o, loc=(1.53, 10.1, 0.14), rot_z=math.pi, instant=True)
    key_axis(t2, 1, [(fs, 10.1), (fe, -10.1)], interp='LINEAR', auto_clamped=False)
    t_p, Lp = make_commuter_train(stripe='train_yamanote', body='train_cream', roof='train_roof', door='train_silver',
                                  n_cars=2, car_len=1.12, width=.36, height=.46, era='1960')
    era.add('Train_JNR_Parked', t_p, loc=(2.18, 0.35, 0.14), instant=True)
    od, Lod = make_commuter_train(stripe='train_odakyu', body='train_silver', roof='train_roof', door='train_silver',
                                  n_cars=2, car_len=1.05, width=.35, height=.44, era='1960')
    to = era.add('Train_Odakyu_1960s', od, loc=(-2.12, -0.3, 0.14), rot_z=math.pi, instant=True)
    key_axis(to, 1, [(fs, -0.3), (fe, -5.9)], interp='LINEAR', auto_clamped=False)
    ke, Lke = make_commuter_train(stripe='train_keio', body='train_silver', roof='train_roof', door='train_silver',
                                  n_cars=2, car_len=1.05, width=.35, height=.44, era='1960')
    tk = era.add('Train_Keio_1960s', ke, loc=(-3.28, -0.1, 0.14), rot_z=math.pi, instant=True)
    key_axis(tk, 1, [(fs, -0.1), (fe, -5.4)], interp='LINEAR', auto_clamped=False)
    # ---- road vehicles ----
    for i, (col, kind, x, y, axis, v0, v1, rot, zz) in enumerate((
            ('car_white', 'car', -7.0, -5.48, 0, -7.0, 7.0, -math.pi / 2, .048),
            ('car_blue', 'taxi', 7.0, -5.88, 0, 7.0, -7.0, math.pi / 2, .048),
            ('car_red', 'truck', -6.6, -10.82, 0, -6.6, 6.6, -math.pi / 2, .048),
            ('car_dark', 'car', 6.4, -10.60, 0, 6.4, -6.4, math.pi / 2, .048),
            ('bus_green', 'bus', -3.94, 11.1, 1, 11.1, 3.4, math.pi, .048),
            ('car_yellow', 'taxi', 4.93, -10.4, 1, -10.4, 10.4, 0.0, 2.84),
            ('car_white', 'car', 5.17, 10.4, 1, 10.4, -10.4, math.pi, 2.84),
            ('car_blue', 'car', 4.93, 9.2, 1, 9.2, -10.0, math.pi, 2.84),
            ('car_red', 'car', 5.17, -9.8, 1, -9.8, 9.6, 0.0, 2.84),
            ('car_dark', 'truck', 4.93, 2.0, 1, 2.0, 10.8, 0.0, 2.84),
            ('car_white', 'car', 5.17, -1.0, 1, -1.0, -10.6, math.pi, 2.84))):
        cm = make_car_mb(color=col, kind=kind)
        car = era.add(f'Vehicle_{i+1:02d}', cm, loc=(x, y, zz), rot_z=rot, instant=True)
        key_axis(car, axis, [(fs, v0), (fe, v1)], interp='LINEAR', auto_clamped=False)
    # ---- underground cutaway (revealed as the earth cover shrinks) ----
    build_underground(era, modern=False, tag='1960')
    era.finalize()
    return era


# ----------------------------------------------------------------------------
# Cut 1 & 6: Modern Shinjuku (stylised miniature)
# ----------------------------------------------------------------------------
def key_two_cuts(obj, axis, a1, a2, b1, b2):
    keys = [(1, a1), (CUT1[1], a2), (CUT1[1] + 1, a1), (1020, a1), (1021, b1), (1200, b2)]
    key_axis(obj, axis, keys, interp='LINEAR', auto_clamped=False)


def build_era_modern():
    era = Era('MODERN', '05_Modern', [(1, CUT1[1]), (1021, 1200)], cut_start_for_pops=1021)
    add_cover(era, modern=True)
    rng = random.Random(2024)
    # ground
    mb = MeshBuilder()
    mb.box(-TRN_X + .02, TRN_X - .02, -TRN_Y + .02, TRN_Y - .02, 0.004, 0.018, 'ground_asphalt')
    era.add('Ground_Base', mb, instant=True)
    # roads, sidewalks, plazas, lane markings
    mb = MeshBuilder()
    mb.box(5.10, 5.72, -11.34, 11.55, 0.030, 0.043, 'road_asphalt')
    mb.box(4.95, 5.10, -11.34, 11.55, 0.030, 0.058, 'sidewalk')
    mb.box(5.72, 5.90, -11.34, 11.55, 0.030, 0.058, 'sidewalk')
    mb.box(-7.55, 7.55, -11.18, -10.36, 0.030, 0.043, 'road_asphalt')
    mb.box(-7.55, 7.55, -10.36, -10.18, 0.030, 0.058, 'sidewalk')
    mb.box(-7.55, 7.55, -11.34, -11.18, 0.030, 0.058, 'sidewalk')
    mb.box(-4.30, -3.84, 2.9, 11.5, 0.030, 0.043, 'road_asphalt')
    mb.box(-3.84, -3.74, 2.9, 11.5, 0.030, 0.058, 'sidewalk')
    mb.box(-4.42, -4.30, 2.9, 11.5, 0.030, 0.058, 'sidewalk')
    mb.box(-7.55, -4.42, 4.66, 5.22, 0.030, 0.043, 'road_asphalt')
    mb.box(3.28, 5.10, -6.12, -4.88, 0.030, 0.047, 'plaza')
    mb.box(3.28, 4.94, 2.82, 4.86, 0.030, 0.047, 'plaza')
    mb.box(3.28, 3.60, -9.36, -6.12, 0.030, 0.058, 'sidewalk')
    mb.box(3.28, 3.60, -10.18, -9.36, 0.030, 0.047, 'plaza')
    # lane dashes: east road, south road, west road
    for k in range(23):
        yy = -11.0 + k * 1.0
        mb.box(5.394, 5.426, yy, yy + .52, 0.043, 0.046, 'line_white')
    for k in range(15):
        xx = -7.0 + k * 1.0
        mb.box(xx, xx + .52, -10.787, -10.753, 0.043, 0.046, 'line_white')
    for k in range(9):
        yy = 3.3 + k * 1.0
        mb.box(-4.087, -4.053, yy, yy + .50, 0.043, 0.046, 'line_white')
    # stop line + zebra crossing across east road near the station south plaza
    for k in range(4):
        xx = 5.14 + k * .145
        mb.box(xx, xx + .075, -6.45, -5.55, 0.043, 0.046, 'line_white')
    for k in range(5):
        yy = -11.08 + k * .14
        mb.box(1.3, 2.5, yy, yy + .07, 0.043, 0.046, 'line_white')
        mb.box(4.1, 4.9, yy, yy + .07, 0.043, 0.046, 'line_white')
    era.add('Roads_Modern', mb, instant=True)
    # ---- JR tracks (6) ----
    tr_x = [-0.90, 0.04, 0.62, 1.56, 2.14, 3.08]
    for i, xx in enumerate(tr_x):
        tmb = track_mb([(0.0, 0.0), (0.0, 22.7)], gauge=.29, ballast_w=.54, ballast_mat='ballast_modern',
                       tie_mat='tie_concrete', stripe_mat=None, z=0.0, tie_spacing=.32, stripe=False)
        era.add(f'Track_JR_{i+1}', tmb, loc=(xx, -11.20, 0.03), instant=True)
    # Odakyu/Keio approach tracks from the south
    for i, xx in enumerate((-3.66, -3.28)):
        tmb = track_mb([(0.0, 0.0), (0.0, 8.50)], gauge=.27, ballast_w=.46, ballast_mat='ballast_modern',
                       tie_mat='tie_concrete', stripe_mat='route_keio', z=0.0, tie_spacing=.34)
        era.add(f'Track_Keio_{i+1}', tmb, loc=(xx, -11.25, 0.03), instant=True)
    for i, xx in enumerate((-2.52, -2.12)):
        tmb = track_mb([(0.0, 0.0), (0.0, 8.42)], gauge=.27, ballast_w=.46, ballast_mat='ballast_modern',
                       tie_mat='tie_concrete', stripe_mat='route_odakyu', z=0.0, tie_spacing=.34)
        era.add(f'Track_Odakyu_{i+1}', tmb, loc=(xx, -11.25, 0.03), instant=True)
    # ---- platforms ----
    for i, xc in enumerate((-0.43, 1.09, 2.61)):
        era.add(f'Platform_JR_{i+1}', platform_mb(xc=xc, y0=-5.00, y1=4.20, w=.44, top=.17, bottom=.035),
                loc=(0, 0, .03), instant=True)
    # grand station canopy (one big gable roof over the platforms)
    can = canopy_mb(xc=1.09, y0=-4.42, y1=3.92, w=4.45, eave_z=1.82, rh=.55, roof_mat='platform_roof_modern',
                    post_mat='steel', post_xs=[-.63, 1.09, 2.60], post_ys=[-4.2, -2.1, 0.0, 2.1, 3.8],
                    base_z=.17, thick_posts=.065, glass_strip=False, valance=True)
    # skylight along the ridge
    can.box(1.09 - .34, 1.09 + .34, -4.02, 3.52, 1.82 + .55 + .005, 1.82 + .55 + .05, 'glass_light')
    for yy in (-4.0, -2.0, 0.0, 2.0, 3.5):
        can.box(1.09 - .40, 1.09 + .40, yy - .035, yy + .035, 1.82 + .55 - .01, 1.82 + .55 + .065, 'steel')
    # glazed skylight bays along both roof slopes (makes the canopy read as a glass train shed)
    for dx in (-1.66, -1.10, -.52, .52, 1.10, 1.66):
        zc = 1.82 + .55 - .2472 * abs(dx) + .012
        for (ya, yb) in ((-4.28, -3.15), (-3.05, -1.92), (-1.82, -.69), (-.59, .54), (.64, 1.77), (1.87, 3.00), (3.10, 3.78)):
            can.box(1.09 + dx - .060, 1.09 + dx + .060, ya, yb, zc, zc + .022, 'glass_light')
    can.box(1.09 - .045, 1.09 + .045, -4.44, 3.94, 1.82 + .55 + .03, 1.82 + .55 + .085, 'tower_steel')
    can.box(1.09 - 2.20, 1.09 - 2.13, -4.44, 3.94, 1.82 - .02, 1.82 + .045, 'tower_steel')
    can.box(1.09 + 2.13, 1.09 + 2.20, -4.44, 3.94, 1.82 - .02, 1.82 + .045, 'tower_steel')
    era.add('Canopy_JR_Grand', can, loc=(0, 0, .03), instant=True)
    # stair / escalator pavilions on platforms
    for i, (sx, sy) in enumerate(((-0.43, 2.35), (1.09, -3.10), (2.61, 1.85))):
        sm = MeshBuilder()
        sm.box(sx - .13, sx + .13, sy - .30, sy + .30, .17, .78, 'glass_dark')
        sm.box(sx - .16, sx + .16, sy - .33, sy + .33, .78, .84, 'tower_steel')
        for dx in (-.12, .12):
            sm.box(sx + dx - .02, sx + dx + .02, sy - .29, sy - .25, .17, .78, 'steel')
        sm.box(sx - .08, sx + .08, sy + .12, sy + .28, .58, .78, 'light_warm')
        era.add(f'Platform_Pavilion_{i+1}', sm, loc=(0, 0, .03), instant=True)
    # ---- station complex east ----
    era.add('Station_Modern_East', station_modern_east_mb(), loc=(4.175, -1.05, 0.047), instant=True, bevel=0.022)
    annex = make_tower_mb(w=1.38, d=1.86, h=4.9, wall='tower_slate', accent='tower_steel', win='window_blue',
                          style='slab', rng=random.Random(2031), lit_frac=.22, floors=9, podium=False,
                          crown=.9, spire=False, top_mat='tower_gray')
    era.add('Station_North_Annex', annex, loc=(4.18, 3.86, 0.047), instant=True)
    # ---- terminal department stores west ----
    keio = make_block_mb(w=1.10, d=4.9, h=4.3, wall='bld_sand', win='window_blue', accent='tower_slate',
                         floors=8, cols_s=2, cols_e=7, rng=random.Random(2032), lit_frac=.22, shopfront=True,
                         roofbox=True, glass_band=True, sign=True, base_mat='podium_stone')
    era.add('Terminal_Keio', keio, loc=(-3.60, -0.15, 0.047), instant=True, bevel=0.022)
    odakyu = make_block_mb(w=1.43, d=5.8, h=4.9, wall='tower_beige', win='window_blue', accent='tower_steel',
                           floors=9, cols_s=3, cols_e=9, rng=random.Random(2033), lit_frac=.24, shopfront=True,
                           roofbox=True, glass_band=False, sign=True, base_mat='podium_stone')
    era.add('Terminal_Odakyu', odakyu, loc=(-2.265, -0.30, 0.047), instant=True, bevel=0.022)
    # ---- south commercial complex ----
    podium = make_block_mb(w=3.5, d=3.35, h=2.55, wall='bld_cream', win='window_blue', accent='tower_slate',
                           floors=5, cols_s=7, cols_e=6, rng=random.Random(2034), lit_frac=.25, shopfront=True,
                           roofbox=True, glass_band=True, sign=True, base_mat='podium_stone')
    era.add('South_Complex_Podium', podium, loc=(1.55, -7.65, 0.047), instant=True, bevel=0.025)
    st_a = make_tower_mb(w=1.05, d=1.7, h=4.5, wall='tower_gray', accent='tower_steel', win='window_blue',
                         style='slab', rng=random.Random(2035), lit_frac=.25, floors=9, podium=False,
                         crown=.8, spire=True)
    era.add('South_Complex_TowerA', st_a, loc=(0.65, -7.75, 2.60), instant=True)
    st_b = make_tower_mb(w=1.05, d=1.75, h=3.8, wall='tower_beige', accent='tower_steel', win='window_blue',
                         style='slab', rng=random.Random(2036), lit_frac=.25, floors=7, podium=False,
                         crown=.7, spire=False)
    era.add('South_Complex_TowerB', st_b, loc=(2.45, -7.95, 2.60), instant=True)
    # bus terminal (canopy on columns + buses)
    bt = MeshBuilder()
    bt.box(3.56, 5.02, -9.36, -6.08, 0.030, 0.050, 'concrete_dark')
    bt.box(3.58, 5.00, -9.34, -6.10, 1.05, 1.19, 'concrete_light')
    bt.box(3.58, 5.00, -6.19, -6.10, 1.04, 1.22, 'awning_green')
    for cx in (3.67, 4.30, 4.93):
        for cy in (-9.24, -7.70, -6.20):
            bt.box(cx - .045, cx + .045, cy - .045, cy + .045, .05, 1.05, 'steel')
    bt.box(3.58, 5.00, -7.76, -6.10, 1.19, 1.26, 'awning_green')
    for k in range(3):
        bt.box(3.95 + k * .42, 4.02 + k * .42, -9.2, -9.0, 1.015, 1.05, 'light_warm')
    era.add('Bus_Terminal_Canopy', bt, instant=True, bevel=0.015)
    for i, (col, bx, by, rz) in enumerate((('bus_cream', 4.05, -8.55, 0.0), ('bus_green', 4.62, -7.2, math.pi),
                                            ('bus_cream', 3.96, -7.1, 0.0))):
        bm = make_car_mb(color=col, kind='bus') if False else None
        if col == 'bus_cream':
            bm = make_car_mb(color='bus_cream', kind='bus')
        else:
            bm = make_car_mb(color='bus_green', kind='bus')
        bus = era.add(f'Bus_Terminal_{i+1}', bm, loc=(bx, by, 0.052), rot_z=rz, instant=True)
        if i == 0:
            key_two_cuts(bus, 1, -8.55, -6.45, -8.7, -6.5)
    # ---- plaza trees ----
    trmb = make_tree_mb(leaf='leaf_mid', style=0, trunk_h=.48, crown_r=.26)
    trmesh = mb_to_mesh(trmb, 'MODERN__PlazaTree')
    for i, (tx, ty) in enumerate(((3.68, -2.15), (4.55, -5.38), (3.62, -5.38), (3.85, 4.15), (4.55, 4.30), (3.85, 3.35))):
        era.add_instance(f'PlazaTree_{i+1}', trmesh, loc=(tx, ty, 0.048), scale=(1.0, 1.0, 1.0), instant=True)
    # ---- east side towers ----
    east_tower_specs = [
        ('EastTower_A', 6.56, 2.15, dict(w=1.42, d=1.70, h=7.7, wall='bld_teal', accent='tower_slate', win='window_blue', style='slab', crown=1.0, spire=True, podium=True)),
        ('EastTower_B', 6.56, 7.70, dict(w=1.36, d=1.60, h=6.5, wall='tower_gray', accent='tower_steel', win='window_blue', style='slab', crown=.9, spire=False, podium=True)),
        ('EastTower_C', 6.56, -3.70, dict(w=1.32, d=1.68, h=5.8, wall='tower_beige', accent='tower_steel', win='window_blue', style='tiered', crown=.8, spire=False, podium=True)),
    ]
    east_rects = []
    for i, (nm, tx, ty, kw) in enumerate(east_tower_specs):
        mb = make_tower_mb(rng=random.Random(2040 + i), lit_frac=.25, floors=14, podium_mat='podium_stone', **kw)
        era.add(nm, mb, loc=(tx, ty, 0.048), instant=True)
        w, d = kw['w'], kw['d']
        east_rects.append((tx - w * .72 - .12, tx + w * .72 + .12, ty - d * .72 - .12, ty + d * .72 + .12))
    # ---- west high-rise cluster ----
    # civic twin-tower centre (inspired by a civic building, not a replica)
    pod = MeshBuilder()
    pod.box(-7.48, -5.62, 6.48, 8.32, 0.03, 2.55, 'podium_stone')
    facade_windows(pod, -7.48, -5.62, 6.48, 8.32, 0.38, 2.42, 7, 3, win_mat='glass_blue', sides='SN', wfrac=.72, hfrac=.58)
    facade_windows(pod, -7.48, -5.62, 6.48, 8.32, 0.38, 2.42, 7, 3, win_mat='glass_blue', sides='EW', wfrac=.72, hfrac=.58)
    pod.box(-7.52, -5.58, 6.44, 8.36, 2.48, 2.60, 'tower_steel')
    pod.box(-7.24, -5.86, 6.74, 8.06, 2.58, 3.02, 'tower_steel')
    pod.box(-7.34, -7.18, 7.32, 7.48, 3.0, 3.48, 'steel_dark')
    era.add('Civic_Center_Podium', pod, loc=(0, 0, 0), instant=True, bevel=0.02)
    twin_a = make_tower_mb(w=.78, d=1.42, h=11.3, wall='tower_white', accent='tower_steel', win='window_blue',
                           style='twin', rng=random.Random(2050), lit_frac=.2, floors=23, podium=False,
                           crown=1.25, spire=True, top_mat='tower_gray')
    era.add('Civic_Center_TwinA', twin_a, loc=(-6.98, 7.40, 2.96), instant=True)
    twin_b = make_tower_mb(w=.78, d=1.42, h=12.2, wall='tower_gray', accent='tower_steel', win='window_blue',
                           style='twin', rng=random.Random(2051), lit_frac=.2, floors=25, podium=False,
                           crown=1.25, spire=True, top_mat='tower_white')
    era.add('Civic_Center_TwinB', twin_b, loc=(-6.12, 7.40, 2.96), instant=True)
    # tiered park tower
    t_park = make_tower_mb(w=1.66, d=1.66, h=13.0, wall='tower_blue', accent='tower_steel', win='window_blue',
                           style='tiered', rng=random.Random(2052), lit_frac=.2, podium=True, podium_mat='podium_stone',
                           crown=1.1, spire=True)
    era.add('West_Tiered_Tower', t_park, loc=(-6.25, 3.55, 0.048), instant=True)
    # slab office towers
    slab_specs = [
        ('West_Slab_A', -6.55, 0.15, dict(w=1.55, d=1.30, h=10.6, wall='tower_steel', accent='tower_steel', win='window_blue', crown=.9, spire=False, floors=21)),
        ('West_Slim_B', -4.95, 1.35, dict(w=1.00, d=1.20, h=9.8, wall='tower_slate', accent='tower_steel', win='window_blue', crown=.8, spire=True, floors=20)),
        ('West_Slab_C', -6.55, -3.35, dict(w=1.50, d=1.25, h=8.6, wall='tower_beige', accent='tower_steel', win='window_blue', crown=.8, spire=False, floors=18)),
        ('SouthWest_Tower_A', -6.35, -7.50, dict(w=1.55, d=1.55, h=7.4, wall='tower_gray', accent='tower_steel', win='window_blue', crown=.9, spire=False, floors=15)),
        ('SouthWest_Tower_B', -4.70, -8.20, dict(w=1.15, d=1.35, h=6.2, wall='tower_beige', accent='tower_steel', win='window_blue', crown=.7, spire=False, floors=13)),
        ('SouthWest_Tower_C', -6.30, -9.55, dict(w=1.40, d=1.10, h=5.2, wall='tower_white', accent='tower_steel', win='window_blue', crown=.6, spire=False, floors=11)),
        ('NorthWest_Tower_A', -6.30, 10.10, dict(w=1.45, d=1.15, h=7.8, wall='tower_gray', accent='tower_steel', win='window_blue', crown=.9, spire=True, floors=16)),
        ('NorthWest_Tower_B', -4.90, 10.20, dict(w=1.00, d=1.20, h=6.0, wall='tower_beige', accent='tower_steel', win='window_blue', crown=.7, spire=False, floors=12)),
    ]
    for i, (nm, tx, ty, kw) in enumerate(slab_specs):
        mb = make_tower_mb(style='slab', rng=random.Random(2060 + i), lit_frac=.22, podium=True,
                           podium_mat='podium_stone', **kw)
        era.add(nm, mb, loc=(tx, ty, 0.048), instant=True)
    # cocoon-like elliptical tower
    coc = make_cocoon_mb(w=1.35, d=1.35, h=11.0)
    era.add('West_Cocoon_Tower', coc, loc=(-4.95, -4.95, 0.048), instant=True)
    # slim modern office infill on the north-west street
    wn = make_block_mb(w=.96, d=2.55, h=3.45, wall='bld_sand', win='window_blue', accent='awning_green',
                       floors=8, cols_s=2, cols_e=5, rng=random.Random(2075), lit_frac=.25, shopfront=True,
                       roofbox=True, sign=True, glass_band=False, base_mat='podium_stone')
    era.add('NorthWest_Infill', wn, loc=(-4.98, 6.75, 0.048), instant=True, bevel=0.018)
    # ---- modern infill buildings on the east strip ----
    mvars = make_modern_variants(2024)
    avoid = [(-6.0, 5.10, -11.65, 11.65), (4.90, 5.95, -11.65, 11.65), (-7.6, 7.6, -6.15, -4.86),
             (-7.6, 7.6, 2.80, 4.98), (-4.44, -3.72, 2.84, 11.65), (-7.6, 7.6, 4.54, 5.34), (-5.62, -4.32, 5.28, 8.22),
             (-7.6, 7.6, -11.65, -10.16), (-4.2, -1.46, -11.65, 2.75), (-4.12, -3.0, -3.05, 2.75)] + east_rects
    scatter_instances(era, 'ModernInfill', rng, mvars, avoid, count=9, z=0.048, custom_birth=lambda x, y, v, r: 0.0,
                      dur=.5, spacing=.10, max_tries=40000, instant=True)
    # ---- trains ----
    # 1) Yamanote-style, northbound
    y1, Ly1 = make_commuter_train(stripe='train_yamanote', body='train_silver', roof='train_roof', door='train_silver',
                                  n_cars=4, car_len=1.12, width=.36, height=.46)
    tr1 = era.add('Train_Modern_Yamanote', y1, loc=(.04, -10.9, 0.14), instant=True)
    key_two_cuts(tr1, 1, -10.9, 4.0, -8.0, 2.2)
    # 2) Chuo-style, southbound
    y2, Ly2 = make_commuter_train(stripe='train_chuo', body='train_silver', roof='train_roof', door='train_silver',
                                  n_cars=4, car_len=1.12, width=.36, height=.46)
    tr2 = era.add('Train_Modern_Chuo', y2, loc=(1.56, 10.9, 0.14), rot_z=math.pi, instant=True)
    key_two_cuts(tr2, 1, 10.9, -3.0, 7.0, -3.6)
    # 3) parked train at the east platform
    y3, Ly3 = make_commuter_train(stripe='train_yamanote', body='train_silver', roof='train_roof', door='train_silver',
                                  n_cars=3, car_len=1.12, width=.36, height=.46)
    era.add('Train_Modern_Parked', y3, loc=(3.08, 0.30, 0.14), instant=True)
    # 4) extra train visible only in Cut 6 (hidden below the table during Cut 1)
    y4, Ly4 = make_commuter_train(stripe='train_chuo', body='train_silver', roof='train_roof', door='train_silver',
                                  n_cars=4, car_len=1.12, width=.36, height=.46)
    tr4 = era.add('Train_Modern_ExtraCut6', y4, loc=(2.14, 6.2, 0.14), instant=True)
    key_axis(tr4, 2, [(1, -30.0), (1020, -30.0), (1021, 0.14), (1200, 0.14)], interp='CONSTANT', auto_clamped=False)
    key_axis(tr4, 1, [(1, 6.2), (1020, 6.2), (1021, 5.8), (1200, -3.2)], interp='LINEAR', auto_clamped=False)
    # 5) Odakyu-style, leaving the west terminal southbound
    y5, Ly5 = make_commuter_train(stripe='train_odakyu', body='train_silver', roof='train_roof', door='train_silver',
                                  n_cars=3, car_len=1.08, width=.35, height=.45)
    tr5 = era.add('Train_Modern_Odakyu', y5, loc=(-2.12, -0.2, 0.14), rot_z=math.pi, instant=True)
    key_two_cuts(tr5, 1, -0.2, -7.2, -0.8, -9.2)
    # 6) Keio-style, leaving the west terminal southbound
    y6, Ly6 = make_commuter_train(stripe='train_keio', body='train_silver', roof='train_roof', door='train_silver',
                                  n_cars=3, car_len=1.08, width=.35, height=.45)
    tr6 = era.add('Train_Modern_Keio', y6, loc=(-3.28, -0.2, 0.14), rot_z=math.pi, instant=True)
    key_two_cuts(tr6, 1, -0.2, -7.4, -0.8, -9.0)
    # ---- road traffic ----
    # east road: x=5.26 northbound, x=5.56 southbound
    for i, (col, kind, x, y1a, y1b, y6a, y6b, rot) in enumerate((
            ('car_white', 'taxi', 5.26, -10.9, 9.8, -8.8, 10.4, 0.0),
            ('car_red', 'car', 5.56, 10.7, -9.9, 8.6, -10.4, math.pi),
            ('car_blue', 'car', 5.26, -3.8, 10.9, 1.4, 10.9, 0.0),
            ('car_dark', 'taxi', 5.56, 1.2, -10.7, -0.8, -10.8, math.pi))):
        cm = make_car_mb(color=col, kind=kind)
        car = era.add(f'Car_EastRoad_{i+1}', cm, loc=(x, y1a, 0.048), rot_z=rot, instant=True)
        key_two_cuts(car, 1, y1a, y1b, y6a, y6b)
    # south road: y=-10.60 eastbound, y=-10.94 westbound
    for i, (col, kind, y, x1a, x1b, x6a, x6b, rot) in enumerate((
            ('car_yellow', 'taxi', -10.60, -6.8, 6.8, -5.8, 7.0, -math.pi / 2),
            ('car_white', 'car', -10.94, 6.8, -6.8, 6.6, -6.9, math.pi / 2),
            ('car_red', 'car', -10.60, -3.3, 2.3, -6.6, -2.2, -math.pi / 2))):
        cm = make_car_mb(color=col, kind=kind)
        car = era.add(f'Car_SouthRoad_{i+1}', cm, loc=(x1a, y, 0.048), rot_z=rot, instant=True)
        key_two_cuts(car, 0, x1a, x1b, x6a, x6b)
    # west road
    cm = make_car_mb(color='car_blue', kind='car')
    car = era.add('Car_WestRoad', cm, loc=(-3.96, 10.6, 0.048), rot_z=math.pi, instant=True)
    key_two_cuts(car, 1, 10.6, 3.6, 10.8, 4.0)
    # ---- underground cutaway (already open in Cut 6, closed in Cut 1) ----
    build_underground(era, modern=True, tag='modern')
    era.finalize()
    return era


# ----------------------------------------------------------------------------
# Lighting, world, camera
# ----------------------------------------------------------------------------
def setup_world_and_lights():
    scene = SCENE
    # world: deep, quiet studio tone
    world = bpy.data.worlds.new('Studio_World')
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (0.022, 0.034, 0.041, 1.0)
    bg.inputs[1].default_value = 0.60
    scene.world = world

    col = get_collection('06_Camera_Lights')

    def add_light(name, kind, loc, energy, color, target=None, angle=None, size=None, shadow=True, size_y=None):
        ld = bpy.data.lights.new(name, kind)
        ld.energy = energy
        ld.color = color
        if kind == 'SUN' and angle is not None:
            ld.angle = angle
        if kind == 'AREA':
            ld.shape = 'RECTANGLE' if size_y is not None else 'SQUARE'
            ld.size = size if size is not None else 5.0
            if size_y is not None:
                ld.size_y = size_y
        ld.use_shadow = shadow
        if kind == 'AREA':
            ld.spread = math.radians(160)
        ob = bpy.data.objects.new(name, ld)
        col.objects.link(ob)
        ob.location = loc
        if target is not None:
            d = Vector(target) - Vector(loc)
            ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        return ob

    # warm key sun from the south-west, soft shadows
    sun = add_light('Key_Sun_Warm', 'SUN', (0, 0, 30), 5.8, (1.0, 0.88, 0.74), angle=math.radians(6.5), shadow=True)
    sun.rotation_euler = Vector((0.48, 0.36, -0.80)).to_track_quat('-Z', 'Y').to_euler()
    # cool broad fill from the south-east
    add_light('Fill_Area_Cool', 'AREA', (15, -17, 13), 1350.0, (0.70, 0.84, 1.0), target=(0, 0, 1.8),
              size=14.0, shadow=False)
    # warm rim from the north-east
    add_light('Rim_Area_Warm', 'AREA', (-9, 17, 15), 1300.0, (1.0, 0.80, 0.62), target=(0, 0, 3.0),
              size=10.0, shadow=False)
    # very soft overhead bounce (keeps top surfaces readable)
    add_light('Top_Area_Soft', 'AREA', (0, -5, 24), 520.0, (1.0, 0.95, 0.88), target=(0, 0, 0),
              size=18.0, size_y=12.0, shadow=False)
    return col


def pose_to_cam(az_deg, el_deg, dist, target):
    a, e = math.radians(az_deg), math.radians(el_deg)
    t = Vector(target)
    off = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
    return t + off, t


# Each pose: (t_fraction, az_deg, el_deg, dist, target_x, target_y, target_z, focus_x, focus_y, focus_z, fstop)
CUT_POSES = {
    'cut1': ((1, 120), [
        (0.00, 15.0, 38.0, 59.0, -1.52, 0.30, 3.25, -0.60, 0.20, 2.60, 0.55),
        (1.00, 12.0, 42.0, 36.0, -0.35, 0.00, 1.90, 0.80, -0.80, 1.70, 0.44),
    ], 'ease_out'),
    'cut2': ((121, 315), [
        (0.00, 11.0, 38.0, 31.0, 0.40, -0.60, 0.80, 0.70, -0.50, 0.75, 0.40),
        (1.00, 20.0, 35.0, 25.5, 0.65, -0.70, 0.80, 0.70, -0.55, 0.75, 0.38),
    ], 'smooth'),
    'cut3': ((316, 510), [
        (0.00, 14.0, 38.0, 31.0, -0.90, -0.80, 0.80, 0.00, -0.70, 0.80, 0.40),
        (1.00, 20.0, 35.0, 33.0, -1.80, -1.10, 0.80, -1.30, -1.20, 0.80, 0.42),
    ], 'smooth'),
    'cut4': ((511, 690), [
        (0.00, 20.0, 40.0, 42.0, -0.80, -0.50, 1.50, -0.20, -0.50, 1.40, 0.48),
        (0.55, 16.0, 38.0, 39.0, -0.90, -0.60, 1.50, -0.30, -0.65, 1.45, 0.46),
        (1.00, 13.0, 35.0, 35.0, -0.70, -0.80, 1.60, -0.25, -0.80, 1.50, 0.42),
    ], 'smooth'),
    'cut5': ((691, 1020), [
        (0.00, 17.0, 40.0, 40.0, -1.45, -0.20, 2.30, -0.40, -1.00, 1.60, 0.50),
        (0.35, 15.5, 35.0, 39.0, -1.25, -1.40, 2.20, -0.30, -3.00, 1.40, 0.52),
        (1.00, 14.0, 26.0, 40.0, -1.05, -4.40, -1.50, 0.00, -11.60, -1.80, 0.62),
    ], 'smooth'),
    'cut6': ((1021, 1200), [
        (0.00, 14.0, 26.0, 40.0, -1.05, -4.40, -1.50, 0.00, -11.60, -1.80, 0.62),
        (0.45, 15.0, 33.0, 46.0, -1.25, -1.40, 2.40, -0.30, -2.50, 1.80, 0.54),
        (1.00, 14.0, 38.0, 59.0, -1.52, 0.30, 3.25, -0.40, 0.00, 2.60, 0.55),
    ], 'smooth'),
}


def _ease(name, t):
    t = max(0.0, min(1.0, t))
    if name == 'ease_out':
        return 1.0 - (1.0 - t) ** 2.2
    if name == 'ease_in':
        return t ** 2.0
    return t * t * (3.0 - 2.0 * t)


def camera_state_at(cut, f):
    (fs, fe), poses, ease = CUT_POSES[cut]
    t = (f - fs) / float(fe - fs)
    # find segment
    seg = 0
    for i in range(len(poses) - 1):
        if t >= poses[i][0]:
            seg = i
    p0, p1 = poses[seg], poses[seg + 1]
    span = max(1e-6, p1[0] - p0[0])
    u = _ease(ease, (t - p0[0]) / span)
    vals = [p0[i] + (p1[i] - p0[i]) * u for i in range(1, len(p0))]
    az, el, dist, tx, ty, tz, fx, fy, fz, fstop = vals
    pos, target = pose_to_cam(az, el, dist, (tx, ty, tz))
    focus = Vector((fx, fy, fz))
    return pos, target, focus, max(0.05, fstop)


def setup_camera():
    scene = SCENE
    col = get_collection('06_Camera_Lights')
    cd = bpy.data.cameras.new('CAM_Shorts')
    cd.lens = 52.0
    cd.sensor_width = 36.0
    cd.sensor_fit = 'AUTO'
    cd.clip_start = 0.1
    cd.clip_end = 800.0
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = 0.45
    cd.dof.aperture_blades = 6
    cd.dof.focus_distance = 30.0
    cam = bpy.data.objects.new('CAM_Shorts', cd)
    col.objects.link(cam)
    scene.camera = cam
    # per-frame keys (smooth gestures inside a cut, exact jumps on cut boundaries)
    for cut, ((fs, fe), poses, ease) in CUT_POSES.items():
        for f in range(fs, fe + 1):
            pos, target, focus, fstop = camera_state_at(cut, f)
            cam.location = pos
            cam.rotation_euler = (target - pos).to_track_quat('-Z', 'Y').to_euler()
            cd.lens = 52.0
            cd.dof.focus_distance = max(0.5, (focus - pos).length)
            cd.dof.aperture_fstop = fstop
            cam.keyframe_insert(data_path='location', frame=f)
            cam.keyframe_insert(data_path='rotation_euler', frame=f)
            cd.keyframe_insert(data_path='lens', frame=f)
            cd.dof.keyframe_insert(data_path='focus_distance', frame=f)
            cd.dof.keyframe_insert(data_path='aperture_fstop', frame=f)
    set_fcurve_interp(cam, 'LINEAR')
    set_fcurve_interp(cd, 'LINEAR')
    return cam


# ----------------------------------------------------------------------------
# Render setup / build all
# ----------------------------------------------------------------------------
def setup_render_settings(res_x=1080, res_y=1920, samples=12):
    scene = SCENE
    r = scene.render
    r.engine = 'BLENDER_EEVEE_NEXT'
    r.resolution_x = res_x
    r.resolution_y = res_y
    r.resolution_percentage = 100
    r.fps = FPS
    r.fps_base = 1.0
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '8'
    r.image_settings.compression = 25
    r.film_transparent = False
    r.use_persistent_data = True
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES
    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'Medium High Contrast'
    except Exception:
        scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0.28
    scene.view_settings.gamma = 1.0
    ee = scene.eevee
    ee.taa_render_samples = samples
    try:
        ee.use_raytracing = False
    except Exception:
        pass
    try:
        ee.use_shadows = True
        ee.shadow_ray_count = 1
        ee.shadow_step_count = 6
        ee.shadow_resolution_scale = 0.5
    except Exception:
        pass
    for attr, val in (('use_gtao', True), ('gtao_distance', 1.2), ('gtao_quality', 0.5),
                      ('use_fast_gi', True), ('fast_gi_distance', 0.9), ('bokeh_max_size', 48.0),
                      ('bokeh_threshold', 1.0), ('use_bokeh_jittered', True)):
        try:
            setattr(ee, attr, val)
        except Exception:
            pass
    try:
        ee.use_volumetric_shadows = False
    except Exception:
        pass


def build_all(res=(1080, 1920), samples=12):
    """Builds the entire scene from scratch. Returns (scene, cam, stats)."""
    global SCENE
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    SCENE = bpy.context.scene
    SCENE.name = 'Shinjuku_Shorts'
    random.seed(1885)
    init_materials()
    setup_render_settings(res[0], res[1], samples)
    setup_world_and_lights()
    build_shared()
    eras = [build_era_1885(), build_era_1889(), build_era_1920(), build_era_1960(), build_era_modern()]
    cam = setup_camera()
    SCENE.frame_set(1)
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
    return SCENE, cam, stats


def save_blend(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), check_existing=False)
    print('SAVED_BLEND', path)


def render_frames(frames, outdir, res=None, samples=None, prefix='frame_', overwrite=False, save_blend_path=None):
    scene = SCENE
    os.makedirs(outdir, exist_ok=True)
    if res is not None:
        scene.render.resolution_x, scene.render.resolution_y = res
        scene.render.resolution_percentage = 100
    if samples is not None:
        scene.eevee.taa_render_samples = samples
    if save_blend_path:
        save_blend(save_blend_path)
    t_all = time.time()
    done = 0
    for i, f in enumerate(frames):
        path = os.path.join(outdir, f'{prefix}{f:04d}.png')
        if os.path.exists(path) and not overwrite:
            print(f'SKIP_EXISTING frame={f} path={path}')
            continue
        t0 = time.time()
        scene.frame_set(f)
        scene.render.filepath = os.path.abspath(path)
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        done += 1
        print(f'RENDERED frame={f} time={dt:.2f}s res={scene.render.resolution_x}x{scene.render.resolution_y} samples={scene.eevee.taa_render_samples}')
    print(f'RENDER_RANGE_DONE frames={len(frames)} rendered={done} elapsed={time.time()-t_all:.1f}s outdir={outdir}')


def parse_args():
    argv = sys.argv
    if '--' in argv:
        argv = argv[argv.index('--') + 1:]
    else:
        argv = []
    ap = argparse.ArgumentParser(description='Build / render the Shinjuku Station Shorts diorama in Blender 4.5.')
    ap.add_argument('--mode', choices=['build', 'info', 'stills', 'render'], default='build')
    ap.add_argument('--res', default='1080x1920')
    ap.add_argument('--samples', type=int, default=None)
    ap.add_argument('--frames', default='1,60,120,121,220,315,316,420,510,511,620,690,691,800,900,1020,1021,1100,1200')
    ap.add_argument('--start', type=int, default=1)
    ap.add_argument('--end', type=int, default=1200)
    ap.add_argument('--step', type=int, default=1)
    ap.add_argument('--outdir', default=os.path.join(ROOT_DIR, 'output', 'frames_final'))
    ap.add_argument('--prefix', default='frame_')
    ap.add_argument('--blend', default=os.path.join(ROOT_DIR, 'output', 'shinjuku_diorama.blend'))
    ap.add_argument('--overwrite', action='store_true')
    ap.add_argument('--save-blend', action='store_true')
    return ap.parse_args(argv)


def main():
    args = parse_args()
    res = tuple(int(v) for v in args.res.lower().split('x'))
    samples = args.samples if args.samples is not None else (12 if res[0] >= 1000 else 8)
    scene, cam, stats = build_all(res=res, samples=samples)
    print('SCENE_READY', stats)
    if args.mode in ('build', 'info'):
        if args.mode == 'build':
            save_blend(args.blend)
        return
    if args.mode == 'stills':
        frames = [int(x) for x in args.frames.split(',') if x.strip()]
        outdir = args.outdir if args.outdir != os.path.join(ROOT_DIR, 'output', 'frames_final') else os.path.join(ROOT_DIR, 'output', 'previews')
        render_frames(frames, outdir, res=res, samples=samples, prefix=args.prefix, overwrite=True,
                      save_blend_path=args.blend if args.save_blend else None)
        return
    if args.mode == 'render':
        frames = list(range(args.start, args.end + 1, args.step))
        render_frames(frames, args.outdir, res=res, samples=samples, prefix=args.prefix, overwrite=args.overwrite,
                      save_blend_path=args.blend if args.save_blend else None)
        return


if __name__ == '__main__':
    main()
