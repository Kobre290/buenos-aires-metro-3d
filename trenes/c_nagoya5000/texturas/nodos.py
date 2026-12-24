"""Materiales de nodos de las superficies del Nagoya 5000, para hornear con herramientas/blender/sba/hornear.py.

Se ejecuta dentro de Blender, con texturas.blend abierto o en un archivo vacío: crea (o rehace) los materiales "T_*" y el
plano "Muestra" donde se hornean. Cada imagen cubre 2 x 2 m. Los colores están escritos tal como se ven (sRGB).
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


def nuevo(nombre, escala=2.0):
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.use_nodes, m.use_fake_user = True, True      # que se guarde aunque ningún objeto lo use
    nt = m.node_tree
    nt.nodes.clear()
    sal = nodo(nt, "ShaderNodeOutputMaterial", 1100, 0)
    em = nodo(nt, "ShaderNodeEmission", 900, 0)
    nt.links.new(em.outputs[0], sal.inputs[0])
    co = nodo(nt, "ShaderNodeTexCoord", -1100, 0)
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


def crear():
    # Acero inoxidable: cepillado horizontal fino, manchas suaves y chorreaduras verticales apenas marcadas
    nt, uv, out = nuevo("T_Aluminio")
    cep = rango(nt, ruido(nt, uv, -700, 250, 1.0, 6, estira=(0.4, 60)), -450, 250, 0.0, 1.0, 0.97, 1.03)
    man = rango(nt, ruido(nt, uv, -700, 0, 2.5, 8, 0.6), -450, 0, 0.45, 0.75, 1.0, 0.92)
    cho = rango(nt, ruido(nt, uv, -700, -250, 1.0, 3, estira=(30, 0.8)), -450, -250, 0.5, 0.72, 1.0, 0.94)
    k = por(nt, por(nt, cep, man, -250, 100), cho, -100, 0)
    c = mezcla(nt, 50, 200, 1.0, (0.60, 0.63, 0.66), gris(nt, k, -50, 100), "MULTIPLY")
    c = mezcla(nt, 300, 100, rango(nt, k, 150, -200, 1.0, 0.85, 0.0, 0.25), c, (0.42, 0.38, 0.32))
    nt.links.new(c, out)
    # Vinilo amarillo lima de la franja (fotos 02 y 12): granulado y algo de suciedad
    nt, uv, out = nuevo("T_Franja")
    f = rango(nt, ruido(nt, uv, -700, 200, 4.0, 10, 0.6), -450, 200, 0.35, 0.65, 0.93, 1.04)
    c = mezcla(nt, -200, 100, 1.0, (0.80, 0.85, 0.14), gris(nt, f, -300, 0), "MULTIPLY")
    sucio = rango(nt, ruido(nt, uv, -700, -150, 1.5, 6), -450, -150, 0.55, 0.75, 0.0, 0.25)
    c = mezcla(nt, 50, 100, sucio, c, (0.52, 0.52, 0.26))
    nt.links.new(c, out)
    # Piso de goma gris granulado, más oscuro donde se pisa
    nt, uv, out = nuevo("T_Piso")
    vor = nodo(nt, "ShaderNodeTexVoronoi", -700, 200)
    vor.inputs["Scale"].default_value = 120.0
    nt.links.new(uv, vor.inputs[0])
    c = mezcla(nt, -200, 100, rango(nt, vor.outputs[0], -450, 200, 0.0, 0.25, 0.0, 1.0), (0.30, 0.29, 0.28), (0.46, 0.44, 0.41))
    c = mezcla(nt, 50, 100, rango(nt, ruido(nt, uv, -700, -150, 1.2, 5), -450, -150, 0.4, 0.7, 0.0, 0.4), c, (0.24, 0.22, 0.20))
    nt.links.new(c, out)
    # Laminado crema del interior
    nt, uv, out = nuevo("T_Crema")
    f = rango(nt, ruido(nt, uv, -700, 200, 30.0, 4), -450, 200, 0.3, 0.7, 0.96, 1.03)
    c = mezcla(nt, -200, 100, 1.0, (0.88, 0.85, 0.77), gris(nt, f, -300, 0), "MULTIPLY")
    c = mezcla(nt, 50, 100, rango(nt, ruido(nt, uv, -700, -150, 2.0, 6), -450, -150, 0.6, 0.8, 0.0, 0.25), c, (0.70, 0.66, 0.58))
    nt.links.new(c, out)
    # Techo: chapa gris con hollín
    nt, uv, out = nuevo("T_Techo")
    f = rango(nt, ruido(nt, uv, -700, 200, 2.0, 8), -450, 200, 0.35, 0.7, 0.0, 0.8)
    nt.links.new(mezcla(nt, -200, 100, f, (0.48, 0.50, 0.51), (0.16, 0.15, 0.14)), out)
    # Hierro del bastidor y los bogies: gris oscuro con polvo de freno
    nt, uv, out = nuevo("T_Hierro")
    f = rango(nt, ruido(nt, uv, -700, 200, 3.0, 9, 0.6), -450, 200, 0.35, 0.7, 0.0, 1.0)
    c = mezcla(nt, -200, 100, f, (0.13, 0.13, 0.14), (0.30, 0.20, 0.13))
    p = rango(nt, ruido(nt, uv, -700, -150, 25.0, 3), -450, -150, 0.4, 0.6, 0.85, 1.1)
    nt.links.new(mezcla(nt, 50, 100, 1.0, c, gris(nt, p, -200, -150), "MULTIPLY"), out)
    # Tapizado naranja: trama de tela y zonas gastadas
    nt, uv, out = nuevo("T_Asiento")
    w1 = nodo(nt, "ShaderNodeTexWave", -700, 250, wave_type="BANDS", bands_direction="X")
    w2 = nodo(nt, "ShaderNodeTexWave", -700, 0, wave_type="BANDS", bands_direction="Y")
    for w in (w1, w2):
        w.inputs["Scale"].default_value = 260.0
        nt.links.new(uv, w.inputs[0])
    f = rango(nt, por(nt, w1.outputs[1], w2.outputs[1], -450, 100), -250, 100, 0.0, 1.0, 0.82, 1.05)
    c = mezcla(nt, -50, 100, 1.0, (0.86, 0.33, 0.08), gris(nt, f, -150, 0), "MULTIPLY")
    c = mezcla(nt, 150, 100, rango(nt, ruido(nt, uv, -700, -250, 1.5, 5), -450, -250, 0.45, 0.75, 0.0, 0.35), c, (0.55, 0.25, 0.10))
    nt.links.new(c, out)
    if "Muestra" not in bpy.data.objects:
        bpy.ops.mesh.primitive_plane_add(size=2)
        bpy.context.active_object.name = "Muestra"


crear()
