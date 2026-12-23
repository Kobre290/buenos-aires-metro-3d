"""Renders rápidos de control: color de textura sin luces, como se ve el material FULLBRIGHT en Open Rails.

blender -b --factory-startup --python ver.py -- <salida> <archivo.blend> <LOD o ''> <fotograma> nombre:x,y,z:x,y,z:lente ...
"""
import os
import sys

import bpy
from mathutils import Vector

salida, blend, lod, cuadro, *tomas = sys.argv[sys.argv.index("--") + 1:]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sba import exportador  # noqa: E402

exportador.cargar()
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend))
escena = bpy.context.scene
escena.frame_set(int(cuadro))
for m in bpy.data.materials:
    if m.node_tree:
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                m.node_tree.nodes.active = n
for c in bpy.data.collections:
    if c.name.startswith("MAIN_") and lod:
        c.hide_render = c.name != lod
escena.render.engine = "BLENDER_WORKBENCH"
s = escena.display.shading
s.light, s.color_type, s.show_backface_culling = "FLAT", "TEXTURE", True
escena.view_settings.view_transform = "Standard"
escena.render.resolution_x, escena.render.resolution_y = 1100, 620
camara = bpy.data.objects.new("camara", bpy.data.cameras.new("camara"))
escena.collection.objects.link(camara)
escena.camera = camara
camara.data.clip_start = 0.02
for t in tomas:
    nombre, de, a, lente = t.split(":")
    de, a = (Vector(map(float, v.split(","))) for v in (de, a))
    camara.location, camara.data.lens = de, float(lente)
    camara.rotation_euler = (a - de).to_track_quat("-Z", "Y").to_euler()
    escena.render.filepath = os.path.join(os.path.abspath(salida), nombre + ".png")
    bpy.ops.render.render(write_still=True)
