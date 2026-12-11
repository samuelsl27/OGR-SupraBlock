# Tareas 008 — Cargas

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la suite en verde.
Una tarea cada vez.

Suite con la `v0.1.2` de OGR-CoreBlock instalada desde su etiqueta:
`$env:QT_QPA_PLATFORM='offscreen'; .venv\Scripts\python tests\_runner.py`.

## Núcleo (sin Qt)

- [x] **T1** Modelo de las cargas — RF-1, RF-2, RF-15, RF-16
  - Hace: `core/loads/model.py` (`Loads`, `FacePressure`, `Seismic`, `PointLoad`, `Application`, sus valores por defecto, `FIELDS` con los rangos, `check_loads`); los mensajes `loads.*`.
  - Tests primero (`test_loads_model.py`): valores por defecto; cada rango rechazado por su ruta (dirección, inmersión, presión, magnitud, alturas, relación, elección desconocida); coeficientes negativos aceptados.
  - Hecho cuando: `test_loads_model` está en verde.

- [x] **T2** Sección `loads` y formato 8 — RF-3
  - Hace: `core/loads/section.py` (lectura, escritura, huella, `merged`), su registro tras `water`; formato 8 con la conversión 7 → 8; `tests/data/format_v8.ogrsb`; adaptar los tests que fijaban el formato 7.
  - Tests primero: ida y vuelta; un campo desconocido o fuera de rango rechazado por su ruta; la huella no cambia con una presión sin marcar ni con los datos de otra forma del sismo; los ejemplos 1–7 abren convertidos y sin cargas; el 8 guarda los mismos bytes.
  - Hecho cuando: `test_loads_model`, `test_project_file` y la suite están en verde.

- [x] **T3** Fuerzas de las cargas sobre los bloques de cuña y plana — RF-5, RF-8–RF-10, RF-12, RF-15
  - Hace: `core/loads/blocks.py` (`loads_on_blocks`: activa, pasiva, presión, puntuales y sismo por bloque, con los coeficientes de la norma; las direcciones del sismo).
  - Tests primero (`test_loads_forces.py`): p · A · d̂ por cara; una cara de área 0 no carga; carga puntual igual en todo bloque; sismo de cada forma (talud, dirección e inmersión, vector normalizado, nulo, negativo); acción y efecto con el EC7 y una norma del usuario; coeficiente sísmico de la norma.
  - Hecho cuando: `test_loads_forces` está en verde.

- [x] **T4** Las cargas en la cuña y la plana — RF-5, RF-12, RF-19, RF-20
  - Hace: `WedgeOptions.loads`, `PlanarOptions.loads`; en `_measure` las fuerzas a `active` y `passive`; los resultados por bloque y el resumen; lo favorable; `compute` toma la sección `loads`.
  - Tests primero: el tutorial 4 con sismo a 15 cifras (cuña y plana); presión 2,146 y 1,064; carga puntual 2,146; pasiva con FS menor que activa; regla 7 (cada dato); lo favorable.
  - Hecho cuando: `test_loads_forces` y la parte de cuña y plana de `test_loads_validation` están en verde.

- [x] **T5** Fuerzas del vuelco — RF-6, RF-10, RF-13, RF-14
  - Hace: `core/loads/toppling.py` (`toppling_loads`: presión en lo alto con el reparto de la cresta, puntuales por metro en su bloque, sismo en el centro; las ignoradas).
  - Tests primero (`test_loads_toppling.py`): fuerzas y puntos a mano en una sección pequeña; el bloque de la cresta por la mitad; una carga fuera de la cara o detrás del último bloque ignorada; la división por la longitud.
  - Hecho cuando: `test_loads_toppling` (fuerzas) está en verde.

- [x] **T6** Las cargas en el vuelco, el punto de aplicación y lo favorable — RF-6, RF-16, RF-19, RF-20
  - Hace: `TopplingOptions.loads`; la relación del punto de aplicación del fichero; `load_forces`, `ignored_point_loads`, `warnings` y `favourable`.
  - Tests primero: tutorial 4 con sismo (0,701477790693149) y con presión (1,264); problemas 7b, 8a–8d y 10; la relación mueve el número en el problema 9d (regla 7).
  - Hecho cuando: `test_loads_toppling` y la parte de vuelco de `test_loads_validation` están en verde.

