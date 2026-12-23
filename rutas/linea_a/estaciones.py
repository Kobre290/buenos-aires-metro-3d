"""Estaciones de la línea A, armadas desde su corte transversal según fotos de referencia.

Marco de cada estación: X = derecha mirando a San Pedrito (norte), Y = adelante, Z = 0 en el piso del coche.
"""
from mathutils import Matrix, Vector

import definicion as d
from estacion import (AVISO, BORDE, CIELO, FONDO, HOLGURA, NAVE, PISO, RAIL, TOPE, VESTIBULO, Estacion)
from malla import RIEL, iluminar, luz_estacion, luz_nave

# columna y filete: colores leídos de las fotos. cuadros: arte, avisos o vacio. chapa: nombre enlozado en la pared.
ESTILOS = {
    "PlazaDeMayo": {"columna": (0.36, 0.55, 0.56), "filete": (0.52, 0.62, 0.68), "cuadros": "avisos"},
    "Peru": {"columna": (0.66, 0.29, 0.14), "filete": (0.62, 0.26, 0.13), "cuadros": "arte", "paleta": 0, "chapa": True, "altura": "500", "faroles": True},
    "Piedras": {"columna": (0.08, 0.28, 0.19), "filete": (0.06, 0.22, 0.14), "cuadros": "arte", "paleta": 5, "chapa": True, "altura": "800"},
    "Lima": {"columna": (0.60, 0.64, 0.66), "filete": (0.52, 0.54, 0.58), "cuadros": "arte", "paleta": 1, "chapa": True, "altura": "1100"},
    "SaenzPena": {"columna": (0.10, 0.12, 0.34), "filete": (0.07, 0.08, 0.17), "cuadros": "arte", "chapa": True, "altura": "1400"},
    "Congreso": {"columna": (0.44, 0.11, 0.20), "filete": (0.36, 0.09, 0.15), "cuadros": "arte", "paleta": 1, "chapa": True, "negro": True, "vitrina": True},
    "Pasco": {"columna": (0.14, 0.38, 0.26), "filete": (0.13, 0.34, 0.22), "cuadros": "avisos", "chapa": True, "altura": "2200", "negro": True},
    "Alberti": {"columna": (0.26, 0.12, 0.09), "filete": (0.24, 0.10, 0.07), "cuadros": "avisos", "chapa": True, "altura": "2400", "negro": True},
    "PlazaMiserere": {"columna": (0.22, 0.42, 0.30), "filete": (0.17, 0.20, 0.56), "cuadros": "arte", "paleta": 2},
    "Loria": {"columna": (0.30, 0.30, 0.31), "filete": (0.62, 0.32, 0.12), "cuadros": "arte", "paleta": 3, "chapa": True, "altura": "3400",
              "negro": True, "medio": True},
    "CastroBarros": {"columna": (0.22, 0.28, 0.32), "filete": (0.07, 0.13, 0.11), "cuadros": "avisos", "chapa": True, "altura": "3900",
                     "negro": True, "medio": True},
    "RioDeJaneiro": {"columna": (0.22, 0.25, 0.22), "filete": (0.46, 0.48, 0.49), "cuadros": "arte", "paleta": 6, "chapa": True,
                     "negro": True, "medio": True, "publicidad": True},
    "Acoyte": {"columna": (0.36, 0.38, 0.43), "filete": (0.06, 0.07, 0.14), "cuadros": "avisos", "chapa": True, "altura": "4900",
               "negro": True, "medio": True},
    "PrimeraJunta": {"columna": (0.14, 0.20, 0.23), "filete": (0.38, 0.10, 0.14), "cuadros": "avisos"},
    # Las de 2008 y 2013: bandas de la pared (hasta qué altura, color), color de la pared del vestíbulo alto y mural del extremo.
    "Puan": {"columna": (0.60, 0.61, 0.62), "vestibulo": (0.80, 0.64, 0.24),
             "bandas": ((2.75, (0.80, 0.77, 0.69)), (3.25, (0.13, 0.22, 0.42)), (9, (0.44, 0.44, 0.44)))},
    "Carabobo": {"columna": (0.60, 0.61, 0.62), "vestibulo": (0.14, 0.24, 0.50), "mural": 7,
                 "bandas": ((2.75, (0.34, 0.42, 0.37)), (3.25, (0.14, 0.22, 0.42)), (9, (0.46, 0.47, 0.46)))},
    "SanJoseDeFlores": {"columna": (0.60, 0.61, 0.62), "vestibulo": (0.13, 0.20, 0.42), "mural": 8, "corto": "S. J. de Flores", "laminas": True,
                        "bandas": ((2.75, (0.78, 0.66, 0.47)), (3.25, (0.11, 0.17, 0.33)), (9, (0.40, 0.41, 0.42)))},
    "SanPedrito": {"columna": (0.60, 0.61, 0.62), "vestibulo": (0.42, 0.30, 0.46),
                   "bandas": ((-0.35, (0.12, 0.24, 0.46)), (0.55, (0.44, 0.45, 0.46)), (2.45, (0.76, 0.56, 0.37)), (3.25, (0.12, 0.22, 0.46)), (9, (0.44, 0.45, 0.45)))},
}


