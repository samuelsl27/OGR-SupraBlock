# Tareas 018 — Vuelco con flexión

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la suite en verde.
Paso 0 (regla 10) del 2026-12-13: S-006 y C-005 hechas con la `v0.1.5`; Aydan et al. (1989) parcial, con la decisión
de la propietaria de seguir (spec, «Dependencias»).

- [x] **T1** El ajuste del modelo: `Settings.toppling_model` (`block`, `block_flexure`), lectura, escritura y huella;
  `settings_get`/`settings_set` con `toppling_model` — RF-1, RF-2
  - Hecho cuando: `test_flexure_settings.py::test_the_model_is_a_toppling_setting_of_the_api` en verde.
- [x] **T2** Los datos nuevos: la roca en `Material` (fricción 38°, cohesión 0, tracción 0, con sus rangos y
  distribución) y `Application.shearing` (0,75) y `.flexural` (0,9); `slope_set` y `loads` de la API los aceptan y
  los rechazan fuera de rango por su ruta — RF-3, RF-4
  - Hecho cuando: los tests de rocas y relaciones de `test_flexure_settings.py` en verde.
- [x] **T3** Formato 16: migración 15 → 16 (modelo, roca, relaciones, dos colores), `tests/data/format_v16.ogrsb`, y la
  mezcla en profundidad de los valores por defecto del usuario — RF-2
  - Hecho cuando: `test_flexure_settings.py::test_a_version_15_file_opens_as_block_toppling_and_says_so` y el test de
  los valores por defecto guardados antes en verde, y `test_project_file.py` sigue en verde.
- [x] **T4** Las funciones de necesidad (`core/toppling/flexure.py`): capacidad de la sección, flexión, deslizamiento
  de módulo (el de `_Blocks` pasa a usarla) — RF-8, RF-10
  - Hecho cuando: `test_flexure_forces.py` (Chalus y Galandrood) en verde y los tests del vuelco de bloques siguen en
  verde.
- [x] **T5** Los modos combinados de Aydan (decisión 2) en un test: fronteras de una columna suelta y cota de las
  fuerzas combinadas — RF-7 (decisión 2)
  - Hecho cuando: `test_flexure_aydan.py` en verde.
- [x] **T6** La base recta: `toppling_section(..., linear=True)` con escalón 0 y las condiciones con α; el aviso
  `toppling.flexure_base` — RF-5
  - Hecho cuando: `test_flexure_analysis.py::test_the_flexure_works_on_a_straight_base_and_warns_when_it_differs` en
  verde.
- [x] **T7** El paseo de los dos modelos: tipos alternos, necesidades del tipo 2, modos `flexural` y `shearing`, alturas
  según el modo del de arriba, estado límite, volúmenes y campos nuevos del resultado — RF-6–RF-11, RF-14
  - Hecho cuando: los tests de tipos, de soluciones cerradas (voladizo y corte), de modos y volúmenes y de «el vuelco de
  bloques no cambia» de `test_flexure_analysis.py` en verde.
- [x] **T8** Regla 7 y fuerzas externas: cada dato nuevo (modelo, φ, c y σt de la roca, relaciones de corte y de
  flexión) mueve el FS en un caso; una carga puntual y el sismo en un bloque de tipo 2 entran por su momento respecto
  al centro de la base — RF-8, RF-9
  - Hecho cuando: `test_flexure_analysis.py::test_every_new_datum_moves_the_factor_of_safety` y
  `::test_external_forces_act_on_the_flexural_columns` en verde.
- [x] **T9** Rendimiento: 10 orientaciones de 40 bloques con el vuelco con flexión — requisitos no funcionales
  - Hecho cuando: `test_flexure_timing.py` (TIMED) en verde.
- [x] **T10** Vistas: colores de flexión y corte en las opciones, letras y nombres, leyenda, barra de estado, columnas
  de volumen y del detalle — RF-12, RF-13
  - Hecho cuando: los tests de columnas y de colores de `test_flexure_window.py` y `test_views_columns.py` en verde.
- [x] **T11** «Ajustes del proyecto > Vuelco»: el desplegable del modelo con su nota, gris sin análisis de vuelco, y
  los valores por defecto del usuario — RF-1
  - Hecho cuando: `test_flexure_window.py::test_the_settings_page_offers_the_model` en verde.
