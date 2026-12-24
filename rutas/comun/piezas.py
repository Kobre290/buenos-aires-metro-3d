"""Piezas modeladas a mano en un .blend, para repetirlas en las mallas de la ruta. Se ejecuta dentro de Blender.

Cada colección del .blend es una pieza. Su marco: x = 0 en la pared y positivo hacia la vía, y a lo largo de la vía y z sobre
el riel. Las UV salen por proyección de caja, en metros: así las texturas que se repiten miden lo mismo en todas las piezas.
"""
import math

import bmesh
import bpy

_cache = {}


def cargar(blend, coleccion):
    """[(puntos, uvs, material)] de la pieza, con los modificadores aplicados."""
    clave = (blend, coleccion)
    if clave in _cache:
        return _cache[clave]
    with bpy.data.libraries.load(blend) as (_, a):
        a.collections = [coleccion]
    col = a.collections[0]
    bpy.context.scene.collection.children.link(col)   # los modificadores se evalúan solo en la escena
    deps = bpy.context.evaluated_depsgraph_get()
    caras = []
    objetos = [o for o in col.objects]
    for o in objetos:
        if o.type != "MESH":
            continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(deps))
        me.transform(o.matrix_world)
        bm = bmesh.new()
        bm.from_mesh(me)
        nombres = [m.name.split(".")[0] for m in me.materials] or ["CAcero"]
        for c in bm.faces:
            n = c.normal
            eje = max(range(3), key=lambda k: abs(n[k]))
            a, b = [k for k in range(3) if k != eje]
            puntos = [tuple(l.vert.co) for l in c.loops]
            caras.append((puntos, [(p[a], p[b]) for p in puntos], nombres[min(c.material_index, len(nombres) - 1)]))
        bm.free()
        bpy.data.meshes.remove(me)
    for o in objetos:
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(col)
    _cache[clave] = caras
    return caras


def poner(malla, caras, base, rumbo, girar=False, largo=1.0, z=0.0):
    """Agrega la pieza a una Malla en base (x, y del mundo), con su eje y hacia rumbo.

    girar: media vuelta, para la pared de la derecha. largo: estira la pieza a lo largo de la vía. z: cuánto se la sube.
    """
    s, c = math.sin(rumbo), math.cos(rumbo)
    k = -1 if girar else 1
    alto = z
    for puntos, uvs, material in caras:
        mundo = [(base[0] + k * (x * c + y * largo * s), base[1] + k * (-x * s + y * largo * c), z + alto) for x, y, z in puntos]
        malla.cara(mundo, uvs, material)
