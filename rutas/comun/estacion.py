"""Piezas de las estaciones: andenes, techos, paredes, columnas, carteles, escaleras y cierres.

Marco de cada estación: X = derecha mirando en el sentido de la vía 1, Y = adelante, Z = 0 en el piso del coche.
"""
import os

import moderno
from malla import RIEL, Malla
from sba import unity

PISO, FONDO, BORDE = -0.05, -1.05, 1.42   # andén, balasto y distancia de la vía al andén
NAVE, LOSA, VESTIBULO = 6.80, 4.20, 20.0   # estaciones nuevas: techo alto, piso del vestíbulo y su medio largo
ESCALON, TRAMO = 25, 0.30
CIELO = 3.12                              # cara inferior de las vigas del techo
HOLGURA, TOPE = 1.95, 3.29                # media anchura y techo del túnel, para la boca
RAIL = -RIEL
AVISO = [(0, 0, 0.5, 0.5), (0.5, 0, 1, 0.5), (0, 0.5, 0.5, 1), (0.5, 0.5, 1, 1)]


class Estacion(Malla):
    """Piezas comunes. y0..y1: extremos del andén."""

    def __init__(self, est, estilo, materiales, y0, y1):
        super().__init__()
        self.est, self.id, self.y0, self.y1 = est, est["id"], y0, y1
        self.estilo = estilo
        unity.cargar("build_textures.py")
        p = moderno.Pintor(os.path.join(materiales.carpeta, "propias"), unity.cargar("build_station.py"))
        p.generales()
        p.de_estacion(est, self.estilo)

    def cada(self, paso, margen=0.0):
        """Posiciones centradas a lo largo del andén."""
        n = max(1, int((self.y1 - self.y0 - 2 * margen) / paso))
        c = (self.y0 + self.y1) / 2
        return [c + (i - (n - 1) / 2) * paso for i in range(n)]

    # --- piso y vías -------------------------------------------------------------------------------------------
    def balasto(self, x0, x1):
        self.bloque(x0, x1, self.y0 - 0.32, self.y1 + 0.32, FONDO - 0.2, FONDO, "PdmBallast", 2.0)

    def anden(self, x0, x1, borde0=True, borde1=False, piso="MPisoClaro", franja="MTactil"):
        """Andén entre x0 y x1; borde0 y borde1 dicen qué cantos dan a una vía en uso."""
        y0, y1, a, b = self.y0, self.y1, x0, x1
        for es, x, s in ((borde0, x0, 1), (borde1, x1, -1)):
            if not es:
                continue
            self.bloque(x, x + s * 0.09, y0, y1, PISO - 0.12, PISO + 0.003, "MLinea")
            self.bloque(x + s * 0.09, x + s * 0.40, y0, y1, PISO - 0.12, PISO + 0.002, "MBorde")
            self.bloque(x + s * 0.40, x + s * 0.90, y0, y1, PISO - 0.12, PISO + 0.004, franja, 0.4)
            a, b = (x + 0.90, b) if s > 0 else (a, x - 0.90)
        self.bloque(a, b, y0, y1, PISO - 0.12, PISO, piso, 1.2)
        self.bloque(x0 + 0.05 * bool(borde0), x1 - 0.05 * bool(borde1), y0, y1, FONDO - 0.05, PISO - 0.12, "StationConcrete", 2.0)

    def via_muerta(self, x, trocha=1.435, y0=None, y1=None):
        """Vía que los trenes del recorrido no usan: rieles y durmientes sin conexión con la red."""
        y0, y1 = self.y0 - 0.3 if y0 is None else y0, self.y1 + 0.3 if y1 is None else y1
        for s in (-1, 1):
            c = x + s * (trocha / 2 + 0.035)
            self.bloque(c - 0.035, c + 0.035, y0, y1, FONDO, RAIL, "MRiel", 1.0)
        y, L = y0 + 0.3, trocha / 2 + 0.5
        while y < y1:
            self.cara([(x - L, y, FONDO + 0.03), (x + L, y, FONDO + 0.03), (x + L, y + 0.24, FONDO + 0.03), (x - L, y + 0.24, FONDO + 0.03)],
                      [(0, 0), (1, 0), (1, 1), (0, 1)], "MDurmiente")
            y += 0.75

    # --- techo --------------------------------------------------------------------------------------------------
    def bovedillas(self, zonas, z=CIELO, paso=1.25, alto=0.24):
        """Vigas transversales con bovedillas entre medio. zonas: [(x0, x1, material)], de pared a pared."""
        y0, y1 = self.y0 - 0.3, self.y1 + 0.3
        n = round((y1 - y0) / paso)
        paso, viga = (y1 - y0) / n, 0.16
        arco = [(0, 0), (0.15, 0.62), (0.38, 1.0), (0.62, 1.0), (0.85, 0.62), (1, 0)]
        for x0, x1, mat in zonas:
            for i in range(n):
                a = y0 + i * paso
                self.cara([(x0, a, z), (x0, a + viga, z), (x1, a + viga, z), (x1, a, z)], [(0, 0), (0, 1), (1, 1), (1, 0)], mat)
                for (p, h), (q, k) in zip(arco, arco[1:]):
                    ya, yb = a + viga + p * (paso - viga), a + viga + q * (paso - viga)
                    self.cara([(x0, ya, z + h * alto), (x0, yb, z + k * alto), (x1, yb, z + k * alto), (x1, ya, z + h * alto)],
                              [(0, 0), (0, 1), (1, 1), (1, 0)], mat)

    def franjas(self, x0, x1, vias, ancho=1.0):
        """Zonas del techo: claro, con una banda negra sobre cada vía."""
        r, x = [], x0
        if self.estilo.get("negro"):   # techo oscuro de lado a lado sobre las vías
            a, b = min(vias) - ancho / 2, max(vias) + ancho / 2
            return [(x0, a, "MTechoCrema"), (a, b, "MTechoNegro"), (b, x1, "MTechoCrema")]
        for v in sorted(vias):
            r += [(x, v - ancho / 2, "MTechoCrema"), (v - ancho / 2, v + ancho / 2, "MTechoNegro")]
            x = v + ancho / 2
        return r + [(x, x1, "MTechoCrema")]

    def losa(self, x0, x1, z, material, vigas=None, paso=5.0):
        self.bloque(x0, x1, self.y0 - 0.3, self.y1 + 0.3, z, z + 0.2, material, 3.0)
        if vigas:
            for y in self.cada(paso):
                self.bloque(x0, x1, y - 0.15, y + 0.15, z - 0.35, z, vigas, 1.5)

    # --- columnas y luces -----------------------------------------------------------------------------------------
    def columna(self, x, y, z1, z0=PISO, ancho=0.26, capitel=True):
        c, r = "MColumna" + self.id, ancho / 2
        self.bloque(x - r - 0.05, x + r + 0.05, y - r - 0.05, y + r + 0.05, z0, z0 + 0.22, "MZocalo")
        tramos = [(r, z0 + 0.22, z1 - (0.40 if capitel else 0))] + ([(r + 0.07, z1 - 0.40, z1)] if capitel else [])
        for q, a, b in tramos:
            v0, v1 = a / 0.6, b / 0.6
            for nx, ny in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                self.panel((x + nx * q, y + ny * q, (a + b) / 2), (nx, ny), 2 * q, b - a, c, (0, v0, 1, v1))
        if capitel:
            q = r + 0.07
            self.cara([(x - q, y - q, z1 - 0.40), (x - q, y + q, z1 - 0.40), (x + q, y + q, z1 - 0.40), (x + q, y - q, z1 - 0.40)],
                      [(0, 0), (0, 1), (1, 1), (1, 0)], c)

    def hilera(self, x, paso=5.0, z=CIELO, saltar=()):
        """Columnas con su viga a lo largo del andén."""
        for y in self.cada(paso, 1.0):
            if not any(a < y < b for a, b in saltar):
                self.columna(x, y, z - 0.25)
        self.viga(x, z)

    def viga(self, x, z=CIELO):
        c = "MColumna" + self.id
        self.bloque(x - 0.17, x + 0.17, self.y0, self.y1, z - 0.25, z - 0.21, c, 0.5)
        self.bloque(x - 0.05, x + 0.05, self.y0, self.y1, z - 0.21, z + 0.02, c, 0.5)
        self.bloque(x - 0.17, x + 0.17, self.y0, self.y1, z - 0.02, z + 0.02, c, 0.5)

    def tubo(self, x, z=2.78):
        """Línea continua de tubos a lo largo del andén."""
        self.bloque(x - 0.08, x + 0.08, self.y0 + 0.3, self.y1 - 0.3, z + 0.05, z + 0.11, "MBlanco")
        self.bloque(x - 0.05, x + 0.05, self.y0 + 0.35, self.y1 - 0.35, z, z + 0.05, "MLed")

    def tubos(self, x, z=CIELO - 0.06, largo=1.25, paso=2.5):
        for y in self.cada(paso, 1.0):
            self.bloque(x - largo / 2, x + largo / 2, y - 0.06, y + 0.06, z, z + 0.06, "MLed")

    def faroles(self, x, paso=5.0):
        for y in self.cada(paso, 1.0):
            y += 1.2
            self.bloque(x - 0.02, x + 0.02, y - 0.02, y + 0.02, 2.75, CIELO, "MZocalo")
            self.bloque(x - 0.20, x + 0.20, y - 0.20, y + 0.20, 2.68, 2.76, "MZocalo")
            self.bloque(x - 0.15, x + 0.15, y - 0.15, y + 0.15, 2.46, 2.68, "MLed")

    # --- paredes --------------------------------------------------------------------------------------------------
    def pared(self, x, n, y0=None, y1=None, alto=CIELO + 0.3, abajo=PISO, cuadros=True, muda=False):
        """Azulejo crema con filetes de color. n: hacia dónde mira (+1 derecha, -1 izquierda). abajo: donde termina."""
        y0, y1 = self.y0 if y0 is None else y0, self.y1 if y1 is None else y1
        f, L = "MFilete" + self.id, y1 - y0
        self.panel((x, (y0 + y1) / 2, (abajo + alto) / 2), (n, 0), L, alto - abajo, "MAzulejo", (0, abajo / 1.2, L / 1.2, alto / 1.2))
        self.bloque(x, x - n * 0.25, y0, y1, FONDO - 0.2, abajo, "StationConcrete", 2.5)
        self.bloque(x, x + n * 0.02, y0, y1, PISO, PISO + 0.16, "MZocalo")
        linea = lambda a, b, z, w: self.bloque(x - n * 0.01, x + n * 0.012, a, b, z, w, f)
        linea(y0, y1, PISO + 0.78, PISO + 0.87)
        linea(y0, y1, PISO + 2.72, PISO + 2.81)
        k = max(1, round(L / 5))
        w = L / k
        for i in range(k):
            a = y0 + i * w
            for s in (0.10, w - 0.19):
                linea(a + s, a + s + 0.09, PISO + 0.16, PISO + 2.72)
            for j, dy in enumerate((w * 0.29, w * 0.71)):
                y = a + dy
                if muda or (w < 4 and j):
                    continue
                e = 0.86
                for p, q, z, t in ((y - e - .09, y + e + .09, .97, 1.06), (y - e - .09, y + e + .09, 2.24, 2.33), (y - e - .09, y - e, 1.06, 2.24), (y + e, y + e + .09, 1.06, 2.24)):
                    linea(p, q, PISO + z, PISO + t)
                if cuadros and (3 * i + 2 * j) % 5 < 3:
                    self.cuadro(x + n * 0.03, y, n, 3 * i + j)
                elif cuadros:   # marco vacío, con el fondo blanco
                    self.panel((x + n * 0.008, y, PISO + 1.65), (n, 0), 1.72, 1.18, "MBlanco")
            if not muda and i % 3 == 1:
                self.nombre(x + n * 0.03, a + w / 2, n)
            if not muda and i % 3 == 0 and abajo == PISO:
                self.banco(x + n * 0.33, a + w / 2)

    def cuadro(self, x, y, n, k):
        z, arte = PISO + 1.65, self.estilo.get("cuadros") == "arte"
        self.bloque(x - n * 0.03, x - n * 0.004, y - 0.84, y + 0.84, z - 0.57, z + 0.57, "MZocalo")
        self.panel((x, y, z), (n, 0), 1.58, 1.04, "MArte" + self.id if arte else "MAvisos", AVISO[(k * 3 // 2 + (n > 0)) % 4])

    def nombre(self, x, y, n):
        if self.estilo.get("chapa"):
            self.panel((x + n * 0.03, y, PISO + 2.62), (n, 0), 1.75, 0.37, "MChapa" + self.id)
            self.bloque(x - n * 0.03, x + n * 0.028, y - 0.875, y + 0.875, PISO + 2.435, PISO + 2.805, "MZocalo")
            if self.estilo.get("altura"):
                self.panel((x + n * 0.03, y, PISO + 2.30), (n, 0), 0.55, 0.23, "MAltura" + self.id)
        else:
            self.panel((x + n * 0.03, y, PISO + 2.52), (n, 0), 2.10, 0.39, "MCartel" + self.id)

    # --- estaciones de 2008 y 2013 --------------------------------------------------------------------------------------
    def nave(self, x0, x1, escaleras):
        """Extremos altos y, en el medio, el vestíbulo elevado sobre un techo de casetones. escaleras: [(x, ancho)]."""
        y0, y1, c, M = self.y0 - 0.3, self.y1 + 0.3, (self.y0 + self.y1) / 2, VESTIBULO
        self.bloque(x0, x1, y0, y1, NAVE, NAVE + 0.2, "MTechoGris", 3.0)
        self.bloque(x0, x1, c - M, c + M, LOSA - 0.2, LOSA, "MPisoGris", 1.2)
        n = round((x1 - x0) / 2.4)
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            self.bloque(max(x0, x - 0.12), min(x1, x + 0.12), c - M, c + M, 3.46, LOSA - 0.2, "MCaseton")
        k = round(2 * M / 2.75)
        for i in range(k + 1):
            y = c - M + 2 * M * i / k
            self.bloque(x0, x1, y - 0.12, y + 0.12, 3.45, LOSA - 0.2, "MCaseton")
        for i in range(k):   # luces embutidas del vestíbulo
            for j in range(4):
                x, y = x0 + (x1 - x0) * (j + 0.5) / 4, c - M + 2 * M * (i + 0.5) / k
                self.bloque(x - 0.16, x + 0.16, y - 0.16, y + 0.16, NAVE - 0.03, NAVE - 0.01, "MLed")
        for s in (-1, 1):   # frente del vestíbulo, abierto donde llegan las escaleras
            y, x = c + s * M, x0
            self.bloque(x0, x1, y, y + s * 0.10, 3.44, LOSA, "MCaseton")
            for a, w in [*sorted(escaleras), (x1, 0)]:
                if a - w / 2 - x > 0.2:
                    self.bloque(x, a - w / 2, y, y + s * 0.10, LOSA, LOSA + 0.45, "MCaseton")
                    self.bloque(x, a - w / 2, y, y + s * 0.06, LOSA + 1.0, LOSA + 1.06, "MReja")
                x = a + w / 2
            for a, w in escaleras:
                self.escalera(a, c + s * (M + 0.1 + ESCALON * TRAMO), -s, w, LOSA, ESCALON)

    def pared_nueva(self, x, n, abajo=PISO, carteles=()):
        """Placas grandes en bandas de color. carteles: posiciones de los nombres."""
        c, z = (self.y0 + self.y1) / 2, abajo
        self.bloque(x, x - n * 0.25, self.y0, self.y1, FONDO - 0.2, abajo, "StationConcrete", 2.5)
        for i, (hasta, _) in enumerate(self.estilo["bandas"]):
            if hasta <= z:
                continue
            w, tramos = min(hasta, NAVE), ((self.y0, self.y1, "MBanda%s%d" % (self.id, i)),)
            if hasta > NAVE:
                tramos = ((self.y0, c - VESTIBULO, tramos[0][2]), (c - VESTIBULO, c + VESTIBULO, "MVestibulo" + self.id), (c + VESTIBULO, self.y1, tramos[0][2]))
            for a, b, mat in tramos:
                self.panel((x, (a + b) / 2, (z + w) / 2), (n, 0), b - a, w - z, mat, (0, z / 1.8, (b - a) / 2.4, w / 1.8))
            z = w
        for y, clave in carteles:
            self.bloque(x, x + n * 0.04, y - 1.03, y + 1.03, PISO + 1.62, PISO + 2.66, "MZocalo")
            self.panel((x + n * 0.045, y, PISO + 2.14), (n, 0), 2.0, 1.0, "MLetrero" + self.id + clave)
            self.bloque(x, x + n * 0.12, y - 1.03, y + 1.03, PISO + 2.60, PISO + 2.70, "MFranja")

    def anden_nuevo(self, x0, x1, borde0=True, borde1=False):
        """Piso gris con dos franjas amarillas: la táctil del borde y la guía."""
        y0, y1, a, b = self.y0, self.y1, x0, x1
        for es, x, s in ((borde0, x0, 1), (borde1, x1, -1)):
            if not es:
                continue
            for p, q, mat in ((0, 0.62, "MTactilAmarillo"), (0.62, 0.98, "MPisoGris"), (0.98, 1.28, "MGuia")):
                self.bloque(x + s * p, x + s * q, y0, y1, PISO - 0.12, PISO + 0.002, mat, 0.4 if "Piso" not in mat else 1.2)
            a, b = (x + 1.28, b) if s > 0 else (a, x - 1.28)
        self.bloque(a, b, y0, y1, PISO - 0.12, PISO, "MPisoGris", 1.2)
        self.bloque(x0 + 0.05 * bool(borde0), x1 - 0.05 * bool(borde1), y0, y1, FONDO - 0.05, PISO - 0.12, "MOscuro", 2.0)

    def luminoso(self, x, y, n):
        """Aviso iluminado de pie, paralelo a la vía."""
        for s in (-1, 1):
            self.bloque(x - 0.05, x + 0.05, y + s * 0.86 - 0.04, y + s * 0.86 + 0.04, PISO, PISO + 2.1, "MZocalo")
            self.panel((x + s * 0.045, y, PISO + 1.5), (s, 0), 1.64, 1.04, "MAvisos", AVISO[n % 4])

    def mural(self, y, s, ancho):
        """Pintura grande sobre la boca del túnel."""
        if "mural" in self.estilo:
            self.panel((0, y - s * 0.02, (TOPE + NAVE) / 2 + 0.05), (0, -s), ancho, NAVE - TOPE - 0.3, "MMural" + self.id)

    # --- equipamiento -----------------------------------------------------------------------------------------------
    def banco(self, x, y, material="StationWood"):
        self.bloque(x - 0.22, x + 0.22, y - 0.95, y + 0.95, PISO + 0.42, PISO + 0.47, material, 1.0)
        for s in (-0.7, 0.7):
            self.bloque(x - 0.16, x + 0.16, y + s - 0.03, y + s + 0.03, PISO, PISO + 0.42, "MZocalo")

    def cesto(self, x, y):
        self.bloque(x - 0.18, x + 0.18, y - 0.18, y + 0.18, PISO, PISO + 0.80, "MCesto")
        self.bloque(x - 0.20, x + 0.20, y - 0.20, y + 0.20, PISO + 0.80, PISO + 0.88, "MZocalo")

    def banda(self, x, y, z=PISO + 2.45, techo=CIELO, piezas=2):
        """Cartel azul largo, paralelo a la vía, legible de los dos lados."""
        L = 2.10 * piezas
        self.bloque(x - 0.07, x + 0.07, y - L / 2, y + L / 2, z - 0.21, z + 0.23, "MZocalo")
        for s in (-1, 1):
            for i in range(piezas):
                self.panel((x + s * 0.075, y + (i - (piezas - 1) / 2) * 2.10, z), (s, 0), 2.08, 0.39, "MCartel" + self.id)
            self.bloque(x - 0.012, x + 0.012, y + s * L * 0.4 - 0.012, y + s * L * 0.4 + 0.012, z + 0.2, techo, "MZocalo")

    def pantalla(self, x, y, sentido, z=PISO + 2.42, techo=CIELO):
        self.bloque(x - 0.57, x + 0.57, y - 0.06, y + 0.06, z - 0.30, z + 0.30, "MZocalo")
        for s in (-1, 1):
            self.panel((x, y + s * 0.065, z), (0, s), 1.10, 0.55, "MPantalla" + sentido)
            self.bloque(x + s * 0.4 - 0.012, x + s * 0.4 + 0.012, y - 0.012, y + 0.012, z + 0.3, techo, "MZocalo")

    def letrero(self, x, y, sentido, z=PISO + 2.45, techo=CIELO):
        """Cartel colgante cruzado al andén: nombre sobre azul y destino sobre negro."""
        self.bloque(x - 0.67, x + 0.67, y - 0.07, y + 0.07, z - 0.34, z + 0.34, "MZocalo")
        for s in (-1, 1):
            self.panel((x, y + s * 0.075, z), (0, s), 1.30, 0.65, "MLetrero" + self.id + sentido)
            self.bloque(x + s * 0.4 - 0.012, x + s * 0.4 + 0.012, y - 0.012, y + 0.012, z + 0.34, techo, "MZocalo")

    def vitrina(self, x0, x1, y0, y1):
        """Congreso: la vitrina de madera con el despacho antiguo."""
        self.bloque(x0, x1, y0, y1, PISO, PISO + 0.14, "MMadera")
        self.bloque(x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05, PISO + 0.14, PISO + 0.15, "MCanoRojo")
        self.bloque(x0, x1, y0, y1, PISO + 2.25, PISO + 2.75, "MMadera")
        for i in range(5):
            y = y0 + (y1 - y0 - 0.1) * i / 4
            for x in (x0, x1 - 0.1):
                self.bloque(x, x + 0.1, y, y + 0.1, PISO + 0.14, PISO + 2.25, "MMadera")
        for x, n in ((x0 - 0.01, -1), (x1 + 0.01, 1)):
            self.panel((x, (y0 + y1) / 2, PISO + 2.5), (n, 0), y1 - y0, (y1 - y0) * 96 / 1024, "MVitrina")
        c = (x0 + x1) / 2
        self.bloque(c - 0.35, c + 0.35, y0 + 2.4, y0 + 3.7, PISO + 0.85, PISO + 0.92, "StationWood", 1.0)
        for y in (y0 + 2.5, y0 + 3.5):
            self.bloque(c - 0.25, c + 0.25, y, y + 0.1, PISO + 0.15, PISO + 0.85, "MMadera")
        for y in (y0 + 1.2, y0 + 4.4):
            self.bloque(c - 0.32, c + 0.32, y, y + 0.6, PISO + 0.15, PISO + 0.62, "MZocalo")
            self.bloque(c - 0.32, c + 0.32, y, y + 0.12, PISO + 0.62, PISO + 1.30, "MZocalo")

    def reja(self, x, y0, y1, z=PISO, paso=0.16):
        """Baranda de barrotes, a lo largo del andén."""
        for a, b in ((0.10, 0.14), (1.15, 1.20)):
            self.bloque(x - 0.02, x + 0.02, y0, y1, z + a, z + b, "MReja")
        k = int((y1 - y0) / paso)
        for i in range(k + 1):
            y = y0 + (y1 - y0) * i / k
            g = 0.03 if i % 12 == 0 else 0.011
            for s in (-1, 1):   # cada barrote se ve de los dos lados con solo dos caras
                self.panel((x + s * 0.005, y, z + 0.61), (s, 0), 2 * g, 1.22, "MReja")

    def escalera(self, x, y, s, ancho=1.9, z1=CIELO + 0.1, n=18):
        """Escalera que sube hacia s (+1 adelante) hasta el techo, con barandas."""
        paso, c = TRAMO, (z1 - PISO) / n
        for i in range(n):
            a = y + s * i * paso
            self.bloque(x - ancho / 2, x + ancho / 2, a, a + s * paso, PISO + i * c - (0.25 if i else 0), PISO + (i + 1) * c, "MGris", 1.0)
        fin = y + s * n * paso
        self.bloque(x - ancho / 2 - 0.03, x + ancho / 2 + 0.03, fin, fin + s * 0.05, PISO, z1, "MAzulejo" if "filete" in self.estilo else "MBlanco", 1.2)
        for k in (-1, 1):   # costado cerrado bajo la escalera y pasamanos
            q = x + k * (ancho / 2 + 0.03)
            pts = [(q, y, PISO), (q, fin, PISO), (q, fin, z1), (q, y, PISO + c)]
            uv = [(p[1] / 1.2, p[2] / 1.2) for p in pts]
            for orden in (1, -1):
                self.cara(pts[::orden], uv[::orden], "MAzulejo" if "filete" in self.estilo else "MBlanco")
            pts = [(q + k * 0.01, y, PISO + 0.9), (q + k * 0.01, fin - s * 1.7, z1 - 0.1), (q + k * 0.01, fin - s * 1.7, z1 - 0.2), (q + k * 0.01, y, PISO + 0.8)]
            for orden in (1, -1):
                self.cara(pts[::orden], [(0, 0)] * 4, "MReja")

    def molinetes(self, x, y0, n=5, eje="y"):
        for i in range(n):
            p = y0 + i * 0.85
            a = (x - 0.55, x + 0.55, p - 0.11, p + 0.11) if eje == "y" else (p - 0.11, p + 0.11, x - 0.55, x + 0.55)
            self.bloque(*a, PISO, PISO + 0.95, "MMolinete" if i % 2 == 0 else "MAcero")

    def acceso(self, x, n, y0, y1, fondo=2.6, alto=2.75):
        """Entrada en la pared del andén: vestíbulo con molinetes y escalera hacia la calle."""
        b, claro = x - n * fondo, "MAzulejo" if "filete" in self.estilo else "MPanelGrande"
        self.bloque(x, b, y0, y1, PISO - 0.12, PISO, "MPisoClaro", 1.2)
        self.bloque(x, b, y0, y1, alto, alto + 0.2, "MTechoCrema")
        self.panel((x, (y0 + y1) / 2, (alto + CIELO + 0.3) / 2), (n, 0), y1 - y0, CIELO + 0.3 - alto, claro, (0, 0, (y1 - y0) / 1.2, 0.5))
        for p, q, w in (((b, (y0 + y1) / 2), (n, 0), y1 - y0), (((x + b) / 2, y0), (0, 1), fondo), (((x + b) / 2, y1), (0, -1), fondo)):
            self.panel((*p, (PISO + alto) / 2), q, w, alto - PISO, claro, (0, 0, w / 1.2, (alto - PISO) / 1.2))
        self.bloque(x - n * 0.9, x - n * 1.1, y0 + 0.4, y1 - 0.4, alto - 0.08, alto - 0.02, "MLed")
        self.molinetes(x - n * 0.7, y0 + 0.5, 4)
        self.escalera(b + n * 0.95, y0 + 0.2, 1, 1.7, alto)
        self.panel((x + n * 0.02, (y0 + y1) / 2, alto + 0.18), (n, 0), 2.1, 0.30, "MCartel" + self.id)

    # --- cierre ------------------------------------------------------------------------------------------------------
    def testero(self, y, s, x0, x1, bocas, techo, claro="MAzulejo", hondos=()):
        """Pared del extremo, con las bocas de los túneles. hondos: vías muertas que se pierden en la oscuridad."""
        x = x0
        for a, b in sorted([*bocas, *hondos]):
            self._macizo(x, a, y, s, techo, claro)
            z = min(TOPE, techo)
            self.bloque(a, b, y, y + s * 0.3, z - 0.001, techo + 0.2, "TunnelConcrete", 2.5)
            x = b
        self._macizo(x, x1, y, s, techo, claro)
        for a, b in hondos:
            self.panel(((a + b) / 2, y + s * 0.28, (FONDO + TOPE) / 2), (0, -s), b - a, TOPE - FONDO, "MNegro")

    def _macizo(self, a, b, y, s, techo, claro):
        if b - a > 0.01:
            self.bloque(a, b, y, y + s * 0.3, FONDO - 0.2, PISO + 0.01, "TunnelConcrete", 2.5)
            self.bloque(a, b, y, y + s * 0.3, PISO + 0.01, techo + 0.2, claro, 1.2)
