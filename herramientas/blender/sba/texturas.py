"""Convierte PNG a DDS (DXT1 sin alfa, DXT5 con alfa) con mipmaps, usando numpy.

Open Rails lee DXT1, DXT3 y DXT5. Compresor simple (extremos por bloque):
alcanza para pintura y metal; para degradados finos conviene uno dedicado.
"""
import struct

import bpy
import numpy as np


def leer(ruta):
    """Devuelve RGBA uint8 con la fila 0 arriba."""
    imagen = bpy.data.images.load(ruta, check_existing=False)
    imagen.colorspace_settings.name = "Non-Color"  # conserva los valores del archivo
    imagen.alpha_mode = "CHANNEL_PACKED"
    ancho, alto = imagen.size
    datos = np.empty(ancho * alto * 4, np.float32)
    imagen.pixels.foreach_get(datos)
    bpy.data.images.remove(imagen)
    return (datos.reshape(alto, ancho, 4)[::-1] * 255 + 0.5).astype(np.uint8)


def guardar_png(ruta, rgba):
    alto, ancho = rgba.shape[:2]
    imagen = bpy.data.images.new("tmp", ancho, alto, alpha=True)
    imagen.colorspace_settings.name = "Non-Color"
    imagen.alpha_mode = "CHANNEL_PACKED"
    imagen.pixels.foreach_set((rgba[::-1] / 255).astype(np.float32).ravel())
    imagen.filepath_raw = ruta
    imagen.file_format = "PNG"
    imagen.save()
    bpy.data.images.remove(imagen)


def _bloques(img):
    alto, ancho = img.shape[:2]
    img = np.pad(img, ((0, -alto % 4), (0, -ancho % 4), (0, 0)), "edge")
    alto, ancho = img.shape[:2]
    return img.reshape(alto // 4, 4, ancho // 4, 4, 4).swapaxes(1, 2).reshape(-1, 16, 4).astype(np.int32)


def _color(b):
    rgb = b[..., :3]
    # Eje principal aproximado: orienta cada canal según su relación con el dominante.
    centro = rgb - rgb.mean(1, keepdims=True)
    dom = np.argmax(np.ptp(rgb, axis=1), axis=1)
    ref = np.take_along_axis(centro, dom[:, None, None], 2)
    signo = np.where((centro * ref).sum(1) < 0, -1, 1)
    proy = (centro * signo[:, None, :]).sum(2)
    fila = np.arange(len(rgb))
    c0, c1 = rgb[fila, proy.argmax(1)], rgb[fila, proy.argmin(1)]

    def a565(c):
        r, g, a = (c[:, 0] * 31 + 127) // 255, (c[:, 1] * 63 + 127) // 255, (c[:, 2] * 31 + 127) // 255
        return (r << 11 | g << 5 | a).astype(np.int64)

    def de565(v):
        r, g, a = v >> 11, v >> 5 & 63, v & 31
        return np.stack([r << 3 | r >> 2, g << 2 | g >> 4, a << 3 | a >> 2], 1)

    p0, p1 = a565(c0), a565(c1)
    p0, p1 = np.maximum(p0, p1), np.minimum(p0, p1)  # p0 > p1: modo de 4 colores
    e0, e1 = de565(p0), de565(p1)
    paleta = np.stack([e0, e1, (2 * e0 + e1) // 3, (e0 + 2 * e1) // 3], 1)
    indices = ((rgb[:, :, None, :] - paleta[:, None]) ** 2).sum(3).argmin(2)
    indices[p0 == p1] = 0
    bits = (indices.astype(np.uint64) << (2 * np.arange(16, dtype=np.uint64))).sum(1)
    salida = np.empty(len(rgb), [("a", "<u2"), ("b", "<u2"), ("i", "<u4")])
    salida["a"], salida["b"], salida["i"] = p0, p1, bits
    return salida


def _alfa(b):
    a = b[..., 3]
    a0, a1 = a.max(1), a.min(1)
    pesos = np.array([[7, 0], [0, 7], [6, 1], [5, 2], [4, 3], [3, 4], [2, 5], [1, 6]])
    paleta = (a0[:, None] * pesos[:, 0] + a1[:, None] * pesos[:, 1]) // 7
    indices = np.abs(a[:, :, None] - paleta[:, None]).argmin(2)
    indices[a0 == a1] = 0
    bits = (indices.astype(np.uint64) << (3 * np.arange(16, dtype=np.uint64))).sum(1)
    return a0 | a1 << 8 | 0, bits


def _comprimir(img, con_alfa):
    b = _bloques(img)
    color = _color(b)
    if not con_alfa:
        return color.tobytes()
    extremos, bits = _alfa(b)
    salida = np.empty(len(b), [("a", "<u8"), ("c", color.dtype)])
    salida["a"] = extremos.astype(np.uint64) | bits << np.uint64(16)
    salida["c"] = color
    return salida.tobytes()


def _mitad(img):
    alto, ancho = img.shape[:2]
    f = img.astype(np.float32)
    if alto > 1:
        f = (f[0::2] + f[1::2]) / 2
    if ancho > 1:
        f = (f[:, 0::2] + f[:, 1::2]) / 2
    return (f + 0.5).astype(np.uint8)


def png_a_dds(png, dds):
    img = leer(png)
    alto, ancho = img.shape[:2]
    for lado in (alto, ancho):
        if lado & lado - 1 or not 4 <= lado <= 4096:
            raise ValueError(f"{png}: {ancho}x{alto}; los lados deben ser potencia de 2, hasta 4096")
    con_alfa = bool((img[..., 3] < 255).any())
    niveles, actual = [], img
    while True:
        niveles.append(_comprimir(actual, con_alfa))
        if actual.shape[:2] == (1, 1):
            break
        actual = _mitad(actual)
    cabecera = struct.pack("<4s7I44x", b"DDS ", 124, 0xA1007, alto, ancho, len(niveles[0]), 0, len(niveles))
    cabecera += struct.pack("<2I4s5I", 32, 4, b"DXT5" if con_alfa else b"DXT1", 0, 0, 0, 0, 0)
    cabecera += struct.pack("<5I", 0x401008, 0, 0, 0, 0)
    with open(dds, "wb") as f:
        f.write(cabecera + b"".join(niveles))
    return "DXT5" if con_alfa else "DXT1"
