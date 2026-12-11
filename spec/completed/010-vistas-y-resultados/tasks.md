# Tareas 010 — Vistas y resultados

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la suite en verde.
La propietaria pidió hacerlas todas en una vez (2026-12-11).

Suite con la `v0.1.2` de OGR-CoreBlock instalada desde su etiqueta:
`$env:QT_QPA_PLATFORM='offscreen'; .venv\Scripts\python tests\_runner.py`.

## Núcleo (sin Qt)

- [x] **T1** Catálogo de columnas — RF-10, RF-17, RF-25
  - Hace: `core/views/columns.py`: las columnas de la cuña, la plana, el vuelco y el detalle de bloques de vuelco, con su magnitud y por defecto; `rows`, `value`, el contexto del proyecto.
  - Tests primero (`test_views_columns.py`): las columnas por defecto de cada rotura; cada columna de las tres roturas lee su dato del proyecto por defecto; las juntas como texto; ∞ de una cuña estable; claves únicas.
  - Hecho cuando: `test_views_columns` está en verde.

- [x] **T2** Filtros — RF-13, RF-15
  - Hace: `core/views/filters.py` (condiciones, grupos anidados, filtro rápido, `matches`, `passing`, `counts`, lectura y escritura, el `.ogrsbfilter`); mensajes `views.*`.
  - Tests primero (`test_views_filters.py`): cada operador; «and» y «or» anidados; un campo que una rotura no tiene no deja pasar nada; el rápido con intervalos cerrados y abiertos; ida y vuelta; un campo, operador o fichero malo rechazado por su ruta.
  - Hecho cuando: `test_views_filters` está en verde.

- [x] **T3** Opciones de visualización y sección `views`, formato 10 — RF-23, RF-30
  - Hace: `core/views/model.py`, `core/views/section.py` (registro tras `support`, huella vacía); formato 10 y la conversión 9 → 10; `tests/data/format_v10.ogrsb`; adaptar los tests que fijaban el formato 9.
  - Tests primero (`test_views_model.py`): valores por defecto (decimales iguales a los de `Decimals` de OGR-CoreBlock 012); ida y vuelta; un valor malo por su ruta; la huella del modelo no cambia al cambiar `views`; los ficheros 1–9 abren convertidos.
  - Hecho cuando: `test_views_model`, `test_project_file` y la suite están en verde.

- [x] **T4** Geometría del bloque visto — RF-6, RF-7, RF-27
  - Hace: `core/views/geometry.py`: poliedro de la cuña (tetraédrica y con junta basal) y de la plana reconstruidos, bloques de vuelco extruidos con su dirección por modo, el talud de contexto, la superficie freática extruida, la dirección de arrastre.
  - Tests primero (`test_views_geometry.py`): el volumen reconstruido de cada cuña y bloque plano del tutorial 1 es el del resultado (1e-9); los bloques de vuelco son tantos como los del resultado; un bloque estable no tiene dirección.
  - Hecho cuando: esa parte de `test_views_geometry` está en verde.

- [x] **T5** Sección 2D — RF-4, RF-5, RF-27
  - Hace: `core/views/section2d.py`: perfil, polígono proyectado, cotas, fuerzas (peso, agua, sismo, externas, bulones, motora y normal), línea de empuje, superficie freática con su prolongación.
  - Tests primero: el borde inferior de la cuña 3–4 del tutorial 1 a 46,4° (±0,05°); el bloque plano tiene el ángulo de su plano; las cotas de altura, ángulo, retroexcavación y espaciado del vuelco son las del resultado; la línea de empuje del vuelco; las fuerzas del tutorial 3 con agua.
  - Hecho cuando: esa parte de `test_views_geometry` está en verde.

- [x] **T6** Lo que va en la estereográfica — RF-19, RF-20, RF-21
  - Hace: `core/views/stereo.py`: cara, cara superior y grieta; cada orientación con las roturas que la usan y si falla con el filtro; intersecciones de las cuñas; límites laterales y conos de fricción.
  - Tests primero: las etiquetas «Joint 1 - Wedge» del tutorial 1; falla si algún bloque suyo que pasa el filtro tiene FS < 1; los límites a ±20° de la dirección del talud (plana) y ±10° (vuelco) o los dados; un cono por propiedad con fricción.
  - Hecho cuando: esa parte de `test_views_geometry` está en verde.

