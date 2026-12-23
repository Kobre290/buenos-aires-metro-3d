"""Línea A completa, Plaza de Mayo - San Pedrito, como en 2026.

El trazado sale de OpenStreetMap (datos/osm_linea_a.json, © colaboradores de OpenStreetMap, ODbL). No hay datos de
pendientes: toda la línea está a nivel. Metros desde ORIGEN, x = este, y = norte. VIA1 va a San Pedrito (vía sur) y
VIA2 a Plaza de Mayo (vía norte); las dos se definen en el mismo sentido, desde Plaza de Mayo.
"""
import json
import math
import os

from ruta.red import con_radios

ID = "SBA_LINEA_A"
NOMBRE = "Subte de Buenos Aires - Línea A"
DESCRIPCION = "Plaza de Mayo - San Pedrito. Datos de trazado: © colaboradores de OpenStreetMap."
ORIGEN = {"lat": -34.6085, "lon": -58.3725, "tile": (-9796, 10270), "x": -990.4, "z": -824.0}
COTA_RIEL = 20.0         # altura del riel en el mundo; sin significado real
ALTURA_CATENARIA = 3.80  # sobre el riel; elegida para librar los 3,54 m del coche y los 3,89 m del techo
TENSION = 1500
PRINCIPALES = ("VIA1", "VIA2")
SENAL = "sba_senal"

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "osm_linea_a.json"), encoding="utf-8") as _f:
    _osm = json.load(_f)
O1, O2 = _osm["via1"], _osm["via2"]
VIA_MUERTA = 1.95        # del eje a cada vía de maniobras de Primera Junta
VIA = 1.80               # del eje a cada vía donde van juntas (OSM: entre 3,0 y 4,2 m entre vías; se unifica en 3,6)


def en_eje(eje, derecha, adelante):
    s, c = math.sin(eje["rumbo"]), math.cos(eje["rumbo"])
    return eje["x"] + derecha * c + adelante * s, eje["y"] - derecha * s + adelante * c


def _eje(a, b):
    return {"x": a[0], "y": a[1], "rumbo": math.atan2(b[0] - a[0], b[1] - a[1])}


