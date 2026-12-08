# Tareas 003 — Familias de juntas

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca
`[x]` al terminarla con la suite en verde. Una tarea cada vez.

Suite con la `v0.1.1` de OGR-CoreBlock instalada desde su etiqueta:
`$env:QT_QPA_PLATFORM='offscreen'; .venv\Scripts\python tests\_runner.py`.

## Núcleo (sin Qt)

- [x] **T1** Datos de las juntas y su comprobación — RF-1–RF-3, RF-5, RF-5b, RF-8, RF-9
  - Hace:
    - `core/joints/model.py`: `JointProperty`, `Orientation`, `Family`, `Joints`, los valores por defecto (spec 001 y decisión 9), `new_family` y `check_joints`;
    - `core/messages.py`: `field.colour`, `field.from_below`, `joints.*`.
  - Tests primero (`test_joints_model.py`): los valores por defecto; un rango o una referencia rota por campo, con su ruta; RF-5 y RF-5b; una familia nueva con nombre y color libres.
  - Hecho cuando: `test_joints_model` (datos) está en verde.

- [x] **T2** Sección `joints`, huella y formato 3 — RF-21
  - Hace:
    - `core/joints/section.py`: leer, escribir, huella sin lo inactivo, registro tras `slope`;
    - `fileformat.py`: formato 3, conversión 2 → 3;
    - `tests/data/format_v3.ogrsb`;
    - adaptar los tests de la 001 y la 002 que fijaban el formato 2.
  - Tests primero: ida y vuelta; un campo desconocido o que falta; la huella con nombres, colores, familias excluidas, propiedades sin usar y orden; los ejemplos 1 y 2 abren convertidos; el 3 guarda los mismos bytes.
  - Hecho cuando: `test_joints_model` (sección), `test_project_file` y `test_slope_model` están en verde.

- [x] **T3** Numeración y combinaciones — RF-7, RF-12, RF-13, RF-15–RF-17
  - Hace: `core/joints/combinations.py` y los mensajes `combination.*`.
  - Tests primero (`test_joints_combinations.py`): casos (a), (b) y (e); paralelas; una familia excluida no se prueba ni renumera; talud sin dirección; regla 7 (límites, espaciado, base, incluir).
  - Hecho cuando: `test_joints_combinations` está en verde.

- [x] **T4** Importación — RF-18, RF-18b
  - Hace: `core/joints/importing.py` (opciones, juntas importadas, informe) y los mensajes `import.*`.
  - Tests primero (`test_joints_import.py`): con un CSV escrito en el test, cada opción (polos, planos medios con y sin Terzaghi, planos de usuario, conservar familias, destino, reemplazar o añadir, sin familia, propiedad, repetidas); un fichero ilegible; (c) y (d) con los ficheros de `../Referencias/` (omitidos si no están).
  - Hecho cuando: `test_joints_import` está en verde.

## API

- [x] **T5** Operaciones de las juntas — RF-11, RF-20, RF-22, decisión 9
  - Hace: `api/ops/joints.py` (`joints_get`, `joint_orientations_set`, `joint_properties_set`, `joint_orientation_set`, `joints_import`) en `OPERATIONS`; `names` en `project_new`.
  - Tests primero (`test_joints_api.py`): lo de «Estrategia de tests», API.
  - Hecho cuando: `test_joints_api` está en verde.

## Ventana

- [x] **T6** Menú «Juntas», acciones e inventario — RF-23
  - Hace: acciones («Orientations…», «Properties…», «Import…»; «Joints Panel» va con el panel, T11), inventario, `do_*` en la ventana, `busy()`, nombres por defecto del proyecto nuevo; adaptar los tests que fijaban los menús.
  - Tests primero: el menú sale entre «Talud» y «Ventana»; `menus.unreachable` y `silent_disabled` vacíos; el buscador encuentra «Orientaciones»; el inventario cubre las acciones nuevas; un proyecto nuevo en español tiene «Familia 1».
  - Hecho cuando: `test_actions`, `test_inventory`, `test_window` y `test_joint_dialogs` (menú) están en verde.

- [x] **T7** Diálogo de orientaciones: familias y ajustes — RF-1–RF-5b, RF-7
  - Hace: `gui/joint_dialogs.py`, el editor de familias con la tabla común dentro de `EditorDialog`; sus valores van a la API.
  - Tests primero: abre con las juntas del proyecto; Aplicar hace un paso, Cancelar no; añadir una familia (RF-3); no se excluye ni se borra la última incluida (RF-5) y una incluida vacía pone en gris con su motivo (RF-5b); «Juntas 5–8»; espaciado en pies con unidades imperiales.
  - Hecho cuando: `test_joint_dialogs` (orientaciones) está en verde.

- [x] **T8** Resumen de combinaciones en el diálogo — RF-17
  - Hace: el resumen y la lista de descartes bajo la tabla, en vivo con lo que se edita.
  - Tests primero: proyecto por defecto «6 pares · plana 1 de 4 · vuelco 1 de 4»; cambiar un límite lo cambia sin aplicar; los motivos traducidos.
  - Hecho cuando: `test_joint_dialogs` (combinaciones) está en verde.

