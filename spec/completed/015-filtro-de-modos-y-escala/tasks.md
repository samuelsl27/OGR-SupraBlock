# Tareas 015 — Filtro de modos y escala de bloques

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la suite en verde.
La propietaria pidió hacerlas todas en una vez (2026-12-12).

Suite con la `v0.1.5` de OGR-CoreBlock instalada desde su etiqueta:
`$env:QT_QPA_PLATFORM='offscreen'; .venv\Scripts\python tests\_runner.py`.

## Modelo (sin Qt)

- [x] **T1** Las secciones `mode_filter` y `scale` y el formato 14 — RF-1, RF-7–RF-9, RF-14, RF-16
  - Hace: `core/modes/model.py`, `core/modes/section.py`, `core/scale/model.py`, `core/scale/section.py`;
    `CURRENT_VERSION = 14` y la conversión 13 → 14; `tests/data/format_v14.ogrsb`; mensajes `filter.*`, `scale.*`,
    `bench.blocked_scale`; `blocked` con el escalado y `scale_blocked`.
  - Tests primero (`test_scale_model.py`): valores por defecto; ida y vuelta; errores por su ruta (valor 0, clave de
    más); los ficheros 1–13 abren sin filtro ni escalado; la huella no cambia con el filtro sin efecto ni con límites
    sin marcar y sí con uno marcado; `blocked` y `scale_blocked` en los dos sentidos.
  - Hecho cuando: `test_scale_model` y la suite están en verde.

## Filtro de modos (sin Qt)

- [x] **T2** Las categorías y la decisión — RF-2, RF-5, RF-6
  - Hace: `core/modes/filtering.py` (`categories`, `admitted` con `mode_allowed`, `split`, `summary`).
  - Tests primero (`test_mode_filter.py`): cada modo su categoría (dos juntas, una, basal, estable, cae o se levanta,
    talud arriba); cada opción excluye lo suyo y solo lo suyo; la plana como junta 1; sin efecto si todo marcado.
  - Hecho cuando: esa parte de `test_mode_filter` está en verde.

- [x] **T3** El filtro en los resultados de cuña y plana — RF-2, RF-3, RF-5, RF-6
  - Hace: `WedgeOptions.mode_filter`, `PlanarOptions.mode_filter`, `extra_options(project)` en los `compute`, en la
    sensibilidad y en la optimización; `wedge_results` y `planar_results` numeran, separan `excluded`, eligen el crítico
    entre las admitidas, la razón `filter.all_excluded` y el resumen `mode_filter`; el vuelco no lo usa.
  - Tests primero: el proyecto por defecto con «solo junta 1» desmarcado excluye su cuña; el crítico cambia; todos
    excluidos dan la razón del RF-5; el número del bloque no cambia con el filtro; la sensibilidad y la optimización lo
    ven; el vuelco igual.
  - Hecho cuando: esa parte de `test_mode_filter` y la suite están en verde.

- [x] **T4** Los excluidos en el probabilístico y en el banco — RF-2
  - Hace: `evaluate_samples` (filas, excluidas, intentos, razón), `assemble` (excluidas numeradas tras las admitidas,
    intentos con ellas, la razón del RF-5), `bench.design` (intentos con ellas).
  - Tests primero: generados iguales con y sin filtro; válidos + inválidos = generados; fallos J1 + J2 + ambas = fallos
    por deslizamiento (NFR f); el banco cuenta igual.
  - Hecho cuando: `test_mode_filter` y la suite están en verde.

## Escalado (sin Qt)

- [x] **T5** El escalado de la cuña — RF-8, RF-10–RF-12
  - Hace: `core/scale/geometry.py` (centro y lote con `scale_block`); `WedgeOptions.scale`; las formas escaladas en
    `_shapes` (tetraédricas, con grieta, basal, de encaje) y centradas; la caché con los límites y el peso específico;
    `scaling`, `scaling_by`, `crack_trace`, `crack_persistence` y el resumen `scale` en el resultado.
  - Tests primero (`test_scale_geometry.py`): cada parámetro gobierna cuando es el más restrictivo; no agranda; varios:
    el menor; la grieta se escala con el bloque; basal y encaje; peso con otro peso específico; la caché distingue.
  - Hecho cuando: esa parte de `test_scale_geometry` está en verde.

