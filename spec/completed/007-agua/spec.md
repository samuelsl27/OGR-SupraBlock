# Spec 007 — Agua

> Estado: **completada** (2026-12-11). Reevaluada a petición de la propietaria («evalúa el código existente y
> adapta la spec… redacta el plan, las tareas y empieza con las tareas hasta completar la spec»), implementada y
> validada el mismo día; la propietaria dio por buena la demostración (capturas) el 2026-12-11. Las decisiones
> 1–3 son suyas; el resto son lecturas de la documentación y de los resultados de la referencia, con su evidencia,
> al final. **Cambiada por R01-30 (2026-12-16)**: un quinto método, «Por llenado» (`percent_filled`), con el
> porcentaje y la posición del máximo (a media altura, en el pie, en la base de la grieta), para la cuña y la plana
> (formato 18); el vuelco queda en seco con él. Ver «Fuera de alcance» y la decisión 12. **Cambiada por R01-18
> (2026-12-16)**: una superficie que el método no usa se dice (`water.surface_unused`, en la barra, la página del agua
> y la API) y, al ponerla, se ofrece el método «Superficie freática» en una pregunta que no bloquea; el pie del talud
> que propone la tabla (RF-18) va con los decimales de las coordenadas del proyecto. **Cambiada por R01-28
> (2026-12-18)**: el cálculo del agua del vuelco no cambia; cuando el agua empuja la base de un bloque más de lo que lo
> aprieta su peso, la base se abre, el FS se queda en 0,1 y el programa dice qué bloque y el cociente de los dos empujes
> (ver la spec 006). **Cambiada por R02-10 (2026-12-23)**: una casilla del agua encharcada, «El agua encharcada entra
> por las juntas» (`ponded.enters_joints`, apagada por defecto; formato 26), la lleva a las juntas y a la grieta de la
> cuña y de la plana (RF-7); la sección 2D dibuja la superficie libre y el diagrama de presión. El vuelco no cambia.
> **Cambiada por R02-23 (2026-12-24)**: el diálogo dice de qué altura es el porcentaje de llenado y hasta qué cota llega el
> agua en el bloque plano crítico, y bajo la cota del agua encharcada, la del pie y el agua que hay sobre él. La tabla de
> la freática dice si el método no la usa, y la pregunta que ofrece el método se cierra cuando deja de ser cierta.

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (clarificación,
> plan, tareas, implementación), como dice la regla 10 de `AGENTS.md`. Si una
> dependencia **dura** no está hecha, no se empieza: se avisa a la propietaria
> con la lista de lo que falta. Una **blanda** no bloquea: la spec se hace sin
> ella y la conecta cuando llega (el plan dice cómo). Antes del plan, además, la
> spec se **reevalúa** contra el estado actual del código y de las specs de las
> que depende (`/sdd-clarify`): el software avanza y lo escrito hoy puede haber
> quedado atrás.

Fase 4 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-005 Resistencia de juntas | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| C-006 Equilibrio de bloque rígido | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| C-007 Presiones de agua sobre una junta | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio la incluye |
| S-003 Familias de juntas | este repositorio | **dura** | `003-familias-de-juntas` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-004 Rotura en cuña | este repositorio | **dura** | `004-rotura-en-cuna` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-005 Rotura plana | este repositorio | **dura** | `005-rotura-plana` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-006 Rotura por vuelco | este repositorio | **dura** | `006-rotura-por-vuelco` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-009 Normas de diseño | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta que fija este repositorio la incluye |
| C-012 Unidades | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta que fija este repositorio la incluye |
| C-016a Editores comunes (propiedades de junta) | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta que fija este repositorio la incluye |

La necesitan (dependencia dura): ninguna todavía. La 010 (vistas) la necesita blanda: dibuja el agua y
pinta los contornos que esta spec le pasa (decisión 1); la 012 muestrea sus cotas y Hu.

Comprobación del 2026-12-11 (paso 0 de la clarificación, del plan y de las tareas), con la `v0.1.2` de
OGR-CoreBlock fijada en `pyproject.toml` e instalada desde su etiqueta:

