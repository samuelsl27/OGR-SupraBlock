# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spanish of the persistence analysis and the bench design (spec 013): the messages, the dialog, the results and the
orders."""

ES: dict[str, str] = {
    # the messages of the core
    "{path}: it must be a number greater than 0, not {found}": "{path}: debe ser un número mayor que 0, no {found}",
    "{path}: the angle must be greater than 0° and at most {top}°, not {found}":
        "{path}: el ángulo debe ser mayor que 0° y como mucho {top}°, no {found}",
    "{path}: the position must be from 0 (crest) to 1 (toe), not {found}":
        "{path}: la posición debe ir de 0 (cresta) a 1 (pie), no {found}",
    "{path}: the number of backbreak cells must be a whole number from 1 to {most}, not {found}":
        "{path}: el número de celdas de retroexcavación debe ser un entero de 1 a {most}, no {found}",
    "{path}: the maximum angle ({found}°) cannot be less than the minimum ({minimum}°)":
        "{path}: el ángulo máximo ({found}°) no puede ser menor que el mínimo ({minimum}°)",
    "{path}: the design threshold must be greater than 0 % and at most 100 %, not {found}":
        "{path}: el umbral de diseño debe ser mayor que 0 % y como mucho 100 %, no {found}",
    "{path}: the swelling factor must be at least 1, not {found}":
        "{path}: el coeficiente de esponjamiento debe ser al menos 1, no {found}",
    "Not with a tension crack: remove it to use the persistence or the bench design":
        "No con grieta de tracción: quítela para usar la persistencia o el diseño de banco",
    "Not with a basal joint: use the wedge shape «wedge» to use the persistence or the bench design":
        "No con junta basal: use la forma de cuña «cuña» para usar la persistencia o el diseño de banco",
    "Only in a probabilistic analysis": "Solo en análisis probabilístico",
    "Joints {first} and {second}: the wedge from the sampled point passes the bench width or the slope length":
        "Juntas {first} y {second}: la cuña desde el punto muestreado pasa la anchura de berma o la longitud del talud",
    "Joints {first} and {second}: the wedge needs a longer joint than the one sampled":
        "Juntas {first} y {second}: la cuña necesita una junta más larga que la muestreada",
    "Joint {joint}: the block from the sampled point passes the bench width":
        "Junta {joint}: el bloque desde el punto muestreado pasa la anchura de berma",
    "Joint {joint}: the block needs a longer joint than the one sampled":
        "Junta {joint}: el bloque necesita una junta más larga que la muestreada",
    "Persistence of joint 1": "Persistencia de la junta 1",
    "Persistence of joint 2": "Persistencia de la junta 2",
    "Trace length of joint 1": "Longitud de traza de la junta 1",
    "Trace length of joint 2": "Longitud de traza de la junta 2",
    "Position of the intersection on the face": "Posición del punto de corte en la cara",
    "{angle}°: the face is not steeper than the inter-ramp angle ({ira}°): no bench":
        "{angle}°: la cara no es más empinada que el ángulo entre rampas ({ira}°): no hay berma",
    "{analysis}: there is no bench design in the result of the model":
        "{analysis}: no hay diseño de banco en el resultado del modelo",
    "There is no bench face angle {angle}° in the bench design": "No hay ángulo de cara de banco {angle}° en el diseño",
    # the progress (RF-18)
    "Wedge, bench design: samples": "Cuña, diseño de banco: muestras",
    "Planar, bench design: samples": "Plana, diseño de banco: muestras",
    "Toppling, bench design: samples": "Vuelco, diseño de banco: muestras",
    # the orders (RF-1, RF-8, RF-19)
    "Persistence Analysis…": "Análisis de persistencia…",
    "Joints of finite length: the blocks that can form, or the size they can have":
        "Juntas de longitud finita: los bloques que pueden formarse, o el tamaño que pueden tener",
    "Bench Design…": "Diseño de banco…",
    "Sweep the bench face angle: probability of failure, minimum bench width and backbreak cells":
        "Barre el ángulo de cara de banco: probabilidad de rotura, anchura mínima de berma y celdas de retroexcavación",
    "Bench Design Results…": "Resultados del diseño de banco…",
    "For each bench face angle, the probability of failure, the normalized frequency and the minimum bench width; for "
    "each backbreak cell, its probabilities":
        "Para cada ángulo de cara de banco, la probabilidad de rotura, la frecuencia normalizada y la anchura mínima de "
        "berma; para cada celda de retroexcavación, sus probabilidades",
    "There is no bench design in the results of the model: tick it in «Analysis > Bench Design…» and compute":
        "No hay diseño de banco en los resultados del modelo: márquelo en «Análisis > Diseño de banco…» y calcule",
    # the dialog (RF-2 to RF-9)
    "Persistence Analysis and Bench Design": "Análisis de persistencia y diseño de banco",
    "Persistence": "Persistencia",
    "Bench Design": "Diseño de banco",
    "Persistence analysis": "Análisis de persistencia",
    "Joint length": "Longitud de junta",
    "Joint spacing": "Espaciado de juntas",
    "Trace length": "Longitud de traza",
    "Large (lower bound of the probability of failure)": "Grande (cota inferior de la probabilidad de rotura)",
    "Small, ubiquitous joints (upper bound)": "Pequeño, juntas ubicuas (cota superior)",
    "{joint}: finite length (mean)": "{joint}: longitud finita (media)",
    "A joint not ticked is infinite. Large spacing: one trace of each joint on the face, the point where they meet "
    "anywhere between the toe and the crest; a block longer than the joint is not formed. Small spacing: the block is "
    "reduced until it fits. Joint 1 and joint 2 are those of each pair. In the planar failure only joint 1, the "
    "sliding plane, counts: with the slope length given, by the largest dimension of the plane, and small spacing "
    "reduces its section by the ratio of the persistence to it, its length along the crest staying; per metre or by "
    "trace length, by its length in section. The toppling takes no persistence. Only in a probabilistic analysis.":
        "Una junta sin marcar es infinita. Espaciado grande: una traza de cada junta en la cara, con su punto de corte en "
        "cualquier lugar entre el pie y la cresta; un bloque más largo que la junta no se forma. Espaciado pequeño: el "
        "bloque se reduce hasta que cabe. La junta 1 y la junta 2 son las de cada pareja. En la rotura plana solo cuenta "
        "la junta 1, el plano de deslizamiento: con la longitud del talud dada, por la mayor dimensión del plano, y el "
        "espaciado pequeño reduce su sección en la razón entre la persistencia y ella, sin cambiar su largo a lo largo "
        "de la cresta; por metro o por longitud de traza, por su longitud en la sección. El vuelco no tiene "
        "persistencia. Solo en análisis probabilístico.",
    "Bench design": "Diseño de banco",
    "Bench": "Berma",
    "Fixed bench width": "Anchura de berma fija",
    "Fixed inter-ramp angle": "Ángulo entre rampas fijo",
    "Inter-ramp angle": "Ángulo entre rampas",
    "Number of backbreak cells": "Número de celdas de retroexcavación",
    "Minimum bench face angle": "Ángulo mínimo de cara de banco",
    "Maximum bench face angle": "Ángulo máximo de cara de banco",
    "Interval of the bench face angle": "Intervalo del ángulo de cara de banco",
    "Design threshold (%)": "Umbral de diseño (%)",
    "Swelling factor": "Coeficiente de esponjamiento",
    "Angle of repose of the failed rock": "Ángulo de reposo del material caído",
    "Each bench face angle is computed with the same samples, its dip fixed: the distribution of the dip of the slope "
    "face and that of the bench width are kept and not sampled. The first analysis takes the persistence of the other "
    "tab only when «Persistence analysis» is ticked; without it the joints are infinite, as in the probabilistic "
    "analysis of each angle. A second analysis, with large spacing and infinite joints, gives the probability of "
    "sliding of each cell. The spill width is that of Gibson et al. (2006).":
        "Cada ángulo de cara de banco se calcula con las mismas muestras y su buzamiento fijo: las distribuciones del "
        "buzamiento de la cara y de la anchura de berma se conservan y no se muestrean. El primer análisis toma la "
        "persistencia de la otra pestaña solo si está marcado «Análisis de persistencia»; sin él las juntas son "
        "infinitas, como en el probabilístico de cada ángulo. Un segundo análisis, con espaciado grande y juntas "
        "infinitas, da la probabilidad de deslizamiento de cada celda. La anchura de derrame es la de Gibson et al. "
        "(2006).",
    "Tick «Persistence analysis» first: without it the joints are infinite, also in the bench design":
        "Marque antes «Análisis de persistencia»: sin él las juntas son infinitas, también en el diseño de banco",
    "Tick the joint: without it the joint is infinite": "Marque la junta: sin marcar es infinita",
    "Tick «Bench design» first": "Marque antes «Diseño de banco»",
    "The bench width comes from the inter-ramp angle": "La anchura de berma sale del ángulo entre rampas",
    "The inter-ramp angle comes from the bench width": "El ángulo entre rampas sale de la anchura de berma",
    "The bench design is on: it sweeps the dip of the face and gives the bench width, so their distributions are kept "
    "and not sampled":
        "El diseño de banco está activo: barre el buzamiento de la cara y da la anchura de berma, así que sus "
        "distribuciones se conservan y no se muestrean",
    # the results (RF-11 to RF-16, RF-19)
    "Bench Design Results": "Resultados del diseño de banco",
    "Backbreak cells of the bench face angle": "Celdas de retroexcavación del ángulo de cara de banco",
    "Steepest bench face angle whose minimum bench width fits the bench: {angle}":
        "Ángulo de cara de banco más empinado cuya anchura mínima cabe en la berma: {angle}",
    "Bench face angle with a normalized frequency of {share} (threshold {threshold} %): {angle}":
        "Ángulo de cara de banco con frecuencia normalizada {share} (umbral {threshold} %): {angle}",
    "none": "ninguno",
    "The toppling is only swept: it has no backbreak cells, volume nor minimum bench width":
        "El vuelco solo se barre: no tiene celdas de retroexcavación, volumen ni anchura mínima de berma",
    "Bench face angle (°)": "Ángulo de cara de banco (°)",
    "Bench width ({unit})": "Anchura de berma ({unit})",
    "Failed blocks (FS < {fs})": "Bloques que fallan (FS < {fs})",
    "Total probability of failure": "Probabilidad total de rotura",
    "Total probability of sliding": "Probabilidad total de deslizamiento",
    "Normalized frequency of failed blocks (to 90°)": "Frecuencia normalizada de bloques que fallan (respecto a 90°)",
    "Mean volume of failed blocks ({unit})": "Volumen medio de los bloques que fallan ({unit})",
    "Backbreak at {threshold} % ({unit})": "Retroexcavación al {threshold} % ({unit})",
    "Spill width at {threshold} % ({unit})": "Anchura de derrame al {threshold} % ({unit})",
    "Minimum bench width ({unit})": "Anchura mínima de berma ({unit})",
    "Backbreak cell ({unit})": "Celda de retroexcavación ({unit})",
    "Probability of occurrence": "Probabilidad de ocurrencia",
    "Cumulative probability of occurrence": "Probabilidad de ocurrencia acumulada",
    "Valid blocks (second analysis)": "Bloques válidos (segundo análisis)",
    "Probability of sliding": "Probabilidad de deslizamiento",
    "Probability of failure": "Probabilidad de rotura",
    "unreliable: fewer than {count} valid blocks": "poco fiable: menos de {count} bloques válidos",
    "not applicable": "no aplicable",
    "no block fails": "ningún bloque falla",
    "The probability of sliding of each cell comes from a second analysis, separate from the first: large joint spacing "
    "and infinite joints, so that every block the geometry admits is formed.":
        "La probabilidad de deslizamiento de cada celda sale de un segundo análisis, independiente del primero: "
        "espaciado grande y juntas infinitas, para que se forme todo bloque que la geometría admite.",
    # R01-37, RF-3: the persistence of the first analysis
    "First analysis without the persistence analysis: infinite joints, as the probabilistic analysis of each angle.":
        "Primer análisis sin análisis de persistencia: juntas infinitas, como el probabilístico de cada ángulo.",
    "First analysis with the persistence analysis: {spacing} joint spacing, joint length as {length}; {joints}.":
        "Primer análisis con análisis de persistencia: espaciado {spacing}, longitud de junta como {length}; {joints}.",
    "large": "grande",
    "small (ubiquitous joints)": "pequeño (juntas ubicuas)",
    "persistence": "persistencia",
    "joint 1 (the sliding plane)": "junta 1 (el plano de deslizamiento)",
    "{joint} infinite": "{joint} infinita",
    "{joint} of {mean} {unit}": "{joint} de {mean} {unit}",
    "{joint} of mean {mean} {unit}, sampled": "{joint} de media {mean} {unit}, muestreada",
}
