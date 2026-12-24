"""Túneles y salas abovedados. Se ejecuta dentro de Blender.

Un perfil es una lista de puntos (x, z) de izquierda a derecha con el contorno superior; debajo llega hasta el piso.
"""
import math

import piezas
from malla import RIEL, Malla
from mathutils import Vector
from tunel import HOLGURA, SUELO, TECHO, marcos

ARRANQUE, CLAVE = 2.95, 5.30   # sobre el riel: donde nace la bóveda del túnel y su punto más alto (supuestos, según fotos)


def arco(x0, x1, arranque, clave, n=12):
    """Media elipse entre dos paredes."""
    c, w = (x0 + x1) / 2, (x1 - x0) / 2
    return [(c - w * math.cos(math.pi * i / n), arranque + (clave - arranque) * math.sin(math.pi * i / n)) for i in range(n + 1)]


def _alto(perfiles, x):
    r = None
    for p in perfiles:
        for (a, h), (b, k) in zip(p, p[1:]):
            if a <= x <= b and b > a:
                z = h + (k - h) * (x - a) / (b - a)
                r = z if r is None else max(r, z)
    return r


def tapa(m, punto, afuera, hueco, piso, sentido, material, paso=2.5):
    """Pared que cierra lo que sobra entre dos contornos. punto(x, z) da el lugar; sentido +1 si se mira hacia adelante."""
    xs = sorted({round(q[0], 4) for p in (*afuera, *hueco) for q in p})
    for a, b in zip(xs, xs[1:]):
        if b - a < 1e-3:
            continue
        e = min(1e-3, (b - a) / 4)
        t0, t1, h0, h1 = _alto(afuera, a + e), _alto(afuera, b - e), _alto(hueco, a + e), _alto(hueco, b - e)
        if t0 is None:
            continue
        h0, h1 = (piso, piso) if h0 is None else (h0, h1)
        if t0 <= h0 + 1e-3 and t1 <= h1 + 1e-3:
            continue
        q = [(a, min(h0, t0)), (b, min(h1, t1)), (b, t1), (a, t0)][::sentido]
        m.cara([punto(*p) for p in q], [(p[0] / paso, p[1] / paso) for p in q], material)


def boca(m, y, s, sala, tunel, piso, material, hormigon="TunnelConcrete", fondo=0.6):
    """Extremo de una estación: la pared vista desde la sala, la vista desde el túnel y el canto del hueco, que entra un poco en el túnel."""
    P = lambda x, z: (x, y, z)
    tapa(m, P, sala, tunel, piso, s, material)
    tapa(m, P, tunel, sala, piso, -s, hormigon)
    for p in tunel:
        p = [(p[0][0], piso), *p, (p[-1][0], piso)]
        for (a, h), (b, k) in zip(p, p[1:]):
            q = [(a, y, h), (b, y, k), (b, y + s * fondo, k), (a, y + s * fondo, h)][::-s]
            m.cara(q, [(0, 0), (1, 0), (1, 0.12), (0, 0.12)][::-s], hormigon)


def perfil_tunel(w, sobre_riel=True, n=12):
    """Contorno del túnel de medio ancho w, en alturas sobre el riel o sobre el piso del coche."""
    d = 0 if sobre_riel else RIEL
    return arco(-w, w, ARRANQUE - d, CLAVE - d, n)


def luz_boveda(centro, n, material):
    return 0.5 if n.z > 0.5 else 0.75 - 0.2 * max(0.0, -n.z)


