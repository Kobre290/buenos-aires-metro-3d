"""Controles previos a exportar. Cada regla evita una falla silenciosa en Open Rails."""
import os
import re

import bpy

NODOS = re.compile(
    r"BOGIE[12]|WHEELS[12][123]|DOOR_[A-F]\w*|PANTOGRAPH(BOTTOM|MIDDLE|TOP)[1-4][AB]?|WIPER\w*|MIRROR\w*"
    r"|(LEFT|RIGHT)WINDOW(FRONT|REAR)\w*|ORTS(BELL|ITEM[12](CONTINUOUS|TWOSTATE)|BRAKECYLINDER|HANDBRAKE|BRAKERIGGING)\w*")
RESERVADO = re.compile(r"BOGIE|WHEELS|DOOR|PANTO|WIPER|MIRROR|LEFTWINDOW|RIGHTWINDOW|ORTS|SNAP", re.I)


def triangulos(coleccion):
    total = 0
    deps = bpy.context.evaluated_depsgraph_get()
    for o in coleccion.all_objects:
        if o.type == "MESH":
            m = o.evaluated_get(deps).to_mesh()
            m.calc_loop_triangles()
            total += len(m.loop_triangles)
            o.evaluated_get(deps).to_mesh_clear()
    return total


def revisar(ficha):
    errores, avisos = [], []
    bpy.context.view_layer.update()
    principal = bpy.context.scene.collection.children.get("MAIN")
    if principal is None:
        return ["Falta la colección MAIN"], []
    lods = sorted((c for c in principal.children if re.fullmatch(r"MAIN_\d+", c.name)),
                  key=lambda c: int(c.name[5:]))
    if not lods:
        return ["MAIN no tiene colecciones LOD (MAIN_0060, ...)"], []
    objetos = {o for lod in lods for o in lod.all_objects}

    for o in objetos:
        es_nodo = bool(NODOS.fullmatch(o.name))
        if RESERVADO.match(o.name) and not es_nodo:
            errores.append(f"{o.name}: usa un prefijo reservado pero no es un nombre que Open Rails reconozca")
        if es_nodo and any(abs(e - 1) > 1e-5 for e in o.matrix_world.to_scale()):
            errores.append(f"{o.name}: tiene escala sin aplicar")
        if o.name.startswith("WHEELS"):
            if not (o.parent and o.parent.name == f"BOGIE{o.name[6]}"):
                errores.append(f"{o.name}: tiene que colgar de BOGIE{o.name[6]}")
            if abs(o.matrix_world.translation.z - ficha["radio_rueda_m"]) > 0.005:
                errores.append(f"{o.name}: el origen no está a la altura del radio de rueda")
        accion = o.animation_data.action if o.animation_data else None
        if accion:
            if o.parent and not NODOS.fullmatch(o.parent.name):
                errores.append(f"{o.name}: animado y colgado de un nodo que el exportador elimina")
            if int(accion.frame_range[0]) != 0:
                errores.append(f"{o.name}: la animación tiene que empezar en el fotograma 0")
        elif o.name.startswith(("DOOR", "PANTOGRAPH")) and not o.parent:
            errores.append(f"{o.name}: no tiene animación")
        if o.name.startswith("DOOR"):
            derecha = o.name[5] in "ABC"
            if (o.matrix_world.translation.x > 0) != derecha:
                errores.append(f"{o.name}: A-C van a la derecha (+X) y D-F a la izquierda (-X)")
        if o.type == "MESH":
            if not o.data.uv_layers:
                errores.append(f"{o.name}: no tiene UV")
            for ranura in o.material_slots:
                ruta = ranura.material.msts.BaseColorFilepath if ranura.material else ""
                if not ruta or not os.path.exists(bpy.path.abspath(ruta)):
                    errores.append(f"{o.name}: material sin textura existente")

    nombres = {o.name for o in objetos}
    for n in ("BOGIE1", "BOGIE2"):
        if n not in nombres:
            errores.append(f"Falta {n}")
    if {"BOGIE1", "BOGIE2"} <= nombres:
        y1, y2 = (bpy.data.objects[n].matrix_world.translation.y for n in ("BOGIE1", "BOGIE2"))
        if y1 <= y2:
            errores.append("BOGIE1 tiene que ser el delantero (+Y)")
        if abs(y1 - y2 - ficha["entre_bogies_m"]) > 0.01:
            errores.append(f"Entre bogies hay {y1 - y2:.3f} m y la ficha dice {ficha['entre_bogies_m']}")

    for lod, tope in zip(lods, ficha["presupuesto_triangulos"]):
        n = triangulos(lod)
        if n > tope:
            avisos.append(f"{lod.name}: {n} triángulos, el presupuesto es {tope}")
    return errores, avisos
