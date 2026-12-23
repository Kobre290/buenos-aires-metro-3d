"""Arma la escena con la jerarquía que esperan el exportador y Open Rails.

Los nodos que mueve el simulador (BOGIE1, WHEELS11, DOOR_A1...) son Empties.
La geometría cuelga de ellos, así cada LOD puede tener mallas distintas
bajo un único nodo animado.
"""
import bmesh
import bpy
from mathutils import Matrix, Vector

from . import exportador


class Vehiculo:
    def __init__(self, distancias=(60, 250, 1000)):
        exportador.cargar()
        for objeto in list(bpy.data.objects):
            bpy.data.objects.remove(objeto)
        for coleccion in list(bpy.data.collections):
            bpy.data.collections.remove(coleccion)
        for accion in list(bpy.data.actions):
            bpy.data.actions.remove(accion)
        for mat in list(bpy.data.materials):
            bpy.data.materials.remove(mat)
        escena = bpy.context.scene
        escena.unit_settings.system = "METRIC"
        escena.unit_settings.scale_length = 1.0
        self.principal = bpy.data.collections.new("MAIN")
        escena.collection.children.link(self.principal)
        self.lods = []
        for distancia in distancias:
            coleccion = bpy.data.collections.new(f"MAIN_{distancia:04d}")
            self.principal.children.link(coleccion)
            self.lods.append(coleccion)

    def _agregar(self, objeto, posicion, padre, lods):
        """posicion es relativa al padre."""
        if padre is not None:
            objeto.parent = padre
            objeto.matrix_parent_inverse = Matrix.Identity(4)
        objeto.location = posicion
        for lod in lods:
            self.lods[lod].objects.link(objeto)
        return objeto

    def nodo(self, nombre, posicion=(0, 0, 0), padre=None):
        objeto = bpy.data.objects.new(nombre, None)
        objeto.empty_display_size = 0.3
        if objeto.name != nombre:
            raise ValueError(f"Nombre de nodo repetido: {nombre}")
        return self._agregar(objeto, posicion, padre, range(len(self.lods)))

    def malla(self, nombre, bm, material, posicion=(0, 0, 0), padre=None, lods=(0,)):
        datos = bpy.data.meshes.new(nombre)
        bm.to_mesh(datos)
        bm.free()
        datos.materials.append(material)
        return self._agregar(bpy.data.objects.new(nombre, datos), posicion, padre, lods)

    def bogie(self, numero, y, ejes, radio):
        """Crea BOGIEn y sus ejes. ejes: posiciones Y relativas al centro del bogie."""
        bogie = self.nodo(f"BOGIE{numero}", (0, y, radio))
        ruedas = [self.nodo(f"WHEELS{numero}{i}", (0, dy, 0), bogie)
                  for i, dy in enumerate(sorted(ejes, reverse=True), 1)]
        return bogie, ruedas

    def puerta(self, nombre, posicion, desplazamiento, segundos):
        """Hoja corrediza. Open Rails avanza 1 fotograma por segundo."""
        hoja = self.nodo(nombre, posicion)
        hoja.keyframe_insert("location", frame=0)
        hoja.location = Vector(posicion) + Vector(desplazamiento)
        hoja.keyframe_insert("location", frame=segundos)
        hoja.location = posicion
        escena = bpy.context.scene
        escena.frame_start = 0
        escena.frame_end = max(segundos, escena.frame_end if escena.get("sba_anim") else 0)
        escena["sba_anim"] = True
        return hoja

    def enganches(self, medio_largo, altura):
        for nombre, y in (("COUPLER_F", medio_largo), ("COUPLER_R", -medio_largo)):
            marca = bpy.data.objects.new(nombre, None)
            marca.location = (0, y, altura)
            bpy.context.scene.collection.objects.link(marca)


def material(nombre, textura_png, transparencia="OPAQUE", iluminacion="NORMAL"):
    exportador.cargar()
    mat = bpy.data.materials.new(nombre)
    mat.msts.Transparency = transparencia
    mat.msts.Lighting = iluminacion
    mat.msts.BaseColorFilepath = textura_png
    from io_export_mstsexporter import export_msts
    export_msts.RecreateShaderNodes(mat)  # para ver la textura también en Blender
    return mat


def caja(bm, minimo, maximo, uv):
    """Caja con todas las caras mapeadas al rectángulo uv = (u0, v0, u1, v1)."""
    minimo, maximo = Vector(minimo), Vector(maximo)
    capa = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    geo = bmesh.ops.create_cube(bm, size=1.0)
    tam = maximo - minimo
    for v in geo["verts"]:
        v.co = Vector(c * t for c, t in zip(v.co, tam)) + (minimo + maximo) / 2
    _mapear({c for v in geo["verts"] for c in v.link_faces}, capa, uv)


def cilindro_x(bm, radio, x0, x1, uv, lados=24):
    capa = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    giro = Matrix.Translation(((x0 + x1) / 2, 0, 0)) @ Matrix.Rotation(1.5707963, 4, "Y")
    geo = bmesh.ops.create_cone(bm, cap_ends=True, segments=lados, radius1=radio,
                                radius2=radio, depth=x1 - x0, matrix=giro)
    _mapear({c for v in geo["verts"] for c in v.link_faces}, capa, uv)


def _mapear(caras, capa, uv):
    u0, v0, u1, v1 = uv
    for cara in caras:
        n = cara.normal if cara.normal.length else Vector((0, 0, 1))
        cara.normal_update()
        n = cara.normal
        eje = max(range(3), key=lambda i: abs(n[i]))
        a, b = [i for i in range(3) if i != eje]
        aa = [l.vert.co[a] for l in cara.loops]
        bb = [l.vert.co[b] for l in cara.loops]
        for l in cara.loops:
            s = (l.vert.co[a] - min(aa)) / max(max(aa) - min(aa), 1e-6)
            t = (l.vert.co[b] - min(bb)) / max(max(bb) - min(bb), 1e-6)
            l[capa].uv = (u0 + s * (u1 - u0), v0 + t * (v1 - v0))
