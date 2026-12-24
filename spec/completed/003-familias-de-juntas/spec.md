# Spec 003 — Familias de juntas

> Estado: **hecha** (validada el 2026-12-08, con la `v0.1.1` de OGR-CoreBlock fijada; informe en
> `tasks.md`, T14). La propietaria dio por buena la demostración con las capturas de los diálogos y del
> panel (inglés y español, tema claro y oscuro) y aprobó las recomendaciones del informe el mismo día. Aprobada y reevaluada el
> 2026-12-08 contra el código de las specs 001 y 002, la `v0.1.1` de OGR-CoreBlock y la bibliografía. La
> propietaria pidió ese día reevaluarla, redactar el plan y las tareas e implementarla hasta completarla;
> las respuestas de la clarificación están en «Decisiones de la reevaluación». **Cambiada por R01-25 (2026-12-16)**: el proyecto nuevo trae
> dos propiedades de junta, «Joint property 1» y «2», como el programa de referencia; la familia y la base del vuelco
> usan la primera, así que nada cambia hasta elegir la segunda. Los ficheros convertidos siguen con una. **Cambiada por
> R01-19 (2026-12-16)**: la orden del menú se llama «Import Joints…» / «Importar juntas…» (antes «Import…» /
> «Importar…»), para que el buscador de órdenes la encuentre por «importar juntas»; RF-23. Desde el 2026-12-21 (R01-19,
> RF-5, con `search_words` de OGR-GUI `v0.2.4`) también la encuentran «CSV», «stereonet» y «red estereográfica», sin
> enseñarlas. **Cambiada al fijar la `v0.1.14` de
> OGR-CoreBlock (2026-12-17)**: la tabla común numera sus filas con el número de la junta en el proyecto
> (`set_first_number`, de la `v0.1.11`), y el rótulo «Juntas 5–8» se quita (RF-7, decisión 10). La paleta de las familias
> nuevas es la del núcleo (`ogr_coreblock.colours`) y la caja de valores devuelve el dato tal cual sin comparación propia.
> **Cambiada por R01-31 (2026-12-18)**: en un análisis probabilístico, el espaciado del vuelco de cada familia toma una
> distribución, con su botón junto al espaciado (`toppling.spacing_distribution`, formato 21); la familia basal no.
> **Cambiada por R02-19 (2026-12-23)**: la estadística de cada propiedad dice qué es aleatorio, los parámetros de su
> modelo o su resistencia a corte, con su distribución y su coeficiente de variación (formato 27).
> **Cambiada por R02-21 (2026-12-23)**: el número de la junta en el proyecto se queda (RF-7, decisión 10), pero con
> varias familias los resultados enseñan la familia y el número en ella («Set 4: Joint 44»; spec 010); el panel (RF-24)
> da también ese número, escribe «(not in the analysis)» en cursiva tras el nombre de las familias excluidas y las
> esconde con «Ver > Familias fuera del análisis»; el botón de asignar la propiedad va sin dos puntos.
> **Cambiada por R02-23 (2026-12-24)**: la página del agua de la propiedad dice a la vista por qué su presión está en gris y
> dónde se activa; al cambiar de modelo una propiedad con ondulación, el diálogo dice que se conserva y se suma.
> **Cambiada por R02-18 (2026-12-24)**: con OGR-CoreBlock `v0.1.28`, RF-18 lee también los proyectos de la versión 7 y el
> archivo de resultados de la versión 9 del programa estereográfico; el filtro del diálogo lo dice, y un archivo dañado o
> sin versión da su propio error. Las versiones 5 y 6 y el proyecto de la 9 no se leen.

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
| C-002 Orientaciones y planos | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| C-005 Resistencia de juntas | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| C-016a Editores comunes (parte a: orientaciones y propiedades de junta) | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (su parte a: orientaciones y propiedades de junta) (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio la incluye (la `v0.1.1` ya la trae: ver abajo) |
| S-001 Ventana, proyecto y esqueleto | este repositorio | **dura** | `001-ventana-proyecto-y-esqueleto` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-002 Geometría del talud | este repositorio | **dura** | `002-geometria-del-talud` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-011 Importación de juntas | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta que fija este repositorio la incluye |

La necesitan (dependencia dura): S-004, S-005, S-006.

Comprobación del 2026-12-08 (paso 0 de la clarificación, del plan y de las tareas), con la `v0.1.1` de
OGR-CoreBlock fijada en `pyproject.toml` e instalada desde su etiqueta:

- C-002 y C-005: **hechas** (roadmap de OGR-CoreBlock «Hecho», versión 0.1.0; la `v0.1.1` es
  posterior).
- C-016a: **hecha**. El roadmap de OGR-CoreBlock la marca «Hecho» (2026-12-08) con versión 0.2.0, pero
  se publicó en la `v0.1.1` (su `CHANGELOG.md`: «Spec 016 … `ogr_coreblock.ui.editors`») y la
  propietaria cerró la spec 016 con su demostración (commit `f69fee6`). Es la misma discrepancia de la
  columna «Versión» que anotó la spec 002 (su decisión 12): el código está en la etiqueta fijada, así
  que cuenta como hecha.
- S-001 y S-002: **hechas** (`spec/completed/`, roadmap «Hecho»). S-002 no estaba en la tabla del
  borrador aunque el texto ya decía «Depende de: spec 001 y 002»: los límites laterales se miden desde
  la dirección de la cara del talud. El mapa de `../../00_ROADMAP.md` tampoco la lista para S-003: se
  avisa a la propietaria (regla 10).
- C-011, blanda: **disponible** en la `v0.1.1` (publicada ya en la `v0.1.0`, `CHANGELOG.md`, «Spec
  011»): se usa desde el principio; no hay nada que conectar después.

Última reevaluación: 2026-12-08 (`/sdd-clarify`, decisiones abajo).

## Contexto y objetivo

Las juntas se dan una sola vez y cada rotura toma de ellas lo que necesita: la cuña, pares de
orientaciones; la plana y el vuelco, cada orientación por separado dentro de sus límites laterales.
Las juntas se agrupan en **familias**, cada una con varias orientaciones discretas y sus ajustes para
la plana y el vuelco; cada orientación lleva una **propiedad de junta** (su resistencia). El programa
analiza todas las combinaciones que pueden formar bloque (un «análisis de combinaciones» dentro del
determinista y de cada muestra del probabilístico). Esta spec define las familias, las orientaciones,
las propiedades de junta, la importación de juntas y qué combinaciones prueba cada rotura.

Esta spec **no forma ningún bloque** (como la 002): si un par forma cuña, si un plano aflora o si un
bloque vuelca lo deciden las specs 004–006 con sus combinaciones. Aquí se fija qué combinaciones se
prueban y por qué se descartan las que no pasan el filtro de las familias (límites laterales, juntas
paralelas); las specs 004–006 añaden sus motivos a la misma lista.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 050–056 y
170–176; `03_dialogos_de_entrada.md`, «Define Joint Orientation» y «Define Joint Properties»), su
ayuda descargada (temas «Joint Orientations Overview», «Planar Analysis Settings», «Toppling Analysis
Settings», «Basal Joint Set», importación de juntas, «Joint Properties»), la ayuda del análisis de
combinaciones del programa de cuñas de referencia, y los tutoriales 2 y 8 con sus ficheros de proyecto
instalados. Los límites laterales de 20° a 30° son empíricos (Goodman 1980; Hudson y Harrison 1997).