- [x] **T7** Vuelco talud arriba y escalón nulo — RF-17, RF-18
  - Hace: `_Blocks.upslope` y el aviso `toppling.upslope`; `toppling_section` admite α = β; el mensaje del límite; el cambio apuntado en la spec 006.
  - Tests primero: problema 12 (FS 25 y aviso; sin presión, sin aviso); problemas 7 y 8 sin aviso; un grupo de dos bloques a mano; α = β genera bloques con escalón nulo y α > β no.
  - Hecho cuando: `test_loads_toppling`, `test_toppling_geometry` y la suite están en verde.

- [x] **T8** Validación restante — tabla de la spec
  - Hace: `test_loads_validation.py` completo: T27–T31, Dinar, Mayuyama 1, 3 y 4, Priest 6, Sau Mau Ping, Lakhwar (24), Kliche, soluciones cerradas.
  - Hecho cuando: `test_loads_validation` está en verde.

## API

- [x] **T9** Operaciones de las cargas — RF-21, RF-23
  - Hace: `api/ops/loads.py` (`loads_get`, `pressure_loads_set`, `seismic_load_set`, `point_loads_set`, `force_application_set`) y su registro.
  - Tests primero (`test_loads_api.py`): cada operación hace un paso con su nombre y se deshace; un dato malo se rechaza por su ruta y deja el modelo; sin cambio no hay paso; el resultado cambia.
  - Hecho cuando: `test_loads_api` está en verde.

## Ventana

- [x] **T10** Diálogos de presión, sismo y punto de aplicación — RF-6, RF-15, RF-16, RF-22
  - Hace: `gui/load_dialogs.py` (`PressureEditor`, `SeismicEditor`, `ForceApplicationEditor`); `es_loads.py`.
  - Tests primero (`test_loads_dialogs.py`): valores, grises con porqué (casilla, forma del sismo, norma), la nota del vuelco, inválidos con su motivo.
  - Hecho cuando: `test_loads_dialogs` (esos tres) está en verde.

- [x] **T11** Tabla de cargas puntuales — RF-11, RF-14, RF-15, RF-22
  - Hace: `PointLoadsEditor` (añadir, añadir varias, copiar, pegar, borrar; la cara como desplegable con su valor en `itemData`; la altura o la distancia gris según la cara; la nota de la fila fuera de la cara).
  - Tests primero: las operaciones de la tabla, el pegado, la nota, los valores.
  - Hecho cuando: `test_loads_dialogs` está en verde.

- [x] **T12** Menú «Cargas», inventario y aviso — RF-17, RF-22
  - Hace: las cuatro acciones en `actions.py` e `inventory.py`; `main_window` abre los diálogos y aplica por la API; el aviso de vuelco talud arriba en las notas de la barra de estado.
  - Tests primero: las acciones en el menú y el buscador; abrir, aplicar y deshacer; la nota del aviso.
  - Hecho cuando: `test_loads_dialogs`, `test_actions`, `test_inventory` y la suite están en verde.

## Cierre

- [x] **T13** Tiempos, idioma, capturas y validación — RNF, UX
  - Hace: `test_loads_timing.py` (20 cargas < 400 ms); `test_i18n` en verde; capturas offscreen de los diálogos en los dos idiomas y temas; roadmap; informe de validación.
  - Hecho cuando: la suite entera está en verde y el informe está escrito; el paso a `spec/completed/` espera el OK de la propietaria a las capturas.

## Informe de validación (2026-12-11)

Suite con la `v0.1.2` de OGR-CoreBlock instalada desde su etiqueta: **Passed 500, Failed 0, Skipped 1** (el saltado
es de la spec 001). Dependencias (regla 10) comprobadas al empezar: C-006 en la etiqueta; S-004–S-007 hechas; la
blanda C-009 en la etiqueta.

**Requisitos funcionales.**

