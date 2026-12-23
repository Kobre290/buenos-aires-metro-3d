# Metodología de modelado

## Principio

Los nodos que mueve el simulador son **Empties** con el nombre exacto. La geometría cuelga de ellos con nombres libres en minúscula. Así cada LOD tiene su propia malla bajo el mismo nodo animado, y un bogie se cambia sin tocar la animación.

```
BOGIE1 (Empty)
├── marco_1      malla, LOD 0 y 1
└── WHEELS11 (Empty, a la altura del eje)
    ├── eje_11_l0   malla, LOD 0
    └── eje_11_l1   malla, LOD 1
```

Ningún nombre de malla puede empezar con `bogie`, `wheels`, `door`, `panto` u otro prefijo reservado, ni siquiera en minúscula.

## Pasos por vehículo

1. **Relevar.** Reunir planos, fotos y medidas. Cada dato lleva su fuente y se marca como publicado o estimado.
2. **Completar `ficha.json`.** Es la única fuente de dimensiones: la usan el modelo, el `.eng` y el validador. Copiar la de `trenes/a_brugeoise/`.
3. **Volúmenes.** Caja, vanos, bogies y puertas animadas. Construir y probar en el simulador antes de detallar.
4. **Exterior**, después **interior** y por último **cabina**.
5. **Texturas** en atlas.
6. **LOD** 1 y 2.
7. **Física** definitiva y prueba de manejo.

Se construye al terminar cada paso, así un error aparece cerca de su causa.

## Presupuesto por coche

Son metas propias del proyecto, no límites de Open Rails. Un tren tiene 5 o 6 coches y en una estación puede haber dos trenes.

| Nivel | Distancia | Triángulos | Contenido |
|---|---|---|---|
| LOD 0 | 60 m | 40.000 | Exterior completo, interior simplificado visible por las ventanillas |
| LOD 1 | 250 m | 8.000 | Sin interior, bogies simples, puertas sin animar |
| LOD 2 | 1000 m | 800 | Caja con textura, un solo material |
| Interior | archivo aparte | 60.000 | Solo en la vista de pasajero |

Texturas: hasta 3 atlas de 2048 × 2048 por coche. Un material nuevo solo si cambia la textura o la transparencia.

## Reutilización

- **Código**: `sba/escena.py` tiene bogies, puertas y enganches con parámetros.
- **Variantes**: motriz con cabina, motriz intermedia y remolque son vehículos separados (`.s` propio) hechos con las mismas piezas.

Se puede modelar con un generador `modelo/construir.py` o a mano en `modelo/<ID>.blend`. **Si existe el generador, el `.blend` se reescribe en cada construcción**: no editarlo a mano.

## Reglas automáticas

`sba/reglas.py` detiene la exportación si encuentra:

- nombres reservados mal escritos o duplicados;
- ruedas fuera de su bogie o con el origen a otra altura que el radio;
- escala sin aplicar en los nodos;
- puertas sin animación, del lado equivocado o que no empiezan en el fotograma 0;
- animaciones colgadas de nodos que el exportador elimina;
- mallas sin UV o con texturas inexistentes;
- distancia entre bogies distinta de la ficha.

Si se supera el presupuesto de triángulos solo avisa.
