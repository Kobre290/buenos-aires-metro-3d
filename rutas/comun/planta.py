"""Geometría en planta compartida por las líneas: ejes de estación, vías paralelas y andenes. Metros, x = este, y = norte."""
import math

from ruta.red import con_radios


def rango(e):
    """Extremos del andén sobre el eje de la estación. En una cabecera con "origen" el eje nace en el paragolpes."""
    return (0.0, e["largo"]) if e.get("origen") else (-e["largo"] / 2, e["largo"] / 2)


def en_eje(eje, derecha, adelante):
    if eje.get("radio"):   # estación en curva: positiva hacia la derecha
        r, h = eje["radio"], eje["rumbo"]
        g = h + adelante / r
        return eje["x"] + r * (math.cos(h) - math.cos(g)) + derecha * math.cos(g), eje["y"] + r * (math.sin(g) - math.sin(h)) - derecha * math.sin(g)
    s, c = math.sin(eje["rumbo"]), math.cos(eje["rumbo"])
    return eje["x"] + derecha * c + adelante * s, eje["y"] - derecha * s + adelante * c


def eje(a, b):
    return {"x": a[0], "y": a[1], "rumbo": math.atan2(b[0] - a[0], b[1] - a[1])}


def proyectar(p, linea):
    """Punto de la poligonal más cercano a p."""
    mejor = (1e9, None)
    for a, b in zip(linea, linea[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
        q = (a[0] + t * dx, a[1] + t * dy)
        mejor = min(mejor, (math.dist(p, q), q))
    return mejor[1]


def x_via(e, via):
    """Posición de una vía principal respecto del eje de la estación: positiva hacia la derecha (norte)."""
    return e["x"][via] if "x" in e else (-1 if via == "VIA1" else 1) * e.get("via", 1.80)


def paralela(eje, d):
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


def cruce(p, h1, q, h2):
    """Intersección de dos rectas dadas por punto y rumbo."""
    ux, uy, vx, vy = math.sin(h1), math.cos(h1), math.sin(h2), math.cos(h2)
    t = ((q[0] - p[0]) * vy - (q[1] - p[1]) * vx) / (ux * vy - uy * vx)
    return p[0] + t * ux, p[1] + t * uy


def fuera_del_anden(v, via, estaciones):
    """Achica las curvas que empezarían dentro de un andén: ahí la vía tiene que ser recta."""
    rectas = []
    for e in estaciones:
        eje = e["eje"]
        inicio, fin = rango(e)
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


def limpiar(v):
    """Quita vértices pegados y casi alineados."""
    r = [v[0]]
    for i in range(1, len(v) - 1):
        if math.dist(r[-1][:2], v[i][:2]) > 2.0:
            r.append(v[i])
    return r + [v[-1]]


def anden(e, via, nombre, lado):
    """Andén sobre una vía. lado: de qué costado queda, mirando en el sentido de la vía 1."""
    inicio = rango(e)[0] + 0.5
    return {"via": via, "eje": e["eje"], "x": x_via(e, via), "desde": inicio, "hasta": inicio + e["largo"] - 1,
            "estacion": e["nombre"], "nombre": nombre, "lado": lado}


def desplazar(vertices, lado, maximo=2000.0, suave=900.0):
    """Una vía a partir del eje de la línea. vertices: [(x, y, radio o None, distancia del eje a la vía)].

    Las curvas quedan concéntricas con el eje. Los quiebres suaves (radio de 900 m o más, o sin dato) se achican si no
    entran entre sus vecinos.
    """
    def giro_en(p, i):
        h1, h2 = (math.atan2(b[0] - a[0], b[1] - a[1]) for a, b in ((p[i - 1], p[i]), (p[i], p[i + 1])))
        return h1, (h2 - h1 + math.pi) % (2 * math.pi) - math.pi

    r, n = [], len(vertices)
    for i, (x, y, radio, d) in enumerate(vertices):
        if 0 < i < n - 1:
            h1, giro = giro_en(vertices, i)
        else:
            a, b = vertices[max(i - 1, 0)], vertices[min(i + 1, n - 1)]
            h1, giro = math.atan2(b[0] - a[0], b[1] - a[1]), 0.0
        h, k = h1 + giro / 2, d * lado / math.cos(giro / 2)
        r.append((x + k * math.cos(h), y - k * math.sin(h), radio and radio - math.copysign(d * lado, giro)))
    tangente = [0.0] * n   # lo que ocupa cada curva cerrada a cada lado de su vértice
    for i in range(1, n - 1):
        if r[i][2] and r[i][2] < suave:
            tangente[i] = r[i][2] * math.tan(abs(giro_en(r, i)[1]) / 2)
    sale = [r[0][:2]]
    for i in range(1, n - 1):
        radio = r[i][2]
        if not tangente[i]:
            cabe = min(math.dist(r[i][:2], r[j][:2]) - tangente[j] if tangente[j] else 0.49 * math.dist(r[i][:2], r[j][:2]) for j in (i - 1, i + 1))
            g = abs(giro_en(r, i)[1])
            radio = min(radio or maximo, 0.98 * cabe / math.tan(g / 2)) if g > 1e-6 else 0
        sale.append((*r[i][:2], radio))
    return sale + [r[-1][:2]]
