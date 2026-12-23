# Buenos Aires Metro 3D

Modelos 3D de la línea A del Subte de Buenos Aires para manejar en Open Rails: vías, estaciones y el tren La Brugeoise.

**¿Solo querés jugar?** Descargalo listo desde [itch.io](https://kobre3d.itch.io/subte-linea-a). Este repositorio es para ver cómo está hecho y colaborar.

## Estado

Está lista la **línea A completa**, Plaza de Mayo–San Pedrito, con las 18 estaciones como en 2026 y cuatro coches La Brugeoise. Se maneja en los dos sentidos, con señales, cambios de vía, puertas y sonidos. Ver [Ruta: línea A](docs/07-ruta-linea-a.md).

## Manejar

Después de [construirlo](#construir), doble clic en `jugar.cmd`. Otros recorridos: `jugar.cmd SanPedrito_PlazaDeMayo` y `jugar.cmd IdaYVuelta`. Con F10 se ven las próximas estaciones. Las teclas están en [Ruta: línea A](docs/07-ruta-linea-a.md#manejar).

## Colaborar

Se puede ayudar avisando errores, aportando datos o fotos propias, corrigiendo estaciones o sumando trenes. Empezá por [Cómo colaborar](CONTRIBUTING.md) y las tareas de la pestaña *Issues*.

## Construir

Requiere Blender 5.3, Open Rails 1.6.1 y Python 3. El exportador ya viene incluido y no hace falta instalarlo.

```powershell
python herramientas/construir.py a_brugeoise       # el tren
python herramientas/construir_ruta.py linea_a      # la ruta, unos minutos; --sin-formas rehace solo vías y señales; --solo=est_lima, una estación
.\herramientas\openrails\conducir.ps1 -Recorrido PlazaDeMayo_SanPedrito
```

El último comando recorre la línea sin abrir ventana, frena en cada estación y prueba las puertas. El resultado queda en `build/`, que no se incluye en el repositorio y sirve como carpeta de contenido de Open Rails. Si los programas no están en su carpeta habitual, definir `BLENDER_EXE` u `OPENRAILS_DIR`.

## Carpetas

Los modelos están escritos como programas de Blender: al construirlos se crean el tren y las estaciones, y el `.blend` del tren queda en `trenes/a_brugeoise/modelo/` para abrirlo y mirarlo.

| Carpeta | Contenido |
|---|---|
| `trenes/a_brugeoise/` | Modelo del tren La Brugeoise y sus medidas (`ficha.json`) |
| `rutas/linea_a/` | Modelos de las estaciones y los túneles, trazado y horarios |
| `fuentes/unity/` | Piezas y texturas que usan los modelos |
| `herramientas/` | Programas que construyen y prueban todo |
| `proveedores/` | Exportador de Blender a Open Rails, sin modificar |
| `docs/` | [Metodología de modelado](docs/03-metodologia.md) y [guía de la línea A](docs/07-ruta-linea-a.md) |
| `build/` | Archivos generados. No se suben |

## Licencia

Programas con GPL v3; modelos, texturas y documentación con CC BY-SA 4.0. Trazado: © colaboradores de OpenStreetMap, ODbL. Ver [Licencias](LICENCIAS.md) y [Créditos](CREDITOS.md).

Proyecto de aficionados, sin relación con Emova, SBASE ni los fabricantes de los trenes.