- [x] **T12** «Propiedades del talud»: la roca con Mohr-Coulomb en «Resistencia del material», gris con su porqué con
  el vuelco de bloques; distribución en probabilístico — RF-3
  - Hecho cuando: `test_flexure_window.py::test_the_slope_properties_ask_the_rock_strength` en verde.
- [x] **T13** «Punto de aplicación»: las relaciones de corte y de flexión, grises con su porqué con el vuelco de
  bloques — RF-4
  - Hecho cuando: `test_flexure_window.py::test_the_point_of_application_has_the_shearing_and_flexural_ratios` en
  verde.
- [x] **T14** Sensibilidad y probabilístico: las variables de la roca y de las dos relaciones con el vuelco con
  flexión — RF-15
  - Hecho cuando: `test_flexure_settings.py::test_the_rock_and_the_ratios_are_variables_with_the_flexure` en verde.
- [x] **T15** Informe: el modelo en los ajustes y, con la flexión, la roca y las relaciones — RF-16
  - Hecho cuando: `test_flexure_settings.py::test_the_report_says_the_model_the_rock_and_the_ratios` en verde.
- [x] **T16** Textos en español de todo lo nuevo — regla 2
  - Hecho cuando: `test_i18n.py` en verde.
- [x] **T17** Validación final: cada RF con su test, la comparación sin tolerancia con los casos de la referencia y de
  Amini en el informe, la lista UX marcada, capturas de la demostración y la suite entera en verde — todos los RF
  - Hecho cuando: el informe de validación está abajo y la suite pasa.

## Validación (2026-12-13)

Paso 0: las dependencias duras siguen como al empezar con la `v0.1.5` de OGR-CoreBlock fijada e instalada desde su
etiqueta (S-006 en `spec/completed/`, C-005 «Hecho»; Aydan et al. 1989 parcial, con la decisión de la propietaria de
seguir). Las blandas (S-008, S-010, S-011, S-012, S-016) están hechas y conectadas.

Suite entera (con la `v0.1.5` instalada, 5 min 02 s): 1009 en verde y 1 fallo,
`test_bench_validation.py::test_the_bench_design_of_the_planar_tutorial_6`, por `WinError 1450` (recursos del sistema
agotados en el grupo de procesos del probabilístico, con 9 ficheros a la vez); suelto pasa (3 de 3). No toca nada de
esta spec (la plana). Los tests de tiempos, todos en verde en esa corrida; en corridas anteriores con la máquina
cargada fallaron a la vez `test_startup` (3,10–5,26 s, igual sin los cambios de esta spec: 3,16–3,35 s con `git stash`),
`test_toppling_timing`, `test_probabilistic_timing` y `test_flexure_timing`.

