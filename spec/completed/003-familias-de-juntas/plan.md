# Plan 003 — Familias de juntas

Sin código. Cada apartado dice qué RF cubre. Spec aprobada y reevaluada el 2026-12-08.

**Paso 0, dependencias (regla 10).** Comprobadas el 2026-12-08 con la `v0.1.1` de OGR-CoreBlock
fijada e instalada desde su etiqueta: C-002, C-005, C-016a, S-001 y S-002 hechas; la blanda C-011 está
en la misma etiqueta y se usa desde el principio (sección «Dependencias» de la spec).

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Una sección `joints` del modelo** con dos listas: `properties` y `families`, valores inmutables (dataclasses congeladas) como la sección `slope`. Cada propiedad y cada familia tienen una **clave** estable (`p1`, `f1`…) a la que apuntan las orientaciones y la base de vuelco; el nombre es solo texto. | Apuntar por nombre o por posición: renombrar o reordenar rompería las referencias. Dos secciones (propiedades y familias): se comprueban juntas (una orientación apunta a una propiedad) y cambian juntas al importar o al sustituir. | RF-1, RF-2, RF-8, RF-9, RF-21 |
| **Datos propios en `core/joints/model.py`, no los de `ogr_coreblock.ui.editors.model`.** La ventana convierte entre los dos (filas `JointRow`, propiedades `JointProperty` del editor común). | Guardar los del editor común: viven en `ogr_coreblock.ui` (extra `[gui]`, importan `ogr_ui` y la estadística), y el núcleo de este programa no importa interfaz (capas). | RF-1, RF-9, RF-22 |
| **La propiedad guarda los parámetros de los tres modelos** por la clave de modelo de OGR-CoreBlock 005 (`mohr_coulomb`, `barton_bandis`, `power_curve`), y la ondulación. Los rangos salen de `MODELS` y `WAVINESS` de OGR-CoreBlock, no se copian. | Guardar solo el modelo activo: el editor común conserva los tres (RF-9) y se perdería lo escrito al cambiar de modelo. | RF-9 |
| **Comprobación entera al leer y al aplicar** (`check_joints`): claves únicas, color `#rrggbb`, rangos, propiedades que existen, una familia incluida al menos y ninguna incluida vacía. Mensajes en `core/messages.py` con la ruta del campo. | Comprobar solo en la ventana: la API y el fichero dirían otra cosa (lección de la 002). | RF-2, RF-5, RF-5b, RF-11, RF-21, RF-22 |
| **Huella sin lo inactivo**: sin nombres ni colores; de una familia excluida, solo su clave, que está excluida y cuántas orientaciones tiene (la numeración); de las propiedades, solo las que usa una familia incluida, por clave y ordenadas (reordenar no cambia un resultado). | Toda la sección: renombrar o tocar una familia excluida dejaría resultados desfasados sin motivo (spec 001, «Dos huellas»). | RF-21 |
| **Formato 3** con la sección `joints` y la conversión 2 → 3 (la sección que falta toma la por defecto). Lleva `tests/data/format_v3.ogrsb`; los ejemplos 1 y 2 se quedan y abren convertidos. | Sección opcional en el formato 2: la 001 fijó que cada sección nueva sube la versión (decisión 33). | RF-21 |
| **Combinaciones en `core/joints/combinations.py`**: una función pura de (talud, juntas) a la numeración y a las combinaciones de cada rotura con lo descartado y su motivo. Pares por lotes con `intersection_line` de OGR-CoreBlock 002 (paralelas: su código `PARALLEL`); límites con `azimuth_difference` (valor absoluto, límite cerrado). La dirección de la cara es el acimut de la normal exterior en planta (spec 002: dirección de buzamiento, o la opuesta en voladizo). La ventana y la API llaman a la misma función. | Que cada rotura filtre por su cuenta: tres maneras de contar (RF-17 dice una lista para las tres). Registrar un «análisis» en el anfitrión del cálculo: no hay resultado que guardar ni FS; las 004–006 sí registrarán los suyos y llamarán a esta función. | RF-7, RF-12, RF-13, RF-15–RF-17 |
| **Motivos como mensajes del núcleo** (`combination.parallel`, `combination.outside_limits`, `combination.no_slope`), con los números de junta y los ángulos como campos; la ventana los traduce. Las 004–006 añaden los suyos al mismo catálogo. | Textos en la ventana: la API daría otra cosa. | RF-17 |
| **Importación en `core/joints/importing.py`**: de un `JointImport` de OGR-CoreBlock 011 y unas `ImportOptions` (planos, conservar familias, familia de destino, reemplazar, sin familia, propiedad, Terzaghi y los nombres en el idioma de quien llama) a las juntas nuevas y un informe (familias, orientaciones, repetidas, filas omitidas, avisos, lo no importado). Planos medios con `JointImport.set_statistics(weighted=…)`. Las repetidas se quitan **por familia** (a 1e-9°, también frente a lo que ya tenía la familia de destino al añadir). `ogr_coreblock.io` se importa al usarse: arrastra la estadística (scipy). | `JointImport.without_duplicates`: quita repetidas en todo el fichero, y RF-18b habla de una familia; en los tutoriales da lo mismo (decisión 8 de la spec, que se ajusta). Leer el fichero en la ventana: la API (y el MCP) no podría importar. | RF-18, RF-18b |
| **API** (`api/ops/joints.py`): `joints_get` (juntas escritas, numeración, combinaciones), `joint_orientations_set` (familias enteras), `joint_properties_set` (propiedades enteras y sustitutas `{borrada: sustituta}`), `joint_orientation_set` (una junta por su número: el panel) y `joints_import` (ruta y opciones). Cada una lee de nuevo el todo, lo comprueba y hace un paso con nombre. Las claves nuevas de propiedades y familias se renombran a la siguiente libre (`pN`, `fN`). | Una sola `joints_set`: el nombre del paso dependería de qué cambió, y la ventana tiene tres órdenes y un panel. | RF-11, RF-20, RF-22 |
| **Nombres por defecto en el idioma de quien crea el proyecto**: `project_new` admite `names` (`joint_set`, `joint_property`); la ventana pasa los suyos con `tr()`. Sin ellos, inglés. | Nombres fijos en inglés: un usuario en español vería «Joint set 1» (regla 2). Un nombre vacío que la ventana traduce: el editor común exige nombre. | RF-3 (decisión 9) |
| **Diálogo de orientaciones propio** (`gui/joint_dialogs.py`): a la izquierda la lista de familias (color, nombre, en gris las excluidas) con Añadir, Borrar, Subir, Bajar e Importar…; a la derecha nombre y color (`ColourButton` de OGR-CoreBlock), la casilla de incluir, los ajustes de plana y vuelco (`ValueBox`, propiedad de base en un desplegable), «Juntas 5–8» y la **tabla común** `JointOrientationTable`; abajo, el resumen de combinaciones y su lista de descartes. Todo en `EditorDialog`. | Reutilizar `PropertyEditor` de OGR-CoreBlock para la lista de familias: sus textos hablan de «propiedad», trae «copiar valores» y «solo las usadas» que aquí no significan nada, y su regla de borrado (la última) no es la de RF-5 (la última incluida). | RF-1–RF-5b, RF-7, RF-17 |
| **Propiedades con el editor común**, en una subclase que dice quién usa cada propiedad (motivo del gris de Borrar) y con «Sustituir y borrar…» al lado, que pide la sustituta en un menú, la anota y borra; el diálogo da (propiedades, sustitutas). | Reescribir el editor: es de OGR-CoreBlock (016a). Pedir antes a OGR-CoreBlock la orden de sustituir: el editor común ya admite páginas y subclases; si InfraBlock la necesita, se sube allí. | RF-8, RF-9, RF-11 |
| **Diálogo de importación** propio: el fichero se lee primero (OGR-CoreBlock 011), el diálogo muestra las opciones y un resumen en vivo de lo que entrará (la función del núcleo sobre las juntas del momento), y Aceptar en gris con el motivo si no entra nada. Desde el menú aplica por la API; desde el diálogo de orientaciones cambia lo que se está editando. El diálogo de abrir ofrece «Tablas CSV (*.csv)» y «Todos los ficheros (*)» (regla 9). | Un diálogo común en OGR-CoreBlock: hoy solo lo usa este programa; si InfraBlock (I-004) lo necesita igual, se pide subirlo. | RF-18, RF-18b |
| **Panel lateral** (`gui/joint_panel.py`): un `QDockWidget` a la derecha con una tabla de todas las orientaciones (número, familia con su color, buzamiento y dirección); las celdas de ángulo se editan con `ValueBox` (flechas de 1°, selecciona al entrar, valida). Cada cambio llama a `joint_orientation_set` y la ventana recalcula. Se muestra u oculta con «Ver > Panel de juntas». Las de familias excluidas, en gris y sin editar, con el motivo en su consejo. | Una caja por orientación: con 283 orientaciones serían 566 cajas. Editar en el diálogo: B3 pide «sin abrir diálogos». | RF-24, RF-7 |
| **Menú «Juntas»** con «Orientaciones…», «Propiedades…» e «Importar…», y «Ver > Panel de juntas», en la tabla de acciones, con su consejo, el inventario y el buscador. Los diálogos se abren con `open()`, modales a la ventana, y `busy()` los cuenta. Los editores comunes se importan al abrir el primer diálogo (spec 002, arranque). | Diálogos no modales: habría que recargarlos al deshacer o al cambiar las unidades (spec 002, RF-19). | RF-23 |
| **Numeración en la tabla común (decisión 10 de la spec)**: se pide a OGR-CoreBlock que `JointOrientationTable` pueda empezar a numerar sus filas en otro número (petición en `../../Promps/`). Mientras, el diálogo escribe «Juntas 5–8» sobre la tabla. (Cambio del 2026-12-17: con la `v0.1.14` fijada, la tabla empieza en ese número con `set_first_number` y el rótulo se quita.) | Cambiar el modelo privado de la tabla desde aquí: rompería con cualquier versión nueva del núcleo. | RF-7 |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}`. `core` no importa Qt, `ogr_ui` ni `ogr_coreblock.ui`; sí
`ogr_coreblock.orientation`, `ogr_coreblock.strength` y, al usarse, `ogr_coreblock.io`.

- `ogr_suprablock/core/joints/__init__.py`: el paquete.
- `ogr_suprablock/core/joints/model.py`: `JointProperty`, `Orientation`, `Family`, `Joints`, los
  valores por defecto, los rangos y `check_joints`. RF-1–RF-3, RF-5, RF-5b, RF-8, RF-9.
- `ogr_suprablock/core/joints/section.py`: la sección `joints` (leer, escribir, huella, conversión 2 →
  3, registro tras `slope`). RF-21.
- `ogr_suprablock/core/joints/combinations.py`: numeración y combinaciones. RF-7, RF-12, RF-13,
  RF-15–RF-17.
- `ogr_suprablock/core/joints/importing.py`: opciones, juntas importadas e informe. RF-18, RF-18b.
- `ogr_suprablock/core/messages.py`: mensajes de juntas, combinaciones e importación.
- `ogr_suprablock/core/project/sections.py` (importa la sección al final) y `fileformat.py` (formato 3).
- `ogr_suprablock/api/ops/joints.py` y `api/ops/project.py` (`names` en `project_new`), en
  `OPERATIONS`. RF-11, RF-20, RF-22.
- `ogr_suprablock/gui/joint_dialogs.py`: orientaciones, propiedades e importación. RF-1–RF-5b, RF-7,
  RF-8, RF-9, RF-11, RF-17, RF-18.
- `ogr_suprablock/gui/joint_panel.py`: el panel. RF-24.
- `ogr_suprablock/gui/actions.py`, `inventory.py`, `main_window.py`, `app.py`, `questions.py`: menú,
  acciones, abrir, aplicar, panel, nombres por defecto, pregunta del fichero. RF-23.
- `ogr_suprablock/i18n/es_joints.py`: el español de las juntas; `i18n/__init__.py` lo junta.
- `ogr_suprablock/mcp_server/`: nada (spec 017).
- `tests/`: `test_joints_model.py`, `test_joints_combinations.py`, `test_joints_import.py`,
  `test_joints_api.py`, `test_joint_dialogs.py`, `test_joint_panel.py`, `test_joints_timing.py`,
  `data/format_v3.ogrsb`; se adaptan los de la 001 y la 002 que fijaban el formato 2 y los menús.

## Modelo de datos

Fichero, versión 3 (en unidades internas):

```
"joints": {
  "properties": [
    {"key": "p1", "name": "Joint property 1", "colour": "#e69f00", "model": "mohr_coulomb",
     "parameters": {"mohr_coulomb": [0.0, 35.0, 0.0], "barton_bandis": [10.0, 30000.0, 30.0],
                    "power_curve": [0.7, 1.0, 3.0, 0.0]},
     "waviness": 0.0}
  ],
  "families": [
    {"key": "f1", "name": "Joint set 1", "colour": "#56b4e9", "included": true,
     "planar": {"lateral_limits": 20.0},
     "toppling": {"spacing": 2.4, "lateral_limits": 30.0, "base_property": "p1"},
     "orientations": [{"dip": 45.0, "dip_direction": 125.0, "property": "p1"},
                      {"dip": 70.0, "dip_direction": 225.0, "property": "p1"},
                      {"dip": 30.0, "dip_direction": 185.0, "property": "p1"},
                      {"dip": 60.0, "dip_direction": 5.0, "property": "p1"}]}
  ]
}
```

- Rangos: buzamiento [0, 90]; dirección [0, 360]; límites laterales [0, 90]; espaciado > 0; parámetros
  y ondulación, los de OGR-CoreBlock 005 (`MODELS`, `WAVINESS`: φ, φr e i en [0, 90)). Color
  `#rrggbb`. Claves: texto no vacío, únicas en su lista.
