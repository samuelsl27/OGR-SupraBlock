# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spanish of the loads in the window (spec 008): the menu «Loading», its four dialogs and the steps of the history.
The messages of the core are in ``es_messages``."""

ES: dict[str, str] = {
    # the menu and its actions (RF-22)
    "Loading": "Cargas",
    "Pressure…": "Presión…",
    "Seismic…": "Sismo…",
    "Point Loads…": "Cargas puntuales…",
    "Point of Force Application…": "Punto de aplicación de fuerzas…",
    "A pressure on the slope face and on the upper face, with its direction, active or passive":
        "Una presión sobre la cara del talud y sobre la cara superior, con su dirección, activa o pasiva",
    "The pseudo-static seismic load and its direction": "La carga sísmica pseudoestática y su dirección",
    "Point loads with their direction and where they act": "Cargas puntuales con su dirección y dónde actúan",
    "Toppling: the height at which a sliding block pushes the one below":
        "Vuelco: la altura a la que un bloque que desliza empuja al de abajo",
    # the steps of the history (RF-21)
    "Pressure loads": "Presiones",
    "Seismic load": "Sismo",
    "Point loads": "Cargas puntuales",
    "Point of force application": "Punto de aplicación de fuerzas",
    # the titles of the dialogs
    "Pressure Loading": "Presiones",
    "Seismic Loading": "Sismo",
    "Define Point Loads": "Cargas puntuales",
    "Point of Force Application": "Punto de aplicación de fuerzas",
    # pressures (RF-4 to RF-6, RF-15)
    "Slope face": "Cara del talud",
    "Upper slope face": "Cara superior",
    "Trend": "Dirección",
    "Plunge": "Inmersión",
    "Pressure": "Presión",
    "Model": "Modelo",
    "Active": "Activa",
    "Passive": "Pasiva",
    "Load action": "Acción",
    "Load effect": "Efecto",
    "Permanent": "Permanente",
    "Variable": "Variable",
    "Unfavourable": "Desfavorable",
    "Favourable": "Favorable",
    "Neutral": "Neutro",
    "Tick the face to give its pressure": "Marca la cara para dar su presión",
    "Only with a design standard: choose it in «Analysis > Project Settings…»":
        "Solo con una norma de diseño: elígela en «Análisis > Ajustes del proyecto…»",
    "The direction is that of the force on the face. In the toppling the pressure acts on the tops of the blocks of "
    "each face as an external force of the block, whatever its model.":
        "La dirección es la de la fuerza sobre la cara. En el vuelco la presión actúa sobre lo alto de los bloques de "
        "cada cara como una fuerza externa del bloque, sea cual sea su modelo.",
    # the seismic load (RF-7 to RF-10)
    "Direction": "Dirección",
    "Slope direction / Vertical coefficient": "Dirección del talud / coeficiente vertical",
    "Trend / Plunge": "Dirección e inmersión",
    "Vector": "Vector",
    "Horizontal coefficient": "Coeficiente horizontal",
    "Vertical coefficient": "Coeficiente vertical",
    "Seismic coefficient": "Coeficiente sísmico",
    "Vector east": "Vector, este",
    "Vector north": "Vector, norte",
    "Vector up": "Vector, arriba",
    "Only the direction «Slope direction / Vertical coefficient» uses it":
        "Solo lo usa la dirección «Dirección del talud / coeficiente vertical»",
    "The direction of the slope takes its two coefficients": "La dirección del talud toma sus dos coeficientes",
    "Only the direction «Trend / Plunge» uses it": "Solo lo usa la dirección «Dirección e inmersión»",
    "Only the direction «Vector» uses it": "Solo lo usa la dirección «Vector»",
    "The seismic force on each block is the coefficient times its weight, through its centre of gravity. Horizontal "
    "positive out of the slope and vertical positive downwards; a negative coefficient acts the other way.":
        "La fuerza sísmica sobre cada bloque es el coeficiente por su peso, por su centro de gravedad. El horizontal "
        "es positivo hacia fuera del talud y el vertical hacia abajo; un coeficiente negativo actúa al revés.",
    # the point of application (RF-16)
    "Sliding block point": "Punto del bloque que desliza",
    # spec 018, RF-4
    "Shearing block point": "Punto del bloque que rompe por corte",
    "Flex block point": "Punto del bloque que flecta",
    "Toppling: the ratio of the height of the joint with the block above at which a block that slides, shears or "
    "bends pushes the one below, from 0.5 to 1. A toppling block pushes at the top of the joint. The ratios of "
    "shearing and flexural blocks are those of the block flexure toppling, where the ratio is of the height of the "
    "block that pushes, up to the top of the one below.":
        "Vuelco: la fracción de la altura de la junta con el bloque de arriba a la que un bloque que desliza, rompe "
        "por corte o flecta empuja al de abajo, de 0,5 a 1. Un bloque que vuelca empuja en lo alto de la junta. Las "
        "de los bloques que rompen por corte y que flectan son las del vuelco con flexión, donde la fracción es de la "
        "altura del bloque que empuja, sin pasar de lo alto del de abajo.",
    "Only the block flexure toppling uses it: choose it in «Project Settings > Toppling»":
        "Solo lo usa el vuelco con flexión: elígelo en «Ajustes del proyecto > Vuelco»",
    # the point loads (RF-11, RF-14)
    "In the wedge and the planar failure a point load acts on every block with its face, through its centre of "
    "gravity, as an active bolt. In the toppling it acts per metre of slope on the stepped outline of the blocks: on "
    "the slope face, at its level (its height below the crest); on the upper face, straight below its point (its "
    "horizontal distance from the crest).":
        "En la cuña y en la plana una carga puntual actúa sobre todo bloque que tenga su cara, por su centro de "
        "gravedad, como un bulón activo. En el vuelco actúa por metro de talud sobre el perfil escalonado de los "
        "bloques: en la cara del talud, a su cota (su altura bajo la cresta); en la cara superior, en la vertical de "
        "su punto (su distancia horizontal desde la cresta).",
    "Add Rows": "Añadir filas",
    "Copy": "Copiar",
    "Trend ({unit})": "Dirección ({unit})",
    "Plunge ({unit})": "Inmersión ({unit})",
    "Force magnitude ({unit})": "Magnitud ({unit})",
    "Apply to": "Aplicada a",
    "Height below crest ({unit})": "Altura bajo la cresta ({unit})",
    "Horizontal distance from crest ({unit})": "Distancia horizontal desde la cresta ({unit})",
    "Note": "Nota",
    "Slope": "Talud",
    "Upper slope": "Cara superior",
    "Only a load on the slope face uses it": "Solo la usa una carga en la cara del talud",
    "Only a load on the upper face uses it": "Solo la usa una carga en la cara superior",
    "Below the toe: not on the slope face; the toppling leaves it out":
        "Por debajo del pie: no está en la cara del talud; el vuelco no la tiene en cuenta",
    "No row of three numbers was found to make point loads": "No se encontró ninguna fila de tres números para hacer cargas puntuales",
    "Row {row}: write numbers in trend, plunge, magnitude and the distances":
        "Fila {row}: escribe números en dirección, inmersión, magnitud y las distancias",
}
