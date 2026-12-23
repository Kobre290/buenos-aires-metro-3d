"""Red de vías: parte cada vía en los cambios y numera los nodos como los espera Open Rails.

Un nodo de vía es un extremo, un cambio o un vector (el tramo entre dos de los anteriores).
Convención de Open Rails para los terminales (TrPin): 1 = se entra al vector por su comienzo, o al cambio por el
lado de la punta; 0 = por el final, o por el lado de las dos ramas.
"""
import math

from .trazado import Via


class Nodo:
    def __init__(self, tipo, via, s):
        self.tipo, self.via, self.s = tipo, via, s   # tipo: "extremo" o "cambio"
        self.punta, self.ramas = None, []            # vectores que tocan el nodo
        self.numero = 0


class Vector:
    def __init__(self, via, desde, hasta, inicio, fin):
        self.via, self.desde, self.hasta, self.inicio, self.fin = via, desde, hasta, inicio, fin
        self.numero, self.items = 0, []


def enlace(nombre, a, sa, b, sb):
    """Vía que sale de a en sa y entra en b en sb, con dos curvas opuestas del mayor radio posible."""
    x0, y0, h0 = a.en(sa)
    x1, y1, h1 = b.en(sb)
    t = math.dist((x0, y0), (x1, y1)) / 4
    v = [(x0, y0), (x0 + t * math.sin(h0), y0 + t * math.cos(h0)), (x1 - t * math.sin(h1), y1 - t * math.cos(h1)), (x1, y1)]
    radios = []
    for a, b, c in zip(v, v[1:], v[2:]):
        giro = abs((math.atan2(c[0] - b[0], c[1] - b[1]) - math.atan2(b[0] - a[0], b[1] - a[1]) + math.pi) % (2 * math.pi) - math.pi)
        radios.append(min(2000.0, 0.99 * min(t, math.dist(v[1], v[2]) / 2) / math.tan(giro / 2)))
    return Via(nombre, [v[0], (*v[1], radios[0]), (*v[2], radios[1]), v[3]])


def con_radios(puntos, maximo=2000.0, parte=0.49):
    """Redondea cada vértice con el mayor radio que entra entre sus vecinos."""
    r = [(puntos[0][0], puntos[0][1])]
    for a, b, c in zip(puntos, puntos[1:], puntos[2:]):
        h1, h2 = math.atan2(b[0] - a[0], b[1] - a[1]), math.atan2(c[0] - b[0], c[1] - b[1])
        giro = abs((h2 - h1 + math.pi) % (2 * math.pi) - math.pi)
        cabe = parte * min(math.dist(a[:2], b[:2]), math.dist(b[:2], c[:2]))
        r.append((b[0], b[1], min(maximo, cabe / math.tan(giro / 2)) if giro > 1e-6 else 0))
    return r + [(puntos[-1][0], puntos[-1][1])]


class Red:
    def __init__(self, vias, enlaces=()):
        """vias: [Via]. enlaces: [(nombre, via_a, s_a, via_b, s_b)], se recorren de a hacia b."""
        self.vias = {v.nombre: v for v in vias}
        self.nodos, self.vectores = [], []
        cortes = {v.nombre: [] for v in vias}
        for nombre, a, sa, b, sb in enlaces:
            va, vb = self.vias[a], self.vias[b]
            v = enlace(nombre, va, sa, vb, sb)
            na, nb = Nodo("cambio", va, sa), Nodo("cambio", vb, sb)
            cortes[a].append((sa, na, +1))
            cortes[b].append((sb, nb, -1))
            self.vias[nombre] = v
            self.vectores.append(Vector(v, 0.0, v.largo, na, nb))
            na.ramas.append(self.vectores[-1])
            nb.ramas.append(self.vectores[-1])
        for v in vias:
            previo, s0 = Nodo("extremo", v, 0.0), 0.0
            puntos = [(previo, 0)] + [(n, k) for _, n, k in sorted(cortes[v.nombre], key=lambda c: c[0])]
            puntos.append((Nodo("extremo", v, v.largo), 0))
            self.nodos += [n for n, _ in puntos]
            for (p, kp), (q, kq) in zip(puntos, puntos[1:]):
                w = Vector(v, p.s, q.s, p, q)
                self.vectores.append(w)
                # Cambio de punta (+1): el tramo que llega es la punta. De talón (-1): el que sale.
                if p.tipo == "cambio" and kp > 0:
                    p.ramas.insert(0, w)
                else:
                    p.punta = w
                if q.tipo == "cambio" and kq < 0:
                    q.ramas.insert(0, w)
                else:
                    q.punta = w
        for i, n in enumerate(self.nodos + self.vectores):
            n.numero = i + 1

    def vector_en(self, via, s):
        return next(v for v in self.vectores if v.via.nombre == via and v.desde - 1e-6 <= s <= v.hasta + 1e-6)

    def camino(self, puntos):
        """[(via, s)] -> lista de (via, s, es_cambio) pasando por los cambios intermedios."""
        r = []
        for (va, sa), (vb, sb) in zip(puntos, puntos[1:]):
            r.append((va, sa, False))
            if va == vb:
                s0, s1 = sorted((sa, sb))
                medio = [n.s for n in self.nodos if n.tipo == "cambio" and n.via.nombre == va and s0 + 1e-6 < n.s < s1 - 1e-6]
                r += [(va, s, True) for s in sorted(medio, reverse=sb < sa)]
        return r + [(*puntos[-1], False)]
