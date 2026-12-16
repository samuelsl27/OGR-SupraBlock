# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spanish of the failure mode filter and the scaling of the blocks (spec 015): the messages, the dialogs, the columns,
the status bar and the orders."""

ES: dict[str, str] = {
    # the messages of the core
    "Not with scaled blocks: press «Maximize» in «Analysis > Scale Block…» to use the persistence or the bench design":
        "No con bloques escalados: pulse «Bloque máximo» en «Análisis > Escalar bloque…» para usar la persistencia o "
        "el diseño de banco",
    "The mode filter excludes every block": "El filtro de modos excluye todos los bloques",
    "{analysis}: the mode filter excludes every block": "{analysis}: el filtro de modos excluye todos los bloques",
    # review R01-12: the minimum size of the blocks
    "Every block is smaller than the minimum size": "Todos los bloques son menores que el tamaño mínimo",
    "The mode filter and the minimum size exclude every block":
        "El filtro de modos y el tamaño mínimo excluyen todos los bloques",
    "Not with the persistence analysis or the bench design: turn them off in «Analysis > Persistence Analysis…» to "
    "scale the blocks":
        "No con el análisis de persistencia ni con el diseño de banco: desactívelos en «Análisis > Análisis de "
        "persistencia…» para escalar los bloques",
    "{path}: only the wedge and the planar failure are scaled, not «{found}»":
        "{path}: solo se escalan la cuña y la rotura plana, no «{found}»",
    "{path}: there is no scaling parameter «{found}»": "{path}: no hay ningún parámetro de escala «{found}»",
    # the orders
    "Scale Block…": "Escalar bloque…",
    "Scale the blocks of the active view down to the trace length, persistence, volume or weight seen":
        "Reducir los bloques de la vista activa a la longitud de traza, persistencia, volumen o peso observados",
    "Failure Mode Filter…": "Filtro de modos de rotura…",
    "Leave out the wedges and planar blocks of the failure modes not ticked: they count as invalid":
        "Dejar fuera las cuñas y los bloques planos de los modos de rotura no marcados: cuentan como inválidos",
    "Click the view of the wedge or of the planar failure first: the blocks of the active view are scaled":
        "Pulse antes en la vista de la cuña o de la rotura plana: se escalan los bloques de la vista activa",
    # the steps of the history
    "Mode filter": "Filtro de modos",
    "Scale block": "Escalar bloque",
    # the dialog of the filter
    "Failure Mode Filter": "Filtro de modos de rotura",
    "Apply failure mode filter": "Aplicar el filtro de modos",
    "Select All": "Seleccionar todo",
    "Blocks": "Bloques",
    "Allow sliding on joints 1 and 2": "Admitir deslizamiento por las juntas 1 y 2",
    "Allow sliding on joint 1 only": "Admitir deslizamiento solo por la junta 1",
    "Allow sliding on joint 2 only": "Admitir deslizamiento solo por la junta 2",
    "Allow sliding on the basal joint only": "Admitir deslizamiento solo por la junta basal",
    "Allow sliding on joint 1 and the basal joint": "Admitir deslizamiento por la junta 1 y la basal",
    "Allow sliding on joint 2 and the basal joint": "Admitir deslizamiento por la junta 2 y la basal",
    "Allow infinitely stable blocks": "Admitir bloques infinitamente estables",
    "Allow blocks to slide upslope": "Admitir bloques que deslizan talud arriba",
    "Allow blocks to lose contact with the joints": "Admitir bloques que pierden contacto con las juntas",
    "A block that no force can move has an infinite factor of safety. Excluded, it is invalid: the valid blocks go "
    "down and the probability of sliding (failed / valid) goes up; the probability of failure (failed / generated) "
    "does not change.":
        "Un bloque que ninguna fuerza puede mover tiene un factor de seguridad infinito. Excluido, es inválido: bajan "
        "los bloques válidos y sube la probabilidad de deslizamiento (rotos / válidos); la probabilidad de rotura "
        "(rotos / generados) no cambia.",
    "A block that slides on one or two joints in a direction that rises (pushed by the water, a load or the "
    "earthquake).":
        "Un bloque que desliza por una o dos juntas en una dirección que sube (empujado por el agua, una carga o el "
        "sismo).",
    "A block that leaves every joint: it falls, or the upward forces lift it.":
        "Un bloque que se separa de todas las juntas: cae, o las fuerzas hacia arriba lo levantan.",
    "A block that does not pass the filter is invalid: it counts among the blocks generated but not among the valid "
    "ones, so the critical block, the probability of failure, the charts and the exports change. A planar block "
    "slides on its plane, joint 1. The filter acts on the wedge and the planar failure only: the toppling has no "
    "failure mode filter.":
        "Un bloque que no pasa el filtro es inválido: cuenta entre los bloques generados pero no entre los válidos, así "
        "que cambian el bloque crítico, la probabilidad de rotura, las gráficas y las exportaciones. Un bloque plano "
        "desliza por su plano, la junta 1. El filtro actúa solo sobre la cuña y la rotura plana: el vuelco no tiene "
        "filtro de modos de rotura.",
    "Tick «Apply failure mode filter» first": "Marque antes «Aplicar el filtro de modos»",
    "Only with the wedge shape «basal joint»": "Solo con la forma de cuña «junta basal»",
    # the modes a block is excluded for
    "Sliding on joints 1 and 2": "Deslizamiento por las juntas 1 y 2",
    "Sliding on joint 1 only": "Deslizamiento solo por la junta 1",
    "Smaller than the minimum size": "Menor que el tamaño mínimo",
    "Sliding on joint 2 only": "Deslizamiento solo por la junta 2",
    "Sliding on the basal joint only": "Deslizamiento solo por la junta basal",
    "Sliding on joint 1 and the basal joint": "Deslizamiento por la junta 1 y la basal",
    "Sliding on joint 2 and the basal joint": "Deslizamiento por la junta 2 y la basal",
    "Infinitely stable": "Infinitamente estable",
    "Sliding upslope": "Deslizamiento talud arriba",
    "Losing contact with the joints": "Pérdida de contacto con las juntas",
    # the status bar
    "Mode filter: excludes {modes}": "Filtro de modos: excluye {modes}",
    "The blocks of these modes count as invalid: «Analysis > Failure Mode Filter…»":
        "Los bloques de estos modos cuentan como inválidos: «Análisis > Filtro de modos de rotura…»",
    # the dialog of the scaling
    "Scale Block: Wedge": "Escalar bloque: cuña",
    "Scale Block: Planar": "Escalar bloque: plana",
    "Trace lengths": "Longitudes de traza",
    "Maximum persistence": "Persistencia máxima",
    "Block data": "Datos del bloque",
    "Failure plane": "Plano de rotura",
    "Scaling value": "Valor de escala",
    "Maximize": "Bloque máximo",
    "Clear every scaling value: back to the maximum block": "Quitar todos los valores de escala: volver al bloque máximo",
    "No block is scaled": "No hay ningún bloque escalado",
    "Tick the parameter to scale by it": "Marque el parámetro para escalar con él",
    # review R01-12: the minimum size of the blocks in the dialog of the filter, the status bar and the views
    "Minimum block size": "Tamaño mínimo del bloque",
    "Minimum volume": "Volumen mínimo",
    "Minimum weight": "Peso mínimo",
    "Tick the minimum to set its value": "Marque el mínimo para darle valor",
    "A wedge or a planar block smaller than a minimum ticked is left out of the results: it counts as a valid block "
    "that does not fail. It acts whether the filter is applied or not; the toppling has no minimum size.":
        "Una cuña o un bloque plano menor que un mínimo marcado queda fuera de los resultados: cuenta como bloque "
        "válido que no falla. Actúa con el filtro aplicado o sin él; el vuelco no tiene tamaño mínimo.",
    "Minimum size: 1 block left out": "Tamaño mínimo: 1 bloque fuera",
    "Minimum size: {count} blocks left out": "Tamaño mínimo: {count} bloques fuera",
    "{parts}. They count as valid blocks that do not fail: «Analysis > Failure Mode Filter…»":
        "{parts}. Cuentan como bloques válidos que no fallan: «Análisis > Filtro de modos de rotura…»",
    "{analysis}: every block is smaller than the minimum size":
        "{analysis}: todos los bloques son menores que el tamaño mínimo",
    "{analysis}: the mode filter and the minimum size exclude every block":
        "{analysis}: el filtro de modos y el tamaño mínimo excluyen todos los bloques",
    "The slope has no tension crack": "El talud no tiene grieta de tracción",
    "Each block is scaled down, never up, until every value ticked is met; with several, the one that gives the "
    "smallest block. The values apply to every block of every pair and of every sample, each joint 1 and joint 2 "
    "being those of its pair; the weight is the volume times the unit weight of the rock.":
        "Cada bloque se reduce, nunca se agranda, hasta cumplir todos los valores marcados; con varios, el que da el "
        "bloque más pequeño. Los valores se aplican a cada bloque de cada pareja y de cada muestra, siendo la junta 1 y "
        "la junta 2 las de su pareja; el peso es el volumen por el peso específico de la roca.",
    "With a given slope length the whole block is scaled, its length too; with the automatic length, only its section, "
    "per metre.":
        "Con la longitud del talud dada se escala todo el bloque, también su longitud; con la longitud automática, solo "
        "su sección, por metro.",
    # the columns and the table
    "Block Scaling Factor": "Factor de escalado",
    "Scaled By": "Escalado por",
    "Trace Length (Basal Joint)": "Longitud de la traza (junta basal)",
    "Persistence (Basal Joint)": "Persistencia (junta basal)",
    "Trace Length (Tension Crack)": "Longitud de la traza (grieta de tracción)",
    "Persistence (Tension Crack)": "Persistencia (grieta de tracción)",
    "Trace length (joint 1)": "Longitud de traza (junta 1)",
    "Trace length (joint 2)": "Longitud de traza (junta 2)",
    "Trace length (tension crack)": "Longitud de traza (grieta de tracción)",
    "Trace length (basal joint)": "Longitud de traza (junta basal)",
    "Maximum persistence (joint 1)": "Persistencia máxima (junta 1)",
    "Maximum persistence (joint 2)": "Persistencia máxima (junta 2)",
    "Maximum persistence (tension crack)": "Persistencia máxima (grieta de tracción)",
    "Maximum persistence (basal joint)": "Persistencia máxima (junta basal)",
    "Maximum persistence (failure plane)": "Persistencia máxima (plano de rotura)",
    "Excluded By": "Excluido por",
    "Excluded by the failure mode filter: it counts as invalid and is not drawn":
        "Excluido por el filtro de modos de rotura: cuenta como inválido y no se dibuja",
    "Show the blocks excluded by the mode filter": "Mostrar los bloques excluidos por el filtro de modos",
    "Add to the table, in italics and after the others, the blocks the failure mode filter leaves out, with the mode "
    "that excludes each":
        "Añadir a la tabla, en cursiva y tras los demás, los bloques que deja fuera el filtro de modos de rotura, con el "
        "modo que excluye cada uno",
}
