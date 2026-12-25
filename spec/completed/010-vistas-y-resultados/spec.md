# Spec 010 — Vistas y resultados

> Estado: hecha (2026-12-11), con el OK de la propietaria a la demostración. La propietaria pidió reevaluarla contra el código y la bibliografía, planificarla y
> hacer todas sus tareas en una vez; las dudas que ninguna fuente resolvía las contestó ella el mismo día
> (decisiones 2, 3 y 4). **Cambiada por R01-09 (2026-12-16)**: cada vista 3D mira la cara del talud al abrir, al
> crear y al cambiar su dirección (OGR-CoreBlock `v0.1.11`), encuadra el talud entero tras cada cálculo y al cambiar de
> tamaño, y tiene «Zoom to Slope» / «Encuadrar el talud» y «Zoom to Block» / «Encuadrar el bloque» (RF-32 a RF-34).
> Desde OGR-CoreBlock `v0.1.12` (2026-12-16) encuadra la vista del núcleo (`frame="all"` y sus dos órdenes,
> «Encuadrar todo» y «Encuadrar»); el programa ya no encuadra por su cuenta. **Cambiada por R01-18 (2026-12-16)**:
> el dibujo de la superficie freática deja de pedir puntos en la barra al acabar y los redondea (RF-26).
> **Cambiada por R01-27 (2026-12-18)**: una fila del vuelco se nombra por su junta con el ID de su fila, «Joint 17
> (ID 3)» / «Junta 17 (ID 3)», en el pie de la vista, la barra, la ayuda bajo el puntero y la ventana de bloques del
> vuelco (RF-25), que dice además que pesos y fuerzas son los de una rebanada de talud de una unidad de longitud; lo
> favorable de los detalles (RF-17) sin el código de la guía; las columnas de resistencia a corte de la cuña y la plana
> dicen en la ayuda de su cabecera y de su nombre que incluyen el término de la ondulación σn·tan i y los valores de
> cálculo de la norma, y los detalles, cuando una cara en contacto tiene ondulación, su ángulo (las caras de la cuña
> guardan su ondulación en el resultado; el fichero no cambia). **Cambiada por R02-20 (2026-12-23)**: un bloque se elige
> también con doble clic en una gráfica de los resultados (RF-11; spec 014). **Cambiada por R02-21 (2026-12-23)**: con
> varias familias, una junta se enseña por su familia y su número en ella, «Set 4: Joint 44», en la tabla, los detalles,
> las vistas y la barra, con el número en el proyecto en la ayuda; el valor de la celda (exportación, filtros, lotes) no
> cambia. La familia y el número en ella son columnas nuevas, que la exportación añade con varias familias. Un clic en
> la cabecera de una columna de texto ordena, con los números en su orden (RF-10; antes daba un error). **Cambiada por
> R02-24 (2026-12-24)**: la ventana de bloques del vuelco da también la cara superior de cada bloque, la fuerza que recibe
> del de encima (Pn), sus partes por modo y el corte de esa junta (Qn), y la ayuda de cada cabecera dice de qué cara es
> (RF-25); se leen del resultado, que no cambia. «Exportar todas las filas y columnas…» exporta la tabla entera sin tocar
> las columnas que se ven. El diálogo de columnas tiene «Mostrar todas», abre con catorce a la vista y dice que se guardan
> con el proyecto (RF-10).
> **Cambiada por R02-17 (2026-12-24)**: el puntero sobre un bulón dice su malla o bulón suelto, su propiedad y su
> longitud, y un doble clic en él abre sus datos en lugar de la pestaña de la rotura (RF-3).
> **Cambiada por R02-28 (2026-12-25)**: la vista 3D tiene el modo alámbrico y el grosor de las aristas (RF-23; formato 30),
> y lo que se elige en su menú se guarda. Con OGR-CoreBlock `v0.1.30`, la estereográfica deja elegir la forma y el tamaño de
> polos e intersecciones, y los contornos, cinco paletas más, el tamaño de intervalo y una tabla propia (sin cambio de formato).

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (clarificación,
> plan, tareas, implementación), como dice la regla 10 de `AGENTS.md`. Si una
> dependencia **dura** no está hecha, no se empieza: se avisa a la propietaria
> con la lista de lo que falta. Una **blanda** no bloquea: la spec se hace sin
> ella y la conecta cuando llega (el plan dice cómo). Antes del plan, además, la
> spec se **reevalúa** contra el estado actual del código y de las specs de las
> que depende (`/sdd-clarify`): el software avanza y lo escrito hoy puede haber
> quedado atrás.

