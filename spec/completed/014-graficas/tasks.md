# Tareas 014 — Gráficas

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la suite en verde.
La propietaria pidió hacerlas todas en una vez (2026-12-12).

Suite con la `v0.1.2` de OGR-CoreBlock instalada desde su etiqueta:
`$env:QT_QPA_PLATFORM='offscreen'; .venv\Scripts\python tests\_runner.py`.

## Núcleo (sin Qt)

- [x] **T1** Variables y valores — RF-6, RF-7, RF-8, RF-13
  - Hace: `core/charts/variables.py` (`Variable`, `chart_variables`, `values` con NaN, ∞ y tope).
  - Tests primero (`test_charts_core.py`): las variables de cada rotura son las columnas numéricas del catálogo sin
    identificador ni textos, con las muestreadas en probabilístico; el FS estable es ∞ y el vuelco en su tope también;
    con tope, `min(valor, tope)`; una fila sin el dato es NaN; una variable desconocida es un error por su ruta.
  - Hecho cuando: esa parte de `test_charts_core` está en verde.

- [x] **T2** Reglas, regresión y ajuste — RF-4, RF-8, RF-9, RF-11
  - Hace: `core/charts/rules.py` (`Rule`, `read_rule`, `matches`), `core/charts/statistics.py` (`regression`,
    `chosen_fit`, `fit_curve`, `input_curve`); mensajes `charts.*`.
  - Tests primero: cada operador y el rango; varias reglas a la vez; NaN no cumple; regla mala por su ruta; regresión de
    los 5 puntos (β 0,9, α 1,3, r 0,9) y x constantes; el ajuste con filtro elige la menor D de las marcadas, sin
    candidatas válidas no hay ajuste; el área de la curva en la escala de las barras.
  - Hecho cuando: `test_charts_core` está en verde.

## API

- [x] **T3** Histograma — RF-5–RF-10, RF-13, RF-14, RF-18
  - Hace: `api/ops/charts.py` (`chart_variables`, `chart_histogram`, `TEXTS`); registro en `OPERATIONS`.
  - Tests primero (`test_charts_api.py`): las variables con unidad; histograma determinista y probabilístico; filtro y
    nota; infinitos y nota; tope; sin valor y nota; constante (una barra, sin ajuste); pie con estadísticas, ajuste y
    probabilidades del resultado entero; distribución de entrada y su motivo; resaltado y la leyenda vacía; el modelo y
    el historial no cambian.
  - Hecho cuando: esa parte de `test_charts_api` está en verde.

- [x] **T4** Dispersión y acumulada — RF-4–RF-7, RF-11–RF-13
  - Hace: `chart_scatter`, `chart_cumulative`.
  - Tests primero: puntos finitos en las dos variables y los excluidos en la nota; regresión escrita; resaltado; la
    acumulada termina en 1 y es la del núcleo; rechazada en determinista con su motivo.
  - Hecho cuando: esa parte de `test_charts_api` está en verde.

- [x] **T5** Banco, tabla y exportación — RF-3, RF-15, RF-16, RF-18
  - Hace: `chart_bench`, `chart_table`, `chart_export` (también para la sensibilidad).
  - Tests primero: cada tipo por ángulo y por celda contra `bench_table` (1e-12); huecos y marcadores huecos; la anchura
    de berma y el umbral; el vuelco solo con tres tipos; sin banco, el motivo; la tabla de cada tipo con unidades;
    CSV y `.xlsx` releídos; la de sensibilidad igual que `sensitivity_table`.
  - Hecho cuando: `test_charts_api` está en verde.

- [x] **T6** Validación — NFR (a)–(e)
  - Hace: `test_charts_validation.py` con los casos de la tabla del plan.
  - Hecho cuando: los casos están dentro de su tolerancia (los del tutorial 6 se saltan sin `../Referencias/`).

## Ventana

- [x] **T7** Opciones y figura — RF-2, RF-6, RF-14
  - Hace: `gui/charts/options.py` (`ChartOptions`, `PALETTES`, `apply_options`, `OptionsPanel`), `gui/charts/figure.py`
    (`ChartFigure`: histograma, dispersión, acumulada y curvas; dato al pasar el ratón; imagen).
  - Tests primero (`test_charts_window.py`): cada tipo se dibuja; cada opción cambia el dibujo (regla 7); logarítmica
    gris con valores ≤ 0 y etiquetas grises con más de 200 puntos, con su motivo; mínimo ≥ máximo rechazado; el dato
    del punto o la barra más cercana; colores del tema.
  - Hecho cuando: esa parte de `test_charts_window` está en verde.

