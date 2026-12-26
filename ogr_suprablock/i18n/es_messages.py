# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spanish of the messages of the core (``core/messages.py``; specs 001 and 002)."""

ES: dict[str, str] = {
    # reading a project file
    "The file is not valid JSON: {detail}": "El fichero no es JSON válido: {detail}",
    "The file is not UTF-8 text": "El fichero no es texto UTF-8",
    "The file is not an OGR SupraBlock project": "El fichero no es un proyecto de OGR SupraBlock",
    "The file is of format version {found}, later than this program's {current}: open it with a later "
    "OGR SupraBlock": "El fichero es de la versión {found} del formato, posterior a la {current} de este "
                      "programa: ábrelo con un OGR SupraBlock más reciente",
    "There is no conversion from format version {found}": "No hay conversión desde la versión {found} del formato",
    "Converted from format {old} to {new}; it will be saved in {new}":
        "Convertido del formato {old} al {new}; se guardará en el {new}",
    "The wedges with a basal joint of this file were computed with an earlier version, which gave only the largest of each "
    "pair of joints and sometimes missed it: every one of them is now given, and the factor of safety may be lower":
        "Las cuñas con junta basal de este fichero se calcularon con una versión anterior, que solo daba la mayor de cada "
        "par de juntas y a veces se la saltaba: ahora se dan todas, y el factor de seguridad puede ser menor",
    "The slope length is automatic: the planar failure and the toppling are now computed with {length} of slope, no "
    "longer per metre; the results saved are computed again":
        "La longitud del talud es automática: la plana y el vuelco se calculan ahora con {length} de talud, ya no por "
        "metro; los resultados guardados se calculan de nuevo",
    # review R02-04, RF-4
    "The slope length is automatic: the planar failure and the toppling are now computed with {length} of slope, 25 "
    "in the unit of length of the project, no longer with {old}; the results saved are computed again":
        "La longitud del talud es automática: la plana y el vuelco se calculan ahora con {length} de talud, 25 en la "
        "unidad de longitud del proyecto, ya no con {old}; los resultados guardados se calculan de nuevo",
    "{name} cannot be opened: {reason}": "{name} no se puede abrir: {reason}",
    "{name} cannot be saved: {reason}": "{name} no se puede guardar: {reason}",
    "{name} has changed on disk since it was opened or saved":
        "{name} ha cambiado en el disco desde que se abrió o se guardó",
    "{path}: this version does not know this field (a later version of the format, or a mistake)":
        "{path}: esta versión no conoce este campo (una versión posterior del formato, o un error)",
    "{path}: the field is missing": "{path}: falta el campo",
    "{path}: expected {expected}, found {found}": "{path}: se esperaba {expected} y hay {found}",
    "{path}: the value must be a finite number, not {found}": "{path}: el valor debe ser un número finito, no {found}",
    "{path}: «{found}» is not one of: {allowed}": "{path}: «{found}» no es ninguno de: {allowed}",
    "{path}: the format version must be a whole number from 1, not {found}":
        "{path}: la versión del formato debe ser un número entero desde 1, no {found}",
    # ranges of the data (spec 002)
    "{path}: the value must be from {low} to {high}, not {found}":
        "{path}: el valor debe estar entre {low} y {high}, no {found}",
    "{path}: the value must be greater than {low} and less than {high}, not {found}":
        "{path}: el valor debe ser mayor que {low} y menor que {high}, no {found}",
    "{path}: the value must be greater than 0, not {found}": "{path}: el valor debe ser mayor que 0, no {found}",
    "{path}: the value must be 0 or greater, not {found}": "{path}: el valor debe ser 0 o mayor, no {found}",
    "{path}: the value must be from 0 to 90, not {found}; an upper face that goes down away from the crest is "
    "written with a positive dip and the dip direction turned 180°: {dip}° towards {direction}°":
        "{path}: el valor debe estar entre 0 y 90, no {found}; una cara superior que baja alejándose de la cresta se "
        "escribe con el buzamiento en positivo y la dirección de buzamiento girada 180°: {dip}° hacia {direction}°",
    "{path}: expected {count} numbers, found {found}": "{path}: se esperaban {count} números y hay {found}",
    "{path}: the value must be from {low} and less than {high}, not {found}":
        "{path}: el valor debe ser desde {low} y menor que {high}, no {found}",
    "{path}: «{found}» is not a colour written #rrggbb": "{path}: «{found}» no es un color escrito #rrggbb",
    # the joints (spec 003)
    "{path}: at least one joint property is needed": "{path}: hace falta al menos una propiedad de junta",
    "{path}: at least one joint set is needed": "{path}: hace falta al menos una familia",
    "{path}: at least one joint set must be in the analysis": "{path}: al menos una familia debe estar en el análisis",
    "{path}: the joint set «{name}» is in the analysis and has no orientation":
        "{path}: la familia «{name}» está en el análisis y no tiene ninguna orientación",
    "{path}: there is no joint property «{key}»": "{path}: no hay ninguna propiedad de junta «{key}»",
    "{path}: the key «{key}» is used twice": "{path}: la clave «{key}» está dos veces",
    "{path}: a key cannot be empty": "{path}: una clave no puede estar vacía",
    "The joint property «{name}» is used by the joints {joints} and by the base of toppling of the sets {sets}: "
    "give the one that replaces it": "La propiedad de junta «{name}» la usan las juntas {joints} y la base de vuelco "
                                     "de las familias {sets}: indica la que la sustituye",
    "{path}: the basal joint set needs at least one orientation":
        "{path}: la familia basal necesita al menos una orientación",
    "There is no joint {number}": "No hay ninguna junta {number}",
    "Joints {first} and {second} are parallel: they make no wedge":
        "Las juntas {first} y {second} son paralelas: no forman cuña",
    "Joint {joint}: its dip direction is {angle}° from {reference}°, beyond the lateral limits of ±{limits}° of "
    "its set": "Junta {joint}: su dirección de buzamiento está a {angle}° de {reference}°, fuera de los límites "
               "laterales de ±{limits}° de su familia",
    # the wedges (spec 004)
    "Joints {first} and {second}: neither of their traces on the slope face climbs to the crest, so the slope "
    "height cannot be measured on them":
        "Juntas {first} y {second}: ninguna de sus trazas en la cara del talud sube hasta la cresta, así que la "
        "altura del talud no se puede medir en ellas",
    "Joints {first} and {second} form no wedge: their line of intersection does not daylight on the slope face":
        "Las juntas {first} y {second} no forman cuña: su línea de intersección no aflora en la cara del talud",
    "Joints {first} and {second}: the wedge they form is not removable":
        "Juntas {first} y {second}: la cuña que forman no es removible",
    # R01-34
    "Joints {first} and {second}: no block is formed: the tension crack does not truncate the rear of the wedge":
        "Juntas {first} y {second}: no se forma ningún bloque: la grieta de tracción no recorta la parte trasera de "
        "la cuña",
    "Joints {first} and {second}: no block is formed: the tension crack crosses the slope face of the wedge; it "
    "must cut only its rear vertex":
        "Juntas {first} y {second}: no se forma ningún bloque: la grieta de tracción atraviesa la cara del talud de "
        "la cuña; solo debe cortar su vértice trasero",
    "Joints {first} and {second}: no block is formed: the tension crack leaves the slope face of the wedge behind "
    "it, with no rock in front":
        "Juntas {first} y {second}: no se forma ningún bloque: la grieta de tracción deja detrás la cara del "
        "talud de la cuña, sin roca por delante",
    "With a basal joint the slope length and the bench width must be given: without them the wedges grow "
    "without limit":
        "Con junta basal hay que dar la longitud del talud y la anchura de berma: sin ellas las cuñas crecen sin "
        "límite",
    "With a basal joint the tension crack is not considered yet: take it away or compute the tetrahedral wedge":
        "Con junta basal la grieta de tracción todavía no se considera: quítala o calcula la cuña tetraédrica",
    "Joints {first} and {second} with the basal joint B{basal}: the tension crack cannot be placed, because joint 1 "
    "and the basal joint do not meet on the slope face":
        "Juntas {first} y {second} con la junta basal B{basal}: la grieta de tracción no se puede situar, porque la "
        "junta 1 y la junta basal no se cortan en la cara del talud",
    "Joints {first} and {second} with the basal joint B{basal} form no removable wedge":
        "Las juntas {first} y {second} con la junta basal B{basal} no forman ninguna cuña removible",
    # the planar blocks (spec 005)
    "Joint {joint} forms no planar block: it does not daylight on the slope face (it dips {plane}° in section, "
    "the face {face}°)":
        "La junta {joint} no forma bloque plano: no aflora en la cara del talud (buza {plane}° en sección; la "
        "cara, {face}°)",
    "Joint {joint} forms no planar block: it does not meet the upper face behind the crest (it dips {plane}° in "
    "section, the upper face {upper}°)":
        "La junta {joint} no forma bloque plano: no corta la cara superior detrás de la cresta (buza {plane}° en "
        "sección; la cara superior, {upper}°)",
    "Joint {joint} forms no planar block with the slope": "La junta {joint} no forma bloque plano con el talud",
    "Joint {joint} forms no planar block: it dips {dip}°, not less than the slope face ({face}°), so it does not "
    "daylight": "La junta {joint} no forma bloque plano: buza {dip}°, no menos que la cara del talud ({face}°), así que "
                "no aflora",
    # R01-34
    "Joint {joint}: no block is formed: the tension crack does not truncate the rear of the block":
        "Junta {joint}: no se forma ningún bloque: la grieta de tracción no recorta la parte trasera del bloque",
    "Joint {joint}: no block is formed: the tension crack crosses the slope face of the block; it must cut only its "
    "rear":
        "Junta {joint}: no se forma ningún bloque: la grieta de tracción atraviesa la cara del talud del bloque; "
        "solo debe cortar su parte trasera",
    "Joint {joint}: no block is formed: the tension crack leaves the slope face of the block behind it, with no rock "
    "in front":
        "Junta {joint}: no se forma ningún bloque: la grieta de tracción deja detrás la cara del talud del bloque, "
        "sin roca por delante",
    # the toppling blocks (spec 006)
    "Joint {joint} forms no toppling blocks: the slope face ({face}° in section) is not steeper than the overall "
    "base inclination ({base}°)":
        "La junta {joint} no forma bloques de vuelco: la cara del talud ({face}° en sección) no es más inclinada "
        "que la base general ({base}°)",
    "Joint {joint} forms no toppling blocks: the base of its blocks ({block_base}°, perpendicular to the joint) is "
    "more inclined than the overall base ({base}°)":
        "La junta {joint} no forma bloques de vuelco: la base de sus bloques ({block_base}°, perpendicular a la "
        "junta) es más inclinada que la base general ({base}°)",
    "Joint {joint} forms no toppling blocks: the upper face ({upper}° in section) is not less inclined than the "
    "overall base ({base}°), so it never meets it":
        "La junta {joint} no forma bloques de vuelco: la cara superior ({upper}° en sección) no es menos inclinada "
        "que la base general ({base}°) y nunca la corta",
    "Joint {joint} forms no toppling blocks: the upper face dips into the slope ({upper}° in section) as much as "
    "the joint or more ({dip}°)":
        "La junta {joint} no forma bloques de vuelco: la cara superior buza hacia el macizo ({upper}° en sección) "
        "tanto o más que la junta ({dip}°)",
    "Joint {joint} forms no toppling blocks: the overhanging face ({face}° in section) leans past the normal to "
    "the joint ({limit}°)":
        "La junta {joint} no forma bloques de vuelco: la cara en voladizo ({face}° en sección) pasa de la normal a "
        "la junta ({limit}°)",
    "Joint {joint} forms no toppling block with the slope": "La junta {joint} no forma bloques de vuelco con el talud",
    # the loads (spec 008)
    "The blocks of joint {joint} may topple upslope": "Los bloques de la junta {joint} pueden volcar talud arriba",
    "Joint {joint}: the block flexure toppling takes a straight base perpendicular to the joint ({base}°), not the "
    "overall base inclination of the slope ({given}°)":
        "Junta {joint}: el vuelco con flexión toma una base recta perpendicular a la junta ({base}°), no la inclinación "
        "general de la base del talud ({given}°)",
    # review R01-25, RF-3
    "The design standard «{standard}» cancels the pressure on the slope face: its partial factor is 0":
        "La norma de diseño «{standard}» anula la presión sobre la cara del talud: su coeficiente parcial es 0",
    "The design standard «{standard}» cancels the pressure on the upper face: its partial factor is 0":
        "La norma de diseño «{standard}» anula la presión sobre la cara superior: su coeficiente parcial es 0",
    "The design standard «{standard}» cancels the point load {number}: its partial factor is 0":
        "La norma de diseño «{standard}» anula la carga puntual {number}: su coeficiente parcial es 0",
    "The design standard «{standard}» cancels the seismic load: its partial factor is 0":
        "La norma de diseño «{standard}» anula la carga sísmica: su coeficiente parcial es 0",
    "Joint {joint}: the point loads {rows} fall on no toppling block and are left out of its toppling":
        "Junta {joint}: las cargas puntuales {rows} no caen sobre ningún bloque de vuelco y no entran en su vuelco",
    # R02-01, RF-4
    # R02-15, RF-5
    "Joint {joint}: its bolts act with their whole tensile capacity, more than their pullout, plate or anchor allow, as "
    "the project settings say: its factor of safety may be too high":
        "Junta {joint}: sus bulones actúan con toda su capacidad a tracción, más de lo que permiten su arrancamiento, su "
        "placa o su anclaje, como dicen los ajustes del proyecto: su factor de seguridad puede ser demasiado alto",
    "Joints {joints}: their bolts act with their whole tensile capacity, more than their pullout, plate or anchor allow, "
    "as the project settings say: their factors of safety may be too high":
        "Juntas {joints}: sus bulones actúan con toda su capacidad a tracción, más de lo que permiten su arrancamiento, "
        "su placa o su anclaje, como dicen los ajustes del proyecto: sus factores de seguridad pueden ser demasiado altos",
    "Joint {joint}: the spot bolts {bolts} enter no toppling block along their length and are left out of its "
    "toppling":
        "Junta {joint}: los bulones sueltos {bolts} no entran en ningún bloque de vuelco en su longitud y quedan fuera "
        "de su vuelco",
    # R02-16, RF-4, RF-5
    "Joint {joint}: bolts that end inside its blocks act as a force couple, as the project settings say: its factor "
    "of safety may be too high":
        "Junta {joint}: hay bulones que acaban dentro de sus bloques y actúan como par, como dicen los ajustes del "
        "proyecto: su factor de seguridad puede ser demasiado alto",
    "Joints {joints}: bolts that end inside their blocks act as a force couple, as the project settings say: their "
    "factors of safety may be too high":
        "Juntas {joints}: hay bulones que acaban dentro de sus bloques y actúan como par, como dicen los ajustes del "
        "proyecto: sus factores de seguridad pueden ser demasiado altos",
    "Joint {joint}: spot bolts that end before the rock under its toppling blocks and hold none of them: {bolts}":
        "Junta {joint}: bulones sueltos que acaban antes de la roca bajo sus bloques de vuelco y no sostienen "
        "ninguno: {bolts}",
    "Joints {joints}: spot bolts that end before the rock under their toppling blocks and hold none of them: "
    "{bolts}":
        "Juntas {joints}: bulones sueltos que acaban antes de la roca bajo sus bloques de vuelco y no sostienen "
        "ninguno: {bolts}",
    # R02-08, RF-1
    "Spot bolts that go through no wedge, from a free face to beyond a joint, and hold none: {bolts}":
        "Bulones sueltos que no atraviesan ninguna cuña, de una cara libre a más allá de una junta, y no sostienen "
        "ninguna: {bolts}",
    "Spot bolts that go through no planar block, from a free face to beyond its joint, and hold none: {bolts}":
        "Bulones sueltos que no atraviesan ningún bloque plano, de una cara libre a más allá de su junta, y no "
        "sostienen ninguno: {bolts}",
    # review R01-36, RF-2: the same warnings once for several joints or samples
    "The blocks of joints {joints} may topple upslope": "Los bloques de las juntas {joints} pueden volcar talud arriba",
    "Joints {joints}: the point loads {rows} fall on no toppling block and are left out of their toppling":
        "Juntas {joints}: las cargas puntuales {rows} no caen sobre ningún bloque de vuelco y no entran en su vuelco",
    "Joints {joints}: the spot bolts {bolts} enter no toppling block along their length and are left out of their "
    "toppling":
        "Juntas {joints}: los bulones sueltos {bolts} no entran en ningún bloque de vuelco en su longitud y quedan "
        "fuera de su vuelco",
    "Joints {joints}: the block flexure toppling takes a straight base perpendicular to each joint, not the overall "
    "base inclination of the slope ({given}°)":
        "Juntas {joints}: el vuelco con flexión toma una base recta perpendicular a cada junta, no la inclinación "
        "general de la base del talud ({given}°)",
    "Joint {joint}: the block flexure toppling takes a straight base perpendicular to the joint of each sample, not "
    "the overall base inclination of the slope ({given}°)":
        "Junta {joint}: el vuelco con flexión toma una base recta perpendicular a la junta de cada muestra, no la "
        "inclinación general de la base del talud ({given}°)",
    "{message} (in {count} of {total} samples)": "{message} (en {count} de {total} muestras)",
    "{message} (in {count} of 1 sample)": "{message} (en {count} de 1 muestra)",  # review R01-23, RF-3
    # R01-34, RF-2
    "The tension crack does not reach the wedges of the pairs of joints {pairs}: they are computed without it":
        "La grieta de tracción no alcanza las cuñas de los pares de juntas {pairs}: se calculan sin ella",
    "The tension crack does not reach the planar blocks of the joints {joints}: they are computed without it":
        "La grieta de tracción no alcanza los bloques planos de las juntas {joints}: se calculan sin ella",
    # review R01-35: the critical tension crack
    "The slope has no tension crack: tick «Tension crack exists» in «Slope > Geometry…» to search the distance that "
    "gives the lowest factor of safety":
        "El talud no tiene grieta de tracción: marca «Hay grieta de tracción» en «Talud > Geometría…» para buscar la "
        "distancia que da el FS mínimo",
    "No distance of the tension crack forms the planar block of joint {joint} with the crack through it: there is no "
    "critical crack to search":
        "Ninguna distancia de la grieta de tracción forma el bloque plano de la junta {joint} con la grieta dentro: no "
        "hay grieta crítica que buscar",
    "The factor of safety of the planar block of joint {joint} does not depend on the distance of the tension crack "
    "(FS {fs}): no distance gives a lower one":
        "El FS del bloque plano de la junta {joint} no depende de la distancia de la grieta de tracción (FS {fs}): "
        "ninguna distancia da uno menor",
    # the support (spec 009)
    "{path}: at least one bolt property is needed": "{path}: hace falta al menos una propiedad de bulón",
    "{path}: there is no bolt property «{key}»": "{path}: no hay ninguna propiedad de bulón «{key}»",
    "{path}: the table of a user-defined bolt needs two points or more, with growing distances and no negative value":
        "{path}: la tabla de un bulón definido por el usuario necesita dos puntos o más, con distancias crecientes y "
        "ningún valor negativo",
    "The bolt property «{name}» is used by the bolt patterns {patterns} and the spot bolts {spots}: give them another "
    "one first": "La propiedad de bulón «{name}» la usan las mallas {patterns} y los bulones sueltos {spots}: dales "
                 "otra antes",
    "Shotcrete is not applied to the toppling": "La gunita no se aplica al vuelco",
    "Only one bolt pattern can be optimized": "Solo se puede optimizar una malla",
    "No spacing of the bolt pattern reaches the design factor of safety {design}: the least, {horizontal} × {vertical} "
    "m, is applied, with a factor of safety of {fs}{block}":
        "Ningún espaciado de la malla alcanza el FS de diseño {design}: se aplica el menor, {horizontal} × {vertical} m, "
        "con un FS de {fs}{block}",
    "; it is prevented by block {block} of the analysis {analysis}, of {volume} m³":
        "; lo impide el bloque {block} del análisis {analysis}, de {volume} m³",
    "; it is prevented by the toppling of joint {joint}": "; lo impide el vuelco de la junta {joint}",
    "The design factor of safety {design} is reached without bolts: the largest spacing searched, {horizontal} × "
    "{vertical} m, is applied":
        "El FS de diseño {design} se alcanza sin bulones: se aplica el mayor espaciado buscado, {horizontal} × "
        "{vertical} m",
    # the slope (spec 002)
    "The slope face and the upper face are parallel: they have no crest and do not form a slope":
        "La cara del talud y la cara superior son paralelas: no tienen cresta y no forman un talud",
    "The slope face rises from the crest: the upper face dips more than the slope face in its direction, and "
    "the two faces do not form a slope":
        "La cara del talud sube desde la cresta: la cara superior buza más que la cara del talud en su "
        "dirección y las dos caras no forman un talud",
    # review R02-04, RF-1
    "{path}: the automatic length follows the unit system of the project (25 of its unit of length); it is not given":
        "{path}: la longitud automática sigue al sistema de unidades del proyecto (25 de su unidad de longitud); no "
        "se da",
    # what a value is (the fields of the message above)
    "an object": "un objeto",
    "a list": "una lista",
    "a text": "un texto",
    "true or false": "verdadero o falso",
    "a whole number": "un número entero",
    "a number": "un número",
    # the water (spec 007)
    "{path}: a phreatic surface needs two points or more, not {found}":
        "{path}: una superficie freática necesita dos puntos o más, no {found}",
    "{path}: the x of each point of the phreatic surface must be greater than that of the point before "
    "({previous}), not {found}":
        "{path}: la x de cada punto de la superficie freática debe ser mayor que la del punto anterior "
        "({previous}), no {found}",
    "Missing phreatic surface: the joints are computed dry": "Falta la superficie freática: las juntas se calculan en seco",
    # review R02-10
    "Missing phreatic surface: the joints take only the ponded water":
        "Falta la superficie freática: las juntas toman solo el agua encharcada",
    "With the ponded water in the joints, the water reaches the percent filled of each block and its pressure is that of "
    "the depth under its surface; the place of the peak is not used, and the toppling is computed without the "
    "groundwater":
        "Con el agua encharcada en las juntas, el agua llega al porcentaje de llenado de cada bloque y su presión es la "
        "de la profundidad bajo su superficie; el lugar de la presión máxima no se usa, y el vuelco se calcula sin el "
        "agua subterránea",
    "«The ponded water enters the joints» acts on the wedge and the planar failure: in the toppling, the ponded water "
    "fills only the joints it covers":
        "«El agua encharcada entra por las juntas» actúa sobre la cuña y la rotura plana: en el vuelco, el agua "
        "encharcada llena solo las juntas que cubre",
    "The phreatic surface is not used: only the groundwater method «Water surface» uses it":
        "La superficie freática no se usa: solo la usa el método del agua subterránea «Superficie freática»",
    "The peak pressure at the base of the tension crack needs a tension crack: the joints are computed dry":
        "La presión máxima en la base de la grieta de tracción necesita una grieta: las juntas se calculan en seco",
    "«Percent filled» acts on the wedge and the planar failure: the toppling is computed dry":
        "«Por llenado» actúa sobre la cuña y la rotura plana: el vuelco se calcula en seco",
    "There is no phreatic surface to delete": "No hay superficie freática que borrar",
    # importing joints (spec 003)
    "{name} is not a file of joints this program reads {found}":
        "{name} no es un fichero de juntas que lea este programa {found}",
    "{name}: this program does not read the version {found} of the file":
        "{name}: este programa no lee la versión {found} del fichero",
    "{name}: the file does not say its version, so it is not read":
        "{name}: el fichero no dice su versión y no se lee",
    "{name}: the orientation format «{found}» is unknown": "{name}: no se conoce el formato de orientación «{found}»",
    "{name}: the archive has a member that is not safe to open ({found})":
        "{name}: el archivo tiene un miembro que no es seguro abrir ({found})",
    "{name}: the archive is too large to be opened": "{name}: el archivo es demasiado grande para abrirlo",
    "{name}: the file is damaged or incomplete ({found})": "{name}: el fichero está dañado o incompleto ({found})",
    "{name}: the archive has no joint data": "{name}: el archivo no tiene datos de juntas",
    "{name}: the columns are not those of an orientation (dip and dip direction, strike and dip, or trend and "
    "plunge of the pole): {found}":
        "{name}: las columnas no son las de una orientación (buzamiento y dirección de buzamiento, rumbo y "
        "buzamiento, o dirección e inmersión del polo): {found}",
    "{name} cannot be read: {reason}": "{name} no se puede leer: {reason}",
    "The file has no joint sets: there is no mean plane to import":
        "El fichero no tiene familias: no hay ningún plano medio que importar",
    "The file has no user planes": "El fichero no tiene planos de usuario",
    "Nothing would be imported with these options": "Con estas opciones no se importaría nada",
    # settings
    "{path}: the factors of the predefined standard «{name}» cannot be changed":
        "{path}: los coeficientes de la norma predefinida «{name}» no se pueden cambiar",
    "{path}: a partial factor must be a finite positive number, not {found}":
        "{path}: un coeficiente parcial debe ser un número finito positivo, no {found}",
    "{path}: a design standard needs a name": "{path}: una norma de diseño necesita un nombre",
    "{path}: there is already a design standard called «{name}»": "{path}: ya hay una norma de diseño llamada «{name}»",
    "{path}: at least one analysis must be active": "{path}: al menos un análisis debe estar activo",
    # review R02-04, RF-3
    "The slope length is automatic: the planar failure and the toppling are now computed with {length} of slope, 25 "
    "in the new unit of length, no longer with {old}":
        "La longitud del talud es automática: la plana y el vuelco se calculan ahora con {length} de talud, 25 en la "
        "nueva unidad de longitud, ya no con {old}",
    # the calculation
    "{analysis}: the calculation failed: {reason}": "{analysis}: el cálculo ha fallado: {reason}",
    "The calculation was cancelled: the results shown are out of date":
        "Se ha cancelado el cálculo: los resultados que se ven no corresponden al modelo",
    "{analysis}: analysis disabled in the project settings":
        "{analysis}: análisis desactivado en los ajustes del proyecto",
    # the API
    "There is no open project «{project_id}»": "No hay ningún proyecto abierto «{project_id}»",
    "The project has unsaved changes": "El proyecto tiene cambios sin guardar",
    "The project has never been saved: give a path": "El proyecto no se ha guardado nunca: indica una ruta",
    "There is nothing to undo": "No hay nada que deshacer",
    "There is nothing to redo": "No hay nada que rehacer",
    "There is no step {index} in the history": "No hay ningún paso {index} en el historial",
    "There is no operation «{name}»": "No hay ninguna operación «{name}»",
    # the API, the MCP server and the batch calculation (spec 017)
    "{operation} takes no argument «{argument}»; it takes: {arguments}":
        "{operation} no tiene ningún argumento «{argument}»; tiene: {arguments}",
    "{operation} needs the argument «{argument}»": "{operation} necesita el argumento «{argument}»",
    "{operation} failed unexpectedly ({kind}): {detail}": "{operation} ha fallado de forma inesperada ({kind}): {detail}",
    "Say which project: there are {count} open (give project_id)":
        "Di qué proyecto: hay {count} abiertos (da project_id)",
    "{path}: «{found}» is not a quantity; the quantities are: {allowed}":
        "{path}: «{found}» no es una magnitud; las magnitudes son: {allowed}",
    "{path}: «{found}» is not «units» or «internal»": "{path}: «{found}» no es «units» ni «internal»",
    "The queue has no project": "La cola no tiene ningún proyecto",
    "Give the folder where the results go": "Indica la carpeta donde van los resultados",
    "The results cannot be written in {folder}: {reason}": "Los resultados no se pueden escribir en {folder}: {reason}",
    "{name} is already in the queue: it is computed once": "{name} ya está en la cola: se calcula una vez",
    "{name} is not a project file (.ogrsb) nor a folder": "{name} no es un fichero de proyecto (.ogrsb) ni una carpeta",
    "There is no job «{job_id}»": "No hay ningún trabajo «{job_id}»",
    "{path} is outside the working folder {workdir}: files are written only inside it":
        "{path} está fuera de la carpeta de trabajo {workdir}: los ficheros solo se escriben dentro de ella",
}