def tunel_abovedado(via1, via2, desde, hasta, plano=None, equipo=None):
    """Un trozo de túnel. plano: extremo (0 comienzo, 1 final) donde sigue un túnel de techo plano. Devuelve (malla, ancla).

    equipo: {"hormigon", "balasto", "piezas"}. Con él, la imagen del hormigón cubre medio perfil (v = 0 en el piso y 1 en la
    clave, 5 m a lo largo) y las paredes llevan las piezas del .blend: ménsulas con cables, luminarias y cajas de empalme.
    """
    f = marcos(via1, via2, desde, hasta)
    ancla = f[len(f) // 2]["medio"]
    m, H, BAL = Malla(ancla), "TunnelConcrete", "PdmBallast"
    if equipo:
        H, BAL = equipo["hormigon"], equipo["balasto"]
        pieza = lambda nombre: piezas.cargar(equipo["piezas"], nombre)
    secciones = []
    for q in f:
        c, w = [(q["izq"][k] + q["der"][k]) / 2 for k in (0, 1)], math.dist(q["izq"], q["der"]) / 2
        t = [(q["der"][k] - q["izq"][k]) / (2 * w) for k in (0, 1)]
        borde = [(-w, SUELO), *perfil_tunel(w), (w, SUELO)]
        largo = [0.0]
        for a, b in zip(borde, borde[1:]):
            largo.append(largo[-1] + math.dist(a, b) / 2.5)
        if equipo:   # de 0 en un piso a 1 en la clave y de vuelta a 0
            largo = [1 - abs(2 * x / largo[-1] - 1) for x in largo]
        secciones.append((q, c, t, w, borde, largo))
    P = lambda s, x, z: (s[1][0] + s[2][0] * x, s[1][1] + s[2][1] * x, z)
    for i, (a, b) in enumerate(zip(secciones, secciones[1:])):
        u0, u1 = a[0]["s"] / 2.5, b[0]["s"] / 2.5
        if equipo:
            u0, u1 = a[0]["s"] / 5.0, b[0]["s"] / 5.0
        for j in range(len(a[4]) - 1):
            (xa, za), (ya, wa), (xb, zb), (yb, wb) = a[4][j], a[4][j + 1], b[4][j], b[4][j + 1]
            m.cara([P(b, xb, zb), P(b, yb, wb), P(a, ya, wa), P(a, xa, za)],
                   [(u1, b[5][j]), (u1, b[5][j + 1]), (u0, a[5][j + 1]), (u0, a[5][j])], H)
        m.cara([P(a, a[3], SUELO), P(b, b[3], SUELO), P(b, -b[3], SUELO), P(a, -a[3], SUELO)],
               [(2 * a[3] / 2.5, a[0]["s"] / 2.5), (2 * b[3] / 2.5, b[0]["s"] / 2.5), (0, b[0]["s"] / 2.5), (0, a[0]["s"] / 2.5)], BAL)
        for lado, base, rumbo in ((1, "izq", "rumbo"), (-1, "der", "rumbo2")) if equipo else ():
            pa, pb = a[0][base], b[0][base]
            medio, h = [(pa[k] + pb[k]) / 2 for k in (0, 1)], math.atan2(pb[0] - pa[0], pb[1] - pa[1])
            n = int(round(a[0]["s"] / 2.5))
            piezas.poner(m, pieza("Mensula"), medio, h, lado < 0)   # entre dos anillos
            piezas.poner(m, pieza("Cables"), medio, h, lado < 0, math.dist(pa, pb) / 2.5)
            if n % 6 == (0 if lado > 0 else 3):   # una luminaria cada 15 m de cada lado, alternadas
                piezas.poner(m, pieza("Luminaria"), medio, h, lado < 0)
            if n % 20 == (10 if lado > 0 else 0):  # una caja de empalme cada 50 m
                piezas.poner(m, pieza("Caja"), medio, h, lado < 0)
        for lado, base, rumbo in ((1, "izq", "rumbo"), (-1, "der", "rumbo2")) if not equipo else ():
            medio = [(a[0][base][k] + b[0][base][k]) / 2 for k in (0, 1)]
            li = math.dist(a[0][base], b[0][base]) / 2 + 0.01
            for z, r in ((1.75, 0.030), (1.90, 0.024), (2.45, 0.034)):   # cables sobre las paredes
                m.caja(medio, a[0][rumbo], (lado * 0.05, lado * (0.05 + 2 * r)), (-li, li), (z - r, z + r), "TunnelCable")
            if int(a[0]["s"] / 2.5) % 6 == (0 if lado > 0 else 3):   # una lámpara cada 15 m de cada lado
                m.caja(medio, a[0][rumbo], (lado * 0.10, lado * 0.20), (-0.60, 0.60), (2.62, 2.70), "StationLightGlass")
        if i % 2 == 0:   # anillo del revestimiento
            sale = 0.09
            adentro = lambda q, x, z: (x - math.copysign(min(sale, abs(x)), x), z - (sale if z > ARRANQUE + 1.2 else 0))
            hs = math.sin(a[0]["rumbo"]) * 0.15, math.cos(a[0]["rumbo"]) * 0.15
            for j in range(len(a[4]) - 1):
                p, q = a[4][j], a[4][j + 1]
                pi, qi = adentro(a, *p), adentro(a, *q)
                corre = lambda v, k: (v[0] + k * hs[0], v[1] + k * hs[1], v[2])
                A, B, Ai, Bi = P(a, *p), P(a, *q), P(a, *pi), P(a, *qi)
                uv = [(0, a[5][j]), (0, a[5][j + 1]), (0.12, a[5][j + 1]), (0.12, a[5][j])]
                m.cara([corre(Ai, 1), corre(Bi, 1), corre(Bi, -1), corre(Ai, -1)], uv, H)
                m.cara([corre(A, -1), corre(Ai, -1), corre(Bi, -1), corre(B, -1)], [uv[0], uv[3], uv[2], uv[1]], H)
                m.cara([corre(B, 1), corre(Bi, 1), corre(Ai, 1), corre(A, 1)], [uv[1], uv[2], uv[3], uv[0]], H)
    esquinas = [Vector((*(v - o for v, o in zip(P(s, x * s[3], 0)[:2], ancla)), z)) for s in secciones
                for x, z in ((-0.93, SUELO + 0.1), (0.93, SUELO + 0.1), (-0.93, 2.4), (0.93, 2.4), (-0.5, 4.2), (0.5, 4.2))]
    m.en_corte(lambda c: [p for p in esquinas if (p - c).length < 14] or esquinas)
    # Las tapas van después del corte: una de ellas mira hacia el túnel vecino.
    if plano is not None:
        s, k = secciones[-1 if plano else 0], 1 if plano else -1
        recto, curvo = [[(-s[3], TECHO), (s[3], TECHO)]], [perfil_tunel(s[3])]
        tapa(m, lambda x, z: P(s, x, z), curvo, recto, SUELO, k, H)
        tapa(m, lambda x, z: P(s, x, z), recto, curvo, SUELO, -k, H)
    return m, ancla
