"""Estaciones de la línea A, armadas desde su corte transversal según fotos de referencia.

Marco de cada estación: X = derecha mirando a San Pedrito (norte), Y = adelante, Z = 0 en el piso del coche.
"""
import math
import os

from mathutils import Matrix, Vector

import definicion as d
import moderno
from malla import RIEL, Malla, iluminar, luz_estacion, luz_nave
from sba import unity

PISO, FONDO, BORDE = -0.05, -1.05, 1.42   # andén, balasto y distancia de la vía al andén
NAVE, LOSA, VESTIBULO = 6.80, 4.20, 20.0   # estaciones nuevas: techo alto, piso del vestíbulo y su medio largo
ESCALON, TRAMO = 25, 0.30
CIELO = 3.12                              # cara inferior de las vigas del techo
HOLGURA, TOPE = 1.95, 3.29                # media anchura y techo del túnel, para la boca
RAIL = -RIEL
AVISO = [(0, 0, 0.5, 0.5), (0.5, 0, 1, 0.5), (0, 0.5, 0.5, 1), (0.5, 0.5, 1, 1)]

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


class Estacion(Malla):
    """Piezas comunes. y0..y1: extremos del andén."""

    def __init__(self, est, materiales, y0, y1):
        super().__init__()
        self.est, self.id, self.y0, self.y1 = est, est["id"], y0, y1
        self.estilo = ESTILOS[self.id]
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


def _lateral(est, materiales):
    """Dos vías juntas y un andén a cada lado (o uno solo: Pasco y Alberti)."""
    medio, V = est["largo"] / 2, d.VIA
    m = Estacion(est, materiales, -medio, medio)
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
    m = Estacion(est, materiales, -medio, medio)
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
    m = Estacion(est, materiales, -medio, medio)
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
    m = Estacion(est, materiales, y0, y1)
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
