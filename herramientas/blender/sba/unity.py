"""Usa los generadores copiados de Unity (fuentes/unity) sin modificarlos: se cargan con reemplazos de texto."""
import json
import os
import sys
import types

import bpy
import numpy as np

from . import escena, texturas

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
FUENTES = os.path.join(RAIZ, "fuentes", "unity")

with open(os.path.join(FUENTES, "materiales.json"), encoding="utf-8") as _f:
    MATERIALES = json.load(_f)


def cargar(archivo, reemplazos=(), nombre=None):
    """Carga un generador como módulo. Cada reemplazo (viejo, nuevo) debe aparecer en el archivo."""
    if FUENTES not in sys.path:
        sys.path.insert(0, FUENTES)
    ruta = os.path.join(FUENTES, archivo)
    with open(ruta, encoding="utf-8") as f:
        codigo = f.read()
    for viejo, nuevo in reemplazos:
        if viejo not in codigo:
            raise ValueError(f"{archivo}: no aparece «{viejo}»")
        codigo = codigo.replace(viejo, nuevo)
    nombre = nombre or archivo[:-3]
    modulo = types.ModuleType(nombre)
    modulo.__file__ = ruta
    sys.modules[nombre] = modulo
    exec(compile(codigo, ruta, "exec"), modulo.__dict__)
    return modulo


def _a_lineal(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _a_srgb(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055)


def _potencia_de_2(img):
    """Estira cada lado hasta la potencia de 2 siguiente (interpolación lineal)."""
    for eje in (0, 1):
        n = img.shape[eje]
        m = 1 << (n - 1).bit_length()
        if m != n:
            p = np.clip((np.arange(m) + 0.5) * n / m - 0.5, 0, n - 1)
            i = np.minimum(p.astype(int), n - 2)
            t = (p - i).reshape((-1, 1, 1) if eje == 0 else (1, -1, 1)).astype(np.float32)
            img = np.take(img, i, eje) * (1 - t) + np.take(img, i + 1, eje) * t
    return img


class Materiales:
    """Materiales de Unity convertidos a una textura ya teñida e iluminada por cada nivel de luz.

    Bajo tierra el sol de Open Rails no sirve: la luz va pintada en la textura y el material se dibuja a pleno brillo.
    """

    def __init__(self, carpeta_png, prefijo, lado=512):
        self.carpeta, self.prefijo, self.lado, self.hechos, self.bases = carpeta_png, prefijo, lado, {}, {}
        os.makedirs(carpeta_png, exist_ok=True)

    def _base(self, nombre):
        if nombre not in self.bases:
            m = MATERIALES[nombre]
            tinte = _a_lineal(np.array(m["color"][:3], np.float32))
            if m["textura"]:
                img = texturas.leer(os.path.join(FUENTES, "texturas", m["textura"]))
                grande = "Sign" in nombre or "Poster" in nombre or "Notices" in nombre or "Advert" in nombre
                tope = m.get("tope") or (1024 if grande else self.lado)
                while max(img.shape[:2]) > tope:
                    a = img.astype(np.float32)
                    img = (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4
                rgb = _a_lineal(_potencia_de_2(img[..., :3].astype(np.float32) / 255))
            else:
                rgb = np.ones((16, 16, 3), np.float32)
            rgb = rgb * tinte
            if m["emision"] and max(m["emision"]) > 0:
                e = np.array(m["emision"], np.float32)
                rgb = np.clip(rgb * e / max(1.0, e.max() * 0.9) + e / e.max() * (0.35 if not m["textura"] else 0.0), 0, 1)
            self.bases[nombre] = _a_srgb(rgb)
        return self.bases[nombre]

    def emite(self, nombre):
        e = MATERIALES[nombre]["emision"]
        return bool(e and max(e) > 0)

    def __call__(self, nombre, nivel, alfa=None):
        if self.emite(nombre):
            nivel = 1.0
        clave = f"{self.prefijo}{nombre}_{round(nivel * 100):03d}".lower()
        if clave not in self.hechos:
            rgb = np.clip(self._base(nombre) * nivel, 0, 1)
            a = np.full(rgb.shape[:2] + (1,), 1.0 if alfa is None else alfa, np.float32)
            png = os.path.join(self.carpeta, clave + ".png")
            texturas.guardar_png(png, (np.concatenate([rgb, a], 2) * 255 + 0.5).astype(np.uint8))
            self.hechos[clave] = escena.material(clave, png, "OPAQUE" if alfa is None else "ALPHA_SORT", "FULLBRIGHT")
        return self.hechos[clave]

    def aplicar(self, objeto, luz, alfa=None):
        """Reemplaza los materiales por nombre de Unity. luz(centro, normal, material) -> nivel 0..1."""
        datos = objeto.data
        capa = datos.uv_layers["UVMap"].data
        originales = [m.name.split(".")[0] for m in datos.materials]
        nuevos, indice, asignar = [], {}, []
        for cara in datos.polygons:
            nombre = originales[cara.material_index]
            nivel = 1.0 if self.emite(nombre) else round(luz(cara.center, cara.normal, nombre) * 20) / 20
            mat = self(nombre, nivel, (alfa or {}).get(nombre))
            if mat.name not in indice:
                indice[mat.name] = len(nuevos)
                nuevos.append(mat)
            asignar.append(indice[mat.name])
            mu, mv = MATERIALES[nombre]["mosaico"]
            if (mu, mv) != (1.0, 1.0):
                for i in cara.loop_indices:
                    u, v = capa[i].uv
                    capa[i].uv = (u * mu, v * mv)
        datos.materials.clear()
        for m in nuevos:
            datos.materials.append(m)
        datos.polygons.foreach_set("material_index", asignar)