Depende de: specs 001 y 002; OGR-CoreBlock 002 (orientaciones), 005 (resistencia de juntas: modelos
y ondulación), 011 (importación de juntas) y 016a (editores comunes de juntas).

## Usuarios / actores

- Geotécnico con orientaciones medidas en campo o con los planos medios de sus familias.
- Las specs 004, 005 y 006, que reciben las combinaciones.

## Historias de usuario

- H1: Como geotécnico quiero dar varias familias, cada una con varias orientaciones, y que el programa pruebe todas las combinaciones que pueden formar bloque.
- H2: Como geotécnico quiero asignar a cada orientación una propiedad de junta distinta.
- H3: Como geotécnico quiero excluir una familia del análisis sin borrarla, para comparar.
- H4: Como geotécnico quiero importar las orientaciones o los planos medios de un fichero de un programa de redes estereográficas o de una tabla CSV.
- H5: Como geotécnico quiero saber cuántas combinaciones prueba cada rotura y por qué una orientación o un par no se prueba.
- H6: Como geotécnico quiero retocar una orientación con las flechas sin abrir ningún diálogo y ver el efecto enseguida.

## Requisitos funcionales (EARS)

Familias y orientaciones:

- **RF-1** (ubicuo): EL SISTEMA tendrá una lista de familias de juntas, cada una con nombre, color, la casilla «Include joint set in analysis» / «Incluir la familia en el análisis» y una tabla de orientaciones con buzamiento, dirección de buzamiento y propiedad de junta.
- **RF-2** (ubicuo): EL SISTEMA dará a cada familia los ajustes de plana —límites laterales de deslizamiento (por defecto 20°)— y de vuelco —espaciado (por defecto 2,4 m), límites laterales de vuelco (por defecto 30°) y propiedad de la base (por defecto la primera propiedad)—. Los límites laterales van de 0° a 90° y el espaciado es mayor que 0.
- **RF-3** (evento): CUANDO el usuario añada una familia, EL SISTEMA la creará con el nombre «Joint set N» / «Familia N» que no use otra, una orientación 40/180 con la primera propiedad, los ajustes por defecto y un color de la paleta de bloques de OGR-CoreBlock que no use otra familia.
- **RF-4** (ubicuo): EL SISTEMA ofrecerá en la tabla de orientaciones copiar, pegar (también desde una hoja de cálculo), añadir una fila, añadir varias filas, borrar las seleccionadas y asignar una propiedad a todas las seleccionadas (la tabla común de OGR-CoreBlock 016a).
- **RF-5** (no deseado): SI el usuario intenta excluir o borrar la última familia incluida, ENTONCES EL SISTEMA no lo hará y dirá que al menos una familia debe estar en el análisis.
- **RF-5b** (no deseado): SI una familia incluida se queda sin orientaciones, ENTONCES EL SISTEMA no aplicará el cambio y dirá cuál es.
- **RF-7** (ubicuo): EL SISTEMA numerará las orientaciones de forma única en el proyecto («Joint 1» / «Junta 1», «Junta 2»…), en el orden de las familias y de sus filas, contando también las de las familias excluidas (excluir una familia no renumera las demás), y usará ese número en la lista de combinaciones, en el panel de juntas y en la API; la tabla del diálogo numera sus filas con esos números (en la familia 2, la primera fila es la junta 5). Las vistas, la estereográfica y el informe lo usarán con sus specs (010, 016).

