# Tareas 002 — Geometría del talud

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca
`[x]` al terminarla con la suite en verde. Una tarea cada vez.

Suite con la `v0.1.1` de OGR-CoreBlock instalada desde su etiqueta:
`$env:QT_QPA_PLATFORM='offscreen'; .venv\Scripts\python tests\_runner.py`.

## Núcleo (sin Qt)

- [x] **T1** Mensajes y datos del talud — RF-1, RF-2, RF-4, RF-9–RF-11, RF-16
  - Hace:
    - `core/messages.py`: `field.positive`, `field.not_negative` y `field.between`;
    - `core/slope/model.py`: los seis grupos y el talud, los valores por defecto y las comprobaciones de rango con la ruta del campo.
  - Tests primero (`test_slope_model.py`): los valores por defecto de la tabla de la spec 001; un dato fuera de rango por campo, con su ruta y su motivo; 360° y 0° valen.
  - Hecho cuando: `test_slope_model` (datos y rangos) está en verde.

- [x] **T2** Sección `slope`, huella y formato 2 — RF-8, RF-21
  - Hace:
    - `core/slope/section.py`: leer, escribir, huella sin lo inactivo, registro tras `settings`;
    - `fileformat.py`: formato 2, conversión 1 → 2;
    - `tests/data/format_v2.ogrsb`;
    - adaptar los tests de la 001 que fijaban el formato 1.
  - Tests primero:
    - ida y vuelta de la sección;
    - un campo desconocido o que falta, con su ruta;
    - la huella del modelo no cambia con la longitud oculta y sí con la visible (lo mismo berma, grieta y área mínima);
    - el ejemplo 1 abre convertido con el talud por defecto;
    - el ejemplo 2 abre y guarda los mismos bytes.
  - Hecho cuando: `test_slope_model` (sección) y `test_project_file` están en verde.

- [x] **T3** Geometría del talud — RF-3, RF-5–RF-8, RF-12
  - Hace: `core/slope/geometry.py`. A partir del dato calcula:
    - las normales exteriores (voladizo) y la cresta (sentido a la derecha);
    - hacia dónde mira el talud y los ángulos en sección;
    - la base, el pie bajo el origen, el punto y el plano de berma, los extremos de la cresta;
    - los semiespacios (normal, d);
    - los límites dados o nulos.
  - Tests primero (`test_slope_geometry.py`): los casos (a), (b), (c) con la fórmula de Hoek y Bray de la intersección, (d) y el talud vertical de «Validación numérica»; el origen trasladado mueve el pie y la berma; longitud y berma automáticas dan límite nulo.
  - Hecho cuando: `test_slope_geometry` (geometría) está en verde.

- [x] **T4** Problemas del talud — RF-17, RF-17b
  - Hace: `slope.no_crest` y `slope.not_a_slope` en el catálogo, y la comprobación en `geometry.py`.
  - Tests primero:
    - caras paralelas y caras coincidentes;
    - cara superior 70/185 con cara 65/185: no forma talud, con y sin voladizo;
    - el voladizo no cambia la validez de 2000 pares de caras al azar (decisión 18), y sí hacia dónde mira el talud;
    - el proyecto por defecto no tiene problemas.
  - Hecho cuando: `test_slope_geometry` (problemas) está en verde.

## API

- [x] **T5** Operaciones del talud — RF-18, RF-22
  - Hace: `api/ops/slope.py` con `slope_get`, `slope_geometry_set` y `slope_properties_set` (grupos parciales mezclados, validación entera, un paso con nombre, recálculo como `settings_set`), en `OPERATIONS`.
  - Tests primero (`test_slope_api.py`):
    - `slope_get` del proyecto por defecto;
    - un cambio hace un paso «Slope geometry» o «Slope properties», y repetirlo no hace ninguno;
    - un rango o un talud imposible se rechaza con su mensaje y deja el modelo igual;
    - deshacer devuelve el talud;
    - guardar y abrir conserva el talud.
  - Hecho cuando: `test_slope_api` está en verde.

