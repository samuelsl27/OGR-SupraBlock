# Plan 014 — Gráficas

Sin código. Cada apartado dice qué RF cubre. Paso 0 (regla 10) hecho el 2026-12-12: las dependencias duras (C-010,
S-010 a S-013) están hechas con la `v0.1.2` de OGR-CoreBlock fijada; la spec se reevaluó ese día (decisiones 1–12 de
la spec).

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un paquete `core/charts/` sin Qt** con lo que es regla: qué variables se pueden dibujar de un resultado (las columnas numéricas del catálogo de la spec 010 y las muestreadas de la 012), sus valores por fila (NaN sin valor, ∞ estable, el tope), las reglas del resaltado, la regresión y la elección del ajuste entre las candidatas. La estadística (histograma, acumulada, estadísticos, ajuste, densidades) es de OGR-CoreBlock 010. | Calcular en la ventana: la API, la exportación y la spec 017 no lo tendrían y nada se probaría sin Qt. Reescribir el histograma o el ajuste: ya están validados en el núcleo (AGENTS.md: lo común se pide al núcleo). | RF-4–RF-13, RF-18 |
| **Las operaciones de la API dan la gráfica entera** (`chart_histogram`, `chart_scatter`, `chart_cumulative`, `chart_bench`): barras, puntos o curvas en las unidades del proyecto, el título, los ejes con su unidad, el pie, las notas y lo pedido (`request`); `chart_table` y `chart_export` la escriben como tabla, también la de sensibilidad. La ventana solo dibuja. | Que la API dé valores internos y la ventana convierta (como la sensibilidad, spec 011): la tabla y la exportación tendrían que convertir otra vez y las gráficas nuevas son baratas de recalcular (< 300 ms). | RF-3, RF-8–RF-16, RF-18 |
| **Se calcula en unidades internas y se convierte al final**: el histograma, el ajuste y la distribución de entrada se calculan con los valores internos; las curvas en la escala de las barras (densidad × n × ancho, o × ancho en frecuencia relativa) no dependen de la unidad; solo los bordes y las abscisas se convierten. | Convertir antes: la densidad cambiaría con la unidad y la distribución de entrada (interna) no casaría. | RF-8, RF-10 |
| **El FS como variable es `factor` de la spec 012**: ∞ si es estable sin límite o si el vuelco llega a su tope; con el tope, `min(valor, tope)` como `summary(cap=…)`. Las estadísticas y las probabilidades del pie salen de `value_statistics` y de `summary` de la spec 012 (la de las filas filtradas y la del resultado entero). | Otra regla para el FS de las gráficas: el pie y el resumen de la 012 podrían discrepar. | RF-6, RF-9 |
| **El ajuste elige entre las D del núcleo**: `best_fit` da el estadístico de Kolmogorov-Smirnov de las siete candidatas; con un filtro se toma la menor D de las marcadas que tenga valor; la curva es `distribution_density` con la media, la desviación y los límites de la muestra. | Ajustar aquí: duplicaría el núcleo (decisión 3 de la spec). | RF-8, RF-9 |
| **La distribución de entrada sale del modelo actual**: la variable muestreada con una sola columna y distribución (`random_variables`), su densidad con su media; una orientación de Fisher no tiene una densidad de su buzamiento solo: la opción queda gris con el motivo. | Guardar las distribuciones en el resultado: el resultado es del modelo actual (la gráfica solo se calcula con resultados actuales) y ya están en el modelo. | RF-10 |
| **Resaltado por filas**: cada regla se evalúa sobre su variable en cada fila filtrada (NaN no cumple); todas a la vez; el histograma cuenta los resaltados por intervalo con los mismos bordes y los dibuja apilados encima; la dispersión, con otro color y otro marcador. Las reglas se escriben en el título con la unidad del proyecto. | Reglas sobre la variable dibujada solamente: la historia H2 pide «FS < 1» en la dispersión del FS frente a la fricción, y la referencia deja elegir la variable de cada regla. | RF-4 |
| **Regresión por mínimos cuadrados** (β = Sxy/Sxx, α = ȳ − βx̄, r = Sxy/√(SxxSyy); cualquier texto de estadística, p. ej. Montgomery y Runger, *Applied Statistics and Probability for Engineers*, cap. 11) en `core/charts/`, con los puntos finitos en las dos variables. Sin recta si los x son todos iguales (se dice). | `numpy.polyfit`: no da r y su aviso con x constantes no es un mensaje del programa. | RF-11 |
| **Gráficas del banco desde `bench_table`**: cada punto es la celda de la tabla de la spec 013 (por ángulo, o por celda para cada ángulo, una curva por ángulo); «no aplicable» deja hueco; las celdas con menos de 30 bloques válidos del segundo análisis llevan marcador hueco; la anchura mínima lleva la anchura de berma de cada ángulo y el umbral en el título. | Releer los recuentos del resultado: la gráfica y la tabla de la 013 podrían separarse; así son idénticas por construcción (NFR d). | RF-15, RF-16 |
| **Una pieza de gráfica en `gui/charts/`**: `ChartFigure` (matplotlib, como la de sensibilidad: colores del tema, punto decimal, dato al pasar el ratón en la barra de estado y en la ayuda emergente), `ChartOptions` y su `OptionsPanel` (RF-2), `ChartTab` (barra con las acciones de la ventana, panel de opciones a la izquierda, figura y nota). La gráfica de sensibilidad lleva el mismo panel y aplica las mismas opciones (`apply_options`). | `ogr_ui.xy_chart`: ventana aparte, sin opciones. Pedir la pieza a OGR-GUI: ningún otro programa la ha pedido aún (si llega, se mueve allí). | RF-1–RF-3, RF-14, RF-17 |
| **Opciones**: leyenda, etiquetas (≤ 200 puntos o barras; si no, gris con su motivo), marcadores y su tamaño, rejilla, datos al pasar el ratón, paleta (Okabe e Ito, la de las vistas; alto contraste; grises), mínimo y máximo de cada eje (vacíos = automáticos), logarítmica (gris si hay valores ≤ 0 en el eje) e inversión de cada eje, e intercambiar ejes. Viven en el estado de la vista de la ventana, por pestaña (decisión 6 de la spec). | Guardarlas en el proyecto: cambiaría el formato sin que la spec lo pida. | RF-2, RF-17 |
| **Una pestaña por tipo y rotura**: clave `chart:histogram:wedge`…; una gráfica nueva de la misma clave ocupa su pestaña. El estado de la vista guarda, por clave, lo pedido y las opciones; tras cada cálculo la ventana pide otra vez cada gráfica; si la API la rechaza (resultado desfasado, variable que ya no existe) se queda la última con su motivo en la nota y en el título. Al rehacer la ventana (idioma, tema) se vuelven a abrir. | Una pestaña por gráfica pedida: se llenaría de pestañas al probar variables. | RF-1, casos límite |
| **Un diálogo por tipo con `EditorDialog` de OGR-CoreBlock 016** (`gui/charts/dialogs.py`): rotura (las que tienen resultados del modelo actual; la acumulada, solo las probabilísticas; el banco, solo las que lo tienen), variable o variables (texto traducido, clave en `itemData`), intervalos, frecuencia relativa, ajuste con su filtro (siete casillas), distribución de entrada, tope del FS, recta de regresión, tipo de gráfica de banco, y la tabla de reglas (variable, operador, valor y valor superior del rango con `ValueBox` en la unidad del usuario). Aceptar gris con su motivo mientras algo no vale. | Diálogos modales hechos a mano: los editores comunes ya cumplen B8 (seleccionar al entrar, Escape, validación en línea). | RF-1, RF-4, RF-8–RF-12, RF-15 |
| **Órdenes**: «Histogram…», «Scatter Plot…», «Cumulative Plot…», «Bench Design Chart…» y «Chart Options» (casilla) en «Resultados», tras «Stereonet»; las seis de la gráfica de la spec 011 pasan a valer para cualquier gráfica («Solo en la pestaña de una gráfica»). La barra de la pestaña y su menú contextual usan las mismas `QAction`. El inventario: `chart_histogram`, `chart_scatter`, `chart_cumulative`, `chart_bench`, `chart_table`, `chart_export`; «Change Chart Data…» pasa a solo de la ventana (reabre el diálogo de la gráfica, cuyo cálculo es una de esas operaciones). | Un menú «Gráficas» nuevo: cambiaría el orden de menús de la spec 001 por cuatro órdenes. | RF-1–RF-3, RF-12, RF-15 |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}` (el núcleo no importa Qt):

- `ogr_suprablock/core/charts/__init__.py`
- `ogr_suprablock/core/charts/variables.py` — `Variable`, `chart_variables(analysis, data)`, `values(analysis, data,
  rows, key, ctx, cap)`. RF-6–RF-8, RF-13.
- `ogr_suprablock/core/charts/rules.py` — `Rule`, `OPERATORS`, `read_rule`, `matches(rules, columns)`. RF-4.
- `ogr_suprablock/core/charts/statistics.py` — `regression(x, y)`, `chosen_fit(values, candidates)`,
  `fit_curve`, `input_curve`, `CANDIDATES`. RF-8–RF-11.
- `ogr_suprablock/core/messages.py` — mensajes `charts.*` (sin valores, variable desconocida, regla mala, no
  probabilístico, sin banco, no aplicable al vuelco).
- `ogr_suprablock/api/ops/charts.py` — `chart_variables`, `chart_histogram`, `chart_scatter`, `chart_cumulative`,
  `chart_bench`, `chart_table`, `chart_export`, `TEXTS`; `api/ops/__init__.py` las registra. RF-3–RF-16, RF-18.
- `ogr_suprablock/gui/charts/__init__.py`, `options.py` (`ChartOptions`, `PALETTES`, `OptionsPanel`,
  `apply_options`), `figure.py` (`ChartFigure`), `tab.py` (`ChartTab`), `dialogs.py` (`ChartEditor`). RF-1–RF-4,
  RF-8–RF-17.
- `ogr_suprablock/gui/sensitivity/chart.py` — el panel de opciones y `apply_options`. RF-17.
- `ogr_suprablock/gui/views/controller.py` — abrir, sustituir, recalcular y cerrar las pestañas; su estado al rehacer
  la ventana; la imagen activa. `gui/views/common.py` — títulos de las pestañas. `gui/main_window.py` — órdenes,
  motivos, diálogos, copiar y exportar; `gui/actions.py`, `gui/inventory.py`.
- `ogr_suprablock/i18n/es_charts.py` — textos nuevos; `i18n/__init__.py` lo añade.

## Modelo de datos

El formato de proyecto **no cambia** (formato 13): las gráficas y sus opciones viven en la ventana.

Resultado de una gráfica (API, no se guarda), en las unidades del proyecto:

```json
{"kind": "histogram", "analysis": "wedge", "units": "metric_kpa",
 "request": {"analysis": "wedge", "variable": "fs", "bins": 30, "relative": false, "fit": true,
             "candidates": ["normal", "lognormal"], "input_distribution": false, "cap": 100.0,
             "highlight": [{"variable": "fs", "operator": "<", "value": 1.0, "upper": null}]},
 "title": "Histogram of Factor of Safety (Wedge)", "x_label": "Factor of Safety", "y_label": "Frequency",
 "edges": [0.59, …], "heights": [1621, …], "highlighted": [1121, …], "values": [0.59, …],
 "fit": {"name": "Lognormal", "x": […], "y": […]}, "input": null, "design_fs": 1.0,
 "rules": "Factor of Safety < 1", "highlight_count": 1121,
 "footer": ["Sample: mean = 1.3523, std. dev. = 4.3512, min = 0.5903, max = 100, n = 1634", "…"],
 "notes": ["Factor of safety capped at 100: …"], "model_fingerprint": "…"}