Propiedades de junta:

- **RF-8** (ubicuo): EL SISTEMA tendrá una lista de propiedades de junta con nombre y color, con añadir, borrar, copiar los valores a otra, mostrar solo las usadas y reordenar (el editor común de OGR-CoreBlock 016a).
- **RF-9** (ubicuo): EL SISTEMA definirá la resistencia de cada propiedad con los modelos de OGR-CoreBlock 005 y sus valores por defecto: Mohr-Coulomb (c = 0 kPa, φ = 35°, resistencia a tracción 0 kPa), Barton-Bandis (JRC 10, JCS 30 000 kPa, φr 30°) y curva potencial (a 0,7, b 1, c 3 kPa, d 0 kPa), con ángulo de ondulación (por defecto 0°), la fórmula del modelo visible junto al selector y la curva τ–σn. Guarda los parámetros de los tres modelos, de modo que cambiar de modelo y volver conserva los datos.
- **RF-11** (no deseado): SI el usuario quiere borrar una propiedad que usa alguna orientación o la base de vuelco de alguna familia, ENTONCES EL SISTEMA dirá cuáles la usan y ofrecerá «Replace and delete…» / «Sustituir y borrar…», que pide la propiedad que la sustituye en todas ellas antes de borrarla; la API rechaza borrarla sin sustituta y nombra quién la usa.

Combinaciones de cada rotura:

- **RF-12** (estado): MIENTRAS haya una sola familia incluida, EL SISTEMA probará como cuña cada par de orientaciones distintas de esa familia (n·(n−1)/2 pares).
- **RF-13** (estado): MIENTRAS haya varias familias incluidas, EL SISTEMA probará como cuña cada par de orientaciones de familias distintas, y no los pares de una misma familia.
- **RF-15** (ubicuo): EL SISTEMA probará como bloque plano cada orientación de una familia incluida cuya dirección de buzamiento diste de la dirección de la cara del talud (su dirección de buzamiento, o la opuesta si está en voladizo) no más que los límites laterales de deslizamiento de su familia (límite cerrado).
- **RF-16** (ubicuo): EL SISTEMA probará como junta de vuelco cada orientación de una familia incluida cuya dirección de buzamiento diste de la opuesta a la dirección de la cara del talud no más que los límites laterales de vuelco de su familia (límite cerrado), con el espaciado y la propiedad de base de su familia.
- **RF-17** (ubicuo): EL SISTEMA dirá, para cada rotura, cuántas combinaciones prueba y, de cada orientación o par que no prueba, el motivo: «fuera de los límites laterales» (plana y vuelco) o «juntas paralelas» (cuña). Lo dice el diálogo de orientaciones mientras se edita y la API. Las specs 004–006 añaden a la misma lista sus motivos (no aflora en la cara, no es removible según la teoría de bloques de Goodman y Shi 1985, recortado por la grieta…) y cuántas formaron bloque.

