# Plan 016 — Informe y exportación

Sin código. Cada apartado dice qué RF cubre. Paso 0 (regla 10) hecho el 2026-12-12: las dependencias duras (S-010,
S-012, S-014, S-015) están hechas con la `v0.1.5` de OGR-CoreBlock fijada; S-017 (blanda) no. La spec se reevaluó ese
día (decisiones 1–12 de la spec).

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Dos secciones nuevas, formato 15**: `summary` (`Summary(title, analysis, author, company, created, comments[5])`, textos; `created` ISO 8601 a segundos, vacío en los ficheros antiguos) y `report` (`ReportOptions`: secciones visibles, comentarios `(after, text)`, estilo, imagen de portada, cabecera, pie, marca de agua, saltos, tamaño de página, filas de la tabla, idioma). Las dos con `results_independent`: no entran en la huella del modelo. | Campos en `settings`: su lectura exige claves exactas y no es un ajuste del cálculo. Huella con clave vacía (como `views`): cambiaría la huella de todo fichero de la versión 14 y sus resultados saldrían desfasados (decisión 5). | RF-1, RF-18 |
| **La fecha de creación la pone `project_new`** de la API (hora local del equipo); el núcleo da el valor por defecto vacío, determinista. | Ponerla en `default()`: dos proyectos por defecto serían distintos y los tests de ida y vuelta compararían horas. | RF-1 |
| **Autor y empresa por defecto del usuario** en las preferencias (`summary_defaults`, como `display_defaults` de la spec 010) que `user_defaults()` mezcla en `project_new`. | Guardarlos en «Hacer predeterminados» de los ajustes: son datos de quien firma, no ajustes del cálculo. | RF-1 |
| **El informe es HTML hecho en la API** (`api/report/`, sin Qt): un `ReportBuilder` con el documento, las opciones, el traductor del idioma del informe, las imágenes y los datos vistos; da el HTML, la lista de secciones con su ancla y la de las que se ocultan. Las cifras pasan por `api.units` y por `results.cell` (unidad y decimales del proyecto). | En `core`: el núcleo no convierte unidades (AGENTS.md). En la ventana: la API (y la 017) no podría generarlo. Una plantilla de texto aparte: más piezas que el HTML a mano, como OGR Data. | RF-2–RF-8, RF-10, RF-17 |
| **Traductor por idioma sin cambiar el activo**: `report_translator(lang)` junta el español de OGR-GUI y el de este programa (`i18n.spanish()`); en inglés, la identidad. Los textos del informe son claves inglesas de `api/report/texts.py` (TEXTS), con su español en `i18n/es_report.py`. | `set_language` durante la generación: cambiaría la ventana y avisaría a sus oyentes. | RF-10 |
| **El PDF, la impresión y la vista previa salen de una sola paginación** (`gui/report/pages.py`): un `QTextDocument` con el HTML y el tamaño de la página menos cabecera y pie; cada página se pinta con la cabecera, el contenido, el pie (resumen y «página n de N») y la marca de agua; `QPdfWriter` para PDF, `QPrinter` para imprimir y la vista previa (`QPrintPreviewWidget`). Dos pasadas: la segunda pone en el índice la página de cada sección. Los saltos de página son `page-break-before` del HTML. | `QTextDocument.print_`: no tiene cabecera, pie ni marca de agua. Una biblioteca de PDF (reportlab): otra dependencia para lo que Qt ya hace. | RF-2, RF-3, RF-8, RF-9 |
| **La ventana del informe** (`gui/report/window.py`): ventana propia, no modal, con barra (Actualizar, Exportar PDF…, Guardar HTML…, Imprimir…, zoom), panel de navegación (índice que lleva a la página de la sección; búsqueda que da las páginas donde aparece el texto), la vista previa en el centro y, a la derecha, las casillas de visibilidad y las opciones (cada cambio, un paso «Report options» con `report_options_set`), las figuras (las pestañas abiertas, con casilla) y los comentarios (añadir, quitar, tras qué sección). | Un diálogo modal: la referencia la abre aparte y el usuario consulta el modelo mientras tanto; un modal no se puede probar. | RF-3, RF-4, RF-8, RF-9, RF-15, RF-16, RF-18 |
| **Figuras**: la ventana captura con `ViewsController.image()` cada pestaña marcada (y la vista «Todos los análisis» para la portada); con el tema oscuro aplica el claro un momento, captura y vuelve (decisión 10). PNG en base64 dentro del HTML (`data:`), que `QTextDocument` también dibuja. | Volver a pintar cada vista con colores claros: cada vista tiene su forma de pintar y tres de ellas (VTK, matplotlib, QPainter) leen el tema activo. | RF-8 |
| **Segundo plano**: el HTML se genera con `run_task` de `ogr_ui.background` (progreso por sección, Cancelar); la paginación, en la ventana (Qt y sus fuentes en el hilo de la ventana). Cancelar deja la vista previa anterior. | Generar en el hilo de la ventana con 3 s de presupuesto: con 30 000 bloques y figuras la ventana se congelaría. | RF-16 |
| **Error al escribir** (RF-15): las operaciones de guardar dan `ApiError` con el motivo (`report.not_written` con el texto del sistema); la ventana lo dice en su barra y sigue abierta con la vista previa. | Un cuadro modal: la ventana ya tiene barra de estado y un modal no se prueba. | RF-15 |
| **Geometría 3D** (`api/geometry_export.py`, sin Qt): reúne el talud (`slope_polyhedron` alrededor de los bloques), los bloques (`wedge_polyhedron`, `planar_polyhedron`, `toppling_blocks` de la spec 010) del visto o de todos los de la tabla filtrada, sus caras por papel, la lámina freática (`phreatic_sheet`) y los bulones de las filas (cabeza y salida del resultado de la spec 009); escribe DXF R12 ASCII (capas en la tabla LAYER, `3DFACE` de 3 o 4 vértices —en triángulos si hay más—, `LINE` para los bulones) u OBJ (`o`/`g`, `v`, `f`), en la unidad de longitud del proyecto. | ezdxf para escribir: dependencia del programa por un formato de texto sencillo (la propietaria la admite solo para los tests). Exportar solo los bloques: el RF-12 pide talud, agua y bulones. | RF-12 |
| **Imprimir una vista** (`gui/report/printing.py`): la imagen de la pestaña activa (la misma que «Copiar») escalada a la página, con el resumen al pie; vista previa con `QPrintPreviewDialog`, pedida por una función de `questions` (modal: los tests la sustituyen). | Imprimir el widget con `render()`: las vistas VTK no se pintan con `render()`. | RF-2, RF-13 |
| **Fuerzas favorables con nombre** (`FAVOURABLE_NAMES` en `api/ops/results.py`): cohesión, agua encharcada, cargas de presión, cargas puntuales, sismo, sostenimiento pasivo, gunita, bulones activos; el informe y el panel de detalle los usan (anomalía de la decisión 12). | Dejar el panel como está: «passive support» sin traducir incumple la regla 2. | RF-7 |
| **Las órdenes**: «Project Summary…», «Report Generator…», «Export 3D Geometry…» y «Print…» en «File» (tras «Save As…», como el bloque de salidas de la referencia), en el buscador; «Print…» gris sin vista ni gráfica que imprimir, «Export 3D Geometry…» gris sin bloques al día, diciendo por qué. | Un menú «Información» propio: la referencia lo tiene en su cinta; aquí la barra de menús sigue el flujo y la salida es de «Archivo». | RF-1, RF-3, RF-12, RF-13 |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}` (el núcleo no importa Qt):

- `core/summary/__init__.py`, `core/summary/model.py` — `Summary`, `COMMENT_LINES = 5`, `check_summary`. RF-1.
- `core/summary/section.py` — lectura, escritura, `results_independent`, registro (since 15). RF-1.
- `core/report/__init__.py`, `core/report/model.py` — `ReportOptions`, `SECTIONS` (claves en el orden del informe),
  `STYLES`, `PAGE_SIZES`, `LANGUAGES`, `check_report`. RF-4, RF-8, RF-18.
- `core/report/section.py` — lectura, escritura, `results_independent`, registro (since 15). RF-18.
- `core/project/sections.py` — el registro importa las dos secciones; `core/project/fingerprint.py` — salta las
  secciones con `results_independent`. RF-1, RF-18.
- `core/project/fileformat.py` — formato 15; `tests/data/format_v15.ogrsb`. RF-1, RF-18.
- `core/messages.py` — `summary.date`, `report.not_written` (también la geometría), `geometry.nothing`,
  `geometry.unknown_format`, `geometry.unknown_blocks`.
- `api/ops/project.py` — `project_new` pone la fecha de creación. RF-1.
- `api/ops/summary.py` — `summary_get`, `summary_set` (paso «Project summary»). RF-1, RF-17.
- `api/report/__init__.py`, `api/report/texts.py` (TEXTS, nombres de campos y elecciones),
  `api/report/translate.py` (`report_translator`), `api/report/html.py` (piezas: tabla de pares, rejilla, imagen,
  estilos), `api/report/inputs.py` (ajustes, talud, juntas, agua, cargas, sostenimiento), `api/report/results.py`
  (resumen de resultados, bloque visto, tabla de bloques, probabilístico), `api/report/builder.py` (portada, índice,
  título, resumen, figuras, comentarios, montaje y secciones ocultas). RF-2, RF-4–RF-8, RF-10.
- `api/ops/report.py` — `report_options_get`, `report_options_set` (paso «Report options»), `report_html`,
  `report_save` (HTML). RF-9, RF-15, RF-17, RF-18.
- `api/geometry_export.py` — reunir las piezas, `dxf_text`, `obj_text`; `api/ops/geometry.py` —
  `geometry_export(path, blocks="viewed"|"table", viewed)`. RF-12, RF-15, RF-17.
- `api/ops/results.py` — `FAVOURABLE_NAMES`, `favourable_names(keys, translate)`. RF-7.
- `api/ops/__init__.py` — el registro de las operaciones nuevas. RF-17.
- `gui/report/__init__.py`, `gui/report/pages.py` (paginación, pintado, PDF, impresión), `gui/report/window.py`
  (ventana del informe), `gui/report/summary_dialog.py` (`SummaryEditor` en el `EditorDialog` de OGR-CoreBlock 016),
  `gui/report/printing.py` (imprimir una vista). RF-1–RF-4, RF-8, RF-9, RF-13, RF-15, RF-16.
- `gui/actions.py`, `gui/inventory.py`, `gui/main_window.py` (órdenes y grises), `gui/app.py` (autor y empresa por
  defecto), `gui/questions.py` (ficheros del informe y de la geometría, vista previa de impresión),
  `gui/views/details.py` (los nombres de las fuerzas favorables). RF-1, RF-3, RF-7, RF-12, RF-13.
- `i18n/es_report.py` — textos nuevos; `i18n/__init__.py`.
- `pyproject.toml` — extra `[test]` con `ezdxf`.

## Modelo de datos

Formato 15. Textos tal cual (UTF-8).

```json
"summary": {"title": "", "analysis": "", "author": "", "company": "", "created": "2026-12-12T10:30:00",
            "comments": ["", "", "", "", ""]},
