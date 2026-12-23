"""Lista de formas a construir de la línea A. Se ejecuta dentro de Blender."""
import definicion as d
import estaciones
from tunel import envolvente, secciones, senal, telon, tunel, tuneles  # noqa: F401 (senal la usa el exportador)

PLAYA = 62.0    # largo de las vías de maniobras de Primera Junta a cada lado de la estación


def formas(v1, v2):
    """[(nombre, peso, función(materiales) -> (objetos, ancla))] de toda la línea."""
    r, pesos = [], {"miserere": 9, "doble": 9, "isla": 6, "lateral": 6}
    for est in d.ESTACIONES:
        r.append(("est_" + est["id"].lower(), pesos.get(est["tipo"], 4),
                  lambda m, e=est: (estaciones.construir(e, m), (e["eje"]["x"], e["eje"]["y"]))))
    pj = d.E["PrimeraJunta"]
    p0, p1 = (v1.cerca(*d.en_eje(pj["eje"], d.x_via(pj, "VIA1"), s * (pj["largo"] / 2 + 0.3))) for s in (-1, 1))
    playas = [(p0 - PLAYA, p0, -1), (p1, p1 + PLAYA, 1)]
    libres = [(min(a, b) - 6, max(a, b) + 6) for _, _, a, _, b in d.enlaces({v.nombre: v for v in (v1, v2)})]
    n = 0
    for a, b, p, q, tabiques, cierre in tuneles(v1, v2):
        partes = max(1, round((q - p) / 60))
        for i in range(partes):
            s0, s1 = p + (q - p) * i / partes, p + (q - p) * (i + 1) / partes
            tab = tuple(k for k in tabiques if (k == 0 and i == 0) or (k == 1 and i == partes - 1))
            playa = [k for k in playas if a is not b and k[0] < s1 and s0 < k[1]]
            r.append((f"tunel_{n:03d}", 1, lambda m, a=a, b=b, s0=s0, s1=s1, tab=tab, c=cierre and i == partes - 1, k=playa:
                      tunel(m, a, b, s0, s1, libres, c, tab, [q[:2] for q in k], k[0][2] if k else 1)))
            n += 1
    r += [(f"negro_{i:02d}", 1, lambda m, i=i: envolvente(m, i)) for i in range(len(secciones()) - 1)]
    for a, b in zip(d.ESTACIONES, d.ESTACIONES[1:]):
        s = (v1.cerca(a["eje"]["x"], a["eje"]["y"]) + v1.cerca(b["eje"]["x"], b["eje"]["y"])) / 2
        r.append(("negro_" + b["id"].lower(), 1, lambda m, s=s: telon(m, v1, v2, s)))
    return r
