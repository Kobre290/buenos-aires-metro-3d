"""Builds the La Brugeoise car in Blender and exports every piece to Unity.

Run from the repository root:
    python .claude/skills/blender-core/scripts/run_in_blender.py --empty Art/Blender/build_train_car.py
Add `-- --blockout` for simple volumes. Sizes come from Art/References/measurements.md.

X is across the car, Y along it, Z up. The floor is at Z = 0.
"""
import json
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import car_geometry as geo  # noqa: E402
from car_geometry import X, Y, Z, Piece, arched, circle, rectangle, rounded  # noqa: E402

OUT = os.path.join(HERE, "..", "..", "Estampitas", "Assets", "Art", "TrainCar")
DETAIL = "--blockout" not in sys.argv

# Published or estimated sizes
OUTER = 1.30
INNER = 1.20
DOOR = 1.20
DOOR_HEIGHT = 1.97
WALL = 4.60
BAYS = 5
BAY = WALL / BAYS
END = 1.50
SILL = 0.98
GLASS_WIDTH = 0.68
GLASS_TOP = 1.86
SEAT_WIDTH = 0.90
BACK = 0.94
CEILING = 2.42
ADVERT_WIDTH = 0.90
MODULE = WALL + DOOR
CAB_SIDE = -0.35  # the driver's cab takes the side with lower X
HEADLAMP_Z = 2.34
RAIL_TOP = -0.89
TRACK_GAUGE = 1.435

WOOD, DARK, SLAT = "WoodPanel", "WoodDark", "WoodSlat"
YELLOW, CREAM, FLOOR = "PaintYellow", "PaintCream", "FloorRed"
BRONZE, STEEL, IRON = "Bronze", "Steel", "UnderframeIron"
GLASS, MIRROR, LAMP, HEADLAMP = "Glass", "Mirror", "LampGlass", "HeadlampGlass"
LEATHER, RING, RUBBER = "Leather", "RingWhite", "Rubber"
ADVERT = "AdvertTea"  # the scene swaps it for the other adverts
BLUE, GRAY, STRIPE = "PaintBlue", "PaintGray", "PaintStripe"


def ceiling_height(x):
    """Low arch between the two dark rails."""
    return CEILING - 0.14 * (x / 0.95) ** 2


def cove(offset=0.0, steps=6):
    """Curved advert band, from the top of the wall to the ceiling rail."""
    x0, z0, x1, z1 = INNER, 2.06, 0.95, ceiling_height(0.95)
    return [(x0 + offset - (x0 - x1) * (1 - math.cos(t)), z0 + (z1 - z0) * math.sin(t) + offset)
            for t in (math.pi / 2 * i / steps for i in range(steps + 1))]


def side_wall(p, start, bays, length):
    """Right wall, from `start` along +Y. Each bay is 'blind' or 'window'."""
    end = start + length
    p.box((INNER, start, -0.02), (INNER + 0.03, end, 0.90), YELLOW, bevel=0)
    p.box((INNER - 0.015, start, 0), (INNER + 0.01, end, 0.10), DARK)
    p.box((INNER - 0.035, start, 0.88), (INNER + 0.05, end, SILL), WOOD, bevel=0.008)
    # Outside, seen from the platform (photos 41 & 42); staggered X/Z by 1-2 mm to prevent coplanar faces
    p.box((OUTER - 0.030, start, -0.146), (OUTER - 0.006, end, 0.892), BLUE, bevel=0)
    p.box((OUTER - 0.012, start + 0.001, -0.150), (OUTER - 0.001, end - 0.001, -0.115), BLUE, bevel=0.003)
    p.box((OUTER - 0.030, start + 0.001, 0.890), (OUTER - 0.001, end - 0.001, SILL + 0.002), STRIPE, bevel=0.004)
    if p.detail:
        p.box((OUTER - 0.014, start + 0.002, SILL), (OUTER - 0.002, end - 0.002, SILL + 0.024), GRAY, bevel=0.003)
        p.box((OUTER - 0.014, start + 0.002, DOOR_HEIGHT - 0.024), (OUTER - 0.002, end - 0.002, DOOR_HEIGHT + 0.006), GRAY, bevel=0.003)

    size = length / len(bays)
    for i, kind in enumerate(bays):
        a, b = start + i * size, start + (i + 1) * size
        glass = min(GLASS_WIDTH, size - 0.16)
        g0, g1 = (a + b - glass) / 2, (a + b + glass) / 2
        hole = arched(g0, g1, SILL + 0.02, GLASS_TOP, 0.07)
        p.prism(rectangle(a, b, SILL, DOOR_HEIGHT + 0.02), INNER, INNER + 0.04, X, WOOD, [hole], bevel=0.003, grain=Z)
        if kind == "window":
            p.prism(rectangle(a + 0.001, b - 0.001, SILL + 0.002, DOOR_HEIGHT - 0.002), OUTER - 0.030, OUTER - 0.008, X, GRAY, [hole], bevel=0.003)
            p.box((1.252, g0 - 0.02, SILL), (1.256, g1 + 0.02, GLASS_TOP + 0.02), GLASS, bevel=0)
            if p.detail:
                window_sash(p, g0, g1)
                ext_bead = arched(g0 - 0.024, g1 + 0.024, SILL + 0.004, GLASS_TOP + 0.024, 0.072)
                p.prism(ext_bead, OUTER - 0.012, OUTER - 0.003, X, GRAY, [hole], bevel=0.003)
        else:
            p.box((OUTER - 0.030, a + 0.001, SILL + 0.002), (OUTER - 0.014, b - 0.001, DOOR_HEIGHT - 0.002), GRAY, bevel=0)
            if p.detail:
                p.prism(rectangle(a + 0.002, b - 0.002, SILL + 0.004, DOOR_HEIGHT - 0.004), OUTER - 0.016, OUTER - 0.007, X, GRAY, [hole], bevel=0.003)
            p.box((INNER + 0.018, g0 - 0.02, SILL + 0.005), (INNER + 0.024, g1 + 0.02, GLASS_TOP + 0.02), MIRROR, bevel=0)
        if p.detail:
            bead = arched(g0 - 0.018, g1 + 0.018, SILL + 0.002, GLASS_TOP + 0.018, 0.07)
            p.prism(bead, INNER - 0.008, INNER + 0.005, X, DARK, [hole], bevel=0.003, grain=Z)
    for i in range(len(bays) + 1):
        y = start + i * size
        pilaster(p, y)
        if p.detail:
            y0, y1 = max(start + 0.005, y - 0.028), min(end - 0.005, y + 0.028)
            p.box((OUTER - 0.010, y0, SILL + 0.022), (OUTER, y1, DOOR_HEIGHT - 0.022), GRAY, bevel=0.003)
            if 0 < i < len(bays):
                p.box((OUTER - 0.009, y - 0.009, -0.116), (OUTER - 0.002, y + 0.009, 0.891), BLUE, bevel=0.002)