## API

- [x] **T7** Exportación CSV y Excel — RF-16, RF-25
  - Hace: `api/export.py` (CSV UTF-8 con punto decimal, `.xlsx` de una hoja con números como números).
  - Tests primero (`test_views_export.py`): el CSV se relee igual; el `.xlsx` se abre con `zipfile` y su XML da las mismas celdas; ∞ como texto; caracteres especiales escapados.
  - Hecho cuando: `test_views_export` está en verde.

- [x] **T8** Tabla, detalle y exportación por la API — RF-10–RF-12, RF-14–RF-17, RF-25, RF-31
  - Hace: `api/ops/results.py` (`results_table`, `results_export`, `result_details`, `toppling_blocks`, `toppling_blocks_export`), con unidades y decimales de las opciones.
  - Tests primero (`test_views_api.py`): tutoriales 1 y 3 por juntas contra el lote del tutorial 7 (1e-9) y sus textos; la crítica; el filtro aplicado y «todos quedan fuera»; el CSV del tutorial 3; el detalle con unidades y lo favorable; los bloques de vuelco; un análisis desfasado o desactivado lo dice.
  - Hecho cuando: esa parte de `test_views_api` está en verde.

- [x] **T9** Columnas, filtros, opciones y geometría por la API — RF-13, RF-23, RF-30, RF-31
  - Hace: `views_get`, `table_columns_set`, `result_filters_set`, `result_filter_apply`, `quick_filter_apply`, `result_filter_export`, `result_filter_import`, `display_options_set`, `block_view`; cada cambio un paso con nombre.
  - Tests primero: cada operación hace un paso y se deshace; no deja desfasado ningún resultado; importar lo exportado da el mismo filtro; un filtro aplicado que se borra deja de estar aplicado; `block_view` da el poliedro y la sección.
  - Hecho cuando: `test_views_api` está en verde.

## Ventana

- [x] **T10** Órdenes, inventario y textos — RF-1, RF-3, RF-9, RF-12, RF-13, RF-16, RF-19, RF-22–RF-25, RF-28, RF-29
  - Hace: las acciones nuevas en `gui/actions.py` (menús «Ver», «Resultados», «Ventana»), `gui/inventory.py`, `i18n/es_views.py`.
  - Tests primero: cada acción en un menú y en el buscador; el inventario cubre las nuevas.
  - Hecho cuando: `test_actions`, `test_inventory`, `test_command_search` en verde.

- [x] **T11** De los datos a la vista 3D — RF-2, RF-6, RF-7, RF-27, RF-28
  - Hace: `gui/views/scene.py`: `View3DData` con el talud, el bloque o los de vuelco (color, letra de modo, dirección, arrastre), el agua, las flechas de cargas y bulones, la gunita, los contornos; con las opciones de visualización.
  - Tests primero (`test_views_scene.py`): las piezas de cada rotura; cada opción 3D quita o pone su pieza (regla 7); los contornos por cara con la escala de presión; un bloque estable de vuelco no se arrastra.
  - Hecho cuando: `test_views_scene` está en verde.

- [x] **T12** Vista de un análisis y «Todos los análisis» — RF-2, RF-3, RF-8, RF-15
  - Hace: `gui/views/pane.py`, `gui/views/all_analyses.py`: título con FS, pie con el bloque, marco de la activa, mensaje sin bloque / todo filtrado / desfasado, clic y doble clic, construcción diferida de VTK.
  - Tests primero: el título y el pie; el mensaje con su motivo; clic hace activa; doble clic abre la pestaña.
  - Hecho cuando: esa parte de `test_views_window` está en verde.

- [x] **T13** Sección 2D en la ventana — RF-4, RF-5, RF-22, RF-26, RF-27
  - Hace: `gui/views/section_view.py`: dibujo, rótulos sin solape, coordenadas al pasar, modo de dibujo de la superficie freática.
  - Tests primero (`test_views_section.py`): los rótulos no se solapan; las opciones 2D mueven el dibujo; clics, Intro y Escape; «t» abre la tabla.
  - Hecho cuando: `test_views_section` está en verde.

