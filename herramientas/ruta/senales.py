"""Señales luminosas de bloqueo automático: rojo, amarillo y verde.

La ubicación es supuesta (no hay planos): una a la salida de cada andén, una a la entrada, intermedias en los tramos
largos y una antes de cada zona de cambios. Van sobre la pared exterior, a la izquierda del sentido de marcha.
"""
import math
import os

FORMA, TIPO = "sba_senal.s", "SBA_BLOQUEO"
LATERAL, ALTURA = 1.72, 2.45     # del eje de la vía y sobre el riel, al centro de la caja
LUCES = ((0.26, "verde"), (0.0, "amarillo"), (-0.26, "rojo"))
ENTRADA, SEPARACION = 60.0, 420.0


def ubicaciones(d, red):
    """[(vía, progresiva, sentido)]: sentido +1 hacia San Pedrito, -1 hacia Plaza de Mayo."""
    r = []
    for nombre, sentido in zip(d.PRINCIPALES, (1, -1)):
        via = red.vias[nombre]
        cambios = [n.s for n in red.nodos if n.tipo == "cambio" and n.via.nombre == nombre]
        # Todo en distancias recorridas en el sentido de marcha.
        u = lambda s: s if sentido > 0 else via.largo - s
        andenes = sorted(sorted(map(u, a["progresivas"])) for a in d.ANDENES if a["via"] == nombre)
        zonas = sorted(map(u, cambios))
        puntos = []
        for k, (a, b) in enumerate(andenes):
            if k:
                desde, hasta = andenes[k - 1][1] + 3.0, a - ENTRADA
                en_zona = [z for z in zonas if desde < z < a]
                if en_zona:
                    hasta = min(hasta, min(en_zona) - 12.0)
                if hasta - desde > 150:
                    n = max(1, round((hasta - desde) / SEPARACION))
                    puntos += [desde + (hasta - desde) * (i + 1) / n for i in range(n)]
            if b + 20 < via.largo and k + 1 < len(andenes):
                puntos.append(b + 1.8)
        r += [(nombre, u(p), sentido) for p in puntos]
    # Salidas a contramano de las cabeceras, para volver por los enlaces.
    for a in d.ANDENES:
        if a["estacion"] == d.ESTACIONES[0]["nombre"] and a["via"] == d.PRINCIPALES[1]:
            r.append((a["via"], a["progresivas"][1] + 1.8, 1))
        if a["estacion"] == d.ESTACIONES[-1]["nombre"] and a["via"] == d.PRINCIPALES[0]:
            r.append((a["via"], a["progresivas"][0] - 1.8, -1))
    return r


def colocar(d, red, mundo, y, items, tiles, nuevo):
    from .formatos import SIN_VDB, giro
    for nombre, s, sentido in ubicaciones(d, red):
        via, w, i = red.vias[nombre], red.vector_en(nombre, s), len(items)
        x, yy, h = via.en(s)
        tx, tz, px, pz = mundo(x, yy)
        items.append(f"\t\tSignalItem (\n\t\t\tTrItemId ( {i} )\n\t\t\tTrItemSData ( {s - w.desde:.3f} 00000006 )\n"
                     f"\t\t\tTrItemRData ( {px:.4f} {y:g} {pz:.4f} {tx} {tz} )\n"
                     f"\t\t\tTrSignalType ( 00000000 {int(sentido < 0)} 0 {TIPO} )\n\t\t)\n")
        w.items.append((s, i))
        h += 0 if sentido > 0 else math.pi
        x, yy = x - LATERAL * math.cos(h), yy + LATERAL * math.sin(h)
        tx, tz, px, pz = mundo(x, yy)
        u = nuevo((tx, tz))
        tiles[(tx, tz)].append(
            f"\tSignal (\n\t\tUiD ( {u} )\n\t\tFileName ( {FORMA} )\n\t\tStaticFlags ( 00000100 )\n"
            f"\t\tPosition ( {px:.4f} {y:g} {pz:.4f} )\n\t\t{giro(h)}\n\t\tVDbId ( {SIN_VDB} )\n\t\tSignalSubObj ( 00000001 )\n"
            f"\t\tSignalUnits ( 1\n\t\t\tSignalUnit ( 0\n\t\t\t\tTrItemId ( 0 {i} )\n\t\t\t)\n\t\t)\n\t)\n")


def configuracion(carpeta, escribir):
    luces = "".join(f"\t\t\tSignalLight ( {k} {color}\n\t\t\t\tPosition ( 0 {ALTURA + dz:.3f} 0.17 )\n\t\t\t\tRadius ( 0.085 )\n\t\t\t)\n"
                    for k, (dz, color) in enumerate(LUCES))
    estados = "".join(f"\t\t\tSignalDrawState ( {k} {color}\n\t\t\t\tDrawLights ( 1\n\t\t\t\t\tDrawLight ( {k} )\n\t\t\t\t)\n\t\t\t)\n"
                      for k, (_, color) in enumerate(LUCES))
    escribir(os.path.join(carpeta, "sigcfg.dat"), "G0", f"""LightTextures ( 1
	LightTex ( luz sba_luz.ace 0 0 1 1 )
)
LightsTab ( 3
	LightsTabEntry ( verde Colour ( 255 40 255 120 ) )
	LightsTabEntry ( amarillo Colour ( 255 255 190 30 ) )
	LightsTabEntry ( rojo Colour ( 255 255 30 20 ) )
)
SignalTypes ( 1
	SignalType ( {TIPO}
		SignalFnType ( NORMAL )
		SignalLightTex ( luz )
		ORTSDayGlow ( 2.0 )
		ORTSNightGlow ( 2.0 )
		SignalLights ( 3
{luces}		)
		SignalDrawStates ( 3
{estados}		)
		SignalAspects ( 3
			SignalAspect ( STOP rojo )
			SignalAspect ( APPROACH_1 amarillo )
			SignalAspect ( CLEAR_2 verde )
		)
		SignalNumClearAhead ( 4 )
	)
)
SignalShapes ( 1
	SignalShape ( "{FORMA}" "Bloqueo automático"
		SignalSubObjs ( 1
			SignalSubObj ( 0 MAIN "Luces"
				SigSubType ( SIGNAL_HEAD )
				SigSubSType ( {TIPO} )
			)
		)
	)
)
ScriptFiles (
	ScriptFile ( sigscr.dat )
)
""")
    with open(os.path.join(carpeta, "sigscr.dat"), "w", encoding="utf-16", newline="") as f:
        f.write(f"""REM Bloqueo de tres aspectos: rojo si el tramo está ocupado, amarillo si la próxima está en rojo.

SCRIPT {TIPO}
	extern float	block_state ();
	extern float	next_sig_lr ();
	extern float	def_draw_state ();
	extern float	state;
	extern float	draw_state;

	state = SIGASP_STOP;
	if (block_state () ==# BLOCK_CLEAR)
	{{
		if (next_sig_lr (SIGFN_NORMAL) ==# SIGASP_STOP)
		{{
			state = SIGASP_APPROACH_1;
		}}
		else
		{{
			state = SIGASP_CLEAR_2;
		}}
	}}
	draw_state = def_draw_state (state);
""".replace("\n", "\r\n"))
