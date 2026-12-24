"""Genera .eng/.wag, .sd y .con de Open Rails a partir de ficha.json."""
import os

import sonidos


def _escribir(ruta, tipo, texto):
    cabecera = f"SIMISA@@@@@@@@@@JINX0{tipo}t______\r\n\r\n"
    with open(ruta, "w", encoding="utf-16", newline="") as f:
        f.write(cabecera + texto.replace("\n", "\r\n"))


def _vistas(f):
    """Cámara de pasajero (dentro del propio coche) y cabina 3D."""
    texto = ""
    for clave, bloque, archivo, posicion in (("pasajero", "Inside", None, "PassengerCabinHeadPos"),
                                             ("cabina", "ORTS3DCab", "ORTS3DCabFile", "ORTS3DCabHeadPos")):
        v = f.get("vistas", {}).get(clave)
        if v:
            num = lambda n: " ".join(f"{x:g}" for x in v[n])
            texto += f"\t{bloque} (\n" + (f"\t\tSound ( {f['id']}_int.sms )\n" if bloque == "Inside" else "") + (f"\t\t{archivo} ( {f['id']}.s )\n" if archivo else "")
            texto += f"\t\t{posicion} ( {num('posicion')} )\n\t\tRotationLimit ( {num('limite')} )\n\t\tStartDirection ( {num('direccion')} )\n\t)\n"
    return texto


def _cvf():
    """Palancas de la cabina 3D: relaciona cada mando con los fotogramas de su nodo animado."""
    def palanca(tipo, valores, cuadros):
        pos = " ".join(str(round(v * cuadros)) for v in valores)
        return f"""\t\tLever (
			Type ( {tipo} LEVER )
			Position ( 0 0 1 1 )
			Graphic ( nada.ace )
			NumFrames ( {cuadros + 1} {cuadros + 1} 1 )
			NumPositions ( {len(valores)} {pos} )
			NumValues ( {len(valores)} {' '.join(f'{v:g}' for v in valores)} )
			ScaleRange ( 0 1 )
			Orientation ( 0 )
			DirIncrease ( 0 )
			MouseControl ( 1 )
		)
"""
    return ("Tr_CabViewFile (\n\tCabViewType ( 1 )\n\tCabViewControls ( 2\n" + palanca("THROTTLE", [i / 8 for i in range(9)], 8)
            + palanca("TRAIN_BRAKE", [i / 10 for i in range(11)], 10) + "\t)\n)\n")


def _vagon(f):
    s = f["simulacion"]
    d = s["davis"]
    aviso = '\tComment ( "PARAMETROS FISICOS PROVISORIOS - ver ficha.json" )\n' if s.get("provisorio") else ""
    # Sin esta línea el simulador lo toma como coche de carga y no atiende las paradas del horario.
    pasajeros = f"\tPassengerCapacity ( {s['pasajeros']} )\n" if s.get("pasajeros") else ""
    return f"""Wagon ( {f['id']}
{aviso}\tName ( "{f['nombre']}" )
	Type ( {'Engine' if s['motor'] else 'Carriage'} )
	WagonShape ( {f['id']}.s )
	Size ( {f['ancho_m']}m {f['alto_m']}m {f['largo_m']}m )
	Mass ( {s['masa_t']}t )
	WheelRadius ( {f['radio_rueda_m']}m )
	ORTSTrackGauge ( {f['trocha_m']}m )
	ORTSLengthBogieCentre ( {f['entre_bogies_m']}m )
	ORTSRigidWheelBase ( {f['empate_bogie_m']}m )
	ORTSNumberAxles ( {4 - s['ejes_motores'] if s['motor'] else 4} )
	ORTSNumberBogies ( 2 )
	NumWheels ( 4 )
{pasajeros}	Coupling (
		Type ( Automatic )
		CouplingHasRigidConnection ( 1 )
		Spring (
			Stiffness ( 1e6N/m 5e6N/m )
			Damping ( 1e6N/m/s 1e6N/m/s )
			Break ( 1e6N 1e6N )
			r0 ( 0cm 1cm )
		)
	)
	ORTSBearingType ( Roller )
	ORTSDavis_A ( {d['a_N']}N )
	ORTSDavis_B ( {d['b_Nsm']}N/m/s )
	ORTSDavis_C ( {d['c_Ns2m2']} )
	ORTSAdhesion ( ORTSCurtius_Kniffler ( 7.5 44 0.161 0.7 ) )
	BrakeEquipmentType ( "Distributor, Auxiliary_Reservoir" )
	BrakeSystemType ( "Air_single_pipe" )
	MaxBrakeForce ( {s['freno_kN']}kN )
	MaxHandbrakeForce ( {round(s['freno_kN'] / 3, 1)}kN )
	BrakeCylinderPressureForMaxBrakeBrakeForce ( 50psi )
	TripleValveRatio ( 2.5 )
	MaxReleaseRate ( 15 )
	MaxApplicationRate ( 15 )
	MaxAuxilaryChargingRate ( 20 )
	ORTSDoors (
		ClosingDelay ( {s['puertas_s']}s )
		OpeningDelay ( {s['puertas_s']}s )
	)
{_vistas(f)}	Sound ( {f['id']}_ext.sms )
)
"""


