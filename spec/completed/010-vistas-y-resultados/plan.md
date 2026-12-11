# Plan 010 — Vistas y resultados

Sin código. Cada apartado dice qué RF cubre. Paso 0 (regla 10) hecho el 2026-12-11: las dependencias duras están
hechas con la `v0.1.2` de OGR-CoreBlock fijada (sección «Dependencias» de la spec); la spec se reevaluó ese día.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un paquete `core/views/` sin Qt** con el catálogo de columnas, los filtros, la sección `views`, la geometría para dibujar, la sección 2D y lo que va en la estereográfica. La ventana solo convierte esos datos en piezas de Qt, VTK y OGR-CoreBlock. | Construir todo en la ventana: la API (y el MCP de la 017) no podría dar la tabla, el filtro ni la geometría, y nada se probaría sin Qt. | RF-5, RF-10, RF-13, RF-19–RF-21, RF-31 |
| **Catálogo de columnas declarado una vez** (`Column`: clave, texto inglés, magnitud, de qué rotura, si es por defecto, cómo se lee del resultado y del proyecto), en el orden del cálculo por lotes de la referencia. La tabla, el detalle, el filtro, la exportación y sus unidades salen de él. | Una lista por pieza: se separarían (una columna en la tabla y no en el filtro). | RF-10, RF-13, RF-16, RF-17 |
| **Lo que el resultado no guarda se lee del proyecto** (altura y ángulo del talud, peso específico) y **la geometría del bloque se reconstruye** con las funciones de las specs 004–006 (`tetrahedral`, `basal_wedge`, `planar_blocks`, las esquinas del vuelco) y `block` de OGR-CoreBlock 004. | Guardar vértices en el resultado: el fichero crece con miles de cuñas y los ficheros viejos no los tendrían (decisión 12). | RF-6, RF-10, RF-11 |
| **Filtro como árbol** (`Group(mode, items)` de `Condition(field, operator, value)`), evaluado sobre las filas del catálogo; el filtro rápido es un filtro de tres intervalos; un filtro aplicado (con nombre o el rápido) a la vez; `.ogrsbfilter` es JSON con sobre de formato. | Solo condiciones planas con «and»: la ayuda de la referencia anida grupos «and»/«or». Un formato propio de filtro fuera de JSON: el proyecto ya es JSON. | RF-13–RF-15 |
| **Sección `views` del proyecto, formato 10**, con `fingerprint_data` vacío: no entra en la huella del modelo, sí en la del documento (se guarda y se deshace). Las operaciones de la API hacen un paso con nombre. | Preferencias del usuario: la propietaria eligió el proyecto (decisión 4). | RF-23, RF-30 |
| **Decimales con `Decimals` de OGR-CoreBlock 012**: el núcleo guarda las claves y números (no importa las unidades); la API los convierte en `Decimals` y escribe con `UnitSystem.format`. Un test comprueba que las claves y los valores por defecto del núcleo son los de `Decimals`. | Decimales propios: duplicaría C-012 (regla «No reescribas…»). | RF-23 |
| **Escritor de `.xlsx` propio** en `api/export.py` (zip con `[Content_Types].xml`, `workbook.xml`, una hoja, cadenas en línea), y CSV con `csv` de la biblioteca estándar. | openpyxl: dependencia nueva; la propietaria eligió el escritor propio (decisión 2). | RF-16, RF-25 |
| **Zona central con un `QMdiArea`** en modo pestañas: «Todos los análisis», una pestaña por análisis activo y las cerrables (estereográfica). Mosaico vertical u horizontal y cascada pasan a subventanas; «Restablecer» vuelve a pestañas; la disposición (modo, pestañas abiertas, geometría y la activa) va a las preferencias. Debajo, en un divisor vertical, la tabla con sus filtros rápidos y la leyenda. | `QTabWidget`: no hace mosaico ni cascada. Paneles acoplables: la referencia usa pestañas (decisión 1). | RF-1, RF-9, RF-18 |
| **Las vistas 3D se construyen después de mostrar la ventana** (`QTimer.singleShot(0)` al primer `showEvent`); hasta entonces cada vista es un rótulo «Preparing the 3D view…». | Construirlas en `__init__`: VTK añade ~1 s al arranque, que ya está en el límite de 3 s (decisión 9). | NFR, RF-2 |
| **Una vista por análisis y por sitio**: «Todos los análisis» y la pestaña de cada análisis tienen su `View3DWidget`, con los mismos datos (`View3DData`) del bloque visto; elegir fila redibuja las dos. | Compartir un widget entre pestañas: Qt no deja un widget en dos sitios. | RF-2–RF-4, RF-11 |
| **Sección 2D con `QPainter`** propio (`SectionView`): el perfil, el bloque, las cotas (colocadas evitando solapes: cada rótulo se desplaza a lo largo de su línea de cota hasta no tocar los anteriores), las flechas a escala, la línea de empuje, el agua; marco de la 007 (x detrás del origen, z desde su cota). | `xy_chart` o matplotlib: no hace clics para dibujar la superficie ni rótulos que se apartan; importar matplotlib cuesta en arranque. | RF-4, RF-5, RF-26, RF-27 |
| **Estado de la vista por ventana** (`ViewState`: análisis activo, bloque visto de cada uno, pestañas abiertas) que se copia al reconstruir la ventana por un cambio de idioma. | Guardarlo en el documento: no es del modelo ni del fichero. | RF-3, RF-11 |
| **Tabla virtual** (`QAbstractTableModel` sobre las filas de la API, ordenación propia con ∞ al final en los dos sentidos). | `QTableWidget`: 10 000 filas de ítems tardan segundos. | RF-10, RF-12, NFR |
| **Bloque visto tras calcular: el crítico de los que pasan el filtro**; si la fila elegida sigue existiendo (mismo identificador y mismas juntas) se mantiene. | Volver siempre al crítico: perder la fila elegida en cada cambio molesta. | RF-11, RF-12, RF-14 |
| **Arrastre del bloque con la vista de OGR-CoreBlock 015** (`Block3D.draggable`, `direction`): la dirección de deslizamiento del resultado (cuña y plana); en el vuelco, los bloques que deslizan, por su base hacia abajo; los que vuelcan, hacia fuera del talud en horizontal; los estables, ninguna. «Devolver todos» llama a todas las vistas. | Escribir otro arrastre: ya está en el núcleo. | RF-7 |
| **Contornos por cara** (`ScalarField3D(at="face")`): en cada junta y en la grieta, la media de la presión freática en sus vértices; en las caras libres, la del agua encharcada (`water_pressure` de la 007); con `ContourSettings` de OGR-GUI guardados como diccionario en las opciones. | Por vértice: un vértice compartido por una junta y una cara libre tendría un solo valor, el de una de las dos. | RF-28, RF-29 |
| **Estereográfica** con `StereonetData`: planos del talud, de la cara superior y de la grieta, una entrada por orientación y rotura que la usa («Joint 1 - Wedge»), con su familia y `failed` si algún bloque suyo que pasa el filtro tiene FS < 1; intersecciones de las cuñas; el bloque visto resaltado; límites laterales como `StereoLine(trace="radius")` y conos con `StereoCone.friction`. | Dibujar la red aquí: es de OGR-CoreBlock 014. | RF-19–RF-21 |
| **Barra de estado**: los sitios de FS de las specs 004–006 ganan un icono pintado (un tetraedro, un plano, un bloque); nuevos sitios «Viendo», «Filtro aplicado» y el dato bajo el cursor; el modo de datos con `DataTipMode` de OGR-GUI en un desplegable de la barra y en el menú «Ver». | Iconos de fichero: no hay recursos de imagen en el paquete. | RF-22 |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}` (el núcleo no importa Qt):

- `ogr_suprablock/core/views/__init__.py`
- `ogr_suprablock/core/views/columns.py` — `Column`, `COLUMNS` por rotura (cuña 44, plana 28, vuelco 14 y las 16 del
  detalle de bloques de vuelco), `rows(analysis, data)`, `value(column, row, context)`, `default_columns`. RF-10,
  RF-17, RF-25.
- `ogr_suprablock/core/views/filters.py` — `Condition`, `Group`, `NamedFilter`, `QuickFilter`, `matches`,
  `passing`, `counts`, lectura y escritura (también del `.ogrsbfilter`). RF-13–RF-15.
- `ogr_suprablock/core/views/model.py` — `DisplayOptions` (decimales, colores, 3D, 2D, resultados, contornos,
  estereográfica, datos al pasar) y `Views` (columnas, filtros, aplicado, rápido, opciones), sus valores por defecto y
  su comprobación. RF-23, RF-30.
- `ogr_suprablock/core/views/section.py` — la sección `views` (lectura, escritura, huella vacía), registrada tras
  `support`; `fileformat.py`: formato 10 y la conversión 9 → 10. RF-30.
- `ogr_suprablock/core/views/geometry.py` — el poliedro del bloque visto (cuña, plana) y los del vuelco extruidos; el
  talud como poliedro de contexto; la superficie freática extruida; los centros de gravedad. RF-6, RF-27.
- `ogr_suprablock/core/views/section2d.py` — el perfil del talud, el polígono proyectado del bloque, las cotas, las
  fuerzas en la sección, la línea de empuje y la superficie freática, en el marco de la 007. RF-4, RF-5, RF-27.
- `ogr_suprablock/core/views/stereo.py` — los planos, intersecciones, límites y conos de la estereográfica como datos
  simples. RF-19–RF-21.
- `ogr_suprablock/core/messages.py` — mensajes `views.*` (filtro sin campo, fichero de filtro malo…).
- `ogr_suprablock/api/export.py` — CSV y `.xlsx`. RF-16, RF-25.
- `ogr_suprablock/api/ops/results.py` — `results_table`, `results_export`, `result_details`, `toppling_blocks`,
  `toppling_blocks_export`, `block_view` (geometría 3D y sección 2D en unidades internas), `views_get`,
  `table_columns_set`, `result_filters_set`, `result_filter_apply`, `quick_filter_apply`, `result_filter_export`,
  `result_filter_import`, `display_options_set`. RF-31.
- `ogr_suprablock/gui/views/` — `scene.py` (de los datos de la API a `View3DData`), `pane.py` (vista 3D con título, pie,
  marco y mensaje), `section_view.py`, `analysis_tab.py`, `all_analyses.py`, `workspace.py` (el `QMdiArea`),
  `table.py` (modelo, vista, filtros rápidos, menú contextual, detalle de bloques de vuelco), `filters_dialog.py`,
  `columns_dialog.py`, `details.py`, `legend.py`, `stereonet_tab.py`, `display_dialog.py`, `icons.py`.
- `ogr_suprablock/gui/main_window.py` — zona central, sincronía de la selección, barra de estado, el flujo de la
  superficie freática, el estado al reconstruir; `gui/actions.py` (órdenes del menú «Resultados», «Ver» y «Ventana»);
  `gui/inventory.py`; `gui/app.py` (valores por defecto de las opciones, disposición, estado al reconstruir).
- `ogr_suprablock/i18n/es_views.py` — textos nuevos.

## Modelo de datos

Formato 10: sección `views` tras `support`.

```json
"views": {
  "columns": {"wedge": ["id", "fs", "volume", "weight", "driving_force", "resisting_force", "required_pressure",
                        "joint_1", "joint_2"], "planar": […], "toppling": ["id", "fs", "joint"]},
  "filters": [{"name": "FS < 1", "root": {"mode": "and", "items": [{"field": "fs", "operator": "<", "value": 1.0}]}}],
  "applied": "FS < 1",
  "quick": null,
  "display": {"decimals": {"length": 2, …, "safety_factor": 3, "chart": 4},
              "colours": {"slope": "#ffebcd", "block": "#ff8c00", …},
              "view3d": {"slope_opacity": 0.3, "edges": true, "ponded_water": true, "phreatic_surface": true,
                         "water_contours": false, "toppling_slope": false},
              "view2d": {"water_forces": true, "seismic_force": true, "external_forces": true,
                         "driving_normal": true, "force_scale": 1.0, "dimensions": true, "fill_water": true,
                         "thrust_line": true, "thrust_width": 3},
              "results": {"diagram_transparency": 50, "probability_percent": false},
              "contours": {}, "stereonet": {"kinematic_limits": false}, "data_tips": "max"}
}
```

- `quick`: `null` o `{"fs": [min|null, max|null], "volume": […], "weight": […]}`; con `quick` no nulo el filtro aplicado
  es el rápido y `applied` vale `""`.
- `contours`: lo que da `ContourSettings.to_dict` de OGR-GUI (vacío: los automáticos de 8 intervalos);
  `stereonet`: además, lo que da `StereonetOptions.to_dict` de OGR-CoreBlock 014 cuando el usuario lo cambia.
- Huella del modelo: `{}` (nada de `views` deja un resultado desfasado). Huella del documento: todo.
- Conversión 9 → 10: la sección por defecto; `tests/data/format_v10.ogrsb`; los ficheros 1–9 abren convertidos.
- Valores por defecto del usuario: «Por defecto…» guarda `{"views": {"display": …}}` en una clave propia de las
  preferencias, que `project_new` mezcla con las de los ajustes; «Restaurar» la olvida.
- Disposición (RF-9): una clave de las preferencias con el modo, las pestañas, la activa y la geometría de cada
  subventana.

## Validación numérica

No hay fórmulas nuevas: los números son los de las specs 004–006. Se comprueba:

| Caso | Fuente | Qué se compara |
|---|---|---|
| Tutorial 1, tabla por la API | Cálculo por lotes del tutorial 7 (`Tutorial 1 - Quick Start (final) - Results.txt`) | Las tres cuñas por juntas (FS, volumen, peso, D, R, presión) y el bloque plano a 1e-9 relativo; los textos de la tabla con 3 y 2 decimales |
| Tutorial 3, tabla y CSV | Ídem, tutorial 3 | Las tres cuñas y el bloque plano a 1e-9 en el CSV exportado; el `.xlsx` releído da lo mismo |
| Geometría reconstruida | Specs 004 y 005 | El volumen del poliedro reconstruido (teorema de la divergencia) es el del resultado a 1e-9 |
| Sección 2D de la cuña | Figura de la sección del tutorial 1 (decisión 5) | El borde inferior de la cuña 3–4 a 46,4° (buzamiento aparente de su línea de intersección sobre 045°), ±0,05° |
| Contornos | Captura 182 (tutorial 3) | La presión en el pie 147,15 kPa y el rango automático con 8 intervalos |
| Columnas no comparables | Decisión 7 | El ángulo del talud de la plana y del vuelco (0 en la referencia) y el signo de la línea de intersección, documentados en el test |

## Estrategia de tests

- Núcleo/API (sin Qt): `test_views_columns.py`, `test_views_filters.py`, `test_views_model.py` (sección, formato 10,
  huella), `test_views_geometry.py` (volúmenes, sección 2D, estereográfica), `test_views_api.py` (tabla, exportación,
  detalle, filtros por la API y su deshacer, tutoriales 1 y 3), `test_views_export.py`.
- Ventana (offscreen, VTK sin pintar con `set_rendering_allowed(False)` salvo en las capturas):
  `test_views_window.py` (pestañas, clic y doble clic, fila → vistas y barra de estado, crítica marcada, filtros rápidos,
  todo filtrado, exportar con la pregunta contestada, columnas, detalle, leyenda, estereográfica, disposición, copiar),
  `test_views_section.py` (cotas sin solape, superficie freática con clics e Intro y Escape), `test_views_display.py`
  (cada opción mueve algo: regla 7; por defecto del usuario).
- Rendimiento: `test_views_timing.py` (`TIMED`): cambiar de fila < 200 ms; filtrar 10 000 filas sintéticas < 500 ms.
- Idioma y tema: cada pieza nueva en español y en inglés, claro y oscuro, a 1366×768 (como las specs anteriores, con
  `ogr_ui.testing.texts`); `test_i18n` con `es_views`; la regla 9 sobre los ficheros nuevos.

## Cómo se conecta lo que falta (blandas)

- Spec 012: `results_table` recibirá las filas muestreadas (el catálogo no cambia), el título de la vista la
  probabilidad (`pane.title`) y «Ver el de FS medio» una acción más del menú «Resultados» junto a la de FS mínimo.
- Specs 014 y 016: piden a `results_table(filtered=True)` las filas filtradas y el nombre del filtro.
- Spec 018: añade las columnas de flexión y corte al catálogo del vuelco.

## Riesgos

- El arranque ya mide 3,11 s en la corrida de hoy (antes de esta spec, con la máquina cargada): las vistas se construyen
  después de mostrar la ventana, pero si el test de arranque sigue por encima de 3 s se dice como anomalía (regla 6), sin
  relajarlo.
- El test de tiempos del vuelco de la spec 006 falla desde antes (anomalía apuntada en la 009).
- VTK fuera de pantalla en los tests: las pruebas de la ventana no pintan (más rápidas y sin depender del OpenGL de la
  máquina); las capturas de la validación sí.
- Alcance grande: cada tarea deja la suite en verde; lo que no se pueda probar sin pantalla se dice en la validación.