Cambios en tests de specs anteriores (no de validación; cada spec que cambia el formato o una tabla los amplía): la
versión 16 y su muestra en los tests de formato de las specs 003, 007, 009, 010, 011, 012, 013, 015 y 016; el campo
`toppling_model` en los diccionarios escritos de `test_toppling_settings` y `test_support_model`; las dos relaciones
nuevas en `test_loads_model` y `test_loads_api`; la roca en `test_slope_api`; las tres columnas del detalle de bloques
que solo tienen dato con la flexión en `test_views_columns`; los textos nuevos y dos claves de botón en `test_i18n`.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | `test_flexure_settings`: `test_the_model_is_a_toppling_setting_that_reads_back…`, `…_of_the_api`; `test_flexure_window`: `test_the_settings_page_offers_the_model` (gris sin vuelco, valores por defecto y de fábrica) | ok |
| RF-2 | `test_flexure_settings`: `test_a_version_15_file_opens_as_block_toppling_and_says_so`, `test_a_result_of_a_file_of_version_15_stays_current`, `test_display_options_made_the_default_before_spec_018_keep_the_rest`, las huellas | ok |
| RF-3 | `test_flexure_settings`: valores por defecto, rangos y API de la roca; `test_flexure_window`: `test_the_slope_properties_ask_the_rock_strength`, sus distribuciones | ok |
| RF-4 | `test_flexure_settings`: rangos y API de las relaciones; `test_flexure_window`: `test_the_point_of_application_has_the_shearing_and_flexural_ratios` | ok |
| RF-5 | `test_flexure_analysis`: `test_the_flexure_works_on_a_straight_base_and_warns_when_it_differs` | ok |
| RF-6 | `test_flexure_analysis`: `test_the_top_block_is_of_type_1_and_the_types_alternate_to_the_toe` | ok |
| RF-7 | los tests del vuelco de bloques de la spec 006 siguen en verde con las funciones de necesidad; `test_flexure_forces` (vuelco y deslizamiento de Amini); `test_flexure_aydan` (decisión 2) | ok |
| RF-8 | `test_flexure_forces` (flexión y corte de Amini, sección); `test_flexure_analysis`: voladizo, corte, `test_external_forces_act_on_the_flexural_columns` | ok |
| RF-9 | `test_flexure_analysis`: `test_a_column_that_passes_a_force_pushes_at_its_ratio…`, `test_every_new_datum_moves_the_factor_of_safety` | ok |
| RF-10 | `test_flexure_analysis`: el voladizo con EC7 DA1 C2 (FS/1,25); las soluciones cerradas | ok |
| RF-11 | `test_flexure_analysis`: volúmenes, modos, tipos, fuerzas y su ausencia con el vuelco de bloques | ok |
| RF-12 | `test_flexure_window`: colores, letras y nombres en los dos idiomas, leyenda y barra de estado | ok |
| RF-13 | `test_flexure_window`: `test_the_toppling_table_and_the_details_have_the_new_columns`; `test_views_columns` | ok |
| RF-14 | `test_flexure_analysis`: `test_the_result_of_the_api_is_that_of_the_core_with_the_flexure` | ok |
| RF-15 | `test_flexure_settings`: `test_the_rock_and_the_ratios_are_variables_with_the_flexure` | ok |
| RF-16 | `test_flexure_settings`: `test_the_report_says_the_model_the_rock_and_the_ratios` | ok |

Validación numérica:

- **Amini et al. (2012), tabla 1** (`test_flexure_forces`): vuelco de los 8 bloques de tipo 1 y deslizamiento de 7, y
  flexión y corte de 6 columnas de tipo 2, a ±0,001 MN (el mayor error, 0,0008). **Tabla 2**: vuelco de los 48
  bloques de tipo 1, deslizamiento de los 28 sin fuerza recibida, flexión de 42 columnas y corte de 47, a ±0,001 MN
  (el mayor error, 0,0009). Lo que queda fuera y por qué, en la decisión 3 de la spec.
- **Soluciones cerradas** (`test_flexure_analysis`): el FS de un pie de flexión bajo un bloque estable es el de la
  columna en voladizo, σt·Δx²/6 / (½Wy sin α − WΔx cos α/6) = 3,4863, a 1e-9; con sismo k = 0,05, el de la misma
  fórmula con kW en su centro de gravedad, a 1e-9; el de corte, (c·Δx + W cos α tan φ)/(W sin α), a 1e-9; con EC7
  DA1 C2, el FS entre 1,25.
- **Aydan et al. (1989)** (`test_flexure_aydan`): sus ecuaciones 18 y 19 cumplen sus ecuaciones dinámicas 9–11 a 1e-9;
  con una columna suelta, la 17 cambia de signo en su ecuación 6, la 18 en la 8 y la 19 corregida en la 7 (la 19
  impresa no); en 360 casos, mientras valen (a_x ≥ 0, a_θ ≥ 0), no pasan de la mayor de vuelco y deslizamiento.
- **Comparación sin tolerancia** (decisión 1), con los modelos instalados de la referencia y el modelo de vuelco con
  flexión de este programa:

  | Caso | Este programa | Referencia | Elementos finitos (SRF) |
  |---|---|---|---|
  | 1a / 1b / 1c / 1d | 1,328 / 0,797 / 1,862 / 2,180 | 2,01 / 1,27 / 2,78 / 3,01 | 2,00 / 1,25 / 2,85 / 3,05 |
  | 2a / 2b / 2c / 2d / 2e | 1,753 / 1,256 / 2,882 / 1,446 / 1,819 | 1,61 / 0,96 / 2,27 / 1,16 / 1,76 | 1,61 / 1,01 / 2,34 / 1,22 / 1,89 |
  | 3a / 3b / 3c | 1,740 / 1,404 / 2,814 | 1,82 / 1,47 / 3,45 | 1,87 / 1,50 / 3,60 |
  | 4a / 4b / 4c (Mohr-Coulomb) | 1,098 / 0,778 / 0,316 | 1,67 / 1,21 / 0,51 | — |

  Entre un 38 % por debajo y un 31 % por encima de la referencia, que coincide con los elementos finitos a un 5 %:
  la referencia no implementa las ecuaciones publicadas de Amini (decisión 1). En el caso 1a rompe el bloque del pie,
  pequeño (2,55 m), por deslizamiento, empujado por la columna que flecta sobre él. Los FS de Amini (2,6037 y 1,3802) no
  salen de sus propias ecuaciones: con las de su artículo, el de Chalus da entre 5,6 y 5,9 según cómo se reduzcan las
  resistencias.
