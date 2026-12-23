"""Escribe los archivos de una ruta de Open Rails a partir de vías, andenes y objetos."""
import math
import os

from . import perfil_via, senales

SIN_VDB = 4294967294
VACIO = 4294967295
FORMA_CAMBIO = 38000  # la única forma de cambio; los rieles se dibujan aparte


def escribir(ruta, tipo, texto):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-16", newline="") as f:
        f.write((f"SIMISA@@@@@@@@@@JINX0{tipo}t______\n\n" + texto).replace("\n", "\r\n"))


class Mundo:
    """Pasa de metros locales (este, norte) a cuadrícula + posición de Open Rails."""

    def __init__(self, origen, cota):
        self.o, self.cota = origen, cota

    def __call__(self, x, y):
        tx, tz = self.o["tile"]
        x, z = x + self.o["x"], y + self.o["z"]
        dx, dz = math.floor((x + 1024) / 2048), math.floor((z + 1024) / 2048)
        return tx + dx, tz + dz, x - 2048 * dx, z - 2048 * dz


def giro(rumbo):
    """QDirection para un objeto cuyo frente (+Z) apunta al rumbo dado."""
    return f"QDirection ( 0 {-math.sin(rumbo / 2):.8f} 0 {math.cos(rumbo / 2):.8f} )"


