"""Se ejecuta dentro de Blender. Lo llama herramientas/construir_ruta.py.

blender -b --factory-startup --python exportar_escenografia.py -- <carpeta de la ruta> <salida ROUTES/ID> <temporal> <grupo> <total> [expresión]

Las formas de la ruta se reparten en <total> procesos de peso parecido; este construye las del número <grupo>. Un
nombre en lugar del número construye solo esa forma (para pruebas). La expresión regular limita qué formas se rehacen.
"""
import json
import os
import re
import sys
import tempfile
import zlib

import bpy

AQUI = os.path.dirname(os.path.abspath(__file__))
origen, destino, temporal, grupo, total, *solo = sys.argv[sys.argv.index("--") + 1:]
# Los generadores dibujan letras en un archivo temporal de nombre fijo: cada proceso necesita su carpeta.
tempfile.tempdir = os.path.join(temporal, "tmp_" + grupo)
os.makedirs(tempfile.tempdir, exist_ok=True)
sys.path[:0] = [AQUI, os.path.dirname(AQUI), origen, os.path.join(os.path.dirname(origen), "comun")]
from ruta.trazado import Via  # noqa: E402
from sba import escena, exportador, texturas, unity, via  # noqa: E402

import definicion as d  # noqa: E402
import escenografia as esc  # noqa: E402

MAX_VERTICES = 60000


def comprimir(archivo):
    """Pasa la forma de texto al formato comprimido de MSTS: unas quince veces menos disco."""
    with open(archivo, encoding="utf-16", newline="") as f:
        texto = f.read()
    cuerpo = texto.encode("utf-16-le")
    firma = "SIMISA@F".encode("utf-16-le") + len(cuerpo).to_bytes(4, "little") + "@@@@@@".encode("utf-16-le")
    with open(archivo, "wb") as f:
        f.write(b"\xff\xfe" + firma + zlib.compress(cuerpo[32:], 6))


def exportar(nombre, construir):
    """Construye una forma, la exporta y devuelve su entrada para el mundo."""
    materiales = unity.Materiales(os.path.join(temporal, "png_" + grupo), "")
    v = escena.Vehiculo((2000,))
    objetos, ancla = construir(materiales)
    objetos = objetos if isinstance(objetos, list) else [objetos]
    if any(o.get("lejos") for o in objetos):   # dos niveles: el objeto "lejos" recién aparece a más de 150 m
        v.lods[0].name = "MAIN_0150"
        v.lods.append(bpy.data.collections.new("MAIN_2000"))
        v.principal.children.link(v.lods[1])
    mn, mx, tris = [1e9] * 3, [-1e9] * 3, 0
    for i, o in enumerate(objetos):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        o.name = f"p{i:02d}_{o.name}"
        v.lods[1 if o.get("lejos") else 0].objects.link(o)
        for q in o.data.vertices:
            for k in range(3):
                mn[k], mx[k] = min(mn[k], q.co[k]), max(mx[k], q.co[k])
        tris += sum(len(c.vertices) - 2 for c in o.data.polygons)
    archivo = os.path.join(destino, "SHAPES", nombre + ".s")
    exportador.exportar(archivo)
    comprimir(archivo)
    with open(archivo + "d", "w", encoding="utf-16", newline="") as f:
        f.write(f"SIMISA@@@@@@@@@@JINX0t1t______\r\n\r\nshape ( {nombre}.s\r\n\tESD_Detail_Level ( 0 )\r\n\tESD_Alternative_Texture ( 0 )\r\n"
                f"\tESD_Bounding_Box ( {mn[0]:.2f} {mn[2]:.2f} {mn[1]:.2f} {mx[0]:.2f} {mx[2]:.2f} {mx[1]:.2f} )\r\n)\r\n")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(temporal, nombre + ".blend"), check_existing=False)
    usados = {m.name: m.msts.BaseColorFilepath for m in bpy.data.materials if m.users and m.msts.BaseColorFilepath}
    print(f"FORMA {nombre} {tris} triángulos, {len(usados)} materiales")
    return {"archivo": nombre + ".s", "x": ancla[0], "y": ancla[1]}, set(usados.values())


def main():
    vias = {n: Via(n, v) for n, v in d.vias()}
    v1, v2 = vias["VIA1"], vias["VIA2"]
    formas = [f for f in esc.formas(v1, v2) if not solo or re.match(solo[0], f[0])]
    if grupo.isdigit():
        cargas, propias = [0] * int(total), []
        for f in sorted(formas, key=lambda f: -f[1]):  # cada forma va al proceso menos cargado
            k = cargas.index(min(cargas))
            cargas[k] += f[1]
            if k == int(grupo):
                propias.append(f)
        formas = propias
    else:
        formas = [f for f in formas if f[0] == grupo]
    objetos, pngs = [], set()
    for nombre, _, construir in formas:
        o, p = exportar(nombre, construir)
        objetos.append(o)
        pngs |= p
    if grupo == "0":
        pngs |= via.texturas_de_via(os.path.join(temporal, "png_" + grupo), destino)
        pngs |= exportar(d.SENAL, esc.senal)[1]
    os.makedirs(os.path.join(destino, "TEXTURES"), exist_ok=True)
    for png in sorted(pngs):
        nombre = os.path.splitext(os.path.basename(png))[0]
        texturas.png_a_dds(png, os.path.join(destino, "TEXTURES", nombre + ".dds"))
    print("TEXTURAS", len(pngs))
    with open(os.path.join(temporal, f"objetos_{grupo}.json"), "w", encoding="utf-8") as f:
        json.dump(objetos, f, indent=1)
    print("SBA_OK")


try:
    main()
except Exception:
    import traceback
    traceback.print_exc()
    sys.exit(1)
