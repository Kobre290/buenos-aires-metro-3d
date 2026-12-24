"""Azulejos, pilastras y murales de la línea C, dibujados por código.

Siguen los colores y la disposición de las fotos, pero los ornamentos y los paisajes son inventados: no copian las obras.
Todas las imágenes tienen la fila 0 abajo.
"""
import os

import numpy as np

import definicion as linea
from sba import texturas, unity

ORO, AZUL_TALAVERA, BLANCO = (0.86, 0.70, 0.28), (0.14, 0.26, 0.62), (0.90, 0.90, 0.86)
C = lambda c: np.array(c, np.float32)


def azulejos(h, w, filas, columnas, color, semilla, variacion=0.06, junta=0.80):
    """Paño de piezas lisas con leves diferencias de tono."""
    az = np.random.default_rng(semilla)
    y, x = np.mgrid[0:h, 0:w]
    tono = 1 + (az.random((filas, columnas)) - 0.5) * 2 * variacion
    img = C(color) * tono[y * filas // h, x * columnas // w][..., None]
    img[(x % (w / columnas) < 1) | (y % (h / filas) < 1)] *= junta
    return img.astype(np.float32)


def revoque(color, semilla, n=256):
    """Bóveda pintada: color parejo con manchas suaves que se repiten sin corte."""
    az = np.random.default_rng(semilla)
    y, x = np.mgrid[0:n, 0:n] * (2 * np.pi / n)
    m = sum(np.sin(a * x + b * y + f) for a, b, f in zip(az.integers(-4, 5, 9), az.integers(-4, 5, 9), az.random(9) * 6.28)) / 9
    grano = az.standard_normal((n, n)) * 0.012
    return np.clip(C(color) * (1 + 0.07 * m + grano)[..., None], 0, 1).astype(np.float32)


def ornamento(h, w, repite, fondo, a, b):
    """Guarda de roseta y volutas, simétrica en cada pieza."""
    y, x = np.mgrid[0:h, 0:w]
    u = np.abs((x * repite / w) % 1 * 2 - 1)
    v = np.abs(y / h * 2 - 1)
    img = np.ones((h, w, 3), np.float32) * C(fondo)
    r, ang = np.hypot(u, v), np.arctan2(v, u)
    img[np.abs(r - 0.70) < 0.07] = a
    img[r < 0.44 * (0.65 + 0.35 * np.cos(6 * ang))] = b
    img[r < 0.13] = a
    e = np.hypot(1 - u, 1 - v)
    img[np.abs(e - 0.40) < 0.06] = b
    img[e < 0.18] = a
    img[v > 0.92] = a
    return img


def pilastra(h, w, fondo, a, b, oscuro):
    """Panel vertical: tallo central, volutas a los lados, medallón en el medio y borde rayado."""
    y, x = np.mgrid[0:h, 0:w]
    u, v, k = np.abs(x / w * 2 - 1), y / h, h / w * 2   # k: alto en unidades de medio ancho
    img = np.ones((h, w, 3), np.float32) * C(fondo)
    img[u < 0.05] = a
    for i in range(7):
        cy = (i + 0.5) / 7
        d = (v - cy) * k
        r = np.hypot(u - 0.40, d)
        img[np.abs(r - 0.27) < 0.06] = a
        img[np.hypot((u - 0.42) / 0.7, (d - 0.05) / 1.1) < 0.15] = b
        hoja = np.hypot((u - 0.16 - 0.35 * np.abs(d - 0.42)) / 0.08, (d - 0.42) / 0.20) < 1
        img[hoja] = b
    r = np.hypot(u, (v - 0.5) * k)
    img[r < 0.60] = a
    rayas = (np.arctan2((v - 0.5) * k, x / w * 2 - 1) * 14 / np.pi) % 1 < 0.5
    img[(r > 0.52) & (r < 0.60) & rayas] = oscuro
    img[np.hypot(u / 0.9, (v - 0.47) * k / 0.6) < 0.45] = oscuro   # figura del medallón
    img[np.hypot(u - 0.18, (v - 0.56) * k) < 0.14] = b
    borde = (u > 0.84) | (v * k < 0.16) | ((1 - v) * k < 0.16)
    img[borde] = a
    img[borde & (((x + y) / w * 8) % 1 < 0.5)] = oscuro
    return img


def paisaje(h, w, semilla, cielo, lejos, cerca, piedra, guarda):
    """Vista de un pueblo con torres, cerros y árboles, partida en azulejos."""
    az = np.random.default_rng(semilla)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = x / h, y / h                    # en alturas de panel
    largo = w / h
    img = C(cielo) * (1.10 - 0.25 * y)[..., None]
    nube = np.sin(x * 3.1 + az.random() * 6) * np.sin(x * 1.3 + y * 9 + az.random() * 6)
    img = np.where((nube > 0.55)[..., None] & (y > 0.6)[..., None], img * 0.6 + 0.4 * C((0.95, 0.94, 0.88)), img)
    ondas = lambda base, alto: base + sum(alto / (i + 1) * np.sin(x * f + p) for i, (f, p) in enumerate(zip(az.uniform(1.5, 7, 4), az.random(4) * 6.28)))
    for base, alto, color in ((0.62, 0.10, lejos), (0.48, 0.07, tuple(c * 0.8 for c in lejos))):
        loma = ondas(base, alto)
        dentro = y < loma
        img[dentro] = (C(color) * (0.86 + 0.14 * np.sin((x * 1.6 + y * 5) * 9))[..., None])[dentro]
    for _ in range(int(9 * largo)):        # torres, casas y muralla
        x0, a, b = az.uniform(0, largo), az.uniform(0.08, 0.26), az.uniform(0.40, 0.72)
        tono = C(piedra) * az.uniform(0.75, 1.12)
        cuerpo = (np.abs(x - x0) < a / 2) & (y > 0.2) & (y < b)
        img[cuerpo] = tono
        img[cuerpo & (x > x0 + a * 0.2)] = tono * 0.72
        if a < 0.14:                       # techo en punta
            img[(y >= b) & (np.abs(x - x0) < a * 0.65 * (1 - (y - b) / 0.10)) & (y < b + 0.10)] = C((0.62, 0.30, 0.18))
        else:                              # almenas
            img[(np.abs(x - x0) < a / 2) & (y >= b) & (y < b + 0.03) & ((x - x0) / 0.03 % 2 < 1)] = tono
        for vy in np.arange(b - 0.07, 0.3, -0.10):
            img[(np.abs(np.abs(x - x0) - a * 0.2) < 0.010) & (np.abs(y - vy) < 0.022)] = tono * 0.35
    frente = ondas(0.26, 0.04)
    img[y < frente] = (C(cerca) * (0.80 + 0.25 * np.sin(x * 60 + 5 * np.sin(y * 40)))[..., None])[y < frente]
    for _ in range(int(5 * largo)):        # copas y matas
        x0, y0, r = az.uniform(0, largo), az.uniform(0.18, 0.30), az.uniform(0.05, 0.11)
        if az.random() < 0.45:
            tronco = (np.abs(x - x0 - 0.02 * np.sin(y * 14)) < 0.012) & (y > y0 - 0.05) & (y < 0.62)
            img[tronco] = C((0.36, 0.24, 0.14))
            y0, r = 0.68, r * 1.5
        d = np.hypot(x - x0, (y - y0) * 1.25)
        copa = d < r * (1 + 0.12 * np.sin(8 * np.arctan2(y - y0, x - x0)))
        img[copa] = (C(cerca) * (1.25 - 0.55 * d / r)[..., None])[copa]
    n = h / 16                             # azulejos de 15 cm en un panel de 2,4 m
    yy, xx = np.mgrid[0:h, 0:w]
    img[(xx % n < 1) | (yy % n < 1)] *= 0.86
    m = int(h * 0.035)
    for tira in (np.s_[:m], np.s_[-m:], np.s_[:, :m], np.s_[:, -m:]):
        img[tira] = guarda
    return np.clip(img, 0, 1).astype(np.float32)


# Paño de 6 x 2,45 m de pared, según las fotos de cada estación.
def _con_guardas(img, zocalo=None, friso=None):
    h = img.shape[0]
    if zocalo is not None:
        img[:zocalo.shape[0]] = zocalo
    if friso is not None:
        img[h - friso.shape[0]:] = friso
    return img


def pano(ident, h=512, w=1024):
    if ident == "GeneralSanMartin":        # placas de cemento gris (2023)
        img = azulejos(h, w, 2, 5, (0.60, 0.59, 0.59), 3, 0.03, 0.75)
        img *= (1 + 0.03 * np.random.default_rng(4).standard_normal((h // 8, w // 8)).repeat(8, 0).repeat(8, 1))[..., None]
        return _con_guardas(img, azulejos(40, w, 1, 20, (0.72, 0.71, 0.69), 5))
    if ident == "Lavalle":
        guarda = np.concatenate([np.ones((20, w, 3), np.float32) * C((0.34, 0.09, 0.07)), ornamento(56, w, 20, (0.48, 0.10, 0.16), ORO, (0.36, 0.52, 0.72)),
                                 np.ones((14, w, 3), np.float32) * C((0.34, 0.09, 0.07))])
        return _con_guardas(azulejos(h, w, 16, 40, (0.88, 0.86, 0.70), 6), guarda, guarda[:40])
    if ident == "AvenidaDeMayo":
        img = azulejos(h, w, 16, 40, (0.20, 0.50, 0.36), 7, 0.28, 0.65)
        marron = lambda alto, k: azulejos(alto, w, 1, 40, (0.56, 0.27, 0.13), k, 0.25, 0.65)
        img[96:108], img[-60:-48] = marron(12, 8), marron(12, 9)
        img[96:-48, :12], img[96:-48, w // 2:w // 2 + 12] = (0.52, 0.25, 0.12), (0.52, 0.25, 0.12)
        return _con_guardas(img, marron(64, 10), marron(24, 11))
    if ident in ("DiagonalNorte", "Independencia", "Moreno", "SanJuan"):
        color, fondo, a, b, oscuro = {
            "DiagonalNorte": ((0.90, 0.81, 0.56), AZUL_TALAVERA, ORO, (0.62, 0.74, 0.86), (0.10, 0.16, 0.40)),
            "Independencia": ((0.90, 0.84, 0.50), (0.88, 0.88, 0.82), (0.16, 0.26, 0.56), (0.42, 0.58, 0.40), (0.12, 0.18, 0.42)),
            "Moreno": ((0.84, 0.80, 0.62), (0.26, 0.32, 0.80), (0.82, 0.68, 0.32), (0.10, 0.28, 0.24), (0.24, 0.09, 0.12)),
            "SanJuan": ((0.88, 0.87, 0.80), (0.90, 0.90, 0.86), (0.18, 0.32, 0.72), ORO, (0.14, 0.24, 0.56))}[ident]
        img = azulejos(h, w, 16, 40, color, 12 + len(ident))
        img = _con_guardas(img, ornamento(96, w, 24, fondo, a, b), ornamento(26, w, 48, oscuro, ORO if ident != "Independencia" else BLANCO, a))
        p = pilastra(h - 96 - 26, 104, fondo, a, b, oscuro)
        for x in (0, w // 2):
            img[96:h - 26, x + 20:x + 124] = p
            for q in (x + 8, x + 124):     # guarda de piezas lisas a cada lado
                img[96:h - 26, q:q + 12] = C(oscuro) * 1.2
        return img
    if ident == "Retiro":                  # placas claras tipo mármol
        return azulejos(h, w, 2, 5, (0.80, 0.77, 0.66), 21, 0.05, 0.62)
    return azulejos(h, w, 2, 5, (0.84, 0.84, 0.82), 22, 0.02, 0.70)


# cielo, lejos, cerca, piedra y guarda de los murales de cada estación
MURALES = {
    "GeneralSanMartin": ((0.40, 0.62, 0.84), (0.44, 0.60, 0.38), (0.36, 0.56, 0.22), (0.84, 0.80, 0.74), (0.28, 0.28, 0.30)),
    "Lavalle": ((0.84, 0.86, 0.76), (0.80, 0.70, 0.36), (0.16, 0.42, 0.44), (0.88, 0.74, 0.34), (0.40, 0.10, 0.12)),
    "DiagonalNorte": ((0.14, 0.24, 0.62), (0.40, 0.52, 0.30), (0.20, 0.40, 0.30), (0.78, 0.60, 0.34), (0.80, 0.62, 0.24)),
    "Moreno": ((0.80, 0.80, 0.66), (0.60, 0.62, 0.40), (0.24, 0.42, 0.24), (0.74, 0.62, 0.44), (0.30, 0.12, 0.10)),
    "SanJuan": ((0.52, 0.70, 0.86), (0.50, 0.62, 0.44), (0.34, 0.50, 0.24), (0.88, 0.82, 0.74), (0.16, 0.28, 0.62))}


def pintar(pintor, est, estilo):
    """Materiales propios de una estación. pintor: moderno.Pintor."""
    ident, nombre = est["id"], estilo.get("corto", est["nombre"])
    material = lambda clave, img, **k: pintor._material(clave + ident, img, **k)
    material("MMuro", pano(ident), tope=1024)
    mancha = texturas.leer(os.path.join(HORNEADAS, "mancha.png"))[..., :3].astype(np.float32) / 255   # horneada en Blender
    i = np.arange(256) * mancha.shape[0] // 256
    cielo = revoque(estilo["cielo"], sum(map(ord, ident))) * mancha[i][:, i][::-1]
    pintor._material("MCielo" + ident, cielo.astype(np.float32), tope=512)
    pintor._material("MCanto", None, (0.40, 0.39, 0.38), textura="Tunnel_Concrete.png", tope=512)
    pintor._material("MBaranda", None, (0.10, 0.16, 0.42))
    if ident in MURALES:
        for k in (0, 1):
            material(f"MMural{k}", paisaje(256, 1024, sum(map(ord, ident)) + 7 * k, *MURALES[ident]), tope=1024)
    # Cenefa azul corrida: 12 m por 0,45 m, con el nombre, el sentido y la salida.
    for clave, destino in linea.DESTINOS.items():
        img = np.ones((128, 2048, 3), np.float32) * C(linea.COLOR)
        img[:, 1500:1860] = 0.94
        for texto, cx, cy, alto, color, ancho in ((nombre, 0.20, 0.5, 0.50, (1, 1, 1), 0.34), ("a " + destino, 0.47, 0.46, 0.32, (1, 1, 1), 0.20),
                                                  ("Salida", 0.82, 0.5, 0.40, linea.COLOR, 0.12)):
            pintor._escribir(img, texto, cx, cy, alto, color, ancho, 2)
        pintor._material("MCenefa" + ident + clave, img, emite=True, tope=2048)
    # Piso claro de 30 cm con triángulos de color cada 2,4 m.
    if "piso" in estilo:
        img = azulejos(512, 512, 8, 8, estilo["piso"][0], 31, 0.03, 0.82)
        y, x = np.mgrid[0:512, 0:512]
        t = (y > 192) & (y < 320) & (np.abs(x - 256) < (320 - y) * 1.0)
        img[t] = img[t] * 0.35 + 0.65 * C(estilo["piso"][1])
        material("MPiso", img, tope=512)
        unity.MATERIALES["MPiso" + ident]["mosaico"] = [0.5, 0.5]   # la imagen cubre 2,4 m y el andén se mide cada 1,2 m
    if est["tipo"] == "arcos":             # machones del muro central, 1,7 x 1,9 m
        if ident == "AvenidaDeMayo":
            img = azulejos(256, 256, 13, 11, (0.24, 0.52, 0.36), 33, 0.28, 0.65)
            centro = azulejos(256, 256, 13, 11, (0.62, 0.36, 0.12), 34, 0.45, 0.65)
            img[60:215, 82:174] = centro[60:215, 82:174]
            img[-20:] = azulejos(20, 256, 1, 11, (0.56, 0.27, 0.13), 35, 0.25)
        else:
            img = azulejos(256, 256, 13, 11, (0.86, 0.85, 0.68), 36)
            img[:36], img[-24:] = ornamento(36, 256, 7, (0.48, 0.10, 0.16), ORO, (0.36, 0.52, 0.72)), (0.36, 0.10, 0.08)
        material("MPilar", img, tope=256)
    if ident == "Retiro":                  # columnas de venecitas, de cuatro colores
        az = np.random.default_rng(50)
        for k, color in enumerate(((0.52, 0.18, 0.12), (0.62, 0.48, 0.14), (0.20, 0.42, 0.18), (0.16, 0.24, 0.50))):
            tono = az.uniform(0.55, 1.5, (24, 24, 1)) * C(color) + az.random((24, 24, 3)) * 0.10
            img = tono.repeat(8, 0).repeat(8, 1).astype(np.float32)
            img[::8], img[:, ::8] = img[::8] * 0.6, img[:, ::8] * 0.6
            pintor._material(f"MVenecitas{k}", np.clip(img, 0, 1), tope=256)
    if ident == "Constitucion":
        az = np.random.default_rng(51)
        granito = np.clip(0.10 + 0.05 * az.standard_normal((128, 128, 1)), 0.03, 0.4) * np.ones(3)
        pintor._material("MGranito", granito.astype(np.float32), tope=256)
        vidrio = np.ones((256, 256, 3), np.float32) * C((0.80, 0.90, 0.92))
        y, x = np.mgrid[0:256, 0:256]
        vidrio *= (0.92 + 0.08 * np.sin(x / 40.0) * np.sin(y / 33.0))[..., None]
        vidrio[(x % 64 < 3) | (y % 128 < 4)] = (0.42, 0.45, 0.46)
        pintor._material("MVidrio", vidrio.astype(np.float32), emite=True, tope=256)


HORNEADAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "texturas")
EQUIPO = {"hormigon": "CBoveda", "balasto": "CBalasto", "piezas": os.path.join(os.path.dirname(HORNEADAS), "piezas.blend")}


def materiales_tunel():
    """Materiales del túnel, de sus piezas y del equipamiento de los andenes: imágenes horneadas en Blender desde texturas/texturas.blend."""
    for nombre, png, tope, emite in (("CBoveda", "boveda", 1024, False), ("CBalasto", "balasto", 512, False), ("CAcero", "acero", 256, False),
                                     ("CCable", "cable", 256, False), ("CCaja", "caja", 256, False)):
        unity.MATERIALES[nombre] = {"color": [1.0, 1.0, 1.0, 1.0], "textura": os.path.join(HORNEADAS, png + ".png"), "mosaico": [1.0, 1.0],
                                    "emision": None, "tope": tope}
    for nombre, png in (("SInox", "inox"), ("SPerforado", "perforado"), ("SVerde", "verde"), ("CHormigon", "hormigon")):   # equipamiento de los andenes
        unity.MATERIALES[nombre] = {"color": [1.0, 1.0, 1.0, 1.0], "textura": os.path.join(HORNEADAS, png + ".png"), "mosaico": [1.0, 1.0],
                                    "emision": None, "tope": 256}
    for nombre, color in (("SBlanco", (0.90, 0.90, 0.88)), ("SNegro", (0.05, 0.05, 0.05))):
        unity.MATERIALES[nombre] = {"color": [*color, 1.0], "textura": None, "mosaico": [1.0, 1.0], "emision": None, "tope": 16}
    unity.MATERIALES["CLuz"] = {"color": [1.0, 0.97, 0.88, 1.0], "textura": None, "mosaico": [1.0, 1.0], "emision": [1.0, 1.0, 1.0], "tope": 16}
