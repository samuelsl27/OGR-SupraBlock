# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spanish of the wedge analysis in the window (spec 004): the pages of «Project Settings», the basal
joint set in «Joints > Orientations…» and the status bar."""

ES: dict[str, str] = {
    # «Project Settings» (RF-1, RF-16, RF-17)
    "Design factor of safety:": "FS de diseño:",
    "Design factor of safety": "FS de diseño",
    "The factor of safety the required support pressure brings each block to":
        "El factor de seguridad al que la presión de sostenimiento necesaria lleva cada bloque",
    "Basal joint": "Junta basal",
    "Block shape:": "Forma del bloque:",
    "Include socket wedges": "Incluir cuñas de encaje",
    "With a basal joint the slope length and the bench width must be given, and the basal joint set appears in "
    "«Joints > Orientations…».":
        "Con junta basal hay que dar la longitud del talud y la anchura de berma, y la familia basal aparece en "
        "«Juntas > Orientaciones…».",
    "Only with a basal joint: a tetrahedral wedge always reaches the crest":
        "Solo con junta basal: una cuña tetraédrica siempre llega a la cresta",
    "Design standard": "Norma de diseño",
    # the basal joint set (RF-18)
    "Basal joint set": "Familia basal",
    "The basal joint set is not renamed": "La familia basal no se renombra",
    "The basal joint set only forms wedges": "La familia basal solo forma cuñas",
    "The basal joint set is never deleted": "La familia basal no se borra nunca",
    "The basal joint set is always the last": "La familia basal es siempre la última",
    "The basal joint set is always in the analysis with a basal joint":
        "La familia basal siempre entra en el análisis con junta basal",
    "The basal joint set needs at least one orientation": "La familia basal necesita al menos una orientación",
    "Basal joints B1–B{last}": "Juntas basales B1–B{last}",
    "Basal joint B1": "Junta basal B1",
    # the status bar (RF-5, RF-11, RF-13, RF-17)
    "Wedge: no wedge is formed": "Cuña: no se forma ninguna cuña",
    "Wedge: stable without limit": "Cuña: estable sin límite",
    "Wedge FS: {fs}": "FS cuña: {fs}",
    "Critical wedge: joints {joints}": "Cuña crítica: juntas {joints}",
    "Critical wedge: {joints}": "Cuña crítica: {joints}",
    "(over-design factor)": "(factor de sobredimensionamiento)",
    "With a design standard the factor of safety is an over-design factor: it must be greater than 1.":
        "Con una norma de diseño el factor de seguridad es un factor de sobredimensionamiento: debe ser mayor que 1.",
    # what each partial factor acts on (review R01-20, RF-2 and RF-3; gui/factor_uses.py)
    "The whole weight of each block (with its shotcrete in the planar and wedge failures) and the permanent loads "
    "that destabilise it, in the three failures":
        "El peso entero de cada bloque (con el de su gunita en la rotura plana y en cuña) y las cargas permanentes que lo "
        "desestabilizan, en las tres roturas",
    "The permanent loads that stabilise the block, in the three failures":
        "Las cargas permanentes que estabilizan el bloque, en las tres roturas",
    "The variable loads that destabilise the block, in the three failures":
        "Las cargas variables que desestabilizan el bloque, en las tres roturas",
    "The variable loads that stabilise the block, in the three failures. With 0 such a load does not count":
        "Las cargas variables que estabilizan el bloque, en las tres roturas. Con 0, esa carga no cuenta",
    "The cohesion and the tensile strength of the Mohr-Coulomb joints":
        "La cohesión y la resistencia a tracción de las juntas de Mohr-Coulomb",
    "tan φ and the waviness of the Mohr-Coulomb joints": "tan φ y la ondulación de las juntas de Mohr-Coulomb",
    "The weight of each block, in the three failures. BS 8006-1:2010 sets it at 0.8, so that the weight goes ×1.5 "
    "with the 1.2 of the permanent actions":
        "El peso de cada bloque, en las tres roturas. BS 8006-1:2010 lo pone en 0,8 para que el peso vaya ×1,5 con el "
        "1,2 de las acciones permanentes",
    "The whole strength of the Barton-Bandis and power curve joints":
        "La resistencia entera de las juntas de Barton-Bandis y de curva potencial",
    "The whole strength of each joint face, with any model, in the three failures":
        "La resistencia entera de cada cara de junta, con cualquier modelo, en las tres roturas",
    "The tensile and plate capacities of a bolt, the force of a simple bolt and its table":
        "La tracción y la placa del bulón, la fuerza del bulón simple y su tabla",
    "The bond strength and the anchor capacity of a bolt: its pull-out":
        "La adherencia y el anclaje del bulón: su arrancamiento",
    "The shear capacity of a bolt": "La resistencia a corte del bulón",
    "The seismic coefficient, in the three failures": "El coeficiente sísmico, en las tres roturas",
    "The force of the water on the faces of each block, in the three failures":
        "La fuerza del agua sobre las caras de cada bloque, en las tres roturas",
    "The shear strength of the shotcrete, in the planar and wedge failures: the toppling does not take the "
    "shotcrete. Eurocode 7 does not deal with shotcrete, and its standards leave this factor at 1":
        "La resistencia a corte de la gunita, en la rotura plana y en cuña: el vuelco no tiene en cuenta la gunita. El "
        "Eurocódigo 7 no trata la gunita, y sus normas dejan este coeficiente en 1",
}
