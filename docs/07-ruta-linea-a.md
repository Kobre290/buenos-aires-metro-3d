# Ruta: línea A

Línea completa, Plaza de Mayo–San Pedrito: 18 estaciones, dos vías de 9,8 km, ambientada en 2026. Las Brujas dejaron de circular en 2013; acá siguen por nostalgia.

## Manejar

| Comando | Recorrido |
|---|---|
| `jugar.cmd` | Plaza de Mayo → San Pedrito |
| `jugar.cmd SanPedrito_PlazaDeMayo` | San Pedrito → Plaza de Mayo |
| `jugar.cmd IdaYVuelta` | Ida y vuelta, con cambio de vía en San Pedrito |

Open Rails arranca en pausa y en la cabina. Teclas con teclado español:

| Tecla | Acción |
|---|---|
| Escape | Quitar o poner la pausa |
| P | Subir el pantógrafo |
| W / S | Marcha adelante / atrás |
| Ñ / tecla `{` | Aflojar / aplicar el freno |
| D / A | Más / menos tracción |
| Q / Shift + Q | Puertas izquierdas / derechas |
| Espacio | Bocina |
| 1, 2, 4, 5 | Cabina, exterior, desde la vía, pasajero |
| Ctrl + E | Pasar a la cabina siguiente |
| F10 | Próximas estaciones: la anterior, la que viene y la siguiente, con distancia y horario |
| F1 | Ayuda; una de las pestañas es el horario, con todas las paradas |

El andén queda a la izquierda, salvo en Plaza de Mayo, Primera Junta y San Pedrito (en los dos sentidos) y en Plaza Miserere hacia San Pedrito, donde queda a la derecha.

Pasco solo atiende hacia Plaza de Mayo y Alberti solo hacia San Pedrito.

**En cada estación:** pará dentro del andén, abrí las puertas y esperá el aviso de que terminó la subida (unos 15 segundos, y nunca antes de la hora de salida). Si salís antes, la parada no cuenta como cumplida. La señal de salida puede seguir en rojo hasta que el tren se detiene en el andén.

**Para volver desde San Pedrito (`IdaYVuelta`):** cuando termine la subida, Ctrl + E una vez para pasar a la otra punta, y marcha adelante. El cambio de vía se mueve solo.

**Sin horario:** si se indica una formación (`jugar.cmd IdaYVuelta SBA_BRUGEOISE`), la línea se abre libre y F10 queda vacío. En ese modo, para volver hacen falta Shift + G (mueve el cambio del lado de la cola) y Ctrl + E tres veces.

## De dónde sale cada cosa

| Elemento | Fuente |
|---|---|
| Trazado, posición y largo de andenes | OpenStreetMap, © sus colaboradores, licencia ODbL. El trazado se aparta 4,4 m como máximo |
| Forma, colores y aspecto de las estaciones | Fotos de Wikimedia Commons, solo como referencia: ninguna se usa como textura |
| Azulejos, columnas, bancos y coche | Modelos propios del proyecto de Unity, adaptados |
| Carteles, pantallas, avisos y murales | Dibujados por el programa. Los avisos son inventados |
| Sonidos | Sintetizados por el programa |
| Largo, ancho, masa y motores del coche | Datos publicados y estimaciones, en `trenes/a_brugeoise/ficha.json` |

## Supuestos y diferencias con la realidad

- Toda la línea está a nivel: no hay datos de pendientes.
- La ubicación de las señales es supuesta: una a la entrada y otra a la salida de cada andén, más las intermedias.
- El cruce doble de San Pedrito es supuesto. El de Plaza de Mayo sale de OpenStreetMap. En Primera Junta el tren sigue siempre por su vía: las dos vías del medio y sus paragolpes son decorado.
- Todas las curvas se redondearon para que los andenes queden rectos.
- Plaza Miserere tiene la nave completa: andén a San Pedrito, dos vías del Sarmiento, andén central, vía auxiliar, vía a Plaza de Mayo y andén lateral. Las del Sarmiento y la auxiliar son decorado.
- En Puán, Carabobo, San José de Flores y San Pedrito, el vestíbulo elevado del medio está vacío y sus medidas (alto y largo) están estimadas a ojo sobre las fotos.
- La forma de cada estación sigue las fotos. La posición exacta de escaleras, molinetes, bancos y carteles es aproximada, y los murales son pinturas inventadas con los colores de los reales.
- La mayoría de las fotos libres es de alrededor de 2016. Lo que cambió con las renovaciones de 2025 y 2026 puede no estar.
- Las estaciones fantasma Pasco Sur y Alberti Norte no están.
- Desde las cámaras exteriores, las estaciones y los túneles se ven sin techo ni pared cercana, como una maqueta.
- Las pantallas de arribos muestran siempre lo mismo. No hay pasajeros a la vista ni otros trenes.
- El horario es supuesto, no el oficial: sale a las 12:00, con 25 segundos por estación y marcha tranquila. Se ajusta en `rutas/linea_a/definicion.py`.
- El coche mide 3,54 m de alto sobre el riel; el dato publicado es 3,38 m. Bogies, enganche, esfuerzo, frenado, mandos de cabina, techo y pantógrafo son estimados.
- Los cuatro coches llevan el mismo número, 16.

## Pruebas

- `conducir.ps1 -Recorrido <nombre>`: maneja el recorrido entero sin ventana, en segundos. Para en todas las estaciones y comprueba que el tren quede dentro del andén, que las puertas abran y cierren, que la próxima parada del horario sea la correcta y que se cumpla. Con `-Libre` maneja sin horario.
- `herramientas/blender/revisar_ruta.py`: recorre las vías y comprueba que nada invada el paso del tren y que no haya huecos por donde se vea el cielo.
- `probar_ruta.ps1`: abre Open Rails, captura la ventana y muestra los avisos. Con `-Horario` abre el recorrido con paradas, como `jugar.cmd`.
- `herramientas/blender/ver.py`: imágenes rápidas de una estación o un tren.
- `herramientas/blender/ver_ruta.py`: lo que ve el maquinista en cualquier punto de la línea, sin abrir el juego.