- Conversión 2 → 3: añade `model.joints` con las juntas por defecto (nombres en inglés).
- Las juntas son dato del modelo, no ajuste (spec 001, RF-26): no se guardan como valor por defecto.

Combinaciones (lo que da `joints_get` y usarán las 004–006), números de junta desde 1:

```
{"numbers": [{"number": 1, "family": "f1", "row": 0}, …],
 "wedge":    {"tested": [[1, 2], …], "skipped": [{"joints": [a, b], "reason": {code, message, fields}}]},
 "planar":   {"reference": 185.0, "tested": [3], "skipped": [{"joint": 1, "reason": …}]},
 "toppling": {"reference": 5.0, "tested": [{"joint": 4, "spacing": 2.4, "base_property": "p1"}], "skipped": […]},
 "problems": [ … ]}
```

## Validación numérica

Los casos (a)–(e) de la spec, contra los tutoriales y el criterio publicado (regla 1):

| Caso | Fuente | Valor |
|---|---|---|
| (a) Proyecto por defecto | Goodman (1980), Hudson y Harrison (1997): límite ±20° / ±30°; contado a mano | 6 pares; plana {3}; vuelco {4} |
| (b) Tutorial 8, familia 2 | Ayuda y tutorial 8 de la referencia (2 planos, 2 vuelcos) | 16 pares; plana {3, 5}; vuelco {4, 6} |
| (c) Tutorial 8 importado | Proyecto terminado del tutorial (`../Referencias/`) | 8 familias: 22, 16, 1, 45, 56, 14, 81, 48; primeras orientaciones; 1574 pares con 2, 4 y 6 |
| (d) Tutorial 2 importado | Proyecto terminado del tutorial | 111 orientaciones; 20/258, 39/8, 12/145 |
| (e) Bordes | Definición del límite cerrado | 20,0° entra, 20,001° no; 355° y 5° a 10°; voladizo 70/5 → 185° |

