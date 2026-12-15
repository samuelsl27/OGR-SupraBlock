# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spanish of the toppling failure in the window (spec 006): the page «Project Settings > Toppling» and the
status bar. The name of the analysis, «Toppling», is in ``es_joints`` (spec 003)."""

ES: dict[str, str] = {
    # «Project Settings > Toppling» (RF-1)
    "Block generation:": "Generación de bloques:",
    "Equal area": "Igual área",  # as OGR-CoreBlock already translates it (its stereonet)
    "Goodman and Bray": "Goodman y Bray",
    "Equal area: the top of each block cuts the slope surface in its middle, so the blocks fill the section. "
    "Goodman and Bray: the heights of their paper (1976), which may jump when the spacing changes.":
        "Igual área: la cara superior de cada bloque corta la superficie del talud en su mitad y los bloques "
        "llenan la sección. Goodman y Bray: las alturas de su artículo (1976), que pueden saltar al cambiar el "
        "espaciado.",
    # spec 018, RF-1
    "Block toppling": "Vuelco de bloques",
    "Block flexure toppling": "Vuelco con flexión",
    "Toppling model:": "Modelo de vuelco:",
    "Block toppling: the blocks topple or slide on a stepped base (Goodman and Bray 1976). Block flexure toppling: on "
    "a straight base perpendicular to the joint, blocks that topple or slide alternate with columns that bend or shear "
    "through the intact rock (Amini, Majdi and Veshadi 2012); the moment the columns resist is calibrated against "
    "finite element results.":
        "Vuelco de bloques: los bloques vuelcan o deslizan sobre una base escalonada (Goodman y Bray 1976). Vuelco con "
        "flexión: sobre una base recta perpendicular a la junta, bloques que vuelcan o deslizan se alternan con "
        "columnas que flectan o rompen por corte a través de la roca intacta (Amini, Majdi y Veshadi 2012); el "
        "momento que resisten las columnas está calibrado con resultados de elementos finitos.",
    "Only the toppling analysis uses it: tick «Toppling» in «Analysis»":
        "Solo la usa el análisis de vuelco: marca «Vuelco» en «Análisis»",
    # the status bar (RF-20, RF-21)
    "Toppling: no toppling block is formed": "Vuelco: no se forma ningún bloque de vuelco",
    "Toppling FS: {fs}": "FS vuelco: {fs}",
    "Toppling FS: ≥ {fs}": "FS vuelco: ≥ {fs}",
    "Toppling FS: ≤ {fs}": "FS vuelco: ≤ {fs}",
    "Critical toppling joint: {joint}; blocks: {toppling} toppling, {sliding} sliding, {stable} stable":
        "Junta de vuelco crítica: {joint}; bloques: {toppling} vuelcan, {sliding} deslizan, {stable} estables",
    "Critical toppling joint: {joint}; blocks: {toppling} toppling, {sliding} sliding, {flexural} bending, "
    "{shearing} shearing, {stable} stable":
        "Junta de vuelco crítica: {joint}; bloques: {toppling} vuelcan, {sliding} deslizan, {flexural} flectan, "
        "{shearing} rompen por corte, {stable} estables",
    "The factor of safety of the toppling is kept between 0.1 and 25.":
        "El factor de seguridad del vuelco se mantiene entre 0,1 y 25.",
}
