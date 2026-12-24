"""Ayudantes para armar materiales de nodos que se hornean con hornear.py. Se usan dentro de Blender.

Cada material termina en una emisión con el color escrito tal como se ve (sRGB); uv es el vector de coordenadas ya escalado.
"""
import bpy


def nodo(nt, tipo, x, y, **k):
    n = nt.nodes.new(tipo)
    n.location = (x, y)
    for a, v in k.items():
        if hasattr(n, a):
            setattr(n, a, v)
        else:
            n.inputs[a].default_value = v
    return n


def nuevo(nombre, escala=2.0, **propiedades):
    """Material vacío con su salida. propiedades: ancho, alto y repite, que lee hornear.py."""
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.use_nodes, m.use_fake_user = True, True      # que se guarde aunque ningún objeto lo use
    for k, v in propiedades.items():
        m[k] = v
    nt = m.node_tree
    nt.nodes.clear()
    sal = nodo(nt, "ShaderNodeOutputMaterial", 1100, 0)
    em = nodo(nt, "ShaderNodeEmission", 900, 0)
    nt.links.new(em.outputs[0], sal.inputs[0])
    co = nodo(nt, "ShaderNodeTexCoord", -1100, 0)
    if isinstance(escala, tuple):   # metros que cubre la imagen a lo ancho y a lo alto
        esc = nodo(nt, "ShaderNodeVectorMath", -900, 0, operation="MULTIPLY")
        esc.inputs[1].default_value = (*escala, 1.0)
    else:
        esc = nodo(nt, "ShaderNodeVectorMath", -900, 0, operation="SCALE")
        esc.inputs["Scale"].default_value = escala
    nt.links.new(co.outputs["UV"], esc.inputs[0])
    return nt, esc.outputs[0], em.inputs["Color"]


def ruido(nt, uv, x, y, escala, detalle=6, rug=0.55, estira=None):
    n = nodo(nt, "ShaderNodeTexNoise", x, y)
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = escala, detalle, rug
    if estira:
        mp = nodo(nt, "ShaderNodeMapping", x - 180, y)
        mp.inputs["Scale"].default_value = (*estira, 1.0)
        nt.links.new(uv, mp.inputs[0])
        nt.links.new(mp.outputs[0], n.inputs[0])
    else:
        nt.links.new(uv, n.inputs[0])
    return n.outputs[0]


def rango(nt, v, x, y, a, b, c, d):
    r = nodo(nt, "ShaderNodeMapRange", x, y)
    for k, val in zip(("From Min", "From Max", "To Min", "To Max"), (a, b, c, d)):
        r.inputs[k].default_value = val
    nt.links.new(v, r.inputs[0])
    return r.outputs[0]


def mezcla(nt, x, y, f, a, b, modo="MIX"):
    m = nodo(nt, "ShaderNodeMix", x, y, data_type="RGBA", blend_type=modo)
    for i, v in ((6, a), (7, b)):
        if isinstance(v, tuple):
            m.inputs[i].default_value = (*v, 1)
        else:
            nt.links.new(v, m.inputs[i])
    if isinstance(f, float):
        m.inputs["Factor"].default_value = f
    else:
        nt.links.new(f, m.inputs["Factor"])
    return m.outputs[2]


def gris(nt, v, x, y):
    c = nodo(nt, "ShaderNodeCombineColor", x, y)
    for i in range(3):
        nt.links.new(v, c.inputs[i])
    return c.outputs[0]


def por(nt, a, b, x, y):
    m = nodo(nt, "ShaderNodeMath", x, y, operation="MULTIPLY")
    nt.links.new(a, m.inputs[0])
    nt.links.new(b, m.inputs[1])
    return m.outputs[0]


def muestra():
    """El plano de 2 x 2 m con UV de 0 a 1 donde hornea hornear.py."""
    if "Muestra" in bpy.data.objects:
        return bpy.data.objects["Muestra"]
    me = bpy.data.meshes.new("Muestra")
    me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    capa = me.uv_layers.new(name="UVMap")
    for i, uv in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        capa.data[i].uv = uv
    o = bpy.data.objects.new("Muestra", me)
    bpy.context.scene.collection.objects.link(o)
    return o