def _lateral(est, materiales):
    """Dos vías juntas y un andén a cada lado (o uno solo: Pasco y Alberti)."""
    medio, V = est["largo"] / 2, d.VIA
    m = Estacion(est, ESTILOS[est["id"]], materiales, -medio, medio)
    canto, fondo = V + BORDE, V + BORDE + 3.9
    lados = {"lateral": (-1, 1), "norte": (1,), "sur": (-1,)}[est["tipo"]]
    m.balasto(-V - HOLGURA, V + HOLGURA)
    a, b = (-fondo if -1 in lados else -V - HOLGURA), (fondo if 1 in lados else V + HOLGURA)
    m.ancho = (a, b)   # el interior, de pared a pared
    nueva = "filete" not in m.estilo
    m.nave(a, b, [(s * (fondo - 0.95), 1.7) for s in lados]) if nueva else m.bovedillas(m.franjas(a, b, (-V, V), 1.5))
    if m.estilo.get("medio"):   # desde Loria, las columnas van entre las vías
        m.bloque(-0.30, 0.30, -medio - 0.3, medio + 0.3, FONDO, FONDO + 0.22, "StationConcrete", 2.0)
        for i, y in enumerate(m.cada(5.0, 1.0)):
            m.columna(0, y, CIELO - 0.25, FONDO + 0.22, 0.24)
            if m.estilo.get("publicidad") and i % 2:   # avisos iluminados entre columnas
                m.bloque(-0.07, 0.07, y + 1.6, y + 3.3, 0.35, 1.55, "MZocalo")
                for q in (-1, 1):
                    m.bloque(-0.04, 0.04, y + 2.45 + q * 0.7 - 0.04, y + 2.45 + q * 0.7 + 0.04, FONDO + 0.22, 0.35, "MZocalo")
                    m.panel((q * 0.075, y + 2.45, 0.95), (q, 0), 1.58, 1.08, "MAvisos", AVISO[(i + (q > 0)) % 4])
        m.viga(0)
    for s in (-1, 1):
        if s not in lados:   # del otro lado, pared con los mismos marcos pero sin andén
            m.pared(s * (V + HOLGURA), -s, abajo=PISO - 0.35)
            continue
        (m.anden_nuevo if nueva else m.anden)(*((canto, fondo, True, False) if s > 0 else (-fondo, -canto, False, True)))
        n, clave = -s, "2" if s > 0 else "1"
        if nueva:
            m.pared_nueva(s * fondo, n, carteles=[(y, clave) for y in (-44, -14, 0, 14, 44)])
            m.tubo(s * (canto + 0.55), 2.95)
            for y in m.cada(10.0, 2.0):
                m.bloque(s * (canto + 0.54), s * (canto + 0.56), y - 0.01, y + 0.01, 3.05, 3.46 if abs(y) < VESTIBULO else NAVE, "MZocalo")
            for i, y in enumerate((-37, -8, 7, 37)):
                m.luminoso(s * (canto + 2.3), y, i)
                m.banco(s * (fondo - 0.45), y + 3 if abs(y) < 20 else y * 1.1, "MAcero")
            for q in (-1, 1):   # frente al vestíbulo, salida y destino
                m.letrero(s * (canto + 1.9), q * (VESTIBULO - 3), clave, techo=3.46)
                m.pantalla(s * (canto + 1.9), q * 10, clave, techo=3.46)
                m.cesto(s * (fondo - 0.35), q * 17)
                if m.estilo.get("laminas"):   # pinturas altas sobre la placa gris
                    for y in (26, 34, 42):
                        m.panel((s * (fondo - 0.02), q * y, 4.9), (n, 0), 3.0, 2.4, "MMural" + m.id)
        else:
            corte = (-3.2, 3.2)
            m.pared(s * fondo, n, -medio, corte[0])
            m.pared(s * fondo, n, corte[1], medio)
            m.acceso(s * fondo, n, *corte)
            if not m.estilo.get("medio"):
                m.hilera(s * (canto + 1.25))
            m.tubo(s * (canto + 0.75))
            m.faroles(s * (canto + 2.5)) if m.estilo.get("faroles") else m.tubos(s * (canto + 2.6))
        for y in () if nueva else (-medio * 0.55, medio * 0.45):
            m.pantalla(s * (canto + 2.2), y, clave)
            m.letrero(s * (canto + 2.2), y + 12, clave)
        if m.estilo.get("vitrina") and s < 0:
            m.vitrina(-fondo + 0.35, -fondo + 1.95, 14.0, 20.4)
        for y in () if nueva else (-medio * 0.8, -medio * 0.28, medio * 0.24, medio * 0.75):
            m.banda(s * (canto + 1.55), y)
            m.cesto(s * (fondo - 0.35), y + 3.1)
    for s in (-1, 1):
        m.testero(s * medio, s, a - 0.25, b + 0.25, [(-V - HOLGURA, V + HOLGURA)], NAVE if nueva else CIELO + 0.3,
                  "MBanda%s2" % m.id if nueva else "MAzulejo")
        m.mural(s * medio, s, 2 * (V + HOLGURA))
    return m