Importación:

- **RF-18** (evento): CUANDO el usuario importe un fichero de orientaciones con OGR-CoreBlock 011 (proyecto de la versión 7 u 8 del programa de redes estereográficas, en archivo o su texto de datos solo, archivo de resultados de su versión 9, o tabla CSV), EL SISTEMA permitirá elegir qué planos importar (todos los polos, los planos medios de las familias del fichero o los planos de usuario), conservar las familias del fichero como familias o volcarlo todo en una familia elegida, reemplazar las familias existentes o añadir a ellas, importar los polos sin familia en una familia aparte, la propiedad de junta de lo importado (por defecto la primera) y, con planos medios, la ponderación de Terzaghi (1965). Antes de aceptar dice cuántas orientaciones y familias entrarán y qué se queda fuera (filas que no se leen, avisos, orientaciones repetidas dentro de una familia, lo que el fichero trae y no se importa).
- **RF-18b** (ubicuo): EL SISTEMA no importará dos veces la misma orientación dentro de una familia: la repetida se descarta y se cuenta.
- **RF-20** (ubicuo): EL SISTEMA guardará cada cambio de los diálogos de juntas, de la importación y del panel como una sola entrada de deshacer, con nombre («Joint orientations» / «Orientaciones de juntas», «Joint properties» / «Propiedades de junta», «Import joints» / «Importar juntas», «Joint orientation» / «Orientación de junta»).

Proyecto, API y ventana:

- **RF-21** (ubicuo): EL SISTEMA guardará las familias y las propiedades de junta en el fichero del proyecto (formato 3); un fichero de los formatos 1 y 2 abre con las juntas por defecto y lo dice. La huella del modelo deja fuera los nombres y colores, las orientaciones de las familias excluidas (solo cuenta cuántas tienen, por la numeración) y las propiedades que no usa ninguna familia incluida.
- **RF-22** (ubicuo): EL SISTEMA ofrecerá en la API leer las juntas con su numeración y sus combinaciones, cambiar las orientaciones, cambiar las propiedades (con sustitutas) e importar un fichero, con las mismas comprobaciones que la ventana y un paso con nombre cada una.
- **RF-23** (ubicuo): EL SISTEMA tendrá el menú «Joints» / «Juntas», entre «Talud» y «Ventana», con «Orientations…» / «Orientaciones…», «Properties…» / «Propiedades…» e «Import Joints…» / «Importar juntas…» (R01-19; antes «Import…» / «Importar…»), en el buscador de órdenes; los diálogos son modales a su ventana (como los de la 002) y la ocupan mientras están abiertos.
- **RF-24** (ubicuo): EL SISTEMA tendrá un panel lateral «Joints» / «Juntas» con cada orientación (número, color y nombre de su familia, buzamiento y dirección de buzamiento en cajas con flechas de paso de 1°), que se muestra u oculta desde «Ver > Panel de juntas»; un cambio en el panel se aplica como un paso de deshacer y recalcula (B3). Las orientaciones de las familias excluidas salen en gris, con el motivo.

## Lo que se comprueba en otras specs

Lo que solo se comprueba con un bloque formado pasa a la spec que lo forma (como en la 002).

