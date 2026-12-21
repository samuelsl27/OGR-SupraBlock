# Tareas 012 — Análisis probabilístico

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la suite en verde.
La propietaria pidió hacerlas todas en una vez (2026-12-11).

Suite con la `v0.1.2` de OGR-CoreBlock instalada desde su etiqueta:
`$env:QT_QPA_PLATFORM='offscreen'; .venv\Scripts\python tests\_runner.py`.

## Modelo (sin Qt)

- [x] **T1** La distribución — RF-2, RF-22
  - Hace: `core/probabilistic/distribution.py`: `Distribution`, `KINDS`, lectura y escritura con ruta, `problem(mean)` con `check_distribution` del núcleo; mensajes `probabilistic.*`.
  - Tests primero (`test_probabilistic_model.py`): ida y vuelta; tipo desconocido, número no finito, desviación o relativo negativo por su ruta; `problem` de una lognormal con media 0 y de una normal válida.
  - Hecho cuando: esos tests están en verde.

- [x] **T2** Ajustes de estadística — RF-1, RF-9
  - Hace: `Settings` con `probabilistic`, `sampling`, `samples`, `constant_seed`, `seed`; lectura, escritura y comprobación; fuera de la huella de `settings`.
  - Tests primero: valores por defecto (determinista, hipercubo latino, 1000, constante 10116); valores malos por su ruta (muestras 0 o > 1 000 000, semilla negativa, método desconocido); la huella no cambia al cambiarlos en determinista.
  - Hecho cuando: esa parte de `test_probabilistic_model` está en verde.

- [x] **T3** Distribuciones de talud, agua y cargas — RF-2, RF-22
  - Hace: `distributions` en `Slope`, `Water`, `Loads` (claves admitidas) y `distribution` en `PointLoad`; lectura, escritura, `merged`; fuera de la huella de su sección.
  - Tests primero: ida y vuelta de cada sección; clave desconocida por su ruta; la huella de cada sección no cambia con una distribución; `slope_geometry` sigue en caché (el talud es hashable).
  - Hecho cuando: esa parte de `test_probabilistic_model` está en verde.

- [x] **T4** Estadística de juntas — RF-3, RF-4, RF-20, RF-22
  - Hace: `JointProperty.distributions`, `correlate`, `correlation`; `Orientation.dip_stats`, `dip_direction_stats`, `fisher`; `Family.statistics`, `fisher_option` (también la basal); lectura, escritura y comprobaciones (correlación en [−1, 1], método y opción conocidos, `fisher` ≥ 0); fuera de la huella.
  - Tests primero: ida y vuelta; errores por su ruta; la huella de `joints` no cambia; la tabla de `read_families`/`read_properties` las conserva.
  - Hecho cuando: esa parte de `test_probabilistic_model` está en verde.

- [x] **T5** Opción de presentación y formato 12 — RF-15, RF-22
  - Hace: `display["results"]["probability_percent"]`; `CURRENT_VERSION = 12` y la conversión 11 → 12; `tests/data/format_v12.ogrsb`; los tests que fijaban el formato 11 pasan al 12.
  - Tests primero: los ficheros 1–11 abren convertidos, deterministas y sin distribuciones; el 12 se lee y se escribe igual; un resultado determinista guardado en formato 11 sigue actual al abrirlo.
  - Hecho cuando: `test_probabilistic_model`, `test_project_file` y la suite están en verde.

## Muestreo y cálculo (sin Qt)

- [x] **T6** El catálogo de variables — RF-2, RF-3, RF-4, RF-6
  - Hace: `core/probabilistic/variables.py`: `Variable`, `random_variables(project)` con las variables del núcleo, las correlaciones, los nombres y las magnitudes; solo las que se usan y varían.
  - Tests primero (`test_probabilistic_variables.py`): cada clave del talud, agua, cargas y propiedad sale cuando se usa y no cuando no (grieta, longitud automática, método de agua, familia excluida, relativos 0); Fisher con desviación y con K (K = (81/θ)²), buzamiento y dirección por separado; la correlación de Mohr-Coulomb solo con cohesión y fricción con distribución y la casilla marcada.
  - Hecho cuando: esa parte de `test_probabilistic_variables` está en verde.

