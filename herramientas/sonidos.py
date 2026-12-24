"""Sonidos de trenes eléctricos, antiguos (motor de continua) y modernos (inversor), sintetizados (no hay grabaciones de terceros), y sus .sms de Open Rails."""
import array
import math
import os
import random
import shutil
import wave

F = 22050
PI2 = 2 * math.pi


def _ruido(n, paso_bajo, paso_alto=0.0, semilla=1):
    """Ruido filtrado con dos etapas de un polo; frecuencias en Hz."""
    az = random.Random(semilla)
    a, b = 1 - math.exp(-PI2 * paso_bajo / F), 1 - math.exp(-PI2 * paso_alto / F) if paso_alto else 0.0
    x = y = z = 0.0
    r = []
    for _ in range(n):
        x += a * (az.uniform(-1, 1) - x)
        y += a * (x - y)
        z += b * (y - z)
        r.append(y - z)
    m = max(map(abs, r))
    return [v / m for v in r]


def _sin_costura(r, cruce=0.25):
    """Funde el final con el comienzo para que el bucle no haga clic."""
    k = int(cruce * F)
    return [r[i] * (i / k) + r[len(r) - k + i] * (1 - i / k) for i in range(k)] + r[k:len(r) - k]


def _golpe(r, t0, f, dur, amp, semilla=0):
    """Golpe: tono amortiguado con algo de ruido."""
    az, i0 = random.Random(semilla), int(t0 * F)
    for i in range(int(dur * 6 * F)):
        if i0 + i >= len(r):
            break
        t = i / F
        r[i0 + i] += amp * math.exp(-t / dur) * (math.sin(PI2 * f * t) + 0.5 * math.sin(PI2 * f * 2.7 * t) + 0.5 * az.uniform(-1, 1))


def _suma(*partes):
    return [sum(v) for v in zip(*partes)]


def _por(r, g):
    return [v * g for v in r]


def motor():
    """Motor de continua y engranaje a 10 m/s; el simulador cambia el tono con la velocidad."""
    n, base = 2 * F, 110.0   # frecuencias múltiplos de 0,5 Hz: el bucle cierra solo
    tonos = ((1, .5), (2, .35), (3, .25), (6.5, .30), (7, .12), (13, .10))
    r = [sum(a * math.sin(PI2 * base * k * i / F) for k, a in tonos) * (1 + .18 * math.sin(PI2 * 9 * i / F)) for i in range(n)]
    return r


def motor_ca():
    """Motor de alterna y engranaje helicoidal: más agudo y parejo que el de continua."""
    n, base = 2 * F, 174.0
    tonos = ((1, .30), (2, .16), (4, .30), (4.5, .10), (8, .12))
    return _suma([sum(a * math.sin(PI2 * base * k * i / F) for k, a in tonos) for i in range(n)], _por(_ruido(n, 1800, 500, 14), .06))


def inversor():
    """Portadora fija del inversor, que se oye al arrancar y al frenar."""
    return [(.6 * math.sin(PI2 * 1050 * i / F) + .3 * math.sin(PI2 * 2100 * i / F) + .15 * math.sin(PI2 * 3150 * i / F))
            * (.75 + .25 * math.sin(PI2 * 12 * i / F)) for i in range(2 * F)]


def puerta_avisa():
    """Pitidos y cierre."""
    pip = [.35 * math.sin(PI2 * 1760 * i / F) * (1 if (i / F) % .3 < .16 else 0) for i in range(int(.9 * F))]
    return [v + (pip[i] if i < len(pip) else 0) for i, v in enumerate(puertas(1))]


def rodadura():
    n = int(4.25 * F)
    return _sin_costura(_suma(_ruido(n, 260, 40, 3), _por(_ruido(n, 1500, 500, 4), .30)))


def juntas():
    r = [0.0] * F
    for t, f in ((0.02, 95), (0.21, 88)):   # los dos ejes de un bogie
        _golpe(r, t, f, .035, 1.0, int(t * 100))
        _golpe(r, t, 640, .012, .35, 7)
    return r


def compresor():
    r = _por(_ruido(int(2.25 * F), 500, 60, 9), .35)
    r = _sin_costura(r)
    return [v + .5 * max(0, math.sin(PI2 * 8 * i / F)) ** 3 * math.sin(PI2 * 74 * i / F) for i, v in enumerate(r)]


def aire(dur, semilla):
    r = _ruido(int(dur * F), 7000, 1500, semilla)
    return [v * min(1, i / 300) * math.exp(-3.2 * i / len(r)) for i, v in enumerate(r)]


def puertas(cierra):
    n = int(1.6 * F)
    r = [v * .35 * min(1, i / 2000) * max(0, 1 - i / (1.35 * F)) for i, v in enumerate(_ruido(n, 900, 150, 21 + cierra))]
    _golpe(r, .02, 180, .02, .5, 5)
    _golpe(r, 1.22 if cierra else 1.05, 85, .05, 1.0, 6)
    return r


def bocina():
    n = F
    return [sum(a * math.sin(PI2 * f * i / F + .4 * math.sin(PI2 * f * i / F)) for f, a in ((311, .5), (370, .5), (622, .2)))
            for i in range(n)]


def chirrido():
    n = int(2.25 * F)
    r = _sin_costura(_por(_ruido(n, 5000, 2200, 31), .5))
    return [v + .3 * math.sin(PI2 * 2350 * i / F + 3 * math.sin(PI2 * 5 * i / F)) for i, v in enumerate(r)]


SONIDOS = {"motor": motor, "rodadura": rodadura, "juntas": juntas, "compresor": compresor, "chirrido": chirrido, "bocina": bocina,
           "aire_afloja": lambda: aire(1.6, 11), "aire_aplica": lambda: aire(.9, 12),
           "puerta_abre": lambda: puertas(0), "puerta_cierra": lambda: puertas(1)}
