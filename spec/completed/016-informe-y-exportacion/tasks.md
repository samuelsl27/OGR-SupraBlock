# Tareas 016 — Informe y exportación

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la suite en verde.
La propietaria pidió hacerlas todas en una vez (2026-12-12).

Suite con la `v0.1.5` de OGR-CoreBlock instalada desde su etiqueta:
`$env:QT_QPA_PLATFORM='offscreen'; .venv\Scripts\python tests\_runner.py`.

## Modelo (sin Qt)

- [x] **T1** Las secciones `summary` y `report` y el formato 15 — RF-1, RF-18
  - Hace: `core/summary/`, `core/report/` (modelo y sección); `results_independent` y la huella del modelo sin ellas;
    `CURRENT_VERSION = 15` y la conversión 14 → 15; `tests/data/format_v15.ogrsb`; los tests de formato que fijaban
    la 14.
  - Tests primero (`test_report_model.py`): valores por defecto; ida y vuelta; errores por su ruta; los ficheros 1–14
    abren con los valores por defecto; la huella del modelo no cambia con ellas y la del documento sí; un resultado
    de un fichero 14 sigue al día.
  - Hecho cuando: `test_report_model` y la suite están en verde.

## API (sin Qt)

- [x] **T2** El resumen en la API — RF-1, RF-17
  - Hace: `api/ops/summary.py` (`summary_get`, `summary_set`); la fecha de creación en `project_new`; el registro.
  - Tests primero (`test_report_api.py`): leer; cambiar en un paso «Project summary» que se deshace; rechazar seis
    comentarios; un proyecto nuevo tiene fecha y toma autor y empresa por defecto.
  - Hecho cuando: esa parte de `test_report_api` está en verde.

- [x] **T3** Las opciones del informe en la API y el traductor — RF-10, RF-17, RF-18
  - Hace: `api/ops/report.py` (`report_options_get`, `report_options_set`); `api/report/translate.py`;
    `api/report/texts.py` (inicio).
  - Tests primero: leer y cambiar en un paso «Report options»; rechazar una sección desconocida; el traductor da el
    español sin cambiar el idioma activo.
  - Hecho cuando: esa parte de `test_report_api` está en verde.

- [x] **T4** El armazón del informe — RF-2, RF-4, RF-8, RF-10
  - Hace: `api/report/html.py`, `api/report/builder.py` (portada, índice, título, resumen del proyecto, figuras,
    comentarios, estilos, secciones ocultas); `report_html` en `api/ops/report.py`.
  - Tests primero: cada casilla oculta su sección y la quita del índice; la portada sin título usa el nombre;
    estilo, imagen de portada, saltos y comentarios mueven el HTML (regla 7); el informe en español.
  - Hecho cuando: esa parte de `test_report_api` está en verde.