def generar(carpeta, d, red, objetos, base=None):
    """carpeta: ROUTES/<ID>. d: módulo definicion. red: Red. objetos: [{archivo, x, y}] orientados al norte.

    Devuelve las paradas de cada recorrido, para las pruebas: {id: [{estacion, inicio, fin, marca}]}.
    """
    mundo = Mundo(d.ORIGEN, d.COTA_RIEL)
    y = d.COTA_RIEL
    tiles = {}      # (tx, tz) -> [bloque]
    uid = {}

    def nuevo(tile):
        uid[tile] = uid.get(tile, 0) + 1
        tiles.setdefault(tile, [])
        return uid[tile]

    secciones, caminos, items, filas = [], [], [], {}
    for w in red.vectores:
        filas[w.numero] = []
        alto = y + (0.008 if w.via.nombre not in d.PRINCIPALES else 0)  # evita el parpadeo donde se pisan las vías
        for t in w.via.corte(w.desde, w.hasta):
            sec = 40000 + len(secciones)
            curva = 1 if t.radio else 0
            a, b = (t.angulo, abs(t.radio)) if curva else (t.largo, 0)
            secciones.append(f"\tTrackSection (\n\t\tSectionCurve ( {curva} ) {sec} {a:.6f} {b:.6g}\n\t)")
            caminos.append(f"\tTrackPath ( {sec} 1 {sec} )")
            tx, tz, px, pz = mundo(t.x, t.y)
            u = nuevo((tx, tz))
            usado = f"\t\t\tTrackSection (\n\t\t\t\tSectionCurve ( {curva} ) {sec} {a:.6f} {b:.6g}\n\t\t\t)\n"
            # Cinco lugares fijos: recta, curva, recta, curva, recta.
            lugares = [usado if i == curva else
                       f"\t\t\tTrackSection (\n\t\t\t\tSectionCurve ( {i % 2} ) {VACIO} 0 0\n\t\t\t)\n" for i in range(5)]
            tiles[(tx, tz)].append(
                f"\tDyntrack (\n\t\tUiD ( {u} )\n\t\tTrackSections (\n{''.join(lugares)}\t\t)\n"
                f"\t\tSectionIdx ( {sec} )\n\t\tElevation ( 0 )\n\t\tCollideFlags ( 583 )\n\t\tStaticFlags ( 00100000 )\n"
                f"\t\tPosition ( {px:.4f} {alto:g} {pz:.4f} )\n\t\t{giro(t.rumbo)}\n\t\tVDbId ( {SIN_VDB} )\n\t)\n")
            filas[w.numero].append(f"{sec} {sec} {tx} {tz} {u} 0 1 00 {tx} {tz} {px:.4f} {y:g} {pz:.4f} 0 {t.rumbo:.6f} 0")

    # Andenes: dos marcas en la vía por andén, más un objeto en el mundo que las une.
    for a in d.ANDENES:
        via = red.vias[a["via"]]
        ids = (len(items), len(items) + 1)
        a["progresivas"] = [via.cerca(*d.en_eje(a["eje"], a["x"], a[k])) for k in ("desde", "hasta")]
        a["marcas"] = ids
        w = red.vector_en(a["via"], a["progresivas"][0])
        if a["progresivas"][1] > w.hasta:
            raise ValueError(f"Hay un cambio dentro del andén {a['nombre']}")
        for i, s in zip(ids, a["progresivas"]):
            x, yy, _ = via.en(s)
            tx, tz, px, pz = mundo(x, yy)
            otro = ids[0] + ids[1] - i
            items.append(f"\t\tPlatformItem (\n\t\t\tTrItemId ( {i} )\n\t\t\tTrItemSData ( {s - w.desde:.3f} 00000006 )\n"
                         f"\t\t\tTrItemRData ( {px:.4f} {y:g} {pz:.4f} {tx} {tz} )\n"
                         f"\t\t\tPlatformTrItemData ( 00000000 {otro} )\n\t\t\tPlatformName ( \"{a['nombre']}\" )\n"
                         f"\t\t\tStation ( \"{a['estacion']}\" )\n\t\t\tPlatformMinWaitingTime ( 20 )\n"
                         f"\t\t\tPlatformNumPassengersWaiting ( 8 )\n\t\t)\n")
            w.items.append((s, i))
        x, yy, h = via.en(sum(a["progresivas"]) / 2)
        tx, tz, px, pz = mundo(x, yy)
        u = nuevo((tx, tz))
        lado = {"izquierda": "00000002", "derecha": "00000004"}[a["lado"]]
        tiles[(tx, tz)].append(
            f"\tPlatform (\n\t\tUiD ( {u} )\n\t\tPlatformData ( {lado} )\n\t\tTrItemId ( 0 {ids[0]} )\n"
            f"\t\tTrItemId ( 0 {ids[1]} )\n\t\tStaticFlags ( 00000000 )\n\t\tPosition ( {px:.4f} {y:g} {pz:.4f} )\n"
            f"\t\t{giro(h)}\n\t\tVDbId ( {SIN_VDB} )\n\t)\n")

    senales.colocar(d, red, mundo, y, items, tiles, nuevo)

    for o in objetos:
        tx, tz, px, pz = mundo(o["x"], o["y"])
        u = nuevo((tx, tz))
        tiles[(tx, tz)].append(
            f"\tStatic (\n\t\tUiD ( {u} )\n\t\tFileName ( {o['archivo']} )\n\t\tStaticFlags ( 00000100 )\n"
            f"\t\tPosition ( {px:.4f} {y:g} {pz:.4f} )\n\t\tQDirection ( 0 0 0 1 )\n\t\tVDbId ( {SIN_VDB} )\n\t)\n")

    for (tx, tz), bloques in tiles.items():
        escribir(os.path.join(carpeta, "WORLD", f"w{tx:+07d}{tz:+07d}.w"), "w0",
                 "Tr_Worldfile (\n" + "".join(bloques) + ")\n")

    nodos = []
    for n in red.nodos:
        x, yy, h = n.via.en(n.s)
        tx, tz, px, pz = mundo(x, yy)
        donde = f"\t\t\tUiD ( {tx} {tz} {n.numero} 0 {tx} {tz} {px:.4f} {y:g} {pz:.4f} 0 {h:.6f} 0 )\n"
        tocan = [n.punta] + n.ramas
        # 1 si el vector empieza en este nodo, 0 si termina.
        pines = "".join(f"\t\t\t\tTrPin ( {w.numero} {int(w.inicio is n)} )\n" for w in tocan)
        clase = "TrEndNode ( 0 )" if n.tipo == "extremo" else f"TrJunctionNode ( 0 {FORMA_CAMBIO} 0 )"
        nodos.append(f"\t\tTrackNode ( {n.numero}\n\t\t\t{clase}\n{donde}\t\t\tTrPins ( 1 {len(n.ramas)}\n{pines}\t\t\t)\n\t\t)\n")
    for w in red.vectores:
        refs = [i for _, i in sorted(w.items)]
        f = filas[w.numero]
        nodos.append(
            f"\t\tTrackNode ( {w.numero}\n\t\t\tTrVectorNode (\n\t\t\t\tTrVectorSections ( {len(f)}\n\t\t\t\t\t"
            + "\n\t\t\t\t\t".join(f) + "\n\t\t\t\t)\n"
            + f"\t\t\t\tTrItemRefs ( {len(refs)}\n" + "".join(f"\t\t\t\t\tTrItemRef ( {i} )\n" for i in refs)
            + "\t\t\t\t)\n\t\t\t)\n\t\t\tTrPins ( 1 1\n"
            + "".join(f"\t\t\t\tTrPin ( {n.numero} {int(n.punta is w)} )\n" for n in (w.inicio, w.fin)) + "\t\t\t)\n\t\t)\n")
    escribir(os.path.join(carpeta, f"{d.ID}.tdb"), "T0",
             f"TrackDB (\n\tSerial ( 1 )\n\tTrackNodes ( {len(nodos)}\n{''.join(nodos)}\t)\n"
             f"\tTrItemTable ( {len(items)}\n{''.join(items)}\t)\n)\n")
    escribir(os.path.join(carpeta, "tsection.dat"), "T0",
             f"TrackSections ( {40000 + len(secciones)}\n" + "\n".join(secciones) + "\n)\n"
             f"SectionIdx ( {len(caminos)}\n" + "\n".join(caminos) + "\n)\n")
    paradas = {r["id"]: _recorrido(carpeta, d, red, mundo, y, r) for r in d.RECORRIDOS}
    for r in d.RECORRIDOS:
        _servicio(carpeta, d, r, paradas[r["id"]])
    _fijos(carpeta, d, mundo, base)
    return paradas


