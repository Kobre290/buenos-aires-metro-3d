"""Lo que ve el maquinista en puntos de una ruta ya construida, sin abrir Open Rails (no dibuja las vías de la red).

blender -b --factory-startup --python ver_ruta.py -- <carpeta de la ruta> <temporal> <salida> nombre:VIA:progresiva:sentido[:giro[:distancia:elevación]] ...

sentido: 1 hacia el final de la vía, -1 hacia el comienzo. giro: grados a la derecha.
Con distancia y elevación (grados), la cámara gira alrededor de ese punto, como la cámara exterior del juego.
"""
import json
import math
import os
import sys

import bpy

AQUI = os.path.dirname(os.path.abspath(__file__))
origen, temporal, salida, *tomas = sys.argv[sys.argv.index("--") + 1:]
sys.path[:0] = [AQUI, os.path.dirname(AQUI), origen, os.path.join(os.path.dirname(origen), "comun")]
import definicion as d  # noqa: E402
from ruta.trazado import Via  # noqa: E402
from sba import exportador  # noqa: E402

exportador.cargar()
vias = {n: Via(n, v) for n, v in d.vias()}
puntos = []
for t in tomas:
    nombre, via, s, sentido, *giro = t.split(":")
    x, y, h = vias[via].en(float(s))
    lejos = [float(q) for q in giro[1:]] or [0.0, 0.0]
    puntos.append((nombre, x, y, h + (0 if int(sentido) > 0 else math.pi) + math.radians(float(giro[0]) if giro else 0), *lejos))
escena = bpy.context.scene
for o in list(escena.objects):
    bpy.data.objects.remove(o)
with open(os.path.join(temporal, "objetos.json"), encoding="utf-8") as f:
    objetos = json.load(f)
for o in objetos:
    if min(math.dist((o["x"], o["y"]), p[1:3]) for p in puntos) > 260:
        continue
    with bpy.data.libraries.load(os.path.join(temporal, o["archivo"][:-2] + ".blend")) as (de, a):
        a.objects = [n for n in de.objects if n.startswith("p")]
    for ob in a.objects:
        escena.collection.objects.link(ob)
        ob.location.x += o["x"]
        ob.location.y += o["y"]
for m in bpy.data.materials:
    if m.node_tree:
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                m.node_tree.nodes.active = n
escena.render.engine = "BLENDER_WORKBENCH"
s = escena.display.shading
s.light, s.color_type, s.show_backface_culling = "FLAT", "TEXTURE", True
escena.view_settings.view_transform = "Standard"
escena.render.resolution_x, escena.render.resolution_y = 1100, 620
camara = bpy.data.objects.new("camara", bpy.data.cameras.new("camara"))
escena.collection.objects.link(camara)
escena.camera = camara
camara.data.lens, camara.data.clip_start, camara.data.clip_end = 22, 0.05, 600
for nombre, x, y, h, lejos, e in puntos:
    e = math.radians(e)
    camara.location = (x - lejos * math.cos(e) * math.sin(h), y - lejos * math.cos(e) * math.cos(h), 2.4 + lejos * math.sin(e))
    camara.rotation_euler = (math.pi / 2 - e, 0, -h)
    escena.render.filepath = os.path.join(os.path.abspath(salida), nombre + ".png")
    bpy.ops.render.render(write_still=True)
