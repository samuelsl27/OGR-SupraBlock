# Tareas 007 — Agua

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca
`[x]` al terminarla con la suite en verde. Una tarea cada vez.

Suite con la `v0.1.2` de OGR-CoreBlock instalada desde su etiqueta:
`$env:QT_QPA_PLATFORM='offscreen'; .venv\Scripts\python tests\_runner.py`.

## Núcleo (sin Qt)

- [x] **T1** Modelo del agua y agua de la propiedad — RF-1, RF-3, RF-4, RF-17
  - Hace: `core/water/model.py` (`Water`, sus grupos, `METHODS`, `FIELDS` con los rangos, `check_water`, `water_problems`); `JointProperty.apply_water` y `water_pressure` con su comprobación; los mensajes `water.*`.
  - Tests primero (`test_water_model.py`): valores por defecto; cada rango rechazado por su ruta (peso específico, Hu, presión, superficie de un punto o con x no creciente); la superficie vacía vale; el aviso de la superficie que falta; la presión de la propiedad no negativa.
  - Hecho cuando: `test_water_model` está en verde.

- [x] **T2** Sección `water`, propiedad en el fichero y formato 7 — RF-5
  - Hace: `core/water/section.py` (lectura, escritura, huella sin lo que el método no usa, `merged`), su registro tras `joints`; el agua de cada propiedad en `joints` (lectura, escritura, huella); formato 7 con la conversión 6 → 7; `tests/data/format_v7.ogrsb`; adaptar los tests que fijaban el formato 6.
  - Tests primero: ida y vuelta; un campo desconocido o fuera de rango rechazado por su ruta; la huella no cambia con lo que el método no usa y sí con lo que usa; los ejemplos 1–6 abren convertidos y secos; el 7 guarda los mismos bytes.
  - Hecho cuando: `test_water_model`, `test_project_file` y la suite están en verde.

- [x] **T3** Presión en cualquier punto — RF-6, RF-9–RF-11, RF-17
  - Hace: `core/water/pressure.py`: sección x de un punto, cota de la superficie prolongada, presión del agua subterránea de cada método (con Hu) y del agua encharcada, recortadas a u ≥ 0; el corte de un polígono por los planos verticales de la superficie.
  - Tests primero (`test_water_forces.py`): cota, superficie y presión por junta en puntos dados a mano; la superficie horizontal igual a la cota; fuera de sus puntos, horizontal; los cortes de un rectángulo en tres trozos y uno sobre el corte sin partir.
  - Hecho cuando: `test_water_forces` (presiones) está en verde.

- [x] **T4** Fuerza sobre las caras de un bloque — RF-6, RF-7, RF-9–RF-12, RF-14
  - Hace: `core/water/blocks.py` (`block_water`: por bloque la fuerza total, por semiespacio la fuerza y la presión media de juntas y grieta, la fuerza encharcada; las casillas de las propiedades y de la grieta; las caras de recorte sin agua).
  - Tests primero: una cara rectangular sumergida (γw b h²/2 a h/3), Hu y los pesos específicos lineales; superficie igual a la cota; presión por junta = p · A; una propiedad o una grieta sin agua no cargan; el agua encharcada sobre la cara superior por encima de la cresta.
  - Hecho cuando: `test_water_forces` está en verde.

- [x] **T5** El agua en la cuña y la plana — RF-8, RF-14, RF-25, RF-26
  - Hace: `WedgeOptions` y `PlanarOptions` con el agua; `block_water` en `_measure` sumado a `active` con `design_water`; los resultados por cara y por bloque; `water` en el resumen; `ponded_water` en `favourable`; `compute` toma la sección `water`.
  - Tests primero: el tutorial 3 (cuña y plana) a 15 cifras; por cota −5 (0,237 y 0,335); regla 7 (Hu, pesos específicos, cotas, casilla de la grieta y de la propiedad, presiones, agua encharcada, factor de una norma del usuario); lo favorable del agua encharcada.
  - Hecho cuando: `test_water_forces` y `test_water_validation` (tutorial 3) están en verde.

- [x] **T6** El agua en el vuelco — RF-15, RF-16, RF-25, RF-26
  - Hace: `core/water/toppling.py` (los niveles por junta limitados a lo alto del contacto, las fuerzas de las caras y bases con su punto, el agua encharcada en las caras libres y en las juntas bajo ella, la presión por junta); `TopplingOptions.water`; `water_forces` de cada bloque; lo favorable.
  - Tests primero (`test_water_toppling.py`): un bloque con nivel conocido a mano (fuerzas y puntos); las dos caras de una junta con fuerzas opuestas; la base nula delante del pie; superficie por encima del talud = juntas llenas; problema 11 (0,972 llenas y dibujada; 0,79 con γw 10); regla 7 (Hu, γw, agua encharcada, casillas).
  - Hecho cuando: `test_water_toppling` está en verde.

