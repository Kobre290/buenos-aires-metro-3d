"""Texturas de la vía. El perfil que las usa está en ruta/perfil_via.py."""
import os

import numpy as np

from ruta.perfil_via import ANCHO, LARGO

from . import texturas, unity


def texturas_de_via(carpeta, destino):
    f = os.path.join(unity.FUENTES, "texturas")
    balasto = texturas.leer(os.path.join(f, "PlazaDeMayo_Ballast.png"))[::2, ::2, :3] / 255.0
    madera = texturas.leer(os.path.join(f, "PlazaDeMayo_BenchWood.png"))[..., :3] / 255.0
    n = 512
    img = balasto[:n, :n].copy()
    y = (np.arange(n) + 0.5) / n * LARGO
    x = (np.arange(n) + 0.5) / n * ANCHO - ANCHO / 2
    for k in range(3):
        fila = np.abs(y - (k + 0.5) * 0.75) < 0.12
        col = np.abs(x) < 1.18
        parte = madera[:n, :n].mean(2, keepdims=True) * np.array([0.50, 0.42, 0.36])
        zona = np.outer(fila, col)
        img[zona] = parte[zona] * 0.85
        for borde in (0.12, 0.135):
            sombra = np.outer(np.abs(np.abs(y - (k + 0.5) * 0.75) - borde) < 0.008, col)
            img[sombra] *= 0.5
    img = img * 0.75
    riel = np.zeros((16, 64, 3))  # u: 0-0.5 cabeza pulida, 0.5-1 alma oxidada
    riel[:, :32] = (0.62, 0.62, 0.60)
    riel[:, 32:] = (0.20, 0.15, 0.12)
    cable = np.full((16, 16, 3), (0.16, 0.12, 0.09))
    pngs = set()
    for nombre, rgb in (("sba_via", img), ("sba_riel", riel), ("overheadwire", cable)):
        ruta = os.path.join(carpeta, nombre + ".png")
        a = np.ones(rgb.shape[:2] + (1,))
        texturas.guardar_png(ruta, (np.clip(np.concatenate([rgb, a], 2), 0, 1) * 255).astype(np.uint8))
        pngs.add(ruta)
    # Disco blanco de las luces de señal: el simulador le da el color.
    r = np.hypot(*np.meshgrid(np.arange(64) - 31.5, np.arange(64) - 31.5)) / 32
    luz = np.ones((64, 64, 4))
    luz[..., 3] = np.clip((0.95 - r) / 0.15, 0, 1)
    ruta = os.path.join(carpeta, "sba_luz.png")
    texturas.guardar_png(ruta, (luz * 255).astype(np.uint8))
    pngs.add(ruta)
    os.makedirs(os.path.join(destino, "TEXTURES"), exist_ok=True)
    # Open Rails pregunta por el .ace de la catenaria, pero al cargar usa el .dds del mismo nombre.
    for nombre in ("overheadwire", "sba_luz"):
        open(os.path.join(destino, "TEXTURES", nombre + ".ace"), "wb").close()
    return pngs