Fase 3 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-003 Proyección estereográfica (geometría) | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta que fija este repositorio la incluye |
| C-012 Unidades (decimales por magnitud) | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta que fija este repositorio la incluye |
| C-014 Widget de estereográfica | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta que fija este repositorio la incluye |
| C-015 Vista 3D de bloques | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta que fija este repositorio la incluye |
| S-004 Rotura en cuña | este repositorio | **dura** | `004-rotura-en-cuna` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-005 Rotura plana | este repositorio | **dura** | `005-rotura-plana` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-006 Rotura por vuelco | este repositorio | **dura** | `006-rotura-por-vuelco` en `spec/completed/` y «Hecho»: su tabla de bloques y su dibujo pasaron aquí |
| S-007 Agua, S-008 Cargas, S-009 Sostenimiento | este repositorio | **dura** | en `spec/completed/` y «Hecho»: su dibujo pasó aquí (superficie freática, contornos, flechas, bulones, gunita) |
| C-015, cambio del 2026-12-11 (segmentos, asas, reglas) | OGR-CoreBlock | blanda | en una etiqueta fijada (irá en la `v0.1.3`): esta spec no lo usa; la superficie freática se dibuja en la sección 2D |
| S-012 Probabilístico, S-013 Banco, S-014 Gráficas, S-016 Informe | este repositorio | blanda | en `spec/completed/`: la probabilidad en el título, «Ver el de FS medio», el filtro en sus gráficas y en el informe se conectan cuando lleguen (plan) |

La necesitan (dependencia dura): S-011, S-016.

Comprobación del 2026-12-11 (paso 0 de la clarificación, del plan y de las tareas), con la `v0.1.2` de
OGR-CoreBlock fijada en `pyproject.toml` e instalada desde su etiqueta:

- C-003 y C-012: **hechas** (roadmap de OGR-CoreBlock «Hecho», versión 0.1.0; la `v0.1.2` es posterior).
- C-014 y C-015: **hechas**. El roadmap de OGR-CoreBlock las marca «Hecho» (2026-12-07) con versión 0.2.0, pero su
  código está en la etiqueta fijada (`ogr_coreblock.ui.stereonet`, `ogr_coreblock.ui.view3d`, publicados en la
  `v0.1.0` según su registro de cambios). Es la misma discrepancia de la columna «Versión» que anotaron las specs 003,
  007, 008 y 009: cuentan como hechas. El borrador pedía «`v0.2.0` o posterior»; se cambia a «la etiqueta la incluye».
- S-004 a S-009: **hechas** (`spec/completed/`, roadmap «Hecho»). S-006 a S-009 y C-012 no estaban en la tabla del
  borrador y le mandan trabajo: se añaden; el mapa de `../../00_ROADMAP.md` tampoco las lista para S-010 (se avisa a la
  propietaria, regla 10).
- Blandas: el cambio de C-015 del 2026-12-11 no está publicado; S-012, S-013, S-014 y S-016 no están hechas.

Última reevaluación: 2026-12-11 (`/sdd-clarify`, decisiones abajo).

## Contexto y objetivo

La respuesta de un análisis de talud tiene que verse de un vistazo: las tres roturas a la vez con su
FS, la crítica dibujada, todas las combinaciones en una tabla y la estereográfica con lo que falla.
Esta spec define la vista «todos los análisis» (tres vistas 3D en mosaico), la ventana de cada
análisis (3D grande y sección 2D acotada), la tabla de resultados con columnas configurables y
filtros, el panel de detalles, la leyenda, la estereográfica como pestaña, las opciones de
visualización, la barra de estado y los datos al pasar el ratón; y el dibujo que le pasaron las specs
006–009 (bloques de vuelco, superficie freática, contornos de agua, flechas de cargas, bulones y gunita).
Los widgets de estereográfica y de vista 3D son de OGR-CoreBlock (specs 014 y 015 del núcleo); aquí se
define qué muestran y cómo se conectan con la tabla. Se mejora lo que el análisis del programa de
referencia señala: el foco de la cinta, los botones que no responden, las órdenes grises sin
explicación, el «no se forma ningún bloque» sin motivo, las cotas que se solapan en la sección 2D y los
identificadores de bloque que cambian entre la ventana y el cálculo por lotes.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 001, 060,
062–064, 070–074, 110, 140, 141, 151, 180–182; `04_resultados_y_salidas.md`) y su ayuda descargada (temas
«Analysis Window», «Views», «Window», «Results Grid», «Result Details», «Advanced Filtering»,
«Legend», «Stereonet View», «Display Options», «Contours», «Force Diagrams», «Detailed Toppling Block
Information», «Batch Compute»); prueba de Markland: Wyllie y Mah (2004, §2.6).

## Usuarios / actores

- Geotécnico que interpreta resultados y prepara figuras para un informe.
- Las specs 011–016, que abren pestañas junto a estas vistas y leen el mismo conjunto de resultados.

## Historias de usuario