- C-005 y C-006: **hechas** (roadmap de OGR-CoreBlock «Hecho», versión 0.1.0; la `v0.1.2` es posterior).
- C-007: **hecha**. El roadmap de OGR-CoreBlock la marca «Hecho» (2026-12-07) con versión 0.2.0, pero
  su código está en la etiqueta fijada (`ogr_coreblock.water`: `water_force`, `face_polygons`,
  `water_table_pressure`, `water_surface_pressure`, en el árbol de la `v0.1.2`). Es la misma discrepancia
  de la columna «Versión» que anotaron las specs 002 (decisión 12) y 003 con C-016a: el código está en la
  etiqueta fijada, así que cuenta como hecha. El borrador pedía «`v0.2.0` o posterior»; se cambia a «la
  etiqueta la incluye», como en la 003.
- S-003, S-004, S-005 y S-006: **hechas** (`spec/completed/`, roadmap «Hecho»). S-003 no estaba en la
  tabla del borrador aunque esta spec añade la casilla y la presión de agua a la propiedad de junta (su
  «Recibido de la spec 003»); el mapa de `../../00_ROADMAP.md` tampoco la lista para S-007: se avisa a la
  propietaria (regla 10).
- Blandas, todas en la etiqueta fijada y usadas desde el principio: C-009 (el factor parcial de la presión
  de agua, `design_water`), C-012 (el peso específico del agua por defecto de cada sistema de unidades,
  `UnitSystem.water_unit_weight`) y C-016a (la página propia en el editor de propiedades de junta,
  `add_page`). No estaban en la tabla del borrador: se añaden.

Última reevaluación: 2026-12-11 (`/sdd-clarify`, decisiones abajo).

## Contexto y objetivo

El agua es lo que más baja el FS de un talud rocoso. Hay dos efectos distintos: el agua **encharcada**
delante del talud o sobre su cara superior, que empuja sobre las caras libres del bloque y suele
estabilizar, y el agua **en las juntas** y en la grieta de tracción, que empuja el bloque y reduce la
tensión normal efectiva. Esta spec fija un único modelo de agua para las tres roturas, los cuatro métodos
del agua en las juntas (seco, cota, superficie freática y presión por junta), la superficie freática y su
edición por tabla, a qué juntas se aplica, cómo entra en el equilibrio de cada rotura y qué resultados da.
La presión sobre un polígono (integral, resultante y su punto) es de OGR-CoreBlock 007; el equilibrio, de
OGR-CoreBlock 006 (cuña y plana) y de la spec 006 (vuelco); el factor parcial, de OGR-CoreBlock 009. El
planteamiento es el clásico de Hoek y Bray (1981) y Wyllie y Mah (2004); el del vuelco, el de la teoría de
vuelco del programa de referencia (decisión 2).

Las vistas que dibujan el agua, la superficie freática dibujada con el ratón y los contornos de presión
son de la spec 010 (decisión 1): esta spec les da los datos.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 043–046, 056,
180–182; `03_dialogos_de_entrada.md`, «Slope Properties»), su ayuda descargada (temas «Water Pressure
Overview», «Ponded Water Pressure», «Joint Water Pressure», «Phreatic Surface», «Slope Water Parameters»,
«Joint Water Parameters», tutorial 3), la teoría y la ayuda del programa de referencia de vuelco («Water
Pressure», «Adding a Phreatic Surface»), los manuales de verificación (`../Referencias/Ejemplos/`) y los
resultados por lotes del tutorial 7.

## Usuarios / actores

- Geotécnico que estudia el talud en seco, con nivel freático o con un embalse al pie.
- Las specs 004–006, que reciben las fuerzas de agua de cada bloque; la 010, que dibuja el agua y pinta sus
  contornos; la 012, que muestrea cotas y Hu; la 016, que la lleva al informe; la 017, que la expone por MCP.

## Historias de usuario

- H1: Como geotécnico quiero dar una cota de agua subterránea y que las tres roturas la tengan en cuenta a la vez.
- H2: Como geotécnico quiero dar una superficie freática por sus puntos, pegarlos o importarlos, y editarlos.
- H3: Como geotécnico quiero dar la presión media medida en cada junta y en la grieta.
- H4: Como geotécnico quiero un embalse delante del talud y saber si me ayuda o me perjudica.
- H5: Como geotécnico quiero ver qué fuerza de agua actúa sobre cada cara del bloque.

## Requisitos funcionales (EARS)

El modelo del agua:

- **RF-1** (ubicuo): EL SISTEMA tendrá un único modelo de agua para las tres roturas: el agua encharcada
  («Apply ponded water» / «Aplicar agua encharcada», su cota y su peso específico), el método del agua
  subterránea («Dry» / «Seco», por defecto; «Elevation» / «Cota»; «Water surface» / «Superficie freática»;
  «Custom pressure» / «Presión por junta») con su cota, su peso específico y Hu, la superficie freática, y el
  agua de la grieta de tracción («Apply groundwater» / «Aplicar agua subterránea», marcada por defecto, y su
  presión). Las cotas se miden desde la del origen del talud (decisión 4).
