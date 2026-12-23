"""Paints the tiling textures of the train car. No photos are used.

Run from the repository root:
    python .claude/skills/blender-core/scripts/run_in_blender.py --empty Art/Blender/build_textures.py

Every set has a base color, a normal map (OpenGL) and a mask with metallic in red and
smoothness in alpha, as URP Lit expects. Wood grain runs along U.
"""
import json
import os

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "Estampitas", "Assets", "Art", "TrainCar", "Textures")


class Noise:
    """Smooth random fields that repeat without a seam, because they are filtered in frequency."""

    def __init__(self, size, seed):
        self.size = size
        self.random = np.random.default_rng(seed)
        self.fu = np.fft.rfftfreq(size)[None, :] * size
        self.fv = np.fft.fftfreq(size)[:, None] * size

    def field(self, cycles_u, cycles_v):
        """Features repeat about this many times across the tile. Mean 0, deviation 1."""
        white = np.fft.rfft2(self.random.standard_normal((self.size, self.size)))
        shape = np.exp(-((self.fu / cycles_u) ** 2 + (self.fv / cycles_v) ** 2))
        out = np.fft.irfft2(white * shape, s=(self.size, self.size))
        return ((out - out.mean()) / out.std()).astype(np.float32)

    def cloud(self, cycles, octaves=5):
        """Cloudy pattern with detail at several sizes."""
        total = sum(self.field(cycles * 2 ** i, cycles * 2 ** i) * 0.55 ** i for i in range(octaves))
        return total / total.std()


