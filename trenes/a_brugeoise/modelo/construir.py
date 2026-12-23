"""Coche La Brugeoise a partir de los generadores de Unity (fuentes/unity/build_train_car.py).

Recibe FICHA y CARPETA de exportar_vehiculo.py. Marco de los generadores: piso en Z = 0, riel en -0,89.
"""
import math
import os

import bpy
from mathutils import Matrix

from sba import unity
from sba.escena import Vehiculo

f = FICHA  # noqa: F821
RIEL, R = 0.89, f["radio_rueda_m"]
MEDIO = f["entre_bogies_m"] / 2
PUERTAS_Y = (5.8, 0.0, -5.8)
RECORRIDO = 0.56  # lo que se corre cada hoja, m
COPIA = ("\nmain()\n", "\n")

# Posición del mobiliario en un módulo de 5,80 m, tomada de TrainCar.prefab: (x, y, mira hacia atrás).
ASIENTOS = [(x, y, g) for x in (-0.75, 0.75) for y, g in ((-2.24, 0), (-0.02, 1), (0.02, 0), (2.24, 1))]
PASAMANOS = [(x, y) for x in (-0.33, 0.33) for y in (-2.21, 0.0, 2.21)]
ANILLAS = [(x, y) for x in (-0.45, 0.45) for y in (-2.42, -1.45, -0.48, 0.48, 1.45, 2.42)]
LAMPARAS = [(x, y, 2.38) for x in (-0.5, 0.5) for y in (-1.65, -0.75, 0.75, 1.65, 2.9)] + [(0, y, 2.42) for y in (-2.2, 0, 2.2)]


def luz_bogie(centro, n, material):
    return 0.45


def luz(centro, n, material):
    if material in ("UnderframeIron", "Rubber"):
        return 0.9
    return 0.9 if n.z > 0.5 else 0.6 if n.z < -0.5 else 0.8


class _Reparto:
    """Recibe las piezas de _add_bogie y separa los ejes (giran) del bastidor."""

    def __init__(self, bastidor, ejes):
        self.bastidor, self.ejes = bastidor, ejes

    def box(self, *a, **k):
        self.bastidor.box(*a, **k)

    def revolve(self, perfil, centro, material, segments=20, axis=2, **k):
        if axis == 0:
            self.ejes[centro[1] > 0].revolve(perfil, (centro[0], 0.0, 0.0), material, segments=segments, axis=axis, **k)
        else:
            self.bastidor.revolve(perfil, centro, material, segments=segments, axis=axis, **k)


def _angulos(alto, base, abajo, arriba):
    """Ángulos de los dos brazos para que la punta quede centrada a la altura pedida."""
    lo, hi = -0.2, 1.2
    for _ in range(60):
        a = (lo + hi) / 2
        falta = alto - abajo * math.sin(a)
        largo = math.hypot(base + abajo * math.cos(a), falta)
        # El codo sube con a: la distancia del codo a la punta decide el sentido.
        if largo > arriba:
            lo = a
        else:
            hi = a
    return a, math.atan2(falta, base + abajo * math.cos(a))


