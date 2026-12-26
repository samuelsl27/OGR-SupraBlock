# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spanish of the charts (spec 014): the messages, the orders, the dialogs, the options, the titles, the notes and the
tables of the charts."""

ES: dict[str, str] = {
    # the messages of the core
    "{path}: the failure «{analysis}» has no variable «{found}» to plot":
        "{path}: la rotura «{analysis}» no tiene la variable «{found}» para dibujar",
    "{path}: the upper value ({found}) cannot be less than the lower one ({low})":
        "{path}: el valor superior ({found}) no puede ser menor que el inferior ({low})",
    "{path}: the number of intervals must be a whole number from 1 to {most}, not {found}":
        "{path}: el número de intervalos debe ser un número entero de 1 a {most}, no {found}",
    "{variable}: no block has a value to plot": "{variable}: ningún bloque tiene un valor que dibujar",
    "{analysis}: the cumulative plot needs a probabilistic result":
        "{analysis}: la gráfica acumulada necesita un resultado probabilístico",
    "{variable} is not a datum sampled with a distribution": "{variable} no es un dato muestreado con distribución",
    "Not in the toppling: its blocks have no backbreak, volume or cells":
        "No en el vuelco: sus bloques no tienen retroexcavación, volumen ni celdas",
    "The bench design has no bench face angle computed": "El diseño de banco no tiene ningún ángulo de cara calculado",
    # the orders (RF-1 to RF-3)
    "Histogram…": "Histograma…",
    "The histogram of a datum or a result of the blocks, with its statistics, the best fit and the highlight of data; "
    "double-click it to see the nearest block":
        "El histograma de un dato o un resultado de los bloques, con sus estadísticas, el mejor ajuste y el resaltado "
        "de datos; doble clic en él para ver el bloque más cercano",
    "Scatter Plot…": "Gráfica de dispersión…",
    "A datum or a result of the blocks against another, with the regression line; double-click it to see "
    "the nearest block":
        "Un dato o un resultado de los bloques frente a otro, con la recta de regresión; doble clic en ella para ver el "
        "bloque más cercano",
    "Cumulative Plot…": "Gráfica acumulada…",
    "The cumulative distribution of a datum or a result of the blocks of a probabilistic analysis; double-click it "
    "to see the nearest block":
        "La distribución acumulada de un dato o un resultado de los bloques de un análisis probabilístico; doble clic "
        "en ella para ver el bloque más cercano",
    "Bench Design Chart…": "Gráfica del diseño de banco…",
    "The results of the bench design against the bench face angle or the backbreak cell":
        "Los resultados del diseño de banco frente al ángulo de cara de banco o la celda de retroexcavación",
    "Chart Options": "Opciones de la gráfica",
    "Show or hide the panel of the options of the charts": "Muestra u oculta el panel de opciones de las gráficas",
    "No analysis forms a block to plot": "Ningún análisis forma un bloque que dibujar",
    "Chart": "Gráfica",
    # the tabs (RF-1)
    "Histogram ({analysis})": "Histograma ({analysis})",
    "Scatter ({analysis})": "Dispersión ({analysis})",
    "Cumulative ({analysis})": "Acumulada ({analysis})",
    "Bench ({analysis})": "Banco ({analysis})",
    "Out of date: {reason}": "Desfasada: {reason}",
    "The chart belongs to results that are no longer those of the model ({reason}): it is computed again when there "
    "are; «Change Chart Data…» chooses other data":
        "La gráfica es de resultados que ya no son los del modelo ({reason}): se calcula otra vez cuando los haya; "
        "«Cambiar los datos de la gráfica…» elige otros datos",
    # the block of a double click (R02-20)
    "The chart is out of date ({reason}): it cannot show a block":
        "La gráfica está desfasada ({reason}): no puede mostrar un bloque",
    "No block of the chart is in view": "Ningún bloque de la gráfica está a la vista",
    # the options (RF-2)
    "Drawing": "Dibujo",
    "Horizontal axis": "Eje horizontal",
    "Vertical axis": "Eje vertical",
    "Show legend": "Mostrar la leyenda",
    "Show data labels": "Mostrar las etiquetas de los datos",
    "Show markers": "Mostrar los marcadores",
    "Marker size:": "Tamaño de los marcadores:",
    "Show grid": "Mostrar la rejilla",
    "Data under the pointer": "Datos bajo el puntero",
    "Colour-blind safe": "Apta para daltonismo",
    "High contrast": "Alto contraste",
    "Greys": "Grises",
    "Logarithmic scale": "Escala logarítmica",
    "Reverse": "Invertir",
    "Swap axes": "Intercambiar los ejes",
    "The minimum of the axis {axis} must be less than its maximum":
        "El mínimo del eje {axis} debe ser menor que su máximo",
    "Not with values ≤ 0 on this axis": "No con valores ≤ 0 en este eje",
    "Not with more than {count} data: they could not be read": "No con más de {count} datos: no se podrían leer",
    "Not with more than {count} values: they would hide the curve": "No con más de {count} valores: taparían la curva",
    "Only in the charts of lines": "Solo en las gráficas de líneas",
    "Not in a histogram: it has no markers": "No en un histograma: no tiene marcadores",
    # the figure (RF-4, RF-8 to RF-16)
    "Highlighted: {rules}": "Resaltado: {rules}",
    "Blocks ({count})": "Bloques ({count})",
    "Highlighted ({count})": "Resaltados ({count})",
    "Highlighted: no block": "Resaltados: ningún bloque",
    "Best fit: {distribution}": "Mejor ajuste: {distribution}",
    "Input distribution: {distribution}": "Distribución de entrada: {distribution}",
    "Regression line (r = {r})": "Recta de regresión (r = {r})",
    "highlighted: {value}": "resaltados: {value}",
    # the dialogs (RF-1, RF-4, RF-8 to RF-12, RF-15)
    "Histogram": "Histograma",
    "Scatter Plot": "Gráfica de dispersión",
    "Cumulative Plot": "Gráfica acumulada",
    "Bench Design Chart": "Gráfica del diseño de banco",
    "Data to plot:": "Datos que dibujar:",
    "Horizontal axis:": "Eje horizontal:",
    "Vertical axis:": "Eje vertical:",
    "Chart:": "Gráfica:",
    "Relative frequency": "Frecuencia relativa",
    "Best fit distribution": "Distribución de mejor ajuste",
    "Candidate distributions": "Distribuciones candidatas",
    "Input distribution": "Distribución de entrada",
    "Regression line": "Recta de regresión",
    "Cap the factor of safety at": "Limitar el factor de seguridad a",
    "Group in intervals:": "Agrupar en intervalos:",
    "Only when grouped in intervals": "Solo al agrupar en intervalos",
    "Full range of the factor of safety": "Rango completo del factor de seguridad",
    "Without it, the factor of safety is shown at first up to the outer fence of its values (Q3 + 3·IQR), never below "
    "twice the design factor":
        "Sin marcarla, el factor de seguridad se enseña de entrada hasta la valla exterior de sus valores (Q3 + 3·RIC), "
        "nunca por debajo del doble del factor de diseño",
    "Highlight data": "Resaltar datos",
    "Add Rule": "Añadir regla",
    "Delete Rule": "Borrar regla",
    "Data": "Dato",
    "Comparison": "Comparación",
    "Upper value": "Valor superior",
    "Only for a range": "Solo para un rango",
    "Only when the factor of safety is plotted": "Solo cuando se dibuja el factor de seguridad",
    "Only for a datum sampled with a distribution (not an orientation of Fisher)":
        "Solo para un dato muestreado con distribución (no una orientación de Fisher)",
    "Choose at least one candidate distribution": "Elige al menos una distribución candidata",
    "Add at least one rule to highlight, or untick «Highlight data»":
        "Añade al menos una regla que resaltar, o desmarca «Resaltar datos»",
    "Rule {row}: {reason}": "Regla {row}: {reason}",
    "Rule {row}: the upper value cannot be less than the lower one":
        "Regla {row}: el valor superior no puede ser menor que el inferior",
    # the charts of the API: titles, axes, foot, notes and tables (RF-3 to RF-16)
    "Histogram of {variable} ({analysis})": "Histograma de {variable} ({analysis})",
    "{y} vs. {x} ({analysis})": "{y} frente a {x} ({analysis})",
    "Cumulative Distribution of {variable} ({analysis})": "Distribución acumulada de {variable} ({analysis})",
    "Bench Face Angle vs. {chart} ({analysis})": "Ángulo de cara de banco frente a {chart} ({analysis})",
    "Backbreak Cell vs. {chart} ({analysis})": "Celda de retroexcavación frente a {chart} ({analysis})",
    "{chart} vs. Bench Face Angle ({analysis})": "{chart} frente al ángulo de cara de banco ({analysis})",
    "{chart} vs. Backbreak Cell ({analysis})": "{chart} frente a la celda de retroexcavación ({analysis})",
    "Minimum Bench Width at the Design Threshold of {threshold} % ({analysis})":
        "Anchura mínima de berma con el umbral de diseño del {threshold} % ({analysis})",
    "Frequency": "Frecuencia",
    "Relative Frequency": "Frecuencia relativa",
    "Cumulative Probability": "Probabilidad acumulada",
    "Sample: mean = {mean}, std. dev. = {std}, min = {minimum}, max = {maximum}, n = {count}":
        "Muestra: media = {mean}, desv. típica = {std}, mín. = {minimum}, máx. = {maximum}, n = {count}",
    "Best fit: {distribution} distribution, mean = {mean}, std. dev. = {std}, min = {minimum}, max = {maximum}, "
    "D = {statistic}":
        "Mejor ajuste: distribución {distribution}, media = {mean}, desv. típica = {std}, mín. = {minimum}, "
        "máx. = {maximum}, D = {statistic}",
    "Best fit: none of the candidates is defined for these values":
        "Mejor ajuste: ninguna candidata está definida para estos valores",
    "All the values are equal: no distribution is fitted": "Todos los valores son iguales: no se ajusta ninguna "
                                                           "distribución",
    "They count each pair of joints with its basal joint once per sample, with its least FS; the chart takes every wedge":
        "Cuentan cada par de juntas con su junta basal una vez por muestra, con su menor FS; la gráfica toma todas las cuñas",
    "Probability of failure = {failure}, probability of sliding = {sliding} (FS < {design}, whole result)":
        "Probabilidad de rotura = {failure}, probabilidad de deslizamiento = {sliding} (FS < {design}, resultado "
        "entero)",
    "Reliability index: normal = {normal}, lognormal = {lognormal}":
        "Índice de fiabilidad: normal = {normal}, lognormal = {lognormal}",
    "Filter «{name}» applied: {shown} of {total} blocks": "Filtro «{name}» aplicado: {shown} de {total} bloques",
    "Stable blocks (FS ∞) not drawn: {count} ({fraction} of the blocks)":
        "Bloques estables (FS ∞) sin dibujar: {count} ({fraction} de los bloques)",
    "Factor of safety capped at {cap}: {count} values take the cap":
        "Factor de seguridad limitado a {cap}: {count} valores toman el tope",
    # review R01-23, RF-3
    "Factor of safety capped at {cap}: 1 value takes the cap":
        "Factor de seguridad limitado a {cap}: 1 valor toma el tope",
    "Filter «{name}» applied: {shown} of 1 block": "Filtro «{name}» aplicado: {shown} de 1 bloque",
    "Blocks without a value excluded: {count}": "Bloques sin valor excluidos: {count}",
    "Factors of safety above {upper} out of view: {count} of {total} («Full range of the factor of safety» in «Change "
    "Chart Data…» shows them)":
        "Factores de seguridad por encima de {upper} fuera de la vista: {count} de {total} («Rango completo del factor "
        "de seguridad» en «Cambiar los datos de la gráfica…» los enseña)",
    " and ": " y ",
    "Regression: α = {alpha}, β = {beta}, r = {r}": "Regresión: α = {alpha}, β = {beta}, r = {r}",
    "Regression: not defined (all the abscissae are equal)": "Regresión: no definida (todas las abscisas son iguales)",
    "Points: {count}": "Puntos: {count}",
    "Hollow marker: fewer than {count} valid blocks in the cell":
        "Marcador hueco: menos de {count} bloques válidos en la celda",
    # R02-28, RF-4
    "Cumulative mean volume of failed blocks ({unit})": "Volumen medio acumulado de los bloques que fallan ({unit})",
    "Sum of the mean volumes of the angles up to each one: it depends on the interval between angles":
        "Suma de los volúmenes medios de los ángulos hasta cada uno: depende del intervalo entre ángulos",
    # R02-24, RF-4
    "Blocks generated without a valid block: {angles}": "Bloques generados sin bloque válido: {angles}",
    "{angle}°: {count} of {generated} ({percent} %)": "{angle}°: {count} de {generated} ({percent} %)",
    "Only in the charts of occurrence and of cumulative occurrence of the backbreak cells":
        "Solo en las gráficas de ocurrencia y de ocurrencia acumulada de las celdas de retroceso",
    "Start at a backbreak of 0 with the blocks not formed": "Empezar en el retroceso 0 con los bloques que no se forman",
    "The first point is the probability that a block generated gives no valid block; the cumulative curve starts from it "
    "and ends at 1":
        "El primer punto es la probabilidad de que un bloque generado no dé un bloque válido; la curva acumulada parte de "
        "él y acaba en 1",
    "Points without value («not applicable»): {count}": "Puntos sin valor («no aplicable»): {count}",
    "Lower limit ({unit})": "Límite inferior ({unit})",
    "Upper limit ({unit})": "Límite superior ({unit})",
    "Centre ({unit})": "Centro ({unit})",
    "Lower limit": "Límite inferior",
    "Upper limit": "Límite superior",
    "Centre": "Centro",
    "Highlighted": "Resaltado",
    "Best fit": "Mejor ajuste",
    "Curve": "Curva",
    # the names of the distributions and of the charts of the bench
    "Uniform": "Uniforme",
    "Exponential": "Exponencial",
    "Beta": "Beta",
    "Gamma": "Gamma",
    "Triangular": "Triangular",
    "Lognormal": "Lognormal",
    "Total Probability of Failure": "Probabilidad total de rotura",
    "Total Probability of Sliding": "Probabilidad total de deslizamiento",
    "Normalized Frequency of Failed Blocks": "Frecuencia normalizada de bloques que fallan",
    "Mean Volume of Failed Blocks": "Volumen medio de los bloques que fallan",
    "Cumulative Mean Volume of Failed Blocks": "Volumen medio acumulado de los bloques que fallan",
    "Minimum Bench Width": "Anchura mínima de berma",
    "Cell Probability of Occurrence": "Probabilidad de ocurrencia de la celda",
    "Cell Cumulative Probability of Occurrence": "Probabilidad de ocurrencia acumulada de la celda",
    "Cell Probability of Sliding": "Probabilidad de deslizamiento de la celda",
    "Cell Probability of Failure": "Probabilidad de rotura de la celda",
    # symbols and fields, the same in both languages (test_i18n.SAME)
    "<": "<",
    ">": ">",
    "≤": "≤",
    "≥": "≥",
    "{angle}°": "{angle}°",
    "ID {id}": "ID {id}",
    "{x} = {xv} · {y} = {yv}": "{x} = {xv} · {y} = {yv}",
    "{variable}: {low} – {high} · {axis}: {value}": "{variable}: {low} – {high} · {axis}: {value}",
}