"report": {"sections": {"cover": true, "toc": true, "title": true, "project_summary": true, "project_settings": true,
                        "slope": true, "joint_orientations": true, "joint_properties": true, "water": true,
                        "loads": true, "bolt_properties": true, "bolt_patterns": true, "spot_bolts": true,
                        "shotcrete": true, "results_summary": true, "block_data": true, "block_table": true,
                        "figures": true},
           "comments": [{"after": "results_summary", "text": "…"}],
           "style": "sans", "cover_image": true, "header": "", "footer": true, "watermark": "",
           "page_breaks": false, "page_size": "a4", "table_rows": 50, "language": ""}
```

- Comprobaciones: cinco comentarios del resumen; `created` vacío o ISO 8601; `after` una sección conocida; `style` en
  («sans», «serif»); `page_size` en («a4», «letter»); `table_rows` de 1 a 10 000; `language` en («», «en», «es»).
- Conversión 14 → 15: las dos secciones por defecto (`created` vacío).
- La huella del modelo no las tiene (decisión 5); la del documento sí (cambiarlas marca el proyecto modificado y se
  deshace).

## Validación numérica

| Caso | Fuente | Qué se compara | Tolerancia |
|---|---|---|---|
| (a) Resumen de resultados | Captura 131 del programa de referencia | FS mínimo de cuña 0,989, plana 1,213, vuelco 0,850 en el HTML | el texto exacto con 3 decimales |
| (a') Datos de entrada | El modelo del proyecto | Cada dato del talud, las juntas y los ajustes en el HTML, con su unidad (y en imperial, convertido) | el texto de `api.units` |
| (b) DXF | Lector independiente (ezdxf) | Vértices de cada `3DFACE` del bloque contra los del poliedro de la spec 010 | 1e-6 m; 1e-6 ft en imperial |
| (b') OBJ | Formato de Wavefront | Vértices y caras releídos | 1e-12 relativo |
| (c) PDF | Lector independiente (`QPdfDocument`) | Se abre y tiene las páginas del documento | exacto |

## Estrategia de tests

- Núcleo (sin Qt): `test_report_model.py` (valores por defecto, ida y vuelta, errores por su ruta, formato 15 y los
  ficheros 1–14 abren con el resumen y las opciones por defecto, la huella del modelo no cambia con ellas y la del
  documento sí, resultados de un fichero 14 al día).
- API: `test_report_api.py` (resumen: leer, cambiar en un paso que se deshace, la fecha de `project_new`; opciones:
  leer y cambiar; el HTML: cada sección se oculta con su casilla y sola sin datos; cada opción mueve el HTML —regla
  7—; el idioma; los comentarios tras su sección; la tabla con N filas y el aviso; las fuerzas favorables con nombre;
  RF-5; guardar HTML y el error RF-15), `test_report_validation.py` (casos a y a'), `test_geometry_export.py` (capas,
  DXF releído con ezdxf, OBJ, imperial, todos los bloques de la tabla, error de escritura).
- Ventana (offscreen): `test_report_window.py` (las órdenes en el menú y el buscador con sus grises; el diálogo del
  resumen y «Defaults…»; la ventana del informe: vista previa con páginas, índice que lleva a la página, búsqueda,
  casillas y opciones que cambian el modelo en un paso, figuras, comentarios, PDF releído con `QPdfDocument`, HTML,
  error de escritura sin perder el informe; imprimir una vista a PDF con el pie; textos en español).
- Rendimiento: `test_report_timing.py` (`TIMED`): el informe del proyecto por defecto, HTML y paginación, < 3 s.
- Idioma y tema: capturas en español e inglés, claro y oscuro, a 1366×768 en la validación; `test_i18n` con
  `es_report`; la regla 9 sobre los ficheros nuevos.

## Cómo se conecta lo que falta (blandas)

- Spec 017 (MCP): expone `summary_get`, `summary_set`, `report_options_get`, `report_options_set`, `report_html`,
  `report_save` y `geometry_export`, ya en la tabla de la API; el PDF sin ventana puede añadirse allí con Qt sin
  pantalla (`gui/report/pages.py` solo necesita `QGuiApplication`).

## Riesgos

- Sin carpeta de fuentes (los tests sin pantalla), Qt dibuja el PDF sin texto: los tests leen el HTML de origen y del
  PDF solo las páginas; la demostración se hace con `QT_QPA_FONTDIR`.
- El cambio de tema para capturar figuras en oscuro se ve un instante en la ventana.
- La paginación de `QTextDocument` no evita cortar una tabla entre páginas (repite la fila de cabecera de la tabla
  de bloques con `thead`).