def armar(cabina=False):
    v = Vehiculo((2000,) if cabina else (30, 250, 1000))
    mats = unity.Materiales(os.path.join(CARPETA, "texturas"), "bru_")  # noqa: F821
    detalle = unity.cargar("build_train_car.py", [COPIA, ('DETAIL = "--blockout" not in sys.argv', "DETAIL = True"),
                           ("for i in range(int(total / 0.039)):", "for i in range(0):  # sin tornillos:")], "coche_detalle")
    simple = unity.cargar("build_train_car.py", [COPIA, ('DETAIL = "--blockout" not in sys.argv', "DETAIL = False")], "coche_simple")
    geo = detalle.geo
    n = [0]

    def poner(objeto, transformaciones, padre=None, lods=(0,), brillo=luz):
        """Copia el objeto en cada transformación. La geometría queda en el marco del padre."""
        mats.aplicar(objeto, brillo, {"Glass": 0.22})
        for m in transformaciones:
            o = objeto.copy()
            o.data = objeto.data.copy()
            o.data.transform(m)
            o.name = f"pieza_{n[0]:03d}"
            n[0] += 1
            v._agregar(o, (0, 0, 0), padre, lods)
        bpy.data.objects.remove(objeto)

    T = lambda x=0.0, y=0.0, z=0.0, giro=0.0: Matrix.Translation((x, y, z + RIEL)) @ Matrix.Rotation(giro, 4, "Z")
    MITADES = [T(y=2.9), T(y=-2.9)]
    PUNTAS = [T(y=5.8), T(y=-5.8, giro=math.pi)]

    # --- Carrocería e interior ---
    for modulo, lods in ((detalle, (0,)), (simple, (1,))):
        if cabina and lods != (0,):
            continue
        poner(modulo.build_module(), MITADES, lods=lods)
        poner(modulo.build_end(), PUNTAS, lods=lods)
        poner(modulo.build_headlamp(), [T(y=7.9, z=modulo.HEADLAMP_Z), T(y=-7.9, z=modulo.HEADLAMP_Z, giro=math.pi)], lods=lods)
        modulo._add_bogie, bogie = lambda p, cy: None, modulo._add_bogie
        poner(modulo.build_underframe(), [T()], lods=lods)
        modulo._add_bogie = bogie
    poner(detalle.build_seat(), [T(x, y + d, 0, math.pi * g) for d in (2.9, -2.9) for x, y, g in ASIENTOS])
    poner(simple.build_pole(), [T(x, y + d) for d in (2.9, -2.9) for x, y in PASAMANOS])
    poner(simple.build_handle(), [T(x, y + d, 2.39) for d in (2.9, -2.9) for x, y in ANILLAS])
    poner(simple.build_lamp(), [T(x, y + d, z) for d in (2.9, -2.9) for x, y, z in LAMPARAS])
    if not cabina:
        poner(simple.build_seat(), [T(x, y + d, 0, math.pi * g) for d in (2.9, -2.9) for x, y, g in ASIENTOS], lods=(1,))

    # Techo: pasarela y cajas de resistencias (fotos 24 y 42).
    p = geo.Piece("Techo", True)
    for x in (-0.42, 0.42):
        p.box((x - 0.05, -6.9, 2.60), (x + 0.05, 6.9, 2.68), "UnderframeIron")
    for y in (-3.4, 0.4):
        p.box((-0.40, y - 0.55, 2.62), (0.40, y + 0.55, 2.80), "UnderframeIron", bevel=0.01)
        for k in range(6):
            p.box((-0.41, y - 0.48 + k * 0.18, 2.65), (0.41, y - 0.44 + k * 0.18, 2.77), "Steel", bevel=0)
    poner(p.finish(), [T()], lods=(0,) if cabina else (0, 1))

    # Número de coche en los frentes y costados.
    for giro in (0.0, math.pi):
        for x, y, rot in ((0.78, 7.902, 0.0), (1.302, 6.75, -math.pi / 2)):
            texto = bpy.data.curves.new("numero", "FONT")
            texto.body, texto.size, texto.align_x = f["numero"], 0.24, "CENTER"
            temporal = bpy.data.objects.new("numero", texto)
            bpy.context.scene.collection.objects.link(temporal)
            datos = bpy.data.meshes.new_from_object(temporal.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            bpy.data.objects.remove(temporal)
            if not datos.uv_layers:
                datos.uv_layers.new(name="UVMap")
            datos.uv_layers[0].name = "UVMap"
            datos.materials.clear()
            datos.materials.append(bpy.data.materials.new("PaintStripe"))
            o = bpy.data.objects.new("numero", datos)
            bpy.context.scene.collection.objects.link(o)
            # El texto nace en XY mirando a +Z: se para y se gira hacia afuera (+Y).
            parado = Matrix.Rotation(rot, 4, "Z") @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
            poner(o, [Matrix.Rotation(giro, 4, "Z") @ Matrix.Translation((x, y, 0.42 + RIEL)) @ parado], lods=(0,) if cabina else (0, 1))

    if cabina:
        _mandos(v, geo, poner)
        return

    # --- Puertas: A-C derecha, D-F izquierda, de adelante hacia atrás ---
    for lado, letras in ((1, "ABC"), (-1, "DEF")):
        for letra, y in zip(letras, PUERTAS_Y):
            for modulo, lod in ((detalle, 0), (simple, 1)):
                for i, hoja in enumerate(modulo.build_door()):
                    nombre = f"DOOR_{letra}{i + 1}"
                    # Hoja 0 ocupa y < 0 en la pared derecha; girada 180° queda en y > 0 a la izquierda.
                    if lod == 0:
                        v.puerta(nombre, (lado * 1.25, y, RIEL), (0, lado * (-1, 1)[i] * RECORRIDO, 0), f["simulacion"]["puertas_s"])
                    nodo = bpy.data.objects[nombre]
                    giro = Matrix.Rotation(0 if lado > 0 else math.pi, 4, "Z")
                    poner(hoja, [Matrix.Translation((-lado * 1.25, 0, 0)) @ giro], nodo, (lod,))

    # --- Bogies ---
    for numero, y in ((1, MEDIO), (2, -MEDIO)):
        nodo, ruedas = v.bogie(numero, y, (1.05, -1.05), R)
        for modulo, lod in ((detalle, 0), (simple, 1)):
            bastidor = geo.Piece("Bastidor", lod == 0)
            ejes = [geo.Piece("Eje", True), geo.Piece("Eje", True)]
            modulo._add_bogie(_Reparto(bastidor, ejes), 0.0)
            poner(bastidor.finish(), [Matrix.Translation((0, 0, RIEL - R))], nodo, (lod,), luz_bogie)
            for rueda, eje in zip(ruedas, (ejes[1], ejes[0])):
                poner(eje.finish(), [Matrix.Identity(4)], rueda, (lod,), luz_bogie)

    _pantografo(v, geo, poner)

    # --- Silueta lejana ---
    p = geo.Piece("Lejos", False)
    p.box((-1.29, -7.9, -0.15), (1.29, 7.9, 0.89), "PaintBlue", bevel=0)
    p.box((-1.295, -7.9, 0.89), (1.295, 7.9, 0.98), "PaintStripe", bevel=0)
    p.box((-1.29, -7.9, 0.98), (1.29, 7.9, 2.1), "PaintGray", bevel=0)
    p.prism([(-1.3, 2.1), (1.3, 2.1), (1.3, 2.27), (0.6, 2.57), (0, 2.65), (-0.6, 2.57), (-1.3, 2.27)], -7.9, 7.9, geo.Y, "PaintBlue")
    for y in (-MEDIO, MEDIO):
        p.box((-1.0, y - 1.4, -0.85), (1.0, y + 1.4, -0.15), "UnderframeIron", bevel=0)
    for y in (-7.91, 7.91):
        p.box((-0.11, y - 0.01, 2.23), (0.11, y + 0.01, 2.45), "HeadlampGlass", bevel=0)
    poner(p.finish(), [T()], lods=(2,))

    v.enganches(f["largo_m"] / 2, f["altura_enganche_m"])


def _pantografo(v, geo, poner):
    """Pantógrafo de doble brazo sobre el bogie delantero. Alambre a 3,80 m; techo a 3,54 m."""
    y0, z0 = MEDIO, 2.73 + RIEL
    base, abajo, arriba = 0.18, 0.62, 0.84
    bajo, alto = 0.045, 3.80 - z0 - 0.035
    p = geo.Piece("Base", True)
    for x in (-0.55, 0.55):
        p.box((x - 0.03, y0 - 0.95, 2.62), (x + 0.03, y0 + 0.95, 2.70), "UnderframeIron")
    for y in (-0.8, 0.8):
        p.box((-0.6, y0 + y - 0.03, 2.60), (0.6, y0 + y + 0.03, 2.66), "UnderframeIron")
    poner(p.finish(), [Matrix.Translation((0, 0, RIEL))], lods=(0, 1))

    def animar(nodo, cero, uno):
        nodo.rotation_mode = "QUATERNION"
        for cuadro in range(3):
            t = cuadro / 2
            # Se resuelve cada cuadro: los brazos no se mueven a velocidad angular constante.
            nodo.rotation_quaternion = Matrix.Rotation(cero(t), 4, "X").to_quaternion()
            nodo.keyframe_insert("rotation_quaternion", frame=cuadro)
        nodo.rotation_quaternion = Matrix.Rotation(cero(0), 4, "X").to_quaternion()

    h = lambda t: bajo + (alto - bajo) * t
    for letra, s in (("A", 1), ("B", -1)):
        a = lambda t, s=s: s * _angulos(h(t), base, abajo, arriba)[0]
        b = lambda t, s=s: s * (-_angulos(h(t), base, abajo, arriba)[1] - _angulos(h(t), base, abajo, arriba)[0])
        inferior = v.nodo(f"PANTOGRAPHBOTTOM1{letra}", (0, y0 + s * base, z0))
        animar(inferior, a, None)
        p = geo.Piece("Brazo", True)
        for x in (-0.45, 0.45):
            p.tube([(x, 0, 0), (x * 0.9, s * abajo, 0)], 0.018, "UnderframeIron", segments=6)
        p.tube([(-0.47, 0, 0), (0.47, 0, 0)], 0.022, "UnderframeIron", segments=6)
        p.tube([(-0.42, s * abajo, 0), (0.42, s * abajo, 0)], 0.016, "UnderframeIron", segments=6)
        poner(p.finish(), [Matrix.Identity(4)], inferior, (0, 1))
        superior = v.nodo(f"PANTOGRAPHMIDDLE1{letra}", (0, s * abajo, 0), inferior)
        animar(superior, b, None)
        p = geo.Piece("Brazo", True)
        for x in (-0.38, 0.38):
            p.tube([(x, 0, 0), (x * 0.8, -s * arriba, 0)], 0.013, "UnderframeIron", segments=6)
        poner(p.finish(), [Matrix.Identity(4)], superior, (0, 1))
    mesa = v.nodo("PANTOGRAPHTOP1", (0, y0, z0 + bajo))
    for cuadro in range(3):
        mesa.location = (0, y0, z0 + h(cuadro / 2))
        mesa.keyframe_insert("location", frame=cuadro)
    mesa.location = (0, y0, z0 + bajo)
    p = geo.Piece("Mesa", True)
    for y in (-0.12, 0.12):
        p.tube([(-0.80, y, -0.05), (-0.62, y, 0.02), (0.62, y, 0.02), (0.80, y, -0.05)], 0.014, "Steel", segments=6)
    p.tube([(0.31, -0.12, 0), (0.31, 0.12, 0)], 0.012, "UnderframeIron", segments=6)
    p.tube([(-0.31, -0.12, 0), (-0.31, 0.12, 0)], 0.012, "UnderframeIron", segments=6)
    poner(p.finish(), [Matrix.Identity(4)], mesa, (0, 1))


def _mandos(v, geo, poner):
    """Controlador, válvula de freno y manómetro. Forma supuesta: no hay fotos de la cabina."""
    p = geo.Piece("Mesada", True)
    p.box((-1.12, 7.42, 0.0), (-0.42, 7.76, 0.86), "UnderframeIron", bevel=0.02)
    p.revolve([(0.15, 0.86), (0.15, 0.93), (0.13, 0.95)], (-0.93, 7.58, 0), "Bronze", segments=24)
    p.revolve([(0.05, 0.86), (0.05, 0.96), (0.035, 0.98)], (-0.58, 7.58, 0), "Bronze", segments=16)
    p.revolve([(0.075, 0.0), (0.075, -0.05)], (-0.75, 7.72, 1.02), "Bronze", segments=20, axis=geo.Y)
    p.revolve([(0.065, -0.051), (0.065, -0.053)], (-0.75, 7.72, 1.02), "RingWhite", segments=20, axis=geo.Y)
    poner(p.finish(), [Matrix.Translation((0, 0, RIEL))])
    for nombre, x, z, largo, cuadros, giro in (("THROTTLE:0:0", -0.93, 0.965, 0.17, 8, 200), ("TRAIN_BRAKE:0:0", -0.58, 0.995, 0.15, 10, 110)):
        nodo = v.nodo(nombre, (x, 7.58, z + RIEL))
        nodo.rotation_mode = "QUATERNION"
        for c in range(cuadros + 1):
            nodo.rotation_quaternion = Matrix.Rotation(math.radians(60 - giro * c / cuadros), 4, "Z").to_quaternion()
            nodo.keyframe_insert("rotation_quaternion", frame=c)
        p = geo.Piece("Palanca", True)
        p.box((-0.014, -0.03, -0.012), (0.014, largo, 0.012), "Bronze", bevel=0.004)
        p.revolve([(0.014, 0.0), (0.019, 0.02), (0.019, 0.07), (0.010, 0.085)], (0, largo - 0.015, 0.01), "WoodDark", segments=14)
        poner(p.finish(), [Matrix.Identity(4)], nodo)
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, 10


armar(globals().get("CABINA", False))
