"""Nagoya serie 5000 como circula en la línea C: remolque con cabina (Tc), motriz (M2) y motriz con pantógrafo (M1).

Recibe FICHA (ya resuelta para un vehículo) y TEXTURAS (dónde guardarlas) de exportar_vehiculo.py. Marco: X derecha, Y adelante, Z = 0 en el piso; riel en
-0,89. Medidas del coche según docs/05-material-rodante.md; las del frente y las ventanas, tomadas de las fotos.
"""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

from sba import unity
from sba.escena import Vehiculo
from sba.pintor import Pintor

f = FICHA  # noqa: F821
CAB, PANTO, NUMERO = f["tipo"] == "Tc", f["tipo"] == "M1", f["numero"]
RIEL, R, MEDIO, EMPATE = 0.89, f["radio_rueda_m"], f["entre_bogies_m"] / 2, f["empate_bogie_m"] / 2
W, L = f["ancho_m"] / 2, 7.50                 # medio ancho y medio largo de la caja (15,0 m entre testeros)
BAJO, HOMBRO, CIELO = -0.16, 2.02, 2.14       # borde inferior, arranque del techo y cielorraso
PUERTAS_Y, VANO, ALTO, RECORRIDO = (4.9, 0.0, -4.9), 0.65, 1.86, 0.62
FRANJA = (0.14, 0.61)
MAMPARO, PUERTA_CAB = 5.95, (6.25, 6.87)      # pared de la cabina y su puerta lateral
TECHO = [(W, HOMBRO), (1.255, 2.14), (1.19, 2.26), (1.05, 2.36), (0.80, 2.44), (0.45, 2.49), (0.0, 2.51)]
TECHO = TECHO + [(-x, z) for x, z in TECHO[-2::-1]]
VENTANAS = [(y, 1.05) for y in (2.45, -2.45)] + [(-6.50, 0.36)] + ([] if CAB else [(6.50, 0.36)])
ANTEPECHO, DINTEL = 0.84, 1.66
Y, X = 1, 0


