"""Materiales pintados por código: imágenes con la fila 0 abajo y textos."""
import os

import numpy as np

from . import texturas, unity


class Pintor:
    def __init__(self, carpeta, estacion):
        """estacion: módulo build_station ya cargado, por su letra."""
        self.carpeta, self.e = carpeta, estacion
        os.makedirs(carpeta, exist_ok=True)

    def _material(self, nombre, img=None, color=(1, 1, 1), emite=False, textura=None, tope=1024):
        if img is not None:
            textura = os.path.join(self.carpeta, nombre + ".png")
            a = np.ones(img.shape[:2] + (1,), np.float32)
            texturas.guardar_png(textura, (np.clip(np.concatenate([img, a], 2)[::-1], 0, 1) * 255 + 0.5).astype(np.uint8))
        unity.MATERIALES[nombre] = {"color": [*color, 1.0], "textura": textura, "mosaico": [1.0, 1.0],
                                    "emision": [1.0, 1.0, 1.0] if emite else None, "tope": tope}

    def _escribir(self, img, texto, cx, cy, alto, color, ancho_max=0.92, grosor=3):
        """Texto centrado. cx, cy y ancho_max en fracciones; alto de letra en fracción del alto."""
        h, w = img.shape[:2]
        fuente = self.e.blf.load(self.e.FONT)
        self.e.blf.size(fuente, 220)
        largo = self.e.blf.dimensions(fuente, texto)[0]
        th = alto * h
        tw = largo / 160 * th
        if tw > ancho_max * w:
            th, tw = th * ancho_max * w / tw, ancho_max * w
        acento = 1.27 if any(c in "ÁÉÍÓÚÑ" for c in texto) else 1.0
        tinta = self.e._lettering_inter(texto, int(tw), int(th * acento), bold=grosor)
        x0, y0 = int(cx * w - tw / 2), int(cy * h - th / 2)
        x0, y0 = max(x0, 0), max(y0, 0)
        parte = img[y0:y0 + tinta.shape[0], x0:x0 + tinta.shape[1]]
        t = tinta[:parte.shape[0], :parte.shape[1], None]
        parte[:] = parte * (1 - t) + np.array(color, np.float32) * t

    def _liso(self, w, h, color):
        return np.ones((h, w, 3), np.float32) * np.array(color, np.float32)
