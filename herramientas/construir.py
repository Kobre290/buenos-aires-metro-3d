"""Construye un vehículo completo: Blender -> .s/.dds -> .eng/.sd/.con -> validación con Open Rails.

    python herramientas/construir.py a_brugeoise

Variables opcionales: BLENDER_EXE, OPENRAILS_DIR.
"""
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import config_or

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLENDER = os.environ.get("BLENDER_EXE", r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")
OPENRAILS = os.environ.get("OPENRAILS_DIR", r"C:\Program Files\Open Rails")
AQUI = os.path.join(RAIZ, "herramientas")


def vehiculos(ficha):
    """Una ficha por vehículo. Con "vehiculos", cada uno parte de los datos comunes y suma los de su tipo y los propios."""
    if "vehiculos" not in ficha:
        return [ficha]
    comun = {k: v for k, v in ficha.items() if k not in ("vehiculos", "tipos")}
    r = []
    for v in ficha["vehiculos"]:
        tipo = ficha["tipos"][v["tipo"]]
        r.append({**comun, **tipo, **v, "simulacion": {**ficha["simulacion"], **tipo.get("simulacion", {})},
                  "nombre": f"{ficha['nombre']} - {v['numero']}", "nombre_tren": ficha["nombre"], "consist": ficha["id"]})
    return r


def exportar(ficha, carpeta, destino):
    """Blender -> .s y .dds. Devuelve los avisos."""
    tmp = os.path.join(RAIZ, "build", "tmp", "trenes")
    os.makedirs(tmp, exist_ok=True)
    datos = os.path.join(tmp, ficha["id"] + ".json")
    with open(datos, "w", encoding="utf-8") as f:
        json.dump(ficha, f, ensure_ascii=False, indent=1)
    propia = os.path.join(tmp, ficha["id"] + "_tmp")   # los generadores usan archivos temporales de nombre fijo
    os.makedirs(propia, exist_ok=True)
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python",
                        os.path.join(AQUI, "blender", "exportar_vehiculo.py"), "--", carpeta, destino, datos],
                       env={**os.environ, "TEMP": propia, "TMP": propia}, capture_output=True, text=True, encoding="utf-8", errors="replace")
    with open(os.path.join(RAIZ, "build", ficha["id"] + "_blender.log"), "w", encoding="utf-8") as f:
        f.write(r.stdout + r.stderr)
    if r.returncode or "SBA_OK" not in r.stdout:
        sys.exit(f"Falló la exportación de {ficha['id']} desde Blender:\n" + (r.stdout + r.stderr)[-3000:])
    return datos, [q for q in r.stdout.splitlines() if q.startswith(("AVISO", "NOTE", "WARNING"))]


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
    consists = os.path.join(trains, "CONSISTS")
    os.makedirs(consists, exist_ok=True)
    fichas = vehiculos(ficha)
    destinos = [os.path.join(trains, "TRAINSET", f["id"]) for f in fichas]
    for d in destinos:
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
    with ThreadPoolExecutor(3) as grupo:   # tres Blender a la vez
        salidas = list(grupo.map(lambda q: exportar(q[0], carpeta, q[1]), zip(fichas, destinos)))
    for f, d, (_, avisos) in zip(fichas, destinos, salidas):
        for a in avisos:
            print(f["id"], a)
        config_or.generar(f, d, consists, destinos[0])

    # Se valida cuando ya están todos: la formación nombra a los demás vehículos.
    validar = lambda q: subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(AQUI, "openrails", "validar.ps1"),
                                        "-Trains", trains, "-Id", q[0]["id"], "-Ficha", q[1][0], "-OpenRails", OPENRAILS],
                                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    with ThreadPoolExecutor(3) as grupo:
        pruebas = list(grupo.map(validar, zip(fichas, salidas)))
    for f, p in zip(fichas, pruebas):
        texto = p.stdout + p.stderr
        print(f"== {f['id']}\n" + (texto if len(fichas) == 1 or p.returncode else texto.strip().splitlines()[-1]))
    sys.exit(max(p.returncode for p in pruebas))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
