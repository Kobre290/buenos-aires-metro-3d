# Ruta: línea C

Línea completa, Retiro–Constitución: 9 estaciones, dos vías de 4,4 km, ambientada en 2026, con un Nagoya 5000 de seis coches.

## Manejar

| Comando | Recorrido |
|---|---|
| `jugar.cmd Retiro_Constitucion` | Retiro → Constitución |
| `jugar.cmd Constitucion_Retiro` | Constitución → Retiro |
| `jugar.cmd IdaYVueltaC` | Ida y vuelta, con cambio de vía en Constitución |

Las teclas son las mismas que en la [línea A](07-ruta-linea-a.md#manejar). El andén queda a la izquierda, salvo al salir de Retiro o de Constitución al comienzo del recorrido: ahí se sube por el andén central, a la derecha (Shift + Q). El tren mide 93,5 m y varios andenes tienen 97 m: hay que parar casi en la punta.

**Para volver desde Constitución (`IdaYVueltaC`):** cuando termine la subida, Ctrl + E una vez para pasar a la otra punta, y marcha adelante. El cambio de vía se mueve solo.

## De dónde sale cada cosa

| Elemento | Fuente |
|---|---|
| Trazado, posición y largo de andenes | OpenStreetMap, © sus colaboradores, licencia ODbL. El trazado se aparta 7,7 m como máximo, en la curva anterior a Diagonal Norte |
| Forma y colores de las estaciones y del tren | Fotos de Wikimedia Commons, solo como referencia: ninguna se usa como textura |
| Azulejos, pilastras y murales | Dibujados por el programa, con los colores de los reales. Los paisajes y ornamentos son inventados |
| Sonidos | Sintetizados por el programa |
| Largo, ancho, alto, masa y aceleración del tren | Datos publicados del tren original de Japón, en `trenes/c_nagoya5000/ficha.json` |

## Supuestos y diferencias con la realidad

- Toda la línea está a nivel: no hay datos de pendientes.
- La posición de las señales, el horario y la doble diagonal antes de Constitución son supuestos.
- La separación entre vías se unificó en 3,6 m, salvo en Retiro, Lavalle, Avenida de Mayo y Constitución.
- Algunos andenes se alargaron hasta 97 m para que entren los seis coches.
- La altura de las bóvedas, los accesos, los bancos y los carteles se estimó sobre las fotos.
- **Tren:** la distancia entre bogies, las ruedas, los equipos bajo el piso y la cabina son estimados. La potencia es la de los motores originales; no hay datos de los que se instalaron en Buenos Aires.
- Los números de coche siguen la formación 5115. El cartel de cada punta es fijo: Constitución en una y Retiro en la otra.
- Los faros de los dos extremos quedan siempre encendidos.
- En lugar del logotipo del Subte, el tren lleva escrito "Línea C".
- No hay pasajeros a la vista ni otros trenes.

## Pruebas

Las mismas que en la [línea A](07-ruta-linea-a.md#pruebas), agregando `-Ruta SBA_LINEA_C`.