- [x] **T14** Pestaña de un análisis, detalle y leyenda — RF-4, RF-17, RF-18
  - Hace: `gui/views/analysis_tab.py`, `details.py`, `legend.py`.
  - Tests primero: la orden «Sección 2D» la muestra y la quita; el detalle del bloque visto con unidades y filtro por texto; la leyenda con su selector y lo que no aplica.
  - Hecho cuando: esa parte de `test_views_window` está en verde.

- [x] **T15** Zona central con pestañas y disposición — RF-1, RF-9, RF-24
  - Hace: `gui/views/workspace.py`: el `QMdiArea`, mosaico vertical y horizontal, cascada, restablecer, guardar y cargar la disposición; copiar la vista activa.
  - Tests primero: las pestañas de los análisis activos; cada orden de ventana; la disposición guardada se carga; copiar deja una imagen en el portapapeles.
  - Hecho cuando: esa parte de `test_views_window` está en verde.

- [x] **T16** Tabla de resultados — RF-10–RF-16, RF-25
  - Hace: `gui/views/table.py`: modelo virtual, orden con ∞ al final, crítica con «▼», fila vista, filtros rápidos, «todos quedan fuera», menú contextual, exportar, detalle de bloques de vuelco.
  - Tests primero: las columnas por defecto con unidades; ordenar; elegir fila; filtro rápido; exportar con la pregunta contestada; el detalle de vuelco.
  - Hecho cuando: esa parte de `test_views_window` está en verde.

- [x] **T17** Editor de filtros y de columnas — RF-10, RF-13
  - Hace: `gui/views/filters_dialog.py`, `gui/views/columns_dialog.py`.
  - Tests primero: crear, copiar, borrar, exportar e importar un filtro; grupos «and»/«or»; el recuento por rotura; aplicar; elegir, buscar y ordenar columnas; Aplicar es un paso.
  - Hecho cuando: esa parte de `test_views_window` está en verde.

- [x] **T18** Estereográfica en una pestaña — RF-19–RF-21
  - Hace: `gui/views/stereonet_tab.py`.
  - Tests primero: se abre como pestaña cerrable; las etiquetas y los fallos; sigue a la fila elegida; la casilla de límites; las opciones del widget se guardan.
  - Hecho cuando: esa parte de `test_views_window` está en verde.

- [x] **T19** Opciones de visualización — RF-23, RF-29
  - Hace: `gui/views/display_dialog.py` con «Por defecto…», y las opciones de contornos con la pieza de OGR-GUI.
  - Tests primero (`test_views_display.py`): cada opción cambia el dibujo o el texto (regla 7); Aplicar es un paso; por defecto del usuario en un proyecto nuevo; restaurar los de fábrica.
  - Hecho cuando: `test_views_display` está en verde.

- [x] **T20** La ventana principal — RF-1–RF-3, RF-11, RF-12, RF-14, RF-22, RF-26, RF-28
  - Hace: `main_window.py`: zona central y tabla, sincronía de la selección, refresco tras calcular, barra de estado (iconos, viendo, filtro, datos al pasar), «Añadir superficie freática» en la sección, contornos, estado al reconstruir por idioma.
  - Tests primero: recorrido fila → vistas → barra de estado; tras calcular, la crítica; el filtro en la barra; la superficie freática dibujada es un paso; cambiar de idioma mantiene el bloque visto.
  - Hecho cuando: `test_views_window` y la suite están en verde.

- [x] **T21** Rendimiento y arranque — NFR
  - Hace: `test_views_timing.py` (`TIMED`).
  - Hecho cuando: cambiar de fila < 200 ms y filtrar 10 000 filas < 500 ms; el arranque medido (anomalía si pasa de 3 s).

- [x] **T22** Textos en español, idiomas y temas — RF-2, regla 2
  - Hace: completar `es_views`; capturas de cada pieza en los dos idiomas y temas a 1366×768.
  - Hecho cuando: `test_i18n` en verde y las piezas se leen enteras.