def _doble(est, materiales):
    """Primera Junta: dos andenes centrales, cuatro vías y columnas entre las dos del medio."""
    medio, V, C = est["largo"] / 2, est["via"], d.VIA_MUERTA
    m = Estacion(est, ESTILOS[est["id"]], materiales, -medio, medio)
    X = V + HOLGURA
    m.ancho = (-X, X)
    m.balasto(-X, X)
    m.bovedillas(m.franjas(-X, X, (-V, -C, C, V), 0.9))
    m.bloque(-0.45, 0.45, -medio - 0.3, medio + 0.3, FONDO, FONDO + 0.30, "StationConcrete", 2.0)
    for y in m.cada(5.0, 1.0):
        m.columna(0, y, CIELO - 0.25, FONDO + 0.30, 0.30)
    m.viga(0)
    esc = (-8.0, 8.0)
    for s in (-1, 1):
        a, b = sorted((s * (C + BORDE), s * (V - BORDE)))
        m.anden(a, b, True, True)
        c = (a + b) / 2
        m.via_muerta(s * C)
        m.hilera(c, saltar=(esc,))
        m.tubo(s * (C + BORDE + 0.8))
        m.tubo(s * (V - BORDE - 0.8))
        m.escalera(c, -1.2, -1)
        m.escalera(c, 1.2, 1)
        m.pared(s * X, -s, abajo=PISO - 0.2, cuadros=False)
        for i in range(8):   # caños verdes sobre la pared exterior
            z = PISO + 1.05 + i * 0.13
            m.bloque(s * (X - 0.05), s * (X - 0.12), -medio, medio, z, z + 0.07, "MCano")
        clave = "2" if s > 0 else "1"
        for y in (-medio * 0.62, medio * 0.62):
            m.pantalla(c + s * 1.0, y, clave)
            m.letrero(c + s * 1.0, y * 0.45, clave)
        for y in (-medio * 0.82, -medio * 0.42, medio * 0.36, medio * 0.78):
            m.banda(c, y, piezas=3)
        for y in (-medio * 0.72, -medio * 0.3, medio * 0.26, medio * 0.7):
            m.banco(c, y + 1.4)
            m.cesto(c, y - 1.4)
        m.testero(s * medio, s, -X - 0.25, X + 0.25, [(-X, X)], CIELO + 0.3)
    return m


