"""Estaciones de la línea C, armadas desde su corte transversal según fotos de referencia (fuentes/fotos/linea_c).

Marco de cada estación: X = derecha mirando a Constitución (oeste), Y = adelante, Z = 0 en el piso del coche.
"""
import math

import moderno
import pintura
import piezas
from boveda import arco, boca, perfil_tunel
from estacion import AVISO, BORDE, FONDO, HOLGURA, PISO, RAIL, Estacion
from malla import RIEL, iluminar
from mathutils import Matrix, Vector
from planta import rango
from sba import unity

CLARO, OSCURO = (0.92, 0.92, 0.90), (0.10, 0.11, 0.16)
ROSA, GRIS = ((0.84, 0.81, 0.74), (0.72, 0.48, 0.42)), ((0.82, 0.80, 0.74), (0.46, 0.50, 0.56))
# cielo: color de la bóveda. murales: centro de cada mural sobre el andén (los de la vía 2, espejados). piso: color y triángulos.
ESTILOS = {
    "Retiro": {"cielo": (0.44, 0.47, 0.44), "piso": ((0.76, 0.76, 0.68), (0.56, 0.58, 0.56)), "columna": (0.4, 0.4, 0.4)},
    "GeneralSanMartin": {"cielo": (0.80, 0.80, 0.78), "piso": GRIS, "murales": (-38, -20, 20, 38), "corto": "Gral. San Martín"},
    "Lavalle": {"cielo": (0.09, 0.12, 0.30), "piso": ROSA, "murales": (-34, -17, 17, 34)},
    "DiagonalNorte": {"cielo": CLARO, "piso": GRIS, "murales": (-22, 24)},
    "AvenidaDeMayo": {"cielo": CLARO, "piso": ROSA, "corto": "Av. de Mayo"},
    "Moreno": {"cielo": (0.16, 0.16, 0.20), "piso": ROSA, "murales": (-32, 30)},
    "Independencia": {"cielo": (0.42, 0.42, 0.43), "piso": ROSA},
    "SanJuan": {"cielo": OSCURO, "piso": GRIS, "murales": (-34, -14, 26)},
    "Constitucion": {"cielo": (0.24, 0.25, 0.25), "piso": GRIS},
}
for _e in ESTILOS.values():
    _e.setdefault("columna", (0.5, 0.5, 0.5))

# Pared curva: cuánto se adelanta hacia el andén a cada altura. Hasta el último punto va el azulejo.
PARED = [(0.0, PISO), (0.0, 0.95), (0.08, 1.55), (0.25, 2.10), (0.40, 2.45)]
ANCHO, ACCESO, ALTO_ACCESO = 3.9, 2.2, 2.45
PLANO = 3.75            # techo de las cabeceras
VESTIBULO = 13.0        # fondo del vestíbulo detrás de los paragolpes