| Qué | Dónde | Caso |
|---|---|---|
| Qué par forma cuña y su FS | 004 | Proyecto por defecto: cuña con las juntas 1 y 2 (FS 0,989); tutorial 8 con la familia 2 añadida: 6 cuñas, FS mínimo 0,7 (comprueba también RF-13: con todos los pares serían más); tutorial 3: tres cuñas, una por par (1-4, 1-3, 3-4) |
| Qué orientación da bloque plano y su FS | 005 | Proyecto por defecto: junta 3, FS 1,213; tutorial 8 con la familia 2: 2 bloques, FS 0,7 |
| Qué orientación vuelca y su FS | 006 | Proyecto por defecto: junta 4, FS 0,85; tutorial 8 con la familia 2: 2 bloques, FS 0,748 |
| FS con familias importadas y excluidas | 004–006 | Tutorial 8 importado: 0,342 / 0,342 / 0,814; con las familias 1, 3, 5, 7 y la de sin familia excluidas: 0,357 / 0,342 / 0,880; tutorial 2: 0,408 / 0,421 / 0,838 |
| La familia «Junta basal» y las cuñas con tercer plano (RF-6 y RF-14 del borrador) | 004 | Decisión 3 |
| La casilla «Aplicar agua subterránea» de cada propiedad (RF-10 del borrador) | 007 | Decisión 4 |
| Las columnas de estadística de orientación y la K de Fisher importada (RF-19 del borrador) | 012 | Decisión 5 |
| Las combinaciones en segundo plano con progreso (100 orientaciones, 4950 pares) | 004 | Formar cuñas es lo que tarda; generar los pares no (ver «Rendimiento») |

## Requisitos no funcionales

- Validación numérica (regla 1), contra los criterios publicados y los tutoriales del programa de
  referencia, con sus ficheros instalados en `../Referencias/Ejemplos/`:
  - (a) Proyecto por defecto (una familia de 4 orientaciones, cara 65/185): 6 pares para la cuña; plana
    solo la junta 3 (30/185: 0° de la cara; 45/125 a 60°, 70/225 a 40°, 60/5 a 180°); vuelco solo la
    junta 4 (60/5: 0° de 5°). Criterio de Goodman (1980) y Hudson y Harrison (1997), contado a mano.
  - (b) Tutorial 8, familia 2 añadida (45/175, 55/10, 65/220, 40/130, espaciado 1,5 m): 16 pares (4 × 4,
    solo entre familias); plana: juntas 3 y 5 (2, como los «2 bloques planos» del tutorial); vuelco:
    juntas 4 y 6 (2, como los «2 bloques de vuelco»).
  - (c) Tutorial 8, importado conservando las familias, con los polos sin familia y reemplazando: 8
    familias de 22, 16, 1, 45, 56, 14, 81 y 48 orientaciones (283), las mismas y en el mismo orden que
    guarda el proyecto terminado del tutorial (primera orientación de cada una: 39/136, 69/258, 65/53,
    67/183, 68/80, 64/40, 77/322, 68/288); el fichero tiene 303 polos y 20 repetidos dentro de su
    familia. Con solo las familias 2, 4 y 6 incluidas: 16·45 + 16·14 + 45·14 = 1574 pares.
  - (d) Tutorial 2, importado en una familia: 111 orientaciones (114 polos, 3 repetidos), las del
    proyecto terminado del tutorial (primeras: 20/258, 39/8, 12/145).
  - (e) Límites: con 20°, una dirección a 20,0° de la cara entra y a 20,001° no; 355° y 5° distan 10°;
    una cara 70/5 en voladizo mide la plana desde 185°.
  Tolerancia: los recuentos exactos; las orientaciones a 1e-9°. Los ficheros de muestra son de terceros
  y no se versionan: los tests los buscan en `../Referencias/` y se omiten con su motivo si no están
  (como hace OGR-CoreBlock con los suyos).
- Rendimiento: 20 orientaciones en una familia (190 pares) se aplican, recalculan y redibujan en
  < 400 ms (B2); generar los 4950 pares de 100 orientaciones tarda < 50 ms.
- Idiomas: EN/ES; los modelos de resistencia con su nombre en los dos idiomas (los de OGR-CoreBlock).

## UX

Reglas: B3 (orientaciones editables con flechas de paso en el panel lateral, RF-24), B4 (el color de la
familia se repite en la lista de familias, el panel y, con sus specs, en la vista 3D, la estereográfica
y el informe), B6, B8 (desplegables de la rejilla que se abren con un clic; Escape no cierra el diálogo
entero), B9.

Lista por pieza (Block):
- [x] La acción está en un menú y en el buscador de órdenes.
- [x] Lo deshabilitado dice por qué.
- [x] Los colores de bloques, familias y estados coinciden con el resto de vistas y se distinguen también sin color.
- [x] Cada número lleva su unidad o criterio.
- [x] Cambiar un dato recalcula y redibuja (o muestra progreso y Cancelar).
- [x] Las entradas numéricas seleccionan al entrar y validan en línea.
- [x] Escape cierra solo el editor activo; todo se deshace.
- [x] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [x] Ningún nombre del programa de referencia (regla 9).

