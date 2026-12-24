# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spanish of the sensitivity analysis (spec 011): the names of the variables, the messages, the orders, the dialog,
the chart and its table."""

ES: dict[str, str] = {
    # the names of the variables (RF-4, RF-5); those that were already texts of other specs keep their Spanish there
    "Slope face dip direction": "Dirección de buzamiento de la cara del talud",
    "Upper face dip direction": "Dirección de buzamiento de la cara superior",
    "Overall base inclination": "Inclinación general de la base",
    "Tension crack distance": "Distancia de la grieta de tracción",
    "Tension crack dip": "Buzamiento de la grieta de tracción",
    "Tension crack dip direction": "Dirección de buzamiento de la grieta de tracción",
    "Rock unit weight": "Peso específico de la roca",
    "Groundwater Hu": "Hu del agua subterránea",
    "Groundwater percent filled": "Porcentaje de llenado del agua subterránea",
    "Tension crack water pressure": "Presión del agua en la grieta de tracción",
    "Horizontal seismic coefficient": "Coeficiente sísmico horizontal",
    "Vertical seismic coefficient": "Coeficiente sísmico vertical",
    # R02-13: the loads, the shotcrete and the bolt patterns
    "Shotcrete thickness": "Espesor de la gunita",
    "Bolt pattern {number} · {what}": "Malla de bulones {number} · {what}",
    "length": "longitud",
    "horizontal spacing": "espaciado horizontal",
    "vertical spacing": "espaciado vertical",
    "Point of application of a sliding block": "Punto de aplicación de un bloque que desliza",
    "Point of application of a shearing block": "Punto de aplicación de un bloque que rompe por corte",
    "Point of application of a flexural block": "Punto de aplicación de un bloque que flecta",
    "Friction angle of the intact rock": "Ángulo de fricción de la roca intacta",
    "Cohesion of the intact rock": "Cohesión de la roca intacta",
    "Tensile strength of the intact rock": "Resistencia a tracción de la roca intacta",
    "Joint {number} ({orientation}) · {what}": "Junta {number} ({orientation}) · {what}",
    "Basal joint B{row} ({orientation}) · {what}": "Junta basal B{row} ({orientation}) · {what}",
    "Base of joint {number} · {what}": "Base de la junta {number} · {what}",
    "friction angle": "ángulo de fricción",
    "tensile strength": "resistencia a tracción",
    "residual friction angle": "ángulo de fricción residual",
    "dip": "buzamiento",
    "dip direction": "dirección de buzamiento",
    "waviness": "ondulación",
    "water pressure": "presión del agua",
    "spacing": "espaciado",
    # review R01-31, RF-2: the parameters of a bolt property
    "Bolt property «{name}» · {what}": "Propiedad de bulón «{name}» · {what}",
    "force": "fuerza",
    "shear strength factor": "factor de la resistencia a corte",  # review R02-19
    "tensile capacity": "capacidad a tracción",
    "plate capacity": "capacidad de la placa",
    "anchor capacity": "capacidad del anclaje",
    "bond strength": "adherencia",
    "bonded length": "longitud adherida",
    "shear capacity": "capacidad a corte",
    # the messages (RF-3, RF-16)
    "{path}: the block has no variable «{found}»": "{path}: el bloque no tiene la variable «{found}»",
    "{path}: «from» and «to» must be different": "{path}: «desde» y «hasta» tienen que ser distintos",
    "{path}: the number of intervals must be a whole number from 1 to 1000, not {found}":
        "{path}: el número de intervalos tiene que ser un entero de 1 a 1000, no {found}",
    "{path}: at least one variable is needed": "{path}: hace falta al menos una variable",
    # the orders (RF-1, RF-14)
    "Sensitivity Analysis…": "Análisis de sensibilidad…",
    "Vary data between two values and draw the factor of safety of the block in view":
        "Varía datos entre dos valores y dibuja el factor de seguridad del bloque visto",
    "Change Chart Data…": "Cambiar los datos de la gráfica…",
    "The data of the chart in view, to draw it again": "Los datos de la gráfica vista, para dibujarla otra vez",
    "Copy Chart Data": "Copiar los datos de la gráfica",
    "The points of the chart in view to the clipboard, as a table":
        "Los puntos de la gráfica vista al portapapeles, como tabla",
    "Copy Chart Image": "Copiar la imagen de la gráfica",
    "The chart in view to the clipboard, as a picture": "La gráfica vista al portapapeles, como imagen",
    "Export Chart Data…": "Exportar los datos de la gráfica…",
    "The points of the chart in view to CSV or Excel": "Los puntos de la gráfica vista a CSV o Excel",
    "Zoom All": "Encuadrar todo",
    "The whole chart in view": "La gráfica vista, entera",
    "Close Chart": "Cerrar la gráfica",
    "Close the tab of the chart in view": "Cierra la pestaña de la gráfica vista",
    "No analysis is active": "No hay ningún análisis activo",
    "Compute first: the results in view do not belong to the model":
        "Calcula antes: los resultados vistos no son del modelo actual",
    "The analysis in view has no block to analyse": "El análisis visto no tiene ningún bloque que analizar",
    "Only in the tab of a chart": "Solo en la pestaña de una gráfica",
    "The sensitivity analysis was cancelled: nothing has changed":
        "Se canceló el análisis de sensibilidad: no ha cambiado nada",
    "The data of the chart are in the clipboard": "Los datos de la gráfica están en el portapapeles",
    "The chart is in the clipboard": "La gráfica está en el portapapeles",
    # the step and the dialog (RF-3, RF-6, RF-15)
    "Sensitivity analysis": "Análisis de sensibilidad",
    "Sensitivity Analysis": "Análisis de sensibilidad",
    "Analysis:": "Análisis:",
    "Block:": "Bloque:",
    "From value": "Desde",
    "To value": "Hasta",
    "Current value": "Valor actual",
    "Add at least one variable": "Añade al menos una variable",
    "Row {row}: {reason}": "Fila {row}: {reason}",
    "Row {row}: «from» and «to» must be different": "Fila {row}: «desde» y «hasta» tienen que ser distintos",
    "Row {row}: the end of the range outside the valid values will have no value":
        "Fila {row}: el extremo del rango que queda fuera de los valores válidos no tendrá valor",
    # the chart, its tab and its table (RF-8 to RF-11, RF-14)
    "Sensitivity ({analysis})": "Sensibilidad ({analysis})",
    "Sensitivity": "Sensibilidad",
    "Factor of Safety vs. {variable} ({analysis})": "Factor de seguridad frente a {variable} ({analysis})",
    "Factor of Safety vs. Percent of Range ({analysis})": "Factor de seguridad frente al porcentaje del rango ({analysis})",
    "{variable} vs. Factor of Safety ({analysis})": "{variable} frente al factor de seguridad ({analysis})",
    "Percent of Range vs. Factor of Safety ({analysis})": "Porcentaje del rango frente al factor de seguridad ({analysis})",
    "Block {id}: joints {first} and {second}": "Bloque {id}: juntas {first} y {second}",
    "Block {id}: joints {first} and {second}, basal joint B{basal}":
        "Bloque {id}: juntas {first} y {second}, junta basal B{basal}",
    "Block {id}: joint {joint}": "Bloque {id}: junta {joint}",
    "Toppling joint {joint}": "Junta de vuelco {joint}",
    "Percent of Range (%)": "Porcentaje del rango (%)",
    "Factor of Safety: {variable}": "Factor de seguridad: {variable}",
    "points without block: {count}": "puntos sin bloque: {count}",
    "stable points (∞): {count}": "puntos estables (∞): {count}",
    "FS = {fs} at {values}": "FS = {fs} en {values}",
    "FS = {fs} from {low} to {high}": "FS = {fs} de {low} a {high}",  # R02-24
    "Design FS = {fs}": "FS de diseño = {fs}",
    "out of date: the model has changed": "desfasada: el modelo ha cambiado",
    "{variable} = {value} · FS {fs}": "{variable} = {value} · FS {fs}",
    "The chart belongs to a model that has changed: «Change Chart Data…» computes it again":
        "La gráfica es de un modelo que ha cambiado: «Cambiar los datos de la gráfica…» la calcula otra vez",
    # review R01-35, RF-3: the lowest point of a curve, in its legend
    "lowest FS {fs} at {value}": "FS mínimo {fs} en {value}",
}