Los ficheros del programa de redes estereográficas se buscan por su carpeta y su nombre bajo
`../Referencias/` y se omiten con su motivo si no están; nada suyo se versiona (regla 9).

## Estrategia de tests

- **Núcleo, sin Qt** (`test_joints_model.py`, `test_joints_combinations.py`, `test_joints_import.py`):
  - valores por defecto de la tabla de la spec 001 (con los nombres de la decisión 9);
  - ida y vuelta de la sección; un campo desconocido o que falta, con su ruta; cada rango y cada
    referencia rota rechazados con su ruta;
  - RF-5 y RF-5b en la comprobación;
  - huella: nombres, colores, familia excluida, propiedad sin usar y orden de propiedades no la
    mueven; un dato usado sí;
  - conversión de los ejemplos 1 y 2; el ejemplo 3 abre y guarda los mismos bytes;
  - combinaciones (a), (b), (e) y paralelas; una familia excluida no se prueba y no renumera;
  - importación con una tabla CSV escrita en el test (todas las opciones) y (c), (d) con los
    ficheros de `../Referencias/`.
- **API** (`test_joints_api.py`): `joints_get`; cada operación hace un paso con nombre y otra igual
  ninguno; lo inválido se rechaza sin tocar el modelo; sustitutas; claves nuevas renombradas; deshacer;
  guardar y abrir; `project_new` con nombres.