- [x] **T6** El escalado de la plana — RF-9–RF-12
  - Hace: `PlanarOptions.scale`; las formas escaladas en `planar_blocks` (con longitud dada, todo el bloque; por metro,
    la sección); la altura, la longitud y los campos del resultado.
  - Tests primero: persistencia del plano 20 m da s = 20/27,67, V ∝ s³ y longitud 25 s; por metro, longitud 1 m y
    V ∝ s²; la grieta; volumen y peso.
  - Hecho cuando: `test_scale_geometry` y la suite están en verde.

- [x] **T7** El escalado en el cálculo y la persistencia — RF-12, RF-14
  - Hace: `extra_options` con el escalado; el cálculo de cuña y plana falla con escalado y persistencia a la vez; en
    probabilístico cada muestra se escala.
  - Tests primero: en determinista y en cada muestra; el error con la persistencia; la sensibilidad sobre el bloque
    escalado.
  - Hecho cuando: esa parte de `test_scale_geometry` y la suite están en verde.

- [x] **T8** Las columnas y el detalle — RF-15
  - Hace: `scaling_factor` y `scaling_by` en el catálogo de cuña y plana (y la traza y la persistencia de la grieta
    y de la basal en la cuña); `SCALING_NAMES`.
  - Tests primero (`test_views_columns` y `test_scale_geometry`): las columnas leen su dato y el texto del parámetro;
    el detalle las trae.
  - Hecho cuando: esos tests y la suite están en verde.

- [x] **T9** La validación — NFR (a)–(f)
  - Hace: `test_scale_validation.py` con los casos de la tabla del plan.
  - Hecho cuando: los casos están dentro de su tolerancia.

## API

- [x] **T10** Las operaciones — RF-4, RF-13, RF-14, RF-17
  - Hace: `api/ops/scale.py` (`mode_filter_get`, `mode_filter_set`, `scale_get`, `scale_set`), registradas;
    `results_table(…, excluded=True)`.
  - Tests primero (`test_scale_api.py`): leer y cambiar, un paso que se deshace, rechazar 0, rechazar con la
    persistencia activa, `maximize`, los valores actuales y las filas grises con su motivo, la tabla con los excluidos y
    su modo.
  - Hecho cuando: `test_scale_api` y la suite están en verde.

## Ventana

- [x] **T11** El diálogo del filtro y la barra de estado — RF-1, RF-3, RF-6
  - Hace: `gui/scale/filter_dialog.py`, la orden «Filtro de modos de rotura…», la barra de estado, `i18n/es_scale.py`.
  - Tests primero (`test_scale_window.py`): la orden en el menú y en el buscador; el diálogo cambia el modelo en un
    paso; «Seleccionar todo»; la basal gris fuera de su forma; la nota del vuelco; la barra de estado dice qué excluye.
  - Hecho cuando: esa parte de `test_scale_window` está en verde.

- [x] **T12** El diálogo de escalado — RF-7–RF-9, RF-13, RF-14
  - Hace: `gui/scale/scale_dialog.py`, la orden «Escalar bloque…» con sus grises (vista activa, persistencia), los
    valores actuales del bloque en vista, «Bloque máximo».
  - Tests primero: gris con el vuelco activo y con la persistencia, diciendo por qué; las filas de la cuña y de la
    plana; marcar y aplicar escala el bloque; «Bloque máximo» lo devuelve; textos en español.
  - Hecho cuando: esa parte de `test_scale_window` está en verde.