def pilaster(p, y):
    p.box((INNER - 0.018, y - 0.04, SILL - 0.01), (INNER + 0.01, y + 0.04, DOOR_HEIGHT + 0.025), WOOD, grain=Z)
    if p.detail:
        p.box((INNER - 0.033, y - 0.05, 1.915), (INNER, y + 0.05, DOOR_HEIGHT - 0.002), DARK)


def window_sash(p, g0, g1):
    """The framed lower pane, with its arched opening and the leather pull."""
    hole = arched(g0 + 0.05, g1 - 0.05, SILL + 0.06, SILL + 0.27, 0.05)
    p.prism(rectangle(g0 - 0.01, g1 + 0.01, SILL + 0.005, SILL + 0.33), INNER + 0.035, INNER + 0.05, X, WOOD, [hole], bevel=0.003, grain=Y)
    middle = (g0 + g1) / 2
    p.box((INNER + 0.026, middle - 0.035, SILL + 0.275), (INNER + 0.036, middle + 0.035, SILL + 0.325), BRONZE, bevel=0.002)
    p.box((INNER + 0.012, middle - 0.012, SILL + 0.21), (INNER + 0.027, middle + 0.012, SILL + 0.32), LEATHER, bevel=0.003)


def upper_wall(p, start, end):
    """Header, advert band, ceiling rail and outside gutter. Runs over the doors too."""
    p.box((INNER - 0.03, start, DOOR_HEIGHT), (INNER + 0.06, end, 2.06), WOOD, bevel=0.008)
    band = cove()
    p.prism(band + [(x + 0.02, z + 0.02) for x, z in reversed(band)], start, end, Y, CREAM)
    x, z = band[-1]
    p.box((x - 0.035, start, z - 0.035), (x + 0.02, end, z + 0.01), DARK, bevel=0.008)
    p.box((OUTER - 0.03, start, DOOR_HEIGHT), (OUTER - 0.004, end, 2.16), GRAY, bevel=0)
    p.box((OUTER - 0.022, start, 2.16), (OUTER, end, 2.24), BLUE, bevel=0.004)


def door_frame(p, edge, direction):
    """Post where the wall meets the door opening. direction points to the wall."""
    # Interior jamb stays varnished wood; exterior jamb matches the painted livery (photos 25 & 41).
    p.box((INNER - 0.028, edge - direction * 0.004, 0.001), (OUTER - 0.028, edge + direction * 0.045, DOOR_HEIGHT + 0.01), WOOD, grain=Z)
    p.box((OUTER - 0.029, edge - direction * 0.002, -0.149), (OUTER, edge + direction * 0.042, 0.889), BLUE, bevel=0.003)
    p.box((OUTER - 0.029, edge - direction * 0.002, 0.889), (OUTER + 0.0005, edge + direction * 0.042, SILL + 0.001), STRIPE, bevel=0.003)
    p.box((OUTER - 0.029, edge - direction * 0.002, SILL + 0.001), (OUTER, edge + direction * 0.042, DOOR_HEIGHT + 0.009), GRAY, bevel=0.003)


def roof_and_floor(p, start, end, ribs):
    p.box((-OUTER + 0.028, start, -0.08), (OUTER - 0.028, end, 0), FLOOR, bevel=0)
    xs = [-0.95 + 1.9 * i / 12 for i in range(13)]
    under = [(x, ceiling_height(x)) for x in xs]
    p.prism(under + [(x, z + 0.02) for x, z in reversed(under)], start, end, Y, CREAM)
    outer = [(-OUTER + 2 * OUTER * i / 12) for i in range(13)]
    roof = [(x, 2.62 - 0.38 * (x / OUTER) ** 2) for x in outer]
    p.prism(roof + [(x, z + 0.03) for x, z in reversed(roof)], start, end, Y, BLUE)
    if not p.detail:
        return
    for y in ribs:
        p.tube([(x, y, z - 0.002) for x, z in under], 0.008, CREAM, segments=6)
        for side in (-1, 1):
            p.tube([(side * x, y, z) for x, z in cove(-0.003)], 0.012, CREAM, segments=6)


def floor_hatches(p, y):
    """Thin metal outlines of the motor hatches, next to the doors."""
    for x0, x1 in ((-0.95, -0.12), (0.12, 0.95)):
        outline = rectangle(x0, x1, y - 0.22, y + 0.22)
        inner = rectangle(x0 + 0.008, x1 - 0.008, y - 0.212, y + 0.212)
        p.prism(outline, -0.005, 0.0015, Z, STEEL, [inner])


