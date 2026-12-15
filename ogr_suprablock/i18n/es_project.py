# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spanish of the project, its settings, its units and its history (spec 001).

The names of the unit systems are those of OGR-CoreBlock 012 («Metric» / «Métrico»); the symbols
of the units are never translated."""

ES: dict[str, str] = {
    # the dialog «Project Settings»
    "Project Settings": "Ajustes del proyecto",
    "Units": "Unidades",
    "Resulting units": "Unidades resultantes",
    "Analysis": "Análisis",
    "Analyses": "Análisis",
    "Analyses to compute:": "Análisis que se calculan:",
    "OK": "Aceptar",
    "Defaults…": "Por defecto…",
    "Make current settings the default": "Hacer de estos los valores por defecto",
    "Restore original program defaults": "Restaurar los de fábrica",
    # the unit systems of OGR-CoreBlock 012 and the quantities listed
    "Metric, stress as MPa": "Métrico, tensiones en MPa",
    "Metric, stress as kPa": "Métrico, tensiones en kPa",
    "Metric, stress as tonnes/m²": "Métrico, tensiones en tonnes/m²",
    "Imperial, stress as tons/ft²": "Imperial, tensiones en tons/ft²",
    "Imperial, stress as ksf": "Imperial, tensiones en ksf",
    "Imperial, stress as psf": "Imperial, tensiones en psf",
    "Length": "Longitud",
    "Force": "Fuerza",
    "Force per length": "Fuerza por longitud",
    "Stress": "Tensión",
    "Unit weight": "Peso específico",
    "Area": "Área",
    "Volume": "Volumen",
    # the history
    "Project settings": "Ajustes del proyecto",
    "History": "Historial",
    "Double-click a step to go back or forward to it.": "Haz doble clic en un paso para volver a él.",
    "Project as opened or created": "Proyecto tal como se abrió o se creó",
    "The project as it is now": "El proyecto tal como está ahora",
    "Close": "Cerrar",
    "Project {number}": "Proyecto {number}",
    # R01-04: the limit of the angle of Barton-Bandis
    "Limit the Barton-Bandis angle to 70°": "Limitar a 70° el ángulo de Barton-Bandis",
    "φr + JRC·log(JCS/σn) grows without limit at low normal stress; Barton and Choubey (1977) and Hoek (2007) advise "
    "not to pass 70°": "φr + JRC·log(JCS/σn) crece sin límite con tensiones normales bajas; Barton y Choubey (1977) y "
                       "Hoek (2007) aconsejan no pasar de 70°",
    "Untick it only to repeat a case computed without the limit, such as Miller (1988): between 70° and 90° the "
    "factor of safety soars, and from 90° on 70° is used.":
        "Desmárcala solo para repetir un caso calculado sin el tope, como Miller (1988): entre 70° y 90° el factor de "
        "seguridad se dispara, y a partir de 90° se usan 70°.",
}