- [x] **T9** Diálogo de propiedades — RF-8, RF-9, RF-11
  - Hace: el editor común en una subclase que nombra quién usa cada propiedad, «Sustituir y borrar…» y el paso «Joint properties».
  - Tests primero: abre con la propiedad por defecto; cambiar φ hace un paso; Borrar en gris dice quién la usa; sustituir y borrar reasigna orientaciones y base en un paso.
  - Hecho cuando: `test_joint_dialogs` (propiedades) está en verde.

- [x] **T10** Diálogo de importación — RF-18, RF-18b
  - Hace: la pregunta del fichero (CSV y todos), el diálogo con opciones y resumen en vivo, desde el menú (API) y desde el diálogo de orientaciones.
  - Tests primero: importar un CSV desde el menú hace un paso «Import joints»; desde el diálogo cambia lo editado sin paso; un fichero ilegible dice por qué; sin nada que importar, Aceptar en gris.
  - Hecho cuando: `test_joint_dialogs` (importación) está en verde.

- [x] **T11** Panel de juntas — RF-24, RF-7, RF-20
  - Hace: `gui/joint_panel.py`, «Ver > Panel de juntas», refresco con el modelo.
  - Tests primero (`test_joint_panel.py`): muestra las cuatro juntas con su número y familia; cambiar un buzamiento hace un paso «Joint orientation» y deshacer lo devuelve; las excluidas en gris con motivo; ocultar y mostrar.
  - Hecho cuando: `test_joint_panel` está en verde.

- [x] **T12** Español, tema y tamaño — regla 2, B8, B12
  - Hace: `i18n/es_joints.py` y los mensajes en `es_messages.py`; claves en el test de textos; un test que abre los diálogos y el panel en español y tema oscuro a 1366×768; capturas offscreen en el scratchpad.
  - Hecho cuando: `test_i18n` y `test_joint_dialogs` (idioma y tamaño) están en verde y las capturas existen.

- [x] **T13** Rendimiento — RNF
  - Hace: test de tiempos (20 orientaciones aplicadas por la ventana y refrescadas < 400 ms; 4950 pares < 50 ms); la petición a OGR-CoreBlock de la numeración de la tabla en `../../Promps/`.
  - Hecho cuando: el test está en verde y la petición escrita.

- [x] **T14** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde, la lista UX marcada con las capturas, la suite entera pasa con la `v0.1.1` fijada. Queda pendiente la demostración manual de la propietaria.

## Informe de validación (2026-12-08)

**Paso 0.** Dependencias duras hechas con la `v0.1.1` de OGR-CoreBlock fijada e instalada desde su
etiqueta (C-002, C-005, C-016a, S-001 y S-002); la blanda C-011 está en esa misma etiqueta.