class Sala(Estacion):
    def __init__(self, est, materiales):
        super().__init__(est, ESTILOS[est["id"]], materiales, *rango(est))
        pintura.pintar(moderno.Pintor(materiales.carpeta + "/propias", unity.cargar("build_station.py")), est, self.estilo)
        self.cielo, self.clave = "MCielo" + self.id, {1: "2", -1: "1"}
        self.bocas, self.topes = [], []   # van después del corte: tienen caras que solo se ven desde el túnel
        pintura.materiales_tunel()

    # Equipamiento modelado en Blender (rutas/linea_c/piezas.blend), en lugar de las cajas de las estaciones comunes.
    def _pieza(self, nombre, x, y, z=PISO, girar=False):
        piezas.poner(self, piezas.cargar(pintura.EQUIPO["piezas"], nombre), (x, y), 0.0, girar, z=z)

    def balasto(self, x0, x1):
        self.bloque(x0, x1, self.y0 - 0.32, self.y1 + 0.32, FONDO - 0.2, FONDO, "CBalasto", 2.5)

    def banco(self, x, y, material=None):
        self._pieza("Banco", x, y, girar=x > 0)   # el respaldo contra la pared

    def cesto(self, x, y):
        self._pieza("Cesto", x, y)

    def tope_andenes(self, V, canto):
        for y, s in ((self.y0, -1), (self.y1, 1)):
            self.topes += [(y, s, a, b, PISO, "StationConcrete") for a, b in ((canto, V + HOLGURA), (-V - HOLGURA, -canto))]

    def tira(self, s, a, b, p, q, material, uv=(0, 0, 1, 1)):
        """Franja a lo largo del andén entre los puntos p y q del corte (x hacia afuera, z), vista desde las vías."""
        u0, v0, u1, v1 = uv
        y0, y1 = (b, a) if s > 0 else (a, b)
        self.cara([(s * p[0], y0, p[1]), (s * p[0], y1, p[1]), (s * q[0], y1, q[1]), (s * q[0], y0, q[1])],
                  [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], material)

    def pared_curva(self, s, fondo, tramos):
        """tramos: [(desde, hasta, material o None, largo de la imagen o 0 si va una sola vez)]."""
        largo = [0.0]
        for p, q in zip(PARED, PARED[1:]):
            largo.append(largo[-1] + math.dist(p, q))
        for a, b, mat, mide in tramos:
            if mat is None:
                continue
            u = (0, 1) if not mide else ((a / mide, b / mide) if s < 0 else (-b / mide, -a / mide))
            for (d, z), (e, w), l0, l1 in zip(PARED, PARED[1:], largo, largo[1:]):
                self.tira(s, a, b, (fondo - d, z), (fondo - e, w), mat, (u[0], l0 / largo[-1], u[1], l1 / largo[-1]))

    def techo(self, puntos):
        """Bóveda de lado a lado; puntos de izquierda a derecha."""
        v = 0.0
        for (x0, z0), (x1, z1) in zip(puntos, puntos[1:]):
            w = v + math.dist((x0, z0), (x1, z1)) / 3
            y0, y1 = self.y0, self.y1
            self.cara([(x0, y1, z0), (x1, y1, z1), (x1, y0, z1), (x0, y0, z0)], [(y1 / 3, v), (y1 / 3, w), (y0 / 3, w), (y0 / 3, v)], self.cielo)
            v = w

    def cenefa(self, s, fondo, z=2.12, alto=0.45, dx=0.0):
        """Banda azul corrida con el nombre de la estación, algo inclinada como la pared."""
        n = max(1, round((self.y1 - self.y0) / 12))
        w = (self.y1 - self.y0) / n
        x0, x1 = fondo - 0.33 + dx, fondo - 0.47 + dx
        for i in range(n):
            a = self.y0 + i * w
            self.tira(s, a, a + w, (x0, z), (x1, z + alto), "MCenefa" + self.id + self.clave[s])
        self.tira(s, self.y0, self.y1, (x0 + 0.12, z), (x0, z), "MZocalo")

    def luminarias(self, x, z, paso=3.5, tubos=False):
        for y in self.cada(paso, 0.8):
            self._pieza("TuboLed" if tubos else "PanelLed", x, y, z)

    def afiches(self, s, fondo, y, k, n=3):
        """Avisos en marcos de pie delante de la pared."""
        x = fondo - 0.30
        for i in range(n):
            c = y + (i - (n - 1) / 2) * 1.75
            self.bloque(s * (x - 0.05), s * (x + 0.05), c - 0.84, c + 0.84, PISO + 0.62, PISO + 1.76, "MZocalo")
            self.panel((s * (x - 0.055), c, PISO + 1.19), (-s, 0), 1.58, 1.02, "MAvisos", AVISO[(k + i) % 4])
        for i in range(n + 1):
            c = y + (i - n / 2) * 1.75
            self.bloque(s * (x - 0.05), s * (x + 0.05), c - 0.04, c + 0.04, PISO, PISO + 1.95, "MZocalo")

    def placa(self, s, x, y, z=PISO + 1.62):
        self.bloque(s * x, s * (x + 0.05), y - 0.78, y + 0.78, z - 0.15, z + 0.15, "MZocalo")
        self.panel((s * (x - 0.005), y, z), (-s, 0), 1.54, 0.29, "MCartel" + self.id)

    def equipar(self, s, canto, fondo, murales, techo):
        """Lo que va sobre el andén: placas, avisos, bancos, cestos, pantallas y letreros."""
        k = "MMural"
        ocupado = [(m - 5.2, m + 5.2) for m in murales] + [(-ACCESO - 1.0, ACCESO + 1.0)]
        libre = lambda y, r: all(y + r < a or y - r > b for a, b in ocupado)
        for i, y in enumerate(self.cada(6.0, 3.0)):
            if libre(y, 2.7) and i % 3 == 0:
                self.afiches(s, fondo, y, i)
            elif libre(y, 1.0):
                self.placa(s, fondo - 0.16, y)
                self.banco(s * (fondo - 0.36), y, "MAcero")
            else:
                self.cesto(s * (fondo - 0.30), y + 0.2) if libre(y + 0.2, 0.1) else None
        for q in (-1, 1):
            y = q * (self.y1 - self.y0) * 0.27
            self.pantalla(s * (canto + 1.5), y, self.clave[s], techo=techo)
            self.letrero(s * (canto + 1.9), y * 0.35, self.clave[s], techo=techo)
        return k

    def pared_con_murales(self, s, fondo):
        """Paño de azulejos con el acceso en el medio y los murales donde van."""
        marcas = [(s * -m if s > 0 else m) for m in self.estilo.get("murales", ())]
        cortes = sorted([(m - 4.9, m + 4.9, f"MMural{i % 2}{self.id}", 0) for i, m in enumerate(marcas)] + [(-ACCESO, ACCESO, None, 0)])
        tramos, y = [], self.y0
        for c in cortes:
            tramos += [(y, c[0], "MMuro" + self.id, 6.0), c]
            y = c[1]
        self.pared_curva(s, fondo, tramos + [(y, self.y1, "MMuro" + self.id, 6.0)])
        self.acceso(s * fondo, -s, -ACCESO, ACCESO, alto=ALTO_ACCESO)
        for y, q in ((-ACCESO, 1), (ACCESO, -1)):   # jambas entre la pared curva y el acceso
            pts = [(s * (fondo - d), y, z) for d, z in PARED] + [(s * fondo, y, PARED[-1][1])]
            pts = pts if q * s < 0 else pts[::-1]
            self.cara(pts, [(abs(p[0]), p[2]) for p in pts], "MPanelGrande")
        self.bloque(s * (fondo - PARED[-1][0]), s * fondo, -ACCESO, ACCESO, ALTO_ACCESO, ALTO_ACCESO + 0.05, "MTechoCrema")
        return marcas


