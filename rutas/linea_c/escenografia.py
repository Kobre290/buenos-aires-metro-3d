"""Lista de formas a construir de la línea C. Se ejecuta dentro de Blender."""
import definicion as d
import estaciones
import pintura
from boveda import luz_boveda, tunel_abovedado
from malla import iluminar
from planta import en_eje
from tunel import envolvente, secciones, senal, telon, tunel, tuneles  # noqa: F401 (senal la usa el exportador)


def _abovedado(materiales, v1, v2, s0, s1, plano):
    pintura.materiales_tunel()
    m, ancla = tunel_abovedado(v1, v2, s0, s1, plano, pintura.EQUIPO)
    return iluminar([m.fin("Tunel")], materiales, luz_boveda), ancla


def formas(v1, v2):
    """[(nombre, peso, función(materiales) -> (objetos, ancla))] de toda la línea."""
    r = []
    for est in d.ESTACIONES:
        r.append(("est_" + est["id"].lower(), 7, lambda m, e=est: (estaciones.construir(e, m), (e["eje"]["x"], e["eje"]["y"]))))
    enlaces = {n: (min(a, b), max(a, b)) for n, _, a, _, b in d.enlaces({v.nombre: v for v in (v1, v2)})}
    libres = [(a - 6, b + 6) for a, b in enlaces.values()]
    # Junto a las cabeceras el túnel es de techo plano con columnas de acero; el resto es abovedado.
    planos = [(0.0, enlaces["RE_12"][1] + 25), (enlaces["CO_12"][0] - 25, v1.largo)]
    n = 0
    for a, b, p, q, _, _ in tuneles(v1, v2):
        cortes = [p, *[x for t in planos for x in t if p < x < q], q]
        for c0, c1 in zip(cortes, cortes[1:]):
            plano = any(x <= c0 + 0.1 and c1 <= y + 0.1 for x, y in planos)
            partes = max(1, round((c1 - c0) / 60))
            for i in range(partes):
                s0, s1 = c0 + (c1 - c0) * i / partes, c0 + (c1 - c0) * (i + 1) / partes
                if plano:
                    f = lambda m, a=a, b=b, s0=s0, s1=s1: (pintura.materiales_tunel(), tunel(m, a, b, s0, s1, libres, equipo=pintura.EQUIPO))[1]
                else:
                    union = 0 if i == 0 and c0 > p else 1 if i == partes - 1 and c1 < q else None
                    f = lambda m, a=a, b=b, s0=s0, s1=s1, u=union: _abovedado(m, a, b, s0, s1, u)
                r.append((f"tunel_{n:03d}", 1, f))
                n += 1
    r += [(f"negro_{i:02d}", 1, lambda m, i=i: envolvente(m, i)) for i in range(len(secciones()) - 1)]
    for a, b in zip(d.ESTACIONES, d.ESTACIONES[1:]):
        s = (v1.cerca(*en_eje(a["eje"], 0, 0)) + v1.cerca(*en_eje(b["eje"], 0, 0))) / 2
        r.append(("negro_" + b["id"].lower(), 1, lambda m, s=s: telon(m, v1, v2, s)))
    return r
