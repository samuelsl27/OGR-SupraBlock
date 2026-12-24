# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spanish of the slope: its menu, its two dialogs, the figure and the steps of the history (spec
002). «Dip» and «Dip direction» are those of OGR-CoreBlock (``ogr_coreblock.ui``), the same words;
«Length» and «Unit weight» are already in ``es_project``."""

ES: dict[str, str] = {
    # review R01-25, RF-2; review R02-04, RF-2
    "With the default length the planar failure and the toppling take {length} of slope; the wedges are not limited":
        "Con la longitud automática la plana y el vuelco toman {length} de talud; las cuñas no se limitan",
    # the menu (RF-13, RF-15)
    "Geometry…": "Geometría…",
    "Properties…": "Propiedades…",
    "Slope face, upper face, overall base inclination and tension crack, with a figure":
        "Cara del talud, cara superior, inclinación general de la base y grieta de tracción, con una figura",
    "Unit weight of the rock and water of the slope": "Peso específico de la roca y agua del talud",
    # the dialogs and the steps of the history (RF-13, RF-15, RF-18)
    "Slope Geometry": "Geometría del talud",
    "Slope Properties": "Propiedades del talud",
    "Slope geometry": "Geometría del talud",
    "Slope properties": "Propiedades del talud",
    # the fields
    "Origin point": "Punto de origen",
    "Slope face": "Cara del talud",
    "Dip": "Buzamiento",
    "Dip direction": "Dirección de buzamiento",
    "Height": "Altura",
    "Overhanging": "Talud en voladizo",
    "Use default length": "Longitud automática",
    "Upper face": "Cara superior",
    "Use default bench width": "Anchura de berma automática",
    "Bench width": "Anchura de berma",
    "Overall base inclination (for toppling)": "Inclinación general de la base (para el vuelco)",
    "Inclination": "Inclinación",
    # review R02-25, RF-1: how the orientation of the crack varies
    "Orientation varies by": "La orientación varía por",
    "Distributions of dip and dip direction": "Distribuciones del buzamiento y de la dirección de buzamiento",
    "Fisher K": "K de Fisher",
    "Only with the Fisher distribution": "Solo con la distribución de Fisher",
    "Fisher distribution": "Distribución de Fisher",
    "Fisher dispersion": "Dispersión de Fisher",
    "With the Fisher distribution the plane varies as a whole: this distribution is kept and not sampled":
        "Con la distribución de Fisher varía el plano entero: esta distribución se guarda y no se muestrea",
    "Tension crack exists": "Hay grieta de tracción",
    "Distance from crest": "Distancia a la cresta",
    "Define minimum area": "Área mínima de grieta",
    "Minimum area": "Área mínima",
    "Material strength": "Resistencia del material",
    "The slope faces {facing}; its face is at {angle} in section":
        "El talud mira a {facing}; su cara está a {angle} en sección",
    # why a field is off (B6)
    "Untick «Use default length» to give a length": "Desmarca «Longitud automática» para dar una longitud",
    "Untick «Use default bench width» to give a bench width":
        "Desmarca «Anchura de berma automática» para dar una anchura",
    "Tick «Tension crack exists» to define the crack": "Marca «Hay grieta de tracción» para definir la grieta",
    "Tick «Tension crack exists» and «Define minimum area» to give a minimum area":
        "Marca «Hay grieta de tracción» y «Área mínima de grieta» para dar un área mínima",
    "Tick «Define minimum area» to give a minimum area": "Marca «Área mínima de grieta» para dar un área mínima",
    # the figure (RF-13, RF-14)
    "Slope height": "Altura del talud",
    "Slope length": "Longitud del talud",
    "Overall base inclination (toppling)": "Inclinación general de la base (vuelco)",
    "Slope face dip": "Buzamiento de la cara",
    "Upper face dip": "Buzamiento de la cara superior",
    "Tension crack": "Grieta de tracción",
    "Origin": "Origen",
    "{field}: {reason}": "{field}: {reason}",
    # review R01-29, RF-1: a negative dip of the upper face
    "{field}: {reason}; an upper face that goes down away from the crest is written with a positive dip and the dip "
    "direction turned 180°: {dip} towards {direction}":
        "{field}: {reason}; una cara superior que baja alejándose de la cresta se escribe con el buzamiento en positivo "
        "y la dirección de buzamiento girada 180°: {dip} hacia {direction}",
    # review R02-23, RF-2: the button names the plane written too
    "Use {dip} towards {direction} (it is {before} towards {towards})":
        "Usar {dip} hacia {direction} (es {before} hacia {towards})",
    "The same plane with a positive dip. It is turned from the dip direction written now: write that direction first":
        "El mismo plano con el buzamiento en positivo. Se gira desde la dirección de buzamiento escrita ahora: escribe "
        "antes esa dirección",
    # review R02-23, RF-3: the upper face that does not follow the slope face
    "Turn to {direction} too": "Girar también a {direction}",
    "The slope face no longer has the dip direction of the upper face, {direction}: turn the upper face with it":
        "La cara del talud ya no tiene la dirección de buzamiento de la cara superior, {direction}: gira la cara superior "
        "con ella",
    # spec 018, RF-3: the intact rock of the block flexure toppling
    "Shear strength of the intact rock (Mohr-Coulomb)": "Resistencia al corte de la roca intacta (Mohr-Coulomb)",
}
