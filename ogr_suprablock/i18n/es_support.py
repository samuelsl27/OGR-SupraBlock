# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spanish of the support in the window (spec 009): the menu «Support», its four dialogs, the box of the force couple,
the status bar and the steps of the history. The messages of the core are in ``es_messages``."""

ES: dict[str, str] = {
    # the menu and its actions (RF-23)
    "Support": "Sostenimiento",
    "Bolt Properties…": "Propiedades de bulón…",
    "Bolt Patterns…": "Mallas de bulones…",
    "Spot Bolts…": "Bulones sueltos…",
    "Shotcrete…": "Gunita…",
    "Types of bolt, their capacities, active or passive, efficiency and shear":
        "Tipos de bulón, sus capacidades, activo o pasivo, eficiencia y corte",
    "Patterns of bolts on the slope face or the upper face, and the optimization of their spacing":
        "Mallas de bulones en la cara del talud o en la superior, y la optimización de su espaciado",
    "Single bolts at a point of the slope face or the upper face":
        "Bulones sueltos en un punto de la cara del talud o de la superior",
    "Shotcrete on the slope face: thickness, shear strength and unit weight":
        "Gunita en la cara del talud: espesor, resistencia a corte y peso específico",
    # review R01-25, RF-8: a spot bolt with a click
    "Place Spot Bolt": "Colocar bulón suelto",
    "Click on the slope face or the upper face of a 3D view to put a spot bolt there, normal to the face; Esc cancels":
        "Haz clic en la cara del talud o en la superior de una vista 3D para poner allí un bulón suelto, normal a la "
        "cara; Esc cancela",
    "There is no bolt property: define one in «Support > Bolt Properties…»":
        "No hay ninguna propiedad de bulón: define una en «Sostenimiento > Propiedades de bulón…»",
    "Click on the slope face or the upper face of a 3D view to place a spot bolt; Esc cancels":
        "Haz clic en la cara del talud o en la superior de una vista 3D para colocar un bulón suelto; Esc cancela",
    "That is not the slope face nor the upper face: click on one of them; Esc cancels":
        "Ahí no está la cara del talud ni la superior: haz clic en una de ellas; Esc cancela",
    "slope face": "cara del talud",
    "upper face": "cara superior",
    "Spot bolt {number} placed on the {face}: {along} along the crest, {down} from the crest":
        "Bulón suelto {number} colocado en la {face}: {along} a lo largo de la cresta, {down} desde la cresta",
    # R02-17: the place of a pattern with a click, and a bolt of a view
    "Select Location…": "Elegir en la vista…",
    "Click on the slope face or the upper face of a 3D view: a bolt of the first row goes there, with the rows below it "
    "on the slope face, behind it on the upper face":
        "Haz clic en la cara del talud o en la superior de una vista 3D: allí va un bulón de la primera fila, con las "
        "demás por debajo en la cara del talud y por detrás en la superior",
    "Click on the slope face or the upper face of a 3D view: a bolt of the first row of the pattern goes there; Esc "
    "cancels":
        "Haz clic en la cara del talud o en la superior de una vista 3D: allí va un bulón de la primera fila de la malla; "
        "Esc cancela",
    "{bolt} — {property}, {length}; double-click to edit it":
        "{bolt} — {property}, {length}; doble clic para editarlo",
    # R02-17: the bonded length in %
    "In %:": "En %:",
    "The bonded length of each bolt is this percentage of its own length, measured from its end":
        "La longitud adherida de cada bulón es este porcentaje de su propia longitud, medido desde su extremo",
    "Only with the bonded length in % of the bolt length": "Solo con la longitud adherida en % de la del bulón",
    "The bonded length is given in % of the bolt length": "La longitud adherida se da en % de la del bulón",
    "The bonded length must be over 0 % and up to 100 % of the bolt length":
        "La longitud adherida debe ser mayor que 0 % y como mucho el 100 % de la del bulón",
    # the steps of the history (RF-22)
    "Bolt properties": "Propiedades de bulón",
    "Bolt patterns": "Mallas de bulones",
    "Spot bolts": "Bulones sueltos",
    "Shotcrete": "Gunita",
    # the titles of the dialogs
    "Bolt Patterns": "Mallas de bulones",
    "Shotcrete properties": "Propiedades de la gunita",
    "Spot Bolts": "Bulones sueltos",
    # the bolt properties (RF-4)
    "Used by the bolt patterns {patterns} and the spot bolts {spots}":
        "La usan las mallas {patterns} y los bulones sueltos {spots}",
    "Used by the bolt patterns {patterns}": "La usan las mallas {patterns}",
    "Used by the spot bolts {spots}": "La usan los bulones sueltos {spots}",
    "{users}: give them another property first": "{users}: dales otra propiedad antes",
    # shotcrete (RF-10, RF-12)
    "Shotcrete applied to slope face": "Gunita aplicada a la cara del talud",
    "It acts only on the slope face of the wedges and the planar blocks.":
        "Solo actúa en la cara del talud de las cuñas y de los bloques planos.",
    "Tick «Shotcrete applied to slope face» to give its data":
        "Marca «Gunita aplicada a la cara del talud» para dar sus datos",
    # patterns and spot bolts (RF-5, RF-7, RF-9, RF-15, RF-18)
    "Add": "Añadir",
    "Bolt property:": "Propiedad de bulón:",
    "Bolt length:": "Longitud del bulón:",
    "Bolt length": "Longitud del bulón",
    "Orientation:": "Orientación:",
    "Trend:": "Dirección:",
    "Plunge:": "Inmersión:",
    "Installation face:": "Cara de instalación:",
    "Normal to selected face": "Normal a la cara elegida",
    "Trend & plunge": "Dirección e inmersión",
    "Square": "Cuadrado",
    "Rectangle": "Rectángulo",
    "Add one first with «Add»": "Añade uno antes con «Añadir»",
    "There is nothing to delete": "No hay nada que borrar",
    "Normal to the face: the bolts go into the rock perpendicular to it; these are the trend and plunge they take":
        "Normal a la cara: los bulones entran en la roca perpendiculares a ella; estas son la dirección y la inmersión "
        "que toman",
    "Bolt pattern configuration": "Configuración de la malla",
    "Horizontal spacing": "Espaciado horizontal",
    "Vertical spacing": "Espaciado vertical",
    "Horizontal offset": "Desfase horizontal",
    "Vertical offset": "Desfase vertical",
    "The vertical spacing and offset are measured along the face, perpendicular to the crest, from the crest; the "
    "horizontal ones along the crest from its mid-point.":
        "El espaciado y el desfase verticales se miden a lo largo de la cara, perpendiculares a la cresta, desde la "
        "cresta; los horizontales, a lo largo de la cresta desde su punto medio.",
    "Use intelligent support optimization": "Optimizar el espaciado",
    "Pattern:": "Patrón:",
    "Horizontal spacing interval": "Intervalo del espaciado horizontal",
    "Horizontal/vertical ratio": "Relación horizontal/vertical",
    "Pattern {number}": "Malla {number}",
    "Tick «Use intelligent support optimization» to give it": "Marca «Optimizar el espaciado» para darlo",
    "A square pattern has the ratio 1": "Un patrón cuadrado tiene la relación 1",
    "The optimization finds the spacing": "La optimización busca el espaciado",
    "Position": "Posición",
    "Along the crest from its mid-point": "A lo largo de la cresta desde su punto medio",
    "From the crest along the face": "Desde la cresta a lo largo de la cara",
    "A spot bolt acts on every block of the three failures whose face it is on.":
        "Un bulón suelto actúa en todo bloque de las tres roturas en cuya cara está.",
    "Spot bolt {number}": "Bulón suelto {number}",
    # the status bar (RF-16, RF-17)
    "Bolt pattern spacing: {horizontal} × {vertical} m": "Espaciado de la malla: {horizontal} × {vertical} m",
    # review R01-05, RF-5
    "Spacing applied in the last calculation: {horizontal} × {vertical} m":
        "Espaciado aplicado en el último cálculo: {horizontal} × {vertical} m",
    "Spacing applied in the last calculation: not computed yet":
        "Espaciado aplicado en el último cálculo: todavía sin calcular",
    "The largest spacing with which every block reaches the design factor of safety":
        "El mayor espaciado con el que todos los bloques alcanzan el FS de diseño",
    # R03-04: what the search gave, in the report, the API and the batch
    "A spacing with which every block reaches the design factor of safety was found, and it is applied":
        "Se encontró un espaciado con el que todos los bloques alcanzan el FS de diseño, y es el aplicado",
    "The design factor of safety {design} is reached without bolts: the largest spacing searched, {spacing}, is applied":
        "El FS de diseño {design} se alcanza sin bulones: se aplica el mayor espaciado buscado, {spacing}",
    "No spacing of the bolt pattern reaches the design factor of safety {design}: the least, {spacing}, is applied, with "
    "a factor of safety of {fs}":
        "Ningún espaciado de la malla alcanza el FS de diseño {design}: se aplica el menor, {spacing}, con un FS de {fs}",
    "This calculation searched no spacing: it uses the one given":
        "Este cálculo no buscó ningún espaciado: usa el dado",
    "The optimization finds the spacing of this pattern, and there is no result that belongs to the model: compute first":
        "La optimización busca el espaciado de esta malla y no hay resultados del modelo actual: calcule antes",
    "; it is prevented by block {block} of the analysis {analysis}, of {volume}":
        "; lo impide el bloque {block} del análisis {analysis}, de {volume}",
    "; it is prevented by the toppling: {joint}": "; lo impide el vuelco: {joint}",
    # the box of the force couple (RF-14)
    "Internal bolts act as a force couple": "Los bulones internos actúan como par",
    "Only with bolts: add them in «Support»": "Solo con bulones: añádelos en «Sostenimiento»",
    # the box of the tensile capacity alone (R02-15, RF-4)
    "Bolts with their tensile capacity alone": "Bulones solo con su capacidad a tracción",
    "To compare with programs that do so. It leaves out the pullout, the plate and the anchor of each bolt, so the "
    "factor of safety may be too high: do not use it to design.":
        "Para comparar con programas que lo hacen así. Deja fuera el arrancamiento, la placa y el anclaje de cada bulón, "
        "así que el factor de seguridad puede ser demasiado alto: no la uses para diseñar.",
    "Only with bolts that are neither a simple force nor user-defined: add them in «Support»":
        "Solo con bulones que no sean de fuerza simple ni definidos por el usuario: añádelos en «Sostenimiento»",
}