## Ventana

- [x] **T6** Menú «Talud», acciones e inventario — RF-13, RF-15, RF-19
  - Hace:
    - dos acciones en la tabla («Geometry…», «Properties…»), con su consejo;
    - el inventario;
    - `do_slope_geometry` y `do_slope_properties` en la ventana (abren con `open()`);
    - `busy()` con ellos abiertos;
    - adaptar los tests de la 001 que fijaban los menús.
  - Tests primero:
    - el menú «Talud» sale entre «Análisis» y «Ventana», con sus dos órdenes;
    - `menus.unreachable` y `silent_disabled` vacíos;
    - el buscador encuentra «Geometría»;
    - el inventario cubre las acciones nuevas.
  - Hecho cuando: `test_actions`, `test_inventory`, `test_window` y `test_slope_dialogs` (menú) están en verde.

- [x] **T7** Editor de la geometría — RF-13, RF-16, RF-17, RF-17b, RF-20
  - Hace: `gui/slope_dialogs.py`, el editor con los grupos de campos (`ValueBox` en la unidad del proyecto y casillas) dentro de `EditorDialog`. Sus valores van a la API.
    - Deshabilita la longitud, la berma, la grieta y el área mínima con su motivo.
    - Los problemas de forma bajo el editor, y «mira hacia» y el ángulo de la cara en sección junto al voladizo.
  - Tests primero:
    - abre con los valores en métrico y en imperial;
    - Aplicar deja el diálogo abierto y hace un paso; Aceptar cierra; Cancelar no cambia nada;
    - un rango y un talud imposible ponen en gris Aplicar y Aceptar con el motivo;
    - marcar el voladizo cambia «mira hacia» de 185° a 5° y el ángulo de 65° a 115°;
    - un campo deshabilitado dice por qué.
  - Hecho cuando: `test_slope_dialogs` (editor) está en verde.

- [x] **T8** Figura explicativa y resaltado — RF-13, RF-14
  - Hace: la figura con `QPainter`:
    - las cotas y los ángulos rotulados con `tr()`;
    - el resaltado del campo activo;
    - el voladizo y la grieta reflejados;
    - el filtro de eventos de los campos (puntero y foco).
  - Tests primero:
    - pasar el puntero y dar el foco a «Altura» resalta `height`; al salir el puntero vuelve al campo con foco;
    - marcar la grieta la dibuja;
    - la figura pinta sin error en los dos temas.
  - Hecho cuando: `test_slope_dialogs` (figura) está en verde.

- [x] **T9** Diálogo de propiedades — RF-11, RF-15, RF-18, RF-20
  - Hace: el editor del peso específico en `EditorDialog` y su paso «Slope properties».
  - Tests primero:
    - abre con 26 kN/m³ y con 165,51 lbs/ft³ en psf;
    - Aceptar hace un paso;
    - 0 se rechaza con su motivo.
  - Hecho cuando: `test_slope_dialogs` (propiedades) está en verde.

- [x] **T10** Español, tema y tamaño — RF-13–RF-15 (regla 2, B8, B12)
  - Hace:
    - `i18n/es_slope.py`, y los mensajes en `es_messages.py`;
    - las claves de las tablas en el test de textos;
    - un test que abre los dos diálogos en español (punto decimal: la coma no se admite, decisión 19) y en tema oscuro, que caben a 1366×768;
    - capturas offscreen en el scratchpad para la lista UX.
  - Hecho cuando: `test_i18n` y `test_slope_dialogs` (idioma y tamaño) están en verde y las capturas existen.

- [x] **T11** Rendimiento y regla 7 — RNF, RF-7, RF-8, RF-10
  - Hace:
    - test de tiempos: aplicar un cambio por la ventana y refrescarla, < 400 ms;
    - un test por casilla y por el origen: cada una mueve un número de la geometría o de la huella.
  - Hecho cuando: los dos tests están en verde.