- **RF-2** (ubicuo): EL SISTEMA dará a un proyecto nuevo las cotas en 0, Hu 1, las presiones en 0 y los dos
  pesos específicos del agua por defecto del sistema de unidades del proyecto (9,81 kN/m³ en los métricos;
  62,4 lb/ft³ en el imperial; OGR-CoreBlock 012), sin cambiarlos después si cambia el sistema (decisión 11).
- **RF-3** (no deseado): SI un peso específico no es mayor que 0, Hu no está entre 0 y 1, una presión es
  negativa, una cota no es finita o la superficie freática no tiene al menos dos puntos con la x creciente,
  ENTONCES EL SISTEMA lo rechazará nombrando el dato, igual al leer el fichero, en la API y en los diálogos.
- **RF-4** (ubicuo): EL SISTEMA tendrá en cada propiedad de junta «Apply groundwater» / «Aplicar agua
  subterránea» (marcada por defecto) y su presión de agua para «Presión por junta» (kPa, 0 por defecto); la
  junta basal y la base de los bloques de vuelco usan las de su propiedad (decisión 7).
- **RF-5** (ubicuo): EL SISTEMA guardará el agua y los datos de agua de las propiedades en la versión 7 del
  formato del proyecto; SI se abre un fichero anterior, ENTONCES EL SISTEMA le dará el agua de RF-2 en
  unidades métricas (seco), las propiedades con el agua aplicada y presión 0, y dirá que lo convirtió.

Agua encharcada:

- **RF-6** (opcional): DONDE «Aplicar agua encharcada» esté marcado, EL SISTEMA aplicará la presión
  hidrostática γp · (zp − z) sobre las caras libres de cada bloque (la cara del talud y la superior, también
  por encima de la cresta si la cota la supera) por debajo de su cota, con su peso específico y sin Hu
  (decisión 6).
- **RF-7** (ubicuo): EL SISTEMA tratará en la cuña y en la plana la cara del talud y la superior como
  impermeables: el agua encharcada no cambia la presión en las juntas ni en la grieta. *(Cambiado por R02-10: así es con
  la casilla «El agua encharcada entra por las juntas» apagada. Marcada, cada punto de las juntas y de la grieta que
  admiten agua toma la mayor entre γw · (zp − z), sin Hu, y la presión del método; con «Por llenado», la del método es
  Hu · γw por la profundidad vertical bajo la menor de la cara del talud y la cara superior reducida hacia el pie del
  bloque en la proporción del llenado, sin el lugar del máximo.)*
- **RF-8** (ubicuo): EL SISTEMA permitirá un peso específico del agua encharcada distinto del del agua
  subterránea (relleno, estériles) y lo dará con el resultado de cada rotura.

Agua en las juntas:

- **RF-9** (opcional): DONDE el método sea «Cota», EL SISTEMA aplicará en las juntas y en la grieta
  u = Hu · γw · (zw − z) por debajo de la cota zw (ley hidrostática completa; decisión 5).
- **RF-10** (opcional): DONDE el método sea «Superficie freática», EL SISTEMA aplicará
  u = Hu · γw · (zs(x) − z), con zs la cota de la superficie sobre el punto, en la sección vertical en la
  dirección en que mira el talud y extruida a lo largo de la cresta, prolongada en horizontal más allá de
  su primer y último punto (decisión 4); la integral es exacta (decisión 9).
- **RF-11** (opcional): DONDE el método sea «Presión por junta», EL SISTEMA aplicará en cada junta la presión
  constante de su propiedad y en la grieta la suya, sin Hu ni peso específico.
- **RF-12** (ubicuo): EL SISTEMA aplicará el agua subterránea a una junta solo si su propiedad tiene «Aplicar
  agua subterránea» marcado, y a la grieta solo si lo tiene la suya; nunca habrá succión (u ≥ 0).
- **RF-13** (estado): MIENTRAS el método sea «Superficie freática» y no haya superficie, EL SISTEMA calculará
  las juntas en seco y lo dirá: «Missing phreatic surface: the joints are computed dry» / «Falta la
  superficie freática: las juntas se calculan en seco», en la barra de estado, en el diálogo del agua y en
  la API.