```

- Dispersión: `x`, `y`, `ids`, `highlighted` (booleanos), `regression` (`alpha`, `beta`, `r`, los dos extremos de la
  recta) o null.
- Acumulada: `edges`, `cumulative` (la frecuencia relativa acumulada en cada borde superior, 0 en el primero).
- Banco: `x_label`, `y_label`, `curves` (`label`, `x`, `y` con null en los huecos, `hollow`), `guide` (la anchura de
  berma) o null, `threshold`.
- Reglas en la petición: valores internos; `operator` uno de `<`, `<=`, `>`, `>=`, `range` (`value` ≤ `upper`).

## Validación numérica

| Caso | Fuente | Qué se compara | Tolerancia |
|---|---|---|---|
| (c) Histograma del tutorial 6 | Resultados por lotes del tutorial 6 (`../Referencias/Ejemplos/`, 1634 FS) y su captura 162 | Con tope 100: media 1,3523, desviación 4,3512, mínimo 0,5903, máximo 100, deslizamiento 0,6304, rotura 0,3433, índice lognormal −0,5857; centros 2,2471, 5,5608, 8,8744 … 98,3432; 1621 en el primer intervalo | 5e-5 (cuatro decimales); exacto el recuento |
| (b) Ajuste del tutorial 6 | Captura 162 («best fit = Lognormal distribution») | La distribución elegida con todas las candidatas | exacto |
| (c) Sin tope | Datos construidos con ∞ | Estadísticas de los finitos, nota con el número y la proporción de infinitos | exacto |
| (a) Identidad | Las mismas filas | Media, desviación, mínimo y máximo del pie contra `value_statistics` de los valores exportados de la dispersión; suma de las barras = n | 1e-9 |
| (d) Banco | Spec 013 (`bench_table`), validada contra los tutoriales de banco | Cada punto de cada gráfica contra su celda de la tabla | 1e-12 |
| (e) Regresión | Mínimos cuadrados a mano, 5 puntos (1,2), (2,3), (3,5), (4,4), (5,6) | β = 0,9, α = 1,3, r = 0,9 | 1e-12 |
| Escala de las curvas | Definición de la densidad | El área bajo la curva de ajuste en la escala de las barras = n × (masa en el rango) | 1e-3 relativo (integración numérica) |

## Estrategia de tests

- Núcleo (sin Qt): `test_charts_core.py` (las variables de cada rotura y las muestreadas, sin identificador ni textos;
  valores con NaN, ∞ y tope; las reglas y su combinación; la regresión a mano y x constantes; el ajuste con filtro y
  sin candidatas).
- API: `test_charts_api.py` (cada operación en determinista y probabilístico; el filtro y su nota; los infinitos y su
  nota; los sin valor; el resaltado y la leyenda vacía; la acumulada rechazada en determinista; el banco y sus tipos
  del vuelco; tabla y exportación CSV y `.xlsx` releída; la tabla de la sensibilidad por `chart_table`; errores por su
  ruta; la gráfica pedida no cambia el modelo ni el historial).
- Validación: `test_charts_validation.py` (los casos de la tabla; los del tutorial 6 se saltan con su motivo si no
  está `../Referencias/`).
- Ventana (offscreen): `test_charts_window.py` (las órdenes grises con su motivo y en el buscador; cada diálogo y su
  motivo de Aceptar gris; la pestaña con su título y la sustitución; cada opción cambia el dibujo —regla 7— y las
  grises con su motivo; el dato al pasar el ratón; copiar datos e imagen, exportar, encuadrar, cambiar los datos y
  cerrar; recalcular tras un cálculo y desfasada; el cambio de idioma con las opciones conservadas; la sensibilidad
  con el panel; textos en español).
- Rendimiento: `test_charts_timing.py` (`TIMED`): histograma de 30 000 valores < 300 ms y dispersión de 30 000 puntos
  < 500 ms, de la API al dibujo.
- Idioma y tema: capturas de la validación en español e inglés, claro y oscuro, a 1366×768; `test_i18n` con
  `es_charts` y los `TEXTS` de la API; la regla 9 sobre los ficheros nuevos.

## Cómo se conecta lo que falta (blandas)

- Specs 015 y 018: sus columnas nuevas del catálogo de la spec 010 aparecen solas en la lista de variables; nada que
  hacer aquí.
- Spec 016: el informe puede pedir `chart_*` y `chart_table`/`chart_export` para sus figuras y tablas.
- Spec 017: expone las seis operaciones por MCP.

## Riesgos

- 30 000 puntos con el dato al pasar el ratón: la búsqueda del más cercano se hace con NumPy sobre los píxeles, no
  punto a punto.
- matplotlib se importa con la primera gráfica, no al arrancar (spec 001: arranque < 3 s).
- Los resultados por lotes del tutorial 6 son de terceros y no se versionan: sus tests se saltan sin ellos, como en
  las specs 012 y 013.
