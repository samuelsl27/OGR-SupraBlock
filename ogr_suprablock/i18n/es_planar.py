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
    "Critical planar block: {joint}": "Bloque plano crítico: {joint}",
    "(2D equivalent)": "(2D equivalente)",
    "With the apparent dip each plane is projected on the dip direction of the slope face: the equivalent 2D "
    "block.":
        "Con el buzamiento aparente cada plano se proyecta en la dirección de buzamiento de la cara del talud: el "
        "bloque 2D equivalente.",
    # review R01-35: the critical tension crack («Analysis > Critical Tension Crack…»)
    "Critical Tension Crack…": "Grieta crítica…",
    "Critical Tension Crack": "Grieta crítica",
    "Find the distance of the tension crack from the crest that gives the lowest factor of safety of the planar block "
    "in view":
        "Busca la distancia de la grieta de tracción a la cresta que da el FS mínimo del bloque plano en vista",
    "Tick «Tension crack exists» in «Slope > Geometry…» first":
        "Marca antes «Hay grieta de tracción» en «Talud > Geometría…»",
    "The planar failure is not computed: tick it in «Analysis > Project Settings…»":
        "La rotura plana no se calcula: márcala en «Análisis > Ajustes del proyecto…»",
    "The planar analysis has no block in view": "El análisis plano no tiene ningún bloque en vista",
    "The search of the critical tension crack was cancelled: nothing has changed":
        "Se ha cancelado la búsqueda de la grieta crítica: no ha cambiado nada",
    "Distance from crest: {distance}": "Distancia a la cresta: {distance}",
    "Factor of safety: {fs}": "Factor de seguridad: {fs}",
    "Searched from {start} to {end} behind the crest, with the dip of the crack and the rest of the model as they are":
        "Buscada de {start} a {end} detrás de la cresta, con el buzamiento de la grieta y el resto del modelo como "
        "están",
    "The tension crack is the slope's: its distance changes for the wedges too. It now is {distance}":
        "La grieta de tracción es la del talud: su distancia cambia también para las cuñas. Ahora está a {distance}",
    "Use This Distance": "Usar esta distancia",
    "There is no distance to use: the search found none": "No hay distancia que usar: la búsqueda no ha dado ninguna",
    "Put this distance in the model as that of the tension crack (Undo takes it away)":
        "Pone esta distancia en el modelo como la de la grieta de tracción («Deshacer» la quita)",
}