- [x] **T7** Muestras y modelo de una muestra — RF-7, RF-9
  - Hace: `draw(project, seed)` con `Sampling` del núcleo; `sample_project(project, names, values)` (sin optimización del sostenimiento); `fingerprint_data(project)` y la entrada `probabilistic` de `model_fingerprint`.
  - Tests primero: misma semilla, mismos números; otra semilla, otros; añadir una variable no cambia las demás; cada valor llega a su dato (talud, agua, carga puntual, propiedad, orientación por número); la huella cambia con una distribución en probabilístico y no en determinista.
  - Hecho cuando: `test_probabilistic_variables` está en verde.

- [x] **T8** El cálculo de las muestras — RF-7, RF-10–RF-12, RF-16
  - Hace: `core/probabilistic/run.py`: `run(project, analysis, cancelled, progress)` en serie (filas con `id`, `sample`, `sampled`, `context`; generados; bloque medio; crítico y mínimo; razón cuando ninguna muestra forma bloque; la fila del vuelco sin `blocks`); `full_row`.
  - Tests primero (`test_probabilistic_run.py`): con desviaciones nulas cada fila es la determinista (1e-12) y la PF 0 o 1; los generados son muestras × combinaciones; el bloque medio es el determinista; ninguna muestra forma bloque; `full_row` del vuelco da su lista de bloques; cancelar lanza `CalculationCancelled`.
  - Hecho cuando: esa parte de `test_probabilistic_run` está en verde.

- [x] **T9** El resumen — RF-11, RF-13, RF-14, RF-17
  - Hace: `core/probabilistic/summary.py`: `summary(data, cap=None)` y el resumen guardado en el resultado.
  - Tests primero (`test_probabilistic_summary.py`): recuentos (generados, válidos, inválidos, que fallan, estables, infinitamente estables); estadísticas solo de los finitos; el vuelco en su tope cuenta como ∞; índices con FS de diseño 1 y 1,5; con tope, los recortados; sin bloques válidos, «no aplicable».
  - Hecho cuando: `test_probabilistic_summary` está en verde.

- [x] **T10** El anfitrión y la semilla — RF-7, RF-9
  - Hace: el camino probabilístico de `compute()`; la semilla variable elegida una vez; `current_phase()`.
  - Tests primero: en probabilístico `compute()` da el resultado probabilístico de cada rotura activa con la misma semilla en las tres (también variable); la semilla usada está en el resultado; en determinista nada cambia.
  - Hecho cuando: esa parte de `test_probabilistic_run` y `test_compute` están en verde.

- [x] **T11** Procesos en paralelo — RF-8, NFR
  - Hace: `core/probabilistic/pool.py` y su uso en `run` (umbral de 200 muestras, tareas de 25, cancelar entre tareas).
  - Tests primero: el resultado en paralelo es igual bit a bit al de serie (300 muestras); cancelar a mitad para y no deja procesos colgados; con un proceso, en serie.
  - Hecho cuando: `test_probabilistic_run` está en verde.

- [x] **T12** Validación — NFR
  - Hace: `test_probabilistic_validation.py`; `test_probabilistic_timing.py` (`TIMED`).
  - Tests: cuenta y tope del tutorial 6; cuenta del tutorial 5; bloque medio del tutorial 5; tutorial 5 entero (±3 errores estándar); solución cerrada (±0,001); KS de dos muestras contra el tutorial 5; tiempos (< 10 s).
  - Hecho cuando: esos tests están en verde.

- [x] **T13** Importación de medias con K — RF-20
  - Hace: con «means», la familia importada con Fisher, opción K y la K de cada familia.
  - Tests primero (`test_joints_import.py`): un fichero de muestra importado por medias da la K de `set_statistics`; por polos, sin estadística.
  - Hecho cuando: `test_joints_import` está en verde.