def build_module():
    half = MODULE / 2
    wall = WALL / 2
    sides = Piece("Car_Module", DETAIL)
    side_wall(sides, -wall, ["blind", "window", "window", "window", "blind"], WALL)
    upper_wall(sides, -half, half)
    door_frame(sides, -wall, 1)
    door_frame(sides, wall, -1)
    for edge in (-1, 1):
        sides.box((INNER - 0.02, edge * wall, -0.005), (OUTER, edge * half, 0.004), STEEL, bevel=0)
        sides.box((OUTER - 0.030, edge * wall, -0.150), (OUTER - 0.004, edge * half, -0.005), BLUE, bevel=0)
    mirrored = sides.finish(mirror_x=True)

    middle = Piece("Middle", DETAIL)
    roof_and_floor(middle, -half, half, [(i - 2.5) * MODULE / 6 for i in range(6)])
    if DETAIL:
        floor_hatches(middle, -half + 0.3)
        floor_hatches(middle, half - 0.3)
    return join(mirrored, middle.finish())


def front_window(p, x0, x1, y):
    """One front bay: lower wood, window and upper panel."""
    glass = [(x0 + 0.05, 1.02), (x1 - 0.05, 1.02), (x1 - 0.05, 1.90), (x0 + 0.05, 1.90)]
    p.prism(rectangle(x0, x1, 0.98, 2.0), y, y + 0.04, Y, WOOD, [glass], bevel=0.003, grain=Z)
    p.prism(rectangle(x0, x1, 0.98, 2.0), y + 0.07, y + 0.094, Y, GRAY, [glass], bevel=0.003)
    p.box((x0 + 0.03, y + 0.052, 1.0), (x1 - 0.03, y + 0.056, 1.92), GLASS, bevel=0)


def build_end():
    """Half a door, the last side bays, the driver's cab and the end seats."""
    length = DOOR / 2 + END
    wall = DOOR / 2
    inside = length - 0.10
    sides = Piece("Car_End", DETAIL)
    side_wall(sides, wall, ["blind", "window"], END - 0.10)
    upper_wall(sides, 0, inside)
    door_frame(sides, wall, 1)
    sides.box((INNER - 0.02, 0, -0.005), (OUTER, wall, 0.004), STEEL, bevel=0)
    sides.box((OUTER - 0.030, 0, -0.150), (OUTER - 0.004, wall, -0.005), BLUE, bevel=0)
    # Corner posts continue the blue/yellow/gray exterior livery around the front corners (photo 42)
    sides.box((INNER, inside + 0.001, -0.149), (OUTER, length, 0.889), BLUE, bevel=0.004)
    sides.box((INNER, inside + 0.001, 0.889), (OUTER + 0.0005, length + 0.0005, SILL + 0.001), STRIPE, bevel=0.004)
    sides.box((INNER, inside + 0.001, SILL + 0.001), (OUTER, length, 1.985), GRAY, bevel=0.004)
    sides.box((OUTER - 0.030, inside + 0.001, 1.985), (OUTER - 0.001, length - 0.005, 2.162), GRAY, bevel=0.003)
    sides.box((OUTER - 0.024, inside + 0.001, 2.160), (OUTER, length, 2.245), BLUE, bevel=0.004)
    mirrored = sides.finish(mirror_x=True)

    p = Piece("Front", DETAIL)
    roof_and_floor(p, 0, length - 0.015, [0.3, 1.2])
    # Front wall
    p.box((-INNER, inside, 0), (INNER, inside + 0.03, 0.98), YELLOW, bevel=0)
    p.box((-INNER, inside - 0.03, 0.90), (INNER, inside + 0.03, 0.99), WOOD, bevel=0.008)
    p.box((-INNER + 0.001, length - 0.032, -0.147), (INNER - 0.001, length - 0.006, 0.892), BLUE, bevel=0)
    p.box((-INNER + 0.002, length - 0.012, -0.150), (INNER - 0.002, length - 0.001, -0.115), BLUE, bevel=0.003)
    if DETAIL:
        for mx in (CAB_SIDE, 0.42):
            p.box((mx - 0.016, length - 0.009, -0.116), (mx + 0.016, length - 0.001, 0.890), BLUE, bevel=0.003)
        p.box((-INNER + 0.002, length - 0.009, 0.36), (INNER - 0.002, length - 0.002, 0.382), BLUE, bevel=0.002)
        # Small steel lower inspection latches matching photos 26 & 27
        for lx in (-0.72, 0.10, 0.82):
            p.box((lx - 0.016, length - 0.008, -0.112), (lx + 0.016, length, -0.055), STEEL, bevel=0.002)
    p.box((-INNER + 0.001, length - 0.030, 0.890), (INNER - 0.001, length - 0.001, SILL + 0.001), STRIPE, bevel=0.004)
    for x0, x1 in ((-INNER, CAB_SIDE), (CAB_SIDE, 0.42), (0.42, INNER)):
        front_window(p, x0, x1, inside)
    if DETAIL:
        p.box((-INNER + 0.002, length - 0.013, SILL), (INNER - 0.002, length - 0.002, SILL + 0.024), GRAY, bevel=0.003)
        p.box((-INNER + 0.002, length - 0.013, 1.98), (INNER - 0.002, length - 0.002, 2.012), GRAY, bevel=0.003)
        for mx in (CAB_SIDE, 0.42):
            p.box((mx - 0.022, length - 0.010, SILL + 0.022), (mx + 0.022, length, 1.982), GRAY, bevel=0.003)
    under = [(x, ceiling_height(x)) for x in (0.95 - 1.9 * i / 12 for i in range(13))]
    top = [(-INNER, 2.0), (INNER, 2.0)] + cove() + under[1:-1] + [(-x, z) for x, z in reversed(cove())]
    p.prism(top, inside, inside + 0.03, Y, WOOD, grain=X)
    roof = [(x, 2.62 - 0.38 * (x / OUTER) ** 2) for x in (OUTER - 2 * OUTER * i / 12 for i in range(13))]
    # Circular forehead recess for Car_Headlamp, closed from behind inside the wall cavity
    lamp_hole = circle(0.0, HEADLAMP_Z, 0.112, steps=24)
    p.prism([(-OUTER, 1.99), (OUTER, 1.99)] + roof, length - 0.032, length - 0.004, Y, GRAY, [lamp_hole], bevel=0.003)
    p.revolve([(0.118, length - 0.068), (0.118, length - 0.028)], (0.0, 0.0, HEADLAMP_Z), IRON, segments=20, axis=Y)
    # Curved blue roof brow arch flowing seamlessly into the side gutters (photos 26 & 42)
    brow_outer = [(x, 2.65 - 0.38 * (x / OUTER) ** 2) for x in (OUTER - 2 * OUTER * i / 12 for i in range(13))]
    brow_inner = [(x, 2.575 - 0.415 * (x / OUTER) ** 2) for x in (-OUTER + 2 * OUTER * i / 12 for i in range(13))]
    p.prism(brow_outer + brow_inner, length - 0.028, length, Y, BLUE, bevel=0.003)
    cab(p, wall + 0.05, inside)
    end_bench(p, inside)
    return join(mirrored, p.finish())