- [x] **T12** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde, la lista UX de la spec está marcada con las capturas, y la suite entera pasa con la `v0.1.1` fijada. Queda pendiente la demostración manual de la propietaria.

## Informe de validación (2026-12-08)

**Paso 0.** Dependencias duras hechas con la `v0.1.1` de OGR-CoreBlock fijada e instalada desde su
etiqueta (C-002, C-012 y S-001); la blanda C-016a está en esa misma etiqueta.

**Suite** (sin `--dev-core`): **143 pasados, 0 fallos, 1 omitido**, en paralelo y en serie. El omitido es
el de la 001 (el runner rechaza un núcleo distinto del fijado, que no aplica con el fijado). Antes de
la spec eran 98.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | `test_slope_model::test_the_defaults_are_those_of_the_default_project_of_spec_001`, `test_slope_geometry::test_the_origin_moves_the_whole_slope`, `test_slope_dialogs::test_the_window_and_the_api_make_the_same_slope` | verde |
| RF-2 | `test_slope_model::test_the_defaults_…`, `test_slope_dialogs::test_the_dialog_opens_with_the_values_of_the_project_in_its_units` | verde |
| RF-3 | `test_slope_geometry::test_a_the_default_project` (base −15 m, pie), `test_the_origin_moves_the_whole_slope` (base 85 m) | verde |
| RF-4 | `test_slope_model::test_the_defaults_…`, `test_slope_geometry::test_b_…` | verde |
| RF-5 | `test_slope_geometry::test_b_the_bench_width_is_horizontal_on_an_inclined_upper_face`, `test_c_…` (perpendicular a la cresta en planta) | verde |
| RF-6 | `test_slope_geometry::test_a_the_default_project` (extremos a ±12,5 m) | verde |
| RF-7 | `test_slope_geometry::test_d_an_overhanging_slope`, `test_the_overhang_never_changes_…` | verde |
| RF-8 | `test_slope_geometry::test_automatic_length_and_bench_width_give_no_limit`, `test_slope_model::test_hidden_values_change_the_document_but_not_the_model_fingerprint` | verde |
| RF-9 | `test_slope_model::test_the_defaults_…`, `test_each_value_out_of_range_…` (intervalo abierto) | verde |
| RF-10 | `test_slope_model::test_the_defaults_…`, `test_hidden_values_…`, `test_slope_dialogs::test_a_field_a_box_turns_off_says_why` | verde |
| RF-11 | `test_slope_model::test_the_defaults_…`, `test_slope_dialogs::test_the_properties_dialog_gives_the_unit_weight_in_the_units_of_the_project` | verde |
| RF-12 | `test_slope_geometry` (a)–(d), `test_a_vertical_slope_…`, `test_the_half_spaces_hold_the_rock_under_the_crest`; `test_slope_api::test_slope_get_gives_the_data_its_geometry_and_no_problem` | verde |
| RF-13 | `test_slope_dialogs::test_the_slope_menu_has_its_two_orders_and_the_search_finds_them`, `test_apply_keeps_the_dialog_open_and_ok_closes_each_a_named_step`, `test_every_field_has_its_mark_in_the_figure_and_each_mark_is_drawn` | verde |
| RF-14 | `test_slope_dialogs::test_the_pointer_or_the_focus_on_a_field_highlights_its_mark` | verde |
| RF-15 | `test_slope_dialogs::test_the_slope_menu_…`, `test_the_properties_dialog_…` | verde |
| RF-16 | `test_slope_model::test_each_value_out_of_range_is_refused_by_its_path_and_reason`, `test_a_hidden_value_is_still_checked_…`, `test_a_non_finite_origin_is_refused`, `test_slope_dialogs::test_a_value_out_of_range_or_faces_that_make_no_slope_grey_apply_and_ok_with_the_reason`, `test_slope_api::test_a_value_out_of_range_…` | verde |
| RF-17 | `test_slope_geometry::test_parallel_or_coincident_faces_have_no_crest`, `test_an_upper_face_steeper_than_the_face_is_no_slope_with_or_without_overhang`, `test_the_default_project_has_no_problem_and_a_horizontal_face_is_no_slope`; el diálogo y la API, en los de RF-16 | verde |
| RF-17b | `test_slope_dialogs::test_the_overhang_says_where_the_slope_faces`, `test_slope_geometry::test_the_overhang_never_changes_…` | verde |
| RF-18 | `test_slope_api::test_each_change_is_one_named_step_and_the_same_again_is_none`, `test_slope_dialogs::test_apply_keeps_…`, `test_cancel_and_escape_change_nothing` | verde |
| RF-19 | `test_slope_dialogs::test_a_slope_dialog_is_modal_to_its_window_and_keeps_it_busy` | verde |
| RF-20 | `test_slope_dialogs::test_the_dialog_opens_with_the_values_of_the_project_in_its_units` (métrico e imperial), `test_the_properties_dialog_…` (psf) | verde |
| RF-21 | `test_slope_model::test_a_file_of_format_1_opens_with_the_default_slope_and_says_so`, `test_the_sample_of_format_2_opens_and_saves_to_the_same_bytes`, `test_slope_api::test_the_slope_goes_to_the_file_and_comes_back`, `test_window::test_a_file_of_an_older_format_says_it_was_converted_and_is_not_rewritten` | verde |
| RF-22 | `test_slope_api` (todos), `test_slope_dialogs::test_the_window_and_the_api_make_the_same_slope`, `test_inventory::test_the_inventory_covers_every_action_once` | verde |