- H1: Como geotécnico quiero ver las tres roturas a la vez con su FS en el título y pasar a la ventana de una con doble clic.
- H2: Como geotécnico quiero una tabla con todos los bloques, elegir columnas, filtrar y exportar, y ver en 3D la fila que elijo.
- H3: Como geotécnico quiero una sección 2D acotada del bloque, con fuerzas y, en el vuelco, la línea de empuje.
- H4: Como geotécnico quiero la estereográfica con cada junta etiquetada con la rotura que la usa y si falla.
- H5: Como geotécnico quiero separar el bloque del talud arrastrándolo para verlo.
- H6: Como geotécnico quiero dibujar la superficie freática sobre la sección y ver la presión del agua sobre el bloque.

## Requisitos funcionales (EARS)

Vistas:

- **RF-1** (ubicuo): EL SISTEMA tendrá en la zona central pestañas «All analyses» / «Todos los análisis», «Wedge» / «Cuña», «Planar» / «Plana» y «Toppling» / «Vuelco» (las de los análisis activos), más las pestañas cerrables que abran otras órdenes (estereográfica; gráficas y sensibilidad, specs 011 y 014).
- **RF-2** (ubicuo): EL SISTEMA mostrará en «Todos los análisis» una vista 3D por análisis activo, en mosaico, cada una titulada con su rotura y su FS mínimo con su criterio («Wedge FS: 0.989» / «FS de la cuña: 0,989»; la probabilidad de rotura la añadirá la spec 012), con la activa resaltada por un marco y el número del bloque visto al pie («Block 2» / «Bloque 2»).
- **RF-3** (evento): CUANDO el usuario haga clic en una de esas vistas, EL SISTEMA la hará activa y la tabla mostrará sus resultados; con doble clic abrirá la pestaña de ese análisis.
- **RF-4** (ubicuo): EL SISTEMA mostrará en la pestaña de un análisis la vista 3D grande (con cubo de orientación, ejes y norte, siempre visibles: B10) y la orden «2D Section» / «Sección 2D», marcada por defecto, que añade a su derecha la sección vertical en la dirección de buzamiento del talud (decisión 5).
- **RF-5** (ubicuo): EL SISTEMA acotará en la sección 2D, sin solapar los rótulos, la altura y el ángulo del talud, la altura del bloque, el ángulo del plano (plana) o de la base de los bloques (vuelco), la inclinación general de la base y el espaciado (vuelco), la distancia de retroexcavación o el ancho de berma y, con grieta, su distancia a la cresta; y dibujará, según las opciones, las fuerzas de agua, sismo, externas (cargas y bulones), motora y normal a escala desde el centro de gravedad (cuña y plana) o en su punto (vuelco), y la línea de empuje del vuelco.
- **RF-6** (ubicuo): EL SISTEMA dibujará el talud translúcido, el bloque opaco con su color (el de los modos en el vuelco, con una letra por modo), el agua (superficie freática y agua encharcada), las cargas como flechas, los bulones como segmentos y la gunita sobre la cara del talud, con los colores de las opciones de visualización (B4, B10). *(R02-11, 2026-12-23: cada bulón, con el color de su propiedad y más grueso en su tramo adherido; con «Show Force Diagrams» / «Mostrar diagramas de fuerza», apagada de entrada, su diagrama de fuerza encima, por tramos del color de su modo de fallo.)*
- **RF-7** (evento): CUANDO el usuario arrastre el bloque en la vista 3D, EL SISTEMA lo desplazará en su dirección de deslizamiento (en el vuelco, cada bloque que vuelca o desliza según su modo; los estables no se mueven); «Reset Block Translation» / «Devolver el bloque» lo devolverá a su sitio en esa vista y «Reset All Block Translation» / «Devolver todos los bloques», en todas.
- **RF-8** (no deseado): SI una rotura no forma ningún bloque, ENTONCES EL SISTEMA mostrará en su vista «No block is formed» / «No se forma ningún bloque» con el motivo más frecuente (spec 003, RF-17; specs 004–006) en lugar de un FS; SI la rotura está desactivada en los ajustes o su resultado falló o no está calculado, ENTONCES lo dirá en su vista.
- **RF-9** (ubicuo): EL SISTEMA permitirá disponer las pestañas en mosaico vertical u horizontal, en cascada, volver a las pestañas («Reset Layout» / «Restablecer la disposición») y guardar y cargar la disposición («Save Layout» / «Guardar la disposición», «Load Layout» / «Cargar la disposición», en las preferencias del usuario; decisión 8).

Tabla y detalles:

- **RF-10** (ubicuo): EL SISTEMA mostrará bajo las vistas la tabla de resultados de la rotura activa, una fila por bloque (por combinación de juntas en la cuña, por junta en la plana y en el vuelco; la spec 012 añadirá los bloques muestreados), titulada «Wedge Results» / «Resultados de la cuña» (con «(filtered)» / «(filtrados)» si hay filtro), con las columnas por defecto de cada rotura (cuña: identificador, FS, volumen, peso, fuerzas motora y resistente, presión necesaria, juntas 1 y 2; plana: identificador, FS, volumen, altura del bloque, fuerzas motora y resistente, presión necesaria, junta; vuelco: identificador, FS, junta) y el resto elegibles, en el orden que se quiera, entre todas las de los resultados de las specs 004–006 (decisión 6); cada cabecera lleva su unidad; un clic en la cabecera ordena.
- **RF-11** (evento): CUANDO el usuario elija una fila (clic o teclado), EL SISTEMA dibujará ese bloque en las vistas, la estereográfica, la sección 2D y el detalle, y la barra de estado dirá «Viewing: Wedge block n» / «Viendo: cuña, bloque n».
- **RF-12** (ubicuo): EL SISTEMA marcará en la tabla la fila crítica (menor FS) con «▼» además del color y la fila vista con el color de selección, y ofrecerá «Show Minimum FS Block» / «Ver el bloque de FS mínimo» (en la tabla, su menú contextual y el menú «Results» / «Resultados»); tras cada cálculo cada vista muestra su bloque crítico. «Ver el de FS medio» lo trae la spec 012.
- **RF-13** (ubicuo): EL SISTEMA tendrá filtros rápidos por FS, volumen y peso (intervalos cerrados; volumen y peso solo en cuña y plana) sobre la tabla y un editor de filtros («Result Filters…» / «Filtros de resultados…») con condiciones campo–operador–valor sobre cualquier columna y sobre el análisis, agrupadas en grupos «and» / «or» anidados, el número de bloques que pasan de cada rotura, y filtros con nombre guardados en el proyecto, exportables e importables (un filtro por fichero `.ogrsbfilter`); un solo filtro se aplica a la vez y un campo que no tiene una rotura no deja pasar ninguno de sus bloques.
- **RF-14** (ubicuo): EL SISTEMA aplicará el filtro de resultados a la tabla, las vistas, el bloque crítico mostrado, la estereográfica y las exportaciones (y lo darán las gráficas de muestras y el informe de las specs 014 y 016), pero no a la probabilidad de rotura ni a las gráficas de banco (specs 012 y 013) ni al FS mínimo de la barra de estado, y lo dirá en la barra de estado («Filter applied: name» / «Filtro aplicado: nombre»).
- **RF-15** (no deseado): SI hay bloques pero ninguno pasa el filtro, ENTONCES EL SISTEMA dirá en la vista y en la tabla «All blocks are filtered out» / «Todos los bloques quedan fuera del filtro», distinto de «No se forma ningún bloque».
- **RF-16** (ubicuo): EL SISTEMA exportará la tabla de la rotura activa, con las filas filtradas o todas y las columnas elegidas, a CSV (UTF-8, punto decimal, valores completos) y a Excel (`.xlsx`, una hoja, números como números; decisión 2), con las unidades en la cabecera.
- **RF-17** (ubicuo): EL SISTEMA tendrá en la pestaña de cada análisis un panel plegable «Result Details» / «Detalles del resultado» con todos los datos y resultados del bloque visto (nombre, valor y unidad; los de todas las columnas de RF-10, más lo favorable de B11) y un filtro por texto.
- **RF-18** (ubicuo): EL SISTEMA tendrá una leyenda plegable junto a la tabla con un selector («All» / «Todas», «Toppling» / «Vuelco», «Bolt Force» / «Fuerza de los bulones», «Water Pressure» / «Presión de agua»): los modos del vuelco con su color y su letra, los modos de fallo de los bulones con su color y la escala de presión de agua con su unidad; cada parte dice cuándo no aplica.

Estereográfica:

- **RF-19** (evento): CUANDO el usuario elija «Stereonet» / «Estereográfica», EL SISTEMA la abrirá como pestaña cerrable con el widget de OGR-CoreBlock 014, con la cara del talud, la cara superior, la grieta de tracción si la hay y cada orientación etiquetada con su número, la rotura que la usa y su orientación («Joint 1 - Wedge 45/125» / «Junta 1 - Cuña 45/125»), sus polos con el color de su familia y si falla.
- **RF-20** (ubicuo): EL SISTEMA mostrará en la estereográfica planos, polos, intersecciones de las cuñas y roturas a elección, proyección de igual ángulo (por defecto) o igual área, hemisferio inferior (por defecto) o superior, rejilla y leyenda, con los colores por rotura de las opciones, la marcará con las roturas del filtro aplicado y la actualizará al elegir otra fila (el bloque visto resaltado) o cambiar el modelo.
- **RF-21** (opcional): DONDE esté marcada «Show Kinematic Limits» / «Mostrar límites cinemáticos» (por defecto, no), EL SISTEMA dibujará en la estereográfica los límites laterales de plana y de vuelco como trazos radiales discontinuos a ±límite de la dirección de buzamiento del talud y el cono de fricción de cada propiedad de junta con ángulo de fricción (prueba de Markland, Wyllie y Mah 2004, §2.6), sin sombrear zonas (decisión 3).

