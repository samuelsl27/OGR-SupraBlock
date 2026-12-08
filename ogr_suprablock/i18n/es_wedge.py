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
    "(over-design factor)": "(factor de sobredimensionamiento)",
    "With a design standard the factor of safety is an over-design factor: it must be greater than 1.":
        "Con una norma de diseño el factor de seguridad es un factor de sobredimensionamiento: debe ser mayor que 1.",
}
