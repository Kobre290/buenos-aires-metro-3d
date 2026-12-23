"""Construye una ruta completa para Open Rails en build/.

    python herramientas/construir_ruta.py linea_a [--sin-formas | --solo=EXPRESION]

--sin-formas reescribe vías, señales, andenes y recorridos con las formas ya construidas (unos segundos).
--solo rehace únicamente las formas cuyo nombre empieza con la expresión regular, por ejemplo --solo=est_lima.
"""
import importlib
import json
import os
import shutil
import subprocess
import sys
import time

from construir import BLENDER, RAIZ
from ruta import formatos
from ruta.red import Red
from ruta.trazado import Via


def _mover(de, a, intentos=20):
    """Cambia de lugar una carpeta; reintenta porque el antivirus o el simulador pueden tenerla abierta un momento."""
    for i in range(intentos):
        try:
            return os.replace(de, a)
        except PermissionError:
            if i == intentos - 1:
                sys.exit("No se pudo mover %s: está en uso. Cerrar Open Rails y volver a construir." % os.path.relpath(de, RAIZ))
            time.sleep(0.5)


PROCESOS = max(2, min(6, (os.cpu_count() or 4) // 2))


def formas(d, origen, destino, temporal, solo):
    """Reparte las formas entre varios Blender y devuelve los objetos a colocar en el mundo."""
    logs = [os.path.join(RAIZ, "build", f"{d.ID}_{g}.log") for g in range(PROCESOS)]
    procesos = []
    for g, log in enumerate(logs):
        with open(log, "w", encoding="utf-8") as f:
            procesos.append(subprocess.Popen(
                [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python",
                 os.path.join(RAIZ, "herramientas", "blender", "exportar_escenografia.py"), "--",
                 origen, destino, temporal, str(g), str(PROCESOS), *([solo] if solo else [])], stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT))
    objetos, fallas = [], []
    for g, (p, log) in enumerate(zip(procesos, logs)):
        p.wait()
        with open(log, encoding="utf-8", errors="replace") as f:
            salida = f.read()
        print("".join(x + "\n" for x in salida.splitlines() if x.startswith(("FORMA est", "TEXTURAS", "WARNING"))), end="")
        if p.returncode or "SBA_OK" not in salida:
            fallas.append(f"{salida[-2500:]}\nFalló en Blender el proceso {g}")
            continue
        with open(os.path.join(temporal, f"objetos_{g}.json"), encoding="utf-8") as f:
            objetos += json.load(f)
    if fallas:
        sys.exit("\n".join(fallas))
    return objetos


def main(nombre, con_formas=True, solo=None):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    origen = os.path.join(RAIZ, "rutas", nombre)
    if not os.path.exists(os.path.join(origen, "definicion.py")):
        sys.exit(f"No existe rutas/{nombre}/definicion.py")
    sys.path[:0] = [origen, os.path.join(RAIZ, "rutas", "comun")]
    d = importlib.import_module("definicion")
    final = os.path.join(RAIZ, "build", "ROUTES", d.ID)
    temporal = os.path.join(RAIZ, "build", "tmp", d.ID)
    lista = os.path.join(temporal, "objetos.json")
    # Se arma aparte: la ruta que ya funciona solo se reemplaza cuando la nueva está completa.
    destino = os.path.join(RAIZ, "build", "tmp", d.ID + "_nueva")
    shutil.rmtree(destino, ignore_errors=True)
    if con_formas and not solo:
        shutil.rmtree(temporal, ignore_errors=True)
        os.makedirs(temporal)
        os.makedirs(destino)
        objetos = formas(d, origen, destino, temporal, None)
    else:
        for c in ("SHAPES", "TEXTURES"):
            shutil.copytree(os.path.join(final, c), os.path.join(destino, c))
        with open(lista, encoding="utf-8") as f:
            objetos = json.load(f)
        if solo:
            nuevos = formas(d, origen, destino, temporal, solo)
            nombres = {o["archivo"] for o in nuevos}
            objetos = [o for o in objetos if o["archivo"] not in nombres] + nuevos
    with open(lista, "w", encoding="utf-8") as f:
        json.dump(objetos, f)
    vias = [Via(n, v) for n, v in d.vias()]
    red = Red(vias, d.enlaces({v.nombre: v for v in vias}))
    paradas = formatos.generar(destino, d, red, objetos, os.path.join(RAIZ, "build"))
    with open(os.path.join(temporal, "paradas.json"), "w", encoding="utf-8") as f:
        json.dump(paradas, f, ensure_ascii=False, indent=1)
    os.makedirs(os.path.dirname(final), exist_ok=True)
    vieja = os.path.join(RAIZ, "build", "tmp", d.ID + "_vieja")
    shutil.rmtree(vieja, ignore_errors=True)
    if os.path.exists(final):
        _mover(final, vieja)   # primero se aparta: si está en uso, la ruta anterior queda entera
    _mover(destino, final)
    shutil.rmtree(vieja, ignore_errors=True)
    print("Ruta escrita en", os.path.relpath(final, RAIZ), "con", len(objetos), "formas")


if __name__ == "__main__":
    argumentos = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(argumentos) != 1:
        sys.exit(__doc__)
    main(argumentos[0], "--sin-formas" not in sys.argv, next((a[7:] for a in sys.argv if a.startswith("--solo=")), None))