- [x] **T7** Validación numérica — RNF
  - Hace: `test_water_validation.py` con la tabla de la spec (Priest 6 y 7, Mayuyama 2, Hoek sin y con grieta, Priest plano, Sharma, Froldi, Lakhwar, contornos del tutorial 3).
  - Hecho cuando: `test_water_validation` está en verde.

## API

- [x] **T8** Operaciones del agua — RF-2, RF-13, RF-17–RF-22, RF-24, RF-27
  - Hace: `api/ops/water.py` (`water_get`, `phreatic_surface_set`, `phreatic_surface_delete`, `water_pressure`), `slope_properties_set` con `water`, `slope_get` con el agua, el peso específico del sistema en `project_new`, `OPERATIONS`.
  - Tests primero (`test_water_api.py`): un paso «Slope properties» con material y agua; la superficie se pone, se borra y se deshace; rechazos por su ruta sin tocar el modelo; el aviso sin superficie; presión en el pie del tutorial 3 = 147,15 kPa; proyecto imperial nuevo con 62,4 lb/ft³; el resultado de la API igual al del núcleo.
  - Hecho cuando: `test_water_api` está en verde.

## Ventana

- [x] **T9** Página «Parámetros de agua» del talud — RF-13, RF-22
  - Hace: `gui/water_dialogs.py` (`WaterEditor`), pestañas en `SlopePropertiesEditor`; los campos grises y su porqué según el método y las casillas; el aviso sin superficie; Aceptar hace un paso.
  - Tests primero (`test_water_dialogs.py`): valores por defecto, grises con motivo, `values()` en unidades internas, rechazo en línea, un paso del historial.
  - Hecho cuando: `test_water_dialogs` (talud) está en verde.

- [x] **T10** Página «Parámetros de agua» de la propiedad de junta — RF-23
  - Hace: la página del editor común (`add_page`): casilla y presión, gris sin presión por junta; `joint_properties_set` con el agua.
  - Tests primero: la casilla y la presión llegan al modelo; gris con motivo sin presión por junta.
  - Hecho cuando: `test_water_dialogs` (juntas) está en verde.

- [x] **T11** La superficie freática: tabla y acciones — RF-18–RF-21
  - Hace: la tabla de coordenadas (filas, pegar, importar texto o CSV, validación en línea), las acciones «Añadir…», «Editar…» y «Borrar» del menú «Talud» con su estado y su porqué, el inventario de la API.
  - Tests primero (`test_water_window.py`): añadir abre dos puntos a la cota del agua; editar y aceptar pone la superficie; pegar e importar; x no creciente rechazado en línea; borrar y deshacer; las acciones grises con motivo; están en el buscador de órdenes.
  - Hecho cuando: `test_water_window` está en verde.

- [x] **T12** Barra de estado y textos — RF-13; regla 2
  - Hace: la nota «Falta la superficie freática…» en la barra de estado; `i18n/es_water.py` y `es_messages.py`.
  - Tests primero: la nota aparece y se va; `test_i18n` en verde.
  - Hecho cuando: `test_water_window` y `test_i18n` están en verde.

- [x] **T13** Tiempos — RNF
  - Hace: `test_water_timing.py` (`TIMED`): superficie de 50 puntos en los tutoriales < 400 ms.
  - Hecho cuando: `test_water_timing` está en verde.

- [x] **T14** Validación final — todos los RF
  - Hace: la tabla RF → test → resultado; capturas offscreen de las dos páginas, la tabla y la barra de estado, en los dos idiomas y temas; la lista UX de la spec marcada.
  - Hecho cuando: cada RF tiene su test en verde, la lista UX está marcada y la suite entera pasa. El paso a `spec/completed/` y el «Hecho» del roadmap esperan el OK de la propietaria a las capturas.

## Validación (2026-12-11)

