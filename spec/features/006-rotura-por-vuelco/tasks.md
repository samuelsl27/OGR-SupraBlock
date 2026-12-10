# Tareas 006 — Rotura por vuelco

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca
`[x]` al terminarla con la suite en verde. Una tarea cada vez.

Suite con la `v0.1.2` de OGR-CoreBlock instalada desde su etiqueta:
`$env:QT_QPA_PLATFORM='offscreen'; .venv\Scripts\python tests\_runner.py`.

## Núcleo (sin Qt)

- [x] **T1** Sección y generación — RF-4–RF-9
  - Hace: `core/toppling/geometry.py` (`TopplingSection`, `toppling_section`: ángulos en sección, motivos de RF-5 en su orden, área igual, Goodman y Bray con la cresta que contiene el bloque, berma) y los mensajes `toppling.*`.
  - Tests primero (`test_toppling_geometry.py`): alturas y área del tutorial 1; las 16 alturas del ejemplo 1 de Goodman y Bray; 14 y 13 bloques del ejemplo 2; berma del proyecto por defecto (9 bloques); cada motivo; cara superior negativa; junta vertical.
  - Hecho cuando: `test_toppling_geometry` (generación) está en verde.

- [x] **T2** Tipos, esquinas y línea de empuje — RF-10, RF-17, RF-18
  - Hace: los grupos (cadenas de bloques en contacto, su pie) y los individuales; las esquinas de cada bloque y los puntos de contacto en la sección (x hacia el macizo, z arriba, desde el pie).
  - Tests primero: el primer bloque del ejemplo 2 es individual y el pie es el segundo; dos grupos separados por un bloque bajo; esquinas del primer bloque y la cresta en la superficie.
  - Hecho cuando: `test_toppling_geometry` está en verde.

- [x] **T3** Equilibrio y FS — RF-11–RF-15
  - Hace: `core/toppling/analysis.py` (`TopplingOptions` con la entrada de fuerzas externas; las resistencias de cálculo de OGR-CoreBlock; el recorrido de un grupo a un F dado; la búsqueda del primer F en que falla el pie, con los saltos de la cohesión; el FS de un bloque individual; los límites 0,1 y 25).
  - Tests primero (`test_toppling_analysis.py`): FS del tutorial 1 a 1e-6; Goodman y Bray 1a y 1c; problema 9d (0,618, el primer fallo); el peso como fuerza externa da el mismo FS; FS ≥ 25 y ≤ 0,1; bloque individual.
  - Hecho cuando: `test_toppling_analysis` (FS) está en verde.

- [x] **T4** Resultado — RF-3, RF-16, RF-17, RF-19, RF-20
  - Hace: `toppling_results`: orientaciones de la spec 003 con su sección o su motivo, el detalle en el estado límite (modos, fuerzas, tracción en la base), volúmenes y pesos por la longitud o por metro, crítica, FS mínimo, motivo más frecuente, norma y FS de diseño. El registro del análisis va en T6, con el formato 6.
  - Tests primero: los volúmenes y pesos del tutorial 1 a 1e-9; el proyecto por defecto (FS 0,85, junta 4, berma); ninguna junta; talud que no es talud; norma y FS de diseño (regla 7); la generación mueve el número (regla 7); la relación del punto de aplicación mueve el número; tracción de la base.
  - Hecho cuando: `test_toppling_analysis` está en verde.

- [x] **T5** Validación numérica — RNF
  - Hace: `test_toppling_validation.py` con la tabla de la spec (Goodman y Bray 1a–1d y 2, Alejano y Alonso, problemas 4, 5, 6a–c y 9a–e).
  - Hecho cuando: `test_toppling_validation` está en verde.

- [x] **T6** Ajuste, registro y formato 6 — RF-1, RF-2
  - Hace: `Settings.block_generation`, lectura, escritura y huella; el registro del análisis «toppling» en el anfitrión del cálculo; formato 6 y conversión 5 → 6; `tests/data/format_v6.ogrsb`; adaptar los tests de las specs 001–005 que fijaban el formato 5 y los análisis registrados.
  - Tests primero (`test_toppling_settings.py`): ida y vuelta; valor desconocido rechazado por su ruta; huella; ejemplos 1–5 convertidos; el 6 guarda los mismos bytes; la generación mueve el resultado (regla 7).
  - Hecho cuando: `test_toppling_settings`, `test_project_file` y la suite están en verde.