- **RF-14** (ubicuo): EL SISTEMA sumará la fuerza de agua de cada cara (la integral de la presión contra su
  normal exterior, OGR-CoreBlock 007) a las fuerzas activas del bloque (OGR-CoreBlock 006; decisión 8),
  multiplicada por el factor de la presión de agua de la norma de diseño del proyecto (OGR-CoreBlock 009,
  `design_water`; decisión 10).

Vuelco (decisiones 2 y 3):

- **RF-15** (ubicuo): EL SISTEMA aplicará el agua del vuelco por metro de talud junta a junta: el agua de
  cada junta entre bloques llega a donde la junta corta la cota o la superficie freática, y como mucho a lo
  alto de la junta, el contacto entre los dos bloques (el más bajo de sus dos altos; el propio alto en la
  última); la presión Hu · γw · (nivel − z) actúa en la parte mojada de las dos caras, y en la base de cada
  bloque, lineal entre las presiones de sus dos esquinas inferiores, nula en la esquina delantera del bloque
  del pie (el agua sale por la cara del talud); con «Presión por junta», la de la propiedad de la junta en
  los contactos y la de la propiedad de la base en las bases. Cada fuerza entra con su punto por la entrada
  de fuerzas externas de la spec 006 (su RF-15).
- **RF-16** (opcional): DONDE haya agua encharcada en el vuelco, EL SISTEMA la aplicará sobre las caras
  libres de cada bloque por debajo de su cota (lo alto del bloque, la parte de cada lado que asoma sobre su
  vecino y el frente del bloque del pie), y en una junta cuyo alto quede bajo el agua encharcada tomará la
  mayor de su presión de agua subterránea y la del agua encharcada.

La superficie freática:

- **RF-17** (ubicuo): EL SISTEMA tendrá una sola superficie freática para las tres roturas, como polilínea de
  puntos (x, z): x la distancia horizontal por detrás del origen, perpendicular a la cresta (negativa delante
  de la cresta), y z la cota desde la del origen; la guarda aunque el método sea otro.
- **RF-18** (evento): CUANDO el usuario elija «Add Phreatic Surface…» / «Añadir superficie freática…», EL
  SISTEMA abrirá la tabla de coordenadas con dos puntos a la cota del agua subterránea, del pie del talud a una
  altura del talud por detrás de la cresta, para editarlos. **Cambiado por R01-18 (2026-12-16)**: el pie, que
  calcula el programa, con los decimales de las coordenadas del proyecto; la cota y la altura, como están.
- **RF-19** (evento): CUANDO el usuario elija «Edit Phreatic Surface…» / «Editar superficie freática…», EL
  SISTEMA abrirá una tabla de coordenadas (x, z) editable, en la unidad del proyecto, con filas que se añaden
  y se borran, pegar desde el portapapeles e importar desde un fichero de texto o CSV, que valida en línea
  (RF-3).
- **RF-20** (evento): CUANDO el usuario elija «Delete Phreatic Surface» / «Borrar superficie freática», EL
  SISTEMA la borrará como un paso del historial que se deshace, sin confirmación.
- **RF-21** (estado): MIENTRAS haya superficie, EL SISTEMA dejará gris «Añadir» diciendo que se edita con
  «Editar»; MIENTRAS no la haya, dejará grises «Editar» y «Borrar» diciendo que no hay superficie.

Diálogos y API:

- **RF-22** (ubicuo): EL SISTEMA tendrá en «Slope > Properties…» / «Talud > Propiedades…» la página «Water
  Parameters» / «Parámetros de agua» con el agua encharcada, el método y sus datos, y el agua de la grieta;
  los datos que el método no usa quedan grises diciendo por qué, y Aceptar hace un solo paso «Slope
  properties» con el material y el agua.
- **RF-23** (ubicuo): EL SISTEMA tendrá en «Joints > Properties…» / «Juntas > Propiedades…» la página «Water
  Parameters» / «Parámetros de agua» de cada propiedad, con «Aplicar agua subterránea» y su presión, gris
  salvo con «Presión por junta», diciendo por qué.
- **RF-24** (ubicuo): EL SISTEMA dará en la API el agua del proyecto con sus problemas (RF-13), la cambiará
  con la de las propiedades del talud, pondrá y borrará la superficie freática, y dará la presión del agua
  subterránea y la del agua encharcada en cualquier punto (los contornos de la spec 010).

Resultados:

- **RF-25** (ubicuo): EL SISTEMA dará con cada rotura el agua con que se calculó (método, cotas, pesos
  específicos, Hu) y: en la cuña, la fuerza y la presión media del agua en cada junta y en la grieta y la
  fuerza del agua encharcada; en la plana, las del plano y de la grieta y la del agua encharcada; en el
  vuelco, cada fuerza de agua de cada bloque con su cara y su punto en la sección; en las tres, la fuerza de
  agua total de cada bloque.
- **RF-26** (ubicuo): EL SISTEMA señalará el agua encharcada como fuerza favorable de un bloque cuando empuje
  en contra de su movimiento (B11).
- **RF-27** (ubicuo): EL SISTEMA calculará el mismo resultado en la ventana y en la API con los mismos datos
  (la ventana usa la API).

## Requisitos no funcionales

Validación numérica (regla 1). Tolerancias: las cifras que imprime la fuente; las salidas del cálculo por
lotes del programa de referencia, con 15 cifras, a 1e-9 relativo.

| Caso | Fuente | Qué se compara |
|---|---|---|
| Tutorial 3, superficie freática a −5 m y agua encharcada a −10 m | Programa de referencia, resultados por lotes del tutorial 7 | Las tres cuñas (FS 0,400800187757788 de las juntas 1 y 3, 0,608162311450959 y 0,609270788922774), sus fuerzas motora y resistente, normales y presión necesaria; el bloque plano: FS 0,433547813691274, N 44 224,8065, σn 38,3891, τ 26,8804, D 71 425,9002, R 30 966,5429 kN, presión necesaria 49,9266 kPa, dirección 53,1846/44,9939 |
| Tutorial 3, por cota a −5 m y con la superficie igual a la cota | Programa de referencia (ayuda del tutorial 3) | Cuña de las juntas 1 y 3: 1,096 en seco → 0,237; plana 0,335 (±0,0005) |
| Contornos del tutorial 3 | Programa de referencia (captura 181) | Presión máxima 147,15 kPa (15 m de agua en el pie), por RF-24 |
| Presión media por junta (cuña) | Priest (1993), problemas 6 y 7 del manual de verificación de taludes | FS 1,497 (con la carga de 180 kN, 168/70, sumada en el test) y 0,849; fuerzas normales, motora y resistente a sus dos decimales en MN |
| Presión media por junta (cuña) | Monte Mayuyama, caso 2 del problema 5 del mismo manual | 0,406 MPa en las dos juntas: FS 0,961 |
| Plano con agua a media altura, sin grieta | Hoek (2007), «A slope stability problem in Hong Kong»; problema 1 del manual de verificación de rotura plana | Superficie freática del pie a la vertical del punto medio del plano a la cota de la cresta, con k = 0,08 sumado en el test: FS 0,8184254 (±5e-7) |
| Plano con grieta al 90 % | El mismo | Presión media γw zw/2 en el plano y en la grieta, zw = 0,9 z, k = 0,08: FS 1,0654738 (±5e-6, los datos redondeados del manual) |
| Grieta al 25 %, superficie freática | Priest (1993); problema 6 del manual de verificación de rotura plana | FS 1,04898 (±5e-6) |
| Grieta con 14 m de agua | Sharma, Raghuvanshi y Anbalagan (1995); problema 2 | Los 18 FS (1,57049 … 1,57849) con el porcentaje de llenado de su tabla (±5e-6) |
| FS frente a z/H, grieta llena | Froldi (1996); problema 3 | Las 84 cifras de su tabla (z/H de 0,05 a 0,7; c de 0 a 1 t/m²) a ±2e-5 (las distancias de la tabla, a cinco decimales) |
| Lakhwar, grieta al 50 % y al 100 % | Sharma et al. (1993); problema 4 | Los 16 FS sin sismo (4,64392 … 1,03836) a ±5e-6 |
| Vuelco con las juntas llenas | Goodman y Bray (1976), modificado; problema de vuelco 11 de los manuales de verificación de taludes y de vuelco | Con γw = 1 kN/m³ (el modelo instalado): FS 0,972 con las juntas llenas (±0,0005) y con su superficie dibujada (±0,0015); con γw = 10 kN/m³ (2,5 y 1 t/m³ del programa de vuelco): 0,79 (±0,005) |
| Soluciones cerradas | Hidrostática | Una cara rectangular sumergida: U = γw b h²/2 a h/3 de su base; Hu y los pesos específicos escalan la fuerza; con la superficie a la cota, la misma fuerza que por cota |