Suite entera con la `v0.1.2` de OGR-CoreBlock instalada desde su etiqueta (las líneas `tree:` y `shared:` del
runner): **Passed: 438  Failed: 0  Skipped: 1** (el omitido es de la spec 001, como antes), con los tiempos.
Dependencias duras (regla 10): C-005, C-006 y C-007 en la etiqueta fijada; S-003–S-006 hechas.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | `test_water_model::test_the_defaults_are_dry_with_the_water_of_the_metric_systems`; `test_water_dialogs::test_the_page_opens_with_the_water_of_the_project_and_the_methods_in_order` | ok |
| RF-2 | `test_water_api::test_a_new_project_is_dry_with_the_water_of_its_unit_system` | ok |
| RF-3 | `test_water_model::test_each_range_is_refused_by_its_path`, `::test_a_phreatic_surface_needs_two_points_with_x_growing`; `test_water_api::test_a_wrong_water_is_refused_by_its_path_and_the_model_is_left`; `test_water_dialogs::test_a_value_out_of_range_greys_ok_with_the_reason` | ok |
| RF-4 | `test_water_model::test_a_joint_property_applies_the_groundwater_by_default_with_no_pressure`, `::test_the_water_of_each_joint_property_is_written_with_it` | ok |
| RF-5 | `test_water_model::test_the_water_section_is_registered_after_the_joints_and_reads_back`, `::test_a_wrong_field_of_the_water_is_refused_by_its_path`, `::test_the_fingerprint_leaves_out_what_the_method_does_not_use`, `::test_the_files_of_earlier_versions_open_dry_with_the_water_applied_to_the_joints` | ok |
| RF-6 | `test_water_forces::test_the_ponded_water_has_its_own_unit_weight_and_no_hu`, `::test_the_ponded_water_loads_the_free_faces_and_the_upper_face_above_the_crest`; tutorial 3 (`test_water_validation`) | ok |
| RF-7 | `test_water_forces::test_the_ponded_water_loads_the_free_faces_and_the_upper_face_above_the_crest` (las juntas sin agua encharcada) | ok |
| RF-8 | `test_water_forces::test_every_datum_of_the_water_moves_the_factor_of_safety` (su peso específico), `::test_the_results_give_the_water_of_each_face_and_of_each_block` | ok |
| RF-9 | `test_water_forces::test_by_elevation_the_pressure_is_hydrostatic_below_the_level_from_the_origin`, `::test_a_vertical_face_under_the_level_takes_the_hydrostatic_force_into_the_block`; `test_water_validation::test_tutorial_3_by_elevation_and_with_the_surface_at_the_elevation` | ok |
| RF-10 | `test_water_forces::test_a_horizontal_surface_is_the_elevation_and_beyond_its_points_it_goes_on_flat`, `::test_a_face_is_cut_by_the_vertical_planes_of_the_points_of_the_surface`, `::test_a_surface_at_the_level_gives_the_force_of_the_elevation`; Hoek sin grieta y Priest plano (`test_water_validation`) | ok |
| RF-11 | `test_water_forces::test_a_custom_pressure_acts_on_the_whole_face_and_the_crack_takes_its_own`; Priest 6 y 7, Mayuyama, Sharma, Froldi, Lakhwar (`test_water_validation`) | ok |
| RF-12 | `test_water_forces::test_a_property_or_a_crack_without_water_carries_none`, `::test_the_pressure_at_points_is_never_negative`; `test_water_toppling::test_a_property_without_water_keeps_its_faces_dry` | ok |
| RF-13 | `test_water_model::test_without_its_surface_the_surface_method_says_it_and_the_joints_are_dry`; `test_water_api::test_the_api_says_the_surface_that_is_missing`; `test_water_dialogs::test_the_data_a_method_does_not_use_are_off_and_say_why`; `test_water_window::test_the_status_bar_says_the_surface_that_is_missing` | ok |
| RF-14 | `test_water_forces::test_the_water_factor_of_the_design_standard_multiplies_the_water`; tutorial 3 a 15 cifras (el agua como fuerza activa) | ok |
| RF-15 | `test_water_toppling::test_the_water_of_a_block_by_hand`, `::test_the_base_of_the_toe_is_nil_at_its_front_and_the_two_faces_of_a_joint_push_apart`, `::test_a_surface_above_the_slope_fills_the_joints_to_the_top_of_their_contacts`, `::test_a_custom_pressure_acts_on_the_contacts_and_the_bases`, `::test_problem_11_with_the_joints_full_of_water` | ok |
| RF-16 | `test_water_toppling::test_the_ponded_water_loads_the_free_faces_and_fills_the_joints_below_it`, `::test_every_datum_moves_the_factor_of_safety_of_the_toppling` | ok |
| RF-17 | `test_water_forces::test_the_section_x_is_the_horizontal_distance_behind_the_origin`; `test_water_api::test_the_phreatic_surface_is_set_deleted_and_undone` | ok |
| RF-18 | `test_water_window::test_add_opens_two_points_at_the_elevation_of_the_groundwater_and_ok_puts_the_surface` | ok |
| RF-19 | `test_water_window::test_edit_takes_pasted_text_and_a_file_and_says_what_is_wrong` | ok |
| RF-20 | `test_water_window::test_delete_needs_no_confirmation_and_undo_brings_the_surface_back`; `test_water_api::test_the_phreatic_surface_is_set_deleted_and_undone` | ok |
| RF-21 | `test_water_window::test_without_a_surface_edit_and_delete_are_off_and_with_one_add_is`, `::test_the_three_orders_are_in_the_slope_menu_and_the_search_finds_them` | ok |
| RF-22 | `test_water_dialogs` (página del talud, cuatro tests y el español); `test_water_api::test_the_properties_of_the_slope_change_the_material_and_the_water_in_one_step` | ok |
| RF-23 | `test_water_dialogs::test_a_joint_property_has_its_page_of_water_and_its_box_reaches_the_model`, `::test_with_custom_pressure_the_pressure_of_the_property_is_given` | ok |
| RF-24 | `test_water_api::test_the_pressure_at_points_for_the_contours`; `test_water_validation::test_the_contours_of_tutorial_3_reach_15_m_of_water_at_the_toe` | ok |
| RF-25 | `test_water_forces::test_the_results_give_the_water_of_each_face_and_of_each_block`; `test_water_toppling::test_the_result_gives_the_water_forces_of_each_block` | ok |
| RF-26 | `test_water_validation::test_the_ponded_water_of_tutorial_3_stabilises_its_wedge_and_its_planar_block`; `test_water_toppling::test_the_result_gives_the_water_forces_of_each_block` | ok |
| RF-27 | `test_water_api::test_the_result_of_the_api_is_that_of_the_core`; `test_water_dialogs::test_ok_makes_one_step_with_the_material_and_the_water` | ok |