- [x] **T8** Pestaña, órdenes y controlador — RF-1, RF-3, RF-5, RF-12, RF-15
  - Hace: `gui/charts/tab.py` (`ChartTab`); acciones nuevas en `gui/actions.py` e inventario; el controlador abre,
    sustituye, recalcula y cierra; la imagen activa; los motivos de gris; copiar, exportar, encuadrar y cerrar para
    cualquier gráfica.
  - Tests primero: órdenes grises con su motivo y en el buscador; la acumulada gris en determinista; la pestaña con su
    título y la sustitución; copiar datos e imagen; exportar con la pregunta contestada; recalcular tras calcular y
    desfasada; cambio de idioma con las opciones.
  - Hecho cuando: esa parte de `test_charts_window` y la suite están en verde.

- [x] **T9** Diálogos — RF-1, RF-4, RF-8–RF-12, RF-15
  - Hace: `gui/charts/dialogs.py` (`ChartEditor` por tipo con `EditorDialog`), «Cambiar los datos» de las gráficas.
  - Tests primero: cada diálogo da su petición; el tope solo con el FS; la distribución de entrada gris con su motivo;
    el tipo de banco del vuelco; la tabla de reglas y su motivo; Aceptar abre la gráfica; «Cambiar los datos» reabre
    con lo pedido.
  - Hecho cuando: esa parte de `test_charts_window` está en verde.

- [x] **T10** La sensibilidad con el panel — RF-17
  - Hace: `SensitivityTab` con `OptionsPanel`; `SensitivityChart` aplica las opciones.
  - Tests primero: el panel en la pestaña de sensibilidad; una opción cambia su dibujo; sus acciones siguen igual.
  - Hecho cuando: `test_sensitivity_window` y esa parte de `test_charts_window` están en verde.

- [x] **T11** Textos y rendimiento — RF-1–RF-18, NFR
  - Hace: `i18n/es_charts.py`, `test_i18n` con los textos de la API; `test_charts_timing.py` (`TIMED`).
  - Hecho cuando: `test_i18n`, la regla 9 y `test_charts_timing` están en verde.

- [x] **T12** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde, la lista UX de la spec está marcada con capturas en los dos idiomas y
    los dos temas, y la suite entera pasa.

## Validación (2026-12-12)

Suite entera con la `v0.1.2` de OGR-CoreBlock instalada desde su etiqueta: **Passed: 872, Failed: 0, Skipped: 1** (el
salto de antes de esta spec), con los 20 tests de tiempos.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | `test_charts_window`: `test_every_order_is_in_a_menu…`, `test_a_histogram_opens_in_its_tab_and_a_new_one_takes_its_place`; `test_views_window` (orden del menú) | ok |
| RF-2 | `test_charts_window`: `test_every_option_changes_the_drawing` (regla 7), `test_what_cannot_apply_is_grey_with_its_reason`, `test_the_orders_of_a_chart_of_the_results` («Opciones de la gráfica») | ok |
| RF-3 | `test_charts_window`: `test_the_orders_of_a_chart_of_the_results`; `test_charts_api`: `test_the_table_of_each_chart`, `test_the_export_to_csv_and_to_excel` | ok |
| RF-4 | `test_charts_core`: reglas; `test_charts_api`: `test_the_highlight_of_the_rows_that_meet_the_rules`; `test_charts_window`: `test_the_highlight_and_the_curves_of_a_histogram`, `test_a_scatter_plot_its_highlight…`, `test_the_histogram_dialog_gives_its_request` | ok |
| RF-5 | `test_charts_api`: `test_the_filter_applied_and_its_note`, `test_the_probabilities_are_those_of_the_whole_result`; `test_charts_window`: `test_the_filter_is_said…` | ok |
| RF-6 | `test_charts_core`: `test_the_cap_takes_the_infinite_and_the_large_factors`, `test_the_toppling_at_its_limit_is_stable`; `test_charts_api`: `test_the_stable_blocks_are_said_and_the_cap_takes_them`; `test_charts_validation` | ok |
| RF-7 | `test_charts_api`: `test_a_value_the_rows_lack_is_said`, `test_the_scatter_plot_leaves_out_the_rows_without_both_values` | ok |
| RF-8 | `test_charts_core`: variables y ajuste; `test_charts_api`: `test_a_deterministic_histogram…`, `test_the_fit_and_the_probabilities…`, `test_a_constant_variable_has_one_bar_and_no_fit` | ok |
| RF-9 | `test_charts_api`: `test_the_fit_and_the_probabilities…`, `test_the_statistics_at_the_foot_are_those_of_the_values_exported`; `test_charts_validation` | ok |
| RF-10 | `test_charts_api`: `test_the_input_distribution_of_a_datum_sampled`; `test_charts_window`: `test_the_histogram_dialog_gives_its_request` | ok |
| RF-11 | `test_charts_core`: `test_the_regression_of_five_points_by_hand`; `test_charts_api`: `test_the_scatter_plot_and_its_regression` | ok |
| RF-12 | `test_charts_api`: `test_the_cumulative_plot_only_of_a_probabilistic_result`; `test_charts_window`: gris en determinista, `test_the_cumulative_and_the_bench_in_a_probabilistic_analysis` | ok |
| RF-13 | `test_charts_api`: `test_a_deterministic_histogram_of_the_combinations`, `test_the_scatter_plot_and_its_regression` (tutorial 1, determinista) | ok |
| RF-14 | `test_charts_window`: `test_a_histogram_is_drawn_with_its_bars_its_design_line_and_its_foot`; `test_charts_api` (`design_fs`) | ok |
| RF-15 | `test_charts_api`: `test_the_charts_of_the_bench_are_the_cells_of_its_tables`, `test_the_bench_of_the_toppling_and_without_bench`; `test_charts_window`: `test_the_cumulative_and_the_bench_curves`, diálogo del banco | ok |
| RF-16 | `test_charts_api`: `test_the_charts_of_the_bench_are_the_cells_of_its_tables` (anchura y umbral) | ok |
| RF-17 | `test_charts_window`: `test_the_sensitivity_chart_has_the_panel_of_options`; `test_sensitivity_window` | ok |
| RF-18 | `test_charts_api` (todas las operaciones sin ventana); `test_api`: la tabla de operaciones | ok |

