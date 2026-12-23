"""Construye un vehículo completo: Blender -> .s/.dds -> .eng/.sd/.con -> validación con Open Rails.

    python herramientas/construir.py a_brugeoise

Variables opcionales: BLENDER_EXE, OPENRAILS_DIR.
"""
import json
import os
import shutil
import subprocess
import sys

import config_or

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLENDER = os.environ.get("BLENDER_EXE", r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")
OPENRAILS = os.environ.get("OPENRAILS_DIR", r"C:\Program Files\Open Rails")
AQUI = os.path.join(RAIZ, "herramientas")


def main(nombre):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    carpeta = next((c for c in (os.path.join(RAIZ, "trenes", nombre), os.path.join(RAIZ, "pruebas", nombre))
                    if os.path.exists(os.path.join(c, "ficha.json"))), None)
    if carpeta is None:
        sys.exit(f"No hay ficha.json para '{nombre}'")
    with open(os.path.join(carpeta, "ficha.json"), encoding="utf-8") as f:
        ficha = json.load(f)
    if "simulacion" not in ficha:
        sys.exit(f"La ficha de '{nombre}' todavía no tiene datos de simulación: falta relevar dimensiones")

    trains = os.path.join(RAIZ, "build", "TRAINS")
    destino = os.path.join(trains, "TRAINSET", ficha["id"])
    consists = os.path.join(trains, "CONSISTS")
    shutil.rmtree(destino, ignore_errors=True)
    os.makedirs(destino)
    os.makedirs(consists, exist_ok=True)

    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python",
                        os.path.join(AQUI, "blender", "exportar_vehiculo.py"), "--", carpeta, destino],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    with open(os.path.join(RAIZ, "build", ficha["id"] + "_blender.log"), "w", encoding="utf-8") as f:
        f.write(r.stdout + r.stderr)
    for linea in r.stdout.splitlines():
        if linea.startswith(("AVISO", "Textura", "NOTE", "WARNING")):
            print(linea)
    if r.returncode or "SBA_OK" not in r.stdout:
        print((r.stdout + r.stderr)[-3000:])
        sys.exit("Falló la exportación desde Blender")

    config_or.generar(ficha, destino, consists)

    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        os.path.join(AQUI, "openrails", "validar.ps1"), "-Trains", trains, "-Id", ficha["id"],
                        "-Ficha", os.path.join(carpeta, "ficha.json"), "-OpenRails", OPENRAILS])
    sys.exit(r.returncode)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