def _boveda(est, materiales):
    """Una bóveda sobre las dos vías y un andén a cada lado."""
    m = Sala(est, materiales)
    V = 1.80
    canto = V + BORDE
    fondo = canto + ANCHO
    m.ancho = (-fondo, fondo)
    m.balasto(-V - HOLGURA - 0.1, V + HOLGURA + 0.1)
    b, z = fondo - PARED[-1][0], PARED[-1][1]
    media = [(b, z), (b - 0.32, 3.02), (b - 0.92, 3.62), (b - 1.85, 4.20), (b - 3.15, 4.72), (b - 4.85, 5.08), (0.0, 5.20)]
    puntos = [(-x, w) for x, w in media[:-1]] + media[::-1]
    m.techo(puntos)
    piso = "MPiso" + m.id
    m.anden(canto, fondo, True, False, piso, "MTactilAmarillo")
    m.tope_andenes(V, canto)
    m.anden(-fondo, -canto, False, True, "MPisoRojo" if m.id == "DiagonalNorte" else piso, "MTactilAmarillo")
    for s in (-1, 1):
        marcas = m.pared_con_murales(s, fondo)
        m.cenefa(s, fondo)
        m.luminarias(s * (canto + 1.1), 3.15, 3.5, m.id in ("Independencia", "Moreno", "DiagonalNorte"))
        m.equipar(s, canto, fondo, marcas, 4.0)
        # Bandeja de cables sobre el borde del andén, como en las fotos.
        m.bloque(s * (canto + 0.25), s * (canto + 0.50), m.y0, m.y1, 3.42, 3.52, "MZocalo")
        m.bocas.append((m.y1 if s > 0 else m.y0, s, [[(-fondo, PARED[1][1]), *[(-fondo + d, w) for d, w in PARED[2:-1]], *puntos, *[(fondo - d, w) for d, w in PARED[2:-1][::-1]], (fondo, PARED[1][1])]],
             [perfil_tunel(V + HOLGURA, False)], FONDO - 0.2, m.cielo))
    return m