def step(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t[..., None] if np.ndim(a) and np.shape(a)[-1] == 3 else a + (b - a) * t


def color(hex_code):
    return np.array([int(hex_code[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def scratches(size, seed, count, length):
    """Thin straight lines in random directions, wrapped around the tile."""
    random = np.random.default_rng(seed)
    out = np.zeros((size, size), np.float32)
    for _ in range(count):
        steps = int(length * size * random.uniform(0.2, 1))
        angle = random.uniform(0, np.pi)
        bend = random.uniform(-0.4, 0.4) / max(steps, 1)
        t = np.arange(steps)
        angles = angle + bend * t
        u = (random.uniform(0, size) + np.cumsum(np.cos(angles))).astype(int) % size
        v = (random.uniform(0, size) + np.cumsum(np.sin(angles))).astype(int) % size
        out[v, u] = np.maximum(out[v, u], random.uniform(0.2, 1) * np.sin(np.pi * t / max(steps, 1)))
    return out


def wood(size=4096):
    n = Noise(size, 11)
    v = np.linspace(0, 1, size, endpoint=False, dtype=np.float32)[:, None]
    bend = 0.9 * n.field(2, 5) + 0.35 * n.field(5, 14)
    rings = 0.5 + 0.5 * np.sin(2 * np.pi * (34 * v + bend))
    rings = rings ** 1.6 * (0.65 + 0.35 * step(-1, 1, n.field(3, 8)))
    fibre = n.field(14, 900)
    fine = n.field(50, 1800)
    pores = step(1.5, 2.6, n.field(45, 1100)) * (0.35 + 0.65 * rings)
    tone = n.field(3, 10)
    shade = np.clip(0.50 + 0.20 * (rings - 0.4) + 0.075 * fibre + 0.035 * fine + 0.08 * tone, 0, 1)
    base = mix(color("5a2a12"), color("b8703a"), shade)
    base = base * (1 - 0.55 * pores)[..., None]
    # Old varnish: darker stains, and matte patches where hands and coats rubbed
    stain = step(-0.6, 3.2, n.cloud(4))
    base = base * (1 - 0.28 * stain)[..., None]
    rub = step(0.5, 2.0, n.cloud(5))
    marks = scratches(size, 5, 170, 0.12)
    base = mix(base, base * 1.25 + 0.03, marks * 0.6)
    smooth = 0.80 - 0.22 * rub - 0.25 * pores - 0.18 * marks + 0.02 * fibre
    height = -1.0 * pores + 0.12 * fibre + 0.25 * rings - 0.9 * marks
    save("Wood", base, height * 0.9, np.zeros_like(rub), smooth)


def paint(size=2048):
    """Light gray, so that each material tints it. Old oil paint over wood and metal."""
    n = Noise(size, 23)
    brush = n.field(10, 260)
    grime = step(-0.8, 3.2, n.cloud(3))
    speck = step(2.6, 3.2, n.cloud(40, 3))
    marks = scratches(size, 9, 90, 0.10)
    value = 0.90 - 0.22 * grime - 0.05 * step(0, 2, n.cloud(9)) + 0.004 * brush
    base = np.repeat(value[..., None], 3, 2) * mix(np.ones(3, np.float32), color("d8c39a"), grime * 0.8)
    base = mix(base, color("4a3526"), speck * 0.8)
    base = base * (1 - 0.22 * marks)[..., None]
    smooth = 0.58 - 0.22 * grime - 0.3 * speck - 0.15 * marks
    height = 0.10 * brush + 0.5 * n.cloud(14, 3) - 3.0 * speck - 0.8 * marks
    save("Paint", base, height * 0.5, np.zeros_like(grime), smooth)


def floor(size=2048):
    """Red linoleum: fine speckle, dark dirt and the polish of many shoes."""
    n = Noise(size, 37)
    speckle = n.field(420, 420)
    patches = n.cloud(4)
    dirt = step(-1.0, 3.0, n.cloud(3))
    black = step(2.5, 3.4, n.cloud(30, 4))
    marks = scratches(size, 3, 260, 0.09)
    base = mix(color("7a3426"), color("a2523d"), np.clip(0.5 + 0.2 * patches + 0.10 * speckle, 0, 1))
    base = base * (1 - 0.50 * dirt)[..., None]
    base = mix(base, color("1d1512"), black * 0.7)
    base = mix(base, color("b98a75"), marks * 0.30)
    smooth = 0.50 - 0.22 * dirt + 0.06 * patches - 0.15 * black - 0.12 * marks
    height = 0.22 * speckle + 0.5 * n.cloud(8, 3) - 0.7 * marks
    save("Floor", base, height * 0.5, np.zeros_like(dirt), smooth)


def metal(size=2048):
    """Light gray, tinted by each material. Tarnish is less metallic and rough."""
    n = Noise(size, 41)
    tarnish = step(-0.6, 3.0, n.cloud(6))
    marks = scratches(size, 8, 420, 0.07)
    value = 0.88 - 0.45 * tarnish + 0.08 * marks + 0.02 * n.field(300, 300)
    base = np.repeat(value[..., None], 3, 2)
    smooth = 0.74 - 0.38 * tarnish - 0.22 * marks
    height = 0.10 * n.field(200, 200) - 0.6 * marks - 0.5 * tarnish
    save("Metal", base, height * 0.4, 1 - 0.55 * tarnish, smooth)


def glass(size=2048):
    """Alpha is the dirt that can be seen on the glass."""
    n = Noise(size, 53)
    haze = step(-1.0, 3.5, n.cloud(3))
    streaks = step(0.6, 2.6, n.field(60, 3))
    marks = scratches(size, 12, 520, 0.16)
    base = np.repeat((0.62 + 0.1 * haze)[..., None], 3, 2)
    alpha = np.clip(0.05 + 0.10 * haze + 0.08 * streaks + 0.30 * marks, 0, 1)
    smooth = 0.96 - 0.22 * haze - 0.25 * marks
    save("Glass", base, -0.5 * marks, np.zeros_like(haze), smooth, alpha)


def save(name, base, height, metallic, smooth, alpha=None):
    # Central differences that wrap around, so the normals tile as well
    du = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5
    dv = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5
    normal = np.stack([-du, -dv, np.ones_like(du)], 2)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    empty = np.zeros_like(smooth)
    write(f"{name}_BaseColor", base, alpha)
    write(f"{name}_Normal", normal * 0.5 + 0.5)
    write(f"{name}_Mask", np.stack([metallic, empty, empty], 2), smooth)


def write(name, rgb, alpha=None):
    height, width = rgb.shape[:2]
    pixels = np.ones((height, width, 4), np.float32)
    pixels[..., :3] = np.clip(rgb, 0, 1)
    if alpha is not None:
        pixels[..., 3] = np.clip(alpha, 0, 1)
    image = bpy.data.images.new(name, width, height, alpha=True)
    image.alpha_mode = "CHANNEL_PACKED"
    image.pixels.foreach_set(pixels.ravel())
    image.filepath_raw = os.path.join(OUT, name + ".png")
    image.file_format = "PNG"
    image.save()
    bpy.data.images.remove(image)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for make in (wood, paint, floor, metal, glass):
        make()
    print("@@JSON@@" + json.dumps({"ok": True, "files": sorted(os.listdir(OUT))}))
