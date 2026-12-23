"""Builds the modular Buenos Aires Subte Line A station (2001) and its PBR textures.

Covers every westbound stop of the 2001 route: Perú, Piedras, Lima, Sáenz Peña, Congreso, Alberti,
Plaza Miserere, Loria, Castro Barros (passed by, never stopped at), Río de Janeiro, Acoyte and Primera Junta.
Stations differ only by material variants (frieze and column color in Unity, enamel sign texture here), plus
the hanging "Combinación F.C. Sarmiento" sign that StationView shows only at Plaza Miserere.

Run from the repository root:
    python .claude/skills/blender-core/scripts/run_in_blender.py --empty Art/Blender/build_station.py
    python .claude/skills/blender-core/scripts/run_in_blender.py --empty Art/Blender/build_station.py -- --signs-only

Measurements come from Art/References/measurements.md (photos 28-39, 52-71).
Blender axes: X across the track, Y along the track, Z up. Z = 0 is the La Brugeoise car floor.
Export uses Forward -Z, Up Y with bake_space_transform=True so Unity X = -Blender X (near platform on -X),
Unity Y = Blender Z, Unity Z = Blender Y.
"""
import json
import math
import os
import sys
import tempfile

import blf
import bmesh
import bpy
import imbuf
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_textures as texlib  # noqa: E402
from build_textures import Noise, color, mix, save, scratches, step  # noqa: E402

FONT = os.path.join(bpy.utils.system_resource("DATAFILES"), "fonts", "Inter.woff2")

OUT_DIR = os.path.join(HERE, "..", "..", "Estampitas", "Assets", "Art", "Station")
OUT_TEX = os.path.join(OUT_DIR, "Textures")
OUT_FBX = os.path.join(OUT_DIR, "Station.fbx")
OUT_BLEND = os.path.join(HERE, "station.blend")
texlib.OUT = OUT_TEX

# Modular station dimensions from Art/References/measurements.md (meters).
# SIDE = +1 puts the near platform at Blender +X, which exports to Unity -X (left side facing +Z,
# matching Buenos Aires Subte Line A left-hand running).
SIDE = 1.0
BAY = 5.00
BAYS = 6
LENGTH = BAY * BAYS  # 30.0 m (> 15.8 m car length)
HALF_LEN = LENGTH / 2.0

DECK_Z = -0.05       # Platform surface relative to car floor (Z = 0)
TRACK_Z = -1.05      # Track ballast bed (1.00 m below platform deck)
EDGE_X = 1.42        # Car outer wall (1.30) + 0.12 gap
PLAT_WIDTH = 3.50    # Edge to tiled wall
WALL_X = EDGE_X + PLAT_WIDTH  # 4.92 m
WALL_TOP_Z = DECK_Z + 3.00    # 2.95 m
COL_X = EDGE_X + 1.15         # 2.57 m
GIRDER_BOT_Z = DECK_Z + 2.92  # 2.87 m
GIRDER_TOP_Z = DECK_Z + 3.25  # 3.20 m
CEIL_Z = DECK_Z + 3.18        # 3.13 m
FAR_WALL_X = -5.00            # Opposite side dark enclosure across second track

# Door centers along the car (TrainCar.prefab doors are at Z = -5.8, 0.0, +5.8)
SIGN_YS = (-5.80, 0.00, 5.80)

# Material slot names (mapped to Assets/Art/Station/Materials/*.mat in Unity)
MAT_TILE_WHITE = "StationTileWhite"
MAT_FRIEZE = "StationFriezeLima"      # Swapped at runtime per station style in StationView
MAT_COLUMN = "StationColumnLima"      # Swapped at runtime per station style in StationView
MAT_FLOOR = "StationFloor"
MAT_EDGE_YELLOW = "StationEdgeYellow"
MAT_CONCRETE = "StationConcrete"
MAT_CEILING = "StationCeiling"
MAT_WOOD = "StationWood"
MAT_METAL_DARK = "StationMetalDark"
MAT_SIGN = "StationSignLima"          # Swapped at runtime per station style in StationView
MAT_SIGN_SARMIENTO = "StationSignSarmiento"  # Hanging connection sign, Plaza Miserere only
MAT_BAY_PANEL = "StationBayPanel"
MAT_LIGHT = "StationLightGlass"


def paint_station_textures():
    """Generates seamless PBR maps (BaseMap, NormalMap, MetallicGlossMap) with no photos."""
    os.makedirs(OUT_TEX, exist_ok=True)
    _paint_white_tiles(1024)
    _paint_frieze_tiles(1024)
    _paint_column_paint(1024)
    _paint_platform_floor(1024)
    _paint_edge_yellow(1024)
    _paint_concrete_dark(1024)
    _paint_ceiling_cream(1024)
    _paint_bench_wood(1024)
    _paint_metal_dark(1024)
    _paint_sign_enamel(2048, 512)
    _paint_bay_panel(1024)
    _paint_light_glass(256)


def _paint_white_tiles(size):
    """Cream-white beveled 15 x 7.5 cm subway tiles in running bond (4 wide x 8 tall per 0.60 m UV tile)."""
    n = Noise(size, 201)
    u, v = np.meshgrid(
        np.linspace(0, 1, size, endpoint=False, dtype=np.float32),
        np.linspace(0, 1, size, endpoint=False, dtype=np.float32),
    )
    cols, rows = 4.0, 8.0
    row_id = np.floor(v * rows)
    u_stagger = (u * cols + 0.5 * (row_id % 2)) % 1.0
    v_cell = (v * rows) % 1.0
    col_id = np.floor((u * cols + 0.5 * (row_id % 2)) % cols)

    # Distance from each tile edge for grout and subtle 1913 ceramic bevel
    du = np.minimum(u_stagger, 1.0 - u_stagger)
    dv = np.minimum(v_cell, 1.0 - v_cell)
    # Match physical thickness of vertical and horizontal joints (2:1 tile aspect)
    grout_u = step(0.008, 0.016, du)
    grout_v = step(0.016, 0.032, dv)
    tile_mask = grout_u * grout_v

    bevel_u = step(0.016, 0.088, du)
    bevel_v = step(0.032, 0.176, dv)
    bevel = bevel_u * bevel_v

    # Slight per-tile warm cream tint variation
    rng = np.random.default_rng(202)
    lut = rng.uniform(-0.035, 0.035, (int(rows), int(cols))).astype(np.float32)
    tile_var = lut[row_id.astype(int) % int(rows), col_id.astype(int) % int(cols)]

    grime = step(-0.5, 2.6, n.cloud(4, 4))
    micro = n.field(18, 18) * 0.008

    cream_light = color("E4DFCE")
    cream_aged = color("C8C0AA")
    grout_col = color("8C877A")

    tile_col = mix(cream_light, cream_aged, np.clip(0.32 + grime * 0.45 - tile_var * 3.0, 0.0, 1.0))
    tile_col = np.clip(tile_col + micro[..., None], 0.0, 1.0)
    base = mix(grout_col, tile_col, tile_mask)

    # Subtle vertical water-streak grime
    streaks = step(0.4, 2.5, n.field(16, 3)) * 0.12
    base = base * (1.0 - streaks)[..., None]

    height = tile_mask * (0.45 + 0.55 * bevel) + n.field(12, 12) * 0.03 * tile_mask
    smooth = mix(0.14, 0.78 - 0.16 * grime + tile_var, tile_mask)
    save("TileWhite", base, height * 1.4, np.zeros_like(smooth), smooth)


