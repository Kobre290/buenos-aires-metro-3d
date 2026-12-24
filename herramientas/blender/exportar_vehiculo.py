"""Se ejecuta dentro de Blender. Lo llama herramientas/construir.py.

blender -b --factory-startup --python exportar_vehiculo.py -- <carpeta del vehículo> <carpeta de salida> [ficha.json ya resuelta]
"""
import json
import os
import runpy
import shutil
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sba import exportador, reglas, texturas  # noqa: E402

origen, destino, *resuelta = sys.argv[sys.argv.index("--") + 1:]


def convertir(destino):
    """Pasa a DDS las texturas que usa la escena. Las que ya están en la salida se copian."""
    rutas = {bpy.path.abspath(m.msts.BaseColorFilepath) for m in bpy.data.materials
             if m.users and m.msts.BaseColorFilepath}
    for png in sorted(rutas):
        nombre = os.path.splitext(os.path.basename(png))[0]
        dds = os.path.join(destino, nombre + ".dds")
        previa = os.path.join(os.path.dirname(destino), nombre + ".dds")
        if os.path.exists(previa):
            shutil.copy2(previa, dds)
        else:
            print("Textura", nombre, texturas.png_a_dds(png, dds))


def main():
    with open(resuelta[0] if resuelta else os.path.join(origen, "ficha.json"), encoding="utf-8") as f:
        ficha = json.load(f)
    # Los coches de una formación comparten generador: su .blend y sus texturas quedan junto a la ficha resuelta.
    blend = os.path.join(os.path.dirname(resuelta[0]) if "consist" in ficha else os.path.join(origen, "modelo"), ficha["id"] + ".blend")
    generador = os.path.join(origen, "modelo", "construir.py")
    datos = {"FICHA": ficha, "CARPETA": origen, "TEXTURAS": blend[:-6] + "_texturas"}
    if os.path.exists(generador):
        runpy.run_path(generador, init_globals=datos, run_name="__main__")
    else:
        exportador.cargar()
        bpy.ops.wm.open_mainfile(filepath=blend)

    bpy.context.scene.frame_set(0)  # reposo: puertas cerradas y pantógrafo bajo
    errores, avisos = reglas.revisar(ficha)
    for a in avisos:
        print("AVISO:", a)
    if errores:
        raise RuntimeError("Reglas incumplidas:\n  " + "\n  ".join(errores))

    if os.path.exists(generador):
        bpy.ops.wm.save_as_mainfile(filepath=blend, check_existing=False)
    exportador.exportar(os.path.join(destino, ficha["id"] + ".s"))
    convertir(destino)
    if "cabina" in ficha.get("vistas", {}) and os.path.exists(generador):
        # Segunda pasada del generador: la vista del conductor es una forma aparte, con las palancas animadas.
        cabina = os.path.join(destino, "CABVIEW3D")
        runpy.run_path(generador, init_globals={**datos, "CABINA": True}, run_name="__main__")
        bpy.context.scene.frame_set(0)
        exportador.exportar(os.path.join(cabina, ficha["id"] + ".s"))
        convertir(cabina)
    print("SBA_OK")


try:
    main()
except Exception:
    import traceback
    traceback.print_exc()
    sys.exit(1)
