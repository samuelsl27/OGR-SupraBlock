# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spanish of the water in the window (spec 007): the pages «Water Parameters» of the slope and of the joint
properties, the table of the phreatic surface, its orders and the steps of the history. The messages of the core are
in ``es_messages``."""

ES: dict[str, str] = {
    # «Slope > Properties…» (RF-22)
    "Material Strength": "Resistencia del material",
    "Water Parameters": "Parámetros de agua",
    "Ponded water": "Agua encharcada",
    "Apply ponded water": "Aplicar agua encharcada",
    "Ponded water elevation": "Cota del agua encharcada",
    "Ponded water unit weight": "Peso específico del agua encharcada",
    "Groundwater": "Agua subterránea",
    "Groundwater method": "Método del agua subterránea",
    "Dry": "Seco",
    "Elevation": "Cota",
    "Water surface": "Superficie freática",
    "Custom pressure": "Presión por junta",
    # «percent filled» (review R01-30, RF-7)
    "Percent filled": "Por llenado",
    "Percent filled (%)": "Porcentaje de llenado (%)",
    "Peak pressure": "Presión máxima",
    "At mid-height": "A media altura",
    "At the toe": "En el pie",
    "At the base of the tension crack": "En la base de la grieta de tracción",
    "Only the method «Percent filled» uses it": "Solo lo usa el método «Por llenado»",
    "Groundwater elevation": "Cota del agua subterránea",
    "Water unit weight": "Peso específico del agua",
    "Hu": "Hu",
    "Tension crack water": "Agua de la grieta de tracción",
    "Apply groundwater": "Aplicar agua subterránea",
    "Tension crack pressure": "Presión en la grieta",
    "Tick «Apply ponded water» to give its elevation and unit weight":
        "Marca «Aplicar agua encharcada» para dar su cota y su peso específico",
    # the ponded water in the joints (review R02-10)
    "The ponded water enters the joints": "El agua encharcada entra por las juntas",
    "Tick «Apply ponded water» to let it into the joints": "Marca «Aplicar agua encharcada» para que entre por las juntas",
    "The joints of the wedge and the planar failure take the larger of the pressure of the ponded water, with the unit "
    "weight of the groundwater, and that of the groundwater method. Off, the faces of the slope are impermeable and the "
    "ponded water only pushes on them. The toppling does not change.":
        "Las juntas de la cuña y de la rotura plana toman la mayor entre la presión del agua encharcada, con el peso "
        "específico del agua subterránea, y la del método del agua subterránea. Sin marcar, las caras del talud son "
        "impermeables y el agua encharcada solo empuja sobre ellas. El vuelco no cambia.",
    "Not used while the ponded water enters the joints: the pressure is that of the depth under the surface of the water":
        "No se usa mientras el agua encharcada entra por las juntas: la presión es la de la profundidad bajo la "
        "superficie del agua",
    "Only the method «Elevation» uses it": "Solo lo usa el método «Cota»",
    "Only the methods «Elevation», «Water surface» and «Percent filled» use it":
        "Solo lo usan los métodos «Cota», «Superficie freática» y «Por llenado»",
    "The slope has no tension crack: define it in «Slope > Geometry…»":
        "El talud no tiene grieta de tracción: defínela en «Talud > Geometría…»",
    "Choose a groundwater method to bring it to the crack":
        "Elige un método de agua subterránea para llevarla a la grieta",
    "Only the method «Custom pressure» uses it, with «Apply groundwater» ticked":
        "Solo la usa el método «Presión por junta», con «Aplicar agua subterránea» marcado",
    "Missing phreatic surface: the joints are computed dry. Add it with «Slope > Add Phreatic Surface…».":
        "Falta la superficie freática: las juntas se calculan en seco. Añádela con «Talud > Añadir superficie "
        "freática…».",
    "Phreatic surface of {count} points: edit it with «Slope > Edit Phreatic Surface…»":
        "Superficie freática de {count} puntos: edítala con «Talud > Editar superficie freática…»",
    "Phreatic surface of {count} points: only the method «Water surface» uses it":
        "Superficie freática de {count} puntos: solo la usa el método «Superficie freática»",
    # «Joints > Properties…» (RF-23)
    "Joint water pressure": "Presión de agua en la junta",
    "The groundwater method of the project is chosen in «Slope > Properties…».":
        "El método del agua subterránea del proyecto se elige en «Talud > Propiedades…».",
    "Only the groundwater method «Custom pressure» uses it": "Solo la usa el método de agua subterránea «Presión por junta»",
    # review R02-23, RF-4 to RF-7
    "Percent of the height of the tension crack of each block, from its base.":
        "Porcentaje de la altura de la grieta de tracción de cada bloque, desde su base.",
    "Percent of the height of each block, from its toe.": "Porcentaje de la altura de cada bloque, desde su pie.",
    "In the critical planar block ({block}) the water reaches the elevation {level} (crest 0).":
        "En el bloque plano crítico ({block}) el agua llega a la cota {level} (cresta 0).",
    "Measured from the crest (0); the toe is at {toe}": "Se mide desde la cresta (0); el pie está a {toe}",
    "Measured from the crest (0); the toe is at {toe}: the water does not reach it":
        "Se mide desde la cresta (0); el pie está a {toe}: el agua no llega a él",
    "Measured from the crest (0); the toe is at {toe}: {depth} of water over it":
        "Se mide desde la cresta (0); el pie está a {toe}: {depth} de agua sobre él",
    "The groundwater method is «{method}», which does not use the pressure of each joint: the one written is kept. To "
    "give it, choose «Custom pressure» in «Slope > Properties… > Water Parameters».":
        "El método del agua subterránea es «{method}», que no usa la presión de cada junta: la escrita se conserva. Para "
        "darla, elige «Presión por junta» en «Talud > Propiedades… > Parámetros de agua».",
    "This joint is computed dry: tick «Apply groundwater» to give its pressure.":
        "Esta junta se calcula en seco: marca «Aplicar agua subterránea» para dar su presión.",
    "The groundwater method is «{method}», which does not use this surface: on closing the table, «Water surface» is "
    "offered.":
        "El método del agua subterránea es «{method}», que no usa esta superficie: al cerrar la tabla se ofrece "
        "«Superficie freática».",
    "Tick «Apply groundwater» to give the pressure": "Marca «Aplicar agua subterránea» para dar la presión",
    # the table of the phreatic surface (RF-18, RF-19)
    "x: horizontal distance behind the origin, perpendicular to the crest (negative in front of it); z: elevation "
    "from the origin's. Beyond its first and last points the surface goes on horizontally.":
        "x: distancia horizontal por detrás del origen, perpendicular a la cresta (negativa delante de ella); z: cota "
        "desde la del origen. Más allá de su primer y último punto la superficie sigue en horizontal.",
    "x ({unit})": "x ({unit})",
    "z ({unit})": "z ({unit})",
    "Add Row": "Añadir fila",
    "Delete Row": "Borrar fila",
    "Paste": "Pegar",
    "No pair of numbers was found to make points": "No se encontró ningún par de números para formar puntos",
    "Row {row}: write two numbers": "Fila {row}: escribe dos números",
    "A phreatic surface needs two points or more": "Una superficie freática necesita dos puntos o más",
    "Import Phreatic Surface": "Importar superficie freática",
    "Text and CSV files (*.txt *.csv)": "Ficheros de texto y CSV (*.txt *.csv)",
    # the orders of the menu «Slope» (RF-18 to RF-21)
    "Add Phreatic Surface…": "Añadir superficie freática…",
    "Edit Phreatic Surface…": "Editar superficie freática…",
    "Delete Phreatic Surface": "Borrar superficie freática",
    "Give the points of the phreatic surface, which the method «Water surface» uses":
        "Da los puntos de la superficie freática, que usa el método «Superficie freática»",
    "The points of the phreatic surface in a table, with paste and import":
        "Los puntos de la superficie freática en una tabla, con pegar e importar",
    "Delete the phreatic surface (Undo brings it back)": "Borra la superficie freática (Deshacer la devuelve)",
    "There is already a phreatic surface: edit it with «Edit Phreatic Surface…»":
        "Ya hay una superficie freática: edítala con «Editar superficie freática…»",
    "There is no phreatic surface: add it with «Add Phreatic Surface…»":
        "No hay superficie freática: añádela con «Añadir superficie freática…»",
    "Phreatic Surface": "Superficie freática",
    # the method that uses the surface, offered (review R01-18, RF-1)
    "The groundwater method is «{method}»: the phreatic surface is not used in the calculation. Only the method «Water surface» uses it.":
        "El método del agua subterránea es «{method}»: la superficie freática no se usa en el cálculo. Solo la usa el método «Superficie freática».",
    "Use «Water surface»": "Usar «Superficie freática»",
    "Keep «{method}»": "Dejar «{method}»",
    # the steps of the history (RF-19, RF-20)
    "Phreatic surface": "Superficie freática",
    "Delete phreatic surface": "Borrar superficie freática",
}
