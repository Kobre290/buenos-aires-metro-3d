"""Materiales de nodos del túnel de la línea C, para hornear con herramientas/blender/sba/hornear.py.

Se ejecuta dentro de Blender, con texturas.blend abierto: crea (o rehace) los materiales "T_*" y el plano "Muestra".
Los colores están escritos tal como se ven (sRGB).

- boveda: medio perfil del túnel, del piso (abajo) a la clave (arriba), en 5 m de largo. Se repite solo a lo largo: la
  mugre de abajo y el hollín de arriba quedan siempre en su lugar.
- balasto: 2,5 x 2,5 m de piedra partida, oscurecida por el polvo de freno.
- acero, cable, caja: las piezas de las paredes (piezas.blend), 1 x 1 m.
- inox, perforado, verde: bancos y cestos de los andenes, 1 x 1 m.
- hormigon: foso de vías y bocas de las salas, 2,5 m. mancha: humedad, manchas y fisuras que se multiplican por el color
  de cada bóveda, 3 m.
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.join(os.path.dirname(bpy.data.filepath), "..", "..", "..", "herramientas", "blender"))
from sba.nodos import gris, mezcla, muestra, nodo, nuevo, por, rango, ruido  # noqa: E402

LARGO, MEDIO_PERFIL = 5.0, 8.0   # metros que cubre la imagen de la bóveda


def alto(nt, x, y):
    """La coordenada v de la imagen, de 0 en el piso a 1 en la clave."""
    co = nodo(nt, "ShaderNodeTexCoord", x - 200, y)
    sep = nodo(nt, "ShaderNodeSeparateXYZ", x, y)
    nt.links.new(co.outputs["UV"], sep.inputs[0])
    return sep.outputs[1]


def crear():
    # Bóveda de hormigón de 1930: manchas grandes, grano, juntas de hormigonado, filtraciones, hollín y mugre de abajo
    nt, uv, out = nuevo("T_Boveda", (LARGO, MEDIO_PERFIL), ancho=512, alto=1024, repite="x")
    v = alto(nt, -900, -600)
    man = rango(nt, ruido(nt, uv, -700, 400, 0.35, 6, 0.6), -450, 400, 0.3, 0.7, 0.86, 1.10)
    gra = rango(nt, ruido(nt, uv, -700, 200, 9.0, 10, 0.7), -450, 200, 0.3, 0.7, 0.93, 1.06)
    juntas = nodo(nt, "ShaderNodeTexWave", -700, 0, wave_type="BANDS", bands_direction="Y", wave_profile="SAW")
    juntas.inputs["Scale"].default_value = 1.0 / 0.9 / 6.28
    juntas.inputs["Distortion"].default_value = 0.6
    nt.links.new(uv, juntas.inputs[0])
    jun = rango(nt, juntas.outputs[1], -450, 0, 0.0, 0.04, 0.88, 1.0)
    k = por(nt, por(nt, man, gra, -250, 300), jun, -100, 200)
    c = mezcla(nt, 50, 300, 1.0, (0.52, 0.50, 0.46), gris(nt, k, -50, 200), "MULTIPLY")
    # filtraciones: chorreaduras verticales marrones, con algo de salitre blanco en el borde
    cho = ruido(nt, uv, -700, -200, 1.0, 4, 0.5, (2.2, 0.12))
    agua = rango(nt, cho, -450, -200, 0.58, 0.66, 0.0, 0.55)
    c = mezcla(nt, 250, 250, agua, c, (0.30, 0.26, 0.20))
    sal = rango(nt, cho, -450, -350, 0.55, 0.58, 0.0, 0.12)
    c = mezcla(nt, 400, 200, sal, c, (0.72, 0.71, 0.66))
    # hollín de los frenos y el polvo: crece hacia la clave, con borde irregular
    borde = rango(nt, ruido(nt, uv, -700, -500, 0.8, 5), -450, -500, 0.3, 0.7, -0.12, 0.12)
    hv = nodo(nt, "ShaderNodeMath", -250, -550, operation="ADD")
    nt.links.new(v, hv.inputs[0])
    nt.links.new(borde, hv.inputs[1])
    hollin = rango(nt, hv.outputs[0], -100, -550, 0.45, 1.0, 0.0, 0.62)
    c = mezcla(nt, 550, 150, hollin, c, (0.14, 0.13, 0.12))
    mugre = rango(nt, hv.outputs[0], -100, -700, 0.16, 0.04, 0.0, 0.75)
    c = mezcla(nt, 700, 100, mugre, c, (0.20, 0.17, 0.14))
    nt.links.new(c, out)

    # Balasto: piedras de 4 a 6 cm, cada una con su tono, juntas oscuras y polvo marrón
    nt, uv, out = nuevo("T_Balasto", 2.5)
    vor = nodo(nt, "ShaderNodeTexVoronoi", -700, 300, feature="F1")
    vor.inputs["Scale"].default_value = 20.0
    vor.inputs["Randomness"].default_value = 0.9
    nt.links.new(uv, vor.inputs[0])
    borde = nodo(nt, "ShaderNodeTexVoronoi", -700, 0, feature="DISTANCE_TO_EDGE")
    borde.inputs["Scale"].default_value = 20.0
    borde.inputs["Randomness"].default_value = 0.9
    nt.links.new(uv, borde.inputs[0])
    tono = rango(nt, vor.outputs["Color"], -450, 350, 0.0, 1.0, 0.55, 1.30)
    junta = rango(nt, borde.outputs["Distance"], -450, 0, 0.0, 0.22, 0.05, 1.0)   # sombra entre piedras, ancha
    relieve = rango(nt, ruido(nt, uv, -700, -100, 60.0, 4, 0.6), -450, -100, 0.3, 0.7, 0.80, 1.15)   # caras partidas
    luz = rango(nt, borde.outputs["Distance"], -450, 150, 0.05, 0.35, 0.75, 1.10)   # el centro de cada piedra, más alto
    k = por(nt, por(nt, por(nt, tono, luz, -300, 300), relieve, -200, 250), junta, -100, 200)
    c = mezcla(nt, 50, 300, 1.0, (0.56, 0.54, 0.50), gris(nt, k, -50, 200), "MULTIPLY")
    polvo = rango(nt, ruido(nt, uv, -700, -250, 1.5, 6), -450, -250, 0.35, 0.7, 0.10, 0.45)
    c = mezcla(nt, 250, 200, polvo, c, (0.22, 0.18, 0.14))
    nt.links.new(c, out)

    # Piezas de las paredes
    nt, uv, out = nuevo("T_Acero", 1.0, ancho=256, alto=256)       # galvanizado viejo, con óxido
    f = rango(nt, ruido(nt, uv, -700, 200, 6.0, 8), -450, 200, 0.3, 0.7, 0.85, 1.08)
    c = mezcla(nt, -200, 100, 1.0, (0.50, 0.51, 0.50), gris(nt, f, -300, 0), "MULTIPLY")
    oxido = rango(nt, ruido(nt, uv, -700, -150, 4.0, 9, 0.65), -450, -150, 0.62, 0.72, 0.0, 0.8)
    c = mezcla(nt, 50, 100, oxido, c, (0.36, 0.20, 0.10))
    nt.links.new(mezcla(nt, 250, 100, 0.35, c, (0.18, 0.17, 0.16)), out)   # todo con hollín
    nt, uv, out = nuevo("T_Cable", 1.0, ancho=256, alto=256)       # goma negra con polvo
    f = rango(nt, ruido(nt, uv, -700, 200, 5.0, 6), -450, 200, 0.3, 0.7, 0.0, 0.5)
    nt.links.new(mezcla(nt, -200, 100, f, (0.06, 0.06, 0.06), (0.20, 0.18, 0.16)), out)
    nt, uv, out = nuevo("T_Caja", 1.0, ancho=256, alto=256)        # chapa pintada de gris
    f = rango(nt, ruido(nt, uv, -700, 200, 3.0, 8), -450, 200, 0.35, 0.7, 0.0, 0.6)
    nt.links.new(mezcla(nt, -200, 100, f, (0.42, 0.44, 0.43), (0.18, 0.17, 0.15)), out)
    # Equipamiento de los andenes
    nt, uv, out = nuevo("T_Inox", 1.0, ancho=256, alto=256)        # acero inoxidable cepillado, con huellas
    cep = rango(nt, ruido(nt, uv, -700, 250, 1.0, 6, estira=(0.5, 80)), -450, 250, 0.0, 1.0, 0.92, 1.06)
    hue = rango(nt, ruido(nt, uv, -700, 0, 4.0, 6), -450, 0, 0.55, 0.75, 1.0, 0.88)
    nt.links.new(mezcla(nt, -50, 200, 1.0, (0.70, 0.71, 0.72), gris(nt, por(nt, cep, hue, -250, 100), -150, 100), "MULTIPLY"), out)
    nt, uv, out = nuevo("T_Perforado", 1.0, ancho=256, alto=256, repite="")   # chapa de los asientos: agujeros de 8 mm cada 2 cm
    cuadro = nodo(nt, "ShaderNodeVectorMath", -700, 250, operation="FRACTION")
    cincuenta = nodo(nt, "ShaderNodeVectorMath", -850, 250, operation="SCALE")
    cincuenta.inputs["Scale"].default_value = 50.0
    nt.links.new(uv, cincuenta.inputs[0])
    nt.links.new(cincuenta.outputs[0], cuadro.inputs[0])
    medio = nodo(nt, "ShaderNodeVectorMath", -550, 250, operation="DISTANCE")
    medio.inputs[1].default_value = (0.5, 0.5, 0.0)
    nt.links.new(cuadro.outputs[0], medio.inputs[0])
    hueco = rango(nt, medio.outputs["Value"], -400, 250, 0.18, 0.21, 0.08, 1.0)
    cep = rango(nt, ruido(nt, uv, -700, 0, 1.0, 6, estira=(0.5, 80)), -450, 0, 0.0, 1.0, 0.92, 1.06)
    nt.links.new(mezcla(nt, -50, 200, 1.0, (0.68, 0.69, 0.70), gris(nt, por(nt, hueco, cep, -250, 100), -150, 100), "MULTIPLY"), out)
    nt, uv, out = nuevo("T_Verde", 1.0, ancho=256, alto=256)       # chapa pintada de los cestos, con roces
    f = rango(nt, ruido(nt, uv, -700, 200, 4.0, 8), -450, 200, 0.4, 0.75, 0.0, 0.3)
    roce = rango(nt, ruido(nt, uv, -700, -100, 1.0, 4, 0.5, (30, 2)), -450, -100, 0.64, 0.7, 0.0, 0.4)
    c = mezcla(nt, -200, 100, f, (0.10, 0.40, 0.23), (0.08, 0.20, 0.13))
    nt.links.new(mezcla(nt, 50, 100, roce, c, (0.55, 0.58, 0.55)), out)
    # Salas: hormigón del foso y las bocas, y manchas que oscurecen el color de cada bóveda
    nt, uv, out = nuevo("T_Hormigon", 2.5)                          # 2,5 x 2,5 m, se repite en los dos sentidos
    man = rango(nt, ruido(nt, uv, -700, 300, 0.6, 6, 0.6), -450, 300, 0.3, 0.7, 0.85, 1.10)
    gra = rango(nt, ruido(nt, uv, -700, 100, 9.0, 10, 0.7), -450, 100, 0.3, 0.7, 0.92, 1.07)
    c = mezcla(nt, -50, 200, 1.0, (0.46, 0.45, 0.42), gris(nt, por(nt, man, gra, -250, 200), -150, 150), "MULTIPLY")
    agua = rango(nt, ruido(nt, uv, -700, -150, 1.0, 4, 0.5, (2.5, 0.15)), -450, -150, 0.58, 0.66, 0.0, 0.45)
    c = mezcla(nt, 150, 150, agua, c, (0.26, 0.23, 0.19))
    nt.links.new(c, out)
    nt, uv, out = nuevo("T_Mancha", 3.0)                             # gris cerca de 1 para multiplicar: 3 x 3 m
    man = rango(nt, ruido(nt, uv, -700, 300, 0.5, 6, 0.6), -450, 300, 0.35, 0.75, 1.0, 0.80)
    hum = rango(nt, ruido(nt, uv, -700, 100, 1.2, 8, 0.65), -450, 100, 0.60, 0.70, 1.0, 0.74)
    fis = nodo(nt, "ShaderNodeTexVoronoi", -700, -150, feature="DISTANCE_TO_EDGE")
    fis.inputs["Scale"].default_value = 1.6
    ondula = nodo(nt, "ShaderNodeVectorMath", -850, -150, operation="ADD")
    nt.links.new(uv, ondula.inputs[0])
    nt.links.new(ruido(nt, uv, -1000, -250, 3.0, 4), ondula.inputs[1])
    nt.links.new(ondula.outputs[0], fis.inputs[0])
    grieta = rango(nt, fis.outputs["Distance"], -450, -150, 0.0, 0.012, 0.84, 1.0)
    corta = rango(nt, ruido(nt, uv, -700, -350, 2.0, 3), -450, -350, 0.45, 0.6, 1.0, 0.0)   # las fisuras aparecen a trozos
    g = nodo(nt, "ShaderNodeMath", -250, -250, operation="MAXIMUM")
    nt.links.new(grieta, g.inputs[0])
    nt.links.new(corta, g.inputs[1])
    k = por(nt, por(nt, man, hum, -250, 200), g.outputs[0], -100, 100)
    nt.links.new(gris(nt, k, 50, 100), out)
    muestra()


crear()