Barra de estado, datos al pasar y opciones:

- **RF-22** (ubicuo): EL SISTEMA mostrará en la barra de estado el FS mínimo de cada rotura con su icono, el bloque visto, el filtro aplicado y, al pasar sobre una vista, el dato del elemento bajo el cursor (bloque de la vista 3D; coordenadas x, z de la sección 2D, en el marco de la 007; plano o polo de la estereográfica), con el modo de datos «Data Tips: None / Minimum / Maximum» / «Datos: ninguno / mínimos / completos» (OGR-GUI).
- **RF-23** (evento): CUANDO el usuario elija «Display Options…» / «Opciones de visualización…», EL SISTEMA abrirá un diálogo con: decimales por magnitud (los de OGR-CoreBlock 012: coordenadas 2, FS 3, gráficas 4, el resto 2), que usan también la tabla, el detalle y la barra de estado; colores (talud, plano de rotura, bloque, superficie freática, agua encharcada, cargas, fuerzas de agua, sísmica y externa, gunita, fila vista, modos del vuelco y planos de la estereográfica por rotura); vista 3D (opacidad del talud, aristas, modo alámbrico y grosor de las aristas (R02-28), agua encharcada, superficie freática, contornos de agua, talud en la vista del vuelco); vista 2D (fuerzas de agua, sísmica y externas, motora y normal, escala, cotas, relleno de agua, línea de empuje y su grosor); el modo de los datos al pasar; con «Defaults…» / «Por defecto…» que guarda o restaura los del usuario (decisión 4). Cada opción mueve el dibujo o el número que nombra (regla 7).
- **RF-24** (evento): CUANDO el usuario elija «Copy to Clipboard» / «Copiar al portapapeles», EL SISTEMA copiará la vista activa como imagen (en «Todos los análisis», las vistas a la vez; en una pestaña, su 3D y su 2D; la estereográfica).

Recibido de las specs 006–009:

- **RF-25** (evento): CUANDO el usuario elija «Toppling Block Details…» / «Detalle de los bloques de vuelco…», EL SISTEMA mostrará, para la junta de vuelco vista, una fila por bloque desde el pie con lo que la 006 da de cada uno (tipo, altura, área, peso, FS, modo, fuerzas de vuelco y de deslizamiento, fuerza transmitida, altura y posición relativa del punto de aplicación, corte en la junta, normal y corte en la base, tracción en la base), con unidades y exportable a CSV y Excel; gris con su motivo sin vuelco.
- **RF-26** (evento): CUANDO el usuario elija «Add Phreatic Surface» / «Añadir superficie freática» con la sección 2D a la vista, EL SISTEMA tomará cada clic sobre la sección como un punto (x, distancia horizontal detrás del origen, y z, cota desde la del origen, como la 007), con la línea provisional, terminará con Intro, doble clic o el menú contextual y cancelará con Escape; la tecla «t» abre la tabla de coordenadas de la 007. Desde «Todos los análisis», la orden abre la pestaña del análisis activo con su sección (B6). **Cambiado por R01-18 (2026-12-16)**: mientras se dibuja, la barra de estado da las coordenadas y qué hacer (también con los «data tips» apagados); al acabar el dibujo, sea como sea (también al quitar la pestaña), deja de pedir los puntos; los puntos del ratón se redondean a los decimales de las coordenadas del proyecto.
- **RF-27** (ubicuo): EL SISTEMA dibujará la superficie freática en la sección 2D (con su prolongación horizontal más allá del primer y último punto en trazo discontinuo y el relleno de agua si está marcado) y en 3D extruida a lo largo de la cresta, translúcida.
- **RF-28** (opcional): DONDE esté marcada «Show Water Contours» / «Mostrar contornos de agua», EL SISTEMA coloreará cada cara del bloque visto con la presión del agua (la freática sobre las juntas y la grieta, la encharcada sobre las caras libres; la API de la 007) y mostrará su escala «Water pressure (kPa)» / «Presión de agua (kPa)» en la unidad del proyecto; gris con «The model is dry» / «El modelo está en seco» sin agua.
- **RF-29** (evento): CUANDO el usuario elija «Contour Options…» / «Opciones de contornos…», EL SISTEMA abrirá la pieza de contornos de OGR-GUI con rango automático o dado, número o tamaño de intervalos (8 por defecto) y tabla de colores, con vista previa; se guardan con las opciones de visualización.

Proyecto y API:

- **RF-30** (ubicuo): EL SISTEMA guardará en la versión 10 del formato del proyecto una sección `views` con las columnas elegidas de cada rotura, los filtros con nombre, el filtro aplicado y las opciones de visualización, fuera de la huella del modelo (cambiarlas no deja desfasado ningún resultado); SI se abre un fichero anterior, ENTONCES le dará los valores por defecto y dirá que lo convirtió. Cada cambio es un paso de deshacer con nombre («Table columns» / «Columnas de la tabla», «Result filters» / «Filtros de resultados», «Display options» / «Opciones de visualización»).
- **RF-31** (ubicuo): EL SISTEMA dará en la API la tabla de una rotura (columnas con unidad, filas, crítica, filtro), su exportación, el detalle de un bloque, la geometría de un bloque para dibujarlo y las operaciones de columnas, filtros y opciones; la ventana usa la API y da el mismo resultado.

La cámara (R01-09, 2026-12-16):

- **RF-32** (evento): CUANDO se abra un proyecto, se cree o cambie la dirección del talud, EL SISTEMA pondrá la cámara de cada vista 3D por delante de la cara del talud; un giro del usuario se conserva mientras la dirección no cambie.
- **RF-33** (evento): CUANDO se abra un proyecto, se cree, se recalcule o cambie el tamaño de una vista 3D, EL SISTEMA la encuadrará con el talud entero (el sólido del talud, el agua dibujada y los bloques), o con los bloques si el usuario pidió «Zoom to Block» / «Encuadrar el bloque» en esa vista; SI el usuario ha girado, desplazado o acercado la cámara, ENTONCES al cambiar el tamaño conservará su centro y lo que cabe en el lado corto de la vista.
- **RF-34** (ubicuo): EL SISTEMA ofrecerá «Zoom to Slope» / «Encuadrar el talud» y «Zoom to Block» / «Encuadrar el bloque» para la vista activa en el menú «View» / «Vista» y en «View > 3D View» / «Vista > Vista 3D», donde sustituyen a «Zoom to fit all» / «Encuadrar todo» y «Zoom to fit» / «Encuadrar» de OGR-CoreBlock, las mismas órdenes con otro nombre, que siguen en el menú contextual de la vista (desde OGR-CoreBlock `v0.1.12`).

## Requisitos no funcionales

- Rendimiento: cambiar de fila redibuja vistas, estereográfica y detalle en < 200 ms con el proyecto por
  defecto; la tabla admite 10 000 filas (probabilístico) con desplazamiento fluido (modelo virtual) y filtrado en
  < 500 ms; el arranque sigue midiéndose hasta la ventana (< 3 s, spec 001): las vistas 3D se construyen justo
  después de mostrarla (decisión 9).
- Validación: no es numérica; los valores de la tabla son los de las specs 004–006. Se comprueba que la tabla de
  los tutoriales 1 y 3, por la API y en la ventana, tiene las filas (emparejadas por juntas: la referencia
  numera distinto en su ventana y en su cálculo por lotes) y los valores de los ficheros del cálculo por lotes del
  tutorial 7 (en `../Referencias/Ejemplos/`), con los decimales de las opciones, y que la exportación CSV los da a
  1e-9 relativo; el proyecto por defecto no tiene fichero de lotes (decisión 7).
- Idiomas: EN/ES en títulos de vista, columnas, leyendas y etiquetas de la estereográfica.

## UX

Reglas: B4, B5 (FS mínimo en título y barra de estado, crítico destacado), B6, B7 (todas las órdenes
de vista en menú y buscador; ninguna depende del foco de la vista 3D), B10, B11 (los bloques
infinitamente estables se rotulan como tales; lo favorable en el detalle), B12. Lo propio del programa en
`guia-de-interfaz.md`: las tres vistas a la vez, la tabla con la crítica destacada, la estereográfica
etiquetada por rotura.

Lista por pieza (Block):
- [x] La acción está en un menú y en el buscador de órdenes (las órdenes de la vista 3D, en «Ver > Vista 3D»).
- [x] Lo deshabilitado dice por qué.
- [x] Los colores de bloques, familias y estados coinciden con el resto de vistas y se distinguen también sin color (letras de los modos del vuelco, «▼» de la crítica, anillo de los fallos en la estereográfica).
- [x] Cada número lleva su unidad o criterio.
- [x] Cambiar un dato recalcula y redibuja (o muestra progreso y Cancelar).
- [x] Las entradas numéricas seleccionan al entrar y validan en línea.
- [x] Escape cierra solo el editor activo; todo se deshace.
- [x] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [x] Ningún nombre del programa de referencia (regla 9).

Lista de OGR-GUI que aplica: Diálogo (opciones de visualización, filtros, columnas), Acción y entrada de
menú, Barra de estado, leyenda, gráfico (color nunca solo, «…» legible, no modal), Texto.

## Casos límite