def cab(p, start, end):
    """Wooden box of the driver. Its door has an oval porthole."""
    def panelled(outline_x, low, high, axis, at, holes=()):
        p.prism(rectangle(low, high, 0, outline_x), at, at + 0.03, axis, WOOD, holes, grain=Z)

    height = 2.10
    side = CAB_SIDE
    cx = (-INNER + side) / 2
    oval = [(cx + 0.10 * math.cos(t), 1.55 + 0.15 * math.sin(t)) for t in (2 * math.pi * i / 24 for i in range(24))]
    panelled(height, -INNER, side, Y, start, [oval])
    panelled(height, start + 0.03, end, X, side - 0.031)
    p.box((-INNER, start, height), (side, end, height + 0.03), WOOD)
    p.box((cx - 0.13, start + 0.012, 1.38), (cx + 0.13, start + 0.016, 1.72), GLASS, bevel=0)
    if not p.detail:
        return
    p.tube([(x, start, z) for x, z in oval], 0.014, BRONZE, segments=8, closed=True)
    for x0, x1 in ((-INNER + 0.06, cx - 0.17), (cx + 0.17, side - 0.05)):
        raised_panel(p, x0, x1, 1.05, 2.0, start, -1, Y)
    raised_panel(p, -INNER + 0.06, side - 0.05, 0.15, 0.95, start, -1, Y)
    middle = (start + end) / 2
    for y0, y1 in ((start + 0.06, middle - 0.03), (middle + 0.03, end - 0.06)):
        raised_panel(p, y0, y1, 1.05, 2.0, side, 1, X)
        raised_panel(p, y0, y1, 0.15, 0.95, side, 1, X)
    for z in (1.0, 2.08):
        p.box((-INNER, start - 0.012, z - 0.025), (side + 0.012, start, z + 0.025), DARK)
        p.box((side, start, z - 0.025), (side + 0.012, end, z + 0.025), DARK)
    p.box((side - 0.1, start - 0.03, 0.98), (side - 0.085, start, 1.10), BRONZE)


def raised_panel(p, a0, a1, b0, b1, at, direction, axis):
    """Moulding frame and raised center on a wooden surface."""
    frame = rectangle(a0, a1, b0, b1)
    inner = rectangle(a0 + 0.016, a1 - 0.016, b0 + 0.016, b1 - 0.016)
    p.prism(frame, at - direction * 0.002, at + direction * 0.009, axis, DARK, [inner], bevel=0.003)
    center = rectangle(a0 + 0.04, a1 - 0.04, b0 + 0.04, b1 - 0.04)
    p.prism(center, at - direction * 0.002, at + direction * 0.007, axis, WOOD, bevel=0.005, grain=Z)


# Side view of a seat: (distance from the back, height), from the top to the front edge
SEAT_PROFILE = [(0.055, 0.915), (0.062, 0.80), (0.075, 0.66), (0.092, 0.54), (0.115, 0.475), (0.165, 0.437),
                (0.24, 0.432), (0.34, 0.440), (0.44, 0.452), (0.505, 0.452), (0.535, 0.435), (0.540, 0.405)]


def along(profile, distance):
    """Point and direction at a distance along the profile."""
    for (y0, z0), (y1, z1) in zip(profile, profile[1:]):
        step = math.hypot(y1 - y0, z1 - z0)
        if distance <= step:
            t = distance / step
            return (y0 + (y1 - y0) * t, z0 + (z1 - z0) * t), ((y1 - y0) / step, (z1 - z0) / step)
        distance -= step
    return profile[-1], ((y1 - y0) / step, (z1 - z0) / step)


def slats(p, profile, x0, x1, width=0.034, gap=0.005, thick=0.014):
    total = sum(math.dist(a, b) for a, b in zip(profile, profile[1:]))
    count = int(total / (width + gap))
    pitch = total / count
    for i in range(count):
        (y, z), (dy, dz) = along(profile, (i + 0.5) * pitch)
        h, ny, nz = (pitch - gap) / 2, dz * thick, -dy * thick
        corners = [(y - dy * h, z - dz * h), (y + dy * h, z + dz * h),
                   (y + dy * h + ny, z + dz * h + nz), (y - dy * h + ny, z - dz * h + nz)]
        p.prism(corners, x0, x1, X, SLAT, bevel=0.003, grain=X)


def seat_end(profile, back, drop=0.05):
    """Outline of the side of a seat: the profile plus its lower, thicker edge."""
    lower = [(y - 0.005, z - drop) for y, z in profile[5:]]
    return [(back, profile[0][1] + 0.02)] + [(y + 0.004, z + 0.006) for y, z in profile] + lower[::-1] + [(back, 0.38)]