def _proyectar(p, linea):
    """Punto de la poligonal más cercano a p."""
    mejor = (1e9, None)
    for a, b in zip(linea, linea[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
        q = (a[0] + t * dx, a[1] + t * dy)
        mejor = min(mejor, (math.dist(p, q), q))
    return mejor[1]


def _medio(desde, hasta):
    """Eje entre las dos vías, sobre los vértices de la vía 1."""
    r = []
    for p in O1[desde:hasta + 1]:
        q = _proyectar(p, O2)
        r.append(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2))
    return r


# Nombre, tipo, (x, y) del centro del andén según OSM, largo del andén, distancia del eje a cada vía.
# lateral: un andén a cada lado. isla: andén entre las vías. norte/sur: un solo andén, del lado de la vía que se indica.
# doble: dos andenes entre las vías principales, con dos vías de maniobras en el medio (Primera Junta).
# miserere: nave única; "x" da la posición de cada vía principal. Medidas sobre OSM.
ESTACIONES = [
    {"id": "PlazaDeMayo", "nombre": "Plaza de Mayo", "tipo": "isla", "largo": 85.0, "via": 4.52},
    {"id": "Peru", "nombre": "Perú", "tipo": "lateral", "centro": (-189.0, -9.0), "largo": 110.0},
    {"id": "Piedras", "nombre": "Piedras", "tipo": "lateral", "centro": (-553.5, -38.0), "largo": 95.0},
    {"id": "Lima", "nombre": "Lima", "tipo": "lateral", "centro": (-933.5, -69.0), "largo": 95.0},
    {"id": "SaenzPena", "nombre": "Sáenz Peña", "tipo": "lateral", "centro": (-1300.0, -100.3), "largo": 100.0},
    {"id": "Congreso", "nombre": "Congreso", "tipo": "lateral", "centro": (-1840.5, -80.0), "largo": 100.0},
    {"id": "Pasco", "nombre": "Pasco", "tipo": "norte", "centro": (-2383.0, -129.0), "largo": 100.0},
    {"id": "Alberti", "nombre": "Alberti", "tipo": "sur", "centro": (-2598.0, -150.0), "largo": 100.0},
    {"id": "PlazaMiserere", "nombre": "Plaza Miserere", "tipo": "miserere", "centro": (-3100.0, -140.0), "largo": 100.0,
     "x": {"VIA1": -19.2, "VIA2": 14.6}},
    {"id": "Loria", "nombre": "Loria", "tipo": "lateral", "centro": (-3943.5, -258.5), "largo": 100.0},
    {"id": "CastroBarros", "nombre": "Castro Barros", "tipo": "lateral", "centro": (-4491.0, -355.5), "largo": 80.0},
    {"id": "RioDeJaneiro", "nombre": "Río de Janeiro", "tipo": "lateral", "centro": (-5221.0, -748.0), "largo": 100.0},
    {"id": "Acoyte", "nombre": "Acoyte", "tipo": "lateral", "centro": (-5811.5, -1064.0), "largo": 100.0},
    {"id": "PrimeraJunta", "nombre": "Primera Junta", "tipo": "doble", "centro": (-6312.0, -1341.0), "largo": 100.0, "via": 9.60},
    {"id": "Puan", "nombre": "Puán", "tipo": "lateral", "centro": (-6976.0, -1670.7), "largo": 100.0},
    {"id": "Carabobo", "nombre": "Carabobo", "tipo": "lateral", "centro": (-7660.2, -1991.8), "largo": 100.0},
    {"id": "SanJoseDeFlores", "nombre": "San José de Flores", "tipo": "lateral", "centro": (-8335.5, -2282.7), "largo": 100.0},
    {"id": "SanPedrito", "nombre": "San Pedrito", "tipo": "isla", "centro": (-8976.5, -2488.1), "largo": 100.0, "via": 5.37},
]
E = {e["id"]: e for e in ESTACIONES}


def x_via(e, via):
    """Posición de una vía principal respecto del eje de la estación: positiva hacia la derecha (norte)."""
    return e["x"][via] if "x" in e else (-1 if via == "VIA1" else 1) * e.get("via", VIA)


def _enderezar(eje, estaciones, extra=12.0):
    """Reemplaza los vértices dentro de cada andén por una recta a lo largo de la estación."""
    for e in estaciones:
        c = _proyectar(e["centro"], eje)
        m = e["largo"] / 2 + extra
        antes = min((p for p in eje if p[0] > c[0]), key=lambda p: math.dist(p, c))
        # Rumbo medio de la línea a lo largo del andén.
        i = eje.index(antes)
        a = _proyectar((c[0] + (antes[0] - c[0]) * m / max(m, math.dist(antes, c)), c[1] + (antes[1] - c[1]) * m / max(m, math.dist(antes, c))), eje)
        sig = eje[i + 1] if math.dist(eje[i + 1], c) > 5 else eje[i + 2]
        b = (c[0] + (sig[0] - c[0]) * m / math.dist(sig, c), c[1] + (sig[1] - c[1]) * m / math.dist(sig, c))
        e["eje"] = {"x": c[0], "y": c[1], "rumbo": math.atan2(b[0] - a[0], b[1] - a[1])}
        p, q = en_eje(e["eje"], 0, -m), en_eje(e["eje"], 0, m)
        previos = [v for v in eje if v[0] > p[0] + 3]
        eje = previos + [p, q] + [v for v in eje if v[0] < q[0] - 3]
    return eje


def _paralela(eje, d):
    """Vértices desplazados d a la derecha, con radios concéntricos."""
    v = con_radios(eje)
    r = []
    for i, p in enumerate(v):
        a, c = v[max(i - 1, 0)], v[min(i + 1, len(v) - 1)]
        h1 = math.atan2(p[0] - a[0], p[1] - a[1]) if i else math.atan2(c[0] - p[0], c[1] - p[1])
        h2 = math.atan2(c[0] - p[0], c[1] - p[1]) if i < len(v) - 1 else h1
        giro = (h2 - h1 + math.pi) % (2 * math.pi) - math.pi
        h, k = h1 + giro / 2, d / math.cos(giro / 2)
        q = (p[0] + k * math.cos(h), p[1] - k * math.sin(h))
        if len(p) > 2 and p[2]:
            q += (p[2] - math.copysign(d, giro) if giro > 0 else p[2] + d,)
        r.append(q)
    return r


# Eje del andén isla de Plaza de Mayo, desde los paragolpes hacia Perú (el origen es el comienzo, no el centro).
PLAZA = _eje((161.2, -40.8), (77.5, -25.5))
E["PlazaDeMayo"]["eje"] = PLAZA

def _cruce(p, h1, q, h2):
    """Intersección de dos rectas dadas por punto y rumbo."""
    ux, uy, vx, vy = math.sin(h1), math.cos(h1), math.sin(h2), math.cos(h2)
    t = ((q[0] - p[0]) * vy - (q[1] - p[1]) * vx) / (ux * vy - uy * vx)
    return p[0] + t * ux, p[1] + t * uy


def _curva_s(eje):
    """La ese junto a Sáenz Peña viene muy quebrada en OSM: cada curva se reduce a un vértice."""
    c = lambda x: min(eje, key=lambda p: abs(p[0] - x))
    h = lambda p, q: math.atan2(q[0] - p[0], q[1] - p[1])
    p1, p2, p3, p4, p5, p6 = (c(x) for x in (-1351, -1379, -1410, -1437, -1454, -1652))
    return [p for p in eje if p[0] > -1375] + [_cruce(p1, h(p1, p2), p3, h(p3, p4)), _cruce(p3, h(p3, p4), p5, h(p5, p6))] + \
        [p for p in eje if p[0] < -1500]


_centro1 = _enderezar(_curva_s(_medio(9, 30)), [e for e in ESTACIONES if e["id"] in
                                      ("Peru", "Piedras", "Lima", "SaenzPena", "Congreso", "Pasco", "Alberti")])
_centro2 = _enderezar(_medio(56, 72), [E[k] for k in ("Loria", "CastroBarros", "RioDeJaneiro", "Acoyte")])
_centro3 = _enderezar(_medio(83, 97), [E[k] for k in ("Puan", "Carabobo", "SanJoseDeFlores")])
for _k in ("PrimeraJunta", "SanPedrito"):
    _c = E[_k]["centro"]
    _a = _proyectar((_c[0] + 60, _c[1] + 30), O1)
    _b = _proyectar((_c[0] - 60, _c[1] - 25), O1)
    E[_k]["eje"] = {"x": _c[0], "y": _c[1], "rumbo": math.atan2(_b[0] - _a[0], _b[1] - _a[1])}
E["SanPedrito"]["eje"]["rumbo"] = math.atan2(-9025.8 + 8929.7, -2499.1 + 2469.6)  # borde del andén en OSM


# Plaza Miserere: rumbo común a las dos vías, entre los de OSM.
E["PlazaMiserere"]["eje"] = {"x": -3100.0, "y": -140.0, "rumbo": _eje((-3054, -179), (-3160, -129))["rumbo"]}


def _fuera_del_anden(v, via):
    """Achica las curvas que empezarían dentro de un andén: ahí la vía tiene que ser recta."""
    rectas = []
    for e in ESTACIONES:
        eje = e["eje"]
        inicio, fin = (0, e["largo"]) if e["id"] == "PlazaDeMayo" else (-e["largo"] / 2, e["largo"] / 2)
        rectas.append((eje, x_via(e, via), inicio, fin))
    r = [v[0]]
    for a, b, c in zip(v, v[1:], v[2:]):
        giro = abs((math.atan2(c[0] - b[0], c[1] - b[1]) - math.atan2(b[0] - a[0], b[1] - a[1]) + math.pi) % (2 * math.pi) - math.pi)
        radio = b[2]
        for eje, x, inicio, fin in rectas:
            dx, dy = b[0] - eje["x"], b[1] - eje["y"]
            s, k = math.sin(eje["rumbo"]), math.cos(eje["rumbo"])
            lateral, largo = dx * k - dy * s - x, dx * s + dy * k
            afuera = max(inicio - largo, largo - fin)
            if abs(lateral) < 1 and 0 < afuera < 80 and giro > 1e-6:
                radio = min(radio, afuera / math.tan(giro / 2))
        r.append((b[0], b[1], radio))
    return r + [v[-1]]


def _andar(lado):
    """Vértices de una vía. lado: -1 vía 1 (sur), +1 vía 2 (norte)."""
    osm = O1 if lado < 0 else O2
    pj, sp = E["PrimeraJunta"], E["SanPedrito"]
    v = [en_eje(PLAZA, lado * 4.52, 0.2)]
    c1, c2, c3 = (_paralela(c, lado * VIA) for c in (_centro1, _centro2, _centro3))
    plaza = [_cruce(v[0], PLAZA["rumbo"], c1[0], E["Peru"]["eje"]["rumbo"])] if lado < 0 else \
        [en_eje(PLAZA, 4.52, 95.0), (22.0, -12.6), (-62.0, 2.3)]
    v += plaza + (c1[1:] if lado < 0 else c1)
    libres = [tuple(p) for p in (osm[31:55] if lado < 0 else osm[35:54])]
    pm = E["PlazaMiserere"]
    x, m = x_via(pm, "VIA1" if lado < 0 else "VIA2"), pm["largo"] / 2 + 8
    p, q = en_eje(pm["eje"], x, -m), en_eje(pm["eje"], x, m)
    v += [a for a in libres if a[0] > p[0] + 5] + [p, q] + [a for a in libres if a[0] < q[0] - 5]
    v += c2
    m = pj["largo"] / 2 + 12
    v += [en_eje(pj["eje"], lado * pj["via"], -m), en_eje(pj["eje"], lado * pj["via"], m)]
    v += c3
    m = sp["largo"] / 2 + 12
    v += [en_eje(sp["eje"], lado * sp["via"], -m), en_eje(sp["eje"], lado * sp["via"], m + 50)]
    # con_radios recalcula los radios; los puntos ya son concéntricos.
    return _fuera_del_anden(con_radios(_limpiar(v)), "VIA1" if lado < 0 else "VIA2")


def _limpiar(v):
    """Quita vértices pegados y casi alineados."""
    r = [v[0]]
    for i in range(1, len(v) - 1):
        if math.dist(r[-1][:2], v[i][:2]) > 2.0:
            r.append(v[i])
    return r + [v[-1]]


def vias():
    return [("VIA1", _andar(-1)), ("VIA2", _andar(1))]


def _anden(e, via, nombre, lado):
    """Andén sobre una vía. lado: de qué costado queda, mirando hacia San Pedrito."""
    inicio = 0.5 if e["id"] == "PlazaDeMayo" else -e["largo"] / 2 + 0.5
    return {"via": via, "eje": e["eje"], "x": x_via(e, via), "desde": inicio, "hasta": inicio + e["largo"] - 1,
            "estacion": e["nombre"], "nombre": nombre, "lado": lado}


ANDENES = []
for _e in ESTACIONES:
    _t = _e["tipo"]
    if _t != "norte":
        ANDENES.append(_anden(_e, "VIA1", _e["nombre"] + " (a San Pedrito)", "derecha" if _t in ("isla", "doble", "miserere") else "izquierda"))
    if _t != "sur":
        ANDENES.append(_anden(_e, "VIA2", _e["nombre"] + " (a Plaza de Mayo)", "izquierda" if _t in ("isla", "doble") else "derecha"))


def enlaces(vias):
    """[(nombre, vía, progresiva, vía, progresiva)], recorridos hacia San Pedrito. vias: {nombre: Via}.

    Plaza de Mayo: doble diagonal, según OSM. Primera Junta: las principales pasan de largo; sus cambios llevan a las vías del medio,
    que son solo escenografía.
    San Pedrito: doble diagonal supuesta; el tren tiene que poder volver por la otra vía.
    """
    v1, v2 = vias["VIA1"], vias["VIA2"]
    s = lambda v, x, y: v.cerca(x, y)
    sp = E["SanPedrito"]
    antes = lambda v, e, m: v.cerca(*en_eje(e["eje"], (-1 if v is v1 else 1) * e["via"], -e["largo"] / 2 - m))
    return [("PM_12", "VIA1", s(v1, 73.0, -29.2), "VIA2", s(v2, 18.0, -11.9)),
            ("PM_21", "VIA2", s(v2, 74.0, -16.0), "VIA1", s(v1, 19.0, -20.0)),
            ("SP_12", "VIA1", antes(v1, sp, 210), "VIA2", antes(v2, sp, 140)),
            ("SP_21", "VIA2", antes(v2, sp, 210), "VIA1", antes(v1, sp, 140))]


# Horario de los recorridos: salida, detención en cada estación y marcha (a ritmo tranquilo; supuesto, no es el oficial).
FORMACION = "SBA_BRUGEOISE"
SALIDA, PRIMERA, DETENCION, DAR_VUELTA = 12 * 3600, 90, 25, 60   # segundos; PRIMERA: para preparar el tren
METROS_POR_SEGUNDO, POR_ESTACION = 11.2, 30                       # marcha: distancia / velocidad + arranque y frenada
# puntos: (vía, progresiva); las negativas se cuentan desde el final. Un enlace (progresiva None) se recorre entero.
# "invierte" va junto a la punta del andén: Open Rails da vuelta el recorrido si el tren para a menos de 50 m de ahí.
RECORRIDOS = [
    {"id": "PlazaDeMayo_SanPedrito", "nombre": "Plaza de Mayo - San Pedrito", "desde": "Plaza de Mayo", "hasta": "San Pedrito",
     "puntos": [("VIA1", 3.0), ("VIA1", -3.0)]},
    {"id": "SanPedrito_PlazaDeMayo", "nombre": "San Pedrito - Plaza de Mayo", "desde": "San Pedrito", "hasta": "Plaza de Mayo",
     "puntos": [("VIA2", -66.0), ("VIA2", 3.0)]},
    {"id": "IdaYVuelta", "nombre": "Ida y vuelta: Plaza de Mayo - San Pedrito - Plaza de Mayo", "desde": "Plaza de Mayo",
     "hasta": "Plaza de Mayo", "puntos": [("VIA1", 3.0), ("VIA1", -61.0, "invierte"), ("SP_21", None), ("VIA2", 3.0)]},
]