- Un análisis desactivado en los ajustes: no tiene pestaña ni vista en «Todos los análisis»; la barra de estado ya dice por qué (spec 001).
- Un solo análisis activo: «Todos los análisis» muestra una vista grande.
- Pantalla de 1366×768: las vistas, la tabla y la barra de estado caben sin desplazar; la leyenda y el detalle se pliegan.
- Probabilístico con 30 000 bloques: la tabla es virtual; la estereográfica no dibuja 30 000 polos sin agruparlos (spec 012).
- Valores infinitos en la tabla: se muestran como «∞ (stable)» / «∞ (estable)» y se ordenan al final en los dos sentidos.
- Etiquetas que se solapan en la estereográfica: las coloca el widget de OGR-CoreBlock 014; en la sección 2D se desplazan, nunca se superponen.
- Sin OpenGL: la vista 3D lo dice (OGR-CoreBlock 015) y la tabla, la sección 2D y la estereográfica siguen.
- Resultado desfasado (cálculo automático apagado): la vista lo dice y no dibuja un bloque de otro modelo.
- Una fila elegida que desaparece al recalcular o al filtrar: se ve la crítica de lo que queda.

## Fuera de alcance

- Las gráficas (spec 014), la sensibilidad (spec 011) y el informe (spec 016).
- Animaciones de la rotura.
- Ventanas flotantes en varios monitores.
- El «filtro de selección» de la referencia (sin documentar; decisión 10).
- Mostrar u ocultar el cubo y los ejes (B10: siempre visibles). *(El modo alámbrico, que estaba aquí, lo pidió la propietaria el 2026-12-25: R02-28.)*
- La forma de los diagramas de fuerza a lo largo de cada bulón: los bulones se colorean por su modo de fallo (decisión 11). *(Hecho por R02-11, 2026-12-23: el diagrama se dibuja sobre el bulón, que toma el color de su propiedad.)*

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde (641 pasados, 0 fallos con la máquina libre; con
  ella cargada fallan dos tests de tiempos que ya fallaban antes de esta spec: anomalías en `tasks.md`).
- [x] Las tablas de los tutoriales 1 y 3 coinciden con los ficheros de referencia.
- [x] Demostración manual del recorrido vistas → tabla → estereográfica → 2D en los dos idiomas y los dos temas, a 1366×768: OK de la propietaria (2026-12-11).
- [x] Lista UX marcada.

## Decisiones de la reevaluación (2026-12-11)

Clarificación contra el código de las specs 001–009, la `v0.1.2` de OGR-CoreBlock, la ayuda y el análisis de interfaz
de la referencia y su cálculo por lotes. Las dudas del borrador se cierran con la documentación (1, 5, 10) o con la
propietaria (2, 3, 4).

1. **Pestañas, no paneles acoplables (duda 1).** La referencia tiene «All Analyses» y una ventana por análisis, y sus
   órdenes de ventana (mosaico vertical u horizontal, cascada, restablecer, guardar y cargar la disposición) ordenan las
   pestañas; se toma eso con un área de pestañas de Qt que pasa a subventanas al hacer mosaico. El panel de juntas de la
   003 sigue acoplable.
2. **Excel con un escritor propio (RF-16; propietaria).** No hay biblioteca de `.xlsx` en el entorno y no se añade
   dependencia: un `.xlsx` mínimo (una hoja, cabecera, números como números) con la biblioteca estándar, en la API. Si
   otro programa lo necesita, se pide a OGR-GUI.
3. **Límites cinemáticos en la estereográfica (RF-21; propietaria).** La referencia no los dibuja. Se dibujan, con una
   casilla apagada por defecto, los límites laterales y el cono de fricción (Wyllie y Mah 2004, §2.6, y
   `StereoCone.friction` de OGR-CoreBlock 014); las zonas sombreadas quedan fuera.
4. **Todo lo de las vistas en el proyecto (RF-23, RF-30; propietaria).** Columnas, filtros, filtro aplicado y opciones
   de visualización van en una sección `views` del fichero (formato 10), fuera de la huella del modelo, y se deshacen;
   las opciones de visualización tienen «Por defecto…» como los ajustes del proyecto (la referencia: «Make current
   settings the default» / «Restore original program defaults»).
5. **La sección 2D de la cuña es la del buzamiento del talud (RF-4; antes duda 4).** La ayuda no lo dice; la figura de
   la sección del tutorial 1 rotula la cara con su buzamiento real (70°) y el borde inferior de la cuña 3–4 a unos
   46,8°, el buzamiento aparente de su línea de intersección (43,4° hacia 070,75°) sobre la dirección del talud (045°),
   46,4°: la cuña se **proyecta** sobre el plano vertical de la dirección del talud, no se corta por su línea de
   intersección. La plana y el vuelco ya están en esa sección (specs 005 y 006).
6. **Todas las columnas de los resultados son elegibles (RF-10).** La referencia solo deja elegir las columnas por
   defecto y da el resto en el detalle y en el cálculo por lotes (44 de la cuña, 28 de la plana, 16 del vuelco). Aquí
   cada dato del cálculo por lotes es una columna elegible, con las de la spec 006 que faltan en la referencia; las de
   vuelco por flexión y corte son de la spec 018. Los identificadores son los de las specs 004–006 (ordenados por
   juntas), estables entre la ventana, la API y la exportación (la referencia numera distinto en su ventana y en su
   lote).