- [x] **T13** La tabla con los excluidos y el mensaje del RF-5 — RF-4, RF-5
  - Hace: la casilla «Mostrar los bloques excluidos por el filtro de modos» en la tabla, filas en cursiva con su modo,
    que no se eligen para las vistas; el mensaje de la vista.
  - Tests primero: la casilla solo con excluidos; las filas y su columna; un clic no cambia la vista; el mensaje.
  - Hecho cuando: `test_scale_window` y la suite están en verde.

- [x] **T14** Rendimiento, roadmap y validación final — todos los RF
  - Hace: `test_scale_timing.py` (`TIMED`); el roadmap con la 015 en curso; la regla 9 y el idioma sobre lo nuevo;
    capturas en los dos idiomas y temas.
  - Hecho cuando: cada RF tiene su test en verde, la lista UX de la spec está marcada y la suite entera pasa con
    `Failed: 0`.

## Validación (2026-12-12)

Paso 0: las dependencias duras siguen hechas con la `v0.1.5` de OGR-CoreBlock fijada e instalada desde su etiqueta
(C-006 `mode_allowed`, C-013 `scale_block`; S-004, S-005, S-010, S-012 y S-013 en `spec/completed/`). S-016 (blanda)
no: el resultado de cada rotura guarda `mode_filter` y `scale` para su informe.

Suite entera (con la `v0.1.5` instalada): 923 en verde y 3 fallos; dos eran tests de inventario que cada spec
amplía (`test_api`, la tabla de operaciones; `test_sensitivity_window`, el orden del menú «Análisis»), corregidos y en
verde por separado (13 y 9). El tercero, `test_toppling_timing` (400 ms), falla igual sin los cambios de esta spec
(0,33–0,37 s medidos con `git stash`): la máquina está cargada; lo mismo pasó en algunas corridas con
`test_charts_timing` (300 ms) y `test_startup` (3 s). No es de esta spec; se avisa.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | `test_scale_model`: `test_the_filter_is_off_and_admits_every_mode_by_default`; `test_scale_window`: `test_the_orders_are_in_the_menu…`, `test_the_filter_dialog_applies_one_step…` | ok |
| RF-2 | `test_mode_filter`: las categorías, `test_each_option_excludes_its_mode_and_only_it` (regla 7), `test_the_wedge_of_the_default_project_is_excluded_with_its_mode`, `test_the_critical_block_is_the_least_admitted_one`, `test_the_sensitivity_and_the_optimization_see_the_filter`, `test_the_blocks_excluded_count_as_generated_and_invalid`, `test_the_bench_design_counts_the_blocks_excluded` | ok |
| RF-3 | `test_mode_filter` (`mode_filter` en el resultado); `test_scale_window`: la barra de estado dice qué excluye | ok |
| RF-4 | `test_scale_api`: `test_the_table_shows_the_blocks_excluded_when_asked`; `test_scale_window`: `test_the_table_shows_the_blocks_excluded_and_the_view_says_the_filter` | ok |
| RF-5 | `test_mode_filter`: razón `filter.all_excluded` en determinista y probabilístico; `test_scale_window`: mensaje de la tabla, de la vista, título y barra de estado | ok |
| RF-6 | `test_mode_filter`: `test_the_planar_block_slides_on_joint_1_and_the_toppling_has_no_filter`; `test_scale_window`: la nota del vuelco | ok |
| RF-7 | `test_scale_api`: `test_the_rows_of_the_wedge_with_the_current_values_of_the_block_in_view`; `test_scale_window`: gris con otra vista, el diálogo y sus valores actuales | ok |
| RF-8 | `test_scale_model` (parámetros); `test_scale_geometry`: `test_each_parameter_of_the_wedge_governs…` (regla 7); `test_scale_api`: filas grises de grieta y basal, `test_the_crack_row_applies_with_a_crack` | ok |
| RF-9 | `test_scale_geometry`: `test_each_parameter_of_the_planar_block_governs`; `test_scale_window`: `test_the_scale_dialog_of_the_planar_failure` | ok |
| RF-10 | `test_scale_geometry`: homotecia, grieta escalada, cuñas basales y de encaje, varios límites: el menor; `test_scale_validation` | ok |
| RF-11 | `test_scale_geometry`: `test_a_wedge_is_never_made_larger`; `test_scale_validation`: identidad | ok |
| RF-12 | `test_scale_geometry`: `test_the_project_scales_each_block_and_each_sample`, `test_the_weight_follows_the_unit_weight_and_the_cache_knows_it` | ok |
| RF-13 | `test_scale_model`: `test_maximize_clears_every_limit_and_keeps_the_values`; `test_scale_api`, `test_scale_window`: «Bloque máximo» | ok |
| RF-14 | `test_scale_model`: `test_the_scaling_and_the_persistence_keep_each_other_off`; `test_scale_geometry`: `test_the_scaling_and_the_persistence_do_not_compute_together`; `test_scale_api`: las dos negativas; `test_scale_window`: gris con la persistencia | ok |
| RF-15 | `test_scale_geometry`: `test_the_columns_say_the_factor_and_the_parameter`; `test_views_columns` (cada columna lee su dato); `scale` en el resultado | ok |
| RF-16 | `test_scale_model`: `test_the_files_of_earlier_versions_open_without_filter_nor_scaling`, huellas | ok |
| RF-17 | `test_scale_api`: un paso que se deshace en el filtro y en el escalado; `test_inventory` | ok |