MODERNOS = {**SONIDOS, "motor": motor_ca, "inversor": inversor, "puerta_cierra": puerta_avisa}


def _wav(ruta, r):
    m = max(map(abs, r)) or 1
    with wave.open(ruta, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(F)
        f.writeframes(array.array("h", (int(v / m * 26000) for v in r)).tobytes())


def _archivo(nombre):
    return f'( 1 File ( "sba_{nombre}.wav" -1 ) SelectionMethod ( SequentialSelection ) )'


def _curva(clase, control, puntos, grano):
    return (f"\t\t\t\t{clase} ( {control}\n\t\t\t\t\tCurvePoints ( {len(puntos)} {' '.join(f'{x:g} {y:g}' for x, y in puntos)} )\n"
            f"\t\t\t\t\tGranularity ( {grano:g} )\n\t\t\t\t)\n")


def _canal(volumen, disparos, curvas=""):
    lineas = "".join(f"\t\t\t\t\t{d}\n" for d in disparos)
    return (f"\t\t\tStream (\n\t\t\t\tPriority ( 5 )\n\t\t\t\tTriggers ( {len(disparos)}\n{lineas}\t\t\t\t)\n"
            f"{curvas}\t\t\t\tVolume ( {volumen:.3g} )\n\t\t\t)\n")


def _bucle(nombre, enciende, apaga):
    return [f"{enciende} StartLoop {_archivo(nombre)} )", f"{apaga} ReleaseLoopRelease ( ) )"]


def _una_vez(nombre, evento):
    return f"Discrete_Trigger ( {evento} PlayOneShot {_archivo(nombre)} )"


def _sms(camaras, g, motor, distancia, moderno=False):
    """camaras: desde qué vistas se oye. g: volumen general."""
    marcha = ("Variable_Trigger ( Speed_Inc_Past 0.3", "Variable_Trigger ( Speed_Dec_Past 0.3")
    canales = [
        _canal(g * .9, _bucle("rodadura", *marcha),
               _curva("VolumeCurve", "SpeedControlled", ((0, 0), (3, .25), (8, .7), (14, 1)), .3)
               + _curva("FrequencyCurve", "SpeedControlled", ((0, 14000), (14, 25000)), 200)),
        _canal(g * .8, [f"Dist_Travelled_Trigger ( Dist_Min_Max ( 17.9 18.1 ) Volume_Min_Max ( 0.8 1 ) PlayOneShot {_archivo('juntas')} )"],
               _curva("VolumeCurve", "SpeedControlled", ((0, .2), (4, .6), (12, 1)), .3)),
        _canal(g * .7, [_una_vez("puerta_abre", 105), _una_vez("puerta_cierra", 106)]),
        _canal(g * .5, [_una_vez("aire_afloja", 54), _una_vez("aire_aplica", 14)]),
        _canal(g * .35, ["Variable_Trigger ( Speed_Dec_Past 2.6 " + f"PlayOneShot {_archivo('chirrido')} )"]),
    ]
    if motor:
        canales += [
            _canal(g * .75, _bucle("motor", *marcha),
                   _curva("VolumeCurve", "Variable2Controlled", ((0, .22), (15, .5), (100, 1)), 1)
                   + _curva("FrequencyCurve", "SpeedControlled", ((0, 1800), (10, 22050), (16, 35000)), 60)),
            _canal(g * .4, _bucle("compresor", "Discrete_Trigger ( 12", "Discrete_Trigger ( 13")),
            _canal(g * .9, _bucle("bocina", "Discrete_Trigger ( 8", "Discrete_Trigger ( 9")),
        ]
    if motor and moderno:
        canales.append(_canal(g * .5, _bucle("inversor", "Variable_Trigger ( Speed_Inc_Past 0.1", "Variable_Trigger ( Speed_Dec_Past 0.1"),
                              _curva("VolumeCurve", "SpeedControlled", ((0, .2), (1, 1), (6, .5), (9, 0)), .2)))
    vistas = "".join(f"\t\t\t{c} ()\n" for c in camaras)
    return (f"Tr_SMS (\n\tScalabiltyGroup ( 5\n\t\tActivation (\n{vistas}\t\t\tDistance ( {distancia} )\n\t\t)\n"
            f"\t\tDeactivation (\n{vistas}\t\t\tDistance ( {distancia + 50} )\n\t\t)\n"
            f"\t\tVolume ( 1 )\n\t\tStreams ( {len(canales)}\n{''.join(canales)}\t\t)\n\t)\n)\n")


def generar(ident, carpeta, escribir, motor=True, clase="antiguo", copiar=None):
    """Escribe los .wav (o los copia de otra carpeta) y los tres .sms: exterior, pasajeros y cabina."""
    moderno = clase == "moderno"
    os.makedirs(carpeta, exist_ok=True)
    for nombre, f in (MODERNOS if moderno else SONIDOS).items():
        previo = os.path.join(copiar, f"sba_{nombre}.wav") if copiar else ""
        if copiar and copiar != carpeta and os.path.exists(previo):
            shutil.copy2(previo, carpeta)
        else:
            _wav(os.path.join(carpeta, f"sba_{nombre}.wav"), f())
    escribir(os.path.join(carpeta, ident + "_ext.sms"), "x1", _sms(("ExternalCam",), .9, motor, 300, moderno))
    escribir(os.path.join(carpeta, ident + "_int.sms"), "x1", _sms(("PassengerCam",), .6, motor, 60, moderno))
    escribir(os.path.join(carpeta, ident + "_cab.sms"), "x1", _sms(("CabCam",), .6, motor, 60, moderno))
