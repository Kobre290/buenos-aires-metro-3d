"""Hornea materiales de nodos a imágenes que se repiten sin costura. Se ejecuta dentro de Blender.

Cada material de la escena que empieza con "T_" tiene que terminar en un nodo de emisión con el color, escrito tal como se ve (sRGB): se hornea ese
color, sin luces, en un plano con UV de 0 a 1. Propiedades opcionales del material: "ancho" y "alto" en píxeles y "repite"
("xy", "x" o "y"). Uso, con el .blend de texturas abierto:
    exec(open(r".../herramientas/blender/sba/hornear.py", encoding="utf-8").read()); hornear(carpeta, lado=1024)
"""
import os

import bpy
import numpy as np


def _sin_costura(img, borde=0.18, ejes="xy"):
    """Funde cada borde con el opuesto para que la imagen se repita sin que se note el corte. ejes: en qué sentidos se repite."""
    h, w = img.shape[:2]
    for eje, n in ((0, h), (1, w)):
        if "yx"[eje] not in ejes:
            continue
        k = int(n * borde)
        t = np.linspace(0, 1, k, dtype=np.float32)
        t = t.reshape((-1, 1, 1) if eje == 0 else (1, -1, 1))
        a = np.take(img, range(0, k), eje)
        b = np.take(img, range(n - k, n), eje)
        mezcla = b * (1 - t) + a * t      # el final pasa suave al comienzo
        img = np.concatenate([np.take(img, range(k, n - k), eje), mezcla], eje)
    return img


def hornear(carpeta, lado=1024, solo=None):
    escena = bpy.context.scene
    escena.render.engine = "CYCLES"
    escena.cycles.samples = 1
    plano = bpy.data.objects.get("Muestra")
    hechas = []
    for m in bpy.data.materials:
        if not m.name.startswith("T_") or (solo and m.name not in solo):
            continue
        plano.data.materials.clear()
        plano.data.materials.append(m)
        ancho, alto = m.get("ancho", lado), m.get("alto", lado)   # propiedades del material, si las tiene
        img = bpy.data.images.new(m.name, ancho, alto, float_buffer=True)
        nt = m.node_tree
        nodo = nt.nodes.new("ShaderNodeTexImage")
        nodo.image = img
        nt.nodes.active = nodo
        bpy.ops.object.select_all(action="DESELECT")
        plano.select_set(True)
        bpy.context.view_layer.objects.active = plano
        bpy.ops.object.bake(type="EMIT", margin=0)
        nt.nodes.remove(nodo)
        px = np.array(img.pixels[:], np.float32).reshape(alto, ancho, 4)[..., :3]
        px = _sin_costura(px, ejes=m.get("repite", "xy"))
        srgb = np.clip(px, 0, 1)   # los colores de los nodos ya están escritos como se ven (sRGB)
        h, w = srgb.shape[:2]
        salida = bpy.data.images.new(m.name + "_png", w, h)
        salida.pixels[:] = np.concatenate([srgb, np.ones((h, w, 1), np.float32)], 2).ravel()
        ruta = os.path.join(carpeta, m.name[2:].lower() + ".png")
        salida.filepath_raw, salida.file_format = ruta, "PNG"
        salida.save()
        bpy.data.images.remove(img)
        bpy.data.images.remove(salida)
        hechas.append(ruta)
    return hechas