- Los modelos de verificación y los ficheros de los tutoriales (`../Referencias/Ejemplos/`) dan la geometría
  exacta de cada caso; los tests la copian en números (regla 9).
- Lo que necesita cargas o sismo (Kliche 1999, problema 7: su FS 1,22233 lleva una fuerza externa y sismo) se
  valida en la spec 008. Los FS del vuelco del tutorial 3 no se reproducen (decisión 2): no son validación.
- Rendimiento: con superficie freática de 50 puntos, el recálculo de los proyectos de los tutoriales cumple los
  400 ms de B2.

## UX

Reglas: B2, B5 (la falta de superficie en la barra de estado), B6 (RF-13, RF-21, RF-22, RF-23), B8 (la tabla
valida en línea), B9 (borrar la superficie se deshace), B10, B11 (RF-26).

Lista por pieza (Block):
- [x] La acción está en un menú y en el buscador de órdenes.
- [x] Lo deshabilitado dice por qué.
- [x] Los colores de bloques, familias y estados coinciden con el resto de vistas y se distinguen también sin color (esta spec no trae colores: los del agua son de la 010).
- [x] Cada número lleva su unidad o criterio.
- [x] Cambiar un dato recalcula y redibuja (o muestra progreso y Cancelar).
- [x] Las entradas numéricas seleccionan al entrar y validan en línea.
- [x] Escape cierra solo el editor activo; todo se deshace.
- [x] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [x] Ningún nombre del programa de referencia (regla 9).

Lista de OGR-GUI que aplica: Diálogo (páginas «Parámetros de agua», tabla de coordenadas), Acción y entrada de
menú, Barra de estado, Texto. El color del agua y su leyenda son de la spec 010 (decisión 1).

## Casos límite

- Cota de agua por debajo del pie o por encima de la cresta: presión nula o bloque entero sumergido; las dos válidas.
- Superficie freática que corta la cara del talud: la presión es la de la superficie dentro del macizo; no hay agua encharcada salvo que se marque.
- Superficie con puntos de x no creciente, o con un solo punto: se rechaza con el motivo (RF-3).
- Hu fuera de 0–1, peso específico 0 o negativo, presión negativa: se rechaza en el campo.
- Agua encharcada por encima de la cresta: carga también la cara superior; por encima de todo el bloque, lo envuelve.
- Subpresión mayor que el peso: el bloque se separa (FS 0, specs 004 y 005).
- Grieta sin «Aplicar agua subterránea» o propiedad sin agua: esa cara queda seca aunque esté bajo la cota.
- Método «Superficie freática» sin superficie: juntas secas, con el aviso de RF-13.
- Bloque de vuelco bajo la superficie: sus juntas llenas hasta lo alto del contacto, sin agua encharcada salvo que se marque.
- Fichero del formato 6 o anterior: abre seco (RF-5).

## Fuera de alcance

- Dibujar la superficie freática con el ratón en la sección 2D, su prolongación discontinua, la pestaña
  «Todos los análisis», los contornos de presión, sus opciones y su leyenda, y el color del agua: spec 010
  (decisión 1).
- Distribuciones de cotas y Hu: spec 012 (su RF-2).
- Flujo, redes de filtración o presiones por elementos finitos (OGR FEM2D); mallas de presión 3D (las tiene el
  programa de túneles); drenes y su efecto.
- Los modelos de llenado en porcentaje de los programas antiguos de rotura plana y de vuelco: se forman con la
  superficie freática o con la presión por junta (decisión 12). **Cambiado por R01-30 (2026-12-16)**: el llenado de
  la cuña y de la plana es ya un método propio, que sigue a cada bloque y a cada muestra (en la plana, las leyes en
  cota de Hoek y Bray 1981, cap. 7; en la cuña, su diagrama de pirámide, cap. 8); el del vuelco sigue fuera.

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Todos los casos de la tabla de validación dentro de su tolerancia, cada uno con su test.
- [x] Demostración manual (capturas) de la página «Parámetros de agua» del talud y de la junta, de la tabla de
  la superficie freática y de la barra de estado sin superficie, en los dos idiomas y los dos temas: OK de la
  propietaria (2026-12-11).
- [x] Lista UX marcada.

## Decisiones de la reevaluación (2026-12-11)

Clarificación contra el código de las specs 001–006, la `v0.1.2` de OGR-CoreBlock y la bibliografía. Las
decisiones 1–3 las tomó la propietaria; el resto son lecturas de la documentación y de los resultados de la
referencia, con la evidencia, que esta spec fija. Prototipos en el borrador de la sesión (no versionados).

