# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spanish of the project summary, the report and the export of the 3D geometry (spec 016): the messages, the orders,
the texts of the report, its window and the dialog of the summary."""

ES: dict[str, str] = {
    # review R01-25, RF-2; review R02-04, RF-2
    "Automatic: {length} in the planar failure and the toppling; the wedges are not limited":
        "Automática: {length} en la plana y el vuelco; las cuñas no se limitan",
    # the messages of the core
    "{path}: «{found}» is not a date written 2026-12-31T23:59:00":
        "{path}: «{found}» no es una fecha escrita 2026-12-31T23:59:00",
    # review R02-25
    "Page setup": "Configuración de página", "Page Setup": "Configurar página", "Page Setup…": "Configurar página…",
    "The header and the footer of the printed views and charts":
        "La cabecera y el pie de las vistas y gráficas impresas",
    "Project summary at the foot": "Resumen del proyecto al pie",
    "Footer:": "Pie:",
    "For «Print…», with any view or chart. The report has its own in «Report Generator…».":
        "Para «Imprimir…», con cualquier vista o gráfica. El informe tiene los suyos en «Generador de informes…».",
    "Untick «Project summary at the foot» to write another":
        "Desmarca «Resumen del proyecto al pie» para escribir otro",
    "Add Picture": "Añadir imagen", "Add Picture…": "Añadir imagen…",
    "PNG and JPEG pictures (*.png *.jpg *.jpeg)": "Imágenes PNG y JPEG (*.png *.jpg *.jpeg)",
    "Pictures": "Imágenes", "Caption:": "Pie de imagen:",
    "A PNG or JPEG picture of up to 10 MB, which is kept in the project":
        "Una imagen PNG o JPEG de hasta 10 MB, que se guarda en el proyecto",
    "Choose a picture of the list": "Elige una imagen de la lista",
    "Font:": "Fuente:", "That of the style": "La del estilo",
    "{font} (not in this computer)": "{font} (no está en este equipo)",
    "Colour:": "Color:", "Default": "Por defecto",
    "The colour of the titles, the headers of the tables and the rules":
        "El color de los títulos, las cabeceras de las tablas y las reglas",
    "It is the colour of the program already": "Ya es el color del programa",
    "{name} cannot be read: {reason}": "{name} no se puede leer: {reason}",
    "{path}: «{name}» is not a PNG or JPEG picture, or it is damaged":
        "{path}: «{name}» no es una imagen PNG ni JPEG, o está dañada",
    "{path}: «{name}» is over {most} MB: use a smaller picture":
        "{path}: «{name}» pasa de {most} MB: usa una imagen más pequeña",
    "The pictures of the report are added with report_image_add and taken away with report_image_delete":
        "Las imágenes del informe se añaden con report_image_add y se quitan con report_image_delete",
    "There is no picture {index} in the report": "No hay ninguna imagen {index} en el informe",
    "{path}: «{found}» is not a colour written #rrggbb": "{path}: «{found}» no es un color escrito #rrggbb",
    "{path}: «{found}» is not a name of font": "{path}: «{found}» no es un nombre de fuente",
    "Tension crack · dip and dip direction": "Grieta de tracción · buzamiento y dirección de buzamiento",
    "{name} cannot be written: {reason}": "{name} no se puede escribir: {reason}",
    "There is no block whose results belong to the model: compute first":
        "No hay ningún bloque con resultados al día: calcule antes",
    "{path}: the 3D geometry is written as DXF or OBJ, not «{found}»":
        "{path}: la geometría 3D se escribe en DXF u OBJ, no en «{found}»",
    "{path}: the blocks are «viewed» or «table», not «{found}»":
        "{path}: los bloques son «viewed» (el visto) o «table» (los de la tabla), no «{found}»",
}
ES.update({
    # the steps of the history
    "Project summary": "Resumen del proyecto",
    "Report options": "Opciones del informe",
    # the sections of the report
    "Cover Page": "Portada", "Table of Contents": "Índice", "Title": "Título", "Project Summary": "Resumen del proyecto",
    "Joint Orientations": "Orientaciones de juntas", "Joint Properties": "Propiedades de junta",
    "Bolt Properties": "Propiedades de bulones", "Results Summary": "Resumen de resultados",
    "Block Data": "Datos del bloque", "Table of Blocks": "Tabla de bloques", "Figures": "Figuras",
    # the frame
    "OGR SupraBlock Analysis Report": "Informe de análisis de OGR SupraBlock",
    "Created on {date}": "Creado el {date}", "Report of {date}": "Informe del {date}",
    "OGR SupraBlock {program} · OGR-CoreBlock {core}": "OGR SupraBlock {program} · OGR-CoreBlock {core}",
    "Page {page} of {pages}": "Página {page} de {pages}", "Comment": "Comentario",
    "Figure {number}. {caption}": "Figura {number}. {caption}",
    "There are no data to report.": "No hay datos que informar.",
    # the project summary
    "Project title": "Título del proyecto", "Author": "Autor", "Company": "Empresa", "Date created": "Fecha de creación",
    "Comments": "Comentarios",
    # the project settings
    "Program": "Programa", "Block core": "Núcleo de bloques", "Unit system": "Sistema de unidades",
    "Analyses computed": "Análisis calculados", "Partial factors": "Coeficientes parciales", "Factor": "Coeficiente",
    "Symbol": "Símbolo", "Wedge shape": "Forma de la cuña", "Socket wedges": "Cuñas de encaje",
    "Orientation definition of the planar failure": "Definición de la orientación de la rotura plana",
    "Generation of the toppling blocks": "Generación de los bloques de vuelco",
    "Toppling model": "Modelo de vuelco",
    # R01-01, RF-3, RF-4
    "Bending moment the columns resist": "Momento que resisten las columnas",
    "M = 2/3·Δx²·(σt/F + N/Δx), calibrated against finite element results: four times that of beam theory, with no "
    "published derivation":
        "M = 2/3·Δx²·(σt/F + N/Δx), calibrado con resultados de elementos finitos: cuatro veces el de la teoría de "
        "vigas, sin deducción publicada",
    "Cohesion of the toppling joints": "Cohesión de las juntas de vuelco",
    "Acts even where the block above does not push, as the columns stay in contact (in the block toppling the blocks "
    "turn apart and a joint resists only where it is pushed)":
        "Actúa aunque el bloque de arriba no empuje, porque las columnas siguen en contacto (en el vuelco de bloques "
        "los bloques giran y se separan, y una junta solo resiste donde la empujan)",
    "Point of force application (toppling): sliding, shearing and flexural blocks":
        "Punto de aplicación (vuelco): bloques que deslizan, rompen por corte y flectan",
    "Bolts as a force couple (toppling)": "Bulones como par de fuerzas (vuelco)",
    "Bolts at their tensile capacity alone (toppling)": "Bulones solo con su capacidad a tracción (vuelco)",
    "Analysis type": "Tipo de análisis", "Number of samples": "Número de muestras", "Seed": "Semilla",
    "Persistence in the planar failure": "Persistencia en la rotura plana",
    "The largest dimension of the sliding plane: small spacing reduces the section of the block by the ratio of the "
    "persistence to it; its length along the crest stays":
        "La mayor dimensión del plano de deslizamiento: el espaciado pequeño reduce la sección del bloque en la razón "
        "entre la persistencia y ella; su largo a lo largo de la cresta no cambia",
    "The largest dimension of the sliding plane: a block whose plane is longer than the persistence is not formed":
        "La mayor dimensión del plano de deslizamiento: un bloque cuyo plano es más largo que la persistencia no se "
        "forma",
    "The length of the sliding plane in section": "La longitud del plano de deslizamiento en la sección",
    "From the clock at each calculation": "Del reloj en cada cálculo", "Failure mode filter": "Filtro de modos de rotura",
    "Scaling of the blocks": "Escalado de los bloques", "Result filter applied": "Filtro de resultados aplicado",
    "True dip": "Buzamiento real", "Apparent dip": "Buzamiento aparente", "Applied": "Aplicado",
    "Not applied": "No aplicado",
    "No standard": "Ninguna",
    "Eurocode 7, Design Approach 1, Combination 1": "Eurocódigo 7, enfoque 1, combinación 1",
    "Eurocode 7, Design Approach 1, Combination 2": "Eurocódigo 7, enfoque 1, combinación 2",
    "Eurocode 7, Design Approach 2": "Eurocódigo 7, enfoque 2", "Eurocode 7, Design Approach 3": "Eurocódigo 7, enfoque 3",
    "BS 8006-1:2010, reinforced slopes": "BS 8006-1:2010, taludes reforzados",
    "Permanent actions": "Acciones permanentes", "Variable actions": "Acciones variables",
    "Material parameters": "Parámetros del material", "Resistance": "Resistencia", "Anchorage": "Anclajes",
    "Effective cohesion": "Cohesión efectiva", "Coefficient of shearing resistance": "Coeficiente de rozamiento",
    "Weight density": "Peso específico", "Shear strength (other models)": "Resistencia al corte (otros modelos)",
    "Earth resistance": "Resistencia del terreno", "Tensile and plate strength": "Tracción y placa",
    "Bond strength": "Adherencia", "Shear strength": "Corte",
    "Shotcrete shear strength": "Resistencia a corte de la gunita",
    # the slope
    "Overall base": "Base general", "Rock": "Roca", "Automatic": "Automática",
    "Tension crack in the model": "Grieta de tracción en el modelo", "Distance from the crest": "Distancia a la cresta",
    "Minimum area of the wedges": "Área mínima de las cuñas",
    # the joints
    "Left out of the analysis": "Fuera del análisis", "Sliding joint lateral limits": "Límites laterales de la junta de "
    "deslizamiento", "Toppling settings": "Ajustes de vuelco", "Toppling joint lateral limits": "Límites laterales de la "
    "junta de vuelco", "Base joint property": "Propiedad de la junta basal", "Basal Joint Set": "Familia basal",
    "Basal joint B{row}": "Junta basal B{row}", "Strength model": "Modelo de resistencia", "Waviness angle": "Ángulo de "
    "ondulación", "Water pressure on the joint": "Presión de agua en la junta", "Cohesion": "Cohesión",
    "Friction angle": "Ángulo de fricción", "Tensile strength": "Resistencia a tracción",
    "Residual friction angle": "Ángulo de fricción residual", "Mohr-Coulomb": "Mohr-Coulomb",
    "Barton-Bandis": "Barton-Bandis", "Power curve": "Curva potencial",
    # the water
    "Method": "Método", "Unit weight of the water": "Peso específico del agua",
    "Water in the tension crack": "Agua en la grieta de tracción", "Point": "Punto",
    # the loads
    "Pressure on the slope face": "Presión en la cara del talud", "Pressure on the upper face": "Presión en la cara "
    "superior", "Action": "Acción", "Effect": "Efecto", "Magnitude": "Magnitud", "Face": "Cara",
    "Height below the crest": "Altura bajo la cresta",
    "Point of force application (toppling)": "Punto de aplicación de la fuerza (vuelco)",
    "Sliding block: height ratio": "Bloque que desliza: relación de altura",
    # the support
    "Bolt type": "Tipo de bulón", "Bolt orientation efficiency": "Eficiencia según la orientación del bulón",
    "Use shear capacity": "Usar la capacidad a corte", "Bolt property": "Propiedad del bulón",
    "Orientation": "Orientación", "Installation face": "Cara de instalación",
    "Intelligent support optimization": "Optimización inteligente del sostenimiento", "Pattern": "Malla",
    "Search of the spacing": "Búsqueda del espaciado",  # R03-04
    "Thickness": "Espesor", "Simple bolt force": "Fuerza simple", "Mechanically anchored": "Anclado mecánicamente",
    "Grouted dowel": "Bulón inyectado", "Cable bolt": "Cable", "Split set": "Split set", "Swellex": "Swellex",
    "Cosine tension/shear": "Coseno tracción/corte", "Linear tension/shear": "Lineal tracción/corte",
    "Tensile only or shear only": "Solo tracción o solo corte", "Tensile capacity": "Capacidad a tracción",
    "Plate capacity": "Capacidad de la placa", "Anchor capacity": "Capacidad del anclaje",
    "{percent} % of the bolt length": "{percent} % de la longitud del bulón",
    "Bonded length": "Longitud adherida", "Shear capacity": "Capacidad a corte",
    # the results
    "{analysis} Analysis Minimum FS": "FS mínimo del análisis de {lower}",
    "{analysis}: probability of failure (FS < {design}, failed / generated)":
        "{analysis}: probabilidad de rotura (FS < {design}, fallan / generados)",
    "{analysis}: probability of sliding (failed / valid)": "{analysis}: probabilidad de deslizamiento (fallan / válidos)",
    "Critical block": "Bloque crítico",
    "The results do not belong to the model: compute first": "Los resultados no son del modelo actual: calcule antes",
    "The calculation failed: {message}": "El cálculo falló: {message}",
    "Not computed: the analysis is off in the project settings":
        "No calculado: el análisis está desactivado en los ajustes del proyecto",
    "Forces that can only raise the factor of safety: {items}":
        "Fuerzas que solo pueden subir el factor de seguridad: {items}",
    "No force that can only raise the factor of safety acts on it":
        "No actúa ninguna fuerza que solo pueda subir el factor de seguridad",
    "{count} blocks are stable whatever the forces (FS ∞): they are counted as stable and kept out of the statistics "
    "of the factor of safety":
        "{count} bloques son estables sean cuales sean las fuerzas (FS ∞): cuentan como estables y quedan fuera de las "
        "estadísticas del factor de seguridad",
    "{analysis} Analysis Current Block Data - Block {block}": "Datos del bloque visto del análisis de {lower} - "
    "bloque {block}",
    "{analysis} Analysis Current Block Data - Joint {joint} (ID {block})": "Datos del bloque visto del análisis de "
    "{lower} - junta {joint} (ID {block})",
    "{analysis} Analysis Current Block Data - {joint}": "Datos del bloque visto del análisis de {analysis} - {joint}",
    "{analysis}: table of blocks": "{analysis}: tabla de bloques",
    "The {shown} blocks of least factor of safety of {total}; the whole table is exported to CSV or Excel":
        "Los {shown} bloques de menor factor de seguridad de {total}; la tabla completa se exporta a CSV o Excel",
    "Result filter applied: {name}": "Filtro de resultados aplicado: {name}",
    "Failure mode filter applied: it excludes {modes}": "Filtro de modos de rotura aplicado: excluye {modes}",
    # review R01-12 («Minimum block size» is in es_scale, with the dialog)
    "{count} blocks smaller than the minimum size are left out of these results: they count as valid blocks that do "
    "not fail": "{count} bloques menores que el tamaño mínimo quedan fuera de estos resultados: cuentan como bloques "
                "válidos que no fallan",
    "Blocks smaller than the minimum size (valid, not failing)":
        "Bloques menores que el tamaño mínimo (válidos, que no fallan)",
    # review R01-23, RF-3: the same two notes for one block
    "1 block is stable whatever the forces (FS ∞): it is counted as stable and kept out of the statistics of the "
    "factor of safety":
        "1 bloque es estable sean cuales sean las fuerzas (FS ∞): cuenta como estable y queda fuera de las "
        "estadísticas del factor de seguridad",
    "1 block smaller than the minimum size is left out of these results: it counts as a valid block that does not "
    "fail":
        "1 bloque menor que el tamaño mínimo queda fuera de estos resultados: cuenta como un bloque válido que no "
        "falla",
    "Blocks scaled to: {limits}": "Bloques escalados a: {limits}",
    "Sampling: {method}, {samples} samples, seed {seed}": "Muestreo: {method}, {samples} muestras, semilla {seed}",
    "Sampling: {method}, 1 sample, seed {seed}": "Muestreo: {method}, 1 muestra, semilla {seed}",  # R01-23, RF-3
    "The block of least factor of safety of {total}; the whole table is exported to CSV or Excel":
        "El bloque de menor factor de seguridad de {total}; la tabla completa se exporta a CSV o Excel",
    # review R02-09
    "Mean FS (capped at {cap})": "FS medio (recortado a {cap})",
    "Standard deviation of FS (capped at {cap})": "Desviación típica del FS (recortado a {cap})",
    "{count} blocks are stable whatever the forces (FS ∞): they are counted as stable and take the cap in the statistics "
    "of the factor of safety":
        "{count} bloques son estables sean cuales sean las fuerzas (FS ∞): cuentan como estables y toman el tope en las "
        "estadísticas del factor de seguridad",
    "1 block is stable whatever the forces (FS ∞): it is counted as stable and takes the cap in the statistics of the "
    "factor of safety":
        "1 bloque es estable sean cuales sean las fuerzas (FS ∞): cuenta como estable y toma el tope en las estadísticas "
        "del factor de seguridad",
    "{count} factors of safety of {cap} or more count as {cap} in the mean, the standard deviation and the reliability "
    "index; the tables give their value":
        "{count} factores de seguridad de {cap} o más cuentan como {cap} en la media, la desviación típica y el índice de "
        "fiabilidad; las tablas dan su valor",
    "1 factor of safety of {cap} or more counts as {cap} in the mean, the standard deviation and the reliability index; "
    "the tables give its value":
        "1 factor de seguridad de {cap} o más cuenta como {cap} en la media, la desviación típica y el índice de "
        "fiabilidad; las tablas dan su valor",
    "Mean FS (finite factors)": "FS medio (factores finitos)",
    "Standard deviation of FS (finite factors)": "Desviación típica del FS (factores finitos)",
    # the scaling and the forces that are favourable
    "trace length": "longitud de traza", "maximum persistence": "persistencia máxima", "volume": "volumen",
    "weight": "peso", "joint 1": "junta 1", "joint 2": "junta 2", "tension crack": "grieta de tracción",
    "basal joint": "junta basal", "failure plane": "plano de rotura", "passive support": "sostenimiento pasivo",
    "shotcrete": "gunita", "active bolts": "bulones activos",
})
ES.update({
    # the orders of the window
    "Project Summary…": "Resumen del proyecto…",
    "Title, analysis, author, company and comments of the project, for the report and the printed pages":
        "Título, análisis, autor, empresa y comentarios del proyecto, para el informe y las páginas impresas",
    "Report Generator…": "Generador de informes…",
    "The report of the project: choose its sections, look at its pages and export it to PDF or HTML":
        "El informe del proyecto: elija sus secciones, vea sus páginas y expórtelo a PDF o HTML",
    "Export 3D Geometry…": "Exportar geometría 3D…",
    "The slope, the blocks, their joints, the water and the bolts to DXF or OBJ":
        "El talud, los bloques, sus juntas, el agua y los bulones a DXF u OBJ",
    "Print…": "Imprimir…",
    "Print the view or the chart in view, with the project summary at its foot":
        "Imprimir la vista o la gráfica activa, con el resumen del proyecto al pie",
    "3D geometry written to {name}": "Geometría 3D escrita en {name}",
    "New projects will take this author and company": "Los proyectos nuevos tomarán este autor y esta empresa",
    "New projects will have no author nor company": "Los proyectos nuevos no tendrán autor ni empresa",
    # the files and the questions
    "Export Report": "Exportar informe", "PDF documents (*.pdf)": "Documentos PDF (*.pdf)",
    "HTML pages (*.html)": "Páginas HTML (*.html)", "Export 3D Geometry": "Exportar geometría 3D",
    "DXF drawings (*.dxf)": "Dibujos DXF (*.dxf)", "OBJ models (*.obj)": "Modelos OBJ (*.obj)",
    "The block in view of each failure, the failures side by side":
        "El bloque visto de cada rotura, con las roturas una al lado de otra",
    "The block in view of each failure, all in their place in the slope":
        "El bloque visto de cada rotura, todos en su sitio en el talud",
    "Every block of the table (with the filter applied), the failures side by side":
        "Todos los bloques de la tabla (con el filtro aplicado), con las roturas una al lado de otra",
    "Every block of the table (with the filter applied), all in their place":
        "Todos los bloques de la tabla (con el filtro aplicado), todos en su sitio",
    "Blocks:": "Bloques:",
    # the dialog of the project summary
    "Project title:": "Título del proyecto:", "Author:": "Autor:", "Company:": "Empresa:",
    "Date created:": "Fecha de creación:", "Comment {number}:": "Comentario {number}:",
    "Unknown: the project was made by an earlier version": "Desconocida: el proyecto se hizo con una versión anterior",
    "Make this author and company the default": "Hacer predeterminados este autor y esta empresa",
    "Forget the default author and company": "Olvidar el autor y la empresa predeterminados",
    "The summary goes on the cover of the report and at the foot of every printed page.":
        "El resumen va en la portada del informe y al pie de cada página impresa.",
    # the report window
    "Report Generator — {name}": "Generador de informes — {name}", "Report": "Informe",
    "Refresh": "Actualizar", "Make the report again with the model as it is now":
        "Rehacer el informe con el modelo tal como está ahora",
    "Export PDF…": "Exportar PDF…", "Write the report to a PDF file": "Escribir el informe en un fichero PDF",
    "Save HTML…": "Guardar HTML…", "Write the report to an HTML file with its pictures inside":
        "Escribir el informe en un fichero HTML con sus imágenes dentro",
    "Print the report": "Imprimir el informe", "Zoom In": "Acercar", "Make the pages bigger": "Ver las páginas más "
    "grandes", "Zoom Out": "Alejar", "Make the pages smaller": "Ver las páginas más pequeñas",
    "Fit Width": "Ajustar al ancho", "The width of the page in the window": "El ancho de la página en la ventana",
    "Navigation": "Navegación", "Search": "Buscar", "Find text in the report": "Buscar texto en el informe",
    "On the pages {pages}": "En las páginas {pages}", "Not found": "No encontrado",
    "Report Options": "Opciones del informe", "Section Visibility": "Visibilidad de secciones", "Design": "Diseño",
    "Style:": "Estilo:", "Sans serif": "Sin serifa", "Serif": "Con serifa", "Page size:": "Tamaño de página:",
    "Letter": "Carta", "Language:": "Idioma:", "Language of the program": "El idioma del programa",
    "English": "Inglés", "Spanish": "Español",
    "Picture of «All Analyses» on the cover": "Imagen de «Todos los análisis» en la portada",
    "Header:": "Cabecera:", "The project title": "El título del proyecto",
    "Footer with the project summary and the page": "Pie con el resumen del proyecto y la página",
    "Watermark:": "Marca de agua:", "Each section on a new page": "Cada sección en una página nueva",
    "Rows of the table of blocks:": "Filas de la tabla de bloques:",
    "The views and charts open, ticked to go in the report:": "Las vistas y gráficas abiertas; marque las que van "
    "en el informe:",
    "A comment to put in the report": "Un comentario para el informe", "After:": "Después de:", "Text:": "Texto:",
    "Write the comment first": "Escriba antes el comentario",
    "The report was not made again: cancelled": "El informe no se ha rehecho: cancelado",
    "{pages} pages": "{pages} páginas", "1 page": "1 página",  # «1 page»: review R01-23, RF-3
    "{title} — page {page}": "{title} — página {page}",
    "Report written to {path}": "Informe escrito en {path}", "A4": "A4",
    "Barton-Bandis angle limited to 70°": "Ángulo de Barton-Bandis limitado a 70°",  # R01-04
})
ES.update({
    # R01-10, RF-1: the random variables in «Project Settings»
    "Random Variables": "Variables aleatorias", "Random variable": "Variable aleatoria",
    # also OGR-CoreBlock's (its editor), which the report without a window does not load
    "Standard deviation": "Desviación estándar",
    "Relative minimum": "Mínimo relativo", "Relative maximum": "Máximo relativo", "Correlations": "Correlaciones",
    "First variable": "Primera variable", "Second variable": "Segunda variable",
    "Correlation coefficient": "Coeficiente de correlación",
    "No datum has a distribution that varies: every sample is the model with its means":
        "Ningún dato tiene una distribución que varíe: todas las muestras son el modelo con sus medias",
    "Joint {number} · dip and dip direction": "Junta {number} · buzamiento y dirección de buzamiento",
    "Basal joint B{row} · dip and dip direction": "Junta basal B{row} · buzamiento y dirección de buzamiento",
    # R01-10, RF-2: the parts of a table split by its columns
    "Part {part} of {parts}": "Parte {part} de {parts}",
    # R01-10, RF-5: the report window while it makes the report
    "Preparing the report…": "Preparando el informe…",
})