def build_seat():
    p = Piece("Car_Seat", DETAIL)
    half = SEAT_WIDTH / 2
    if not DETAIL:
        p.box((-half, 0, 0.36), (half, 0.06, BACK), WOOD)
        p.box((-half, 0.06, 0.38), (half, 0.54, 0.45), SLAT)
        for x in (-half + 0.03, half - 0.03):
            p.box((x - 0.015, 0.46, 0), (x + 0.015, 0.49, 0.38), STEEL)
        return p.finish()
    # Back panel, with three raised panels behind
    p.box((-half + 0.026, 0.001, 0.36), (half - 0.026, 0.03, 0.92), WOOD, grain=X)
    for i in range(3):
        width = (SEAT_WIDTH - 0.14) / 3
        x0 = -half + 0.07 + i * width
        raised_panel(p, x0 + 0.02, x0 + width - 0.02, 0.46, 0.87, 0.0, -1, Y)
    p.box((-half, -0.012, 0.92), (half, 0.068, BACK), WOOD, bevel=0.007, grain=X)
    slats(p, SEAT_PROFILE, -half + 0.028, half - 0.028)
    for side in (-1, 1):
        x0, x1 = side * half, side * (half - 0.028)
        p.prism(seat_end(SEAT_PROFILE, 0.0), min(x0, x1), max(x0, x1), X, DARK, bevel=0.004, grain=Z)
        p.box((side * (half + 0.002), -0.014, 0.87), (side * (half - 0.05), 0.072, BACK + 0.003), STEEL, bevel=0.006)
        for y in (0.02, 0.46):
            x = side * (half - 0.026)
            p.revolve([(0.013, 0), (0.024, 0.0), (0.024, 0.008), (0.014, 0.016), (0.0125, 0.42)][1:], (x, y, 0), STEEL, segments=10)
    # Screws that hold the slats
    total = sum(math.dist(a, b) for a, b in zip(SEAT_PROFILE, SEAT_PROFILE[1:]))
    for i in range(int(total / 0.039)):
        (y, z), (dy, dz) = along(SEAT_PROFILE, (i + 0.5) * total / int(total / 0.039))
        for x in (-half + 0.05, 0.0, half - 0.05):
            ny, nz = -dz * 0.0015, dy * 0.0015
            p.box((x - 0.004, y + ny - 0.0035, z + nz - 0.0035), (x + 0.004, y + ny + 0.0035, z + nz + 0.0035), BRONZE, bevel=0.001)
    return p.finish()


def end_bench(p, wall):
    """Long bench under the front windows, on a yellow base."""
    x0, x1 = CAB_SIDE + 0.005, INNER - 0.016
    if not p.detail:
        p.box((x0, wall - 0.52, 0), (x1, wall, 0.45), YELLOW)
        return
    profile = [(wall - y, z) for y, z in SEAT_PROFILE]
    total = sum(math.dist(a, b) for a, b in zip(profile, profile[1:]))
    count = int(total / 0.039)
    pitch = total / count
    for i in range(count):
        (y, z), (dy, dz) = along(profile, (i + 0.5) * pitch)
        h, ny, nz = (pitch - 0.005) / 2, -dz * 0.014, dy * 0.014
        corners = [(y - dy * h, z - dz * h), (y + dy * h, z + dz * h),
                   (y + dy * h + ny, z + dz * h + nz), (y - dy * h + ny, z - dz * h + nz)]
        p.prism(corners, x0, x1, X, SLAT, bevel=0.003, grain=X)
    p.box((x0, wall - 0.50, 0), (x1, wall - 0.48, 0.41), YELLOW)


def build_door():
    """Two sliding leaves, in the right wall. Y = 0 is where they meet."""
    leaves = []
    for name, side in (("Leaf_A", -1), ("Leaf_B", 1)):
        p = Piece(name, DETAIL)
        a, b = sorted((0.0, side * DOOR / 2))
        ea, eb = sorted((side * 0.017, side * (DOOR / 2 - 0.001)))
        low, high = INNER + 0.030, INNER + 0.065
        glass = rounded(a + 0.11, b - 0.11, 0.99, 1.85, 0.06)
        p.prism(rectangle(a, b, 0, DOOR_HEIGHT), low, high, X, WOOD, [glass], bevel=0.003, grain=Z)
        p.box((low + 0.016, a + 0.09, 0.97), (low + 0.020, b - 0.09, 1.87), GLASS, bevel=0)
        # Exterior painted face: pale gray full height, continuing yellow belt stripe and rubber seal (photos 24 & 25)
        p.box((low + 0.003, 0.0, 0.001), (high + 0.009, side * 0.016, DOOR_HEIGHT - 0.001), RUBBER, bevel=0.002)
        p.box((high - 0.002, ea, 0.001), (high + 0.006, eb, 0.891), GRAY, bevel=0.002)
        p.box((high - 0.002, ea, 0.890), (high + 0.008, eb, SILL + 0.001), STRIPE, bevel=0.002)
        p.prism(rectangle(ea, eb, SILL + 0.001, DOOR_HEIGHT - 0.001), high - 0.002, high + 0.006, X, GRAY, [glass], bevel=0.002)
        if DETAIL:
            edge = rounded(a + 0.09, b - 0.09, 0.97, 1.87, 0.075)
            p.prism(edge, low - 0.008, low + 0.002, X, WOOD, [glass], bevel=0.003, grain=Z)
            ext_edge = rounded(a + 0.092, b - 0.092, 0.972, 1.868, 0.072)
            p.prism(ext_edge, high + 0.003, high + 0.010, X, GRAY, [glass], bevel=0.002)
            raised_panel(p, a + 0.08, b - 0.08, 0.20, 0.88, low, -1, X)
            p.box((low - 0.003, a + 0.01, 0.0), (low + 0.001, b - 0.01, 0.13), BRONZE, bevel=0)
            y = side * 0.035
            p.box((low - 0.004, y - 0.028, 0.80), (low + 0.001, y + 0.028, 1.16), STEEL, bevel=0.002)
            z = 0.90 if side < 0 else 1.0
            grip = [(low, y, z), (low - 0.035, y, z + 0.012), (low - 0.045, y, z + 0.035),
                    (low - 0.045, y, z + 0.105), (low - 0.035, y, z + 0.128), (low, y, z + 0.14)]
            p.tube(grip, 0.008, STEEL)
            for z in (0.82, 1.14):
                p.revolve([(0.006, -0.004), (0.006, 0.004)], (low - 0.005, y, z), BRONZE, segments=8)
            # Exterior vertical steel pull handle (recessed within OUTER = 1.30 so leaves slide cleanly)
            ey = side * 0.055
            p.box((high + 0.005, ey - 0.018, 0.84), (high + 0.009, ey + 0.018, 1.12), STEEL, bevel=0.002)
            ext_grip = [
                (high + 0.007, ey, 0.88),
                (high + 0.020, ey, 0.892),
                (high + 0.024, ey, 0.915),
                (high + 0.024, ey, 1.045),
                (high + 0.020, ey, 1.068),
                (high + 0.007, ey, 1.08),
            ]
            p.tube(ext_grip, 0.006, STEEL, segments=8)
        leaves.append(p.finish())
    return leaves


