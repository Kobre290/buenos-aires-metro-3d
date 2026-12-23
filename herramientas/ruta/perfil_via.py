"""Sección de la vía (balasto con durmientes y rieles). Open Rails la extruye a lo largo de cada tramo."""

ANCHO, LARGO = 2.6, 2.25  # metros que cubre la textura del balasto; tres durmientes cada 0,75 m


def _linea(nombre, puntos, dv):
    filas = "".join(f"\t\t\t\tVertex ( Position ( {x:.4f} {y:.4f} 0 ) Normal ( {nx} {ny} 0 ) TexCoord ( {u} 0 ) )\n"
                    for x, y, nx, ny, u in puntos)
    return f"\t\t\tPolyline (\n\t\t\t\tName ( {nombre} )\n\t\t\t\tDeltaTexCoord ( 0 {dv} )\n{filas}\t\t\t)\n"


def _item(nombre, textura, lineas):
    return (f"\t\tLODItem (\n\t\t\tName ( {nombre} )\n\t\t\tTexName ( {textura} )\n\t\t\tShaderName ( TexDiff )\n"
            f"\t\t\tLightModelName ( OptFullBright )\n\t\t\tAlphaTestMode ( 0 )\n\t\t\tTexAddrModeName ( Wrap )\n"
            f"\t\t\tESD_Alternative_Texture ( 0 )\n\t\t\tMipMapLevelOfDetailBias ( 0 )\n{''.join(lineas)}\t\t)\n")


def texto(trocha=1.435):
    m = ANCHO / 2
    cama = _item("Cama", "sba_via.ace", [_linea("Cama", [(-m, -0.12, 0, 1, 0), (m, -0.12, 0, 1, 1)], round(1 / LARGO, 5))])
    rieles = []
    for lado in ("Izquierdo", "Derecho"):
        c = (trocha / 2 + 0.035) * (-1 if lado == "Izquierdo" else 1)
        rieles += [
            _linea("Cabeza" + lado, [(c - 0.035, 0, 0, 1, 0.1), (c + 0.035, 0, 0, 1, 0.4)], 0.5),
            _linea("CaraA" + lado, [(c - 0.035, -0.13, -1, 0, 0.6), (c - 0.035, 0, -1, 0, 0.9)], 0.5),
            _linea("CaraB" + lado, [(c + 0.035, 0, 1, 0, 0.6), (c + 0.035, -0.13, 1, 0, 0.9)], 0.5)]
    return (f"TrProfile (\n\tName ( Subte )\n\tLODMethod ( CompleteReplacement )\n\tChordSpan ( 1 )\n"
            f"\tPitchControl ( ChordLength )\n\tPitchControlScalar ( 5 )\n\tTrackGauge ( {trocha}m )\n"
            f"\tSuperElevationMethod ( None )\n\tLOD (\n\t\tCutoffRadius ( 1500 )\n{cama}"
            f"{_item('Rieles', 'sba_riel.ace', rieles)}\t)\n)\n")