def _paint_frieze_tiles(size):
    """Neutral light glazed ceramic/painted base tinted via Unity _BaseColor for each Line A station."""
    n = Noise(size, 211)
    u, v = np.meshgrid(
        np.linspace(0, 1, size, endpoint=False, dtype=np.float32),
        np.linspace(0, 1, size, endpoint=False, dtype=np.float32),
    )
    cols, rows = 4.0, 8.0
    u_cell = (u * cols) % 1.0
    v_cell = (v * rows) % 1.0
    du = np.minimum(u_cell, 1.0 - u_cell)
    dv = np.minimum(v_cell, 1.0 - v_cell)
    joint = step(0.014, 0.030, du) * step(0.028, 0.060, dv)

    wear = step(-0.3, 2.8, n.cloud(5, 4))
    val = np.clip(0.92 - 0.14 * wear - 0.18 * (1.0 - joint) + 0.015 * n.field(20, 20), 0.35, 1.0)
    base = np.repeat(val[..., None], 3, axis=2)

    height = joint * 0.7 + 0.08 * n.cloud(10, 3)
    smooth = mix(0.20, 0.72 - 0.18 * wear, joint)
    save("FriezeTile", base, height * 0.8, np.zeros_like(smooth), smooth)


def _paint_column_paint(size):
    """Neutral light painted cast-iron base with vertical rivet lines tinted via Unity _BaseColor per station."""
    n = Noise(size, 217)
    u, v = np.meshgrid(
        np.linspace(0, 1, size, endpoint=False, dtype=np.float32),
        np.linspace(0, 1, size, endpoint=False, dtype=np.float32),
    )
    pebble = n.field(140, 140)
    brush = n.field(12, 180)
    wear = step(-0.4, 2.5, n.cloud(4, 5))
    chips = scratches(size, 218, 110, 0.09)

    # Rivet rows repeating along vertical iron flanges (matching photos 28, 30, 34)
    rivets = np.zeros((size, size), np.float32)
    for ru in (0.14, 0.86):
        du = (u - ru + 0.5) % 1.0 - 0.5
        dv = ((v * 6.0) % 1.0) - 0.5
        r = np.sqrt((du * 1.0) ** 2 + (dv / 6.0) ** 2)
        dome = np.clip(1.0 - (r / 0.022) ** 2, 0.0, 1.0)
        rivets = np.maximum(rivets, dome)

    val = np.clip(0.90 - 0.16 * wear + 0.022 * pebble + 0.015 * brush - 0.22 * chips + 0.08 * rivets, 0.25, 1.0)
    base = np.repeat(val[..., None], 3, axis=2)

    metallic = np.clip(0.14 + 0.40 * chips + 0.18 * rivets, 0.08, 0.72)
    smooth = np.clip(0.56 - 0.18 * wear - 0.12 * chips + 0.14 * rivets, 0.18, 0.74)
    height = 0.18 * pebble + 0.12 * brush + 0.25 * n.cloud(8, 3) - 0.6 * chips + 2.4 * rivets
    save("ColumnPaint", base, height * 0.65, metallic, smooth)


def _paint_platform_floor(size):
    """Light gray 25 x 25 cm ceramic station floor tiles with subtle uniform traffic wear (photos 28, 30)."""
    n = Noise(size, 223)
    u, v = np.meshgrid(
        np.linspace(0, 1, size, endpoint=False, dtype=np.float32),
        np.linspace(0, 1, size, endpoint=False, dtype=np.float32),
    )
    grid = 4.0
    du = np.minimum((u * grid) % 1.0, 1.0 - (u * grid) % 1.0)
    dv = np.minimum((v * grid) % 1.0, 1.0 - (v * grid) % 1.0)
    tile = step(0.008, 0.018, du) * step(0.008, 0.018, dv)

    speck = n.field(180, 180)
    dirt = step(-0.3, 3.0, n.cloud(3, 5))
    scuffs = scratches(size, 224, 90, 0.09)

    base = mix(color("ABA79C"), color("BDB9AE"), np.clip(0.5 + 0.14 * speck, 0.0, 1.0))
    base = mix(color("6E6B62"), base, tile)
    base = base * (1.0 - 0.14 * dirt - 0.10 * scuffs)[..., None]

    height = tile * 0.45 + 0.05 * speck - 0.18 * scuffs
    smooth = np.clip(0.38 - 0.10 * dirt + 0.10 * tile - 0.08 * scuffs, 0.14, 0.56)
    save("PlatformFloor", base, height * 0.6, np.zeros_like(smooth), smooth)


def _paint_edge_yellow(size):
    """Worn safety-yellow painted platform edge with dark scuffs and chipped concrete."""
    n = Noise(size, 233)
    chips = step(1.05, 1.85, n.cloud(8, 4))
    dirt = step(-0.4, 2.6, n.cloud(4, 4))
    scuffs = scratches(size, 234, 220, 0.12)
    grit = n.field(160, 160)

    yellow = mix(color("B68F1E"), color("D1AA2E"), np.clip(0.5 + 0.15 * grit, 0.0, 1.0))
    concrete = color("6E6B62")
    base = mix(yellow, concrete, chips * 0.85)
    base = base * (1.0 - 0.38 * dirt - 0.30 * scuffs)[..., None]

    height = (1.0 - chips) * 0.45 + 0.12 * grit - 0.3 * scuffs
    smooth = np.clip(0.28 - 0.14 * dirt - 0.12 * chips, 0.06, 0.40)
    save("EdgeYellow", base, height * 0.6, np.zeros_like(smooth), smooth)


def _paint_concrete_dark(size):
    """Soot-stained aged concrete and dark track pit / ballast surfaces."""
    n = Noise(size, 241)
    coarse = n.cloud(6, 5)
    grit = n.field(200, 200)
    damp = step(-0.3, 2.5, n.cloud(3, 4))

    base = mix(color("232220"), color("3E3C37"), np.clip(0.5 + 0.22 * coarse + 0.08 * grit, 0.0, 1.0))
    base = base * (1.0 - 0.35 * damp)[..., None]

    height = coarse * 0.6 + grit * 0.35
    smooth = np.clip(0.14 + 0.12 * damp, 0.05, 0.34)
    save("ConcreteDark", base, height * 1.1, np.zeros_like(smooth), smooth)


