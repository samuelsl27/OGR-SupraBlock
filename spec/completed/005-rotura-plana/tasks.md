# Tareas 005 — Rotura plana

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca
`[x]` al terminarla con la suite en verde. Una tarea cada vez.

Suite con la `v0.1.2` de OGR-CoreBlock instalada desde su etiqueta:
`$env:QT_QPA_PLATFORM='offscreen'; .venv\Scripts\python tests\_runner.py`.

## Núcleo (sin Qt)

- [x] **T1** Bloque plano máximo — RF-2, RF-3, RF-5
  - Hace: `core/planar/geometry.py` (`PlanarShape`, `planar_blocks`: los motivos por los ángulos en sección, la junta por el pie del extremo más bajo, los planos laterales, la longitud automática por metro, en lote) y los mensajes `planar.no_daylight`, `planar.no_upper_face`, `planar.no_block`.
  - Tests primero (`test_planar_geometry.py`): proyecto por defecto sin berma = sección cerrada · 25; tutorial 1 (V 4091,79462268172, áreas, retroexcavación, longitud del plano, el extremo del pie); cada motivo; longitud automática por metro; voladizo.
  - Hecho cuando: `test_planar_geometry` (máximo) está en verde.

- [x] **T2** Berma y grieta — RF-3b, RF-4
  - Hace: el desplazamiento de la junta por la berma con su límite; la grieta (punto horizontal en el origen, aceptación, área mínima, después de la berma) y `planar.crack_not_cutting`.
  - Tests primero: proyecto por defecto 555,5 m³ y altura 5,93 m; una berma mayor no cambia; tutorial 5 filas 1–3; grieta vertical de Sau Mau Ping (W y A); grieta que corta la cara; grieta detrás de la berma; área mínima; grieta hacia el macizo (Lakhwar).
  - Hecho cuando: `test_planar_geometry` está en verde.

- [x] **T3** Buzamiento aparente — RF-6
  - Hace: la proyección de la junta, la cara superior y la grieta en la dirección de la cara antes de construir.
  - Tests primero: los planos proyectados (dip y dirección, aparente negativo); con la junta paralela a la cara, el mismo bloque en real y en aparente; tutorial 1 aparente = sección cerrada · 50.
  - Hecho cuando: `test_planar_geometry` (aparente) está en verde.

- [x] **T4** Medidas, equilibrio y resultado — RF-1, RF-7–RF-14, RF-16
  - Hace: `core/planar/analysis.py` (`PlanarOptions` con la entrada de fuerzas activas, `planar_results`: medidas, equilibrio con `design_joint` y `design_weight`, presión necesaria, modo, estable sin límite, cohesión, crítico, motivo más frecuente); lo común con la cuña, público en `core/wedge/analysis.py`. El registro del análisis «planar» va en T6, con el formato 5.
  - Tests primero (`test_planar_analysis.py`): los campos de RF-9 del proyecto por defecto y del tutorial 1; modos; estable sin límite; se separa; crítico y empate; ninguna junta; talud que no es talud; cohesión; norma y FS de diseño (regla 7).
  - Hecho cuando: `test_planar_analysis` y `test_wedge_analysis` están en verde.

- [x] **T5** Validación numérica — RNF
  - Hace: `test_planar_validation.py` con la tabla de la spec (Sau Mau Ping en seco, Sharma et al. 1995, Lakhwar, Cedar Bluff, Miller, estable sin límite).
  - Hecho cuando: `test_planar_validation` está en verde.

- [x] **T6** Ajuste, registro y formato 5 — RF-17, RF-18
  - Hace: `Settings.orientation_definition`, lectura, escritura y huella; el registro del análisis «planar» en el anfitrión del cálculo; formato 5 y conversión 4 → 5; `tests/data/format_v5.ogrsb`; adaptar los tests de las specs 001–004 que fijaban el formato 4 y los análisis registrados.
  - Tests primero (`test_planar_settings.py`): ida y vuelta; valor desconocido rechazado por su ruta; huella; ejemplos 1–4 convertidos; el 5 guarda los mismos bytes; la definición de orientación mueve el resultado (regla 7).
  - Hecho cuando: `test_planar_settings`, `test_project_file` y la suite están en verde.

## API

- [x] **T7** Operaciones — RF-16, RF-17
  - Hace: `settings_get`/`settings_set` con `orientation_definition`.
  - Tests primero: un paso «Project settings» que deja el resultado desfasado; lo inválido se rechaza sin tocar el modelo; el resultado de la API es el del núcleo (RF-16); deshacer.
  - Hecho cuando: `test_planar_settings` (API) está en verde.

## Ventana

- [x] **T8** Definición de orientación en «Análisis» — RF-17
  - Hace: el desplegable (texto traducido, valor en `itemData`), en gris con su porqué sin «Plana»; los valores de fábrica.
  - Tests primero (`test_planar_window.py`): abre con lo del proyecto; aceptar hace un paso; en gris con su porqué y se habilita al marcar «Plana»; «Restaurar» vuelve a buzamiento real.
  - Hecho cuando: `test_planar_window` (ajustes) y `test_project_settings` están en verde.