def _arcos(est, materiales):
    """Dos bóvedas, una por vía, separadas por un muro con arcos: Lavalle y Avenida de Mayo."""
    m = Sala(est, materiales)
    V, G = est["via"], 0.40            # G: medio espesor del muro
    canto = V + BORDE
    fondo = canto + 3.5
    m.ancho = (-fondo, fondo)
    m.balasto(-V - HOLGURA - 0.1, V + HOLGURA + 0.1)
    b, zb, ARRIBA = fondo - PARED[-1][0], PARED[-1][1], 2.15
    lomo = [(x, z + (x - G) / (b - G) * (zb - ARRIBA)) for x, z in arco(G, b, ARRIBA, 4.35, 12)]
    m.techo(lomo)
    m.techo([(-x, z) for x, z in lomo[::-1]])
    piso = "MPiso" + m.id
    m.anden(canto, fondo, True, False, piso, "MTactilAmarillo")
    m.anden(-fondo, -canto, False, True, piso, "MTactilAmarillo")
    m.tope_andenes(V, canto)
    m.topes += [(y, s, -G, G, ARRIBA, m.cielo) for y, s in ((m.y0, -1), (m.y1, 1))]
    VANO, UMBRAL, NACE, TOPE = 2.5, -0.35, 1.30, 1.90
    n = round((est["largo"] - 1.7) / 4.2)
    paso = (est["largo"] - 1.7) / n    # empieza y termina en un machón de 1,7 m
    vanos = [m.y0 + 1.7 + i * paso + (paso - 1.7 - VANO) / 2 for i in range(n)]
    curva = [(VANO * (1 - math.cos(math.pi * i / 8)) / 2, NACE + (TOPE - NACE) * math.sin(math.pi * i / 8)) for i in range(9)]
    for s in (-1, 1):
        a = m.y0
        for i, y in enumerate([*vanos, None]):
            fin = m.y1 if y is None else y
            m.tira_muro(s, G, a, fin, UMBRAL, 1.55, "MPilar" + m.id)
            m.tira_muro(s, G, a, fin, 1.55, ARRIBA, m.cielo)
            if y is None:
                break
            for (p, z), (q, w) in zip(curva, curva[1:]):
                pts = [(s * G, y + p, z), (s * G, y + q, w), (s * G, y + q, ARRIBA), (s * G, y + p, ARRIBA)][::s]
                m.cara(pts, [(c[1] / 3, c[2] / 3) for c in pts], m.cielo)
            a = y + VANO
        m.tira_muro(s, G, m.y0, m.y1, FONDO - 0.05, UMBRAL, "MCanto", 2.5)
        marcas = m.pared_con_murales(s, fondo)
        m.cenefa(s, fondo)
        m.luminarias(s * (canto + 0.9), 3.05, 3.5, m.id == "AvenidaDeMayo")
        m.equipar(s, canto, fondo, marcas, 3.9)
        sala = [[(-x, z) for x, z in [*lomo, *[(fondo - d, w) for d, w in PARED[1:-1][::-1]]][::-1]], [*lomo, *[(fondo - d, w) for d, w in PARED[1:-1][::-1]]]]
        m.bocas.append((m.y1 if s > 0 else m.y0, s, sala, [perfil_tunel(V + HOLGURA, False)], FONDO - 0.2, m.cielo))
    for i, y in enumerate(vanos):      # umbral, jambas y vuelta del arco
        m.cara([(-G, y, UMBRAL), (G, y, UMBRAL), (G, y + VANO, UMBRAL), (-G, y + VANO, UMBRAL)], [(0, 0), (.4, 0), (.4, 1), (0, 1)], "MCanto")
        m.panel((0, y, (UMBRAL + NACE) / 2), (0, 1), 2 * G, NACE - UMBRAL, "MPilar" + m.id, (0, 0, 0.5, 0.85))
        m.panel((0, y + VANO, (UMBRAL + NACE) / 2), (0, -1), 2 * G, NACE - UMBRAL, "MPilar" + m.id, (0, 0, 0.5, 0.85))
        for (p, z), (q, w) in zip(curva, curva[1:]):
            m.cara([(-G, y + p, z), (-G, y + q, w), (G, y + q, w), (G, y + p, z)], [(0, p / 3), (0, q / 3), (.27, q / 3), (.27, p / 3)], m.cielo)
        c = y + VANO / 2
        if i % 3 == 1:                 # cartel atravesado en el vano
            m.bloque(-0.06, 0.06, c - 0.72, c + 0.72, 0.60, 1.32, "MZocalo")
            for s in (-1, 1):
                m.panel((s * 0.065, c, 0.96), (s, 0), 1.38, 0.68, "MLetrero" + m.id + m.clave[-s])
            m.bloque(-0.03, 0.03, y, y + VANO, 0.93, 0.99, "MZocalo")
        elif i % 3 == 0:               # aviso iluminado
            m.bloque(-0.06, 0.06, c - 0.80, c + 0.80, 0.30, 1.36, "MZocalo")
            for s in (-1, 1):
                m.panel((s * 0.065, c, 0.83), (s, 0), 1.54, 1.0, "MAvisos", AVISO[(i + s) % 4])
            m.bloque(-0.03, 0.03, y, y + VANO, 0.80, 0.86, "MZocalo")
    return m


