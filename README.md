# Buenos Aires Metro 3D

Modelos 3D del Subte de Buenos Aires para manejar en Open Rails: vías, estaciones y trenes.

**¿Solo querés jugar?** Descargalo listo desde [itch.io](https://kobre3d.itch.io/subte-linea-a). Este repositorio es para ver cómo está hecho y colaborar.

## Estado

Está lista la **línea A completa**, Plaza de Mayo–San Pedrito, con las 18 estaciones como en 2026 y cuatro coches La Brugeoise. Se maneja en los dos sentidos, con señales, cambios de vía, puertas y sonidos. Ver [Ruta: línea A](docs/07-ruta-linea-a.md).

La **línea C**, Retiro–Constitución, se maneja completa con sus 9 estaciones y un Nagoya 5000 de seis coches. Todavía no está en la descarga. Ver [Ruta: línea C](docs/09-ruta-linea-c.md).

## Manejar

Después de [construirlo](#construir), doble clic en `jugar.cmd`. Otros recorridos: `jugar.cmd SanPedrito_PlazaDeMayo` y `jugar.cmd IdaYVuelta`; en la línea C, `jugar.cmd Retiro_Constitucion`, `Constitucion_Retiro` e `IdaYVueltaC`. Con F10 se ven las próximas estaciones. Las teclas están en [Ruta: línea A](docs/07-ruta-linea-a.md#manejar).

## Colaborar

Se puede ayudar avisando errores, aportando datos o fotos propias, corrigiendo estaciones o sumando trenes. Empezá por [Cómo colaborar](CONTRIBUTING.md) y las tareas de la pestaña *Issues*.

## Construir

Requiere Blender 5.3, Open Rails 1.6.1 y Python 3. El exportador ya viene incluido y no hace falta instalarlo.

```powershell
python herramientas/construir.py a_brugeoise       # el tren
python herramientas/construir_ruta.py linea_a      # la ruta, unos minutos; --sin-formas rehace solo vías y señales; --solo=est_lima, una estación
.\herramientas\openrails\conducir.ps1 -Recorrido PlazaDeMayo_SanPedrito

python herramientas/construir.py c_nagoya5000      # línea C: el tren y la ruta
python herramientas/construir_ruta.py linea_c
.\herramientas\openrails\conducir.ps1 -Ruta SBA_LINEA_C -Recorrido Retiro_Constitucion
```

`conducir.ps1` recorre la línea sin abrir ventana, frena en cada estación y prueba las puertas. El resultado queda en `build/`, que no se incluye en el repositorio y sirve como carpeta de contenido de Open Rails. Si los programas no están en su carpeta habitual, definir `BLENDER_EXE` u `OPENRAILS_DIR`.

## Carpetas

Los modelos están escritos como programas de Blender: al construirlos se crean el tren y las estaciones, y el `.blend` del tren queda en `trenes/a_brugeoise/modelo/` para abrirlo y mirarlo.

| Carpeta | Contenido |
|---|---|
| `trenes/a_brugeoise/` | Modelo del tren La Brugeoise y sus medidas (`ficha.json`) |
| `trenes/c_nagoya5000/` | Modelo del Nagoya 5000 y sus medidas |
| `rutas/linea_a/`, `rutas/linea_c/` | Estaciones, trazado y horarios de cada línea |
| `rutas/comun/` | Túneles, andenes, carteles y demás piezas que comparten las líneas |
| `fuentes/unity/` | Piezas y texturas que usan los modelos |
| `herramientas/` | Programas que construyen y prueban todo |
| `proveedores/` | Exportador de Blender a Open Rails, sin modificar |
| `docs/` | [Metodología de modelado](docs/03-metodologia.md) y guías de la [línea A](docs/07-ruta-linea-a.md) y la [línea C](docs/09-ruta-linea-c.md) |
| `build/` | Archivos generados. No se suben |

## Licencia

Programas con GPL v3; modelos, texturas y documentación con CC BY-SA 4.0. Trazado: © colaboradores de OpenStreetMap, ODbL. Ver [Licencias](LICENCIAS.md) y [Créditos](CREDITOS.md).

Proyecto de aficionados, sin relación con Emova, SBASE ni los fabricantes de los trenes.