def _servicio(carpeta, d, r, paradas):
    """Actividad con horario: es lo que llena el cuadro de próximas estaciones (F10) y la hoja de ruta (F1)."""
    hora = lambda s: f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"
    t, filas, hoja = d.SALIDA + d.PRIMERA, "", []
    for a, b in zip(paradas, paradas[1:]):   # la primera es donde ya está el tren
        tramo = b["fin"] - a["fin"] + (0 if not a["invierte"] else -2 * (a["fin"] - a["inicio"]))
        t += round((max(tramo, 0) / d.METROS_POR_SEGUNDO + d.POR_ESTACION) / 5) * 5
        sale = t + d.DETENCION
        filas += (f"\t\t\t\tArrivalTime ( {t} )\n\t\t\t\tDepartTime ( {sale} )\n\t\t\t\tSkipCount ( 0 )\n"
                  f"\t\t\t\tDistanceDownPath ( {b['fin']:.1f} )\n\t\t\t\tPlatformStartID ( {b['marca']} )\n")
        b["llega"], b["sale"] = t, sale
        hoja.append(f"{hora(t)}  {b['estacion']}")
        t = sale + (d.DAR_VUELTA if b["invierte"] else 0)   # el maquinista cambia de cabina
    escribir(os.path.join(carpeta, "SERVICES", r["id"] + ".srv"), "S0",
             f"Service_Definition (\n\tSerial ( 1 )\n\tName ( \"{r['nombre']}\" )\n\tTrain_Config ( {d.FORMACION} )\n"
             f"\tPathID ( {r['id']} )\n\tMaxWheelAcceleration ( 0.5 )\n\tEfficiency ( 0.9 )\n\tTimeTable (\n\t\tStartingSpeed ( 0 )\n\t)\n)\n")
    texto = "Para en todas las estaciones. F10 muestra la anterior, la próxima y la siguiente.\\n\\nLlegadas:\\n" + "\\n".join(hoja)
    minutos = -(-(t - d.SALIDA) // 60)
    escribir(os.path.join(carpeta, "ACTIVITIES", r["id"] + ".act"), "a1", f"""Tr_Activity (
	Serial ( 1 )
	Tr_Activity_Header (
		RouteID ( {d.ID} )
		Name ( "{r['nombre']}" )
		Description ( "Servicio con horario, para en todas las estaciones." )
		Briefing ( "{texto}" )
		CompleteActivity ( 1 )
		Type ( 0 )
		Mode ( 2 )
		StartTime ( {d.SALIDA // 3600} {d.SALIDA % 3600 // 60} {d.SALIDA % 60} )
		Season ( 1 )
		Weather ( 0 )
		PathID ( {r['id']} )
		StartingSpeed ( 0 )
		Duration ( {minutos // 60} {minutos % 60} )
		Difficulty ( 0 )
		Animals ( 0 )
		Workers ( 0 )
	)
	Tr_Activity_File (
		Player_Service_Definition ( {r['id']}
			Player_Traffic_Definition ( {d.SALIDA}
{filas}			)
		)
		NextServiceUID ( 1 )
		NextActivityObjectUID ( 32786 )
	)
)
""")


def _recorrido(carpeta, d, red, mundo, y, r):
    puntos = []   # (vía, progresiva, invierte)
    for k, p in enumerate(r["puntos"]):
        via = red.vias[p[0]]
        if p[1] is None:   # un enlace entero, en el sentido en que venga el tren
            anterior = puntos[-1][0]
            w = next(w for w in red.vectores if w.via is via)
            extremos = [w.inicio, w.fin] if w.inicio.via.nombre == anterior else [w.fin, w.inicio]
            puntos += [(n.via.nombre, n.s, False) for n in extremos]
        else:
            puntos.append((p[0], p[1] if p[1] >= 0 else via.largo + p[1], len(p) > 2))
    cambios = {(n.via.nombre, round(n.s, 3)) for n in red.nodos if n.tipo == "cambio"}
    todos, tramos = [], []
    for a, b in zip(puntos, puntos[1:]):
        todos.append(a)
        if a[0] == b[0]:
            tramos.append((a[0], a[1], b[1]))
            medio = sorted(s for v, s in cambios if v == a[0] and min(a[1], b[1]) + 0.01 < s < max(a[1], b[1]) - 0.01)
            todos += [(a[0], s, False) for s in (medio if b[1] > a[1] else medio[::-1])]
        else:
            tramos.append((None, 0, next(v.largo for v in red.vias.values() if v.nombre in [p[0] for p in r["puntos"] if p[1] is None])))
    todos.append(puntos[-1])
    pdp, nodos = "", ""
    for i, (v, s, invierte) in enumerate(todos):
        x, yy, _ = red.vias[v].en(s)
        tx, tz, px, pz = mundo(x, yy)
        pdp += f"\tTrackPDP ( {tx} {tz} {px:.4f} {y:g} {pz:.4f} {'2 0' if (v, round(s, 3)) in cambios else '1 1'} )\n"
        nodos += f"\t\tTrPathNode ( {int(invierte):08d} {i + 1 if i + 1 < len(todos) else VACIO} {VACIO} {i} )\n"
    escribir(os.path.join(carpeta, "PATHS", r["id"] + ".pat"), "P0",
             f"Serial ( 1 )\nTrackPDPs (\n{pdp})\nTrackPath (\n\tTrPathName ( {r['id']} )\n"
             f"\tName ( \"{r['nombre']}\" )\n\tTrPathStart ( \"{r['desde']}\" )\n\tTrPathEnd ( \"{r['hasta']}\" )\n"
             f"\tTrPathNodes ( {len(todos)}\n{nodos}\t)\n)\n")
    # Andenes en orden, con la distancia desde el comienzo del recorrido.
    paradas, base = [], 0.0
    for n, (v, a, b) in enumerate(tramos):
        for q in d.ANDENES:
            if q["via"] == v and min(a, b) - 10 <= q["progresivas"][0] and q["progresivas"][1] <= max(a, b) + 10:
                e = sorted(base + abs(s - a) * (1 if (s - a) * (b - a) >= 0 else -1) for s in q["progresivas"])
                paradas.append({"estacion": q["estacion"], "inicio": e[0], "fin": e[1], "marca": q["marcas"][int(b > a)],
                                "lado": q["lado"] if b > a else {"izquierda": "derecha", "derecha": "izquierda"}[q["lado"]], "tramo": n, "invierte": 0.0})
        base += abs(b - a)
    # En la última parada antes de invertir se anota a qué distancia está el punto de inversión.
    paradas.sort(key=lambda q: q["fin"])
    recorrido = 0.0
    for i, (p, a, b) in enumerate(tramos):
        recorrido += abs(b - a)
        if i + 1 < len(tramos) and p and tramos[i + 1][0] == p:
            for q in [q for q in paradas if q["tramo"] == i][-1:]:
                q["invierte"] = recorrido
            paradas = [q for q in paradas if not (q["tramo"] == i + 1 and q["inicio"] < recorrido + 200)]
    return paradas


def _fijos(carpeta, d, mundo, base):
    """base: carpeta que contiene GLOBAL y ROUTES."""
    x, z = mundo(d.PLAZA["x"], d.PLAZA["y"])[2:]
    tx, tz = mundo(d.PLAZA["x"], d.PLAZA["y"])[:2]
    climas = "".join(f"\t\t{e}{c} ( subte.env )\n" for e in ("Spring", "Summer", "Autumn", "Winter")
                     for c in ("Clear", "Rain", "Snow"))
    escribir(os.path.join(carpeta, f"{d.ID}.trk"), "r1", f"""Tr_RouteFile (
	RouteID ( {d.ID} )
	Name ( "{d.NOMBRE}" )
	Description ( "{d.DESCRIPCION}" )
	FileName ( {d.ID} )
	Electrified ( 1 )
	OverheadWireHeight ( {d.ALTURA_CATENARIA}m )
	MaxLineVoltage ( {d.TENSION} )
	SpeedLimit ( 13.89m/s )
	MilepostUnitsKilometers ( )
	TrackGauge ( 1.435m )
	ORTSForceSuperElevation ( 0 )
	ORTSOpenDoorsInAITrains ( 1 )
	Environment (
{climas}	)
	RouteStart ( {tx} {tz} {x:.2f} {z:.2f} )
)
""")
    escribir(os.path.join(carpeta, "ENVFILES", "subte.env"), "e0", "world (\n)\n")
    senales.configuracion(carpeta, escribir)
    # Un tipo de vía sin sonidos propios todavía.
    escribir(os.path.join(carpeta, "ttype.dat"), "t0", "1\nTrackType ( \"Subte\" \"\" \"\" )\n")
    escribir(os.path.join(carpeta, "TrackProfiles", "TrProfile.stf"), "p0", perfil_via.texto())
    # Archivos de sonido vacíos: Open Rails no arranca sin ingame.sms.
    for s in ("ingame", "clear_in", "clear_ex", "rain_in", "rain_ex", "snow_in", "snow_ex"):
        escribir(os.path.join(carpeta, "SOUND", s + ".sms"), "x1", "Tr_SMS (\n)\n")
    base = base or os.path.dirname(os.path.dirname(carpeta))
    escribir(os.path.join(base, "GLOBAL", "tsection.dat"), "T0",
             "TrackSections ( 40000\n\tTrackSection ( 1\n\t\tSectionSize ( 1.435 10 )\n\t)\n\tTrackSection ( 2\n\t\tSectionSize ( 1.435 10 )\n"
             "\t\tSectionCurve ( 100 5 )\n\t)\n)\n"
             f"TrackShapes ( {FORMA_CAMBIO + 1}\n\tTrackShape ( {FORMA_CAMBIO}\n\t\tFileName ( cambio.s )\n\t\tNumPaths ( 2 )\n"
             "\t\tSectionIdx ( 1 0 0 0 0 1 )\n\t\tSectionIdx ( 1 0 0 0 0 2 )\n\t\tMainRoute ( 0 )\n\t\tClearanceDist ( 25 )\n\t)\n)\n")
