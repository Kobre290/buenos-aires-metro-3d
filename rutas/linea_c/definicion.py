"""Línea C completa, Retiro - Constitución, como en 2026.

El trazado sale de OpenStreetMap (datos/osm_linea_c.json, © colaboradores de OpenStreetMap, ODbL). No hay datos de
pendientes: toda la línea está a nivel. Metros desde ORIGEN, x = este, y = norte. VIA1 va a Constitución (vía este) y
VIA2 a Retiro (vía oeste); las dos se definen en el mismo sentido, desde Retiro.
"""
import json
import math
import os

from planta import anden, cruce, desplazar, en_eje, x_via
from planta import eje as recta

ID = "SBA_LINEA_C"
NOMBRE = "Subte de Buenos Aires - Línea C"
DESCRIPCION = "Retiro - Constitución. Datos de trazado: © colaboradores de OpenStreetMap."
ORIGEN = {"lat": -34.6085, "lon": -58.3785, "tile": (-9796, 10270), "x": -1540.2, "z": -824.0}
COTA_RIEL = 20.0         # altura del riel en el mundo; sin significado real
ALTURA_CATENARIA = 3.80  # sobre el riel; supuesta, igual que en la línea A
TENSION = 1500
PRINCIPALES = ("VIA1", "VIA2")
SENAL = "sba_senal"
LETRA, COLOR = "C", (0.05, 0.22, 0.62)
DESTINOS = {"1": "Constitución", "2": "Retiro"}   # hacia dónde va cada vía
QUIEBRES = [(640.0, 2190.0), (30.0, 1330.0), (-170.0, -300.0), (-215.0, -2600.0)]   # eje simplificado, para la envolvente negra

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "osm_linea_c.json"), encoding="utf-8") as _f:
    _osm = json.load(_f)
O1, O2 = _osm["via1"], _osm["via2"]
VIA = 1.80               # del eje a cada vía donde van juntas (OSM: entre 2,4 y 4,3 m entre vías; se unifica en 3,6)

# boveda: una sola bóveda sobre las dos vías y un andén a cada lado. arcos: dos bóvedas separadas por un muro con arcos.
# cabecera: andén central y dos laterales. "origen": el eje nace en el paragolpes; "fin": la vía muere al final del andén.
# Largo: OSM, con un mínimo de 97 m para que entren los seis coches (San Martín se amplió en 2016).
ESTACIONES = [
    {"id": "Retiro", "nombre": "Retiro", "tipo": "cabecera", "origen": True, "largo": 98.0, "via": 4.10},
    {"id": "GeneralSanMartin", "nombre": "General San Martín", "tipo": "boveda", "centro": (56.5, 1495.6), "largo": 104.0},
    {"id": "Lavalle", "nombre": "Lavalle", "tipo": "arcos", "centro": (36.1, 750.1), "largo": 97.0, "via": 2.40},
    {"id": "DiagonalNorte", "nombre": "Diagonal Norte", "tipo": "boveda", "centro": (-82.0, 409.0), "largo": 98.0},
    {"id": "AvenidaDeMayo", "nombre": "Avenida de Mayo", "tipo": "arcos", "centro": (-196.4, -59.0), "largo": 106.0, "via": 2.60},
    {"id": "Moreno", "nombre": "Moreno", "tipo": "boveda", "centro": (-186.2, -440.0), "largo": 106.0},
    {"id": "Independencia", "nombre": "Independencia", "tipo": "boveda", "centro": (-149.9, -1064.0), "largo": 97.0},
    {"id": "SanJuan", "nombre": "San Juan", "tipo": "boveda", "largo": 97.0},   # en curva: el eje sale del trazado
    {"id": "Constitucion", "nombre": "Constitución", "tipo": "cabecera", "fin": True, "largo": 97.0, "via": 4.10},
]
E = {e["id"]: e for e in ESTACIONES}