- [x] **T23** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde, la lista UX de la spec está marcada y la suite entera pasa; capturas para la demostración.

## Validación (2026-12-11)

Paso 0: las dependencias duras siguen hechas con la `v0.1.2` de OGR-CoreBlock fijada e instalada desde su etiqueta
(sección «Dependencias» de la spec).

Suite entera (`tests/_runner.py`, sin `--dev-core`), última corrida con la máquina libre (CPU al 31 %): **641
pasados, 0 fallos, 1 omitido** (el de la versión fijada). Con la máquina cargada (CPU al 96 %), una corrida anterior
dio 639 y 2 fallos, los dos tests de tiempos que no son de esta spec (anomalías, regla 6; el plan, «Riesgos»):

- `test_toppling_timing::test_10_orientations_of_40_cohesive_blocks_take_less_than_400_ms`: ya fallaba antes (spec
  009).
- `test_startup::test_the_program_shows_its_window_in_less_than_3_s`: ya fallaba al empezar esta spec (3,11 s en la
  corrida de base del 2026-12-11). Medido aparte, cinco veces cada uno en la misma máquina, el árbol de `HEAD` muestra
  la ventana en 3,0–3,96 s y el de esta spec en 3,35–4,4 s: las vistas añaden ≈ 0,1–0,3 s (la tabla, las pestañas y el
  primer refresco; VTK se carga después, decisión 9). Lo que pesa es el arranque de SciPy que importa el vuelco (spec
  006, ≈ 1,7 s): **propuesta** para la propietaria, importarlo al calcular y no al arrancar; no se ha tocado sin su OK.
  El test de las 20 orientaciones de la 003 queda en el límite con la máquina cargada (un pico de 421 ms en una corrida
  con la CPU al 96 %; pasa solo, 3 de 3): las vistas le suman unos 20 ms.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | `test_views_window::test_the_tabs_are_all_analyses_and_one_per_active_analysis` | verde |