def _miserere(est, materiales):
    """Una sola nave: andén a San Pedrito, dos vías del Sarmiento, andén central, vía auxiliar, vía 2 y andén lateral."""
    medio, A, B = est["largo"] / 2, est["x"]["VIA1"], est["x"]["VIA2"]
    m = Estacion(est, ESTILOS[est["id"]], materiales, -medio, medio)
    S1, S2, aux, norte = -4.3, 0.5, B - 3.35, B + BORDE + 4.4   # Sarmiento, vía auxiliar y pared norte
    ancha = 1.60                                               # del eje del Sarmiento al andén: coches más anchos
    alto = 4.70
    izq = A - HOLGURA
    m.ancho = (izq, norte)
    m.balasto(izq, norte)
    m.losa(izq, norte, alto, "MTechoNegro")
    for y in m.cada(5.0, 1.0):   # vigas de hierro de lado a lado
        m.bloque(izq, norte, y - 0.14, y + 0.14, alto - 0.55, alto - 0.50, "MVigaOscura")
        m.bloque(izq, norte, y - 0.03, y + 0.03, alto - 0.50, alto, "MVigaOscura")
    sur, isla = (A + BORDE, S1 - ancha), (S2 + ancha, aux - BORDE)
    m.anden(*sur, True, False)
    m.anden(*isla, True, True, franja="MPisoClaro")
    m.anden(B + BORDE, norte, True, False)
    m.via_muerta(S1, 1.676)
    m.via_muerta(S2, 1.676)
    m.via_muerta(aux)
    m.pared(izq, 1, abajo=PISO - 0.2, alto=alto)
    m.pared(norte, -1, -medio, -3.2, alto=alto)
    m.pared(norte, -1, 3.2, medio, alto=alto)
    m.acceso(norte, -1, -3.2, 3.2)
    m.panel((norte, 0, (CIELO + 0.3 + alto) / 2), (-1, 0), 6.4, alto - CIELO - 0.3, "MAzulejo", (0, 0, 5.3, 1.0))
    filas = (sur[0] + 2.7, sur[1] - 1.6, isla[0] + 1.5, isla[1] - 1.5)
    for x in filas:
        for y in m.cada(5.0, 1.0):
            m.columna(x, y, alto - 0.5, ancho=0.32)
    for x in (sur[0] + 1.2, filas[1], sum(isla) / 2 - 1.0, sum(isla) / 2 + 1.0, B + BORDE + 1.2, B + BORDE + 3.0):
        m.tubo(x, 2.95)
        for y in m.cada(10.0, 2.0):
            m.bloque(x - 0.012, x + 0.012, y - 0.012, y + 0.012, 3.05, alto, "MZocalo")
    for x, tramos in ((filas[0] + 0.6, ((-medio + 1, -20), (-12, 8), (16, medio - 1))), (sur[1] - 0.5, ((-medio, medio),)),
                      (isla[0] + 0.5, ((-medio, medio),))):
        for a, b in tramos:
            m.reja(x, a, b)
    cs, ci = (filas[0] + filas[1]) / 2, sum(isla) / 2
    for x, y, s in ((cs, -28, 1), (cs, 24, -1), (ci, -22, 1), (ci, 26, -1)):
        m.escalera(x, y, s, 2.2, alto)
    m.molinetes(filas[0] + 0.6, 8.6, 9)
    for y in (-38, -16, 5, 30):
        m.banda(sur[0] + 1.9, y, techo=alto - 0.5, piezas=3)
        m.banda(B + BORDE + 2.2, y, techo=alto - 0.5, piezas=2)
        m.banda(isla[1] - 0.95, y + 6, techo=alto - 0.5, piezas=2)
    for y in (-26, 18):
        m.pantalla(sur[0] + 1.3, y, "1", techo=alto - 0.5)
        m.pantalla(B + BORDE + 1.9, y, "2", techo=alto - 0.5)
    for y in (-35, -10, 14, 38):
        m.cesto(filas[0] - 0.5, y)
        m.cesto(norte - 0.4, y)
    for s in (-1, 1):
        m.testero(s * medio, s, izq - 0.25, norte + 0.25, [(v - HOLGURA, v + HOLGURA) for v in (A, B)], alto, "MAzulejo",
                  [(S1 - 1.7, S2 + 1.7), (aux - 1.7, B - HOLGURA)])
    return m