1. **Las vistas, a la spec 010 (antes RF-12, RF-14 en lo que dibuja, RF-17, RF-18–RF-20; decisión de la
   propietaria).** El programa todavía no tiene vistas 2D ni 3D (spec 010, en borrador). Dibujar la
   superficie con clics en la sección 2D, su prolongación discontinua, la pestaña «Todos los análisis» y los
   contornos con sus opciones y su leyenda van a la 010, que ya dibuja el agua (su RF-6) y su leyenda (RF-18).
   Aquí quedan el modelo, la tabla de coordenadas (la propia referencia la abre con la tecla «t» al añadir) y
   la presión en cualquier punto (RF-24), que los contornos usarán.
2. **El agua del vuelco, el modelo documentado (RF-15; decisión de la propietaria).** La teoría de vuelco
   del programa de referencia pone el agua junta a junta (un porcentaje de llenado o la superficie freática,
   «el cálculo de cada bloque es idéntico») y, con la superficie por encima del talud, «el nivel máximo dentro
   de las juntas». Con el nivel de cada junta limitado a lo alto del contacto y la base lineal entre sus
   esquinas se reproduce el problema de vuelco 11 (juntas llenas: 0,97230 frente a 0,972; con la superficie
   dibujada del modelo instalado, 0,97300) y el 0,79 del manual del programa de vuelco con agua real
   (0,7875). **Anomalía (regla 6):** los FS del vuelco del tutorial 3 (0,358 por cota y 0,217 con agua
   encharcada) no se reproducen con ninguna de unas cuarenta variantes coherentes con esa documentación (este
   modelo da 0,697 y, con el agua encharcada de la decisión 3, 0,705); el resto del tutorial 3 (cuña y plana)
   sale a 15 cifras. Se apunta y no se usa como validación. Además, el modelo instalado del problema 11 tiene
   γw = 1 kN/m³ (el 1 t/m³ del fichero del programa de vuelco tomado en kN): se valida con ese dato y con el
   real.
3. **El agua encharcada en el vuelco (RF-16; decisión de la propietaria).** La referencia solo dice que no
   modela taludes sumergidos cuando la superficie freática está por encima del talud, y en su tutorial el
   agua encharcada baja el FS del vuelco sin que se pueda explicar. Se aplica la física: el agua empuja sobre
   las caras libres de los bloques bajo su cota, y una junta cuyo alto queda bajo el agua se llena hasta ella.
   A diferencia de la cuña y la plana (RF-7), las juntas del vuelco se abren a la superficie escalonada.
4. **Cotas y sección (RF-1, RF-10, RF-17; antes duda 1).** La ayuda: «Ponded Water Elevation defines the
   ponded water level as the height of the water surface according to the origin point», igual para la cota
   del agua subterránea. La superficie freática es una polilínea de la sección 2D, una sola para las tres
   roturas: en el tutorial 3 sus puntos (−10, −5) y (15, −5) dan los mismos FS que la cota −5, y en el modelo
   del problema 11 el primero es el pie (−60,99; −92,5), con la cresta en el origen: x crece hacia el macizo y
   z se mide desde el origen. En la cuña (3D) la superficie se extruye a lo largo de la cresta (cilíndrica).
5. **El agua de la grieta por cota (RF-9; antes duda 2).** La ley hidrostática completa, como en las juntas: la
   ayuda aplica el mismo método a juntas y grieta. Las distribuciones de Hoek y Bray (máxima en la base de la
   grieta y nula en el pie) se forman con una superficie freática del pie al nivel del agua en la grieta (Priest
   1993, Hoek 2007: validados) o con la presión media (Sharma, Froldi, Lakhwar: validados).
6. **El agua encharcada sobre la cara superior (RF-6; antes duda 3).** Sí: «Hydrostatic forces are applied to
   all block surfaces below the user-defined elevation» y el tutorial 3: «can extend above the extents of the
   Upper Slope to fully submerge the blocks».
7. **Presión por junta en la propiedad (RF-4, RF-11; antes duda 4).** Como la referencia (diálogo de
   propiedades de junta, captura 056; la presión de la grieta en el agua del talud, captura 046): un valor por
   propiedad y otro para la grieta.