def build_lamp():
    """Hangs from the ceiling: its origin is the contact point."""
    p = Piece("Car_Lamp", DETAIL)
    p.revolve([(0.062, 0.004), (0.066, -0.006), (0.060, -0.014), (0.050, -0.018), (0.046, -0.028), (0.036, -0.034),
               (0.034, -0.055), (0.040, -0.062), (0.030, -0.070)], (0, 0, 0), BRONZE, segments=24)
    p.revolve([(0.032, -0.062), (0.040, -0.072), (0.052, -0.095), (0.060, -0.130), (0.063, -0.165), (0.060, -0.172),
               (0.045, -0.176), (0.015, -0.178)], (0, 0, 0), LAMP, segments=24)
    return p.finish()


def build_handle():
    """Leather strap with its ring. Hangs from a ceiling rib."""
    p = Piece("Car_Handle", DETAIL)
    p.box((-0.016, -0.012, -0.018), (0.016, 0.012, 0.004), CREAM)
    p.box((-0.011, -0.003, -0.36), (0.011, 0.003, -0.015), LEATHER, bevel=0.001)
    p.box((-0.013, -0.011, -0.385), (0.013, 0.011, -0.345), LEATHER)
    steps = 24 if DETAIL else 10
    ring = [(0.055 * math.sin(t), 0, -0.425 + 0.055 * math.cos(t)) for t in (2 * math.pi * i / steps for i in range(steps))]
    p.tube(ring, 0.0085, RING, closed=True)
    return p.finish()


def build_pole():
    """From the top of a seat back to the ceiling, next to the aisle. Its origin is on the floor."""
    p = Piece("Car_Pole", DETAIL)
    top = ceiling_height(0.33)
    p.revolve([(0.019, BACK - 0.02), (0.019, top)], (0, 0, 0), CREAM, segments=16)
    if DETAIL:
        for z in (BACK + 0.012, top - 0.22):
            p.revolve([(0.019, z - 0.016), (0.026, z - 0.010), (0.027, z), (0.026, z + 0.010), (0.019, z + 0.016)], (0, 0, 0), BRONZE, segments=16)
        p.revolve([(0.020, top - 0.055), (0.030, top - 0.045), (0.046, top - 0.022), (0.052, top - 0.012)], (0, 0, 0), BRONZE, segments=48, flutes=12, flute_depth=0.07)
        p.revolve([(0.060, top - 0.014), (0.070, top - 0.006), (0.070, top + 0.004)], (0, 0, 0), CREAM, segments=24)
    return p.finish()


