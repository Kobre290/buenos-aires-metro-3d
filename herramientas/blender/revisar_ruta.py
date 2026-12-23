"""Control de una ruta ya construida: nada invade el paso del tren y no hay huecos por donde se vea el cielo.

blender -b --factory-startup --python revisar_ruta.py -- <carpeta de la ruta> <temporal de la construcción>
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

AQUI = os.path.dirname(os.path.abspath(__file__))
origen, temporal = sys.argv[sys.argv.index("--") + 1:]
sys.path[:0] = [AQUI, os.path.dirname(AQUI), origen, os.path.join(os.path.dirname(origen), "comun")]
import definicion as d  # noqa: E402
from ruta.red import Red  # noqa: E402
from ruta.trazado import Via  # noqa: E402

MEDIO_ANCHO, ALTO = 1.36, 3.75   # gálibo de control: el coche mide 2,6 m de ancho
PASO = 2.5


def cargar():
    verts, caras, dueno = [], [], []
    with open(os.path.join(temporal, "objetos.json"), encoding="utf-8") as f:
        objetos = json.load(f)
    for o in objetos:
        nombre = o["archivo"][:-2]
        if nombre.startswith("negro_"):   # la envolvente taparía los huecos que se buscan
            continue
        with bpy.data.libraries.load(os.path.join(temporal, nombre + ".blend")) as (de, a):
            a.objects = [n for n in de.objects if n.startswith("p")]
        for ob in a.objects:
            base = len(verts)
            m = ob.matrix_world
            verts += [m @ v.co + Vector((o["x"], o["y"], 0)) for v in ob.data.vertices]
            caras += [[base + i for i in p.vertices] for p in ob.data.polygons]
            dueno += [nombre] * len(ob.data.polygons)
    return BVHTree.FromPolygons(verts, caras), dueno


def mala(q, v):
    return q[0] is None or q[1].dot(v) > 0


def main():
    arbol, dueno = cargar()
    print("Caras:", len(dueno))
    vias = [Via(n, v) for n, v in d.vias()]
    red = Red(vias, d.enlaces({v.nombre: v for v in vias}))
    choques, huecos = {}, {}
    for via in red.vias.values():
        n = int(via.largo / PASO)
        for i in range(n):
            s = i * PASO + 0.6
            x, y, h = via.en(s)
            x2, y2, _ = via.en(min(s + PASO, via.largo - 0.6))
            c, k = math.cos(h), math.sin(h)
            # Paso del tren: rayos hacia adelante por el contorno del gálibo.
            for lado in (-MEDIO_ANCHO, 0, MEDIO_ANCHO):
                for z in (0.25, 1.05, 2.2, ALTO):
                    de = Vector((x + lado * c, y - lado * k, z))
                    r = Vector((x2 + lado * c, y2 - lado * k, z)) - de
                    if r.length < 0.1:
                        continue
                    q = arbol.ray_cast(de, r.normalized(), r.length)
                    if q[0]:
                        clave = (via.nombre, dueno[q[2]])
                        choques.setdefault(clave, []).append((round(s), lado, z))
            # Huecos: desde los ojos del conductor hacia todos lados; la primera cara tiene que verse de frente.
            if i % 2:
                continue
            ojo = Vector((x, y, 2.3))
            for a in range(0, 360, 10):
                for e in (-20, -6, 0, 7, 16, 32, 60):
                    v = Vector((math.sin(h + math.radians(a)) * math.cos(math.radians(e)),
                                math.cos(h + math.radians(a)) * math.cos(math.radians(e)), math.sin(math.radians(e))))
                    q = arbol.ray_cast(ojo, v)
                    if mala(q, v):  # se confirma con un rayo apenas corrido: el primero pudo caer justo en una arista
                        v = (v + Vector((0.004, 0.003, 0.005))).normalized()
                        q = arbol.ray_cast(ojo, v)
                    if mala(q, v):
                        clave = (via.nombre, dueno[q[2]] if q[0] else "cielo")
                        huecos.setdefault(clave, []).append((round(s), a, e))
    for titulo, r in (("INVADE EL PASO", choques), ("SE VE DE ATRÁS O CIELO", huecos)):
        for (via, forma), casos in sorted(r.items()):
            print(f"{titulo} {via} {forma}: {len(casos)} rayos, s {min(q[0] for q in casos)}-{max(q[0] for q in casos)}, en {sorted({q[0] // 10 * 10 for q in casos})[:20]}, p. ej. {casos[:3]}")
    # Las caras vistas de atrás son adornos de un solo lado; lo que no puede pasar es que se vea el cielo.
    cielo = any(forma == "cielo" for _, forma in huecos)
    print("REVISION", "CON FALLAS" if choques or cielo else "CORRECTA")


main()
