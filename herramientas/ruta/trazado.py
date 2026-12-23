"""Geometría en planta de una vía: rectas y arcos de círculo encadenados.

Metros. x = este, y = norte. El rumbo se mide desde el norte, en sentido horario.
"""
import bisect
import math


class Tramo:
    def __init__(self, x, y, rumbo, largo, radio=0.0):
        """radio > 0 dobla a la derecha, < 0 a la izquierda, 0 es recta."""
        self.x, self.y, self.rumbo, self.largo, self.radio = x, y, rumbo, largo, radio

    @property
    def angulo(self):
        return self.largo / self.radio if self.radio else 0.0

    def en(self, s):
        """(x, y, rumbo) a s metros del comienzo."""
        h = self.rumbo
        if not self.radio:
            return self.x + s * math.sin(h), self.y + s * math.cos(h), h
        r, a = self.radio, s / self.radio
        cx, cy = self.x + r * math.cos(h), self.y - r * math.sin(h)
        return cx - r * math.cos(h + a), cy + r * math.sin(h + a), h + a


class Via:
    def __init__(self, nombre, vertices, paso=100.0):
        """vertices: [(x, y, radio)], el radio redondea ese vértice. paso: largo máximo de cada tramo."""
        self.nombre, self.tramos, self._inicios = nombre, [], []
        p = [(v[0], v[1]) for v in vertices]
        radios = [v[2] if len(v) > 2 else 0 for v in vertices]
        rumbos = [math.atan2(b[0] - a[0], b[1] - a[1]) for a, b in zip(p, p[1:])]
        recorte = [0.0] * len(p)
        for i in range(1, len(p) - 1):
            giro = (rumbos[i] - rumbos[i - 1] + math.pi) % (2 * math.pi) - math.pi
            recorte[i] = radios[i] * math.tan(abs(giro) / 2)
        for i in range(len(p) - 1):
            recta = math.dist(p[i], p[i + 1]) - recorte[i] - recorte[i + 1]
            if recta < 0:
                raise ValueError(f"{nombre}: las curvas de los vértices {i} y {i + 1} se pisan ({recta:.1f} m)")
            h = rumbos[i]
            x, y = p[i][0] + recorte[i] * math.sin(h), p[i][1] + recorte[i] * math.cos(h)
            self._agregar(x, y, h, recta, 0.0, paso)
            if i + 1 < len(p) - 1 and recorte[i + 1] > 1e-6:
                giro = (rumbos[i + 1] - h + math.pi) % (2 * math.pi) - math.pi
                x, y = x + recta * math.sin(h), y + recta * math.cos(h)
                radio = math.copysign(radios[i + 1], giro)
                self._agregar(x, y, h, abs(giro) * radios[i + 1], radio, paso)
        self.largo = sum(t.largo for t in self.tramos)

    def _agregar(self, x, y, h, largo, radio, paso):
        if largo < 0.01:
            return
        n = math.ceil(largo / paso)
        for _ in range(n):
            t = Tramo(x, y, h, largo / n, radio)
            self.tramos.append(t)
            x, y, h = t.en(t.largo)

    def corte(self, desde, hasta):
        """Tramos entre dos progresivas."""
        r, s = [], 0.0
        for t in self.tramos:
            a, b = max(desde, s), min(hasta, s + t.largo)
            if b - a > 1e-4:
                r.append(Tramo(*t.en(a - s), b - a, t.radio))
            s += t.largo
        return r

    def _donde(self, s):
        if len(self._inicios) != len(self.tramos):
            self._inicios, a = [], 0.0
            for t in self.tramos:
                self._inicios.append(a)
                a += t.largo
        return max(0, bisect.bisect_right(self._inicios, s) - 1)

    def en(self, s):
        i = self._donde(max(s, 0.0))
        return self.tramos[i].en(max(s, 0.0) - self._inicios[i])

    def cerca(self, x, y):
        """Progresiva del punto de la vía más cercano a (x, y)."""
        self._donde(0.0)
        # Un punto de un tramo no puede estar más cerca que la distancia a su comienzo menos su largo.
        d = [math.dist((t.x, t.y), (x, y)) for t in self.tramos]
        tope, mejor = min(d) + 1e-6, None
        for i, t in enumerate(self.tramos):
            if d[i] - t.largo > tope:
                continue
            n = max(2, int(t.largo / 2))
            for k in range(n + 1):
                s = t.largo * k / n
                q = math.dist(t.en(s)[:2], (x, y))
                if mejor is None or q < mejor[0]:
                    mejor = (q, self._inicios[i] + s)
                    tope = min(tope, q)
        a, b = mejor[1] - 2.5, mejor[1] + 2.5
        for _ in range(40):
            c, e = a + (b - a) / 3, b - (b - a) / 3
            if math.dist(self.en(c)[:2], (x, y)) < math.dist(self.en(e)[:2], (x, y)):
                b = e
            else:
                a = c
        return min(max((a + b) / 2, 0.0), self.largo)
