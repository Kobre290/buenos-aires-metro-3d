"""Carga el exportador incluido en proveedores/ sin instalarlo en Blender."""
import os
import sys

import bpy

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


def cargar():
    if hasattr(bpy.types.Scene, "msts"):
        return  # ya está activo (por ejemplo, instalado a mano en Blender)
    ruta = os.path.join(RAIZ, "proveedores")
    if ruta not in sys.path:
        sys.path.insert(0, ruta)
    import io_export_mstsexporter
    io_export_mstsexporter.register()


def exportar(ruta_s, comprimir=False):
    cargar()
    ajustes = bpy.context.scene.msts
    ajustes.RetainNames = False
    ajustes.UseDDS = True
    ajustes.CopyTextures = False  # de las texturas se encarga sba.texturas
    ajustes.WriteExportInfo = True
    ajustes.CompressShape = comprimir  # sin comprimir es texto: se puede comparar entre versiones
    os.makedirs(os.path.dirname(ruta_s), exist_ok=True)
    resultado = bpy.ops.export.msts_s(filepath=ruta_s)
    if resultado != {"FINISHED"}:
        raise RuntimeError(f"El exportador no terminó: {resultado}")