8. **El agua es fuerza activa (RF-14).** Con el agua (de las juntas y la encharcada) sumada a las fuerzas
   activas, las tres cuñas y el bloque plano del tutorial 3 salen a 15 cifras en el FS, las fuerzas normales,
   motora y resistente y la presión necesaria; la fuerza motora incluye el agua.
9. **Integral exacta por tramos (RF-10).** La presión de una superficie quebrada no es lineal en un polígono
   que cruza un vértice de la superficie: con solo los vértices del polígono el plano de Hoek sin grieta daba
   1,419 en vez de 0,8184254. Cada cara se corta por los planos verticales de los puntos de la superficie y
   cada trozo se integra exacto (OGR-CoreBlock 007, presión en los vértices); una cara que cae justo en un
   corte se cuenta una vez.
10. **Factor parcial del agua (RF-14).** OGR-CoreBlock 009 da el factor de la presión de agua de cada norma
    (`design_water`, 1 en las predefinidas): multiplica la fuerza de agua total, la de las juntas y la
    encharcada (una sola fuente, EN 1997-1 2.4.2(9)P, como el peso). Se prueba con una norma del usuario.
11. **Peso específico por defecto (RF-2).** La ayuda: «determined by the Units of Measurement… (9.81 kN/m3
    for metric units, 62.4 lbs/ft3 for Imperial Units). However, you may change this value». OGR-CoreBlock 012
    lo da por sistema; un proyecto nuevo lo toma de su sistema y un valor dado no cambia con el sistema.
12. **Validación cambiada.** El borrador daba «FS 1,497 y 0,849» como de presión media: el 1,497 (problema 6)
    lleva además una carga de 180 kN, que el test suma a las fuerzas activas como la spec 006 sumó la del pie
    de Goodman y Bray. Los casos de rotura plana de la spec 005 se validan con la superficie freática o la
    presión media, que forman las distribuciones del programa antiguo de rotura plana; el de Kliche lleva una
    fuerza externa y sismo y pasa a la 008. La duda de Sau Mau Ping de la spec 005 queda resuelta: el FS
    1,0654738 es el de c = 0,1 MPa y zw = 0,9 z = 12,6083 m (el manual imprime c = 0,01 y zw = 16,6082, y las
    fuerzas U y V de zw = 0,8 z, como ya anotó OGR-CoreBlock 007); sale 1,0654728 con sus datos redondeados.
    En Sharma, el porcentaje de llenado de la tabla del manual (redondeado a la unidad), no los 14 m exactos.
    El caso de agua encharcada del programa antiguo de cuñas (con su superficie «permeable») ya lo validó
    OGR-CoreBlock 007; aquí, el agua encharcada se valida con el tutorial 3.
13. **Fichero, versión 7 (RF-5).** Una sección `water` nueva y el agua de cada propiedad de junta
    (`water: {apply, pressure}`); un fichero anterior abre seco.
14. **Rendimiento.** El borrador pedía contornos en < 200 ms: los contornos son de la 010.

## Recibido de la spec 003 (2026-12-08)

Al reevaluar la 003 (su decisión 4) pasó aquí: la casilla «Apply groundwater» / «Aplicar agua
subterránea» de cada propiedad de junta (marcada por defecto) y, con presión definida por junta, su
presión. Va como una página de la propiedad en el editor común de OGR-CoreBlock 016a (`add_page`) y en
la sección `joints` de la 003 (nueva versión del formato). Queda integrado en RF-4, RF-5 y RF-23.

## Recibido de la spec 005 (2026-12-08)

Al reevaluar la 005 (su decisión 6) los casos de rotura plana con agua pasaron aquí; la geometría en seco
de cada uno ya está validada allí. Quedan integrados en la tabla de validación (decisión 12), salvo Kliche
(fuerza externa y sismo: spec 008). La duda de Sau Mau Ping queda resuelta (decisión 12). El bloque plano
del tutorial 3 sale a 15 cifras.

## Recibido de la spec 006 (2026-12-09)

Al reevaluar la 006 (su decisión 8) los casos de vuelco con agua pasaron aquí. El agua entra por su entrada de
fuerzas externas por bloque (RF-15). El problema de vuelco 11 queda integrado; los FS del tutorial 3 no se
reproducen (decisión 2, anomalía). El manual de teoría («un bloque sumergido lleva la presión en toda la
longitud de sus juntas y no se le suma agua encharcada»): con la superficie por encima del talud, cada junta
llena hasta lo alto del contacto y sin agua encharcada (RF-15); con agua encharcada dada, RF-16.