## API

- [x] **T14** Ajustes y distribuciones por la API — RF-1, RF-2, RF-21
  - Hace: `settings_get`/`settings_set` con la estadística; `distributions` en `slope_geometry_set`, `slope_properties_set`, `point_loads_set`, `force_application_set`; la estadística en las propiedades y familias escritas.
  - Tests primero (`test_probabilistic_api.py`): cada cambio es un paso que se deshace; una distribución mala por su ruta; pasar a probabilístico calcula con la API.
  - Hecho cuando: esa parte de `test_probabilistic_api` está en verde.

- [x] **T15** Variables, resumen y muestra — RF-18, RF-21
  - Hace: `api/ops/probabilistic.py`: `random_variables`, `probabilistic_summary` (con `cap`), `probabilistic_sample`; registro; `sensitivity_run` rechazado en probabilístico.
  - Tests primero: las variables con sus distribuciones y si se usan; el resumen de cada rotura con y sin tope; el modelo de una muestra como el fichero; sin resultado actual, el error por su ruta; la sensibilidad rechazada.
  - Hecho cuando: esa parte de `test_probabilistic_api` está en verde.

- [x] **T16** La tabla en probabilístico — RF-16
  - Hace: `results_table` y `result_details` con «Sample», las columnas de variables y el contexto de cada fila; `toppling_blocks` de una fila muestreada.
  - Tests primero: la tabla con una fila por bloque muestreado, «Sample» y las variables en la unidad del proyecto; el filtro sigue; los detalles y los bloques del vuelco de una muestra.
  - Hecho cuando: `test_probabilistic_api` y `test_views_api` están en verde.

## Ventana

- [x] **T17** Página «Estadística» — RF-1
  - Hace: `StatisticsPage` en los ajustes; confirmación sobre 100 000 muestras con el tiempo estimado; el cálculo largo en probabilístico en segundo plano con el progreso por rotura.
  - Tests primero (`test_probabilistic_window.py`): la página con sus valores, la semilla gris con semilla variable, aceptar cambia el modelo; la pregunta contestada; textos en español.
  - Hecho cuando: esa parte de `test_probabilistic_window` está en verde.

- [x] **T18** Botón de distribución — RF-2
  - Hace: `gui/probabilistic/distribution.py`: `DistributionButton` (texto de la distribución, abre `DistributionDialog` con la media del dato, valida en línea).
  - Tests primero: el texto «—» y «Normal, σ = 3»; aplicar el diálogo cambia el valor; oculto en determinista.
  - Hecho cuando: esa parte de `test_probabilistic_window` está en verde.

- [x] **T19** Botones en los diálogos del talud, agua y cargas — RF-2
  - Hace: los botones junto a cada dato admitido en «Geometría», «Propiedades» (peso y agua), «Cargas puntuales» y «Punto de aplicación»; sus `values()` llevan las distribuciones.
  - Tests primero: cada diálogo en probabilístico muestra sus botones y al aplicar el modelo tiene la distribución; en determinista no se ven y no tocan las guardadas.
  - Hecho cuando: esa parte de `test_probabilistic_window` está en verde.

- [x] **T20** Estadística en los diálogos de juntas — RF-3, RF-4, RF-20
  - Hace: la tabla de orientaciones con `set_statistics` por familia (y la basal) y el editor de propiedades con `probabilistic=True`, con su conversión al modelo.
  - Tests primero: Fisher con desviación de una fila llega al modelo; buzamiento y dirección con distribución; la distribución y la correlación de una propiedad; en determinista, ni columnas ni botones.
  - Hecho cuando: esa parte de `test_probabilistic_window` está en verde.

- [x] **T21** «Estadística de juntas» — RF-5
  - Hace: `gui/probabilistic/joint_statistics.py` con la tabla, copiar, pegar y 3σ; en el menú «Juntas» (gris en determinista con su motivo).
  - Tests primero: una fila por parámetro de cada propiedad; cambiar el tipo y los números; copiar y pegar una tabla; 3σ de una normal; aplicar cambia el modelo como un paso.
  - Hecho cuando: esa parte de `test_probabilistic_window` está en verde.