Validación numérica: (a) `test_the_statistics_at_the_foot_are_those_of_the_values_exported`; (b) y (c)
`test_charts_validation` (tutorial 6 por lotes, captura 162: media 1,3523, desviación 4,3512, mínimo 0,5903, máximo
100, deslizamiento 0,6304, rotura 0,3433, índice lognormal −0,5857, centros 2,2471 … 98,3432, 1621 en el primer
intervalo y la lognormal; y sin tope con infinitos); (d) `test_the_charts_of_the_bench_are_the_cells_of_its_tables`
(identidad con `bench_table`); (e) `test_the_regression_of_five_points_by_hand`. Rendimiento (`test_charts_timing`):
histograma de 30 000 valores con ajuste y resaltado ≈ 150 ms (< 300) y dispersión de 30 000 puntos con regresión ≈
130 ms (< 500).

Lista UX, mirando la ventana (capturas offscreen a 1366×768 del tutorial 5 probabilístico con 80 muestras y diseño de
banco de 60° a 90°, en inglés y español, claro y oscuro: histograma con ajuste, tope y resaltado; dispersión con
regresión y resaltado; acumulada; anchura mínima de berma; probabilidad de rotura por celda; diálogo del histograma):
las cuatro órdenes están en «Resultados» y en el buscador; lo gris dice por qué (acumulada en determinista, banco sin
diseño, logarítmica con valores ≤ 0, etiquetas con más de 200 datos, tope sin FS, distribución de entrada sin
distribución, tipos de banco del vuelco); cada serie tiene color y marcador, el resaltado además trama o marcador; cada
eje lleva su unidad y el pie su criterio (FS < 1, umbral, resultado entero); la gráfica se recalcula tras cada cálculo
o dice que está desfasada; las entradas seleccionan al entrar y validan en línea; Escape cierra solo el diálogo y la
gráfica no cambia el modelo (nada que deshacer); se lee entera en los dos idiomas y temas; ningún nombre del programa
de referencia (regla 9 en verde).

Anomalía apuntada (regla 6): `histogram` de OGR-CoreBlock 010 lanza `ValueError` de NumPy con valores iguales salvo en
la última cifra (dos cuñas que empatan a 1e-15). Se avisa a OGR-CoreBlock en
`../../Promps/2026_12_12_suprablock_avisa_coreblock_histograma_de_valores_casi_iguales.md`; aquí una salvaguarda local
(`api/ops/charts.py`, `_histogram`) la evita hasta que el núcleo la resuelva.

OGR-CoreBlock lo arregla en su `v0.1.5` (cambio del 2026-12-12 de su spec 010): un rango que NumPy no puede partir
se abre media unidad por cada lado, como hacía la salvaguarda. Se fija la `v0.1.5` y se quita la salvaguarda en el
mismo commit (2026-12-12); `test_the_histogram_of_the_wedges_of_tutorial_6` lo sigue cubriendo.

OK de la propietaria a la demostración el 2026-12-12: la carpeta pasa a `spec/completed/` y el roadmap la marca «Hecho».