**Requisitos no funcionales.**
- Validación numérica: toda la tabla de la spec dentro de su tolerancia. Tutorial 3 (superficie a −5 m, agua
  encharcada a −10 m): las tres cuñas y el bloque plano a 1e-9 relativo en FS, fuerzas, tensiones, resistencias,
  presión necesaria y dirección (0,400800187757789; 0,433547813691274); por cota, 0,2368 y 0,3351 (0,237 y
  0,335). Priest 7, 0,8493 (0,849); Priest 6 con la carga, 1,4966 (1,497); Mayuyama, 0,9608 (0,961); Hoek sin
  grieta 0,81842539 (0,8184254) y con grieta 1,0654728 (1,0654738, datos redondeados); Priest plano 1,048976
  (1,04898); Sharma, Froldi y Lakhwar a sus cifras (Froldi, la peor 1,1e-5). Vuelco 11: 0,97230 con las juntas
  llenas, 0,97300 con la superficie dibujada, 0,78747 con γw 10 (0,79). Soluciones cerradas en `test_water_forces`.
- Rendimiento: con una superficie de 50 puntos y agua encharcada, los tres análisis del proyecto por defecto y
  del tutorial 3 ≈ 21 ms, 190 cuñas ≈ 41 ms (< 400 ms; `test_water_timing`).
- Regla 7: Hu, los dos pesos específicos, las cotas, el agua encharcada, la casilla de la propiedad, la de la
  grieta, las presiones por junta y el factor de la norma mueven el FS (cuña, plana y vuelco).
- Reglas 2, 3, 4 y 9: `test_i18n`, `test_window` (menús), `test_rules` en verde con los archivos nuevos.

**Lista UX** (capturas offscreen con `QT_QPA_FONTDIR=C:/Windows/Fonts`, en inglés con tema claro y en español
con tema oscuro, en el borrador de la sesión: la página «Parámetros de agua» del talud con la superficie freática
sin puntos, la de la propiedad de junta con «Presión por junta», la tabla de la superficie y la ventana a
1366 × 728 con la nota de la barra de estado): marcada en la spec. Los colores del agua son de la spec 010.

**Hallazgos durante la implementación (regla 6, ya en la spec o aquí).**
- El orden de las secciones del proyecto dependía del primer módulo importado (al registrar `water` quedaba antes
  que `joints` si se importaba primero la sección de las juntas): el registro guarda ahora el orden de las
  versiones del formato en que aparecieron (`core/project/sections.py`).
- La presión de una superficie quebrada no es lineal en una cara que cruza uno de sus puntos: cada cara se corta
  por ellos (decisión 9 de la spec).
- La anomalía del vuelco del tutorial 3 (decisión 2 de la spec).

**Criterios de finalización.** Hechos todos. La propietaria dio por buena la demostración (capturas) el
2026-12-11.

**Veredicto: completa.** La spec pasa a `spec/completed/` y el roadmap la marca «Hecho» (2026-12-11).

Lo que la propietaria debe saber:

- **Vuelco del tutorial 3** (decisión 2): la referencia da 0,358 y 0,217; el modelo documentado, 0,697 y 0,705.
  Cuña y plana del mismo tutorial salen a 15 cifras.
- **Mapa de dependencias**: `../../00_ROADMAP.md` no lista S-003 ni las blandas C-009, C-012 y C-016a para
  S-007 (regla 10).
- **Lo que pasó a la spec 010** (decisión 1): el dibujo con el ratón, la prolongación discontinua, «Todos los
  análisis» y los contornos con sus opciones y su leyenda; está en su sección «Recibido de la spec 007».