7. **Validación de la tabla (requisitos no funcionales).** Los ficheros del tutorial 7 existen para los tutoriales 1, 3,
   4, 5 y 6; no hay para el proyecto por defecto. Se comparan por juntas y no por identificador. Dos columnas de la
   referencia no son comparables y se dicen: escribe «Slope Angle» 0 en la plana y el vuelco, y la línea de
   intersección hacia arriba (inmersión negativa, dirección opuesta); aquí se da el ángulo de la cara y la línea hacia
   abajo, como la dirección de deslizamiento.
8. **La disposición, en las preferencias (RF-9).** La referencia guarda y carga una disposición; es del usuario, no del
   talud: va a sus preferencias (una), no al fichero.
9. **Arranque (requisitos no funcionales; spec 001, decisión 11).** VTK cuesta alrededor de un segundo: la ventana se
   muestra con la tabla y la barra de estado y construye las vistas 3D en cuanto está a la vista, para que el arranque
   siga por debajo de 3 s.
10. **Sin filtro de selección (antes duda 2).** No tiene página de ayuda ni aparece en el análisis de interfaz con
    función; queda fuera.
11. **Colores (antes duda 3; RF-6, RF-18, RF-23).** Los modos del vuelco toman los colores de la referencia (estable
    verde, vuelco azul, deslizamiento amarillo, corte y flexión grises) y llevan además una letra en cada bloque y en la
    leyenda (E, V, D en español; St, To, Sl en inglés), así que nunca va el color solo (B4) y el tema oscuro no lo
    necesita; los modos de fallo de los bulones, los de la ayuda «Force Diagrams» (arranque verde, tracción rojo,
    compresión azul oscuro, desconchado cian, corte magenta, fuerza simple verde oscuro, definido por el usuario
    amarillo); el bloque, naranja; el talud, crema translúcido; los planos de la estereográfica por rotura, tonos
    oscuros propios (los de la referencia, verde claro y cian, apenas se ven sobre blanco). Todos se cambian en las
    opciones.
12. **La geometría del bloque visto se recalcula (RF-6, RF-11).** Los resultados no guardan vértices (se guardan con el
    proyecto y serían miles); la vista pide a la API la del bloque elegido, que la reconstruye con las mismas funciones
    de las specs 004–006, y los bulones de un bloque que el resultado no detalla (spec 009, decisión 12).
13. **El filtro no cambia el FS mínimo de la barra de estado (RF-14).** La referencia quita el FS mínimo de la barra
    cuando todo queda filtrado; aquí el FS mínimo es del análisis entero (B5: el resultado del análisis no depende de
    qué filas se miran) y el bloque mostrado tras calcular es el crítico de los que pasan el filtro.
15. **Opciones que aquí no moverían nada (RF-23, regla 7).** El color de fondo sigue al tema claro u oscuro de
    OGR-GUI (la vista 3D y la estereográfica de OGR-CoreBlock ya lo hacen) y no es una opción; la transparencia de los
    diagramas de bulones llega con los diagramas (decisión 11, fuera de alcance; R02-11 los trae sin esa opción: en 3D la banda va rayada), la probabilidad en porcentaje con la
    spec 012, los decimales de las gráficas con la 014 (el fichero ya los guarda, con los de OGR-CoreBlock 012) y los
    colores de corte y flexión del vuelco con la 018: cada una entra con lo que mueve. El cubo y los ejes
    no se ocultan (B10).
14. **Lo que todavía no existe se conecta después.** La probabilidad de rotura en el título y «Ver el de FS medio»
    (spec 012), el filtro en las gráficas de muestras (014) y en el informe (016), las columnas de flexión (018): el
    plan dice dónde.

## Recibido de la spec 006 (2026-12-09)

Integrado en RF-6, RF-7, RF-8, RF-18 y RF-25 (la tabla de bloques de vuelco, su dibujo en 2D y 3D con la línea de
empuje y los colores de los modos, y el motivo de una junta sin bloques en el título de la vista).

## Recibido de la spec 007 (2026-12-11)

Integrado en RF-26 a RF-29 (dibujar la superficie freática con clics en la sección 2D, abrir la pestaña de un análisis
desde «Todos los análisis», los contornos de agua y sus opciones). La validación del tutorial 3 (0–147,15 kPa en 8
intervalos, captura 182) se comprueba con la presión de la API de la 007 en el pie.

## Recibido de las specs 008 y 009 (2026-12-11)

Integrado en RF-5 y RF-6: las flechas de las cargas (presión, cargas puntuales, sismo) y de los bulones, la gunita
sobre la cara y los bulones coloreados por su modo de fallo con su leyenda (RF-18).