| RF | Test | Resultado |
|---|---|---|
| RF-1 | `test_loads_model::test_a_new_project_has_no_loads_and_the_ratio_0_75`; `test_loads_api::test_a_new_project_has_no_loads_and_no_standard` | ok |
| RF-2 | `test_loads_model::test_each_range_is_refused_by_its_path`, `::test_a_wrong_field_of_the_loads_is_refused_by_its_path`; `test_loads_api::test_a_bad_value_is_refused_by_its_path_and_leaves_the_model`; `test_loads_dialogs::test_a_bad_value_greys_ok_with_its_reason` | ok |
| RF-3 | `test_loads_model::test_the_loads_section_is_registered_last_and_reads_back`, `::test_the_files_of_earlier_versions_open_without_loads`, `::test_the_fingerprint_leaves_out_what_no_result_uses` | ok |
| RF-4 | `test_loads_dialogs::test_the_pressure_dialog_greys_what_is_not_used_and_applies_one_step` | ok |
| RF-5 | `test_loads_forces::test_a_pressure_is_p_times_the_area_of_its_face_and_none_without_the_face`, `::test_a_passive_pressure_gives_less_than_an_active_one`; tutorial 4 con presión (`test_loads_validation`) | ok |
| RF-6 | `test_loads_toppling::test_a_pressure_acts_on_the_tops_with_the_crest_block_split_in_halves`; problemas 8a y 8c, tutorial 4 (1,264) | ok |
| RF-7 | `test_loads_model::test_the_three_ways_of_giving_the_direction_of_the_seismic_load`; `test_loads_dialogs::test_the_seismic_dialog_turns_on_the_data_of_its_way` | ok |
| RF-8 | `test_loads_model::test_negative_coefficients_are_accepted_and_act_the_other_way`; tutorial 4 con sismo a 15 cifras; T27–T31 | ok |
| RF-9 | `test_loads_forces::test_the_seismic_load_is_k_times_the_weight_in_each_way`; Dinar y Mayuyama | ok |
| RF-10 | `test_loads_forces::test_a_vertical_seismic_load_on_a_plane_without_friction_divides_its_factor`; `test_loads_toppling::test_the_seismic_load_acts_at_the_centre_of_each_block`; problema de vuelco 10 | ok |
| RF-11 | `test_loads_dialogs::test_the_table_adds_one_or_several_rows_deletes_and_applies`, `::test_copy_and_paste_carry_the_rows_with_their_face_and_class` | ok |
| RF-12 | `test_loads_forces::test_a_point_load_acts_whole_on_every_block_with_its_face`; tutorial 4 (carga equivalente), Priest 6, Kliche | ok |
| RF-13 | `test_loads_toppling::test_a_point_load_acts_per_metre_on_the_top_of_the_block_under_its_point`, `::test_with_an_automatic_length_a_point_load_is_per_metre_as_it_is`; problemas 7 y 8b, 8d | ok |
| RF-14 | `test_loads_toppling::test_a_point_load_off_the_blocks_is_left_out_and_said`; `test_loads_dialogs::test_the_cell_the_face_does_not_use_is_off_and_a_point_below_the_toe_is_said` | ok |
| RF-15 | `test_loads_forces::test_the_class_of_a_load_takes_the_factor_of_the_standard`, `::test_a_partial_factor_of_two_is_the_load_doubled`; `test_loads_dialogs::test_with_a_standard_the_class_of_a_load_is_asked` | ok |
| RF-16 | `test_loads_toppling::test_the_ratio_of_the_point_of_application_comes_from_the_loads`; `test_loads_dialogs::test_the_point_of_application_dialog_keeps_its_ratio_between_half_and_one` | ok |
| RF-17 | `test_loads_toppling::test_the_pressure_of_problem_12_makes_its_blocks_topple_upslope`, `::test_two_blocks_topple_upslope_as_the_moments_say_by_hand`; `test_loads_validation::test_the_upslope_toppling_of_problem_12_and_none_in_problems_7_and_8`; `test_loads_dialogs::test_the_window_says_the_upslope_toppling_in_its_status_bar` | ok |
| RF-18 | `test_loads_toppling::test_a_base_of_the_blocks_as_inclined_as_the_overall_base_makes_blocks_with_a_step_of_nil`; `test_toppling_geometry` | ok |
| RF-19 | `test_loads_forces::test_without_loads_nothing_changes`, `::test_the_host_of_the_calculation_takes_the_loads_of_the_project`; `test_loads_toppling::test_each_block_gives_its_load_forces_and_the_favourable_ones_are_said` | ok |
| RF-20 | `test_loads_forces::test_the_loads_that_push_against_the_movement_are_said_favourable`; `test_loads_toppling::test_each_block_gives_its_load_forces_and_the_favourable_ones_are_said` | ok |
| RF-21 | `test_loads_api::test_each_operation_is_one_named_step_that_undo_takes_back` | ok |
| RF-22 | `test_loads_dialogs` (diez tests); `test_actions`, `test_inventory`, `test_window` (menús) | ok |
| RF-23 | `test_loads_api::test_the_same_loads_by_the_api_give_the_results_of_the_core` | ok |