- [x] **T22** Título, tabla y bloque visto — RF-15, RF-16
  - Hace: `fs_title` con la probabilidad y su criterio, por ciento con la opción; la opción en el diálogo de presentación; la vista del bloque muestreado con su modelo; el vuelco con su fila rehecha.
  - Tests primero: el título en tanto por uno y por ciento; la tabla con «Sample»; elegir una fila dibuja su muestra (su cara tiene el buzamiento muestreado); la barra de estado con el FS mínimo.
  - Hecho cuando: esa parte de `test_probabilistic_window` está en verde.

- [x] **T23** FS medio y mínimo — RF-16
  - Hace: «Show Mean FS Result» y «Show Minimum FS Result» en «Resultados» y en el buscador, grises en determinista con su motivo.
  - Tests primero: medio dibuja el bloque medio y su título lo dice; mínimo vuelve al de FS mínimo.
  - Hecho cuando: esa parte de `test_probabilistic_window` está en verde.

- [x] **T24** Resumen probabilístico — RF-14, RF-17, RF-19
  - Hace: `gui/probabilistic/summary.py`, su orden y su gris.
  - Tests primero: las columnas de cada rotura con recuentos, probabilidades, estadísticas con su criterio, índices y semilla; la casilla del tope cambia la media y su etiqueta; copiar; se rehace al recalcular.
  - Hecho cuando: esa parte de `test_probabilistic_window` está en verde.

- [x] **T25** Grises de RF-18 — RF-18
  - Hace: la sensibilidad y la optimización del sostenimiento grises en probabilístico con «Solo en análisis determinista».
  - Tests primero: los motivos en el menú y en la casilla; en determinista, como antes.
  - Hecho cuando: `test_probabilistic_window` y la suite están en verde.

## Validación

- [x] **T26** Validación de la spec — todos los RF
  - Hace: `/sdd-validate`: informe RF → test → resultado; capturas en español e inglés, claro y oscuro, a 1366×768; lista UX.
  - Hecho cuando: el informe está en este archivo y la propietaria da el OK a la demostración.

## Validación (2026-12-11)

Paso 0: las dependencias duras (C-010, C-016c, S-002 a S-010) siguen hechas con la `v0.1.2` de OGR-CoreBlock fijada e
instalada desde su etiqueta.

