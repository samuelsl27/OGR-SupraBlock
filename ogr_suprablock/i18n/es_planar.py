# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spanish of the planar failure in the window (spec 005): the orientation definition of «Project
Settings > Analysis» and the status bar."""

ES: dict[str, str] = {
    # «Project Settings > Analysis» (RF-17)
    "Orientation definition:": "Definición de orientación:",
    "Use true dip": "Buzamiento real",
    "Use apparent dip": "Buzamiento aparente",
    "True dip: the 3D block of each plane. Apparent dip: each plane projected on the dip direction of the slope "
    "face and extruded along the slope (the equivalent 2D block)":
        "Buzamiento real: el bloque 3D de cada plano. Buzamiento aparente: cada plano proyectado en la dirección "
        "de buzamiento de la cara del talud y extruido a lo largo del talud (el bloque 2D equivalente)",
    "Only the planar analysis uses it: tick «Planar»": "Solo la usa el análisis plano: marca «Plana»",
    # the status bar (RF-14, RF-15)
    "Planar: no planar block is formed": "Plana: no se forma ningún bloque plano",
    "Planar: stable without limit": "Plana: estable sin límite",
    "Planar FS: {fs}": "FS plana: {fs}",
    "Critical planar block: joint {joint}": "Bloque plano crítico: junta {joint}",
    "(2D equivalent)": "(2D equivalente)",
    "With the apparent dip each plane is projected on the dip direction of the slope face: the equivalent 2D "
    "block.":
        "Con el buzamiento aparente cada plano se proyecta en la dirección de buzamiento de la cara del talud: el "
        "bloque 2D equivalente.",
}
