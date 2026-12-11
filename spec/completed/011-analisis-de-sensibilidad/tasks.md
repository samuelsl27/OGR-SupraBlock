# Tareas 011 — Análisis de sensibilidad

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la suite en verde.
La propietaria pidió hacerlas todas en una vez (2026-12-11).

Suite con la `v0.1.2` de OGR-CoreBlock instalada desde su etiqueta:
`$env:QT_QPA_PLATFORM='offscreen'; .venv\Scripts\python tests\_runner.py`.

## Núcleo (sin Qt)

- [x] **T1** Solo la combinación del bloque — RF-2, RF-7
  - Hace: el campo `only` de `WedgeOptions`, `PlanarOptions` y `TopplingOptions`, que filtra las combinaciones tras `combinations()` (y entra en la clave de la caché de formas de la cuña).
  - Tests primero (`test_sensitivity_sweep.py`): cada cuña, bloque plano y junta de vuelco del tutorial 1 sale igual con su `only` que sin él (1e-12); con `only` solo se calcula ese bloque.
  - Hecho cuando: esos tests y la suite están en verde.

- [x] **T2** Catálogo de variables — RF-2, RF-4, RF-5, RF-16
  - Hace: `core/sensitivity/variables.py`: `Block`, `block_of`, `Variable`, `variables(project, block)` para las tres roturas según el modelo; nombres `sensitivity.*` en `core/messages.py`; `PARAMETER_NAMES`.
  - Tests primero (`test_sensitivity_variables.py`): las listas del proyecto por defecto; longitud y berma solo si no son automáticas; grieta solo si existe; el agua por método; el sismo según su forma; la junta basal; el vuelco con espaciado, base, punto de aplicación y la propiedad de la base; valores actuales y rangos; nombres en inglés con el número y la orientación de la junta.
  - Hecho cuando: esa parte de `test_sensitivity_variables` está en verde.

- [x] **T3** Aplicar un valor y proponer un rango — RF-6, RF-7
  - Hace: `apply(project, block, key, value)` (la copia de la propiedad para una junta, la familia del vuelco, la base) y `propose(variable)`.
  - Tests primero: cada clave cambia su dato y nada más; una variable de junta no toca otra junta con la misma propiedad; el espaciado y la base del vuelco son los de la familia de la junta; la propuesta de RF-6 en ángulos, magnitudes, valor 0 y recortada al rango.
  - Hecho cuando: `test_sensitivity_variables` está en verde.

- [x] **T4** El barrido — RF-7, RF-9–RF-11, RF-13
  - Hace: `core/sensitivity/sweep.py`: `values`, `evaluate` (opciones como `compute()`, sostenimiento resuelto una vez, `only`), `sweep` con progreso y cancelar, estados, cortes y cuentas.
  - Tests primero: intervalos + 1 puntos y «desde» > «hasta»; identidad con `compute()` del modelo con ese valor (1e-9) en una variable de geometría, de resistencia, de agua y de sismo y en las tres roturas; un punto sin bloque (una junta fuera de los límites laterales) y uno fuera de rango quedan sin valor; uno estable cuenta como `stable`; los cortes con el FS de diseño interpolados; el modelo no cambia; cancelar para.
  - Hecho cuando: `test_sensitivity_sweep` está en verde.

- [x] **T5** Sección `sensitivity`, formato 11 — RF-15
  - Hace: `core/sensitivity/section.py` (registro tras `views`, huella vacía), formato 11 y la conversión 10 → 11, `tests/data/format_v11.ogrsb`; adaptar los tests que fijaban el formato 10.
  - Tests primero (`test_sensitivity_model.py`): valor por defecto; ida y vuelta; un valor malo por su ruta (intervalos, «desde» = «hasta»); la huella del modelo no cambia; los ficheros 1–10 abren convertidos.
  - Hecho cuando: `test_sensitivity_model`, `test_project_file` y la suite están en verde.

