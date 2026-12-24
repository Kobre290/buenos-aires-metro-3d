"""Túneles, envolvente negra y señales. Se ejecuta dentro de Blender.

Cada función devuelve objetos en metros locales de la ruta, relativos a un ancla: X = este, Y = norte, Z = 0 en el riel.
"""
import math
import os

import definicion as d
import moderno
import piezas
from malla import RIEL, Malla, iluminar, luz_tunel
from mathutils import Vector
from planta import en_eje, proyectar, rango
from ruta import senales
from sba import unity

SUELO, TECHO, HOLGURA = -1.05 + RIEL, 3.30 + RIEL, 1.95


def marcos(via1, via2, desde, hasta, paso=2.5):
    """Secciones del túnel cada 2,5 m sobre la vía 1: paredes izquierda y derecha y punto medio."""
    n = max(1, round((hasta - desde) / paso))
    filas = []
    for i in range(n + 1):
        s = desde + (hasta - desde) * i / n
        x, y, h = via1.en(s)
        a, b, g = via2.en(via2.cerca(x, y))
        filas.append({"s": s, "rumbo": h,
                      "izq": (x - HOLGURA * math.cos(h), y + HOLGURA * math.sin(h)),
                      "der": (a + HOLGURA * math.cos(g), b - HOLGURA * math.sin(g)),
                      "medio": ((x + a) / 2, (y + b) / 2), "rumbo2": g, "ancho": math.dist((x, y), (a, b))})
    return filas