def _tira_muro(self, s, g, a, b, z0, z1, material, mide=0):
    """Cara del muro central que mira hacia el andén del lado s."""
    u = (0, 0, 1, 1) if not mide else (a / mide, z0 / mide, b / mide, z1 / mide)
    self.panel((s * g, (a + b) / 2, (z0 + z1) / 2), (s, 0), b - a, z1 - z0, material, u)


Sala.tira_muro = _tira_muro


def _cabecera(est, materiales):
    """Retiro y Constitución: andén central, dos laterales y vestíbulo detrás de los paragolpes."""
    m = Sala(est, materiales)
    V, s = est["via"], -1 if est.get("origen") else 1     # s: hacia dónde queda el vestíbulo
    K, canto, y0, y1 = V - BORDE, V + BORDE, m.y0, m.y1
    X, tren, fondo = canto + 3.8, y1 if s > 0 else y0, (y1 if s > 0 else y0) + s * VESTIBULO
    retiro, piso = m.id == "Retiro", "MPiso" + m.id
    m.ancho, m.atras = (-X, X), VESTIBULO
    m.balasto(-V - HOLGURA - 0.1, V + HOLGURA + 0.1)
    m.anden(-K, K, True, True, piso, "MTactilAmarillo")
    m.anden(canto, X, True, False, piso, "MTactilAmarillo")
    m.anden(-X, -canto, False, True, piso, "MTactilAmarillo")
    m.bloque(-X, X, tren, fondo, PISO - 0.12, PISO, piso, 1.2)
    m.bloque(-X, X, tren, tren + s * 0.25, FONDO - 0.2, PISO - 0.12, "StationConcrete", 2.0)
    # En Constitución, el final del andén y el vestíbulo están bajo el techo vidriado de 2017.
    abierto = None if retiro else (y1 - 34.0, fondo)
    a, b = (fondo, y1 + 0.3) if retiro else (y0 - 0.3, abierto[0])
    m.bloque(-X, X, a, b, PLANO, PLANO + 0.2, m.cielo, 3.0)
    n = round((b - a) / 2.5)
    for i in range(n):
        y = a + (b - a) * (i + 0.5) / n
        m.bloque(-X, X, y - 0.13, y + 0.13, PLANO - 0.32, PLANO, m.cielo, 1.5)
    for x in (-V, V):
        m.bloque(x - 0.55, x - 0.35, a, b, PLANO - 0.42, PLANO - 0.32, "MZocalo")
    for lado in (-1, 1):
        L = [(min(y0, fondo), max(y1, fondo))]
        for p, q in L:
            m.panel((lado * X, (p + q) / 2, (PISO + PLANO) / 2), (-lado, 0), q - p, PLANO - PISO, "MMuro" + m.id, (p / 6, 0, q / 6, 1.55))
        m.cenefa(lado, X, 2.35, 0.42, 0.30)
        for i, y in enumerate(m.cada(7.0, 3.5)):
            if i % 2:
                m.panel((lado * (X - 0.03), y, PISO + 1.25), (-lado, 0), 3.0, 1.0, "MAvisos", AVISO[i % 4])
                m.bloque(lado * (X - 0.025), lado * X, y - 1.56, y + 1.56, PISO + 0.70, PISO + 1.80, "MZocalo")
            else:
                m.banco(lado * (X - 0.40), y, "MAcero")
                m.cesto(lado * (X - 0.32), y + 1.6)
        for q in (0.25, 0.75):
            m.pantalla(lado * (canto + 1.7), y0 + (y1 - y0) * q, m.clave[lado], techo=PLANO)
            m.letrero(lado * (K - 1.0), y0 + (y1 - y0) * q + 6, m.clave[lado], techo=PLANO)
        for x in (canto + 1.4, K - 0.9):
            for y in m.cada(3.5, 1.0):
                if abierto and y > abierto[0]:
                    continue
                m.bloque(lado * x - 0.5, lado * x + 0.5, y - 0.75, y + 0.75, 3.02, 3.05, "MLed")
                m.bloque(lado * x - 0.6, lado * x + 0.6, y - 0.85, y + 0.85, 3.05, 3.16, "MBlanco")
        # Paragolpes y baranda azul alrededor de la fosa.
        c = lado * V
        m.bloque(c - 0.9, c + 0.9, tren - s * 0.05, tren - s * 0.25, RAIL + 0.35, RAIL + 0.90, "MRojo")
        m.bloque(c - 0.12, c + 0.12, tren - s * 0.05, tren - s * 0.20, FONDO, RAIL + 0.35, "MZocalo")
        for z in (PISO + 0.10, PISO + 0.55, PISO + 1.0):
            m.bloque(c - BORDE, c + BORDE, tren + s * 0.10, tren + s * 0.15, z, z + 0.06, "MBaranda")
        for i in range(5):
            x = c - BORDE + 2 * BORDE * i / 4
            m.bloque(x - 0.03, x + 0.03, tren + s * 0.09, tren + s * 0.16, PISO, PISO + 1.06, "MBaranda")
    for i, y in enumerate(m.cada(5.0, 2.5)):              # columnas del andén central
        alto = PLANO if not (abierto and y > abierto[0]) else None
        if alto:
            m.bloque(-0.30, 0.30, y - 0.30, y + 0.30, PISO, alto, f"MVenecitas{i // 2 % 4}" if retiro else "MGranito", 0.6)
        if i % 4 == 2:
            m.banco(0.95, y + 2.5, "MAcero")
            m.cesto(-0.9, y + 2.5)
    lugar = tren + s * 5.0                                # línea de molinetes
    m.molinetes(lugar, -K + 0.2, 6, "x")
    m.molinetes(lugar, canto + 0.6, 4, "x")
    m.molinetes(lugar, -canto - 3.2, 4, "x")
    for x0, x1 in ((K, canto + 0.4), (-canto - 0.4, -K)):
        for z in (PISO + 0.10, PISO + 1.0):
            m.bloque(x0, x1, lugar - 0.03, lugar + 0.03, z, z + 0.06, "MBaranda")
    m.panel((0, fondo, (PISO + PLANO) / 2), (0, -s), 2 * X, PLANO - PISO, "MMuro" + m.id, (0, 0, X / 3, 1.55))
    for x in (-3.4, 3.4):
        m.escalera(x, tren + s * 7.4, s, 2.4, PLANO, 18)
    m.panel((0, fondo - s * 0.03, 2.55), (0, -s), 3.2, 0.6, "MCartel" + m.id)
    for x in (-6.0, 0.0, 6.0):
        m.bloque(x - 1.2, x + 1.2, tren + s * 2.4, tren + s * 2.7, 3.10, 3.16, "MLed") if retiro else None
    if abierto:
        _techo_vidriado(m, X, *abierto)
    # El otro extremo: los túneles de las cabeceras son de techo plano.
    for a, b in ((-K, K), (canto, V + HOLGURA), (-V - HOLGURA, -canto)):
        m.topes.append((y1 if retiro else y0, 1 if retiro else -1, a, b, PISO, "StationConcrete"))
    m.testero(y1 if retiro else y0, 1 if retiro else -1, -X - 0.25, X + 0.25, [(-V - HOLGURA, V + HOLGURA)], PLANO, "MHormigon")
    return m