- **Ventana, offscreen** (`test_joint_dialogs.py`, `test_joint_panel.py`): el menú «Juntas» y el
  buscador; cada diálogo abre con lo del proyecto, Aplicar hace un paso, Cancelar no; RF-3, RF-5,
  RF-5b; «Juntas 5–8»; resumen y descartes en vivo; sustituir y borrar; importar desde el menú y desde
  el diálogo; el panel edita, deshace y refleja los cambios; `busy()`.
- **Idioma, tema y tamaño**: claves nuevas en el test de textos; los diálogos y el panel en español y
  tema oscuro caben a 1366×768; capturas offscreen en el scratchpad para la lista UX.
- **Rendimiento** (test de tiempos): 20 orientaciones aplicadas por la ventana y refrescadas < 400 ms;
  4950 pares < 50 ms.
- **Regla 7**: los límites laterales mueven las listas de plana y vuelco; el espaciado y la propiedad
  de base, los datos del vuelco; incluir mueve los pares; la propiedad de una orientación y los
  parámetros de una propiedad usada, la huella.

**UX (RF y guía):** B2 (aplicar recalcula), B3 (panel), B4 (color de familia en lista y panel), B6
(grises con motivo), B8 (`ValueBox`, desplegable de un clic de la tabla común), B9 (un paso por
cambio), B12 (unidad del espaciado).

Textos nuevos en `i18n/es_joints.py`; los mensajes del núcleo en `es_messages.py`.

## Riesgos

- **La tabla común numera desde 1** (decisión 10): hasta que OGR-CoreBlock lo permita, la numeración
  única solo se ve fuera de la tabla. Petición en `../../Promps/`.
- **Importar arrastra scipy** (≈ 2 s la primera vez): se importa al usar, nunca al arrancar.
- **Pegar mil filas**: la tabla común ya mide solo las primeras filas para el ancho (spec 016).
- **Los recuentos del tutorial 8 dependen de quitar repetidas por familia**: si la 004 encuentra que la
  referencia forma otra cosa, se cambia esta spec antes que el código.