def build_advert():
    """Printed card on the right cove, between two ribs. Its origin is on the floor, in the middle of the car.

    The picture fills the first UV map: U follows the reading direction and V goes up.
    """
    band = cove(-0.003, steps=12)[1:-1]
    lengths = [0.0]
    for a, b in zip(band, band[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))
    half = ADVERT_WIDTH / 2
    verts = [(x, y, z) for x, z in band for y in (half, -half)]
    faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(band) - 1)]
    mesh = bpy.data.meshes.new("Car_Advert")
    mesh.from_pydata(verts, [], faces)
    uv = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        row, side = divmod(loop.vertex_index, 2)
        uv.data[loop.index].uv = (side, lengths[row] / lengths[-1])
    for face in mesh.polygons:
        face.use_smooth = True
    mesh.materials.append(bpy.data.materials.get(ADVERT) or bpy.data.materials.new(ADVERT))
    obj = bpy.data.objects.new("Car_Advert", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build_headlamp():
    """Round upper cab headlamp (photos 26 & 42). Origin sits on the front forehead plane, facing +Y."""
    p = Piece("Car_Headlamp", DETAIL)
    # Sleek recessed metallic bezel ring seated cleanly into the pale gray forehead (no heavy dark O-ring)
    bezel = [
        (0.106, -0.020), (0.122, -0.020), (0.122, 0.006), (0.115, 0.015),
        (0.104, 0.016), (0.098, 0.008), (0.098, -0.020),
    ]
    p.revolve(bezel, (0, 0, 0), STEEL, segments=28, axis=Y, closed_profile=True)
    # Deep recessed golden bronze parabolic reflector cone, clearly visible around the glowing bulb (photo 42)
    reflector = [
        (0.098, 0.002), (0.092, -0.016), (0.074, -0.040), (0.048, -0.056),
        (0.024, -0.062), (0.028, -0.068), (0.106, -0.054), (0.106, -0.012),
    ]
    p.revolve(reflector, (0, 0, 0), BRONZE, segments=24, axis=Y, closed_profile=True)
    # Bright warm incandescent bulb + inner socket glow inside the parabolic dish
    bulb = [(0.020, -0.064), (0.042, -0.050), (0.048, -0.032), (0.040, -0.016), (0.020, -0.008)]
    p.revolve(bulb, (0, 0, 0), HEADLAMP, segments=20, axis=Y)
    # Clear convex outer protective glass lens
    cover = [(0.099, 0.006), (0.099, 0.010), (0.070, 0.014), (0.030, 0.016)]
    p.revolve(cover, (0, 0, 0), GLASS, segments=24, axis=Y)
    return p.finish()


def _add_bogie(p, cy):
    """One twin-axle bogie centered at Y = cy, with flanged wheels sitting on Z = RAIL_TOP (-0.89)."""
    wheel_z = -0.50
    tread_r = wheel_z - RAIL_TOP  # 0.39 m so tread sits exactly on Z = -0.89 m
    flange_r = tread_r + 0.022
    half_gauge = TRACK_GAUGE / 2.0  # 0.7175 m

    for wy in (cy - 1.05, cy + 1.05):
        # Steel axle spanning between both axleboxes
        p.revolve([(0.060, -0.98), (0.060, 0.98)], (0.0, wy, wheel_z), STEEL, segments=10, axis=X)
        # Left and right flanged steel wheels
        for side in (-1, 1):
            wx = side * half_gauge
            # Profile along X from inner flange face outward toward the side frame
            inner = -side
            prof = [
                (0.115, wx + inner * 0.070),
                (flange_r, wx + inner * 0.068),
                (flange_r, wx + inner * 0.044),
                (tread_r, wx + inner * 0.040),
                (tread_r, wx - inner * 0.058),
                (0.325, wx - inner * 0.058),
                (0.325, wx - inner * 0.032),
                (0.130, wx - inner * 0.032),
                (0.130, wx - inner * 0.068),
            ]
            p.revolve(prof, (0.0, wy, wheel_z), STEEL, segments=18, axis=X)
            # Brake shoe blocks hugging each wheel tread
            for by in (-0.42, 0.42):
                p.box((wx - 0.045, wy + by - 0.035, -0.58), (wx + 0.045, wy + by + 0.035, -0.41), IRON, bevel=0.004)

    # Bogie side frames, pedestal axleboxes, coil spring packs and end transoms (photo 27)
    for side in (-1, 1):
        x0, x1 = sorted((side * 0.92, side * 1.05))
        p.box((x0, cy - 1.46, -0.34), (x1, cy + 1.46, -0.23), IRON, bevel=0.004)
        p.box((side * 0.94, cy - 1.32, -0.60), (side * 1.03, cy + 1.32, -0.54), IRON, bevel=0.003)
        for wy in (cy - 1.05, cy + 1.05):
            p.box((side * 0.93, wy - 0.17, -0.58), (side * 1.06, wy + 0.17, -0.28), IRON, bevel=0.004)
            p.box((side * 1.03, wy - 0.12, -0.574), (side * 1.15, wy + 0.12, -0.404), IRON, bevel=0.005)
            p.revolve([(0.055, side * 1.13), (0.055, side * 1.165)], (0.0, wy, wheel_z), STEEL, segments=10, axis=X)
        for sy in (cy - 0.14, cy + 0.14):
            p.revolve([(0.082, -0.55), (0.082, -0.33)], (side * 0.985, sy, 0.0), IRON, segments=10, axis=Z)

    p.box((-1.02, cy - 0.22, -0.38), (1.02, cy + 0.22, -0.214), IRON, bevel=0.004)
    for ey in (cy - 1.44, cy + 1.44):
        p.box((-0.98, ey - 0.06, -0.44), (0.98, ey + 0.06, -0.31), IRON, bevel=0.004)


def _add_end_bumper_and_coupler(p, sign):
    """End buffer beam, curved steel bumper apron, mechanical coupler and brake hoses (photos 26, 27 & 42)."""
    end_y = 7.90
    def sy(y):
        return sign * y

    # Heavy end sill / buffer beam with central coupler notch (staggered by 2 mm to prevent coplanar faces)
    p.box((-1.27, sy(7.72), -0.28), (1.27, sy(7.93), -0.15), IRON, bevel=0.004)
    for side in (-1, 1):
        p.box((side * 0.36, sy(7.74), -0.46), (side * 1.266, sy(7.926), -0.276), IRON, bevel=0.004)
        # Lower dark corner skirt plates below the blue car corners (photos 26 & 42)
        p.box((side * 0.68, sy(7.82), -0.64), (side * 1.260, sy(7.936), -0.456), IRON, bevel=0.004)
    p.box((-0.38, sy(7.55), -0.50), (0.38, sy(7.76), -0.26), IRON, bevel=0.003)

    # Curved steel anticlimber bumper apron jutting forward below the coupler (photos 27 & 42)
    steps = 8
    outer_arc = [
        (x, sy(8.14 - 0.19 * (x / 0.72) ** 2))
        for x in (-0.72 + 1.44 * i / steps for i in range(steps + 1))
    ]
    inner_arc = [
        (x, sy(8.065 - 0.19 * (x / 0.72) ** 2))
        for x in (0.72 - 1.44 * i / steps for i in range(steps + 1))
    ]
    apron = outer_arc + inner_arc if sign > 0 else list(reversed(outer_arc + inner_arc))
    p.prism(apron, -0.71, -0.56, Z, IRON, bevel=0.004)
    for side in (-1, 1):
        p.box((side * 0.45, sy(7.62), -0.68), (side * 0.55, sy(8.00), -0.44), IRON, bevel=0.003)

    # Central mechanical coupler head, locking jaw and drawbar
    p.box((-0.075, sy(7.56), -0.50), (0.075, sy(7.98), -0.38), IRON, bevel=0.004)
    p.box((-0.155, sy(7.96), -0.55), (0.155, sy(8.16), -0.36), IRON, bevel=0.006)
    p.box((0.02, sy(8.08), -0.53), (0.17, sy(8.19), -0.38), STEEL, bevel=0.004)
    p.revolve([(0.022, -0.37), (0.022, -0.30)], (0.0, sy(8.07), 0.0), STEEL, segments=8, axis=Z)

    # Twin looped rubber air-brake hoses with weathered iron angle cocks and steel gladhands
    for side in (-1, 1):
        p.revolve([(0.028, sy(7.90)), (0.028, sy(7.97))], (side * 0.29, 0.0, -0.32), IRON, segments=10, axis=Y)
        hose = [
            (side * 0.29, sy(7.95), -0.32),
            (side * 0.36, sy(8.03), -0.44),
            (side * 0.35, sy(8.05), -0.57),
            (side * 0.25, sy(8.00), -0.60),
            (side * 0.19, sy(7.95), -0.52),
        ]
        p.tube(hose, 0.018, RUBBER, segments=8)
        p.revolve([(0.024, sy(7.92)), (0.024, sy(7.98))], (side * 0.19, 0.0, -0.52), STEEL, segments=10, axis=Y)


def build_underframe():
    """Full-length chassis, twin bogies, wheels on Z = -0.89 m, equipment boxes and end couplers."""
    p = Piece("Car_Underframe", DETAIL)
    half_len = 7.88

    # Longitudinal steel solebars, lower flange strips and solid underfloor belly pan
    for side in (-1, 1):
        p.box((side * 1.14, -half_len, -0.32), (side * 1.26, half_len, -0.15), IRON, bevel=0.004)
        p.box((side * 1.10, -half_len + 0.004, -0.36), (side * 1.254, half_len - 0.004, -0.314), IRON, bevel=0.003)
    p.box((-1.156, -7.80, -0.22), (1.156, 7.80, -0.13), IRON, bevel=0)
    for y in (-6.8, -3.5, -1.2, 1.2, 3.5, 6.8):
        p.box((-1.150, y - 0.07, -0.35), (1.150, y + 0.07, -0.20), IRON, bevel=0.003)

    # Under-car traction resistor boxes, air reservoirs and auxiliary cabinets between bogies (photo 27)
    for side in (-1, 1):
        x0, x1 = sorted((side * 0.46, side * 1.13))
        p.box((x0, -2.85, -0.60), (x1, -0.85, -0.214), IRON, bevel=0.005)
        if DETAIL:
            for z in (-0.54, -0.45, -0.36, -0.27):
                p.box((side * 1.11, -2.75, z - 0.015), (side * 1.16, -0.95, z + 0.015), IRON, bevel=0.002)
        # Horizontal compressed-air reservoir tank + mounting bands
        p.revolve([(0.172, 0.18), (0.172, 1.72)], (side * 0.74, 0.0, -0.43), STEEL, segments=14, axis=Y)
        for by in (0.48, 1.42):
            p.revolve([(0.182, by - 0.03), (0.182, by + 0.03)], (side * 0.74, 0.0, -0.43), IRON, segments=14, axis=Y)
    p.box((-1.10, 1.95, -0.58), (1.10, 3.05, -0.214), IRON, bevel=0.005)
    p.box((-0.52, -0.65, -0.56), (0.52, 0.05, -0.214), IRON, bevel=0.004)

    # Twin bogies and front/rear bumpers & couplers
    for cy in (-5.15, 5.15):
        _add_bogie(p, cy)
    for sign in (-1, 1):
        _add_end_bumper_and_coupler(p, sign)

    return p.finish()


def join(target, other):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in (target, other):
        obj.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.join()
    return target


def unwrap_second_uv(obj):
    """UVMap repeats the textures. This second map has no overlaps, for baked light and dirt."""
    obj.data.uv_layers.new(name="UVLight")
    obj.data.uv_layers.active = obj.data.uv_layers["UVLight"]
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.001)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.data.uv_layers.active = obj.data.uv_layers["UVMap"]
    obj.data.uv_layers["UVMap"].active_render = True


