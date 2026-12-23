# Cómo colaborar

Gracias por querer sumar. No hace falta saber programar: un dato bien medido o un error bien explicado ayudan tanto como un modelo.

| Quiero… | Qué hacer |
|---|---|
| Avisar de un error | Abrir un *issue* con el formulario **Error** |
| Aportar una medida, un plano o una foto mía | Formulario **Dato o foto** |
| Proponer una idea | Formulario **Idea** |
| Corregir algo o sumar un tren | Seguir esta guía y mandar un *pull request* |

Si no sabés por dónde empezar, mirá la pestaña *Issues*. Antes de un trabajo grande, como un tren entero, abrí un *issue* para avisar: así dos personas no hacen lo mismo.

## Qué se acepta

- **Trabajo propio**, o de otros con una licencia que permita compartirlo y modificarlo, con su autor y enlace.
- **Nada sacado de otros juegos o rutas**, aunque la descarga sea gratis. Tampoco fotos bajadas de internet sin licencia clara, planos confidenciales ni logos.
- **Avisos y publicidades inventados**, sin marcas reales.
- **Cada medida, con su fuente.** Si es a ojo, vale igual, pero se anota como estimada.
- Si usaste inteligencia artificial, contalo en la propuesta y revisá el resultado: respondés por lo que mandás.
- Para sacar fotos o medir, solo zonas abiertas al público y respetando las normas del Subte. Nunca bajar a las vías. En lo posible, sin caras reconocibles.

Lo que mandás se publica con las [licencias del proyecto](LICENCIAS.md): GPL v3 los programas, CC BY-SA 4.0 lo demás. Seguís siendo autor de tu trabajo y figurás en [Créditos](CREDITOS.md) con el nombre que elijas.

Colaborar es voluntario y no se paga.

## Preparar la computadora

Hacen falta Windows, [Open Rails 1.6.1](https://openrails.org), [Blender 5.3](https://www.blender.org) y [Python 3](https://www.python.org). El exportador ya viene incluido. Si Blender u Open Rails no están en su carpeta habitual, indicá dónde:

```powershell
$env:BLENDER_EXE = 'D:\Blender\blender.exe'
$env:OPENRAILS_DIR = 'D:\Open Rails'
```

La carpeta `build/` no está en el repositorio. Para tener el juego hay que construirlo una vez, desde la carpeta del proyecto:

```powershell
python herramientas/construir.py a_brugeoise
python herramientas/construir_ruta.py linea_a
.\jugar.cmd
```

## Corregir una estación o la vía

La ruta se genera con programas: los cambios se hacen en `rutas/linea_a/`, nunca en `build/`.

| Archivo | Qué define |
|---|---|
| `definicion.py` | Vías, andenes, señales y horarios |
| `estaciones.py` | Forma, colores y equipamiento de cada estación |
| `moderno.py` | Carteles, pantallas y avisos |
| `escenografia.py`, `malla.py` | Túneles y armado general |

Para rehacer solo una estación: `python herramientas/construir_ruta.py linea_a --solo=est_lima`. Para rehacer solo vías, señales y horarios: `--sin-formas`.

## Agregar un tren

1. Avisá en un *issue* qué tren vas a hacer.
2. Creá `trenes/<línea>_<modelo>/` con las carpetas `modelo/` y `texturas/`.
3. Copiá `trenes/a_brugeoise/ficha.json` y completala. Es la única fuente de medidas: el modelo, la física y las pruebas salen de ahí. Los datos a ojo van también en la lista `estimados`.
4. Modelá, de una de estas dos formas:
   - **A mano:** `modelo/<ID>.blend`, donde `<ID>` es el `id` de la ficha.
   - **Con un programa:** `modelo/construir.py`, como La Brugeoise. En ese caso el `.blend` se reescribe solo y no se sube.
5. Seguí la [metodología](docs/03-metodologia.md): nombres de las piezas móviles, niveles de detalle y límites de triángulos.
6. Construilo con `python herramientas/construir.py <carpeta>`. Se detiene y explica qué falta si algo no cumple las reglas.
7. Probalo con `.\jugar.cmd PlazaDeMayo_SanPedrito <ID>`. El tren va a la línea A, sin horario, solo como prueba; las otras líneas todavía no están.

Un tren a medio hacer también sirve: mandalo como borrador (*draft pull request*).

## Probar antes de mandar

| Si cambiaste… | Corré |
|---|---|
| Un tren | `python herramientas/construir.py <carpeta>` |
| Vías, señales, andenes u horarios | `.\herramientas\openrails\conducir.ps1 -Recorrido <nombre>` con los tres recorridos. Tiene que terminar en `VIAJE CORRECTO` |
| Algo que se ve | Abrir el juego y sacar una captura |

Si no pudiste correr alguna prueba, decilo en la propuesta y no pasa nada.

## Mandar los cambios

1. Hacé un *fork* del repositorio y una rama con un nombre claro, como `corrige-cartel-lima`.
2. Un tema por propuesta: es más fácil de revisar.
3. Agregate a [Créditos](CREDITOS.md) si querés figurar.
4. Abrí el *pull request* y completá la plantilla, con capturas de antes y después si cambia algo que se ve.

Quien mantiene el proyecto revisa cada propuesta y puede pedir cambios. Nada entra sin esa revisión.

Tratá a los demás con respeto. Las críticas van al trabajo, no a la persona.