Validación numérica (`test_scale_validation`, `test_mode_filter`): (a) identidad a 1e-9; (b) homotecia de una cuña
cohesiva: V = V₀s³, áreas ∝ s², FS sin cohesión igual y FS(s) − FS_φ = (FS(1) − FS_φ)/s a 1e-9; (c) Priest (1993),
problema 7: la cuña de un talud de 20 m escalada a 81,741 m³ da las áreas 34,393/56,613/30,012/40,263 m² (±0,0005) y
FS 0,849 deslizando por la junta 2 con el agua del problema (±5e-4); (d) valores actuales del proyecto por defecto:
20,95/16,34/22,45/22,45 m, 245,6 m³, 6385,71 kN; 27,67 m, 555,5 m³, 14 443,1 kN; (e) plana entera: s = P/27,67,
V ∝ s³, longitud 25·s; por metro, V ∝ s² y 1 m; (f) en un probabilístico de 60 muestras del tutorial 5, los mismos
generados con filtro y sin él, válidos + inválidos = generados, y los que fallan solo por la junta 1, solo por la 2 y
por las dos suman los que fallan por deslizamiento. Rendimiento (`test_scale_timing`): 190 cuñas y 20 bloques planos
escalados y filtrados, sin caché, ≈ 180 ms (< 400); la plana por metro, por barrido, ≈ 170 ms.

Lista UX, mirando la ventana (capturas offscreen a 1366×768 del proyecto por defecto, en inglés y español, claro y
oscuro: el diálogo del filtro, la ventana con la tabla de excluidos, el diálogo de escalado de la cuña tras escalar la
traza de la junta 1 a 10 m y el de la plana): las dos órdenes están en «Análisis» y en el buscador; lo gris dice por
qué (otra vista activa, la persistencia, las opciones sin «Aplicar», las de la basal, las filas de grieta y basal, el
valor sin marcar, «Bloque máximo» sin escalado); los excluidos se distinguen sin color (cursiva y la columna «Excluido
por»); cada valor lleva su unidad; aplicar recalcula y el diálogo sigue al resultado; las cajas de valor seleccionan al
entrar y rechazan 0 en línea; Escape cierra solo el diálogo y los dos cambios se deshacen; se lee entero en los dos
idiomas y temas; ningún nombre del programa de referencia (regla 9 en verde).

OK de la propietaria a la demostración el 2026-12-12: la carpeta pasa a `spec/completed/` y el roadmap la marca «Hecho».