def _motor(f):
    s = f["simulacion"]
    # Sin CabView en Engine, Open Rails no busca la cabina 3D.
    cabina = f"\tCabView ( {f['id']}.cvf )\n" if "cabina" in f.get("vistas", {}) else ""
    puntos = "\n".join(f"\t\t\t\tNotch ( {i / 8:g} 0 Dummy )" for i in range(9))
    return f"""
Engine ( {f['id']}
	Wagon ( {f['id']} )
	Name ( "{f['nombre']}" )
	Type ( Electric )
	Description ( "{f['descripcion']}" )
{cabina}	Sound ( {f['id']}_cab.sms )
	MaxPower ( {s['potencia_kW']}kW )
	MaxForce ( {s['fuerza_kN']}kN )
	MaxContinuousForce ( {round(s['fuerza_kN'] * 0.7, 1)}kN )
	MaxVelocity ( {s['velocidad_max_kmh']}km/h )
	WheelRadius ( {f['radio_rueda_m']}m )
	ORTSNumberDriveAxles ( {s['ejes_motores']} )
	NumWheels ( {s['ejes_motores']} )
	AirBrakesMainMaxAirPressure ( 120 )
	AirBrakesCompressorRestartPressure ( 100 )
	AirBrakesMainResVolume ( 10 )
	TrainBrakesControllerMinPressureReduction ( 6 )
	TrainBrakesControllerMaxApplicationRate ( 15 )
	TrainBrakesControllerMaxReleaseRate ( 15 )
	TrainBrakesControllerEmergencyApplicationRate ( 50 )
	TrainBrakesControllerFullServicePressureDrop ( 20 )
	TrainBrakesControllerMaxSystemPressure ( 70 )
	BrakesTrainBrakeType ( "Air_single_pipe" )
	DoesBrakeCutPower ( 1 )
	EngineControllers (
		Throttle ( 0 1 0.125 0
			NumNotches ( 9
{puntos}
			)
		)
		Brake_Train ( 0 1 0.05 0
			NumNotches ( 4
				Notch ( 0 0 TrainBrakesControllerReleaseStart )
				Notch ( 0.25 0 TrainBrakesControllerSelfLapStart )
				Notch ( 0.35 1 TrainBrakesControllerGraduatedSelfLapLimitedStart )
				Notch ( 0.95 0 TrainBrakesControllerEmergencyStart )
			)
		)
		DirControl ( -1 0 1 1 )
		Horn ( 0 1 0 )
		PantographToggle1 ( 0 1 1 )
		Headlights ( 0 0.25 1 0 )
	)
)
"""


def generar(f, trainset, consists, primero=None):
    """trainset: carpeta del vehículo. consists: carpeta CONSISTS. primero: de dónde copiar los .wav si ya se hicieron."""
    motor = f["simulacion"]["motor"]
    texto = _vagon(f) + (_motor(f) if motor else "")
    _escribir(os.path.join(trainset, f["id"] + (".eng" if motor else ".wag")), "D0", texto)

    sonidos.generar(f["id"], os.path.join(trainset, "SOUND"), _escribir, bool(motor), f.get("sonido", "antiguo"), os.path.join(primero, "SOUND") if primero else None)

    if "cabina" in f.get("vistas", {}):
        _escribir(os.path.join(trainset, "CABVIEW3D", f["id"] + ".cvf"), "h0", _cvf())

    a, h, l = f["ancho_m"] / 2, f["alto_m"], f["largo_m"] / 2
    _escribir(os.path.join(trainset, f["id"] + ".sd"), "t1", f"""shape ( {f['id']}.s
	ESD_Detail_Level ( 0 )
	ESD_Alternative_Texture ( 0 )
	ESD_Bounding_Box ( {-a} 0.1 {-l} {a} {h} {l} )
)
""")

    if "formacion" not in f:
        return
    ident = f.get("consist", f["id"])
    _formacion(f, ident, f["formacion"], consists)
    if f.get("invertida"):   # el mismo tren con la otra cabina adelante
        _formacion(f, f["invertida"], [{**c, "girado": not c.get("girado")} for c in f["formacion"][::-1]], consists)


def _formacion(f, ident, coches, consists):
    nombre, filas = f.get("nombre_tren", f["nombre"]), []
    for i, c in enumerate(coches):
        clase = "Wagon" if c.get("remolque") else "Engine"
        giro = "\t\t\tFlip ( )\n" if c.get("girado") else ""
        filas.append(f"\t\t{clase} (\n{giro}\t\t\tUiD ( {i} )\n\t\t\t{clase}Data ( {c['vehiculo']} {c.get('carpeta', c['vehiculo'])} )\n\t\t)\n")
    vmax = f["simulacion"]["velocidad_max_kmh"] / 3.6
    _escribir(os.path.join(consists, ident + ".con"), "D0", f"""Train (
	TrainCfg ( {ident}
		Name ( "{nombre}" )
		Serial ( 1 )
		MaxVelocity ( {vmax:.3f} 1 )
		NextWagonUID ( {len(filas)} )
		Durability ( 1 )
{''.join(filas)}	)
)
""")