## API

- [x] **T7** Operaciones — RF-1, RF-22
  - Hace: `settings_get`/`settings_set` con `block_generation`.
  - Tests primero: un paso «Project settings» que deja el resultado desfasado; lo inválido se rechaza sin tocar el modelo; el resultado de la API es el del núcleo; deshacer.
  - Hecho cuando: `test_toppling_settings` (API) está en verde.

## Ventana

- [x] **T8** Página «Vuelco» — RF-1
  - Hace: la página con el desplegable (texto traducido, valor en `itemData`), enlazada con la casilla «Vuelco» de «Análisis» (en gris con su porqué); los valores de fábrica.
  - Tests primero (`test_toppling_window.py`): abre con lo del proyecto; aceptar hace un paso; en gris con su porqué y se habilita al marcar «Vuelco»; «Restaurar» vuelve a área igual.
  - Hecho cuando: `test_toppling_window` (ajustes) y `test_project_settings` están en verde.

- [x] **T9** Barra de estado — RF-20, RF-21
  - Hace: el hueco «toppling» con el FS mínimo, «≥»/«≤» en un límite, «no se forma ningún bloque de vuelco» con el motivo en su consejo, «(factor de sobredimensionamiento)»; en el consejo la junta crítica y los bloques por modo.
  - Tests primero: proyecto por defecto «Toppling FS: 0.850»; sin bloques, el texto y el consejo; FS en el límite; en español.
  - Hecho cuando: `test_toppling_window` (barra) y `test_planar_window` están en verde.

- [x] **T10** Español, tema, tamaño y rendimiento — regla 2, B8, RNF
  - Hace: `i18n/es_toppling.py` y los mensajes en `es_messages.py`; claves en el test de textos; la página y la barra en español y tema oscuro caben a 1366×768 (capturas en el scratchpad); `test_toppling_timing.py`.
  - Hecho cuando: `test_i18n`, `test_toppling_window` (idioma) y `test_toppling_timing` están en verde.

- [ ] **T11** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde, la lista UX de la spec está marcada y la suite entera pasa; los casos con agua, cargas, sismo y bulones están en «Recibido de la spec 006» de las specs 007–010; el roadmap tiene la 018. La spec pasa a `spec/completed/` y el roadmap la marca «Hecho» con el OK de la propietaria a las capturas.

## Informe de validación (2026-12-09)

**Paso 0.** Dependencias duras hechas con la `v0.1.2` de OGR-CoreBlock fijada e instalada desde su
etiqueta (C-005, S-002 y S-003); las blandas S-004 y C-009 están hechas y se usan; C-008 la conecta la 009.