def _medio(i):
    """Punto entre las dos vías a la altura del vértice i de la vía 1."""
    p, mejor = O1[i], None
    for a, b in zip(O2, O2[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
        q = (a[0] + t * dx, a[1] + t * dy)
        if mejor is None or math.dist(p, q) < math.dist(p, mejor):
            mejor = q
    return (p[0] + mejor[0]) / 2, (p[1] + mejor[1]) / 2


# La línea como rectas unidas por curvas. Cada recta pasa por dos puntos del eje de OSM; el número es el radio de la
# curva que la une con la siguiente, elegido para seguir los vértices de OSM.
_moreno = ((-188.6, -386.9), (-184.4, -493.5))    # entre los dos andenes de OSM
_a_moreno = ((-190.8, -175.0), (-189.2, -372.0))     # el corrimiento de dos metros entre Avenida de Mayo y Moreno
_constitucion = ((-240.3, -2052.2), (-237.5, -2141.8))
_RECTAS = [
    (_medio(0), _medio(1), 900), (_medio(2), _medio(4), 114), (_medio(9), _medio(11), 2000), (_medio(11), _medio(15), 80),
    (_medio(24), _medio(26), 77), (_medio(36), _medio(37), 2000), (_medio(37), _medio(39), 2000), (*_a_moreno, 600), (*_moreno, 600),
    ((-184.03, -503.0), _medio(44), 2000), ((-146.2, -1125.0), _medio(46), 1000), (_medio(46), _medio(48), 440), (_medio(54), _medio(56), 120),
    (_medio(59), _medio(61), 200), (_medio(62), _medio(64), 200), (*_constitucion, None)]


def _rumbo(a, b):
    return math.atan2(b[0] - a[0], b[1] - a[1])


_vertices = [(*cruce(a, _rumbo(a, b), c, _rumbo(c, d)), r) for (a, b, r), (c, d, _) in zip(_RECTAS, _RECTAS[1:])]


def _sobre(p, k):
    """Eje de una estación sobre la recta k, en el punto más cercano a p."""
    a, b, _ = _RECTAS[k]
    h = _rumbo(a, b)
    t = (p[0] - a[0]) * math.sin(h) + (p[1] - a[1]) * math.cos(h)
    return {"x": a[0] + t * math.sin(h), "y": a[1] + t * math.cos(h), "rumbo": h}


E["Retiro"]["eje"] = _sobre((394.0, 1905.3), 0)
for _k, _i in (("GeneralSanMartin", 1), ("Lavalle", 3), ("DiagonalNorte", 4), ("AvenidaDeMayo", 6), ("Moreno", 8), ("Independencia", 9)):
    E[_k]["eje"] = _sobre(E[_k]["centro"], _i)
E["Constitucion"]["eje"] = _sobre((-238.6, -2107.0), 15)


def _eje_en_curva(i):
    """Centro del arco del vértice i, con su radio: positivo si dobla a la derecha."""
    x, y, r = _vertices[i]
    h1, h2 = (_rumbo(*_RECTAS[k][:2]) for k in (i, i + 1))
    giro = (h2 - h1 + math.pi) % (2 * math.pi) - math.pi
    f = r * (1 / math.cos(giro / 2) - 1)              # del vértice al arco
    h, lado = h1 + giro / 2, math.copysign(1, giro)   # el centro queda hacia el lado del giro
    return {"x": x + lado * f * math.cos(h), "y": y - lado * f * math.sin(h), "rumbo": h, "radio": lado * r}


E["SanJuan"]["eje"] = _eje_en_curva(11)


def _eje_completo():
    """Vértices del eje con la distancia a las vías, que crece en Lavalle, Avenida de Mayo y las cabeceras."""
    r, c = E["Retiro"], E["Constitucion"]
    p = lambda e, y, v: (*en_eje(e["eje"], 0, y), None, v)
    v = [(x, y, r_, VIA) for x, y, r_ in _vertices]
    # Constitución: la vía ya viene abierta desde antes de la última curva.
    entre = lambda a, b, t, w: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, None, w)
    a, b = v[13], (*_vertices[14], c["via"])
    fin = [a, entre(a, b, 0.30, VIA), entre(a, b, 0.76, c["via"]), b, p(c, c["largo"] / 2 - 0.2, c["via"])]
    ancho = lambda e, s, w: p(e, math.copysign(e["largo"] / 2, s) + s, w)
    la, am = E["Lavalle"], E["AvenidaDeMayo"]
    antes = lambda m, w: entre(v[2], v[1], m / math.dist(v[2][:2], v[1][:2]), w)   # Lavalle empieza a abrirse antes de su quiebre
    return [p(r, 0.2, r["via"]), p(r, r["largo"] + 25, r["via"]), p(r, r["largo"] + 90, VIA), *v[:2],
            antes(80, VIA), antes(30, la["via"]), (*_vertices[2], la["via"]), ancho(la, 10, la["via"]), ancho(la, 60, VIA), *v[3:6],
            ancho(am, -60, VIA), ancho(am, -10, am["via"]), ancho(am, 10, am["via"]), ancho(am, 58, VIA), *v[6:13], *fin]


def vias():
    v = _eje_completo()
    return [("VIA1", desplazar(v, -1)), ("VIA2", desplazar(v, 1))]


# En las cabeceras se sube por el andén central y se baja por el lateral, como indica OSM.
_LADOS = {"Retiro": ("derecha", "derecha"), "Constitucion": ("izquierda", "izquierda")}
ANDENES = []
for _e in ESTACIONES:
    for _v, _destino, _lado in zip(PRINCIPALES, DESTINOS.values(), _LADOS.get(_e["id"], ("izquierda", "derecha"))):
        ANDENES.append(anden(_e, _v, f"{_e['nombre']} (a {_destino})", _lado))


def enlaces(vias):
    """[(nombre, vía, progresiva, vía, progresiva)], recorridos hacia Constitución. vias: {nombre: Via}.

    Doble diagonal a la salida de Retiro (se ve en las fotos) y antes de Constitución (supuesta: OSM solo tiene el
    enlace con el taller). Las distancias exactas son supuestas.
    """
    v1, v2 = vias["VIA1"], vias["VIA2"]
    re, a = E["Retiro"], _vertices[13]
    s = lambda v, y: v.cerca(*en_eje(re["eje"], 0, re["largo"] + y))
    h = _rumbo(*_RECTAS[13][:2])
    t = lambda v, y: v.cerca(a[0] - y * math.sin(h), a[1] - y * math.cos(h))
    return [("RE_12", "VIA1", s(v1, 100), "VIA2", s(v2, 160)), ("RE_21", "VIA2", s(v2, 100), "VIA1", s(v1, 160)),
            ("CO_12", "VIA1", t(v1, 115), "VIA2", t(v2, 55)), ("CO_21", "VIA2", t(v2, 115), "VIA1", t(v1, 55))]


# Horario de los recorridos: salida, detención en cada estación y marcha (a ritmo tranquilo; supuesto, no es el oficial).
FORMACION = "SBA_NAGOYA5000"
SALIDA, PRIMERA, DETENCION, DAR_VUELTA = 12 * 3600, 90, 25, 60   # segundos; PRIMERA: para preparar el tren
METROS_POR_SEGUNDO, POR_ESTACION = 11.2, 30                       # marcha: distancia / velocidad + arranque y frenada
# puntos: (vía, progresiva); las negativas se cuentan desde el final. Un enlace (progresiva None) se recorre entero.
RECORRIDOS = [
    {"id": "Retiro_Constitucion", "nombre": "Retiro - Constitución", "desde": "Retiro", "hasta": "Constitución",
     "puntos": [("VIA1", 3.0), ("VIA1", -3.0)]},
    {"id": "Constitucion_Retiro", "nombre": "Constitución - Retiro", "desde": "Constitución", "hasta": "Retiro",
     "formacion": FORMACION + "_R",   # la cabina de adelante lleva el cartel a Retiro
     "puntos": [("VIA2", -1.5), ("VIA2", 3.0)]},
    {"id": "IdaYVueltaC", "nombre": "Ida y vuelta: Retiro - Constitución - Retiro", "desde": "Retiro",
     "hasta": "Retiro", "puntos": [("VIA1", 3.0), ("VIA1", -1.0, "invierte"), ("CO_21", None), ("VIA2", 3.0)]},
]