Lista de OGR-GUI que aplica: Diálogo, Acción y entrada de menú, Texto, Panel acoplable.

## Casos límite

- Dos orientaciones idénticas o paralelas en un par: no se prueban como cuña; se dice «juntas paralelas».
- Orientación con buzamiento 0° o 90°: válida; si aflora o no lo decide la 005.
- Orientación justo en el límite lateral (20,0°): se incluye (límite cerrado; decisión 2).
- Familia vacía: no se permite dejar una familia incluida sin orientaciones (RF-5b); una excluida sí puede quedar vacía.
- Pegar desde una hoja de cálculo con comas decimales o columnas de más: la tabla común lo resuelve y dice lo descartado (OGR-CoreBlock 016a).
- 100 orientaciones en una familia (4950 pares): los pares se generan al momento; el cálculo de las cuñas va en segundo plano con su spec (004).
- Fichero de juntas que no se lee: se dice por qué (motivo de OGR-CoreBlock 011) y no cambia nada.
- Importar planos medios de un fichero sin familias: no hay nada que importar; se dice y Aceptar queda en gris.
- Talud sin dirección (cara horizontal o caras que no forman talud, spec 002): la plana y el vuelco no prueban nada y lo dicen con el problema del talud.

## Fuera de alcance

- El análisis estadístico de familias (agrupar polos, conteos): es del programa de redes estereográficas; aquí se importan resultados.
- Persistencia y espaciado para formar cuñas de tamaño real (spec 013) y escalado (spec 015).
- Cómo se forma y se calcula el bloque de cada rotura (specs 004–006).
- Dar orientaciones por rumbo y buzamiento en la tabla (decisión 6); al importar sí se leen (OGR-CoreBlock 011).
- El fichero de resultados que exportan las versiones nuevas del programa de redes estereográficas (fuera de OGR-CoreBlock 011).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Los recuentos (a)–(e) de «Validación numérica» exactos.
- [x] Demostración manual de familias, propiedades, panel e importación en los dos idiomas y los dos temas (capturas, 2026-12-08).
- [x] Lista UX marcada (capturas del 2026-12-08, informe en `tasks.md`).

## Decisiones de la reevaluación

[DECIDIDO 2026-12-08: la propietaria pidió reevaluar la spec contra el código y la bibliografía y
seguir con el plan, las tareas y la implementación. Las cinco dudas abiertas del borrador se
contestan con la bibliografía, sin opción nueva que elegir; el resto son ajustes al código y a las
reglas. Se le resumen al terminar.]

**Dudas abiertas del borrador**

1. **Pares de una misma familia con varias familias (RF-13).** La ayuda de la referencia dice «una
   junta de cada familia con una de las otras» (tema «Joint Orientations Overview» y tutorial 8), y la
   del análisis de combinaciones del programa de cuñas de referencia, del que viene, lo dice sin duda:
   «con dos familias, todas las combinaciones de dos juntas, una de cada familia». Se prueban solo los
   pares de familias distintas. El tutorial 8 (6 cuñas con la familia 2 añadida) lo vuelve a comprobar
   en la 004, que es la que forma las cuñas.
2. **Qué se compara con los límites laterales (RF-15, RF-16).** La ayuda: «polos o vectores de
   buzamiento dentro de los límites laterales», «respecto a la dirección de buzamiento del talud». En la
   plana se compara la dirección de buzamiento de la junta con la de la cara; en el vuelco, la de la
   junta con la opuesta (es lo mismo que comparar su polo con la dirección de la cara). La dirección de
   la cara es la de la normal exterior en planta (spec 002): su dirección de buzamiento, o la opuesta en
   voladizo. El límite es cerrado, como ya decían los casos límite y la spec 005.
3. **Junta basal (RF-6 y RF-14 del borrador).** La forma de cuña «junta basal» es un ajuste de la spec
   004 (su RF-1) que aún no existe; aquí la familia no haría nada (regla 7). Pasan a la 004, con el valor
   por defecto que guardan todos los proyectos de tutorial instalados: una orientación 40/180 con la
   primera propiedad, espaciado 2,4 m y límites 20° / 30°; la familia no se borra, ni se excluye, ni se
   renombra.