**Suite** (sin `--dev-core`): **370 pasados, 0 fallos, 1 omitido**, en paralelo, en serie y con
`QT_QPA_FONTDIR` (fuentes reales, donde se mide el tamaño). El omitido es el de la 001. Antes de la spec
eran 318; los 52 nuevos son los de `test_toppling_*`.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | `test_toppling_window::test_the_block_generation_opens_with_the_project_and_is_one_step`, `test_the_block_generation_is_grey_without_the_toppling_analysis_and_says_why`, `test_the_block_generation_is_kept_as_a_default_and_restored_to_the_factory`, `test_toppling_settings::test_the_api_reads_and_changes_the_block_generation_in_one_step`, `test_the_api_refuses_an_unknown_block_generation_and_leaves_the_model` | verde |
| RF-2 | `test_toppling_settings::test_the_files_of_earlier_versions_open_with_the_toppling_analysis_and_the_equal_area`, `test_a_file_keeps_the_generation_of_goodman_and_bray_and_its_result`, `test_project_file`, `test_toppling_window::test_the_defaults_kept_before_the_toppling_still_apply_with_the_toppling_active` | verde |
| RF-3 | `test_toppling_analysis::test_the_toppling_of_tutorial_1_is_that_of_its_batch_results` (las juntas fuera de los límites, con su motivo), `test_the_default_project_gives_the_toppling_of_the_reference` | verde |
| RF-4 | `test_toppling_geometry::test_the_section_takes_the_true_dip_of_the_joint_and_the_angles_of_the_faces_in_section`, `test_an_upper_face_that_dips_into_the_slope_less_than_the_joint_is_valid` | verde |
| RF-5 | `test_toppling_geometry::test_a_joint_that_forms_no_toppling_blocks_says_why_in_order`, `test_an_overhanging_face_past_the_normal_to_the_joint_forms_no_blocks`, `test_toppling_analysis::test_with_no_toppling_block_the_most_frequent_reason_is_given` | verde |
| RF-6, RF-7 | `test_toppling_geometry::test_with_equal_area_the_blocks_have_the_area_of_the_section_of_tutorial_1` (a 1e-13), `test_with_equal_area_every_top_cuts_the_surface_in_the_middle_of_its_block`, `test_vertical_joints_make_horizontal_bases` | verde |
| RF-8 | `test_toppling_geometry::test_with_goodman_and_bray_example_1_has_its_16_blocks`, `test_with_goodman_and_bray_example_2_has_14_blocks_and_13_with_a_spacing_of_10_4_m`, `test_the_generation_changes_the_blocks` | verde |
| RF-9 | `test_toppling_geometry::test_a_given_bench_width_stops_the_blocks_behind_the_first_that_reaches_it`, `test_toppling_analysis::test_the_default_project_gives_the_toppling_of_the_reference` | verde |
| RF-10 | `test_toppling_geometry::test_a_block_lower_than_the_step_stands_alone_and_the_toe_is_the_next`, `test_a_low_block_in_between_splits_the_blocks_into_two_groups`, `test_toppling_analysis::test_a_block_that_stands_alone_has_the_factor_of_a_single_block` | verde |
| RF-11 | `test_toppling_analysis::test_the_toppling_of_tutorial_1_is_that_of_its_batch_results`, `test_toppling_validation` (toda la tabla) | verde |
| RF-12 | `test_toppling_analysis::test_a_sliding_block_pushes_the_one_below_at_its_ratio` | verde |
| RF-13 | `test_toppling_analysis::test_the_toppling_of_tutorial_1_is_that_of_its_batch_results` (base de otra propiedad, cohesiva y ondulada), `test_the_tension_of_the_base_raises_the_factor_of_safety`, `test_the_design_standard_divides_the_strength_and_says_over_design`, `test_toppling_validation::test_barton_bandis_joints` | verde |
| RF-14 | `test_toppling_analysis::test_with_cohesive_joints_the_factor_of_safety_is_the_first_at_which_the_toe_fails`, `test_the_factor_of_safety_stops_at_its_limits_and_says_so`, `test_a_block_that_stands_alone_has_the_factor_of_a_single_block`, `test_toppling_validation::test_mohr_coulomb_joints_with_cohesion` | verde |
| RF-15 | `test_toppling_analysis::test_the_weight_is_one_more_external_force`, `test_toppling_validation::test_the_four_cases_of_example_1_of_goodman_and_bray` | verde |
| RF-16 | `test_toppling_analysis::test_the_toppling_of_tutorial_1_is_that_of_its_batch_results` (volúmenes y pesos a 1e-9), `test_the_default_project_gives_the_toppling_of_the_reference` | verde |
| RF-17, RF-18 | `test_toppling_analysis::test_each_block_gives_its_detail_and_the_thrust_line_its_points`, `test_toppling_geometry::test_the_corners_and_the_contacts_are_in_the_section_from_the_toe` | verde |
| RF-19 | `test_toppling_analysis::test_the_critical_joint_is_the_one_of_least_fs_and_of_the_lower_joint_in_a_tie` | verde |
| RF-20 | `test_toppling_analysis::test_with_no_toppling_block_the_most_frequent_reason_is_given`, `test_a_slope_that_is_no_slope_forms_no_toppling_block`, `test_toppling_window::test_with_no_toppling_block_the_status_bar_says_so_and_why` | verde |
| RF-21 | `test_toppling_window::test_the_status_bar_gives_the_minimum_fs_of_the_toppling_after_the_planar`, `test_the_status_bar_says_a_limit_and_the_standard` | verde |
| RF-22 | `test_toppling_settings::test_the_result_of_the_api_is_that_of_the_core`, `test_the_block_generation_is_in_the_fingerprint_and_moves_the_result` | verde |