def tunel(materiales, via1, via2, desde, hasta, sin_columnas=(), cierre=False, tabiques=(), muertas=(), fin_muertas=1, equipo=None):
    """Un trozo de túnel de hormigón. Devuelve (objeto, ancla).

    via1 == via2: túnel de una sola vía. tabiques: extremos (0 comienzo, 1 final) donde se separa en dos simples.
    muertas: tramos con las dos vías de maniobras en el medio; fin_muertas dice de qué lado están los paragolpes.
    equipo: {"hormigon", "balasto", "piezas"}, como en boveda.tunel_abovedado: las paredes llevan las piezas del .blend.
    """
    unity.cargar("build_textures.py")
    moderno.Pintor(os.path.join(materiales.carpeta, "propias"), unity.cargar("build_station.py")).generales() if muertas else None
    f = marcos(via1, via2, desde, hasta)
    ancla = f[len(f) // 2]["medio"]
    m = Malla(ancla)
    H, BAL = (equipo["hormigon"], equipo["balasto"]) if equipo else ("TunnelConcrete", "PdmBallast")
    dentro = lambda puntos, uvs, material: m.cara(puntos[::-1], uvs[::-1], material)  # la cara visible es la interior
    for a, b in zip(f, f[1:]):
        u0, u1 = a["s"] / 2.5, b["s"] / 2.5
        v0, v1 = SUELO / 2.5, TECHO / 2.5
        P = lambda q, lado, z: (*q[lado], z)
        an, bn = math.dist(a["izq"], a["der"]) / 2.5, math.dist(b["izq"], b["der"]) / 2.5
        dentro([P(a, "izq", SUELO), P(a, "izq", TECHO), P(b, "izq", TECHO), P(b, "izq", SUELO)], [(u0, v0), (u0, v1), (u1, v1), (u1, v0)], H)
        dentro([P(a, "der", SUELO), P(b, "der", SUELO), P(b, "der", TECHO), P(a, "der", TECHO)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], H)
        dentro([P(a, "izq", SUELO), P(b, "izq", SUELO), P(b, "der", SUELO), P(a, "der", SUELO)], [(0, u0), (0, u1), (bn, u1), (an, u0)], BAL)
        dentro([P(a, "izq", TECHO), P(a, "der", TECHO), P(b, "der", TECHO), P(b, "izq", TECHO)], [(0, u0), (an, u0), (bn, u1), (0, u1)], H)
        # Nervios, viga y columnas en el medio de cada vano.
        s = (a["s"] + b["s"]) / 2
        med = lambda k: ((a[k][0] + b[k][0]) / 2, (a[k][1] + b[k][1]) / 2)
        izq, der, cen, h = med("izq"), med("der"), med("medio"), (a["rumbo"] + b["rumbo"]) / 2
        ancho = math.dist(izq, der)
        m.caja(izq, a["rumbo"], (0, 0.10), (-0.18, 0.18), (SUELO, TECHO), H)
        m.caja(der, a["rumbo2"], (-0.14, 0), (-0.18, 0.18), (SUELO, TECHO), H)
        transversal = math.atan2(der[0] - izq[0], der[1] - izq[1]) - math.pi / 2
        m.caja(izq, transversal, (0, ancho), (-0.12, 0.12), (TECHO - 0.18, TECHO), H)
        largo = math.dist(a["medio"], b["medio"]) / 2 + 0.01
        if via1 is not via2 and not any(p <= s <= q for p, q in sin_columnas):
            hm = math.atan2(b["medio"][0] - a["medio"][0], b["medio"][1] - a["medio"][1])
            m.caja(cen, hm, (-0.16, 0.16), (-largo, largo), (TECHO - 0.34, TECHO - 0.181), "TunnelSteel")
            for lado in (-1, 1):
                m.caja(cen, hm, (lado * 0.11 - 0.012, lado * 0.11 + 0.012), (-0.10, 0.10), (SUELO, TECHO - 0.34), "TunnelSteel")
            m.caja(cen, hm, (-0.10, 0.10), (-0.012, 0.012), (SUELO, TECHO - 0.34), "TunnelSteel")
        if equipo:   # sobre la cara de los nervios: ménsulas con cables, luminarias y cajas de empalme
            n = int(round(a["s"] / 2.5))
            for lado, base, h, sale in ((1, izq, a["rumbo"], 0.10), (-1, der, a["rumbo2"], 0.14)):
                c, sn = math.cos(h), math.sin(h)
                lugar = (base[0] + lado * sale * c, base[1] - lado * sale * sn)
                piezas.poner(m, piezas.cargar(equipo["piezas"], "Mensula"), lugar, h, lado < 0)
                piezas.poner(m, piezas.cargar(equipo["piezas"], "Cables"), lugar, h, lado < 0, math.dist(a["izq"], b["izq"]) / 2.5)
                if n % 6 == (0 if lado > 0 else 3):
                    piezas.poner(m, piezas.cargar(equipo["piezas"], "Luminaria"), lugar, h, lado < 0)
        for z, r in ((0.94, 0.030), (1.05, 0.024), (1.62, 0.034)) if not equipo else ():  # cables sobre las paredes
            li = math.dist(a["izq"], b["izq"]) / 2 + 0.01
            ld = math.dist(a["der"], b["der"]) / 2 + 0.01
            m.caja(izq, a["rumbo"], (0.12, 0.12 + 2 * r), (-li, li), (z + RIEL - r, z + RIEL + r), "TunnelCable")
            m.caja(der, a["rumbo2"], (-0.22, -0.22 + 2 * r), (-ld, ld), (z + RIEL - r, z + RIEL + r), "TunnelCable")
        if any(p <= s <= q for p, q in muertas):   # vías de maniobras, sin conexión con la red
            hm = math.atan2(b["medio"][0] - a["medio"][0], b["medio"][1] - a["medio"][1])
            for lado in (-1, 1):
                for k in (-1, 1):
                    r = lado * d.VIA_MUERTA + k * 0.752
                    m.caja(cen, hm, (r - 0.035, r + 0.035), (-largo, largo), (SUELO, 0.0), "MRiel", 1.0)
                for dy in (-0.83, 0.0, 0.83):
                    r = lado * d.VIA_MUERTA
                    m.caja(cen, hm, (r - 1.2, r + 1.2), (dy - 0.12, dy + 0.12), (SUELO, SUELO + 0.03), "MDurmiente", 1.0)
                if not any(p <= s + sentido * 2.5 <= q for p, q in muertas for sentido in (fin_muertas,)):
                    m.caja(cen, hm, (r - 0.9, r + 0.9), (-0.1, 0.1), (0.30, 0.90), "MRojo")
                    m.caja(cen, hm, (r - 0.12, r + 0.12), (-0.08, 0.08), (SUELO, 0.30), "MZocalo")
        if int(s / 2.5) % 6 == 0 and not equipo:  # una lámpara cada 15 m
            m.caja(der, a["rumbo2"], (-0.26, -0.16), (-0.32, 0.32), (2.16 + RIEL, 2.24 + RIEL), "StationLightGlass")
    if cierre:
        q = f[-1]
        dentro([(*q["izq"], SUELO), (*q["izq"], TECHO), (*q["der"], TECHO), (*q["der"], SUELO)], [(0, 0), (0, 2), (3, 2), (3, 0)], H)
    for lado in tabiques:
        q = f[-1] if lado else f[0]
        c, s, c2, s2 = math.cos(q["rumbo"]), math.sin(q["rumbo"]), math.cos(q["rumbo2"]), math.sin(q["rumbo2"])
        a = (q["izq"][0] + 2 * HOLGURA * c, q["izq"][1] - 2 * HOLGURA * s)
        b = (q["der"][0] - 2 * HOLGURA * c2, q["der"][1] + 2 * HOLGURA * s2)
        puntos = [(*a, SUELO), (*a, TECHO), (*b, TECHO), (*b, SUELO)]
        uvs = [(0, 0), (0, 1.7), (math.dist(a, b) / 2.5, 1.7), (math.dist(a, b) / 2.5, 0)]
        m.cara(puntos[::-1] if lado else puntos, uvs[::-1] if lado else uvs, H)
        # Los túneles se abren con rumbos distintos: cierra la cuña entre el tabique y el borde del techo y del piso.
        cuna = [q["izq"], a, b, q["der"]]
        for z, material in ((TECHO - 0.005, H), (SUELO + 0.005, "PdmBallast")):
            for orden in (cuna, cuna[::-1]):
                m.cara([(*k, z) for k in orden], [((k[0] - cuna[0][0]) / 2.5, (k[1] - cuna[0][1]) / 2.5) for k in orden], material)
    esquinas = []
    for q in f:
        for lado, otro in (("izq", "der"), ("der", "izq")):
            k = 0.3 / math.dist(q[lado], q[otro])
            p = [q[lado][i] + (q[otro][i] - q[lado][i]) * k - ancla[i] for i in (0, 1)]
            esquinas += [Vector((*p, SUELO + 0.1)), Vector((*p, TECHO - 0.4))]
    m.en_corte(lambda c: [p for p in esquinas if (p - c).length < 14] or esquinas)
    if equipo:   # la imagen del hormigón cubre medio perfil abovedado: las paredes toman su parte baja y el techo, la clave
        capa, h = m.bm.loops.layers.uv["UVMap"], m.mats.index(H) if H in m.mats else -1
        for cara in m.bm.faces:
            if cara.material_index == h:
                for l in cara.loops:
                    v = 0.97 if cara.normal.z < -0.5 else min(0.97, (l.vert.co.z - SUELO) / (TECHO - SUELO) * 0.62)
                    l[capa].uv = (l[capa].uv[0] * 0.5, v)
    o = m.fin("Tunel")
    materiales.aplicar(o, luz_tunel)
    return o, ancla


SEPARAR = 11.5  # con más entrevía que esta, cada vía va en su propio túnel (salvo junto a una estación "doble")


def tuneles(v1, v2):
    """[(via_a, via_b, desde, hasta, tabiques, cierre)] sobre la vía a, fuera de las estaciones."""
    def extremos(via, est):
        eje, x = est["eje"], d.x_via(est, via.nombre)
        y0, y1 = rango(est)
        if y0 == 0:
            return 0.0, via.cerca(*en_eje(eje, x, y1))
        return via.cerca(*en_eje(eje, x, y0 - 0.3)), via.cerca(*en_eje(eje, x, y1 + 0.3))

    r = []
    for a, b in zip(d.ESTACIONES, d.ESTACIONES[1:] + [None]):
        p, q = extremos(v1, a)[1], extremos(v1, b)[0] if b else v1.largo
        if b is None:
            if not a.get("fin"):   # con "fin" la vía muere en el paragolpes, dentro de la estación
                r += [(v, v, extremos(v, a)[1], v.largo, (), True) for v in (v1, v2)]
            continue
        ancho = lambda s: math.dist(v1.en(s)[:2], v2.en(v2.cerca(*v1.en(s)[:2]))[:2])
        s, corte = p, None
        separar = 30.0 if "doble" in (a["tipo"], b["tipo"]) else SEPARAR
        junto0, junto1 = ancho(p) <= separar, ancho(q) <= separar
        if junto0 and junto1:
            r.append((v1, v2, p, q, (), False))
            continue
        while s < q and (ancho(s) > SEPARAR) != junto0:
            s += 1.0
        corte = v2.cerca(*v1.en(s)[:2])
        # Los túneles simples entran 60 cm en el doble para que no quede una ranura en la unión.
        if junto0:      # se separan
            r += [(v1, v2, p, s, (1,), False), (v1, v1, s - 0.6, q, (), False), (v2, v2, corte - 0.6, extremos(v2, b)[0], (), False)]
        else:           # se juntan
            r += [(v1, v1, p, s + 0.6, (), False), (v2, v2, extremos(v2, a)[1], corte + 0.6, (), False), (v1, v2, s, q, (0,), False)]
    return r


# Envolvente negra: un tubo muy ancho alrededor de toda la línea que tapa el cielo a las cámaras de afuera.
MEDIO_NEGRO, BAJO_NEGRO, ALTO_NEGRO, TRAMO_NEGRO = 320.0, -115.0, 130.0, 500.0


def _negro(m, puntos, hacia):
    """Cara negra que mira hacia el punto dado."""
    a, b, c = (Vector(p) for p in puntos[:3])
    if (b - a).cross(c - b).dot(Vector(hacia) - a) < 0:
        puntos = puntos[::-1]
    m.cara(puntos, [(0, 0)] * 4, "MTelon")


def secciones():
    """[(centro, derecha)] cada 500 m sobre el eje simplificado; en el quiebre, la bisectriz."""
    dirs = [Vector((b[0] - a[0], b[1] - a[1])).normalized() for a, b in zip(d.QUIEBRES, d.QUIEBRES[1:])]
    r = []
    for i, (a, b) in enumerate(zip(d.QUIEBRES, d.QUIEBRES[1:])):
        n = round(math.dist(a, b) / TRAMO_NEGRO)
        for k in range(n + (i == len(dirs) - 1)):
            u = dirs[i]
            if k == 0 and i:
                u = (dirs[i - 1] + dirs[i]).normalized()
            esc = 1 / u.dot(dirs[i])
            r.append((Vector(a).lerp(Vector(b), k / n), Vector((u.y, -u.x)) * esc))
    return r


def _pintar_negro(materiales, m, nombre):
    unity.cargar("build_textures.py")
    moderno.Pintor(os.path.join(materiales.carpeta, "propias"), unity.cargar("build_station.py")).generales()
    return iluminar([m.fin(nombre)], materiales, luz_tunel)[0]


def envolvente(materiales, i):
    s = secciones()
    (a, da), (b, db) = s[i], s[i + 1]
    c = (a + b) / 2
    m = Malla(c)
    P = lambda p, q, lado, z: (*(p + q * lado * MEDIO_NEGRO), z)
    eje = (*c, 0.0)
    for z in (BAJO_NEGRO, ALTO_NEGRO):
        _negro(m, [P(a, da, -1, z), P(a, da, 1, z), P(b, db, 1, z), P(b, db, -1, z)], eje)
    for lado in (-1, 1):
        _negro(m, [P(a, da, lado, BAJO_NEGRO), P(b, db, lado, BAJO_NEGRO), P(b, db, lado, ALTO_NEGRO), P(a, da, lado, ALTO_NEGRO)], eje)
    for es, p, q in ((i == 0, a, da), (i == len(s) - 2, b, db)):
        if es:
            _negro(m, [P(p, q, -1, BAJO_NEGRO), P(p, q, 1, BAJO_NEGRO), P(p, q, 1, ALTO_NEGRO), P(p, q, -1, ALTO_NEGRO)], eje)
    return _pintar_negro(materiales, m, "Envolvente"), c


def telon(materiales, v1, v2, s):
    """Pared negra a través de la envolvente, con un hueco para el túnel. De cerca desaparece (ver "lejos" en la exportación)."""
    x, y, _ = v1.en(s)
    p = Vector((x, y))
    k = min(range(len(d.QUIEBRES) - 1), key=lambda k: math.dist((x, y), proyectar((x, y), d.QUIEBRES[k:k + 2])))
    a, b = Vector(d.QUIEBRES[k]), Vector(d.QUIEBRES[k + 1])
    u = (b - a).normalized()
    der, c = Vector((u.y, -u.x)), a + u * (p - a).dot(u)
    cruces = []   # dónde cruza cada vía el plano del telón
    for v in (v1, v2):
        q = v.cerca(x, y)
        q = min((q + i * 0.5 for i in range(-120, 121)), key=lambda t: abs((Vector(v.en(t)[:2]) - c).dot(u)))
        cruces.append((Vector(v.en(q)[:2]) - c).dot(der))
    h0, h1, z0, z1 = min(cruces) - 4, max(cruces) + 4, SUELO - 1, TECHO + 1
    lejos, cerca = Malla(p), Malla(p)
    for x0, x1, w0, w1 in ((-MEDIO_NEGRO, h0, BAJO_NEGRO, ALTO_NEGRO), (h1, MEDIO_NEGRO, BAJO_NEGRO, ALTO_NEGRO), (h0, h1, BAJO_NEGRO, z0), (h0, h1, z1, ALTO_NEGRO)):
        for lado in (-1, 1):
            _negro(lejos, [(*(c + der * x0), w0), (*(c + der * x1), w0), (*(c + der * x1), w1), (*(c + der * x0), w1)], (*(c + u * lado), 0.0))
    cerca.cara([(x, y, -50.0), (x + 0.01, y, -50.0), (x, y + 0.01, -50.0)], [(0, 0)] * 3, "MTelon")   # el nivel cercano no puede estar vacío
    a, b = _pintar_negro(materiales, cerca, "Cerca"), _pintar_negro(materiales, lejos, "Lejos")
    b["lejos"] = True
    return [a, b], p


def senal(materiales):
    """Caja de tres luces contra la pared. La cara mira hacia -Y, al tren que llega; las luces las dibuja el simulador."""
    unity.cargar("build_textures.py")
    moderno.Pintor(os.path.join(materiales.carpeta, "propias"), unity.cargar("build_station.py")).generales()
    m, z = Malla(), senales.ALTURA
    m.bloque(-0.15, 0.15, -0.12, 0.10, z - 0.45, z + 0.45, "MCaja")
    m.bloque(-0.23, -0.10, -0.04, 0.04, z - 0.30, z + 0.30, "MCaja")   # soporte a la pared
    for dz, _ in senales.LUCES:
        m.bloque(-0.11, 0.11, -0.22, -0.12, z + dz + 0.10, z + dz + 0.115, "MCaja")  # visera
        m.panel((0, -0.125, z + dz), (0, -1), 0.17, 0.17, "MNegro")
    return iluminar([m.fin("Senal")], materiales, luz_tunel), (0, 0)
