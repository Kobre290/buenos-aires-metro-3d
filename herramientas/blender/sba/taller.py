"""Ayudantes para modelar piezas a mano en Blender, con modificadores que se pueden seguir editando.

Se usa desde el Blender abierto (MCP) para armar los .blend de piezas de cada tren:
    exec(open(r"D:/Proyectos/todo-el-subte/herramientas/blender/sba/taller.py", encoding="utf-8").read())
Unidades en metros. Los materiales se nombran como en el generador del tren, que los reemplaza al exportar.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector


def material(nombre, color=(0.5, 0.5, 0.5), rugoso=0.5, metal=0.0):
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rugoso
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*color, 1)
    return m


def coleccion(nombre):
    c = bpy.data.collections.get(nombre)
    if c is None:
        c = bpy.data.collections.new(nombre)
        bpy.context.scene.collection.children.link(c)
    return c


def _objeto(nombre, bm, mat, col):
    vieja = bpy.data.objects.get(nombre)
    if vieja:
        bpy.data.objects.remove(vieja)
    me = bpy.data.meshes.new(nombre)
    bm.to_mesh(me)
    bm.free()
    for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
        me.materials.append(bpy.data.materials.get(m) or material(m))
    o = bpy.data.objects.new(nombre, me)
    (coleccion(col) if col else bpy.context.scene.collection).objects.link(o)
    return o


def bisel(o, ancho=0.01, segmentos=2, angulo=40):
    md = o.modifiers.new("Bisel", "BEVEL")
    md.width, md.segments, md.limit_method = ancho, segmentos, "ANGLE"
    md.angle_limit = math.radians(angulo)
    md.harden_normals = True
    o.data.shade_smooth()
    return o


def caja(nombre, a, b, mat, col=None, chaflan=0.008):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    a, b = Vector(a), Vector(b)
    bmesh.ops.scale(bm, vec=b - a, verts=bm.verts)
    bmesh.ops.translate(bm, vec=(a + b) / 2, verts=bm.verts)
    o = _objeto(nombre, bm, mat, col)
    return bisel(o, chaflan, 1) if chaflan else o


def perfil(nombre, puntos, desde, hasta, eje, mat, col=None, chaflan=0.008, huecos=()):
    """Contorno 2D extruido a lo largo de un eje (0 = X: puntos en (y, z); 1 = Y: (x, z); 2 = Z: (x, y))."""
    from mathutils.geometry import tessellate_polygon
    lazos = [list(puntos), *map(list, huecos)]
    todos = [p for l in lazos for p in l]
    tris = tessellate_polygon([[Vector((p[0], p[1], 0)) for p in l] for l in lazos])
    lugar = lambda p, t: {0: (t, p[0], p[1]), 1: (p[0], t, p[1]), 2: (p[0], p[1], t)}[eje]
    bm = bmesh.new()
    tapas = [[bm.verts.new(lugar(p, t)) for p in todos] for t in (desde, hasta)]
    for vs in tapas:
        for t in tris:
            try:
                bm.faces.new([vs[i] for i in t])
            except ValueError:
                pass
    k = 0
    for l in lazos:
        n = len(l)
        for i in range(n):
            a, b = k + i, k + (i + 1) % n
            bm.faces.new((tapas[0][a], tapas[0][b], tapas[1][b], tapas[1][a]))
        k += n
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.01, verts=bm.verts, edges=bm.edges)
    o = _objeto(nombre, bm, mat, col)
    return bisel(o, chaflan, 2) if chaflan else o


def torno(nombre, perfil_rz, centro, eje, mat, col=None, lados=24, chaflan=0.0):
    """Sólido de revolución: perfil (radio, posición sobre el eje), cerrado en los extremos."""
    bm = bmesh.new()
    anillos = []
    for r, t in perfil_rz:
        anillo = []
        for i in range(lados):
            a = 2 * math.pi * i / lados
            c, s = r * math.cos(a), r * math.sin(a)
            p = {0: (t, c, s), 1: (c, t, s), 2: (c, s, t)}[eje]
            anillo.append(bm.verts.new(Vector(centro) + Vector(p)))
        anillos.append(anillo)
    for a, b in zip(anillos, anillos[1:]):
        for i in range(lados):
            j = (i + 1) % lados
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if perfil_rz[0][0] > 1e-4:
        bm.faces.new(anillos[0])
    if perfil_rz[-1][0] > 1e-4:
        bm.faces.new(anillos[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _objeto(nombre, bm, mat, col)
    o.data.shade_smooth()
    if chaflan:
        bisel(o, chaflan, 1, 60)
    return o


def resorte(nombre, centro, radio, alambre, alto, vueltas, mat, col=None, lados=8):
    """Resorte helicoidal vertical (eje Z), apoyado en centro."""
    pasos = int(vueltas * 16)
    curva = bpy.data.curves.new(nombre, "CURVE")
    curva.dimensions, curva.bevel_depth, curva.bevel_resolution = "3D", alambre, max(1, lados // 4 - 1)
    s = curva.splines.new("POLY")
    s.points.add(pasos)
    for i in range(pasos + 1):
        t = i / pasos
        a = 2 * math.pi * vueltas * t
        s.points[i].co = (centro[0] + radio * math.cos(a), centro[1] + radio * math.sin(a), centro[2] + alto * t, 1)
    o = bpy.data.objects.new(nombre + "_curva", curva)
    bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    bpy.data.curves.remove(curva)
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    r = _objeto(nombre, bm, mat, col)
    r.data.shade_smooth()
    return r


def tubo(nombre, puntos, radio, mat, col=None, lados=10):
    curva = bpy.data.curves.new(nombre, "CURVE")
    curva.dimensions, curva.bevel_depth, curva.bevel_resolution = "3D", radio, max(1, lados // 4 - 1)
    curva.use_fill_caps = True
    s = curva.splines.new("POLY")
    s.points.add(len(puntos) - 1)
    for p, q in zip(s.points, puntos):
        p.co = (*q, 1)
    o = bpy.data.objects.new(nombre + "_c", curva)
    bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    bpy.data.curves.remove(curva)
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    r = _objeto(nombre, bm, mat, col)
    r.data.shade_smooth()
    return r


def espejo(o, x=True, y=False):
    md = o.modifiers.new("Espejo", "MIRROR")
    md.use_axis = (x, y, False)
    md.use_clip, md.use_mirror_merge = False, False
    return o


def unir(nombre, objetos, col=None):
    """Aplica los modificadores y junta todo en un objeto. Los originales se borran."""
    deps = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    mats = []
    for o in objetos:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(deps))
        me.transform(o.matrix_world)
        indices = []
        for m in me.materials:
            if m.name not in mats:
                mats.append(m.name)
            indices.append(mats.index(m.name))
        for p in me.polygons:
            p.material_index = indices[p.material_index] if indices else 0
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        bpy.data.objects.remove(o)
    r = _objeto(nombre, bm, mats, col)
    r.data.shade_smooth()
    return r


def triangulos(objetos):
    deps = bpy.context.evaluated_depsgraph_get()
    n = 0
    for o in objetos:
        if o.type == "MESH":
            me = o.evaluated_get(deps).to_mesh()
            me.calc_loop_triangles()
            n += len(me.loop_triangles)
            o.evaluated_get(deps).to_mesh_clear()
    return n