def _paint_ceiling_cream(size):
    """Aged damp off-white painted plaster for the platform jack-arch vaults."""
    n = Noise(size, 251)
    stain = step(-0.5, 2.8, n.cloud(3, 5))
    fine = n.field(90, 90)
    base = mix(color("C7C2B2"), color("888374"), stain * 0.68)
    base = np.clip(base + 0.02 * fine[..., None], 0.0, 1.0)

    height = n.cloud(10, 4) * 0.35 + fine * 0.12
    smooth = np.clip(0.22 - 0.08 * stain, 0.06, 0.32)
    save("CeilingCream", base, height * 0.4, np.zeros_like(smooth), smooth)


def _paint_bench_wood(size):
    """Warm dark varnished hardwood slats for the platform benches."""
    n = Noise(size, 263)
    v = np.linspace(0, 1, size, endpoint=False, dtype=np.float32)[:, None]
    bend = 0.7 * n.field(2, 5) + 0.25 * n.field(5, 12)
    rings = (0.5 + 0.5 * np.sin(2 * np.pi * (24 * v + bend))) ** 1.4
    fibre = n.field(12, 360)
    wear = step(0.1, 2.4, n.cloud(4, 4))
    marks = scratches(size, 264, 110, 0.12)

    shade = np.clip(0.48 + 0.22 * (rings - 0.4) + 0.07 * fibre, 0.0, 1.0)
    base = mix(color("4A2513"), color("8D5229"), shade)
    base = base * (1.0 - 0.25 * wear - 0.18 * marks)[..., None]

    height = 0.22 * rings + 0.10 * fibre - 0.6 * marks
    smooth = np.clip(0.62 - 0.22 * wear - 0.15 * marks, 0.15, 0.78)
    save("BenchWood", base, height * 0.6, np.zeros_like(smooth), smooth)


def _paint_metal_dark(size):
    """Dark charcoal painted cast-iron and steel hardware."""
    n = Noise(size, 271)
    wear = step(-0.2, 2.6, n.cloud(5, 4))
    scuffs = scratches(size, 272, 120, 0.10)
    grain = n.field(140, 140)

    base = mix(color("232528"), color("3B3E42"), np.clip(0.45 + 0.22 * wear + 0.06 * grain, 0.0, 1.0))
    base = mix(base, color("64686D"), scuffs * 0.45)

    metallic = np.clip(0.35 + 0.35 * scuffs, 0.20, 0.80)
    smooth = np.clip(0.42 - 0.15 * wear + 0.18 * scuffs, 0.14, 0.65)
    height = 0.15 * grain + 0.25 * n.cloud(10, 3) - 0.4 * scuffs
    save("MetalDark", base, height * 0.45, metallic, smooth)


def _sample_2d(arr, width, height):
    """Bilinear resize of a 2D float32 array to (height, width)."""
    v = np.linspace(0, arr.shape[0] - 1, height, dtype=np.float32)[:, None]
    u = np.linspace(0, arr.shape[1] - 1, width, dtype=np.float32)[None, :]
    v0, u0 = v.astype(int), u.astype(int)
    v1, u1 = np.minimum(v0 + 1, arr.shape[0] - 1), np.minimum(u0 + 1, arr.shape[1] - 1)
    fv, fu = v - v0, u - u0
    return ((arr[v0, u0] * (1 - fu) + arr[v0, u1] * fu) * (1 - fv)
            + (arr[v1, u0] * (1 - fu) + arr[v1, u1] * fu) * fv)


