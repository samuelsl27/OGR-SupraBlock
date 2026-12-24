# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spanish of the joints: their menu, their dialogs, the import, the panel and the steps of the history
(spec 003). The words of the common editors of OGR-CoreBlock 016a («Joint property %d»…) are the same
here; «Properties…» is already in ``es_slope``."""

ES: dict[str, str] = {
    # the menu (RF-23)
    "Orientations…": "Orientaciones…",
    "Import…": "Importar…",
    "Joint sets, their orientations and their settings for planar and toppling failure":
        "Familias de juntas, sus orientaciones y sus ajustes para la rotura plana y el vuelco",
    "Strength of the joints: model, parameters and waviness":
        "Resistencia de las juntas: modelo, parámetros y ondulación",
    "Joint orientations from a file of a stereonet program or a CSV table":
        "Orientaciones de juntas de un fichero de un programa de redes estereográficas o de una tabla CSV",
    # the words the command search finds «Import Joints…» by (R01-19, RF-5)
    "CSV": "CSV",
    "stereonet": "red estereográfica",
    # the steps of the history (RF-20); the first two are also the titles of the common dialogs
    "Joint orientations": "Orientaciones de juntas",
    "Joint properties": "Propiedades de junta",
    "Joint orientation": "Orientación de junta",
    "Import joints": "Importar juntas",
    # the names of a new project (decision 9) and the question of the file (RF-18)
    "Joint set {n}": "Familia {n}",
    "Joint property %d": "Propiedad de junta %d",
    "Import Joints": "Importar juntas",
    "Import Joints…": "Importar juntas…",
    "CSV tables (*.csv)": "Tablas CSV (*.csv)",
    "Joint files: CSV tables and stereonet projects and results (*)":
        "Ficheros de juntas: tablas CSV y proyectos y resultados estereográficos (*)",
    "All files (*)": "Todos los ficheros (*)",
    # the dialog of the orientations (RF-1 to RF-5b, RF-7)
    "Joint sets": "Familias",
    "Name:": "Nombre:",
    "Include joint set in analysis": "Incluir la familia en el análisis",
    "Planar analysis settings": "Ajustes de la rotura plana",
    "Sliding joint lateral limits:": "Límites laterales de deslizamiento:",
    "Toppling analysis settings": "Ajustes del vuelco",
    "Joint spacing:": "Espaciado de las juntas:",
    "Toppling joint lateral limits:": "Límites laterales de vuelco:",
    "Base joint property:": "Propiedad de la base:",
    "Add": "Añadir",
    "Delete": "Borrar",
    "Move up": "Subir",
    "Move down": "Bajar",
    "{name} (not in the analysis)": "{name} (fuera del análisis)",
    "Not in the analysis: its joints are not tried": "Fuera del análisis: sus juntas no se prueban",
    "A joint set is always needed": "Siempre hace falta una familia",
    "At least one joint set must be in the analysis": "Al menos una familia debe estar en el análisis",
    "It is already the first": "Ya es la primera",
    "It is already the last": "Ya es la última",
    "Give the joint set a name": "Da un nombre a la familia",
    "Another joint set is called «{name}»": "Otra familia se llama «{name}»",
    "«{name}» is in the analysis and has no orientation: add one or take it out of the analysis":
        "«{name}» está en el análisis y no tiene ninguna orientación: añade una o sácala del análisis",
    # what each failure tries (RF-17)
    "Wedge: {pairs} pairs": "Cuña: {pairs} pares",
    "Wedge: 1 pair": "Cuña: 1 par",  # review R01-23, RF-3, and the two below
    "Planar: {tried} of 1 orientation": "Plana: {tried} de 1 orientación",
    "Toppling: {tried} of 1 orientation": "Vuelco: {tried} de 1 orientación",
    "Planar: {tried} of {count} orientations": "Plana: {tried} de {count} orientaciones",
    "Toppling: {tried} of {count} orientations": "Vuelco: {tried} de {count} orientaciones",
    "Planar and toppling: none, the slope has no direction": "Plana y vuelco: ninguna, el talud no tiene dirección",
    # review R01-40, RF-2: an analysis off is not counted
    "Wedge: not analysed": "Cuña: no se analiza",
    "Planar: not analysed": "Plana: no se analiza",
    "Toppling: not analysed": "Vuelco: no se analiza",
    "Planar: none, the slope has no direction": "Plana: ninguna, el talud no tiene dirección",
    "Toppling: none, the slope has no direction": "Vuelco: ninguna, el talud no tiene dirección",
    "The combinations are counted once every joint set in the analysis has orientations":
        "Las combinaciones se cuentan cuando todas las familias del análisis tienen orientaciones",
    "Show what is not tried": "Ver lo que no se prueba",
    "Failure": "Rotura",
    "Why it is not tried": "Por qué no se prueba",
    "Wedge": "Cuña",
    "Planar": "Plana",
    "Toppling": "Vuelco",
    # the properties (RF-8, RF-9, RF-11)
    "Used by the joints {joints} and by the base of toppling of {sets}":
        "La usan las juntas {joints} y la base de vuelco de {sets}",
    "Used by the joints {joints}": "La usan las juntas {joints}",
    "Used by the base of toppling of {sets}": "La usa la base de vuelco de {sets}",
    "{users}: give them another one with «Replace and delete…»": "{users}: dales otra con «Sustituir y borrar…»",
    "Replace and delete…": "Sustituir y borrar…",
    "No joint uses this property: «Delete» deletes it": "Ninguna junta usa esta propiedad: «Borrar» la borra",
    "There is no other property to give its joints": "No hay otra propiedad que dar a sus juntas",
    # the import (RF-18, RF-18b)
    "Unassigned joints": "Juntas sin familia",
    "User planes": "Planos de usuario",
    # review R01-23, RF-3: the summary of the file in pieces, each in the singular when it counts one
    "{name}: {poles}, {sets}, {user}": "{name}: {poles}, {sets}, {user}",
    "{poles} poles": "{poles} polos", "1 pole": "1 polo",
    "{sets} joint sets": "{sets} familias", "1 joint set": "1 familia",
    "{user} user planes": "{user} planos de usuario", "1 user plane": "1 plano de usuario",
    "Planes to import:": "Planos que importar:",
    "Every pole": "Todos los polos",
    "The mean plane of each set of the file": "El plano medio de cada familia del fichero",
    "The user planes": "Los planos de usuario",
    "Keep the joint sets of the file": "Conservar las familias del fichero",
    "Import the poles without a set into a set apart": "Importar los polos sin familia en una familia aparte",
    "Into the joint set:": "En la familia:",
    "A new joint set": "Una familia nueva",
    "Existing joints:": "Juntas que ya hay:",
    "Replace them": "Reemplazarlas",
    "Add to them": "Añadir a ellas",
    "Joint property:": "Propiedad de junta:",
    "Terzaghi weighting": "Ponderación de Terzaghi",
    "Only when the joint sets of the file are kept and every pole is imported":
        "Solo al conservar las familias del fichero e importar todos los polos",
    "Untick «Keep the joint sets of the file» to choose a set":
        "Desmarca «Conservar las familias del fichero» para elegir una familia",
    "Only with the mean planes of the sets": "Solo con los planos medios de las familias",
    "{orientations} orientations will come in {families} new joint sets.":
        "Entrarán {orientations} orientaciones en {families} familias nuevas.",
    "{orientations} orientations will come in 1 new joint set.": "Entrarán {orientations} orientaciones en 1 familia nueva.",
    "1 orientation will come in 1 new joint set.": "Entrará 1 orientación en 1 familia nueva.",
    "{orientations} orientations will come into «{name}».": "Entrarán {orientations} orientaciones en «{name}».",
    "1 orientation will come into «{name}».": "Entrará 1 orientación en «{name}».",
    "1 orientation already in its set is left out.": "Se deja fuera 1 orientación que ya está en su familia.",
    "{count} orientations already in their set are left out.":
        "Se dejan fuera {count} orientaciones que ya están en su familia.",
    "Rows not read: {lines}.": "Filas que no se leen: {lines}.",
    "Rows read with a notice: {lines}.": "Filas leídas con aviso: {lines}.",
    "Not imported: {items}.": "No se importa: {items}.",
    "columns of more": "columnas de más",
    "filters": "filtros",
    "images": "imágenes",
    "the report": "el informe",
    "the windows of the sets": "las ventanas de las familias",
    "the views": "las vistas",
    "oriented cores": "testigos orientados",
    "curved boreholes": "sondeos curvos",
    "clinorule traverses": "tramos de clinorregla",
    "borehole surveys": "registros de sondeos",
    "traverses of an unknown kind": "tramos de tipo desconocido",
    # review R02-18: the results file of version 9
    "the other data inside the file": "los otros datos que lleva dentro",
    "unknown data": "datos desconocidos",
    "the statistics of the sets (computed here)": "las estadísticas de las familias (se calculan aquí)",
    "the user planes": "los planos de usuario",
    "the traverses": "los tramos de muestreo",
    "the spacing statistics": "las estadísticas de espaciado",
    "the persistence statistics": "las estadísticas de persistencia",
    # the panel (RF-24)
    "Joints Panel": "Panel de juntas",
    # review R02-21, RF-2, RF-2b, RF-3
    "Joint Sets Not in the Analysis": "Familias fuera del análisis",
    "Show or hide, in the joints panel, the joints of the sets that are not in the analysis":
        "Muestra u oculta, en el panel de juntas, las juntas de las familias que no están en el análisis",
    "No. in set": "N.º en la familia",
    # review R02-23, RF-8
    "The waviness angle of this property, {angle}, is kept with the new model and is added to the strength of «{model}».":
        "El ángulo de ondulación de esta propiedad, {angle}, se conserva con el modelo nuevo y se suma a la resistencia de "
        "«{model}».",
    "Assign to selected rows": "Asignar a las filas seleccionadas",
    "Show or hide the panel of the joint orientations": "Muestra u oculta el panel de las orientaciones de juntas",
    "Joint": "Junta",
    "Joint set": "Familia",
    "Write a value or use the arrows: each change is one step that can be undone":
        "Escribe un valor o usa las flechas: cada cambio es un paso que se puede deshacer",
}