- [x] **T6** Validación contra las referencias — NFR
  - Hace: `test_sensitivity_validation.py`.
  - Tests: Miller (altura de 3 a 30 m, ±0,001); Priest (cohesión y fricción, ±0,02); tutorial 5 (cuña 3–4 con la cohesión de la junta 4, 1e-9 y recta; vuelco con la cara y la base, 1e-6, y el cruce al 60 %).
  - Hecho cuando: `test_sensitivity_validation` está en verde.

## API

- [x] **T7** Operaciones — RF-13, RF-15, RF-16
  - Hace: `api/ops/sensitivity.py`: `sensitivity_variables`, `sensitivity_run` (el paso «Sensitivity analysis» al terminar), `sensitivity_table`, `sensitivity_export`; registro en `api/ops/__init__.py`.
  - Tests primero (`test_sensitivity_api.py`): las variables del bloque crítico y de un identificador, con las filas guardadas; el barrido; el paso y su deshacer; los resultados siguen siendo del modelo; cancelado no guarda nada; sin resultado o con un bloque que no existe, el error por su ruta; la tabla con unidades y decimales; CSV y `.xlsx` releídos.
  - Hecho cuando: `test_sensitivity_api` está en verde.

## Ventana

- [x] **T8** La gráfica — RF-8–RF-11
  - Hace: `gui/sensitivity/chart.py`: `SensitivityChart` (curvas con marcadores, huecos, línea de diseño, marcas fuera de escala, cortes, leyenda, eje en unidad o en %, colores del tema, dato del punto más cercano) y `SensitivityTab` (barra de órdenes).
  - Tests primero (`test_sensitivity_window.py`): una curva con su unidad y varias en %; los tramos cortados; las marcas de fuera de escala y su leyenda; la línea de diseño y los cortes en la leyenda; el texto del punto más cercano; el tema oscuro cambia los colores.
  - Hecho cuando: esa parte de `test_sensitivity_window` está en verde.

- [x] **T9** El diálogo — RF-3, RF-6
  - Hace: `gui/sensitivity/dialog.py`: `SensitivityEditor` (rotura, intervalos, filas con variable, desde, hasta y valor actual, añadir y borrar, propuesta al elegir una variable, filas guardadas).
  - Tests primero: la rotura y sus variables; la propuesta en la unidad del usuario; «desde» = «hasta» deja Aceptar gris con su motivo; intervalos de 1 a 1000; las filas guardadas y las que ya no existen.
  - Hecho cuando: esa parte de `test_sensitivity_window` está en verde.

- [x] **T10** Órdenes y pestaña en la ventana — RF-1, RF-8, RF-12, RF-14
  - Hace: las acciones en `gui/actions.py` e `inventory.py`; `do_sensitivity` con `run_task`; abrir y sustituir la pestaña; las órdenes de la gráfica (cambiar datos, copiar datos e imagen, exportar, encuadrar, cerrar) con sus motivos; «Copiar al portapapeles» de la gráfica; el título desfasado; el estado al cambiar de idioma.
  - Tests primero: la orden gris sin resultados o sin bloque, con su motivo, y en el buscador; el barrido abre «Sensibilidad (cuña)»; cada orden de la gráfica; exportar con la pregunta contestada; la gráfica desfasada; el cambio de idioma la conserva; el inventario y los menús cubren las órdenes nuevas.
  - Hecho cuando: `test_sensitivity_window`, `test_inventory`, `test_actions` y `test_views_window` están en verde.

- [x] **T11** Textos en español y rendimiento — RF-1–RF-16, NFR
  - Hace: `i18n/es_sensitivity.py`; `test_i18n` con los nombres de parámetro y los pasos; `test_sensitivity_timing.py` (`TIMED`).
  - Hecho cuando: `test_i18n`, la regla 9 y `test_sensitivity_timing` están en verde.

- [x] **T12** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde, la lista UX de la spec está marcada con capturas en los dos idiomas y los dos temas, y la suite entera pasa.