def _lettering_inter(text, target_w, target_h, bold=5):
    """Renders crisp uppercase station lettering in Inter (SIL Open Font License, bundled with Blender)."""
    font = blf.load(FONT)
    blf.size(font, 220)
    blf.color(font, 1, 1, 1, 1)
    w, _ = blf.dimensions(font, text)
    canvas = imbuf.new((int(w) + 120, 420))
    blf.position(font, 60, 80, 0)
    with blf.bind_imbuf(font, canvas):
        blf.draw_buffer(font, text)
    path = os.path.join(tempfile.gettempdir(), "station_sign_line.png")
    imbuf.write(canvas, filepath=path)
    image = bpy.data.images.load(path, check_existing=False)
    image.colorspace_settings.name = "Non-Color"
    pixels = np.empty(len(image.pixels), np.float32)
    image.pixels.foreach_get(pixels)
    ink = pixels.reshape(image.size[1], image.size[0], 4)[..., 0]
    bpy.data.images.remove(image)
    os.remove(path)
    for _ in range(bold):
        ink = np.maximum.reduce([ink, np.roll(ink, 1, 1), np.roll(ink, -1, 1), np.roll(ink, 1, 0), np.roll(ink, -1, 0)])
    rows, cols = np.where(ink.max(1) > 0.45)[0], np.where(ink.max(0) > 0.45)[0]
    if not len(rows):
        raise RuntimeError("No lettering rendered for " + text)
    ink = ink[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    return _sample_2d(ink, target_w, target_h)


def _write_png_rect(name, rgba, colorspace="sRGB"):
    h, w = rgba.shape[:2]
    image = bpy.data.images.new(name, w, h, alpha=(rgba.shape[2] == 4))
    image.colorspace_settings.name = colorspace
    if rgba.shape[2] == 3:
        out = np.ones((h, w, 4), np.float32)
        out[..., :3] = np.clip(rgba, 0, 1)
    else:
        out = np.clip(rgba, 0, 1)
    image.pixels.foreach_set(out.ravel())
    image.filepath_raw = os.path.join(OUT_TEX, name + ".png")
    image.file_format = "PNG"
    image.save()
    bpy.data.images.remove(image)


def _paint_sign_enamel(width, height):
    """1913-1914 glossy white porcelain enamel station signs in Inter (2048 x 512)."""
    n_sq = Noise(512, 281)
    grime = _sample_2d(step(-0.2, 2.8, n_sq.cloud(4, 4)), width, height)
    micro = _sample_2d(n_sq.cloud(8, 3), width, height)

    u, v = np.meshgrid(
        np.linspace(0, 1, width, endpoint=False, dtype=np.float32),
        np.linspace(0, 1, height, endpoint=False, dtype=np.float32),
    )
    aspect = 2.00 / 0.42  # 4.76 physical aspect ratio
    bu = np.minimum(u, 1.0 - u) * aspect
    bv = np.minimum(v, 1.0 - v)
    edge_d = np.minimum(bu, bv)

    outer_line = ((edge_d > 0.022) & (edge_d < 0.056)).astype(np.float32)
    inner_line = ((edge_d > 0.076) & (edge_d < 0.098)).astype(np.float32)
    corner_r = np.sqrt(np.maximum(0.0, 0.115 - bu) ** 2 + np.maximum(0.0, 0.115 - bv) ** 2)
    corner_ring = ((corner_r > 0.056) & (corner_r < 0.086)).astype(np.float32)
    border = np.clip(outer_line + inner_line + corner_ring, 0.0, 1.0)

    edge_grime = np.clip((0.15 - edge_d) / 0.15, 0.0, 1.0) * 0.36
    enamel = mix(color("ECEBE2"), color("CCC9B7"), np.clip(0.18 * grime + edge_grime, 0.0, 1.0))
    ink_col = color("16181A")

    # Shared enamel normal & metallic/smoothness mask at 2048 x 512
    h_field = 0.08 * micro - 0.15 * border
    dx = (np.roll(h_field, -1, 1) - np.roll(h_field, 1, 1)) * 0.35
    dy = (np.roll(h_field, -1, 0) - np.roll(h_field, 1, 0)) * 0.35
    norm = np.stack((-dx, -dy, np.ones_like(dx)), axis=2)
    norm /= np.linalg.norm(norm, axis=2, keepdims=True)
    _write_png_rect("SignEnamel_Normal", norm * 0.5 + 0.5, colorspace="Non-Color")

    smooth = np.clip(0.84 - 0.20 * grime - 0.25 * edge_grime, 0.30, 0.88)
    mask = np.zeros((height, width, 4), np.float32)
    mask[..., 3] = smooth
    _write_png_rect("SignEnamel_Mask", mask, colorspace="Non-Color")

    # Paint each station's vintage enameled nameplate using Inter (matching photos 32, 35, 38)
    sign_specs = {
        "SignLima": ("L  I  M  A", 0.50, 0.56, 6, 0.0),
        "SignCongreso": ("C O N G R E S O", 0.78, 0.56, 5, 0.0),
        "SignPlazaMiserere": ("PLAZA MISERERE", 0.86, 0.48, 3, 0.0),
        "SignRioDeJaneiro": ("RÍO DE JANEIRO", 0.84, 0.58, 3, 0.015),
        "SignPrimeraJunta": ("PRIMERA JUNTA", 0.84, 0.50, 3, 0.0),
        "SignPeru": ("P  E  R  Ú", 0.50, 0.58, 6, 0.015),
        "SignPiedras": ("P I E D R A S", 0.72, 0.56, 5, 0.0),
        "SignSaenzPena": ("SÁENZ PEÑA", 0.76, 0.60, 4, 0.02),
        "SignAlberti": ("A L B E R T I", 0.72, 0.56, 5, 0.0),
        "SignLoria": ("L O R I A", 0.56, 0.56, 6, 0.0),
        "SignCastroBarros": ("CASTRO BARROS", 0.84, 0.50, 3, 0.0),
        "SignAcoyte": ("A C O Y T E", 0.66, 0.56, 5, 0.0),
        # Hanging connection sign at Plaza Miserere (photos 56-57; no Línea H in 2001).
        "SignSarmiento": ("COMBINACIÓN F.C. SARMIENTO", 0.88, 0.36, 3, 0.0),
    }
    # Castro Barros is only ever seen from a train that does not stop: bake a horizontal smear.
    motion_blur_px = {"SignCastroBarros": 40}
    for tex_name, (label, w_frac, h_frac, bold, y_shift) in sign_specs.items():
        tw = int(width * w_frac)
        th = int(height * h_frac)
        letters = _lettering_inter(label, tw, th, bold=bold)
        text_mask = np.zeros((height, width), np.float32)
        x0 = (width - tw) // 2
        y0 = int(round((height - th) * 0.5 + height * y_shift))
        text_mask[y0:y0 + th, x0:x0 + tw] = letters
        paint_mask = np.clip(border * 0.94 + text_mask * 0.95, 0.0, 1.0)
        base = mix(enamel, ink_col, paint_mask)
        # Faint weathering over ink so it looks like aged 1913 porcelain enamel
        base = base * (1.0 - 0.06 * grime)[..., None]
        if tex_name in motion_blur_px:
            base = _blur_horizontal(base, motion_blur_px[tex_name])
        _write_png_rect(tex_name + "_BaseColor", base, colorspace="sRGB")


def _paint_bay_panel(size):
    """Recessed architectural wall poster bay: light plaster matting frame around aged dark backing (photos 30, 37)."""
    n = Noise(size, 293)
    u, v = np.meshgrid(
        np.linspace(0, 1, size, endpoint=False, dtype=np.float32),
        np.linspace(0, 1, size, endpoint=False, dtype=np.float32),
    )
    # Physical aspect ~1.83 x 1.15 m (1.59:1)
    bu = np.minimum(u, 1.0 - u) * 1.59
    bv = np.minimum(v, 1.0 - v)
    edge = np.minimum(bu, bv)

    inner_box = step(0.065, 0.072, edge)
    bevel_shadow = ((edge > 0.058) & (edge < 0.076)).astype(np.float32)

    grime = step(-0.5, 2.7, n.cloud(4, 5))
    fine = n.field(120, 120)
    # Subtle faded dark-olive/warm-charcoal notice backing inside a light plaster surround
    surround = mix(color("DCD7C8"), color("B5AF9E"), np.clip(0.28 + 0.35 * grime, 0.0, 1.0))
    backing = mix(color("545047"), color("393630"), np.clip(0.35 + 0.40 * grime, 0.0, 1.0))
    base = mix(surround, backing, inner_box)
    base = base * (1.0 - 0.35 * bevel_shadow)[..., None]
    base = np.clip(base + 0.012 * fine[..., None], 0.0, 1.0)

    height = (1.0 - inner_box) * 0.45 + 0.18 * n.cloud(9, 4) + 0.06 * fine
    smooth = mix(0.24 - 0.08 * grime, 0.42 - 0.14 * grime, inner_box)
    save("BayPanel", base, height * 0.45, np.zeros_like(smooth), smooth)


def _paint_light_glass(size):
    """Warm-neutral frosted glass diffuser for ceiling station lamps."""
    n = Noise(size, 307)
    base = mix(color("EFE9D5"), color("FFFBF0"), np.clip(0.6 + 0.15 * n.cloud(4, 3), 0.0, 1.0))
    smooth = np.full((size, size), 0.65, dtype=np.float32)
    save("LightGlass", base, n.cloud(6, 3) * 0.1, np.zeros_like(smooth), smooth)


class StationPiece:
    """Clean hard-surface builder with physical-scale UVs (zero random shift on tiled walls)."""

    def __init__(self, name):
        self.name = name
        self.mesh = bpy.data.meshes.new(name)
        self.bm = bmesh.new()
        self.bm.loops.layers.uv.new("UVMap")
        self.materials = []

    def box(self, low, high, material, uv_scale=(1.0, 1.0), uv_fit=False, bevel=0.0):
        low = Vector((min(low[0], high[0]), min(low[1], high[1]), min(low[2], high[2])))
        high = Vector((max(low[0], high[0]), max(low[1], high[1]), max(low[2], high[2])))
        size = high - low
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        bmesh.ops.translate(bm, vec=(low + high) / 2.0, verts=bm.verts)
        if bevel > 0.0005:
            edges = [e for e in bm.edges if e.calc_face_angle(0) > 0.5]
            bmesh.ops.bevel(
                bm, geom=edges, offset=min(bevel, min(size) * 0.35),
                segments=1, profile=0.5, affect="EDGES", clamp_overlap=True,
            )
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00005)
        self._merge(bm, material, uv_scale, uv_fit, low, size)

    def arch_vault(self, x0, x1, y0, y1, z_base, rise, thickness, material, segments=8):
        """Creates one shallow jack-arch (bovedilla) spanning from y0 to y1 along Y, x0 to x1 along X."""
        bm = bmesh.new()
        mid_y = (y0 + y1) * 0.5
        half_y = (y1 - y0) * 0.5
        rows = []
        for x in (x0, x1):
            lower = []
            upper = []
            for i in range(segments + 1):
                t = i / segments
                y = y0 + (y1 - y0) * t
                yn = (y - mid_y) / half_y
                z = z_base + rise * (1.0 - yn * yn)
                lower.append(bm.verts.new((x, y, z)))
                upper.append(bm.verts.new((x, y, z + thickness)))
            rows.append((lower, upper))

        l0, u0 = rows[0]
        l1, u1 = rows[1]
        for i in range(segments):
            # Underside (visible from platform, normal -Z)
            bm.faces.new((l0[i], l0[i + 1], l1[i + 1], l1[i]))
            # Top
            bm.faces.new((u0[i], u1[i], u1[i + 1], u0[i + 1]))
            # End caps along X
            bm.faces.new((l0[i], u0[i], u0[i + 1], l0[i + 1]))
            bm.faces.new((l1[i], l1[i + 1], u1[i + 1], u1[i]))
        # Side caps at y0 and y1
        bm.faces.new((l0[0], l1[0], u1[0], u0[0]))
        bm.faces.new((l0[-1], u0[-1], u1[-1], l1[-1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self._merge(bm, material, (0.5, 0.5), False, Vector((x0, y0, z_base)), Vector((x1 - x0, y1 - y0, rise + thickness)))

    def _merge(self, bm, material, uv_scale, uv_fit, low, size):
        if material not in self.materials:
            self.materials.append(material)
        mat_idx = self.materials.index(material)
        uv = bm.loops.layers.uv.new("UVMap")
        su, sv = uv_scale
        for face in bm.faces:
            face.material_index = mat_idx
            nx, ny, nz = abs(face.normal.x), abs(face.normal.y), abs(face.normal.z)
            if nx >= ny and nx >= nz:
                ax_u, ax_v = 1, 2  # Wall facing X: U along Y (length), V along Z (height)
            elif ny >= nx and ny >= nz:
                ax_u, ax_v = 0, 2  # End facing Y: U along X, V along Z
            else:
                ax_u, ax_v = 0, 1  # Floor/ceiling facing Z: U along X, V along Y
            for loop in face.loops:
                co = loop.vert.co
                if uv_fit:
                    du = max(size[ax_u], 1e-4)
                    dv = max(size[ax_v], 1e-4)
                    u_val = (co[ax_u] - low[ax_u]) / du
                    # Unity FBX import mirrors X and maps Blender +Y -> Unity -Z (left when facing -X),
                    # so flip U on inward-facing X faces to read left-to-right in Unity.
                    if nx >= ny and nx >= nz and face.normal.x < 0:
                        u_val = 1.0 - u_val
                    loop[uv].uv = (u_val, (co[ax_v] - low[ax_v]) / dv)
                else:
                    loop[uv].uv = (co[ax_u] * su, co[ax_v] * sv)
        tmp = bpy.data.meshes.new("part")
        bm.to_mesh(tmp)
        bm.free()
        self.bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)

    def finish(self):
        for face in self.bm.faces:
            face.smooth = True
        self.bm.to_mesh(self.mesh)
        self.bm.free()
        for name in self.materials:
            self.mesh.materials.append(bpy.data.materials.get(name) or bpy.data.materials.new(name))
        self.mesh.set_sharp_from_angle(angle=math.radians(35))
        obj = bpy.data.objects.new(self.name, self.mesh)
        bpy.context.scene.collection.objects.link(obj)
        weighted = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
        weighted.keep_sharp = True
        return obj


def _sx(x):
    return SIDE * x


def build_platform():
    """Platform deck, yellow safety edge, track pit, rails, opposite dark platform, and tunnel bulkheads."""
    p = StationPiece("Station_Platform")
    y0, y1 = -HALF_LEN, HALF_LEN

    # Main light-gray tiled deck (embedded 5 mm into yellow edge, different Z top so no coplanar overlap)
    p.box((_sx(EDGE_X + 0.495), y0, DECK_Z - 0.14), (_sx(WALL_X + 0.15), y1, DECK_Z), MAT_FLOOR, uv_scale=(1.0, 1.0))
    # Worn yellow safety edge strip (0.50 m wide, raised 3 mm)
    p.box((_sx(EDGE_X), y0, DECK_Z - 0.08), (_sx(EDGE_X + 0.50), y1, DECK_Z + 0.003), MAT_EDGE_YELLOW, uv_scale=(0.8, 0.5), bevel=0.006)
    # Dark concrete coping and vertical track-pit wall (embedded into track ballast and yellow edge)
    p.box((_sx(EDGE_X + 0.04), y0, TRACK_Z - 0.01), (_sx(EDGE_X + 0.48), y1, DECK_Z - 0.074), MAT_CONCRETE, uv_scale=(0.5, 0.5))

    # Track ballast bed spanning both tracks
    p.box((_sx(FAR_WALL_X - 0.02), y0, TRACK_Z - 0.18), (_sx(EDGE_X + 0.40), y1, TRACK_Z), MAT_CONCRETE, uv_scale=(0.4, 0.4))

    # Near track rails (1.435 m standard gauge centered at X = 0) and opposite track rails (centered at X = -3.10)
    for track_cx in (0.0, -3.10):
        # Sleepers embedded into ballast
        y = y0 + 0.35
        while y < y1:
            p.box((_sx(track_cx - 1.15), y - 0.11, TRACK_Z - 0.01), (_sx(track_cx + 1.15), y + 0.11, TRACK_Z + 0.046), MAT_CONCRETE, uv_scale=(0.5, 0.5))
            y += 0.75
        # Steel rails embedded into sleepers
        for rail_dx in (-0.7175, 0.7175):
            rx = _sx(track_cx + rail_dx)
            p.box((rx - 0.035, y0, TRACK_Z + 0.040), (rx + 0.035, y1, TRACK_Z + 0.16), MAT_METAL_DARK, uv_scale=(1.0, 0.5))

    # Opposite side dark platform edge + dark enclosure wall so right-side windows never see empty void
    p.box((_sx(FAR_WALL_X - 0.01), y0, TRACK_Z - 0.01), (_sx(-4.25), y1, DECK_Z), MAT_CONCRETE, uv_scale=(0.4, 0.4))
    p.box((_sx(FAR_WALL_X - 0.24), y0, TRACK_Z - 0.16), (_sx(FAR_WALL_X), y1, CEIL_Z + 0.34), MAT_CONCRETE, uv_scale=(0.35, 0.35))

    # Dark tunnel end bulkheads far beyond the 15.8 m car (at Y = ±15 m), fading into fog
    for ey0, ey1 in ((y0 - 0.22, y0 + 0.02), (y1 - 0.02, y1 + 0.22)):
        p.box((_sx(FAR_WALL_X - 0.20), ey0, TRACK_Z - 0.14), (_sx(WALL_X + 0.20), ey1, CEIL_Z + 0.30), MAT_CONCRETE, uv_scale=(0.35, 0.35))

    return p.finish()


def build_wall():
    """White beveled subway-tile wall (0.15 x 0.075 m module), dark baseboard, and recessed bay frames."""
    p = StationPiece("Station_Wall")
    y0, y1 = -HALF_LEN, HALF_LEN
    tile_uv = (1.0 / 0.60, 1.0 / 0.60)

    # Full-length tiled wall backing (embedded 1 cm into platform deck)
    p.box((_sx(WALL_X), y0, DECK_Z - 0.01), (_sx(WALL_X + 0.20), y1, WALL_TOP_Z + 0.25), MAT_TILE_WHITE, uv_scale=tile_uv)
    # Dark ceramic baseboard (zócalo, 0.14 m tall, embedded into deck and wall; ends inset from y0/y1)
    p.box((_sx(WALL_X - 0.018), y0 + 0.004, DECK_Z - 0.005), (_sx(WALL_X + 0.006), y1 - 0.004, DECK_Z + 0.14), MAT_CONCRETE, uv_scale=(0.6, 0.6), bevel=0.003)

    # Recessed architectural panels: two framed bays per 5.0 m column bay (photo 30)
    for b in range(BAYS):
        bay_center = -HALF_LEN + (b + 0.5) * BAY
        for offset in (-1.22, 1.22):
            cy = bay_center + offset
            p.box(
                (_sx(WALL_X - 0.010), cy - 0.915, DECK_Z + 1.015),
                (_sx(WALL_X + 0.005), cy + 0.915, DECK_Z + 2.165),
                MAT_BAY_PANEL,
                uv_fit=True,
            )

    return p.finish()


def build_frieze():
    """Station-colored ceramic upper frieze, lower dado stripe, and bay frames (swapped per station)."""
    p = StationPiece("Station_Frieze")
    y0, y1 = -HALF_LEN, HALF_LEN
    frieze_uv = (1.0 / 0.60, 1.0 / 0.60)

    # Upper colored frieze band (0.18 m tall under ceiling) + top lip molding (distinct X/Y planes >= 6 mm apart)
    p.box((_sx(WALL_X - 0.016), y0 + 0.008, WALL_TOP_Z - 0.18), (_sx(WALL_X + 0.012), y1 - 0.008, WALL_TOP_Z - 0.036), MAT_FRIEZE, uv_scale=frieze_uv, bevel=0.003)
    p.box((_sx(WALL_X - 0.032), y0 + 0.016, WALL_TOP_Z - 0.046), (_sx(WALL_X + 0.024), y1 - 0.016, WALL_TOP_Z + 0.012), MAT_FRIEZE, uv_scale=frieze_uv, bevel=0.004)

    # Lower colored dado stripe (1 tile course = 0.075 m tall, bottom at 0.80 m above deck)
    p.box((_sx(WALL_X - 0.014), y0 + 0.024, DECK_Z + 0.80), (_sx(WALL_X + 0.036), y1 - 0.024, DECK_Z + 0.875), MAT_FRIEZE, uv_scale=frieze_uv, bevel=0.002)

    # Interior vertical bay divider stripes aligned with columns (distinct X depth, embedded into baseboard/dado/frieze)
    for i in range(1, BAYS):
        div_y = -HALF_LEN + i * BAY
        p.box((_sx(WALL_X - 0.010), div_y - 0.045, DECK_Z + 0.132), (_sx(WALL_X + 0.048), div_y + 0.045, WALL_TOP_Z - 0.172), MAT_FRIEZE, uv_scale=frieze_uv, bevel=0.002)

    for b in range(BAYS):
        bay_center = -HALF_LEN + (b + 0.5) * BAY
        for offset in (-1.22, 1.22):
            cy = bay_center + offset
            # Top and bottom frame rails (0.075 m thick)
            p.box((_sx(WALL_X - 0.024), cy - 0.985, DECK_Z + 2.160), (_sx(WALL_X + 0.060), cy + 0.985, DECK_Z + 2.235), MAT_FRIEZE, uv_scale=frieze_uv, bevel=0.003)
            p.box((_sx(WALL_X - 0.024), cy - 0.985, DECK_Z + 0.945), (_sx(WALL_X + 0.060), cy + 0.985, DECK_Z + 1.020), MAT_FRIEZE, uv_scale=frieze_uv, bevel=0.003)
            # Left and right frame stiles (6 mm shallower X and 4 mm inset in Y -> zero coplanar faces)
            for side_y in (-0.9475, 0.9475):
                p.box((_sx(WALL_X - 0.018), cy + side_y - 0.033, DECK_Z + 1.012), (_sx(WALL_X + 0.072), cy + side_y + 0.033, DECK_Z + 2.168), MAT_FRIEZE, uv_scale=frieze_uv, bevel=0.003)

    return p.finish()


def build_columns():
    """Riveted cast-iron square columns with capitals and longitudinal riveted girder in the station color."""
    p = StationPiece("Station_Columns")
    y0, y1 = -HALF_LEN, HALF_LEN
    cx = _sx(COL_X)

    # Columns every 5.0 m centered at -12.5, -7.5, -2.5, +2.5, +7.5, +12.5
    for b in range(BAYS):
        cy = -HALF_LEN + (b + 0.5) * BAY
        # Cast-iron dark plinth base (embedded into platform deck)
        p.box((cx - 0.145, cy - 0.145, DECK_Z - 0.005), (cx + 0.145, cy + 0.145, DECK_Z + 0.220), MAT_METAL_DARK, uv_scale=(1.0, 1.0), bevel=0.010)
        p.box((cx - 0.130, cy - 0.130, DECK_Z + 0.214), (cx + 0.130, cy + 0.130, DECK_Z + 0.290), MAT_METAL_DARK, uv_scale=(1.0, 1.0), bevel=0.008)

        # Riveted column shaft (embedded into plinth and capital)
        p.box((cx - 0.105, cy - 0.105, DECK_Z + 0.284), (cx + 0.105, cy + 0.105, DECK_Z + 2.656), MAT_COLUMN, uv_scale=(0.8, 0.8), bevel=0.006)
        # Corner steel flanges overlapping shaft cleanly
        for sx in (-0.114, 0.114):
            for sy in (-0.114, 0.114):
                p.box((cx + sx - 0.014, cy + sy - 0.014, DECK_Z + 0.300), (cx + sx + 0.014, cy + sy + 0.014, DECK_Z + 2.640), MAT_COLUMN, uv_scale=(0.8, 0.8), bevel=0.003)

        # Stepped 1913 capital (each tier slightly wider and embedded 6 mm into neighbors)
        p.box((cx - 0.135, cy - 0.135, DECK_Z + 2.648), (cx + 0.135, cy + 0.135, DECK_Z + 2.714), MAT_COLUMN, uv_scale=(0.8, 0.8), bevel=0.006)
        p.box((cx - 0.160, cy - 0.160, DECK_Z + 2.708), (cx + 0.160, cy + 0.160, DECK_Z + 2.844), MAT_COLUMN, uv_scale=(0.8, 0.8), bevel=0.008)
        p.box((cx - 0.185, cy - 0.185, DECK_Z + 2.838), (cx + 0.185, cy + 0.185, GIRDER_BOT_Z + 0.006), MAT_COLUMN, uv_scale=(0.8, 0.8), bevel=0.006)

    # Longitudinal riveted steel girder above the columns (web embedded into flanges, distinct end/Z planes)
    p.box((cx - 0.16, y0 + 0.004, GIRDER_BOT_Z), (cx + 0.16, y1 - 0.004, GIRDER_BOT_Z + 0.038), MAT_COLUMN, uv_scale=(0.6, 0.6), bevel=0.004)
    p.box((cx - 0.105, y0 + 0.008, GIRDER_BOT_Z + 0.034), (cx + 0.105, y1 - 0.008, GIRDER_TOP_Z - 0.034), MAT_COLUMN, uv_scale=(0.6, 0.6))
    p.box((cx - 0.16, y0 + 0.004, GIRDER_TOP_Z - 0.038), (cx + 0.16, y1 - 0.004, GIRDER_TOP_Z), MAT_COLUMN, uv_scale=(0.6, 0.6), bevel=0.004)
    # Vertical web stiffeners crossing the web and embedded into flanges (distinct Z from web)
    y = y0 + 0.625
    while y < y1:
        p.box((cx - 0.140, y - 0.025, GIRDER_BOT_Z + 0.028), (cx + 0.140, y + 0.025, GIRDER_TOP_Z - 0.028), MAT_COLUMN, uv_scale=(0.6, 0.6), bevel=0.002)
        y += 1.25

    return p.finish()


def build_ceiling():
    """Shallow jack-arch ceiling (bovedillas) over platform, dark ceiling over tracks, and light fixtures."""
    p = StationPiece("Station_Ceiling")
    y0, y1 = -HALF_LEN, HALF_LEN

    # Jack-arch vaults (1.00 m pitch) over the near platform, embedded into girder and main wall
    arch_step = 1.00
    n_arches = int(round(LENGTH / arch_step))
    plat_x0 = min(_sx(COL_X + 0.14), _sx(WALL_X + 0.02))
    plat_x1 = max(_sx(COL_X + 0.14), _sx(WALL_X + 0.02))
    beam_x0 = min(_sx(COL_X + 0.13), _sx(WALL_X + 0.015))
    beam_x1 = max(_sx(COL_X + 0.13), _sx(WALL_X + 0.015))
    for i in range(n_arches):
        ay0 = y0 + i * arch_step
        ay1 = ay0 + arch_step
        p.arch_vault(
            plat_x0, plat_x1,
            ay0 + 0.038, ay1 - 0.038,
            CEIL_Z - 0.085, rise=0.105, thickness=0.11,
            material=MAT_CEILING, segments=6,
        )
        # Transverse cream-painted ceiling rib separating each jack-arch vault (matching photos 28, 30)
        by0 = max(y0, ay0 - 0.045)
        by1 = min(y1, ay0 + 0.045)
        p.box((beam_x0, by0, CEIL_Z - 0.13), (beam_x1, by1, CEIL_Z - 0.06), MAT_CEILING, uv_scale=(0.8, 0.8))

    # Dark soot-blackened ceiling deck and beams over the tracks (embedded into far wall and girder)
    track_x0 = min(_sx(FAR_WALL_X - 0.02), _sx(COL_X - 0.13))
    track_x1 = max(_sx(FAR_WALL_X - 0.02), _sx(COL_X - 0.13))
    tbeam_x0 = min(_sx(FAR_WALL_X - 0.01), _sx(COL_X - 0.14))
    tbeam_x1 = max(_sx(FAR_WALL_X - 0.01), _sx(COL_X - 0.14))
    p.box((track_x0, y0, CEIL_Z - 0.04), (track_x1, y1, CEIL_Z + 0.20), MAT_CONCRETE, uv_scale=(0.35, 0.35))
    for i in range(1, n_arches, 2):
        by = y0 + i * arch_step
        p.box((tbeam_x0, by - 0.08, CEIL_Z - 0.22), (tbeam_x1, by + 0.08, CEIL_Z - 0.03), MAT_METAL_DARK, uv_scale=(0.5, 0.5))

    # Ceiling fluorescent lamp housings embedded up into the platform ceiling vaults
    lx = _sx(EDGE_X + 2.15)
    for b in range(BAYS):
        ly = -HALF_LEN + (b + 0.5) * BAY
        p.box((lx - 0.09, ly - 0.68, CEIL_Z - 0.185), (lx + 0.09, ly + 0.68, CEIL_Z - 0.05), MAT_METAL_DARK, uv_scale=(1.0, 1.0), bevel=0.004)
        p.box((lx - 0.065, ly - 0.63, CEIL_Z - 0.205), (lx + 0.065, ly + 0.63, CEIL_Z - 0.180), MAT_LIGHT, uv_fit=True)

    return p.finish()


def build_benches():
    """Slatted varnished wooden platform benches (2.20 x 0.45 x 0.45 m) against the tiled wall."""
    p = StationPiece("Station_Benches")
    bench_len = 2.20
    seat_z = DECK_Z + 0.45
    # Place 5 benches centered between columns along the platform
    for by in (-10.0, -5.0, 0.0, 5.0, 10.0):
        # 5 horizontal wooden slats across the 0.45 m bench depth
        for s in range(5):
            x_center = WALL_X - 0.08 - s * 0.085
            p.box(
                (_sx(x_center - 0.035), by - bench_len * 0.5, seat_z - 0.032),
                (_sx(x_center + 0.035), by + bench_len * 0.5, seat_z),
                MAT_WOOD,
                uv_scale=(0.7, 0.7),
                bevel=0.005,
            )
        # Two dark steel leg supports (nested with 6 mm penetration and distinct Y widths)
        for leg_dy in (-0.72, 0.72):
            ly = by + leg_dy
            # Floor foot bar embedded 5 mm into platform deck
            p.box((_sx(WALL_X - 0.44), ly - 0.030, DECK_Z - 0.005), (_sx(WALL_X - 0.06), ly + 0.030, DECK_Z + 0.024), MAT_METAL_DARK, uv_scale=(1.0, 1.0), bevel=0.003)
            # Front and rear legs embedded into foot bar and upper bracket
            p.box((_sx(WALL_X - 0.42), ly - 0.020, DECK_Z + 0.018), (_sx(WALL_X - 0.37), ly + 0.020, seat_z - 0.068), MAT_METAL_DARK, uv_scale=(1.0, 1.0), bevel=0.003)
            p.box((_sx(WALL_X - 0.13), ly - 0.020, DECK_Z + 0.018), (_sx(WALL_X - 0.08), ly + 0.020, seat_z - 0.068), MAT_METAL_DARK, uv_scale=(1.0, 1.0), bevel=0.003)
            # Upper steel bracket embedded 6 mm into wooden slats
            p.box((_sx(WALL_X - 0.46), ly - 0.026, seat_z - 0.074), (_sx(WALL_X - 0.04), ly + 0.026, seat_z - 0.026), MAT_METAL_DARK, uv_scale=(1.0, 1.0), bevel=0.003)

    return p.finish()


def _blur_horizontal(rgb, width_px):
    """Box blur along U only, wrapping at the edges, to fake motion blur on a sign seen at speed."""
    kernel = max(1, int(width_px))
    padded = np.concatenate((rgb[:, -kernel:], rgb, rgb[:, :kernel]), axis=1)
    summed = np.cumsum(padded, axis=1, dtype=np.float64)
    blurred = (summed[:, kernel:] - summed[:, :-kernel]) / kernel
    start = kernel // 2
    return blurred[:, start:start + rgb.shape[1]].astype(np.float32)


def build_sarmiento_sign():
    """Hanging enamel plaque 'Combinación F.C. Sarmiento' under the column girder, facing the near door."""
    p = StationPiece("Station_SarmientoSign")
    sign_w = 1.60
    sign_h = 0.32
    cy = -5.00  # Between the columns at -7.5 and -2.5, in view of the car door at -5.8
    cx = _sx(COL_X)
    bot_z = GIRDER_BOT_Z - 0.90  # ~2.0 m over the deck, low enough to read through the car door
    top_z = bot_z + sign_h

    # Dark metal frame, then one enamel face on each side of it.
    p.box((cx - 0.018, cy - sign_w * 0.5 - 0.016, bot_z - 0.016),
          (cx + 0.018, cy + sign_w * 0.5 + 0.016, top_z + 0.016), MAT_METAL_DARK, bevel=0.004)
    for face in (-1.0, 1.0):
        p.box((cx + face * 0.016, cy - sign_w * 0.5, bot_z),
              (cx + face * 0.026, cy + sign_w * 0.5, top_z), MAT_SIGN_SARMIENTO, uv_fit=True, bevel=0.002)
    # Two hanging rods up into the girder flange.
    for ry in (cy - sign_w * 0.38, cy + sign_w * 0.38):
        p.box((cx - 0.008, ry - 0.008, top_z + 0.010), (cx + 0.008, ry + 0.008, GIRDER_BOT_Z + 0.010), MAT_METAL_DARK)

    return p.finish()


def build_signs():
    """Three 1913 enameled station sign plaques (2.00 x 0.42 m) aligned with the car's three doorways."""
    p = StationPiece("Station_Signs")
    sign_w = 2.00
    sign_h = 0.42
    bot_z = DECK_Z + 2.35  # 2.35 m above deck (2.30 m in car space; bottom 2.35..top 2.77 under frieze)
    top_z = bot_z + sign_h

    for sy in SIGN_YS:
        # Outer dark metal backing rim (embedded cleanly into wall, proud of any frieze divider)
        p.box(
            (_sx(WALL_X - 0.028), sy - sign_w * 0.5 - 0.014, bot_z - 0.014),
            (_sx(WALL_X + 0.012), sy + sign_w * 0.5 + 0.014, top_z + 0.014),
            MAT_METAL_DARK,
            uv_scale=(1.0, 1.0),
            bevel=0.005,
        )
        # Glossy white enameled face plaque (embedded 6 mm into backing rim, UV-fit 0..1 for crisp double border)
        p.box(
            (_sx(WALL_X - 0.040), sy - sign_w * 0.5, bot_z),
            (_sx(WALL_X - 0.022), sy + sign_w * 0.5, top_z),
            MAT_SIGN,
            uv_fit=True,
            bevel=0.003,
        )

    return p.finish()


def export_fbx(objects):
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.fbx(
        filepath=OUT_FBX,
        use_selection=True,
        object_types={"MESH"},
        apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z",
        axis_up="Y",
        bake_space_transform=True,
        mesh_smooth_type="FACE",
        use_mesh_modifiers=True,
        use_triangles=True,
        use_tspace=False,
        add_leaf_bones=False,
        bake_anim=False,
    )


def main():
    extra_args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--signs-only" in extra_args:
        os.makedirs(OUT_TEX, exist_ok=True)
        _paint_sign_enamel(2048, 512)
        print("@@JSON@@" + json.dumps({"ok": True, "signs_only": True, "out": OUT_TEX}))
        return

    bpy.context.scene.unit_settings.system = "METRIC"
    paint_station_textures()

    objects = [
        build_platform(),
        build_wall(),
        build_frieze(),
        build_columns(),
        build_ceiling(),
        build_benches(),
        build_signs(),
        build_sarmiento_sign(),
    ]

    export_fbx(objects)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

    triangles = {}
    for obj in objects:
        obj.data.calc_loop_triangles()
        triangles[obj.name] = len(obj.data.loop_triangles)

    print("@@JSON@@" + json.dumps({
        "ok": True,
        "fbx": OUT_FBX,
        "blend": OUT_BLEND,
        "length_m": LENGTH,
        "total_triangles": sum(triangles.values()),
        "triangles": triangles,
    }))


if __name__ == "__main__":
    main()