def export(name, objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT, name + ".fbx"), use_selection=True, object_types={"MESH"},
        apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=True,
        mesh_smooth_type="FACE", use_mesh_modifiers=True, use_triangles=True, use_tspace=False,
        add_leaf_bones=False, bake_anim=False)
    return sum(len(f.vertices) - 2 for o in objects for f in o.data.polygons)


def main():
    bpy.context.scene.unit_settings.system = "METRIC"
    pieces = {
        "Car_Module": [build_module()],
        "Car_End": [build_end()],
        "Car_Seat": [build_seat()],
        "Car_Lamp": [build_lamp()],
        "Car_Handle": [build_handle()],
        "Car_Pole": [build_pole()],
        "Car_Door": build_door(),
        "Car_Advert": [build_advert()],
        "Car_Headlamp": [build_headlamp()],
        "Car_Underframe": [build_underframe()],
    }
    for objects in pieces.values():
        for obj in objects:
            unwrap_second_uv(obj)
    triangles = {name: export(name, objects) for name, objects in pieces.items()}
    # Spread the pieces in the working file, so that they do not overlap.
    for i, objects in enumerate(pieces.values()):
        for obj in objects:
            obj.location.x += i * 3.0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "train_car.blend"))
    print("@@JSON@@" + json.dumps({"ok": True, "triangles": triangles}))


main()