- [x] **T5** Los datos de entrada — RF-4, RF-5, RF-6
  - Hace: `api/report/inputs.py`: ajustes (unidades, análisis, FS de diseño, norma y coeficientes, cuña, plana,
    vuelco, estadística, persistencia y banco, filtro de resultados, versiones), talud, orientaciones por familia
    con sus ajustes y la basal, propiedades de junta.
  - Tests primero (`test_report_validation.py`, caso a'): cada dato del modelo por defecto con su unidad; en
    imperial, convertido; la norma y sus coeficientes.
  - Hecho cuando: esa parte de `test_report_validation` está en verde.

- [x] **T6** Agua, cargas y sostenimiento — RF-4, RF-6
  - Hace: `inputs.py`: agua, cargas (presiones, sismo, puntuales, punto de aplicación), propiedades de bulones,
    mallas, bulones sueltos, gunita; las secciones vacías se ocultan solas (decisión 6).
  - Tests primero: el modelo por defecto no tiene agua, cargas ni sostenimiento; con cada uno aparece su sección con
    sus valores.
  - Hecho cuando: esa parte de `test_report_api` está en verde.

- [x] **T7** Los resultados — RF-4, RF-5, RF-7
  - Hace: `api/report/results.py`: resumen (FS mínimo o probabilidad, bloque crítico, filtro de modos y límites
    usados, muestreo, muestras y semilla del resultado, infinitamente estables aparte), datos del bloque visto,
    tabla de bloques (N filas de menor FS y el aviso), resultados desfasados o sin bloques; `FAVOURABLE_NAMES` y el
    panel de detalle.
  - Tests primero: el caso (a) de la captura 131; las fuerzas favorables con nombre; la tabla con N filas; un
    probabilístico (muestreo, semilla, estables aparte); un resultado desfasado lo dice.
  - Hecho cuando: `test_report_validation` y esa parte de `test_report_api` están en verde.

- [x] **T8** Guardar el HTML — RF-9, RF-15, RF-17
  - Hace: `report_save` (HTML, ruta no ASCII) y el mensaje `report.not_written`.
  - Tests primero: se guarda y se relee; una carpeta como destino da el error con su motivo.
  - Hecho cuando: `test_report_api` está en verde.

- [x] **T9** La geometría 3D — RF-12, RF-15, RF-17
  - Hace: `api/geometry_export.py` (piezas, DXF R12, OBJ), `api/ops/geometry.py`; extra `[test]` con ezdxf.
  - Tests primero (`test_geometry_export.py`): capas con nombre; vértices del DXF releído con ezdxf a 1e-6 m; OBJ;
    imperial; todos los de la tabla; bulones y freática; error de escritura.
  - Hecho cuando: `test_geometry_export` y la suite están en verde.

## Ventana

- [x] **T10** La paginación — RF-2, RF-3, RF-8, RF-9
  - Hace: `gui/report/pages.py` (documento, cabecera, pie, marca de agua, dos pasadas del índice, página de un
    ancla, búsqueda, PDF, impresión).
  - Tests primero (`test_report_window.py`): el PDF se abre con `QPdfDocument` con las páginas del documento; el
    tamaño de página y los saltos cambian las páginas; la búsqueda da su página.
  - Hecho cuando: esa parte de `test_report_window` está en verde.

- [x] **T11** El resumen del proyecto y las órdenes — RF-1, RF-2, RF-3, RF-12, RF-13
  - Hace: `gui/report/summary_dialog.py`; órdenes en `actions.py`, `inventory.py` y `main_window.py` con sus grises;
    autor y empresa por defecto en `app.py`.
  - Tests primero: las cuatro órdenes en «File» y en el buscador; el diálogo cambia el modelo en un paso;
    «Defaults…» los lleva a un proyecto nuevo; grises con su motivo.
  - Hecho cuando: esa parte de `test_report_window` está en verde.

- [x] **T12** La ventana del informe — RF-3, RF-4, RF-8, RF-9, RF-15, RF-16, RF-18
  - Hace: `gui/report/window.py` (vista previa, índice, búsqueda, casillas y opciones, figuras con fondo claro,
    comentarios, exportar PDF y HTML, imprimir, error de escritura).
  - Tests primero: abre con páginas; un clic en el índice va a su página; una casilla cambia el modelo y el
    documento; una figura entra; el PDF y el HTML se escriben; un destino imposible lo dice y la vista sigue.
  - Hecho cuando: esa parte de `test_report_window` está en verde.

- [x] **T13** Imprimir una vista y exportar la geometría desde la ventana — RF-12, RF-13, RF-14
  - Hace: `gui/report/printing.py`; `do_print`, `do_export_geometry` en la ventana; `questions` para los ficheros y la
    vista previa.
  - Tests primero: imprimir la vista activa a PDF con el pie; exportar la geometría con la ruta sustituida.
  - Hecho cuando: `test_report_window` y la suite están en verde.

## Cierre

- [x] **T14** Textos, rendimiento y validación final — todos
  - Hace: `i18n/es_report.py` completo y `test_i18n`; `test_report_timing.py` (`TIMED`, < 3 s); capturas offscreen en
    los dos idiomas y temas a 1366×768; DXF abierto o releído; roadmap; informe de validación (RF → test →
    resultado) en este archivo.
  - Hecho cuando: la suite entera está en verde y el informe está escrito; el paso a `spec/completed/` espera el OK
    de la propietaria a la demostración.

## Informe de validación (2026-12-13)

Suite con la `v0.1.5` de OGR-CoreBlock instalada desde su etiqueta: **Passed: 968  Failed: 1  Skipped: 1** en la corrida
completa; el fallo era `test_window` (fijaba el menú «File» sin las cuatro órdenes nuevas), corregido y en verde solo.
Los tests de tiempos pasaron, también los tres que suelen ir al límite en esta máquina.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | `test_report_model` (sección, formato 15); `test_report_api::test_the_summary_changes_in_one_step_that_undoes`, `test_a_new_project_has_its_date_and_the_author_and_company_of_the_user`; `test_report_window::test_the_summary_dialog_applies_one_step_and_its_defaults_go_to_a_new_project` | verde |
| RF-2 | `test_report_api::test_the_cover_without_a_title_takes_the_name_and_the_summary_goes_on_it`; `test_report_window::test_a_view_is_printed_with_the_summary_at_its_foot` | verde |
| RF-3 | `test_report_window::test_the_report_window_shows_the_pages_and_its_contents_go_to_them`, `test_the_search_gives_the_page_of_the_text`, `test_the_orders_are_in_the_file_menu_and_say_why_they_are_grey` | verde |
| RF-4 | `test_report_api::test_each_box_hides_its_section_and_the_table_of_contents_follows`, `test_the_water_the_loads_and_the_support_appear_with_their_values` | verde |
| RF-5 | `test_report_api::test_the_filter_the_mode_filter_and_the_scaling_used_are_written`, `test_a_probabilistic_report_says_the_sampling_and_keeps_the_stable_ones_apart`; `test_report_validation::test_the_data_of_the_model_with_their_units` | verde |
| RF-6 | `test_report_validation::test_the_data_of_the_model_with_their_units`, `test_an_imperial_project_writes_the_data_converted` | verde |
| RF-7 | `test_report_api::test_the_favourable_forces_are_named_in_the_results`, `test_a_probabilistic_report_says_the_sampling_and_keeps_the_stable_ones_apart` | verde |
| RF-8 | `test_report_api::test_every_option_moves_the_report`, `test_figures_go_in_their_section_with_their_caption`; `test_report_window::test_the_size_of_the_page_and_the_breaks_change_the_pages`, `test_a_figure_goes_in_the_report`, `test_a_box_of_the_report_window_changes_the_project_in_one_step_and_the_report` (marca de agua) | verde |
| RF-9 | `test_report_window::test_the_pdf_is_read_back_with_the_pages_of_the_document`, `test_the_pdf_and_the_html_are_written_and_a_bad_path_keeps_the_report` (PDF, HTML, impresión); `test_report_api::test_the_html_is_saved_and_a_path_that_cannot_be_written_says_why` | verde |
| RF-10 | `test_report_api::test_the_translator_gives_the_spanish_without_changing_the_language`, `test_the_report_in_spanish_while_the_window_is_in_english`; `test_report_window::test_the_report_in_spanish` | verde |
| RF-11 | (spec 010) `test_views_export`, `test_views_api`; (spec 014) `test_charts_api` | verde |
| RF-12 | `test_geometry_export` (5 tests: DXF releído con ezdxf, imperial, OBJ, tabla con bulones y freática, errores); `test_report_window::test_the_geometry_is_exported_from_the_window` | verde |
| RF-13 | `test_report_window::test_a_view_is_printed_with_the_summary_at_its_foot` | verde |
| RF-14 | (spec 010) copia de la vista; `test_report_window::test_the_copy_of_a_view_is_that_of_spec_010` | verde |
| RF-15 | `test_report_api::test_the_html_is_saved_and_a_path_that_cannot_be_written_says_why`; `test_report_window::test_the_pdf_and_the_html_are_written_and_a_bad_path_keeps_the_report`, `test_the_geometry_is_exported_from_the_window`; `test_geometry_export::test_what_cannot_be_exported_says_why` | verde |
| RF-16 | La generación va por `run_task` (en línea sin pantalla, como el resto de cálculos); `test_report_window` la ejercita. Sin test de Cancelar con pantalla (el mismo hueco que los demás procesos largos) | verde, con ese hueco |
| RF-17 | `test_api::test_the_table_has_every_operation_of_spec_001`; los tests de API de arriba | verde |
| RF-18 | `test_report_api::test_the_options_change_in_one_step_that_undoes`; `test_report_window::test_a_box_of_the_report_window_changes_the_project_in_one_step_and_the_report` | verde |

No funcionales: (a) captura 131 en `test_report_validation::test_the_results_summary_of_capture_131`; (a') datos
de entrada métricos e imperiales; (b) DXF releído con ezdxf a 1e-6 m y 1e-6 ft, OBJ; (c) PDF releído con `QPdfDocument`;
rendimiento `test_report_timing` (≈ 0,05 s el HTML y la paginación, límite 3 s); `test_i18n` en verde con `es_report`.
No hay programa de CAD libre en esta máquina: el DXF se releyó con ezdxf (`recover` sin errores ni arreglos), como
permite el criterio de finalización.

Capturas offscreen a 1366×768, en inglés y español, tema claro y oscuro (ventana del informe, diálogo del resumen,
menú «Archivo»), con `QT_QPA_FONTDIR`; el PDF del proyecto por defecto renderizado página a página. Lista UX:

- [x] La acción está en un menú y en el buscador de órdenes («Archivo»: las cuatro órdenes nuevas).
- [x] Lo deshabilitado dice por qué («Exportar geometría 3D…» sin resultados al día).
- [x] Colores y estados: el informe no colorea bloques; las figuras son las vistas con sus colores y letras.
- [x] Cada número lleva su unidad o criterio (RF-6, test a').
- [x] Cambiar un dato recalcula y redibuja: cada opción rehace el informe; «Actualizar» lo rehace tras cambiar el modelo.
- [x] Las entradas numéricas seleccionan al entrar y validan en línea (las filas de la tabla, caja de enteros con su rango).
- [x] Escape cierra solo el editor activo; todo se deshace (resumen y opciones, un paso cada uno).
- [x] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro (las figuras salen con fondo claro).
- [x] Ningún nombre del programa de referencia (regla 9; `test_rules`).

Revisión de los ficheros generados (2026-12-13, a petición de la propietaria): PDF en inglés y español con figuras,
HTML, DXF, OBJ y PDF de una vista impresa, de un proyecto con agua, sismo, malla de bulones y gunita, renderizados
página a página y el DXF dibujado en 3D. Se arregló:

1. Un trozo de la figura siguiente asomaba al pie de la página y el título «Figuras» quedaba solo al pie: la
   paginación lleva a la página siguiente una imagen que cruzaría el pie y un título que se quedaría solo
   (`test_a_picture_and_its_heading_are_never_cut_at_the_foot_of_a_page`).
2. Los pies de figura salían en el idioma de la ventana, no en el del informe («Figura 1. All Analyses»).
3. En español el nombre de la rotura iba con mayúscula dentro de la frase («análisis de Cuña»).
4. La tabla de los bloques de vuelco (14 columnas) cortaba las palabras de sus títulos: va en letra menor.
5. El DXF y el OBJ no separaban las juntas de los bloques de vuelco: van en capas `_FRONT`, `_REAR` y `_BASE`.

Suite tras la revisión: Passed: 966  Failed: 2. `test_charts_window` se cortó con un fallo de acceso a memoria con la
CPU al 90 % y pasa entero solo; `test_toppling_timing` (400 ms) falla también con los cambios guardados en `git stash`
(entorno, ya anotado en la spec 015).

Lo que quedaba, arreglado a petición de la propietaria (2026-12-13; decisiones 13–15 de la spec):

1. Las figuras se capturan en el idioma del informe (decisión 15;
   `test_the_figures_are_taken_in_the_language_of_the_report`). Las gráficas guardan los textos con los que se
   calcularon.
2. El DXF y el OBJ pueden poner las roturas una al lado de otra a lo largo de la cresta, cada una con su talud
   (decisión 13; `test_the_failures_side_by_side_do_not_overlap_and_keep_their_shape`); la ventana lo propone por
   defecto.
3. «Número de bloques 9» sin decimales y el resto de redondeo (4e-14 kN/m) escrito 0.00 (decisión 14;
   `test_a_count_has_no_decimals_and_a_rest_of_rounding_is_zero`).
4. Los bloques de vuelco que pasan de la cresta (z = +0,6 m) no son un error: la spec 006 (RF-6, Goodman y Bray 1976)
   genera bloques **rectangulares** de ancho el espaciado, con la base perpendicular a la junta; la altura de un bloque
   detrás de la cresta se mide en su eje, y sus esquinas quedan ± (espaciado/2)·sen(90° − buzamiento) por encima y
   por debajo de la cara superior: 1,2 · sen 30° = 0,6 m con el espaciado de 2,4 m y la junta de 60°. Es la misma forma
   que dibuja el programa de referencia (captura 124).
5. Al revisar las figuras en español salió el eje «Up» de la vista 3D escrito «Subir»: el botón «Up» de las columnas
   (spec 010) tenía esa clave y su español pisaba el de OGR-CoreBlock («Arriba»). El botón pasa a «Move Up» /
   «Move Down» (siguen siendo «Subir» y «Bajar»).
6. Sigue el parpadeo de un instante al capturar figuras con el tema oscuro o en otro idioma (decisiones 10 y 15).
7. Anomalía avisada (regla 6, decisión 12): el panel de detalle de la spec 010 escribía «passive support»,
   «shotcrete» y «active bolts» sin traducir; se arregló dentro del RF-7 con la tabla `FAVOURABLE_NAMES`.

Suite tras estos arreglos: **Passed: 971  Failed: 2  Skipped: 1**; los dos son tests de tiempos que fallan igual en
`main` limpio (`git stash`): el histograma de 30 000 valores (326 ms, límite 300) y el vuelco de 10 juntas (400 ms).

Veredicto: **completa**. La propietaria dio el OK el 2026-12-13: la spec pasa a `spec/completed/` y el roadmap la
marca «Hecho».