4. **«Aplicar agua subterránea» (RF-10 del borrador).** La casilla solo la usa el agua (spec 007, su
   RF-9); aquí no movería ningún número (regla 7). Pasa a la 007, como una página de la propiedad de
   junta (el editor común admite páginas del programa).
5. **Estadística de orientación (RF-19 del borrador).** Solo se ve en el análisis probabilístico, que
   trae la 012 (con C-010 y C-016c). Pasa a la 012, con la importación de la K de Fisher de los planos
   medios.
6. **Rumbo y buzamiento en la tabla.** La tabla común de OGR-CoreBlock 016a solo admite buzamiento y
   dirección de buzamiento; el convenio de rumbo (regla de la mano derecha) lo tiene C-002 y la
   importación lo lee (C-011). No se añade a la tabla en esta spec.
7. **Formatos de importación.** Los de OGR-CoreBlock 011: el proyecto de las versiones 7 y 8 del programa de
   redes estereográficas (el archivo o su texto de datos), el archivo de resultados de la 9 (R02-18) y CSV en inglés o español. El diálogo de abrir
   no nombra extensiones del programa de referencia (regla 9; spec 001, decisión 37): ofrece «Tablas CSV»
   y «Todos los ficheros», y OGR-CoreBlock reconoce el fichero por su contenido.

**Ajustes al código y a la bibliografía**

8. **Repetidas al importar (RF-18b).** Los proyectos terminados de los tutoriales 2 y 8 tienen 111 y
   283 orientaciones de los 114 y 303 polos de sus ficheros: la referencia descarta las repetidas dentro
   de cada familia. Se hace igual, por familia (también frente a lo que ya tiene la familia de destino
   al añadir), y se dice. `JointImport.without_duplicates` de OGR-CoreBlock 011 las quita en todo el
   fichero; en los tutoriales da lo mismo, pero RF-18b habla de una familia (plan).
9. **Nombres por defecto.** La spec 001 fija «Joint Set 1» y «Joint Property 1». El editor común de
   OGR-CoreBlock llama a las nuevas «Joint property N» / «Propiedad de junta N». Se usa ese estilo: el
   proyecto nuevo de la ventana nombra su familia y su propiedad en el idioma de la ventana («Familia 1»,
   «Propiedad de junta 1»); la API sin idioma, en inglés («Joint set 1», «Joint property 1»).
10. **Numeración (RF-7).** La referencia numera por familia (su fichero reinicia el número en cada una);
    la propietaria pidió número único en el proyecto, que es lo que hace falta para nombrar un par de dos
    familias. La tabla común numera sus filas desde 1: mientras OGR-CoreBlock no permita empezar en otro
    número (se le pide, `../../Promps/`), el diálogo dice al lado qué números lleva la familia.
    **Cambio del 2026-12-17:** la `v0.1.11` de OGR-CoreBlock trae `JointOrientationTable.set_first_number`; la
    tabla numera desde la primera junta de la familia y el rótulo se quita. La familia basal (spec 004) sigue con
    su rótulo «Juntas basales B1–B3»: su número lleva la B, que la cabecera de la tabla no admite.
11. **Panel lateral (RF-24).** La guía de Block (B3) pide las orientaciones editables en un panel
    lateral fijo, con flechas de paso, sin abrir diálogos, y la spec 001 (decisión 39) lo dejó a esta.
    Se añade como RF.
12. **Menú, API y formato (RF-21–RF-23).** Como en la 002: menú «Juntas» (la spec 001 ya lo reserva en
    RF-31), operaciones de la API para la ventana y el MCP, formato 3 con la sección `joints` y su
    conversión.
13. **Borrar una propiedad usada (RF-11).** El editor común no deja borrar una propiedad en uso y pide
    asignar otra antes. Se mantiene y se le añade, al lado, «Sustituir y borrar…», que hace las dos cosas
    en un paso; el motivo del gris nombra quién la usa.
14. **Combinaciones sin bloque.** RF-17 decía «cuántas formaron bloque» y motivos que solo sabe la
    rotura (no aflora, no removible, grieta). Aquí, lo que se prueba y lo que descarta la familia; la
    004–006 completan la lista. La validación con FS del borrador pasa a esas specs (tabla «Lo que se
    comprueba en otras specs»).