Suite entera (`tests/_runner.py`, sin `--dev-core`, con los tests de tiempos): **759 pasados, 0 fallos, 1 omitido**
(el de la versión fijada). En corridas anteriores de hoy fallaron a veces dos tests de tiempos de otras specs que ya se
sabían inestables (`test_startup`, 3,18–3,52 s con la máquina cargada; `test_toppling_timing`, la serie de 40 bloques),
y el proceso de `test_sensitivity_window` termina a veces con 0xC0000005: **anomalía previa** (regla 6), reproducida
en `main` sin esta spec (2 de cada 6 corridas del fichero solo). No se ha tocado. Una regresión del arranque que sí era
de esta spec (SciPy importado al leer las distribuciones, +1,2 s) se corrigió: el arranque vuelve a 1,8 s, como `main`.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | `test_probabilistic_model::test_the_statistics_by_default_and_back`, `test_bad_statistics_are_refused_by_their_path`; `test_probabilistic_api::test_the_statistics_are_settings_of_one_step`; `test_probabilistic_window::test_the_page_of_the_statistics_changes_the_model_in_one_step`, `test_more_than_100000_samples_ask_first` | verde |
| RF-2 | `test_probabilistic_model` (talud, agua, cargas, juntas); `test_probabilistic_variables::test_each_datum_of_the_slope_the_water_and_the_loads_is_a_variable_only_when_it_is_used`; `test_probabilistic_api::test_the_distributions_go_with_the_operations_of_their_section`; `test_probabilistic_window::test_the_buttons_of_the_distributions_…`. La roca intacta, con la spec 018 (blanda) | verde |
| RF-3 | `test_probabilistic_variables::test_the_orientations_vary_by_fisher_or_by_dip_and_dip_direction`; `test_probabilistic_window::test_the_statistics_of_the_orientations_and_the_properties_in_their_dialogs` | verde |
| RF-4 | `test_probabilistic_variables::test_the_parameters_of_the_model_of_a_used_property_and_their_correlation`, `test_the_correlation_of_cohesion_and_friction_moves_the_samples` (ρ de rangos −0,8 ± 0,05) | verde |
| RF-5 | `test_probabilistic_window::test_the_joint_statistics_in_one_table_with_copy_paste_and_three_sigma` | verde |
| RF-6 | `test_probabilistic_variables::test_a_distribution_without_spread_is_no_variable_and_a_bad_one_is_said` | verde |
| RF-7 | `test_probabilistic_run::test_with_every_deviation_null_each_sample_is_the_deterministic_model`, `test_the_rows_carry_their_sample_its_values_and_its_slope`; `test_probabilistic_variables::test_the_same_seed_gives_the_same_numbers_and_one_more_variable_changes_no_other`, `test_each_value_reaches_its_datum_in_the_model_of_a_sample` | verde |
| RF-8 | `test_probabilistic_run::test_cancelling_stops_the_calculation`, `test_in_parallel_the_result_is_the_one_in_series_bit_for_bit`, `test_cancelling_in_parallel_leaves_no_task_working`; `test_probabilistic_window::test_the_page_of_the_statistics_…` (cálculo en segundo plano) | verde |
| RF-9 | `test_probabilistic_run::test_the_host_samples_the_three_failures_with_one_seed_even_a_variable_one`; `test_probabilistic_variables::test_the_fingerprint_takes_the_distributions_only_when_probabilistic` | verde |
| RF-10 | `test_probabilistic_validation::test_the_mean_block_of_tutorial_5`; `test_probabilistic_run::test_the_rows_carry_…` | verde |
| RF-11 | `test_probabilistic_summary::test_the_counts_and_the_probabilities`; `test_probabilistic_validation::test_the_counts_of_tutorial_5`, `test_the_counts_and_the_cap_of_the_wedges_of_tutorial_6` | verde |
| RF-12 | `test_probabilistic_run::test_no_sample_forms_a_block_says_why`, `test_a_sample_the_model_does_not_admit_forms_no_block`. El filtro de modos, con la spec 015 (blanda) | verde |
| RF-13 | `test_probabilistic_summary::test_the_statistics_are_of_the_finite_factors_only`, `test_a_toppling_joint_at_the_top_of_its_search_counts_as_infinite`, `test_without_valid_blocks_the_statistics_are_not_defined` | verde |
| RF-14 | `test_probabilistic_summary::test_with_a_cap_the_capped_factors_enter_the_statistics`; `test_probabilistic_validation::test_the_counts_and_the_cap_of_the_wedges_of_tutorial_6`; `test_probabilistic_window::test_the_summary_of_each_failure_with_its_cap` | verde |
| RF-15 | `test_probabilistic_window::test_the_title_the_table_and_the_block_of_a_sample` (tanto por uno y por ciento, barra de estado); `test_probabilistic_model::test_the_probability_in_the_titles_is_a_display_option` | verde |
| RF-16 | `test_probabilistic_api::test_the_table_has_a_row_per_block_sampled_with_its_sample_and_its_values`; `test_probabilistic_window::test_the_title_the_table_and_the_block_of_a_sample` (muestra dibujada con su modelo, vuelco rehecho, medio y mínimo) | verde |
| RF-17 | `test_probabilistic_summary::test_the_reliability_indices_with_the_design_factor`; `test_probabilistic_validation::test_the_counts_and_the_cap_…` (RI lognormal −0,5857) | verde |
| RF-18 | `test_probabilistic_api::test_the_sensitivity_analysis_is_refused_in_probabilistic`; `test_probabilistic_window::test_the_sensitivity_and_the_optimization_are_grey_in_probabilistic` | verde |
| RF-19 | `test_probabilistic_api::test_the_summary_with_and_without_a_cap_and_the_model_of_a_sample`, `test_without_a_probabilistic_result_the_summary_says_why`; `test_probabilistic_window::test_the_summary_of_each_failure_with_its_cap`, `test_the_window_reads_in_spanish` | verde |
| RF-20 | `test_joints_import::test_the_mean_planes_bring_their_fisher_k`; `test_probabilistic_window::test_the_statistics_of_the_orientations_…` | verde |
| RF-21 | `test_probabilistic_api` (10); `test_api::test_the_table_has_every_operation_of_spec_001`; `test_inventory` | verde |
| RF-22 | `test_probabilistic_model::test_the_files_of_earlier_versions_open_deterministic_and_without_distributions`, `test_a_deterministic_result_of_a_file_of_version_11_stays_current`; `test_probabilistic_api::test_a_probabilistic_result_is_saved_and_opens_current` | verde |
| NFR (b) cuenta y tope | tutorial 6 por lotes: PF 0,3433, P desl. 0,6304, media 1,3523, desv. 4,3512, mín. 0,5903, máx. 100, RI −0,5857 (5e-5); tutorial 5: 1033/3000, 471/2000, 487/2000 (exacto) | verde |
| NFR (c) bloque medio | cuñas 1–3 1,31387316799146, 1–4 y 3–4 0,83909963117728, plana 0,83909963117728 (1e-9), vuelco 0,8203879491 frente a 0,820387948987517 (1e-6) | verde |
| NFR (d) tutorial 5 | 1000 muestras de hipercubo latino: PF 0,333 / 0,230 / 0,241 frente a 0,342 / 0,236 / 0,243 (tolerancias ±0,045 / ±0,040 / ±0,041) | verde |
| NFR (e) identidad | `test_with_every_deviation_null_each_sample_is_the_deterministic_model` (1e-12) | verde |
| NFR (f) cerrada | plano seco, φ N(38°, 3°) ±9°, ψ 35°: 2000 muestras dentro de ±0,001 de 0,157731 | verde |
| NFR (g) distribuciones | KS de dos muestras contra las 499 del tutorial 5: cara superior p = 0,12; buzamiento de deslizamiento p = 0,60; FS de la plana p = 0,93 (> 0,01) | verde |
| NFR rendimiento | `test_probabilistic_timing` (`TIMED`): 1000 × 3 del tutorial 5 en < 10 s (medido con 16 procesos: 2,9 s con el grupo arrancado; 5,7 s la primera vez) | verde |
| NFR reproducibilidad | `test_in_parallel_the_result_is_the_one_in_series_bit_for_bit`; `test_the_same_seed_gives_the_same_numbers_…` | verde |
| NFR memoria (2026-12-21, decisión 18) | `test_processes_blas` (3): el entorno dentro y después (también anidado), el grupo creado y con sus tareas con un hilo de BLAS, y un proceso real que lo ve desde que arranca. Medido: 1,48 GB comprometidos por proceso sin el límite, 0,036 GB con él | verde |

Lista UX: marcada en la spec mirando las capturas a 1366×768 en inglés y español, claro y oscuro (ventana con el
tutorial 5, bloque medio, resumen, página «Estadística», geometría con sus botones, orientaciones con Fisher y
estadística de juntas, × 4; fuera del repositorio). Observación: con la fuente de pantalla de las capturas (sin
pantalla) el título largo «Cuña PR (FS < 1): 0.342» se corta en el panel estrecho de «Todos los análisis»; en la pestaña
de cada rotura se lee entero. Regla 9 y cabeceras SPDX comprobadas por la suite sobre los ficheros nuevos.

OK de la propietaria a la demostración (las capturas): 2026-12-11. La spec pasa a `spec/completed/` y el roadmap a
«Hecho».
