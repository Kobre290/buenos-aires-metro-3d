"""Equipamiento actual de las estaciones: carteles azules, pantallas de arribos, avisos, franja táctil y tiras LED.

Todas las imágenes se dibujan acá. Los avisos y los murales son inventados: no copian marcas ni obras reales.
"""
import os

import numpy as np

import definicion as linea
from sba import texturas, unity

AZUL = linea.COLOR   # color de la línea en los carteles

class Pintor:
    def __init__(self, carpeta, estacion):
        """estacion: módulo build_station ya cargado, por su letra."""
        self.carpeta, self.e = carpeta, estacion
        os.makedirs(carpeta, exist_ok=True)

    def _material(self, nombre, img=None, color=(1, 1, 1), emite=False, textura=None, tope=1024):
        if img is not None:
            textura = os.path.join(self.carpeta, nombre + ".png")
            a = np.ones(img.shape[:2] + (1,), np.float32)
            texturas.guardar_png(textura, (np.clip(np.concatenate([img, a], 2)[::-1], 0, 1) * 255 + 0.5).astype(np.uint8))
        unity.MATERIALES[nombre] = {"color": [*color, 1.0], "textura": textura, "mosaico": [1.0, 1.0],
                                    "emision": [1.0, 1.0, 1.0] if emite else None, "tope": tope}

    def _escribir(self, img, texto, cx, cy, alto, color, ancho_max=0.92, grosor=3):
        """Texto centrado. cx, cy y ancho_max en fracciones; alto de letra en fracción del alto."""
        h, w = img.shape[:2]
        fuente = self.e.blf.load(self.e.FONT)
        self.e.blf.size(fuente, 220)
        largo = self.e.blf.dimensions(fuente, texto)[0]
        th = alto * h
        tw = largo / 160 * th
        if tw > ancho_max * w:
            th, tw = th * ancho_max * w / tw, ancho_max * w
        acento = 1.27 if any(c in "ÁÉÍÓÚÑ" for c in texto) else 1.0
        tinta = self.e._lettering_inter(texto, int(tw), int(th * acento), bold=grosor)
        x0, y0 = int(cx * w - tw / 2), int(cy * h - th / 2)
        x0, y0 = max(x0, 0), max(y0, 0)
        parte = img[y0:y0 + tinta.shape[0], x0:x0 + tinta.shape[1]]
        t = tinta[:parte.shape[0], :parte.shape[1], None]
        parte[:] = parte * (1 - t) + np.array(color, np.float32) * t

    def _liso(self, w, h, color):
        return np.ones((h, w, 3), np.float32) * np.array(color, np.float32)

    def generales(self):
        self._material("MLed", None, (1.0, 1.0, 1.0), emite=True)
        self._material("MCaja", None, (0.16, 0.17, 0.18))
        self._material("MNegro", None, (0.03, 0.03, 0.03))
        self._material("MFranja", None, AZUL)
        self._material("MTelon", None, (0.0, 0.0, 0.0))
        self._material("MCesto", None, (0.10, 0.42, 0.24))
        self._material("MAcero", None, (0.62, 0.64, 0.66), textura="PlazaDeMayo_Steel.png", tope=256)
        self._material("MPanel", None, (0.80, 0.80, 0.77))
        self._material("MHormigon", None, (0.95, 0.94, 0.92), textura="Tunnel_Concrete.png", tope=512)
        self._material("MOscuro", None, (0.30, 0.29, 0.28), textura="Station_CeilingCream.png", tope=512)
        for nombre, color in (("MBorde", (0.60, 0.61, 0.62)), ("MLinea", (0.92, 0.74, 0.10)), ("MZocalo", (0.13, 0.13, 0.14)),
                              ("MTechoCrema", (0.90, 0.88, 0.83)), ("MTechoNegro", (0.13, 0.13, 0.14)), ("MRiel", (0.52, 0.50, 0.48)),
                              ("MDurmiente", (0.15, 0.12, 0.10)), ("MRojo", (0.75, 0.08, 0.08)), ("MCano", (0.12, 0.42, 0.28)),
                              ("MCanoRojo", (0.55, 0.08, 0.10)), ("MMolinete", (0.16, 0.55, 0.80)), ("MReja", (0.10, 0.11, 0.12)),
                              ("MBlanco", (0.92, 0.92, 0.90)), ("MGris", (0.42, 0.44, 0.46)), ("MTechoGris", (0.42, 0.41, 0.40)), ("MCaseton", (0.40, 0.40, 0.39)), ("MVigaOscura", (0.09, 0.15, 0.12))):
            self._material(nombre, None, color)
        az = np.random.default_rng(7)
        self._material("MAzulejo", self._placas(256, 8, 16, (0.93, 0.90, 0.80), 0.80, az, trabado=True))   # 1,2 m: piezas de 15 x 7,5 cm
        self._material("MPisoClaro", self._placas(256, 4, 4, (0.86, 0.82, 0.74), 0.72, az))                # 1,2 m: baldosas de 30 cm
        self._material("MPisoRojo", self._placas(256, 8, 8, (0.45, 0.17, 0.13), 0.70, az))
        self._material("MPanelGrande", self._placas(256, 1, 2, (0.86, 0.87, 0.86), 0.70, az))              # placas de 1,2 x 0,6 m
        # Baldosa táctil: botones cada 5 cm en una placa de 40 cm.
        n = 128
        g = (np.arange(n) + 0.5) / n * 8 % 1 - 0.5
        r = np.hypot(*np.meshgrid(g, g))
        boton = np.clip((0.34 - r) / 0.06, 0, 1)[..., None]
        img = self._liso(n, n, (0.76, 0.58, 0.30)) * (0.90 + 0.14 * boton)
        img[:2], img[:, :2] = img[:2] * 0.8, img[:, :2] * 0.8
        self._material("MTactil", img)
        self._material("MTactilAmarillo", np.clip(img * np.array((1.16, 1.24, 1.05), np.float32), 0, 1))
        guia = self._liso(n, n, (0.88, 0.72, 0.32))
        guia[:, np.arange(n) % 32 < 12] *= 0.88
        self._material("MGuia", guia)
        self._material("MPisoGris", self._placas(256, 2, 2, (0.50, 0.49, 0.46), 0.85, az))                 # 1,2 m: losetas de 60 cm
        for clave, destino in ((k, v.upper()) for k, v in linea.DESTINOS.items()):
            img = self._liso(512, 256, (0.015, 0.015, 0.02))
            img[206:, :] = AZUL
            self._escribir(img, "LÍNEA " + linea.LETRA, 0.5, 0.89, 0.11, (1, 1, 1), 0.6, 1)
            self._escribir(img, destino, 0.5, 0.58, 0.19, (1.0, 0.62, 0.08), 0.9, 1)
            self._escribir(img, "2 min  ·  6 min", 0.5, 0.24, 0.17, (1.0, 0.62, 0.08), 0.85, 1)
            self._material("MPantalla" + clave, img, emite=True)
        avisos = [((0.05, 0.30, 0.42), (0.98, 0.80, 0.25), "LEÉ EN EL VIAJE", "Biblioteca digital del barrio"),
                  ((0.86, 0.24, 0.30), (1, 1, 1), "DONÁ SANGRE", "Una hora tuya, tres vidas"),
                  ((0.96, 0.78, 0.22), (0.12, 0.12, 0.16), "FERIA DEL DISCO", "Sábados y domingos, entrada libre"),
                  ((0.16, 0.44, 0.30), (0.96, 0.97, 0.90), "PLANTÁ UN ÁRBOL", "Vivero abierto todo el año")]
        atlas = np.zeros((640, 1024, 3), np.float32)
        yy, xx = np.mgrid[0:320, 0:512] / 320.0
        for i, (fondo, tinta, titulo, bajada) in enumerate(avisos):
            img = self._liso(512, 320, fondo)
            for k in range(3):  # círculos superpuestos, distintos en cada aviso
                c = np.hypot(xx - (0.25 + 0.55 * ((i * 0.37 + k * 0.41) % 1.6)), yy - (0.15 + 0.3 * k)) < 0.22 + 0.08 * k
                img[c] = img[c] * 0.82 + 0.18 * np.array(tinta, np.float32) * (0.5 + 0.25 * k)
            self._escribir(img, titulo, 0.5, 0.62, 0.15, tinta, 0.86, 3)
            self._escribir(img, bajada, 0.5, 0.34, 0.07, tinta, 0.86, 1)
            f, c = divmod(i, 2)
            atlas[f * 320:(f + 1) * 320, c * 512:(c + 1) * 512] = img
        self._material("MAvisos", atlas, emite=True)

    @staticmethod
    def _placas(n, columnas, filas, color, junta, az, trabado=False):
        """Piezas rectangulares con junta y una leve diferencia de tono."""
        yy, xx = np.mgrid[0:n, 0:n]
        fila = yy * filas // n
        x = (xx + (fila % 2) * (n // columnas // 2) * trabado) % n
        tono = 1 + (az.random((filas, columnas)) - 0.5) * 0.06
        img = np.array(color, np.float32) * tono[fila, x * columnas // n][..., None]
        img[(x % (n // columnas) < 1) | (yy % (n // filas) < 1)] *= junta
        return img.astype(np.float32)

    def de_estacion(self, est, estilo):
        ident, nombre = est["id"], estilo.get("corto", est["nombre"])
        img = self._liso(1024, 192, AZUL)
        img[166:] = np.array(AZUL, np.float32) * 0.75
        self._escribir(img, nombre, 0.5, 0.48, 0.46, (1, 1, 1), 0.86, 3)
        self._material("MCartel" + ident, img, emite=True)
        for clave, destino in ((k, "Trenes a " + v) for k, v in linea.DESTINOS.items()):
            img = self._liso(512, 256, AZUL)
            img[:104] = (0.13, 0.14, 0.16)
            self._escribir(img, nombre, 0.5, 0.70, 0.27, (1, 1, 1), 0.88, 3)
            self._escribir(img, destino, 0.5, 0.20, 0.13, (1, 1, 1), 0.86, 1)
            self._material("MLetrero" + ident + clave, img, emite=True)
        az = np.random.default_rng(len(ident))
        for i, (_, color) in enumerate(estilo.get("bandas", ())):   # placas de 2,4 x 0,9 m
            self._material("MBanda%s%d" % (ident, i), self._placas(256, 1, 2, color, 0.62, az))
        if "vestibulo" in estilo:
            self._material("MVestibulo" + ident, self._placas(256, 1, 2, estilo["vestibulo"], 0.62, az))
        if "mural" in estilo:
            self._material("MMural" + ident, self._mosaico(sum(map(ord, ident)), estilo["mural"]))
        if estilo.get("vitrina"):
            img = self._liso(1024, 96, (0.26, 0.12, 0.06))
            self._escribir(img, "HOMENAJE AL CONGRESO DE LA NACIÓN", 0.5, 0.5, 0.50, (0.85, 0.72, 0.42), 0.94, 2)
            self._material("MVitrina", img)
            self._material("MMadera", None, (0.26, 0.12, 0.06))
        # Chapa enlozada de la pared, con doble filete, y la altura de la calle.
        for clave, texto, w in (("MChapa", " ".join(nombre.upper()) if len(nombre) < 9 else nombre.upper(), 1024),
                                ("MAltura", estilo.get("altura"), 512)):
            if not texto:
                continue
            img = self._liso(w, 216, (0.91, 0.90, 0.86))
            yy, xx = np.mgrid[0:216, 0:w]
            d = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, 215 - yy))
            img[((d > 5) & (d < 12)) | ((d > 17) & (d < 21))] = (0.09, 0.09, 0.10)
            self._escribir(img, texto, 0.5, 0.48, 0.48, (0.09, 0.09, 0.10), 0.84, 4)
            self._material(clave + ident, img)
        if "filete" in estilo:
            self._material("MFilete" + ident, None, estilo["filete"])
        # Hierro remachado: dos hileras de remaches sobre cada cara.
        n = 128
        yy, xx = np.mgrid[0:n, 0:n] / n
        img = self._liso(n, n, estilo["columna"])
        r = np.hypot(np.minimum(abs(xx - 0.16), abs(xx - 0.84)) * 0.5, (yy * 4 % 1 - 0.5) / 4)
        img[r < 0.030] *= 1.45
        img[(r >= 0.030) & (r < 0.042)] *= 0.65
        self._material("MColumna" + ident, np.clip(img, 0, 1))
        if estilo.get("cuadros") == "arte":
            s = sum(map(ord, ident))
            self._material("MArte" + ident, np.concatenate([np.concatenate([self._mosaico(s + 2 * k + i, estilo.get("paleta")) for i in (0, 1)], 1) for k in (0, 1)], 0))

    @staticmethod
    def _mosaico(semilla, paleta=None):
        """Pintura abstracta: manchas grandes de bordes ondulados, figuras más chicas encima y pinceladas."""
        az = np.random.default_rng(semilla)
        w, h = 512, 320
        paletas = [[(0.86, 0.76, 0.42), (0.52, 0.58, 0.36), (0.90, 0.84, 0.62), (0.36, 0.30, 0.20), (0.74, 0.50, 0.26), (0.80, 0.80, 0.66)],   # Perú: avisos de época
                   [(0.16, 0.13, 0.10), (0.42, 0.26, 0.16), (0.70, 0.54, 0.38), (0.10, 0.12, 0.16), (0.52, 0.16, 0.12), (0.26, 0.30, 0.20)],   # Lima y Congreso: óleos oscuros
                   [(0.10, 0.58, 0.56), (0.72, 0.18, 0.46), (0.40, 0.20, 0.50), (0.08, 0.42, 0.46), (0.88, 0.62, 0.22), (0.16, 0.10, 0.24)],   # Miserere: turquesa y magenta
                   [(0.08, 0.10, 0.12), (0.12, 0.30, 0.44), (0.20, 0.32, 0.24), (0.62, 0.68, 0.66), (0.70, 0.62, 0.24), (0.05, 0.06, 0.08)],   # Loria: túneles
                   [(0.80, 0.33, 0.16), (0.93, 0.72, 0.28), (0.16, 0.40, 0.52), (0.55, 0.17, 0.20), (0.87, 0.84, 0.72), (0.25, 0.47, 0.32)],
                   [(0.14, 0.24, 0.58), (0.80, 0.24, 0.16), (0.88, 0.70, 0.30), (0.30, 0.44, 0.72), (0.84, 0.52, 0.34), (0.24, 0.42, 0.24)],  # Piedras: pintura ingenua
                   [(0.86, 0.36, 0.12), (0.95, 0.66, 0.22), (0.16, 0.14, 0.34), (0.42, 0.16, 0.10), (0.10, 0.24, 0.24), (0.12, 0.09, 0.09)],   # Río de Janeiro: fuego
                   [(0.93, 0.86, 0.42), (0.92, 0.56, 0.56), (0.90, 0.90, 0.88), (0.46, 0.68, 0.76), (0.86, 0.80, 0.62), (0.22, 0.22, 0.24)],   # Carabobo: murga y colores claros
                   [(0.44, 0.16, 0.24), (0.76, 0.56, 0.60), (0.16, 0.16, 0.42), (0.88, 0.80, 0.80), (0.30, 0.10, 0.18), (0.40, 0.34, 0.56)]]   # Flores: sepia rojiza
        tonos = np.array(paletas[4 if paleta is None else paleta], np.float32)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        f = az.random(8) * 6.28
        x = xx + 26 * np.sin(yy / 43 + f[0]) + 11 * np.sin(yy / 15 + xx / 60 + f[1])
        y = yy + 22 * np.sin(xx / 57 + f[2]) + 9 * np.sin(xx / 18 + yy / 50 + f[3])
        img = np.zeros((h, w, 3), np.float32)
        for n, tapa in ((9, 1.0), (26, 0.55)):
            p = az.random((n, 2)) * (w, h)
            d = np.stack([np.hypot(x - a, (y - b) * 1.2) for a, b in p])
            cual = np.argmin(d, 0)
            color = tonos[az.integers(0, 6, n)][cual] * (0.75 + 0.45 * np.clip(1 - np.min(d, 0) / 110, 0, 1))[..., None]
            visible = (az.random(n) < tapa)[cual][..., None]
            img = np.where(visible, color, img)
        img *= (1 + 0.07 * np.sin((x * 0.6 + y) / 2.3))[..., None]
        return np.clip(img, 0, 1).astype(np.float32)
