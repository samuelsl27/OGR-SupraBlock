# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spanish of the example models (R02-22): the menu, and the texts of the files of ``ogr_suprablock/examples``."""

ES: dict[str, str] = {
    "Open Example": "Abrir ejemplo",
    "An example: File > Project Summary says what it is and its published result":
        "Un ejemplo: Archivo > Resumen del proyecto dice qué es y su resultado publicado",
    "There is no example «{key}»; there are: {keys}": "No hay ningún ejemplo «{key}»; hay: {keys}",
    # the names of the joints and the bolts
    "Joint set 1": "Familia 1",
    "Joint property 1": "Propiedad de junta 1",
    "Joint property 2": "Propiedad de junta 2",
    "Bolt property 1": "Propiedad de bulón 1",
    # planar_priest
    "Planar - tension crack with water (Priest)": "Plana - grieta de tracción con agua (Priest)",
    "Planar failure, deterministic": "Rotura plana, determinista",
    "A block on a plane dipping 30° under a face of 60°, 30 m high, with a vertical tension crack 25 % full of water.":
        "Un bloque sobre un plano que buza 30° en un talud de 60° y 30 m de altura, con una grieta de tracción vertical "
        "llena de agua al 25 %.",
    "Per metre of slope. The water pressure is largest at the base of the crack and nil at the toe.":
        "Por metro de talud. La presión del agua es máxima en la base de la grieta y nula en el pie.",
    "Published result: FS = 1.049.": "Resultado publicado: FS = 1,049.",
    "OGR SupraBlock gives FS = 1.049.": "OGR SupraBlock da FS = 1,049.",
    "Source: Priest, S.D. (1993), Discontinuity Analysis for Rock Engineering, Chapman and Hall.":
        "Fuente: Priest, S.D. (1993), Discontinuity Analysis for Rock Engineering, Chapman and Hall.",
    # planar_kliche
    "Planar - bolted slope with an earthquake (Kliche)": "Plana - talud con bulones y sismo (Kliche)",
    "Planar failure with support, deterministic": "Rotura plana con sostenimiento, determinista",
    "A block on a plane dipping 35° under a face of 50°, 30 m high, held by an active bolt of 111 t per metre at 30°.":
        "Un bloque sobre un plano que buza 35° en un talud de 50° y 30 m de altura, sujeto con un bulón activo de 111 t "
        "por metro a 30°.",
    "Per metre of slope. Tension crack 51 % full of water, vertical load of 37 t per metre and seismic coefficient 0.1.":
        "Por metro de talud. Grieta de tracción llena de agua al 51 %, carga vertical de 37 t por metro y coeficiente "
        "sísmico de 0,1.",
    "Published result: 111 t per metre are needed for FS = 1.5.":
        "Resultado publicado: hacen falta 111 t por metro para FS = 1,5.",
    "OGR SupraBlock gives FS = 1.501, and 1.222 without the bolt.":
        "OGR SupraBlock da FS = 1,501, y 1,222 sin el bulón.",
    "Source: Kliche, C.A. (1999), Rock Slope Stability, Society for Mining, Metallurgy, and Exploration.":
        "Fuente: Kliche, C.A. (1999), Rock Slope Stability, Society for Mining, Metallurgy, and Exploration.",
    # planar_hoek_probabilistic
    "Planar - probability of failure of Sau Mau Ping (Hoek)":
        "Plana - probabilidad de rotura de Sau Mau Ping (Hoek)",
    "Planar failure, probabilistic": "Rotura plana, probabilística",
    "The slope of Sau Mau Ping, Hong Kong: face of 50°, 60 m high, on a plane dipping 35°, with a tension crack.":
        "El talud de Sau Mau Ping, en Hong Kong: 50° y 60 m de altura, sobre un plano que buza 35°, con una grieta de "
        "tracción.",
    "Random: friction angle, cohesion, place of the crack, its water and the earthquake. 5000 Latin Hypercube samples.":
        "Aleatorios: ángulo de rozamiento, cohesión, posición de la grieta, su agua y el sismo. 5000 muestras por "
        "hipercubo latino.",
    "Published result: mean FS = 1.34, standard deviation 0.23, probability of failure 6.4 %.":
        "Resultado publicado: FS medio = 1,34, desviación típica 0,23, probabilidad de rotura 6,4 %.",
    "OGR SupraBlock gives mean FS = 1.34, standard deviation 0.24, probability of failure 6.3 %.":
        "OGR SupraBlock da FS medio = 1,34, desviación típica 0,24, probabilidad de rotura 6,3 %.",
    "Source: Hoek, E. (2007), Practical Rock Engineering, chapter 8, Factor of safety and probability of failure.":
        "Fuente: Hoek, E. (2007), Practical Rock Engineering, capítulo 8, Factor of safety and probability of failure.",
    # wedge_priest
    "Wedge - water and the load of a pylon (Priest)": "Cuña - agua y la carga de una torre (Priest)",
    "Wedge failure, deterministic": "Rotura en cuña, determinista",
    "A wedge of 45.2 m³ on two joints, with water in both and the foundation of a pylon on the upper face.":
        "Una cuña de 45,2 m³ sobre dos juntas, con agua en ambas y la cimentación de una torre en la cara superior.",
    "Mean water pressures of 5 and 15 kPa. The pylon pushes with 180 kN along the direction 168/70.":
        "Presiones medias del agua de 5 y 15 kPa. La torre empuja con 180 kN en la dirección 168/70.",
    "Published result: FS of about 1.5, sliding on both joints.":
        "Resultado publicado: FS de 1,5 aproximadamente, deslizando sobre las dos juntas.",
    "OGR SupraBlock gives FS = 1.497, sliding on both joints.":
        "OGR SupraBlock da FS = 1,497, deslizando sobre las dos juntas.",
    # wedge_dinar
    "Wedge - the earthquake of Dinar (Kumsar, Aydan and Ulusay)":
        "Cuña - el terremoto de Dinar (Kumsar, Aydan y Ulusay)",
    "Wedge failure with seismic load, deterministic": "Rotura en cuña con sismo, determinista",
    "A wedge that failed in the earthquake of Dinar, Turkey: two joints dipping 75° in a face of 75°.":
        "Una cuña que cayó en el terremoto de Dinar, en Turquía: dos juntas que buzan 75° en un talud de 75°.",
    "Seismic coefficient 0.3303, from the largest acceleration measured, 324 cm/s², along the line of intersection.":
        "Coeficiente sísmico de 0,3303, el de la aceleración máxima medida, 324 cm/s², según la línea de intersección.",
    "Published result: FS = 0.99 with the earthquake and 2.02 without it.":
        "Resultado publicado: FS = 0,99 con el sismo y 2,02 sin él.",
    "OGR SupraBlock gives FS = 0.987 with the earthquake and 2.020 without it.":
        "OGR SupraBlock da FS = 0,987 con el sismo y 2,020 sin él.",
    "Source: Kumsar, H., Aydan, Ö. and Ulusay, R. (2000), Rock Mechanics and Rock Engineering 33, 31-51.":
        "Fuente: Kumsar, H., Aydan, Ö. y Ulusay, R. (2000), Rock Mechanics and Rock Engineering 33, 31-51.",
    # toppling_goodman_bray
    "Toppling - sixteen blocks anchored at the toe (Goodman and Bray)":
        "Vuelco - dieciséis bloques anclados en el pie (Goodman y Bray)",
    "Block toppling, deterministic": "Vuelco de bloques, determinista",
    "Sixteen blocks 10 m thick dipping 60° into a face of 56.6°, 92.5 m high; the ones at the toe slide.":
        "Dieciséis bloques de 10 m de espesor que buzan 60° hacia dentro de un talud de 56,6° y 92,5 m de altura; los del "
        "pie deslizan.",
    "The anchor of the toe block, 2013 kN per metre, is a horizontal point load on 100 m of slope.":
        "El anclaje del bloque del pie, 2013 kN por metro, es una carga puntual horizontal en 100 m de talud.",
    "Published result: limit equilibrium, FS = 1.00.": "Resultado publicado: equilibrio límite, FS = 1,00.",
    "OGR SupraBlock gives FS = 1.00.": "OGR SupraBlock da FS = 1,00.",
    "Source: Goodman, R.E. and Bray, J.W. (1976), Toppling of rock slopes, ASCE, 201-234 (example 1).":
        "Fuente: Goodman, R.E. y Bray, J.W. (1976), Toppling of rock slopes, ASCE, 201-234 (ejemplo 1).",
    # toppling_flexure
    "Toppling - columns that bend (block flexure)": "Vuelco - columnas que flectan (vuelco con flexión)",
    "Block flexure toppling, deterministic": "Vuelco con flexión, determinista",
    "Columns 10 m thick dipping 60° into a face of 57°, 93 m high; every other one bends and breaks through the rock.":
        "Columnas de 10 m de espesor que buzan 60° hacia dentro de un talud de 57° y 93 m de altura; una de cada dos "
        "flecta y rompe por la roca.",
    "Straight base perpendicular to the joints. Strength of the joints and of the intact rock with Mohr-Coulomb.":
        "Base recta perpendicular a las juntas. Resistencia de las juntas y de la roca intacta con Mohr-Coulomb.",
    "Published result: FS = 2.0, by finite elements with reduction of the shear strength.":
        "Resultado publicado: FS = 2,0, por elementos finitos con reducción de la resistencia al corte.",
    "OGR SupraBlock gives FS = 2.01, by limit equilibrium.": "OGR SupraBlock da FS = 2,01, por equilibrio límite.",
    "Source: published verification by finite elements. Method: Amini, Majdi and Veshadi (2012), RMRE 45, 519-532.":
        "Fuente: verificación publicada por elementos finitos. Método: Amini, Majdi y Veshadi (2012), RMRE 45, 519-532.",
}