- [x] **T9** Barra de estado — RF-14, RF-15
  - Hace: el hueco «planar» con el FS mínimo, «estable sin límite», «no se forma ningún bloque plano» con el motivo en su consejo, «(factor de sobredimensionamiento)» y «(2D equivalente)»; la misma función que el hueco de la cuña.
  - Tests primero: proyecto por defecto «Planar FS: 1.213»; sin bloque, el texto y el consejo; con buzamiento aparente, la marca; en español.
  - Hecho cuando: `test_planar_window` (barra) y `test_wedge_window` están en verde.

- [x] **T10** Español, tema, tamaño y rendimiento — regla 2, B8, RNF
  - Hace: `i18n/es_planar.py` y los mensajes en `es_messages.py`; claves en el test de textos; la página y la barra en español y tema oscuro caben a 1366×768 (capturas en el scratchpad); `test_planar_timing.py` (20 orientaciones < 100 ms).
  - Hecho cuando: `test_i18n`, `test_planar_window` (idioma) y `test_planar_timing` están en verde.

- [x] **T11** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde, la lista UX de la spec está marcada y la suite entera pasa; los casos con agua, sismo y sostenimiento están en «Recibido de la spec 005» de las specs 007–009; el roadmap marca la spec «Hecho».

## Informe de validación (2026-12-08)

**Paso 0.** Dependencias duras hechas con la `v0.1.2` de OGR-CoreBlock fijada e instalada desde su
etiqueta (C-004, C-005, C-006, S-002 y S-003); las blandas S-004, C-009 y C-012 están hechas y se usan.

**Suite** (sin `--dev-core`): **317 pasados, 0 fallos, 1 omitido**, en paralelo, en serie y con
`QT_QPA_FONTDIR` (fuentes reales, donde se mide el tamaño). El omitido es el de la 001. Antes de la spec
eran 267; los 50 nuevos son los de `test_planar_*`.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | `test_planar_analysis::test_the_default_project_gives_the_planar_block_of_the_reference` (las juntas fuera de los límites, con su motivo), `test_with_no_planar_block_the_most_frequent_reason_is_given` | verde |
| RF-2 | `test_planar_geometry::test_a_joint_that_forms_no_planar_block_says_why`, `test_a_slope_that_is_no_slope_forms_no_planar_block`, `test_planar_analysis::test_a_slope_that_is_no_slope_forms_no_planar_block` | verde |
| RF-3 | `test_planar_geometry::test_the_maximum_block_is_the_section_of_hoek_and_bray_along_the_length`, `test_with_true_dip_the_joint_goes_through_the_toe_where_it_is_lowest` (tutorial 1 a 1e-9), `test_with_an_automatic_length_the_block_is_per_metre`, `test_an_overhanging_face_forms_its_planar_block` | verde |
| RF-3b | `test_planar_geometry::test_the_bench_width_moves_the_joint_and_keeps_the_length` (555,5 m³, 5,93 m), `test_with_an_inclined_trace_the_bench_width_moves_the_joint_too` (tutorial 5, tres filas a 1e-6) | verde |
| RF-4 | `test_planar_geometry::test_the_crack_is_at_its_horizontal_distance_from_the_crest`, `test_a_crack_that_does_not_cut_the_block_above_the_joint_leaves_no_block`, `test_a_crack_of_less_area_than_the_minimum_is_ignored`, `test_a_crack_leaning_into_the_rock_from_the_crest_is_admitted`, `test_a_crack_cuts_a_block_whose_joint_reaches_the_crest_inside_the_length`, `test_planar_validation::test_the_weights_of_sharma_raghuvanshi_and_anbalagan`, `test_the_lakhwar_slope_dry` | verde |
| RF-5 | `test_planar_geometry::test_with_true_dip_the_joint_goes_through_the_toe_where_it_is_lowest`, `test_planar_analysis::test_the_planar_block_of_tutorial_1_is_that_of_its_batch_results` | verde |
| RF-6 | `test_planar_geometry::test_with_apparent_dip_the_planes_are_projected_on_the_direction_of_the_face`, `test_a_joint_parallel_to_the_face_gives_the_same_block_with_true_and_apparent_dip`, `test_with_apparent_dip_tutorial_1_is_the_classic_section_extruded`, `test_planar_analysis::test_the_orientation_definition_moves_the_number` | verde |
| RF-7 | `test_planar_analysis::test_the_planar_block_of_tutorial_1_is_that_of_its_batch_results`, `test_a_block_pushed_off_its_joint_separates_and_is_not_hidden` (la entrada de fuerzas de 007 y 008), `test_the_design_standard_and_the_design_factor_of_safety_move_the_numbers`, `test_planar_validation` | verde |
| RF-8 | `test_planar_analysis::test_the_waviness_adds_to_the_strength`, `test_planar_validation::test_the_96_cases_of_miller` | verde |
| RF-9 | `test_planar_analysis::test_the_planar_block_of_tutorial_1_is_that_of_its_batch_results` (todas las columnas por lotes), `test_the_default_project_gives_the_planar_block_of_the_reference` | verde |
| RF-10 | `test_planar_analysis::test_the_critical_block_is_the_one_of_least_fs_and_of_the_lower_joint_in_a_tie` | verde |
| RF-11 | `test_planar_analysis::test_a_block_pushed_off_its_joint_separates_and_is_not_hidden` | verde |
| RF-12 | `test_planar_analysis::test_the_planar_block_of_tutorial_1_is_that_of_its_batch_results` (27,8295 kPa), `test_the_design_standard_and_the_design_factor_of_safety_move_the_numbers` | verde |
| RF-13 | `test_planar_analysis::test_a_horizontal_joint_under_an_upper_face_that_falls_away_is_stable_without_limit`, `test_cohesion_is_said_and_raises_the_factor_of_safety` | verde |
| RF-14 | `test_planar_analysis::test_with_no_planar_block_the_most_frequent_reason_is_given`, `test_planar_window::test_with_no_planar_block_the_status_bar_says_so_and_why` | verde |
| RF-15 | `test_planar_window::test_the_status_bar_gives_the_minimum_fs_of_the_planar_blocks_after_that_of_the_wedges`, `test_the_status_bar_says_the_apparent_dip_and_the_standard`, `test_a_planar_block_stable_without_limit_is_said_so` | verde |
| RF-16 | `test_planar_settings::test_the_result_of_the_api_is_that_of_the_core`, `test_the_orientation_definition_is_in_the_fingerprint_and_moves_the_result` | verde |
| RF-17 | `test_planar_settings::test_the_api_reads_and_changes_the_orientation_definition_in_one_step`, `test_the_api_refuses_an_unknown_orientation_definition_and_leaves_the_model`, `test_planar_window::test_the_orientation_definition_opens_with_the_project_and_is_one_step`, `test_the_orientation_definition_is_grey_without_the_planar_analysis_and_says_why`, `test_the_orientation_definition_is_kept_as_a_default_and_restored_to_the_factory` | verde |
| RF-18 | `test_planar_settings::test_the_files_of_earlier_versions_open_with_the_planar_analysis_and_the_true_dip`, `test_a_file_keeps_the_apparent_dip`, `test_project_file`, `test_joints_model::test_a_file_of_format_1_or_2_…` | verde |