**Requisitos no funcionales.**
- Validación numérica: toda la tabla de la spec dentro de su tolerancia. El tutorial 1 sale a 1e-10 en FS
  (0,72222790180663 frente a 0,722227901726882) y a 1e-15 en volúmenes y pesos; Goodman y Bray 1a–1d, 1,0002 /
  0,9999 / 1,0186 / 1,2308; ejemplo 2, 0,7853 (14 bloques) y 0,9942 (13); Alejano y Alonso 0,912; problemas
  4, 5 y 6a–c, 0,5859 / 1,5863 / 1,3425 / 0,7940 / 0,5079; problema 9a–e, 1,2590 / 1,1179 / 1,1226 / 0,6184 /
  0,1674; el proyecto por defecto, 0,8495.
- Rendimiento: el proyecto por defecto y el tutorial 1, ≈ 3 ms (< 50 ms); 10 orientaciones de 41–42 bloques
  con juntas cohesivas, ≈ 0,2–0,3 s (< 400 ms); sin cohesión, ≈ 26 ms (`test_toppling_timing`). Aplicar 20
  orientaciones con las tres roturas sigue < 400 ms (`test_joints_timing`). Barton-Bandis, ≈ 0,5 s con 17
  bloques (llama al núcleo en cada evaluación): queda en los riesgos del plan.
- Regla 7: la generación, la norma de diseño, la tracción de la base y la relación del punto de aplicación
  mueven el número.
- Regla 9 y cabecera: los archivos nuevos y cambiados pasan `ogr_coreblock.testing.rule9` y `header`.

**Lista UX** (capturas offscreen con `QT_QPA_FONTDIR=C:/Windows/Fonts`, en inglés y español y en los dos
temas: «Ajustes del proyecto > Vuelco» 800 × 383, con «Vuelco» marcado y sin marcar; la ventana a
1366 × 728 con «FS cuña: 0.989», «FS plana: 1.213» y «FS vuelco: 0.850», y con Goodman y Bray 0.828):
marcada en la spec. La generación se traduce «Igual área», como ya la traduce OGR-CoreBlock (su
estereográfica): una clave con dos traducciones dependería del orden de instalación.

**Hallazgos durante la implementación (regla 6, ya en la spec).**
- La cohesión de las juntas hace discontinuo el equilibrio del pie: el FS es el primer fallo (problema 9d,
  0,618) y, para el 9e (0,167), la recta de Mohr-Coulomb sigue bajo tracción hasta 0, la restricción S ≥ 0
  de la referencia (decisión 5).
- Con tres análisis el orden del registro dependía del primer módulo importado, y unos valores por
  defecto guardados antes del vuelco se descartaban enteros; corregido en el anfitrión del cálculo y en
  `default_project` (decisión 11).

**Criterios de finalización.** Hechos todos salvo el OK de la propietaria a la demostración (capturas).

**Veredicto: completa**, pendiente del OK de la propietaria a las capturas para pasar a `spec/completed/`
y marcar «Hecho» en el roadmap.

Lo que la propietaria debe saber:

- **Vuelco con flexión**: en la spec 018, a la espera de Aydan et al. (1989) (decisión 1).
- **Berma** (decisión 4) y **tracción de la base dividida por F** (decisión 5): sin caso publicado que las
  fije.
- **Mapa de dependencias**: `../../00_ROADMAP.md` no lista S-004 ni C-009 para S-006, ni la S-018 (regla 10).
