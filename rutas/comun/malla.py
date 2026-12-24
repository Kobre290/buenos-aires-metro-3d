"""Malla con cajas, paneles y texturas, y la luz pintada de estaciones y túneles. Se ejecuta dentro de Blender."""
import math

import bmesh
import bpy

RIEL = 0.89  # alto del piso del coche sobre el riel: es el cero de las estaciones


def luz_estacion(centro, n, material):
    if "Ballast" in material:
        return 0.5
    if "Techo" in material:   # las bovedillas se leen por la inclinación de cada cara
        return 0.95 - 0.35 * abs(n.y) if n.z < -0.1 else 0.6
    if n.z > 0.5:
        return 0.95
    if n.z < -0.5:
        return 0.7
    return 0.9 if abs(n.x) > abs(n.y) else 0.75


def luz_nave(centro, n, material):
    """Plaza Miserere: la nave es oscura y solo los andenes están iluminados."""
    return luz_estacion(centro, n, material) * (0.5 if "Techo" in material else 1.0)


def luz_tunel(centro, n, material):
    return 0.4 if n.z > 0.5 else 0.45 if n.z < -0.5 else 0.6


def iluminar(objetos, materiales, luz):
    for o in objetos:
        materiales.aplicar(o, luz)
    return objetos


class Malla:
    def __init__(self, ancla=(0, 0)):
        self.bm, self.ancla, self.mats = bmesh.new(), ancla, []
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def cara(self, puntos, uvs, material):
        if material not in self.mats:
            self.mats.append(material)
        c = self.bm.faces.new([self.bm.verts.new((p[0] - self.ancla[0], p[1] - self.ancla[1], p[2])) for p in puntos])
        c.material_index = self.mats.index(material)
        for l, uv in zip(c.loops, uvs):
            l[self.uv].uv = uv

    def caja(self, base, rumbo, x, y, z, material, paso=2.5):
        """Caja en un marco local: x derecha, y adelante del punto base."""
        s, c = math.sin(rumbo), math.cos(rumbo)
        P = lambda i, j, k: (base[0] + x[i] * c + y[j] * s, base[1] - x[i] * s + y[j] * c, z[k])
        for q, a, b in ((((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)), 1, 2), (((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)), 1, 2),
                        (((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), 0, 2), (((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)), 0, 2),
                        (((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)), 0, 1), (((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), 0, 1)):
            e = (x, y, z)
            self.cara([P(*v) for v in q], [(e[a][v[a]] / paso, e[b][v[b]] / paso) for v in q], material)

    def bloque(self, x0, x1, y0, y1, z0, z1, material, paso=2.0):
        """Caja alineada con el andén."""
        self.caja((0, 0), 0.0, (min(x0, x1), max(x0, x1)), (min(y0, y1), max(y0, y1)), (z0, z1), material, paso)

    def panel(self, centro, normal, ancho, alto, material, uv=(0, 0, 1, 1)):
        """Rectángulo vertical que se lee bien desde el lado de la normal (nx, ny)."""
        (cx, cy, cz), (nx, ny) = centro, normal
        rx, ry, u0, v0, u1, v1 = -ny * ancho / 2, nx * ancho / 2, *uv
        z0, z1 = cz - alto / 2, cz + alto / 2
        self.cara([(cx - rx, cy - ry, z0), (cx + rx, cy + ry, z0), (cx + rx, cy + ry, z1), (cx - rx, cy - ry, z1)],
                  [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], material)

    def en_corte(self, puntos, salvo=()):
        """Saca las caras que no se ven desde adentro, para que las cámaras de afuera vean el interior como una maqueta.

        puntos(centro): puntos extremos del interior cercanos a esa cara. salvo: materiales que se conservan siempre.
        """
        sobran = []
        for c in self.bm.faces:
            c.normal_update()
            centro = c.calc_center_median()
            if self.mats[c.material_index] not in salvo and all(c.normal.dot(p - centro) < 0.01 for p in puntos(centro)):
                sobran.append(c)
        bmesh.ops.delete(self.bm, geom=sobran, context="FACES")

    def curvar(self, radio, paso=4.0):
        """Dobla una pieza recta sobre un arco: el eje Y pasa a ser la curva. Positivo hacia la derecha."""
        ys = [v.co.y for v in self.bm.verts]
        y = math.ceil(min(ys) / paso) * paso
        while y < max(ys):
            todo = [*self.bm.verts, *self.bm.edges, *self.bm.faces]
            bmesh.ops.bisect_plane(self.bm, geom=todo, plane_co=(0, y, 0), plane_no=(0, 1, 0), dist=1e-4)
            y += paso
        for v in self.bm.verts:
            a, x = v.co.y / radio, v.co.x
            v.co.x, v.co.y = radio * (1 - math.cos(a)) + x * math.cos(a), (radio - x) * math.sin(a)

    def fin(self, nombre):
        datos = bpy.data.meshes.new(nombre)
        self.bm.to_mesh(datos)
        self.bm.free()
        for m in self.mats:
            datos.materials.append(bpy.data.materials.new(m))
        o = bpy.data.objects.new(nombre, datos)
        bpy.context.scene.collection.objects.link(o)
        return o