**Requisitos no funcionales.**
- Validación numérica: toda la tabla de la spec dentro de su tolerancia (`test_planar_validation`,
  `test_planar_analysis`, `test_planar_geometry`). El tutorial 1 sale a 1e-9 en geometría y a 1e-6 en FS,
  fuerzas y presión; Lakhwar a 6 cifras; los 18 pesos de Sharma et al. a 0,01 t; los 96 FS de Miller a
  0,001. Sau Mau Ping con grieta: el área a ±1e-4 m² (el manual redondea la profundidad de la grieta).
- Rendimiento: 20 orientaciones planas con berma y grieta ≈ 17 ms (< 100 ms), en real y en aparente
  (`test_planar_timing`); aplicar 20 orientaciones con la cuña y la plana sigue < 400 ms
  (`test_joints_timing`); arranque < 3 s (`test_startup`).
- Regla 7: la definición de orientación, la norma, el FS de diseño y la ondulación mueven el número.
- Regla 9 y cabecera: los archivos nuevos y cambiados pasan `ogr_coreblock.testing.rule9` y `header`.

**Lista UX** (capturas offscreen con `QT_QPA_FONTDIR=C:/Windows/Fonts`, en inglés y español y en los dos
temas: «Ajustes del proyecto > Análisis» 800 × 383, con y sin «Plana» marcada; la ventana a 1366 × 728 con
«FS cuña: 0.989» y «FS plana: 1.213 (2D equivalente)» en la barra de estado): marcada en la spec.
Observación: en las capturas el número sale con punto en español porque el guion cambia el idioma con
`set_language`, sin reconstruir la ventana; el programa lo hace con `change_language`.

**Hallazgo durante la implementación (regla 6, ya en la spec).** Con buzamiento real y una junta oblicua,
la traza de la junta en la cara superior puede llegar a la cresta dentro de la longitud: una grieta recorta
entonces solo la parte del bloque que llega más atrás que ella. El criterio de aceptación de RF-4 se
escribió así (decisión 4 ampliada); con la junta paralela a la cresta es el mismo que en la cuña.

**Criterios de finalización.** Hechos todos. La propietaria dio por buena la demostración (capturas) el
2026-12-08.

**Veredicto: completa.** La spec pasa a `spec/completed/` y el roadmap la marca «Hecho» (2026-12-08).

Lo que la propietaria debe saber:

- **Longitud automática** (decisión 3): el bloque plano es por metro; decisión propia, sin caso publicado.
- **Anomalía de la spec 004** (regla 6, sin corregir): la «resistencia» de cada junta de la cuña es una
  fuerza (kN) y la referencia la da en kPa (17,09 en el tutorial 1); la plana la da en kPa.
- **Mapa de dependencias**: `../../00_ROADMAP.md` no lista S-004 ni C-009 para S-005 (regla 10).
- **Sau Mau Ping con grieta y agua**: el cálculo a mano del manual no cuadra (duda apuntada en la 007).