## Validación (2026-12-11)

Paso 0: las dependencias duras (S-004 a S-010) siguen hechas con la `v0.1.2` de OGR-CoreBlock fijada e instalada
desde su etiqueta; ninguna es de OGR-CoreBlock.

Suite entera (`tests/_runner.py`, sin `--dev-core`, CPU al 67 %): **695 pasados, 2 fallos, 1 omitido** (el de la
versión fijada). Los dos fallos son tests de tiempos de otras specs que ya fallaban en la corrida de base de hoy, antes
de esta spec (anomalías, regla 6; plan, «Riesgos»):

- `test_toppling_timing::test_10_orientations_of_40_cohesive_blocks_take_less_than_400_ms` (spec 006; ya fallaba en la
  009 y la 010).
- `test_startup::test_the_program_shows_its_window_in_less_than_3_s`: 3,14 s en la corrida de base, 3,07 s y 3,81 s en
  las de esta spec; medido aparte varía de 3,6 a 4,9 s con el árbol de `HEAD` y con el de esta spec según la carga de
  la máquina. Los módulos nuevos que se importan al arrancar (la sección del fichero y las operaciones de la API)
  suman ≈ 20 ms (`python -X importtime`); matplotlib se importa con la primera gráfica. La propuesta de la 010 sigue en
  pie (importar SciPy del vuelco al calcular).

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | `test_sensitivity_window::test_every_order_is_in_a_menu_says_why_when_off_and_the_search_finds_it` (menú, buscador, motivo «Compute first…»); la parte de probabilístico, con la spec 012 (blanda) | verde |
| RF-2 | `test_sensitivity_variables::test_the_block_is_its_joints`; `test_sensitivity_sweep::test_each_wedge_is_the_same_computed_alone` y siguientes (`only`); `test_sensitivity_api::test_the_variables_of_the_critical_block_or_of_an_identifier`; `test_sensitivity_window::test_the_sweep_opens_its_tab_…` (título con el bloque) | verde |
| RF-3 | `test_sensitivity_window::test_the_dialog_offers_the_failures_the_block_and_the_variables_with_their_proposal` (rotura, bloque, intervalos 1–1000, filas, «desde» = «hasta» gris, añadir y borrar) | verde |
| RF-4 | `test_sensitivity_variables::test_the_wedge_of_the_default_project_has_the_variables_of_rf_4`, `test_automatic_length_and_bench_width_and_the_crack_come_and_go`, `test_the_water_gives_its_variables_by_method`, `test_the_seismic_load_gives_its_coefficients`, `test_the_wedge_with_a_basal_joint_has_its_basal_orientation`, `test_a_barton_bandis_joint_has_its_parameters`, `test_the_a_of_the_power_curve_converts_with_its_power` | verde |
| RF-5 | `test_sensitivity_variables::test_the_toppling_joint_has_its_spacing_its_base_and_the_point_of_application`; la resistencia de la roca intacta, con la spec 018 (blanda) | verde |
| RF-6 | `test_sensitivity_variables::test_the_range_proposed_around_the_value`; `test_sensitivity_window::test_the_dialog_offers_…` (en la unidad del usuario) | verde |
| RF-7 | `test_sensitivity_sweep::test_the_values_are_the_intervals_plus_one_both_ends_exact`, `test_each_point_of_a_wedge_is_the_direct_calculation`, `test_each_point_of_a_planar_block_and_of_a_toppling_joint_is_the_direct_calculation`; `test_sensitivity_variables::test_a_variable_of_a_joint_changes_only_that_joint`, `test_the_spacing_and_the_base_of_toppling_are_those_of_the_set_of_the_joint` | verde |
| RF-8 | `test_sensitivity_window::test_one_curve_is_drawn_against_its_unit_…`, `test_several_curves_are_in_percent_of_their_range_…`, `test_the_sweep_opens_its_tab_…` | verde |
| RF-9 | `test_sensitivity_sweep::test_the_crossings_of_the_design_factor_of_safety`; `test_sensitivity_window::test_one_curve_is_drawn_…` (cruce marcado y en la leyenda, dato del punto más cercano), `test_the_decimals_of_the_charts_move_the_numbers_of_the_chart` | verde |
| RF-10 | `test_sensitivity_sweep::test_a_point_without_block_or_out_of_range_has_no_value`; `test_sensitivity_window::test_a_gap_cuts_the_curve_and_a_stable_point_is_out_of_the_scale` | verde |
| RF-11 | `test_sensitivity_sweep::test_a_block_stable_without_limit_is_out_of_the_scale`; `test_sensitivity_window::test_a_gap_cuts_the_curve_…`; `test_sensitivity_api::test_a_stable_point_and_the_export_to_csv_and_excel` | verde |
| RF-12 | `test_sensitivity_sweep::test_the_sweep_says_its_progress_and_stops_when_cancelled`; `test_sensitivity_api::test_a_cancelled_sweep_keeps_nothing`; `test_sensitivity_window::test_a_cancelled_sweep_opens_no_chart_and_changes_nothing` | verde |
| RF-13 | `test_sensitivity_sweep::test_the_sweep_changes_nothing_and_the_results_stay_current`; `test_sensitivity_api::test_the_sweep_is_kept_as_one_step_and_the_results_stay_current`; `test_sensitivity_window::test_the_sweep_opens_its_tab_and_changes_neither_the_model_nor_its_results` | verde |
| RF-14 | `test_sensitivity_window::test_the_orders_of_the_chart` (cambiar datos, copiar datos e imagen, «Copiar al portapapeles», exportar, encuadrar, cerrar); `test_sensitivity_api::test_the_table_is_in_the_units_of_the_project`, `test_a_stable_point_and_the_export_to_csv_and_excel` | verde |
| RF-15 | `test_sensitivity_model` (5: sección, ida y vuelta, rutas, huella, ficheros 1–10); `test_sensitivity_api::test_the_sweep_is_kept_as_one_step_…` (paso, deshacer, filas que ya no existen); `test_sensitivity_window::test_the_dialog_shows_the_units_of_the_project_and_brings_back_the_last_rows` | verde |
| RF-16 | `test_sensitivity_api` (7); `test_api::test_the_table_has_every_operation_of_spec_001`; `test_inventory` | verde |
| NFR validación | `test_sensitivity_validation` (4): Miller ±0,001; Priest ±0,02 (calculado a < 0,005 de la lectura); tutorial 5, cuña a 1e-9 y recta, vuelco a 1e-6 y el cruce al 60 % | verde |
| NFR rendimiento | `test_sensitivity_timing` (`TIMED`): una variable de 100 intervalos de la cuña del tutorial 1, geometría ≈ 1,9 s y resistencia ≈ 1,5 s, < 2,5 s | verde |
| Casos límite | «desde» > «hasta» (`test_the_values_are_…`, `test_several_curves_…`); rango que alcanza un extremo abierto (`test_a_point_without_block_or_out_of_range_has_no_value`, aviso en el diálogo); intervalos 1–1000 (`test_a_bad_sweep_is_refused_by_its_path`); filas que ya no existen (`test_sensitivity_api`); gráfica desfasada (`test_a_chart_of_a_model_that_has_changed_says_it`); cambio de idioma (`test_the_chart_stays_open_in_the_new_language`) | verde |

Lista UX: marcada en la spec mirando las capturas a 1366×768 en inglés y español, claro y oscuro (la gráfica de una
variable de la cuña, la de dos variables del vuelco y el diálogo, × 4; fuera del repositorio). Regla 9 y cabeceras SPDX
comprobadas por la suite también sobre los ficheros nuevos aún sin versionar.

OK de la propietaria a la demostración (las capturas): 2026-12-11. La spec pasa a `spec/completed/` y el roadmap a
«Hecho».