- **Rendimiento** (`test_flexure_timing`): 10 orientaciones de 40 a 44 bloques con juntas cohesivas, 0,25–0,40 s
  (< 0,4 s) según la carga de la máquina; el vuelco de bloques, 0,23–0,33 s, algo más rápido que antes (las
  resistencias se fijan una vez por paseo).

Lista UX, mirando la ventana (capturas offscreen a 1366×768 del proyecto por defecto con el vuelco con flexión, en
inglés y español, claro y oscuro: la página «Vuelco», «Resistencia del material» con c 250 kPa y σt 30 kPa, «Punto de
aplicación» y la ventana con las columnas que flectan): el modelo está en «Ajustes del proyecto», y la roca y las
relaciones en «Talud > Propiedades…» y «Cargas > Punto de aplicación…», en el menú y en el buscador como antes; lo
gris dice por qué (el modelo sin análisis de vuelco, la roca y las dos relaciones con el vuelco de bloques); los modos
nuevos llevan su letra (F, C / Fl, Sh) además del color; cada número lleva su unidad; aplicar recalcula y la barra
de estado cuenta los cinco modos y avisa de la base recta; las cajas seleccionan al entrar y validan en línea (la
cohesión negativa y la relación 1,2 se rechazan); Escape cierra solo el diálogo y cada cambio es un paso que se
deshace; se lee entero en los dos idiomas y temas; ningún nombre del programa de referencia (regla 9 en verde).

La propietaria vio la demostración el 2026-12-13 y decidió dejar la spec abierta en `spec/features/` hasta tener el
artículo completo de Aydan et al. (1989): entonces se contrastan sus apéndices con la decisión 2 y se cierra.

## Cambio R01-01 (2026-12-15)

La revisión 01 cambió esta spec (ver «Cambio R01-01» en `spec.md`): el pie de tipo 1, el momento calibrado, el punto
del empuje, la cohesión sin empuje, el corte y el deslizamiento primero sin la junta de abajo, la tracción de la base
sin dividir por F y la búsqueda con paso de 0,01. Sus tareas y su validación están fuera del repositorio (R01-01, que
nombra el programa de referencia). En el repositorio:

- `tests/test_flexure_reference.py` (nuevo): los 22 casos de verificación (21 a 1e-7, el de presión en la cara al 3 %),
  las tablas por bloque de 1a, 2b, 2e y 3a a 0,1 kN, la ventana de fallo estrecha y la ancha, el tutorial de vuelco con
  flexión (0,912 y 0,845) y la media frente a los elementos finitos (< 4,5 %).
- `tests/test_flexure_analysis.py`: los tipos desde el pie, un caso cerrado de dos bloques (el pie desliza bajo una
  columna que aguanta, con la cohesión de su junta), las ecuaciones de R01-01 en cada bloque del estado límite, el
  empuje a mín(λ·yₙ₊₁, yₙ), la regla 7 y las fuerzas externas. Salen las pruebas del voladizo y del corte de un pie de
  tipo 2, que ya no lo es.
- `tests/test_flexure_forces.py`: el momento calibrado, la normal transmitida y el corte por la roca, con su forma
  cerrada igual a la raíz; las tablas de Amini siguen en verde con κ = ⅙.
- `tests/test_flexure_settings.py`: el informe dice que el momento está calibrado y cómo actúa la cohesión.

Con el cambio, los FS de la tabla de arriba pasan a ser los de la referencia en todos los casos (el 6, con presión en la
cara, a un 1,1 %).