def _isla(est, materiales):
    """Andén central con una vía a cada lado: Plaza de Mayo y San Pedrito."""
    inicio = est["id"] == "PlazaDeMayo"   # su origen es el paragolpes, no el centro
    y0, y1 = (0.0, est["largo"]) if inicio else (-est["largo"] / 2, est["largo"] / 2)
    m = Estacion(est, ESTILOS[est["id"]], materiales, y0, y1)
    V, c = est["via"], (y0 + y1) / 2
    X, K, nueva = V + HOLGURA, V - BORDE, "filete" not in m.estilo
    m.ancho = (-X, X)
    m.balasto(-X, X)
    (m.anden_nuevo if nueva else m.anden)(-K, K, True, True)
    if nueva:
        m.nave(-X, X, [(-0.95, 1.7), (0.95, 1.7)])
        for a, b in ((-14.0, -4.0), (4.0, 14.0)):   # locales técnicos en el medio del andén
            m.bloque(-1.5, 1.5, a, b, PISO, 3.46, "MBanda%s2" % m.id, 2.4)
            for q in (-1, 1):
                m.panel((q * 1.52, (a + b) / 2, PISO + 1.5), (q, 0), 2.1, 1.3, "MAvisos", AVISO[q + 1])
                m.panel((q * 1.52, a + 1.2, PISO + 1.05), (q, 0), 0.95, 2.1, "MGris")
    else:
        m.bovedillas(m.franjas(-X, X, (-V, V), 1.3))
        m.hilera(0.0, saltar=((c - 7, c + 7),))
    for s in (-1, 1):
        m.pared_nueva(s * X, -s, FONDO, [(y, "2") for y in (-40, -24, -8, 8, 24, 40)]) if nueva else m.pared(s * X, -s, abajo=PISO - 0.2)
        if not nueva:
            m.tubo(s * (K - 0.8))
            m.tubos(s * (K - 1.7))
        else:
            m.tubo(s * (K - 0.55), 2.95)
            for y in m.cada(10.0, 2.0):
                m.bloque(s * (K - 0.56), s * (K - 0.54), y - 0.01, y + 0.01, 3.05, 3.46 if abs(y) < VESTIBULO else NAVE, "MZocalo")
            for y in (-44, -34, 34, 44):
                m.luminoso(s * 1.1, y, y // 10)
            for q in (-1, 1):
                m.letrero(q * 2.3, s * 17, "2", techo=3.46)
                m.pantalla(q * 2.3, s * 2, "2", techo=3.46)
                m.banco(q * 0.5, s * 39, "MAcero")
            m.cesto(0, s * 16)
            continue
        m.escalera(0, c + s * 1.2, s, 2.0)
        for f in (0.12, 0.30, 0.70, 0.88):
            y = y0 + (y1 - y0) * f
            if s > 0:
                m.banda(0.0, y)
                m.banco(0.0, y + 3.7)
                m.cesto(0.0, y - 3.7)
            else:
                for q in (-1, 1):
                    m.pantalla(q * K * 0.55, y + 5, "1" if inicio or q < 0 else "2")
                    m.letrero(q * K * 0.55, y - 2, "1" if inicio or q < 0 else "2")
    if inicio:   # paragolpes y vestíbulo cerrado detrás
        m.bloque(-X - 0.25, X + 0.25, y0 - 3.3, y0 - 3.0, FONDO - 0.2, CIELO + 0.5, "MAzulejo", 1.2)
        m.bloque(-X, X, y0 - 3.0, y0, PISO - 0.12, PISO, "MPisoClaro", 1.2)
        m.bloque(-X, X, y0 - 0.25, y0 - 0.02, FONDO - 0.2, PISO - 0.12, "StationConcrete", 2.0)
        m.bloque(-X - 0.25, X + 0.25, y0 - 3.0, y0, CIELO, CIELO + 0.2, "MTechoCrema")
        for s in (-1, 1):
            m.panel((s * X, y0 - 1.5, (PISO + CIELO) / 2), (-s, 0), 3.0, CIELO - PISO, "MAzulejo", (0, 0, 2.5, 2.6))
            m.bloque(s * V - 0.9, s * V + 0.9, y0 + 0.05, y0 + 0.25, RAIL + 0.35, RAIL + 0.95, "MRojo")
            m.bloque(s * V - 0.12, s * V + 0.12, y0 + 0.05, y0 + 0.2, FONDO, RAIL + 0.35, "MZocalo")
            a, b = sorted((s * (K + 0.02), s * X))
            m.molinetes(y0 - 1.6, -2.2 if s < 0 else 0.3, 3, "x")
            m.bloque(a, b, y0 - 0.06, y0 - 0.02, PISO + 1.0, PISO + 1.08, "MReja")
    for s, y in ((-1, y0), (1, y1)):
        if not (inicio and s < 0):
            m.testero(y, s, -X - 0.25, X + 0.25, [(-X, X)] if est is not d.ESTACIONES[-1] or s < 0 else [(-X, -V + HOLGURA), (V - HOLGURA, X)],
                      NAVE if nueva else CIELO + 0.3, "MBanda%s4" % m.id if nueva else "MAzulejo")
    return m


def construir(est, materiales):
    """Objetos de la estación, en metros de la ruta relativos a su eje."""
    fabrica = {"isla": _isla, "doble": _doble, "miserere": _miserere}.get(est["tipo"], _lateral)
    m = fabrica(est, materiales)
    atras = 3.0 if est["id"] == "PlazaDeMayo" else 0.3
    caja = [Vector((x, y, z)) for x in m.ancho for y in (m.y0 - atras, m.y1 + 0.3) for z in (FONDO + 0.1, 3.0)]
    m.en_corte(lambda _: caja, ("MGris",))   # los escalones altos se conservan
    o = m.fin("Estacion")
    iluminar([o], materiales, luz_nave if est["tipo"] == "miserere" else luz_estacion)
    o.data.transform(Matrix.Rotation(-est["eje"]["rumbo"], 4, "Z") @ Matrix.Translation((0, 0, RIEL)))
    return [o]