**Requisitos no funcionales.**
- Validación numérica: toda la tabla de la spec dentro de su tolerancia, por el modelo de cargas. Tutorial 4 con
  sismo: las tres cuñas, el bloque plano y su dirección a 1e-9 relativo; el vuelco 0,7014777907 (0,701477790693,
  2e-11). Tutorial 4 con presión: 2,1462, 1,0643 y 1,2638 (2,146, 1,064, 1,264); carga puntual equivalente 2,1462.
  T27–T31: 1,00006, 0,99998, 1,00007, 0,99996. Dinar 0,98719 (0,987). Mayuyama 1,07840, 0,96781, 1,06592 (1,078,
  0,968, 1,066). Priest 6 con la torre como carga puntual 1,4966 (1,497). Sau Mau Ping 0,8184254 y 1,0654728.
  Lakhwar con sismo: los 24 FS, el peor a 4,7e-6. Kliche 1,2223251 (1,22233). Vuelco: 7b 1,0384 (1,04), 8a 1,0409,
  8b 1,0412 (1,04), 8c 1,0120, 8d 1,0126 (1,01), 10 0,64289 (0,643); problema 12, FS 25 y aviso.
- Rendimiento: 20 cargas puntuales, las dos presiones y el sismo en los tres análisis del proyecto por defecto y del
  tutorial 4, < 400 ms (`test_loads_timing`).
- Regla 7: cada dato de cada presión, de una carga puntual, cada coeficiente y forma del sismo, la clase de una
  carga con norma y la relación del punto de aplicación mueven el FS (cuña, plana y vuelco).
- Reglas 2, 3, 4 y 9: `test_i18n`, `test_window` (menús), `test_rules` en verde con los archivos nuevos.

**Lista UX** (capturas offscreen con `QT_QPA_FONTDIR=C:/Windows/Fonts`, en inglés con tema claro y en español con
tema oscuro, en el borrador de la sesión: los cuatro diálogos y la ventana a 1366 × 728 con el aviso de vuelco talud
arriba en la barra de estado): marcada en la spec. Las flechas de las cargas son de la spec 010.

**Hallazgos durante la implementación (regla 6).**
- El límite de la spec 006 (α ≥ β rechazado) impedía el problema de vuelco 12: pasa a α > β (RF-18, decisión 1),
  apuntado en el RF-5 de la 006.
- `MainWindow.busy()` no contaba el diálogo de la superficie freática de la spec 007 (`water_dialog`): un cambio de
  idioma con él abierto lo cerraba. Corregido con el OK de la propietaria (2026-12-11), con su test
  (`test_loads_dialogs::test_a_dialog_of_the_loads_or_of_the_phreatic_surface_keeps_the_window_busy`).
- Lo favorable en el vuelco se decide por el momento respecto al pie de cada bloque («an action is favorable if it
  overall produces a resisting moment», teoría de vuelco de la referencia); el agua encharcada de la 007 sigue con
  su criterio a lo largo de la base.

**Criterios de finalización.** Hechos todos. La propietaria dio por buena la demostración (capturas) el
2026-12-11.

**Veredicto: completa.** La spec pasa a `spec/completed/` y el roadmap la marca «Hecho» (2026-12-11).