**Suite** (sin `--dev-core`): **207 pasados, 0 fallos, 1 omitido**, también con `QT_QPA_FONTDIR`
(fuentes reales, donde se mide el tamaño de los diálogos), en paralelo y en serie. El omitido es el de la 001 (el runner rechaza un
núcleo distinto del fijado). Antes de la spec eran 143.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | `test_joints_model::test_the_defaults_…`, `test_joint_dialogs::test_the_dialog_opens_with_the_joints_of_the_project_and_apply_makes_one_step` | verde |
| RF-2 | `test_joints_model::test_each_value_out_of_range_…`, `test_joint_dialogs::test_the_spacing_is_shown_in_the_units_of_the_project` | verde |
| RF-3 | `test_joints_model::test_a_new_family_takes_a_free_name_and_colour_…`, `test_joint_dialogs::test_a_new_set_has_its_name_colour_orientation_and_numbers_rf_3_rf_7` | verde |
| RF-4 | la tabla común de OGR-CoreBlock 016a (añadir, añadir varias, borrar las seleccionadas en `test_joint_dialogs`; copiar y pegar, en sus tests) | verde |
| RF-5 | `test_joints_model::test_at_least_one_family_is_in_the_analysis_rf_5`, `test_joints_api::test_what_is_not_valid_…`, `test_joint_dialogs::test_the_last_set_in_the_analysis_is_not_excluded_nor_deleted_rf_5` | verde |
| RF-5b | `test_joints_model::test_an_included_family_has_orientations_…`, `test_joints_api::test_what_is_not_valid_…`, `test_joint_dialogs::test_a_set_in_the_analysis_without_orientations_greys_ok_…` | verde |
| RF-7 | `test_joints_combinations::test_an_excluded_set_is_not_tried_and_numbers_nothing_else`, `test_joint_dialogs::test_a_new_set_has_its_…_numbers_…`, `test_joint_panel::test_the_panel_shows_every_orientation_…` | verde |
| RF-8 | `test_joint_dialogs::test_a_property_in_use_says_who_uses_it_…` (añadir, borrar con el editor común) | verde |
| RF-9 | `test_joints_model::test_the_defaults_…` (los tres modelos), `test_the_section_…_goes_and_comes_back`, `test_joint_dialogs::test_the_properties_open_with_…` (fórmula, φ) | verde |
| RF-11 | `test_joints_api::test_a_property_in_use_is_deleted_only_with_the_one_that_replaces_it`, `test_joint_dialogs::test_a_property_in_use_says_who_uses_it_and_is_replaced_and_deleted_in_one_step_rf_11` | verde |
| RF-12 | `test_joints_combinations::test_a_the_default_project` | verde |
| RF-13 | `test_joints_combinations::test_b_two_sets_pair_only_across_sets`, `test_joint_dialogs::test_the_dialog_says_what_each_failure_tries_…` | verde |
| RF-15 | `test_joints_combinations::test_a_…`, `test_b_…`, `test_e_the_limits_are_closed_…` | verde |
| RF-16 | ídem, con espaciado y propiedad de base | verde |
| RF-17 | `test_joints_combinations::test_a_…` (motivos), `test_parallel_joints_…`, `test_a_slope_without_a_direction_…`, `test_joint_dialogs::test_the_dialog_says_…`, `test_the_reasons_read_in_spanish` | verde |
| RF-18 | `test_joints_import` (todas las opciones), `test_joints_api::test_importing_a_file_…`, `test_joint_dialogs::test_importing_…` (menú, dentro del diálogo, fichero ilegible, nada que importar) | verde |
| RF-18b | `test_joints_import::test_keeping_the_sets_…`, `test_everything_into_one_set_…`, (c) y (d) | verde |
| RF-20 | `test_joints_api::test_changing_the_orientations_is_one_named_step_…`, `test_one_orientation_by_its_number_is_one_step`, `test_joint_panel::test_a_change_in_the_panel_is_one_step_…` | verde |
| RF-21 | `test_joints_model::test_the_section_…`, `test_a_field_unknown_or_missing_…`, `test_the_model_fingerprint_leaves_out_…`, `test_a_file_of_format_1_or_2_opens_…_format_3_saves_the_same`, `test_project_file` | verde |
| RF-22 | `test_joints_api` (todos), `test_api::test_the_table_has_every_operation_…`, `test_inventory` | verde |
| RF-23 | `test_joint_dialogs::test_the_joints_menu_has_its_three_orders_and_the_search_finds_them`, `test_the_dialog_opens_…` (`busy()`) | verde |
| RF-24 | `test_joint_panel` (todos) | verde |

**Requisitos no funcionales.**
- Validación numérica: (a), (b) y (e) en `test_joints_combinations`; (c) y (d) en `test_joints_import`, con
  los ficheros de los tutoriales bajo `../Referencias/` (pasan en este PC; se omiten con su motivo donde no
  están). Los recuentos son exactos y las orientaciones a 1e-9°.
- Rendimiento: aplicar 20 orientaciones por la ventana y refrescarla ≈ 25 ms (< 400 ms,
  `test_joints_timing`); 4950 pares ≈ 5 ms (< 50 ms, `test_joints_combinations`). Arranque < 3 s
  (`test_startup`): el panel no importa los editores comunes.
- Idiomas: `test_i18n` y `test_joint_dialogs::test_the_dialogs_read_in_spanish_in_both_themes_and_fit_1366_by_768`.
- Regla 7: `test_joints_combinations::test_each_setting_moves_the_combinations_rule_7`; los parámetros de una
  propiedad usada mueven la huella (`test_joints_model::test_the_model_fingerprint_…`).

**Lista UX** (capturas offscreen con `QT_QPA_FONTDIR=C:/Windows/Fonts`, en inglés y español y en los dos
temas: orientaciones 913 × 679 en inglés y 1014 × 679 en español con dos familias y la lista de descartes
abierta, propiedades 929–975 × 566, importación 480 × 320, ventana con el panel a 1366 × 728): marcada en la
spec. Los botones Aceptar, Cancelar y Aplicar salen en inglés en las capturas porque el guion no cambia el
traductor de Qt (lo hace `change_language` en el programa).

**Criterios de finalización.** Hechos todos. La demostración la dio por buena la propietaria con las capturas
de los diálogos y del panel (inglés y español, tema claro y oscuro) el 2026-12-08.

**Veredicto: completa.** La spec pasa a `spec/completed/` y el roadmap la marca «Hecho». La propietaria
aprobó también las recomendaciones de abajo (2026-12-08).

Lo que la propietaria debe saber:

- Pasaron a otras specs: la junta basal (004), «Aplicar agua subterránea» (007) y la estadística de
  orientación (012), con su nota «Recibido de la spec 003»; la validación con FS, a 004–006.
- `../../00_ROADMAP.md` no lista S-002 como dependencia de S-003.
- `ValueBox` de OGR-CoreBlock no devuelve el dato tal cual en unidades imperiales: en S-002, Aceptar sin
  cambios añade un paso (regla 6: avisado, no corregido). Petición en
  `../../Promps/2026_12_08_suprablock_pide_coreblock_tabla_numerada_y_paleta.md`, con la numeración de la
  tabla común y la paleta fuera de `ui`.