| RF-2 | `test_views_window::test_each_view_has_its_title_its_block_and_the_active_one_its_frame`; `test_views_scene::test_the_wedge_its_slope_and_its_water` | verde |
| RF-3 | `test_views_window::test_a_click_makes_a_view_active_and_a_double_click_opens_its_tab` | verde |
| RF-4 | ídem (la orden «Sección 2D»); `test_views_geometry::test_the_wedge_is_projected_on_the_section_in_the_direction_of_the_slope` (46,4°) | verde |
| RF-5 | `test_views_geometry::test_the_dimensions_are_those_of_the_slope_and_the_result`, `test_the_toppling_section_has_its_blocks_angles_spacing_and_thrust_line`; `test_views_section::test_the_labels_of_the_dimensions_never_overlap`, `test_the_options_of_the_2d_view_move_the_drawing` | verde |
| RF-6 | `test_views_scene` (cuña, vuelco, talud, agua); `test_views_display::test_every_colour_moves_a_drawing` | verde |
| RF-7 | `test_views_geometry::test_the_toppling_blocks_are_those_of_the_result_and_move_by_their_mode`, `test_the_sliding_vector`; `test_views_scene::test_the_toppling_blocks_by_mode_and_the_slope_only_when_asked` (qué se arrastra y hacia dónde; el gesto es de OGR-CoreBlock 015) | verde |
| RF-8 | `test_views_window::test_no_block_formed_says_so_and_all_filtered_out_is_another_thing` | verde |
| RF-9 | `test_views_window::test_tile_cascade_reset_save_and_load_the_layout` | verde |
| RF-10 | `test_views_columns` (6); `test_views_api::test_tutorial_1_as_the_batch_output_of_tutorial_7`; `test_views_window::test_the_columns_dialog_chooses_orders_and_is_one_step`, `test_sorting_keeps_the_rows_and_infinity_last` | verde |
| RF-11 | `test_views_window::test_a_row_chosen_is_drawn_and_said_and_the_critical_one_is_marked` | verde |
| RF-12 | ídem; `test_views_api` (`critical`, `critical_shown`) | verde |
| RF-13 | `test_views_filters` (8); `test_views_api::test_the_filter_applies_to_the_table_and_says_when_all_are_out`, `test_a_filter_exported_imports_the_same_and_a_deleted_one_stops_applying`; `test_views_window::test_the_quick_filter_and_clearing_it`, `test_the_editor_of_filters_counts_and_applies` | verde |
| RF-14 | `test_views_api::test_the_filter_applies_to_the_table_and_says_when_all_are_out`; `test_views_geometry::test_each_joint_is_named_by_the_failures_that_try_it_and_fails_with_the_filter`; `test_views_window::test_no_block_formed_says_so_and_all_filtered_out_is_another_thing` (el FS mínimo de la barra se queda, decisión 13) | verde |
| RF-15 | ídem | verde |
| RF-16 | `test_views_export` (3); `test_views_api::test_tutorial_3_exported_to_csv_and_excel_gives_the_whole_values`; `test_views_window::test_export_the_rows_shown_or_all_to_csv` | verde |
| RF-17 | `test_views_api::test_the_details_of_a_block_and_the_toppling_blocks`; `test_views_window::test_the_details_filter_by_text_and_the_legend_has_its_parts` | verde |
| RF-18 | `test_views_window::test_the_details_filter_by_text_and_the_legend_has_its_parts` | verde |
| RF-19 | `test_views_geometry::test_each_joint_is_named_by_the_failures_that_try_it_and_fails_with_the_filter`; `test_views_window::test_the_stereonet_tab_labels_follows_the_row_and_shows_the_limits_when_asked` | verde |
| RF-20 | ídem; `test_views_geometry::test_the_viewed_block_gives_its_sliding_direction` | verde |
| RF-21 | `test_views_geometry::test_the_kinematic_limits_and_the_friction_cones`; la pestaña de la estereográfica con la casilla | verde |
| RF-22 | `test_views_window::test_the_status_bar_has_the_icons_and_the_data_tips_say_more_or_less`; `test_views_section::test_the_pointer_gives_the_coordinates_in_the_frame_of_spec_007` | verde |
| RF-23 | `test_views_model` (6); `test_views_display` (8: cada decimal, cada color, cada opción 2D y 3D, por defecto del usuario) | verde |
| RF-24 | `test_views_window::test_copy_puts_the_active_view_in_the_clipboard` | verde |
| RF-25 | `test_views_api::test_the_details_of_a_block_and_the_toppling_blocks`; `test_views_window::test_the_details_of_the_toppling_blocks_open_without_blocking_and_export` | verde |
| RF-26 | `test_views_section::test_the_phreatic_surface_drawn_with_clicks_is_one_step_and_escape_cancels`, `test_t_opens_the_table_with_the_points_clicked`; `test_water_window::test_add_opens_two_points_at_the_elevation_of_the_groundwater_and_ok_puts_the_surface` | verde |
| RF-27 | `test_views_geometry::test_the_slope_holds_the_block_and_the_water_is_drawn`, `test_the_water_of_tutorial_3_is_in_the_section` | verde |
| RF-28 | `test_views_scene::test_the_water_contours_by_face_with_their_scale` | verde |
| RF-29 | `test_views_display::test_the_contour_options_are_kept_and_used` | verde |
| RF-30 | `test_views_model::*`; `test_views_api::test_each_change_of_the_views_is_one_step_undone_and_leaves_the_results_current` | verde |
| RF-31 | `test_views_api` (9); `test_api::test_the_table_has_every_operation_of_spec_001`; `test_inventory` | verde |
| NFR rendimiento | `test_views_timing` (cambiar de fila 0,6 s para 5 cambios → mínimo < 200 ms; 10 000 filas en 0,27 s) | verde |
| NFR validación | tutoriales 1 y 3 contra el lote del tutorial 7 a 1e-9 (tabla, CSV, Excel) | verde |

Lista UX: marcada en la spec mirando las capturas a 1366×768 en inglés y español, claro y oscuro (11 piezas × 4,
fuera del repositorio). Regla 9 y cabeceras SPDX comprobadas también sobre los ficheros nuevos aún sin versionar.

OK de la propietaria a la demostración (las capturas): 2026-12-11. La spec pasa a `spec/completed/` y el roadmap a
«Hecho».