def _techo_vidriado(m, X, a, b):
    """Muros altos y bóveda de vidrio sobre arcos de acero."""
    BAJO, puntos = 5.2, arco(-X, X, 5.2, 7.9, 12)
    for lado in (-1, 1):
        m.panel((lado * X, (a + b) / 2, (PLANO + BAJO) / 2), (-lado, 0), b - a, BAJO - PLANO, "MPanelGrande", (a / 1.2, 0, b / 1.2, (BAJO - PLANO) / 1.2))
    v = 0.0
    for (x0, z0), (x1, z1) in zip(puntos, puntos[1:]):
        w = v + math.dist((x0, z0), (x1, z1)) / 2.4
        m.cara([(x0, b, z0), (x1, b, z1), (x1, a, z1), (x0, a, z0)], [(b / 2.4, v), (b / 2.4, w), (a / 2.4, w), (a / 2.4, v)], "MVidrio")
        v = w
    n = round((b - a) / 4)
    for i in range(n + 1):             # arcos: cara de abajo y los dos costados
        y = a + 0.15 + (b - a - 0.3) * i / n
        for (x0, z0), (x1, z1) in zip(puntos, puntos[1:]):
            for q in (-1, 1):
                pts = [(x0, y + q * 0.10, z0 - 0.35), (x1, y + q * 0.10, z1 - 0.35), (x1, y + q * 0.10, z1), (x0, y + q * 0.10, z0)][::-q]
                m.cara(pts, [(0, 0), (1, 0), (1, 1), (0, 1)], "MGris")
            m.cara([(x0, y + 0.10, z0 - 0.35), (x1, y + 0.10, z1 - 0.35), (x1, y - 0.10, z1 - 0.35), (x0, y - 0.10, z0 - 0.35)],
                   [(0, 0), (1, 0), (1, 1), (0, 1)], "MGris")
    for y, q in ((a, 1), (b, -1)):     # frentes: hormigón hasta el arranque y vidrio en el arco
        m.panel((0, y, (PLANO + BAJO) / 2), (0, q), 2 * X, BAJO - PLANO, "MPanelGrande", (0, 0, X / 0.6, (BAJO - PLANO) / 1.2))
        for (x0, z0), (x1, z1) in zip(puntos, puntos[1:]):
            pts = [(x0, y, BAJO), (x1, y, BAJO), (x1, y, z1), (x0, y, z0)][::-q]
            m.cara(pts, [(p[0] / 2.4, p[2] / 2.4) for p in pts], "MVidrio")