**Requisitos no funcionales.**
- Validación numérica (a)–(d) y talud vertical, dentro de 1e-6 relativa: `test_slope_geometry`. El caso (c)
  compara la cresta con las ecuaciones de Hoek y Bray (1981, apéndice 2), independientes del producto
  vectorial que usa el código.
- Rendimiento: aplicar y refrescar < 400 ms (`test_slope_timing`, test de tiempos). Arranque < 3 s
  (`test_startup`, de la 001), con los editores importados al abrir el primer diálogo. Ese primer diálogo
  tarda ≈ 2,2 s (plan, «Cambios durante la implementación»; petición a OGR-CoreBlock en `../../Promps/`).
- Idiomas: `test_i18n` (todas las claves con su español, ninguna sobra) y
  `test_slope_dialogs::test_both_dialogs_read_in_spanish_take_a_decimal_point_and_fit_1366_by_768`.
- Regla 7: `test_slope_geometry::test_every_box_and_the_origin_move_a_number`.

**Lista UX** (capturas offscreen con `QT_QPA_FONTDIR=C:/Windows/Fonts`, a 1366×768, en inglés y español y
en los dos temas; los dos diálogos caben, 919 × 686 el de geometría y 480 × 320 el de propiedades): marcada
en la spec. «Colores de bloques, familias y estados» no aplica (esta spec no dibuja bloques).

**Criterios de finalización.** Hechos todos. La demostración la dio por buena la propietaria con las
capturas de los diálogos (inglés y español, tema claro y oscuro) el 2026-12-08.

**Veredicto: completa.** La spec pasa a `spec/completed/` y el roadmap la marca «Hecho».

Lo que la propietaria debe saber:

- Decisión 18: RF-17 ya no propone marcar el voladizo, porque nunca cambia si las caras forman talud. Lo
  sustituye RF-17b.
- Decisión 19: la caja común solo admite punto decimal; choca con B8.
- El primer diálogo del talud tarda ≈ 2,2 s.
- La columna «Versión» del roadmap de OGR-CoreBlock no coincide con sus etiquetas.

Los tres últimos van en `../../Promps/2026_12_08_suprablock_pide_coreblock_editores_ligeros.md`.