# --- Materiales -----------------------------------------------------------------------------------------------------
def pintar(carpeta):
    e = unity.cargar("build_station.py")
    p = Pintor(os.path.join(carpeta, "propias"), e)
    az = np.random.default_rng(5)
    n = 256
    y, x = np.mgrid[0:n, 0:n] * (2 * np.pi / n)
    nube = sum(np.sin(a * x + b * y + c) for a, b, c in zip(az.integers(-3, 4, 8), az.integers(-3, 4, 8), az.random(8) * 6.28)) / 8
    veta = np.repeat(az.standard_normal((n, 1)), n, 1) * 0.010
    p._material("NAluminio", ((1 + 0.05 * nube + veta)[..., None] * np.array((0.66, 0.69, 0.72))).astype(np.float32), tope=256)

    def franja(w, h, texto=None, cx=0.5, desde=0.0):
        """Vinilo amarillo con pinceladas y la línea negra, que se corta en el texto."""
        img = np.ones((h, w, 3), np.float32) * np.array((0.88, 0.85, 0.10), np.float32)
        for _ in range(w // 8):
            a, b = int(az.integers(0, h)), int(az.integers(0, w))
            img[a:a + int(az.integers(3, 12)), b:b + int(az.integers(40, 220))] *= np.array((1.0, az.uniform(0.92, 1.06), az.uniform(0.5, 2.2)), np.float32)
        img = np.clip(img, 0, 1)
        img[int(h * 0.60):int(h * 0.67)] = 0.05
        if texto:
            ancho = 0.17 * 1024 / w if w >= 1024 else 0.56
            img[int(h * 0.52):int(h * 0.75), int(w * (cx - ancho / 2)):int(w * (cx + ancho / 2))] = (0.88, 0.85, 0.10)
            p._escribir(img, texto, cx, 0.60, 0.40, (0.05, 0.05, 0.05), ancho * 0.92, 4)
        return img

    p._material("NFranja", franja(1024, 128, "Línea C"), tope=1024)
    p._material("NFranjaLisa", franja(256, 128), tope=256)
    p._material("NFranjaFrente", franja(256, 128, "Línea C", 0.36), tope=256)
    if CAB:
        cartel = np.ones((64, 256, 3), np.float32) * np.array((0.96, 0.97, 0.92), np.float32)
        p._escribir(cartel, f["destino"], 0.5, 0.5, 0.56, (0.04, 0.04, 0.05), 0.90, 4)
        p._material("NCartel", cartel, emite=True, tope=256)
    ventila = np.ones((64, 64, 3), np.float32) * np.array((0.42, 0.40, 0.34), np.float32)
    ventila[:, ::8] *= 0.5
    p._material("NVentila", ventila, tope=64)
    for nombre, color in (("NPuerta", (0.95, 0.60, 0.08)), ("NCrema", (0.90, 0.87, 0.80)), ("NTecho", (0.50, 0.52, 0.53)), ("NPiso", (0.52, 0.49, 0.45)),
                          ("NUmbral", (0.58, 0.30, 0.20)), ("NAsiento", (0.88, 0.34, 0.09)), ("NAcero", (0.72, 0.73, 0.74)), ("NNegro", (0.035, 0.037, 0.045)),
                          ("NGoma", (0.05, 0.05, 0.05)), ("NHierro", (0.13, 0.13, 0.135)), ("NRueda", (0.40, 0.39, 0.38)), ("NGris", (0.28, 0.30, 0.32)),
                          ("NVidrio", (0.10, 0.13, 0.14)), ("NAmarillo", (0.96, 0.70, 0.05)), ("NArgolla", (0.90, 0.88, 0.80)), ("NCabina", (0.46, 0.52, 0.50)),
                          ("NRojo", (0.62, 0.07, 0.06))):
        p._material(nombre, None, color)
    p._material("NLed", None, (1.0, 1.0, 0.96), emite=True)
    p._material("NFaro", None, (1.0, 0.95, 0.80), emite=True)
    p._material("NTablero", None, (0.35, 0.80, 0.55), emite=True)


def luz(centro, n, material):
    if material in ("NGoma", "NHierro", "NNegro"):
        return 0.9
    return 0.95 if n.z > 0.5 else 0.7 if n.z < -0.5 else 0.85


def luz_techo(centro, n, material):   # el techo recibe poca luz en el túnel
    return 0.6 if "Techo" in material else 0.55


def luz_bogie(centro, n, material):
    return 0.6


# --- Armado ---------------------------------------------------------------------------------------------------------
class Coche:
    def __init__(self, cabina):
        self.cabina = cabina
        self.v = Vehiculo((2000,) if cabina else (30, 250, 1000))
        self.geo = unity.cargar("car_geometry.py")
        carpeta = TEXTURAS  # noqa: F821
        pintar(carpeta)
        self.mats, self.n = unity.Materiales(carpeta, "nag_", 256), 0

    def poner(self, objeto, matrices=(Matrix.Identity(4),), padre=None, lods=(0,), brillo=luz):
        """Copia el objeto en cada transformación; sin padre, lo sube del marco del piso al del riel."""
        if self.cabina:
            lods = (0,)
        self.mats.aplicar(objeto, brillo, {"NVidrio": 0.35})
        sube = Matrix.Identity(4) if padre else Matrix.Translation((0, 0, RIEL))
        for m in matrices:
            o = objeto.copy()
            o.data = objeto.data.copy()
            o.data.transform(sube @ m)
            o.name = f"pieza_{self.n:03d}"
            self.n += 1
            self.v._agregar(o, (0, 0, 0), padre, lods)
        bpy.data.objects.remove(objeto)

    def caras(self, lista, **k):
        """Caras sueltas: [(puntos, uvs, material)]."""
        bm, mats = bmesh.new(), []
        capa = bm.loops.layers.uv.new("UVMap")
        for puntos, uvs, mat in lista:
            if mat not in mats:
                mats.append(mat)
            c = bm.faces.new([bm.verts.new(p) for p in puntos])
            c.material_index = mats.index(mat)
            for l, uv in zip(c.loops, uvs):
                l[capa].uv = uv
        datos = bpy.data.meshes.new("caras")
        bm.to_mesh(datos)
        bm.free()
        for m in mats:
            datos.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        o = bpy.data.objects.new("caras", datos)
        bpy.context.scene.collection.objects.link(o)
        self.poner(o, **k)

    def texto(self, texto, alto, lugar, material="NNegro", **k):
        curva = bpy.data.curves.new("texto", "FONT")
        curva.body, curva.size, curva.align_x = texto, alto * 1.4, "CENTER"
        temporal = bpy.data.objects.new("texto", curva)
        bpy.context.scene.collection.objects.link(temporal)
        datos = bpy.data.meshes.new_from_object(temporal.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(temporal)
        if not datos.uv_layers:
            datos.uv_layers.new(name="UVMap")
        datos.uv_layers[0].name = "UVMap"
        datos.materials.clear()
        datos.materials.append(bpy.data.materials.new(material))
        o = bpy.data.objects.new("texto", datos)
        bpy.context.scene.collection.objects.link(o)
        self.poner(o, [lugar], **k)


def panel(centro, normal, ancho, alto, material, uv=(0, 0, 1, 1)):
    """Rectángulo vertical que se lee desde el lado de la normal (nx, ny)."""
    (cx, cy, cz), (nx, ny), (u0, v0, u1, v1) = centro, normal, uv
    rx, ry, h = -ny * ancho / 2, nx * ancho / 2, alto / 2
    return ([(cx - rx, cy - ry, cz - h), (cx + rx, cy + ry, cz - h), (cx + rx, cy + ry, cz + h), (cx - rx, cy - ry, cz + h)],
            [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], material)


def parado(x, y, z, giro):
    """Lugar de un texto (nace en XY mirando a +Z): lo para mirando a +Y y lo gira."""
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(giro + math.pi, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")


def achicar(puntos, d):
    """Contorno del frente corrido d hacia adentro, sin mover el borde inferior."""
    k, h = 1 - d / W, 1 - d / 1.34
    return [(x * k, 1.17 + (z - 1.17) * h if z > 1.17 else z) for x, z in puntos]


def caja_exterior(c, detalle):
    geo, lods = c.geo, (0,) if detalle else (1,)
    rec, red = geo.rectangle, lambda a, b, z0, z1, r: geo.rounded(a, b, z0, z1, r, 3 if detalle else 1)
    fin = L - 0.12 if CAB else L
    huecos = [rec(y - VANO, y + VANO, -0.02, ALTO) for y in PUERTAS_Y] + ([rec(*PUERTA_CAB, -0.02, ALTO)] if CAB else [])
    vanos = [red(y - w, y + w, ANTEPECHO, DINTEL, 0.09) for y, w in VENTANAS]
    p = geo.Piece("Costado", detalle)
    p.prism(rec(-L, fin, BAJO, HOMBRO), W - 0.025, W, X, "NAluminio", holes=huecos + vanos)
    p.prism(rec(-L + 0.04, MAMPARO if CAB else L - 0.04, 0.0, 2.0), 1.15, 1.17, X, "NCrema",
            holes=[rec(y - VANO, y + VANO, 0.001, ALTO) for y in PUERTAS_Y] + vanos)
    for y, w in VENTANAS:
        dentro = red(y - w + 0.035, y + w - 0.035, ANTEPECHO + 0.035, DINTEL - 0.035, 0.06)
        p.prism(vanos[VENTANAS.index((y, w))], 1.145, W + 0.006, X, "NAcero", holes=[dentro])
        p.box((1.205, y - w + 0.03, ANTEPECHO + 0.03), (1.209, y + w - 0.03, DINTEL - 0.03), "NVidrio", bevel=0)
        if w > 0.5:
            for q in (-0.36, 0.36):
                p.box((1.19, y + q - 0.02, ANTEPECHO + 0.03), (1.235, y + q + 0.02, DINTEL - 0.03), "NAcero", bevel=0)
            p.box((1.195, y - 0.35, 1.23), (1.23, y + 0.35, 1.26), "NAcero", bevel=0)
    for y in PUERTAS_Y:
        p.box((1.145, y - VANO, ALTO), (W - 0.004, y + VANO, ALTO + 0.05), "NAcero", bevel=0)
        p.box((1.10, y - VANO, -0.06), (W + 0.012, y + VANO, 0.004), "NAcero", bevel=0)
        for q in (-1, 1):
            p.box((1.145, y + q * VANO, 0.0), (1.175, y + q * (VANO + 0.035), ALTO + 0.05), "NAcero", bevel=0)
    if CAB:                                   # puerta lateral del conductor, fija
        a, b = PUERTA_CAB
        p.prism(rec(a, b, 0.0, ALTO), 1.20, 1.235, X, "NPuerta", holes=[red(a + 0.12, b - 0.12, 0.92, 1.70, 0.05)])
        p.box((1.215, a + 0.10, 0.90), (1.219, b - 0.10, 1.72), "NVidrio", bevel=0)
        p.box((1.235, a, 0.415), (1.237, b, 0.450), "NNegro", bevel=0)
        p.box((1.235, a + 0.05, 0.80), (1.262, a + 0.09, 0.95), "NAcero", bevel=0)
    c.poner(p.finish(mirror_x=True), lods=lods)

    # Franja amarilla entre puertas, con el nombre de la línea en los tramos largos.
    cortes = [-L, *[q for y in sorted(PUERTAS_Y) for q in (y - VANO, y + VANO)], *(PUERTA_CAB if CAB else ()), fin]
    z, alto, lista = sum(FRANJA) / 2, FRANJA[1] - FRANJA[0], []
    for a, b in zip(cortes[::2], cortes[1::2]):
        for s in (-1, 1):
            largo = b - a > 3
            lista.append(panel((s * (W + 0.002), (a + b) / 2, z), (s, 0), b - a, alto, "NFranja" if largo else "NFranjaLisa", (0, 0, 1 if largo else (b - a) / 1.0, 1)))
    c.caras(lista, lods=lods)
    if detalle:
        for s in (-1, 1):
            c.texto(NUMERO, 0.13, parado(s * (W + 0.003), 1.05, 1.76, -s * math.pi / 2), lods=(0, 1))

    # Techo: chapa, equipos de aire y canaletas.
    y1 = fin
    lista = [([(x0, -L, z0), (x0, y1, z0), (x1, y1, z1), (x1, -L, z1)], [(0, 0), (6, 0), (6, 1), (0, 1)], "NTecho") for (x0, z0), (x1, z1) in zip(TECHO, TECHO[1:])]
    c.caras(lista, lods=lods, brillo=luz_techo)
    p = geo.Piece("Equipos", detalle)
    for y in (3.6, -3.6) if not PANTO else (3.6, -2.6):
        p.box((-0.62, y - 0.95, 2.42), (0.62, y + 0.95, 2.545), "NTecho", bevel=0.03)
        for q in (-0.5, 0.0, 0.5):
            p.box((-0.45, y + q - 0.15, 2.545), (0.45, y + q + 0.15, 2.552), "NHierro", bevel=0)
    for x in (-1.13, 1.13):
        p.box((x - 0.012, -L + 0.05, 2.30), (x + 0.012, y1 - 0.15, 2.345), "NTecho", bevel=0)
    c.poner(p.finish(), lods=lods, brillo=luz_techo)


def testero(c, detalle, s, pasillo):
    """Extremo sin cabina: puerta de paso, dos ventanas y, si comunica con otro coche, la goma del pasillo."""
    geo = c.geo
    red = lambda a, b, z0, z1, r: geo.rounded(a, b, z0, z1, r, 3 if detalle else 1)
    p = geo.Piece("Testero", detalle)
    y0, y1 = sorted((s * L, s * (L - 0.04)))
    contorno = [(-W, BAJO), (W, BAJO), *TECHO]
    ventanas = [red(0.60, 1.00, 0.92, 1.60, 0.06), red(-1.00, -0.60, 0.92, 1.60, 0.06)]
    paso = [(-0.36, 0.0), (0.36, 0.0), (0.36, 1.84), (-0.36, 1.84)]
    p.prism(contorno, y0, y1, Y, "NAluminio", holes=[paso, *ventanas])
    y0, y1 = sorted((s * (L - 0.045), s * (L - 0.06)))
    p.prism([(-1.15, 0.0), (1.15, 0.0), (1.15, 2.0), (0.95, CIELO), (-0.95, CIELO), (-1.15, 2.0)], y0, y1, Y, "NCrema", holes=[[(x, z + 0.001) for x, z in paso], *ventanas])
    a, b = sorted((s * (L - 0.01), s * (L - 0.05)))
    p.prism([(-0.36, 0.0), (0.36, 0.0), (0.36, 1.84), (-0.36, 1.84)], a, b, Y, "NAcero", holes=[red(-0.24, 0.24, 0.85, 1.68, 0.05)])
    p.box((-0.25, s * (L - 0.03), 0.84), (0.25, s * (L - 0.034), 1.69), "NVidrio", bevel=0)
    for x in (-0.80, 0.80):
        p.box((x - 0.2, s * (L - 0.03), 0.92), (x + 0.2, s * (L - 0.034), 1.60), "NVidrio", bevel=0)
    if pasillo:
        a, b = s * L, s * (L + 0.285)
        p.box((0.40, a, -0.10), (0.54, b, 2.02), "NGoma", bevel=0)
        p.box((-0.54, a, -0.10), (-0.40, b, 2.02), "NGoma", bevel=0)
        p.box((-0.54, a, 1.90), (0.54, b, 2.02), "NGoma", bevel=0)
        p.box((-0.54, a, -0.10), (0.54, b, -0.02), "NAcero", bevel=0)
    c.poner(p.finish(), lods=(0,) if detalle else (1,))


def frente(c, detalle):
    """Frente del remolque: esquinas redondeadas, máscara negra, puerta corrida a la derecha del tren."""
    geo, lods, y = c.geo, (0,) if detalle else (1,), L
    red = lambda a, b, z0, z1, r: geo.rounded(a, b, z0, z1, r, 4 if detalle else 1)
    perfil = [(W, BAJO), (W, FRANJA[0]), (W, FRANJA[1]), *TECHO, (-W, FRANJA[1]), (-W, FRANJA[0]), (-W, BAJO)]
    pasos = [(L - 0.12, 0.0), (L - 0.06, 0.020), (L - 0.02, 0.055), (L, 0.11)]
    lista = []
    for (ya, da), (yb, db) in zip(pasos, pasos[1:]):
        a, b = achicar(perfil, da), achicar(perfil, db)
        for i in range(len(perfil) - 1):
            mat = "NFranjaLisa" if i in (1, len(perfil) - 3) else "NAluminio"
            v = (0, 1) if i == 1 else (1, 0) if mat == "NFranjaLisa" else (a[i][1], a[i + 1][1])
            q = [(a[i][0], ya, a[i][1]), (a[i + 1][0], ya, a[i + 1][1]), (b[i + 1][0], yb, b[i + 1][1]), (b[i][0], yb, b[i][1])]
            lista.append((q[::-1], [(0.1, v[0]), (0.1, v[1]), (0.0, v[1]), (0.0, v[0])][::-1], mat))
    c.caras(lista, lods=lods)

    arriba = [q for q in achicar(perfil, 0.17) if q[1] > 1.5]
    x = arriba[0][0]
    mascara = [(-x + 0.03, 0.86), (-x + 0.10, 0.83), (x - 0.10, 0.83), (x - 0.03, 0.86), (x, 0.93), *arriba, (-x, 0.93)]
    p = geo.Piece("Frente", detalle)
    p.prism([q for i, q in enumerate(achicar(perfil, 0.11)) if i not in (1, 2, len(perfil) - 3, len(perfil) - 2)], y - 0.03, y, Y, "NAluminio", holes=[mascara])
    p.prism(mascara, y - 0.03, y - 0.004, Y, "NNegro",
            holes=[red(0.76, 1.05, 0.92, 1.80, 0.07), red(-1.05, -0.17, 0.92, 1.76, 0.07), [(-0.08, 0.86), (0.65, 0.86), (0.65, 1.86), (-0.08, 1.86)]])
    p.box((0.75, y - 0.02, 0.91), (1.06, y - 0.016, 1.81), "NVidrio", bevel=0)
    p.box((-1.06, y - 0.02, 0.91), (-0.16, y - 0.016, 1.77), "NVidrio", bevel=0)
    # Puerta de emergencia.
    p.prism(red(-0.12, 0.69, -0.05, 1.90, 0.09), y - 0.01, y + 0.012, Y, "NAluminio", holes=[red(0.02, 0.55, 0.88, 1.80, 0.09)])
    p.prism(red(0.02, 0.55, 0.88, 1.80, 0.09), y - 0.012, y + 0.018, Y, "NAcero", holes=[red(0.06, 0.51, 0.92, 1.76, 0.07)])
    p.box((0.04, y, 0.90), (0.53, y + 0.004, 1.78), "NVidrio", bevel=0)
    p.box((0.0, y + 0.012, 0.72), (0.10, y + 0.035, 0.745), "NAcero", bevel=0)
    if detalle:
        for q in (-0.17, 0.74):
            p.tube([(q, y, 0.62), (q, y + 0.05, 0.64), (q, y + 0.05, 0.98), (q, y, 1.0)], 0.010, "NAcero", segments=6)
        p.tube([(-0.60, y + 0.015, 0.80), (-0.42, y + 0.02, 1.02), (-0.30, y + 0.015, 1.32)], 0.008, "NGoma", segments=6)
    # Faros, paragolpes y enganche.
    for q in (-1, 1):
        p.box((q * 0.84, y - 0.01, 0.17), (q * 1.11, y + 0.035, 0.58), "NGris", bevel=0.012)
        p.revolve([(0.085, 0.034), (0.085, 0.045), (0.070, 0.046)], (q * 0.975, y, 0.45), "NAcero", segments=20, axis=Y)
        p.revolve([(0.066, 0.045), (0.050, 0.052)], (q * 0.975, y, 0.45), "NFaro", segments=20, axis=Y)
        p.box((q * 0.90, y + 0.03, 0.215), (q * 1.05, y + 0.042, 0.305), "NRojo", bevel=0)
    p.box((-1.20, y - 0.12, -0.24), (1.20, y + 0.09, -0.165), "NAluminio", bevel=0.01)
    p.box((-1.15, y - 0.30, -0.55), (-0.80, y - 0.02, -0.24), "NHierro", bevel=0.01)
    for a, b in (((-0.10, y - 0.6, -0.46), (0.10, y + 0.12, -0.32)), ((-0.15, y + 0.10, -0.52), (0.15, y + 0.26, -0.24))):
        p.box(a, b, "NHierro", bevel=0.015)
    p.revolve([(0.17, 0.0), (0.17, 0.006)], (-0.72, y - 0.004, 2.03), "NAmarillo", segments=28, axis=Y)
    c.poner(p.finish(), lods=lods)
    z, alto = sum(FRANJA) / 2, FRANJA[1] - FRANJA[0]
    c.caras([panel((-0.64, y + 0.003, z), (0, 1), 1.04, alto, "NFranjaFrente"), panel((0.925, y + 0.003, z), (0, 1), 0.47, alto, "NFranjaLisa", (0, 0, .47, 1)),
             panel((0.285, y + 0.015, z), (0, 1), 0.81, alto, "NFranjaLisa", (0, 0, .81, 1)), panel((0.305, y + 0.003, 2.10), (0, 1), 0.66, 0.165, "NCartel")], lods=lods)
    if detalle:
        c.texto(NUMERO, 0.13, parado(0.285, y + 0.018, 0.49, 0.0), lods=(0, 1))
        c.texto("C", 0.20, parado(-0.72, y + 0.004, 1.93, 0.0), lods=(0, 1))


def interior(c, detalle):
    geo, lods = c.geo, (0,) if detalle else (1,)
    y0, y1 = -L + 0.05, MAMPARO if CAB else L - 0.05
    p = geo.Piece("Piso", detalle)
    p.box((-1.16, -L + 0.03, -0.07), (1.16, L - 0.03, 0.0), "NPiso", bevel=0)
    p.box((-1.22, -L + 0.02, -0.14), (1.22, L - 0.12, -0.07), "NHierro", bevel=0)
    for y in PUERTAS_Y:
        for s in (-1, 1):
            p.box((s * 0.86, y - VANO, 0.0), (s * 1.15, y + VANO, 0.003), "NUmbral", bevel=0)
    for s in (-1, 1):                         # tubos de luz a lo largo
        p.box((s * 0.52, y0 + 0.25, CIELO - 0.03), (s * 0.60, y1 - 0.25, CIELO - 0.004), "NLed", bevel=0)
    for y in np.arange(y0 + 1.0, y1 - 0.8, 1.35):
        p.box((-0.20, y - 0.42, CIELO - 0.010), (0.20, y + 0.42, CIELO), "NVentila", bevel=0)
    c.poner(p.finish(), lods=lods)
    boveda = [(1.17, 1.98), (1.11, 2.07), (0.95, CIELO), (-0.95, CIELO), (-1.11, 2.07), (-1.17, 1.98)]
    c.caras([([(a, y0, h), (b, y0, k), (b, y1, k), (a, y1, h)], [(0, 0), (1, 0), (1, 1), (0, 1)], "NCrema") for (a, h), (b, k) in zip(boveda, boveda[1:])], lods=lods)

    # Asientos corridos entre puertas y en las puntas; parantes, escalerilla y argollas.
    bancos = [(2.45, 1.50), (-2.45, 1.50), (-6.52, 0.82)] + ([] if CAB else [(6.52, 0.82)])
    p, m = geo.Piece("Asientos", detalle), geo.Piece("Pasamanos", True)
    for y, w in bancos:
        p.box((0.76, y - w, 0.0), (1.148, y + w, 0.34), "NAcero", bevel=0)
        p.box((0.62, y - w, 0.34), (1.12, y + w, 0.45), "NAsiento", bevel=0.03)
        p.prism([(1.03, 0.45), (1.145, 0.45), (1.145, 0.86), (1.10, 0.86)], y - w, y + w, Y, "NAsiento", bevel=0.015)
        for q in (-1, 1):
            e = y + q * w
            if abs(e) > L - 0.25:
                continue
            m.tube([(1.10, e, 0.30), (0.64, e, 0.34), (0.58, e, 0.42), (0.58, e, 2.0), (0.64, e, CIELO)], 0.016, "NAcero", segments=6)
            for z in (0.80, 1.25):
                m.tube([(0.58, e, z), (1.15, e, z)], 0.012, "NAcero", segments=6)
        m.tube([(0.55, y - w, 1.93), (0.55, y + w, 1.93)], 0.013, "NAcero", segments=6)
        for k in range(int(2 * w / 0.36)):
            a = y - w + 0.25 + k * 0.36
            m.box((0.545, a - 0.012, 1.80), (0.555, a + 0.012, 1.93), "NArgolla", bevel=0)
            m.tube([(0.55, a + 0.055 * math.sin(t), 1.745 + 0.055 * math.cos(t)) for t in (math.pi * i / 4 for i in range(8))], 0.008, "NArgolla", segments=4, closed=True)
    c.poner(p.finish(mirror_x=True), lods=lods)
    if detalle:
        c.poner(m.finish(mirror_x=True))
    else:
        bpy.data.objects.remove(m.finish())


def cabina_conductor(c, detalle):
    geo = c.geo
    p = geo.Piece("Cabina", detalle)
    contorno = [(-1.17, 0.0), (1.17, 0.0), (1.17, 1.98), (0.95, CIELO), (-0.95, CIELO), (-1.17, 1.98)]
    huecos = [geo.rounded(-0.30, 0.34, 0.95, 1.75, 0.05, 2), geo.rounded(-1.0, -0.50, 1.0, 1.70, 0.05, 2), geo.rounded(0.52, 1.0, 1.0, 1.70, 0.05, 2)]
    p.prism(contorno, MAMPARO, MAMPARO + 0.02, Y, "NCrema", holes=huecos)
    p.prism(contorno, MAMPARO + 0.02, MAMPARO + 0.04, Y, "NCabina", holes=huecos)
    p.box((-1.02, MAMPARO + 0.018, 0.93), (1.02, MAMPARO + 0.022, 1.77), "NVidrio", bevel=0)
    for s in (-1, 1):                          # forro de los costados junto a la puerta del conductor
        for a, b in ((MAMPARO + 0.04, PUERTA_CAB[0]), (PUERTA_CAB[1], L - 0.10)):
            p.box((s * 1.13, a, 0.0), (s * 1.17, b, 2.02), "NCabina", bevel=0)
        p.box((s * 1.13, PUERTA_CAB[0], ALTO), (s * 1.17, PUERTA_CAB[1], 2.02), "NCabina", bevel=0)
    p.box((-1.17, MAMPARO + 0.04, 2.02), (1.17, L - 0.06, 2.05), "NCrema", bevel=0)
    p.box((-0.15, MAMPARO + 0.35, 2.0), (0.15, MAMPARO + 0.75, 2.02), "NLed", bevel=0)
    # Pupitre a la izquierda y armario a la derecha de la puerta de emergencia.
    p.prism([(6.92, 0.0), (L - 0.04, 0.0), (L - 0.04, 0.90), (7.25, 0.90), (6.92, 0.76)], -1.12, -0.20, X, "NGris", bevel=0.01)
    p.box((0.72, 7.05, 0.0), (1.12, L - 0.04, 0.85), "NCabina", bevel=0.01)
    p.box((-0.90, 6.10, 0.36), (-0.46, 6.52, 0.44), "NGoma", bevel=0.02)
    p.box((-0.90, 6.08, 0.44), (-0.46, 6.15, 0.86), "NGoma", bevel=0.02)
    p.box((-0.72, 6.26, 0.0), (-0.64, 6.36, 0.36), "NHierro", bevel=0)
    for x in (-0.78, -0.58):                   # velocímetro y manómetro
        p.revolve([(0.075, 0.0), (0.075, 0.02)], (x, 7.30, 0.98), "NNegro", segments=20, axis=Y)
        p.revolve([(0.064, -0.001), (0.064, 0.0)], (x, 7.299, 0.98), "NArgolla", segments=20, axis=Y)
    p.box((-0.92, 7.305, 0.86), (-0.40, 7.42, 1.08), "NNegro", bevel=0.01)
    p.box((-0.48, 7.302, 0.92), (-0.42, 7.304, 1.04), "NTablero", bevel=0)
    c.poner(p.finish(), lods=(0,) if detalle else (1,))


def hojas(c, detalle):
    """Las dos hojas de una puerta derecha, en su marco: x = 0 en el medio de la hoja."""
    r = []
    for i in (0, 1):
        a, b = (-VANO, -0.004) if i == 0 else (0.004, VANO)
        p = c.geo.Piece("Hoja", detalle)
        hueco = c.geo.rounded(a + 0.12, b - 0.12, 0.80, 1.68, 0.06, 3 if detalle else 1)
        p.prism(c.geo.rectangle(a, b, 0.006, ALTO), 0.0, 0.018, X, "NPuerta", holes=[hueco])
        p.prism(c.geo.rectangle(a, b, 0.006, ALTO), -0.018, 0.0, X, "NCrema", holes=[hueco])
        p.box((-0.002, a + 0.11, 0.79), (0.002, b - 0.11, 1.69), "NVidrio", bevel=0)
        p.box((0.018, a, 0.415), (0.020, b, 0.450), "NNegro", bevel=0)
        q = -0.004 if i == 0 else 0.004
        p.box((-0.020, q, 0.006), (0.020, q * 5, ALTO), "NGoma", bevel=0)
        r.append(p.finish())
    return r


def puertas(c):
    for lado, letras in ((1, "ABC"), (-1, "DEF")):
        giro = Matrix.Rotation(0 if lado > 0 else math.pi, 4, "Z")
        for letra, y in zip(letras, PUERTAS_Y):
            for detalle in (True, False):
                if c.cabina and not detalle:
                    continue
                for i, hoja in enumerate(hojas(c, detalle)):
                    if c.cabina:               # en la vista del conductor quedan fijas
                        c.poner(hoja, [Matrix.Translation((lado * 1.215, y, 0)) @ giro])
                        continue
                    nombre = f"DOOR_{letra}{i + 1}"
                    if detalle:
                        c.v.puerta(nombre, (lado * 1.215, y, RIEL), (0, lado * (-1, 1)[i] * RECORRIDO, 0), f["simulacion"]["puertas_s"])
                    c.poner(hoja, [giro], bpy.data.objects[nombre], (0,) if detalle else (1,))


def bajo_piso(c, detalle):
    p = c.geo.Piece("Bajo", detalle)
    cajas = {"Tc": [(-1.15, -2.9, -1.2, 0.42), (0.55, -2.6, 0.2, 0.50), (-1.10, 0.2, 2.6, 0.46), (0.60, 1.0, 2.9, 0.40)],
             "M2": [(-1.15, -2.9, 0.4, 0.52), (0.45, -2.4, -0.4, 0.56), (0.50, 0.2, 2.8, 0.44), (-1.10, 1.0, 2.7, 0.40)],
             "M1": [(-1.15, -2.8, 1.6, 0.56), (0.50, -2.9, -1.0, 0.46), (0.45, -0.4, 2.6, 0.54), (-1.05, 2.0, 2.9, 0.36)]}[f["tipo"]]
    for x, a, b, alto in cajas:
        p.box((x, a, -0.16 - alto), (x + 0.62, b, -0.14), "NGris", bevel=0.012)
        if detalle:
            for q in np.arange(a + 0.25, b - 0.1, 0.45):
                p.box((x - 0.006, q - 0.012, -0.12 - alto), (x + 0.626, q + 0.012, -0.20), "NHierro", bevel=0)
    for x in (-0.12, 0.12):
        p.box((x - 0.04, -L + 0.2, -0.26), (x + 0.04, L - 0.4, -0.14), "NHierro", bevel=0)
    for s in (-1,) if CAB else (-1, 1):
        p.box((-0.09, s * (L - 0.5), -0.40), (0.09, s * (L + 0.285), -0.24), "NHierro", bevel=0)
    c.poner(p.finish(), lods=(0,) if detalle else (1,))


def bogies(c):
    """Bastidor, suspensión neumática y ejes. Forma general según las fotos; medidas estimadas."""
    for numero, y in ((1, MEDIO), (2, -MEDIO)):
        nodo, ruedas = c.v.bogie(numero, y, (EMPATE, -EMPATE), R)
        for detalle, lod in ((True, 0), (False, 1)):
            p = c.geo.Piece("Bastidor", detalle)
            for s in (-1, 1):
                p.prism([(-1.30, 0.02), (-1.22, 0.14), (-0.55, 0.14), (-0.40, 0.03), (0.40, 0.03), (0.55, 0.14), (1.22, 0.14), (1.30, 0.02),
                         (1.22, -0.02), (0.62, -0.02), (0.45, -0.13), (-0.45, -0.13), (-0.62, -0.02), (-1.22, -0.02)], s * 0.90, s * 1.04, X, "NGris", bevel=0.01)
                p.revolve([(0.21, 0.03), (0.24, 0.10), (0.24, 0.17), (0.20, 0.23)], (s * 0.90, 0, 0), "NGoma", segments=18)
                for e in (-EMPATE, EMPATE):
                    p.box((s * 0.88, e - 0.13, -0.13), (s * 1.09, e + 0.13, 0.10), "NHierro", bevel=0.02)
                    p.revolve([(0.075, 0.0), (0.075, 0.03)], (s * 1.09 - (0.03 if s < 0 else 0), e, 0.0), "NGris", segments=14, axis=X)
                    if detalle:
                        p.box((s * 0.70, e * 0.42 - 0.05, -0.16), (s * 0.84, e * 0.42 + 0.05, 0.10), "NHierro", bevel=0.01)
            p.box((-0.92, -0.17, -0.06), (0.92, 0.17, 0.12), "NHierro", bevel=0.02)
            if not CAB and detalle:            # motores de tracción
                for s in (-1, 1):
                    p.revolve([(0.19, -0.30), (0.21, -0.26), (0.21, 0.26), (0.19, 0.30)], (0.05 * s, s * 0.46, -0.02), "NHierro", segments=16, axis=X)
            c.poner(p.finish(), padre=nodo, lods=(lod,), brillo=luz_bogie)
            for rueda in ruedas:
                p = c.geo.Piece("Eje", detalle)
                p.revolve([(0.065, -0.88), (0.065, 0.88)], (0, 0, 0), "NHierro", segments=12, axis=X)
                for s in (-1, 1):
                    perfil = [(0.10, 0.69), (R - 0.05, 0.69), (R + 0.028, 0.692), (R + 0.024, 0.714), (R, 0.722), (R - 0.004, 0.82), (R - 0.05, 0.825), (R - 0.07, 0.79), (0.10, 0.79)]
                    p.revolve([(r, s * o) for r, o in perfil], (0, 0, 0), "NRueda", segments=28, axis=X)
                c.poner(p.finish(), padre=rueda, lods=(lod,), brillo=luz_bogie)


def pantografo(c):
    """Pantógrafo de un solo brazo en el extremo sin pasillo. Alambre a 3,80 m sobre el riel."""
    y0, z0, A, B, atras = -5.9, 2.58 + RIEL, 0.75, 0.95, -0.21
    bajo, alto = 0.06, 3.80 - z0 - 0.035
    p = c.geo.Piece("Base", True)
    for x in (-0.45, 0.45):
        p.box((x - 0.03, y0 - 0.55, 2.50), (x + 0.03, y0 + 0.95, 2.55), "NHierro", bevel=0)
        for y in (-0.45, 0.80):
            p.revolve([(0.045, -0.12), (0.045, 0.0)], (x, y0 + y, 2.51), "NRojo", segments=10)
    for y in (-0.45, 0.0, 0.80):
        p.box((-0.48, y0 + y - 0.03, 2.50), (0.48, y0 + y + 0.03, 2.56), "NHierro", bevel=0)
    c.poner(p.finish(), lods=(0, 1), brillo=luz_bogie)

    def angulos(h):
        lo, hi = 0.0, 1.2                      # codo hacia el centro del coche
        for _ in range(50):
            a = (lo + hi) / 2
            if math.hypot(atras - A * math.cos(a), h - A * math.sin(a)) > B:
                lo = a
            else:
                hi = a
        b = math.atan2(h - A * math.sin(a), atras - A * math.cos(a))
        return a, (b - math.pi - a + math.pi) % (2 * math.pi) - math.pi

    def animar(nodo, cual):
        nodo.rotation_mode = "QUATERNION"
        for cuadro in (2, 1, 0):
            nodo.rotation_quaternion = Matrix.Rotation(angulos(bajo + (alto - bajo) * cuadro / 2)[cual], 4, "X").to_quaternion()
            nodo.keyframe_insert("rotation_quaternion", frame=cuadro)

    inferior = c.v.nodo("PANTOGRAPHBOTTOM1", (0, y0, z0))
    animar(inferior, 0)
    p = c.geo.Piece("Brazo", True)
    p.tube([(0, 0, 0), (0, A, 0)], 0.032, "NHierro", segments=8)
    p.tube([(-0.30, 0, 0), (0.30, 0, 0)], 0.030, "NHierro", segments=8)
    c.poner(p.finish(), padre=inferior, lods=(0, 1), brillo=luz_bogie)
    superior = c.v.nodo("PANTOGRAPHMIDDLE1", (0, A, 0), inferior)
    animar(superior, 1)
    p = c.geo.Piece("Brazo", True)
    for x in (-1, 1):
        p.tube([(0.03 * x, 0, 0), (0.30 * x, -0.45, 0), (0.30 * x, -B, 0)], 0.016, "NHierro", segments=6)
    p.tube([(-0.30, -B, 0), (0.30, -B, 0)], 0.016, "NHierro", segments=6)
    c.poner(p.finish(), padre=superior, lods=(0, 1), brillo=luz_bogie)
    mesa = c.v.nodo("PANTOGRAPHTOP1", (0, y0 + atras, z0 + bajo))
    for cuadro in (2, 1, 0):
        mesa.location = (0, y0 + atras, z0 + bajo + (alto - bajo) * cuadro / 2)
        mesa.keyframe_insert("location", frame=cuadro)
    p = c.geo.Piece("Mesa", True)
    for y in (-0.15, 0.15):
        p.box((-0.50, y - 0.02, 0.0), (0.50, y + 0.02, 0.03), "NRueda", bevel=0)
        for s in (-1, 1):
            p.tube([(0.50 * s, y, 0.015), (0.68 * s, y, -0.01), (0.80 * s, y, -0.09)], 0.012, "NHierro", segments=6)
    for s in (-1, 1):
        p.tube([(0.30 * s, -0.15, 0), (0.30 * s, 0.15, 0)], 0.012, "NHierro", segments=6)
    c.poner(p.finish(), padre=mesa, lods=(0, 1), brillo=luz_bogie)


def mandos(c):
    """Palancas de tracción (izquierda) y freno (derecha) de la cabina 3D."""
    for nombre, x, cuadros, giro in (("THROTTLE:0:0", -0.95, 8, 120), ("TRAIN_BRAKE:0:0", -0.36, 10, 120)):
        p = c.geo.Piece("Pie", True)
        p.revolve([(0.055, 0.0), (0.055, 0.06), (0.04, 0.08)], (x, 7.12, 0.83), "NAcero", segments=20)
        c.poner(p.finish())
        nodo = c.v.nodo(nombre, (x, 7.12, 0.925 + RIEL))
        nodo.rotation_mode = "QUATERNION"
        for k in range(cuadros, -1, -1):
            nodo.rotation_quaternion = Matrix.Rotation(math.radians(60 - giro * k / cuadros), 4, "Z").to_quaternion()
            nodo.keyframe_insert("rotation_quaternion", frame=k)
        p = c.geo.Piece("Palanca", True)
        p.box((-0.014, -0.03, -0.012), (0.014, 0.15, 0.012), "NAcero", bevel=0.004)
        p.revolve([(0.014, 0.0), (0.020, 0.02), (0.020, 0.07), (0.010, 0.085)], (0, 0.135, 0.01), "NGoma", segments=14)
        c.poner(p.finish(), padre=nodo)
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, 10


def silueta(c):
    p = c.geo.Piece("Lejos", False)
    p.box((-W, -L, BAJO), (W, L, HOMBRO), "NAluminio", bevel=0)
    p.box((-W - 0.004, -L, FRANJA[0]), (W + 0.004, L + 0.004, FRANJA[1]), "NAmarillo", bevel=0)
    p.prism(TECHO, -L, L, Y, "NTecho")
    for s in (-1, 1):
        for y in PUERTAS_Y:
            p.box((s * W, y - VANO, 0), (s * (W + 0.006), y + VANO, ALTO), "NPuerta", bevel=0)
        for y, w in VENTANAS:
            p.box((s * W, y - w, ANTEPECHO), (s * (W + 0.005), y + w, DINTEL), "NArgolla", bevel=0)
        p.box((-1.0, s * MEDIO - 1.3, -0.80), (1.0, s * MEDIO + 1.3, BAJO), "NHierro", bevel=0)
    if CAB:
        p.box((-1.08, L, 0.85), (1.08, L + 0.006, 2.25), "NNegro", bevel=0)
        for x in (-0.975, 0.975):
            p.box((x - 0.07, L, 0.38), (x + 0.07, L + 0.012, 0.52), "NFaro", bevel=0)
    c.poner(p.finish(), lods=(2,))


def armar(cabina=False):
    c = Coche(cabina)
    for detalle in (True,) if cabina else (True, False):
        caja_exterior(c, detalle)
        testero(c, detalle, -1, not PANTO)
        interior(c, detalle)
        if CAB:
            frente(c, detalle)
            cabina_conductor(c, detalle)
        else:
            testero(c, detalle, 1, True)
        if not cabina:
            bajo_piso(c, detalle)
    puertas(c)
    if cabina:
        mandos(c)
        return
    bogies(c)
    if PANTO:
        pantografo(c)
    silueta(c)
    c.v.enganches(f["largo_m"] / 2, f["altura_enganche_m"])


armar(globals().get("CABINA", False))