def luz(centro, n, material):
    """Los andenes están bien iluminados; las bóvedas se apagan hacia la clave."""
    if "Ballast" in material or material in ("MCanto", "CBalasto"):
        return 0.45
    if material == "CHormigon":   # el foso y las bocas quedan en la sombra del andén
        return 0.55 if n.z < 0.5 else 0.5
    if "Cielo" in material:
        return 1.0 - 0.25 * abs(n.z)
    if n.z > 0.5:
        return 0.95
    return 0.7 if n.z < -0.5 else 0.9 if abs(n.x) > abs(n.y) else 0.75


def construir(est, materiales):
    """Objetos de la estación, en metros de la ruta relativos a su eje."""
    m = {"arcos": _arcos, "cabecera": _cabecera}.get(est["tipo"], _boveda)(est, materiales)
    atras = getattr(m, "atras", 0.0)
    y0, y1 = m.y0 - (atras if est.get("origen") else 0.0), m.y1 + (atras if est.get("fin") else 0.0)
    caja = [Vector((x, y, z)) for x in (*m.ancho, 0.0) for y in (y0 + 0.2, y1 - 0.2) for z in (FONDO + 0.1, 3.0)]
    m.en_corte(lambda _: caja, ("MGris",))
    for b in m.bocas:
        boca(m, *b)
    for y, s, x0, x1, z, mat in m.topes:   # el final de los andenes y del muro central
        m.panel(((x0 + x1) / 2, y, (FONDO - 0.1 + z) / 2), (0, s), x1 - x0, z - FONDO + 0.1, mat, (x0 / 2, 0, x1 / 2, (z - FONDO) / 2))
    if est["eje"].get("radio"):
        m.curvar(est["eje"]["radio"])
    m.mats = ["CHormigon" if x in ("StationConcrete", "TunnelConcrete") else x for x in m.mats]   # hormigón horneado en Blender
    o = m.fin("Estacion")
    iluminar([o], materiales, luz)
    o.data.transform(Matrix.Rotation(-est["eje"]["rumbo"], 4, "Z") @ Matrix.Translation((0, 0, RIEL)))
    return [o]
