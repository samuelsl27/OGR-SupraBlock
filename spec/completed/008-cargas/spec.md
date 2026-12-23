# Spec 008 — Cargas

> Estado: **completada** (2026-12-11); la propietaria dio por buena la demostración (capturas) el 2026-12-11.
> Reevaluada a petición de la propietaria («evalúa el código existente y adapta la spec en
> función del estado actual del código, así como de la bibliografía… redacta el plan, las tareas y empieza con las
> tareas hasta completar la spec»). Las decisiones 1 y 2 son suyas; el resto son lecturas de la documentación y de
> los resultados de la referencia, con su evidencia, al final. **Cambiada por R01-25 (2026-12-16)**: la presión de cada cara y cada carga
> puntual pueden ser «normales a la cara» (hacia la roca, como los bulones), que es como nacen en un proyecto nuevo y en
> una fila nueva, y el diálogo enseña en gris la dirección que toman (RF-4, RF-11; formato 20: lo guardado antes abre con
> su dirección e inmersión); el diálogo del sismo enseña solo los campos de la forma elegida, sin cambiar de tamaño
> (RF-7); y la carga que la norma de diseño anula (coeficiente parcial 0) se avisa junto a los resultados y en su
> diálogo (RF-15).
> **Cambiada por R02-13 (2026-12-23)**: la presión de cada cara y los coeficientes sísmicos
> toman distribución en un análisis probabilístico (`distributions` en `pressure_loads_set` y `seismic_load_set`), y
> las presiones y la magnitud de cada carga puntual son variables de sensibilidad (formato 24).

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
| C-006 Equilibrio de bloque rígido | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| S-004 Rotura en cuña | este repositorio | **dura** | `004-rotura-en-cuna` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-005 Rotura plana | este repositorio | **dura** | `005-rotura-plana` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-006 Rotura por vuelco | este repositorio | **dura** | `006-rotura-por-vuelco` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-009 Normas de diseño y coeficientes parciales | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta que fija este repositorio la incluye |
| S-007 Agua | este repositorio | blanda | `007-agua` en `spec/completed/`: sus casos con agua (Mayuyama, Priest, Lakhwar, Kliche, Sau Mau Ping) llevan también cargas |

La necesitan (dependencia dura): ninguna todavía. La 009 (sostenimiento) comparte con esta la entrada de fuerzas
activas y pasivas y la equivalencia carga puntual ↔ bulón activo; la 010 dibuja las flechas de las cargas; la 012
muestrea sus magnitudes y la relación del punto de aplicación; la 016 las lleva al informe; la 017 las expone por MCP.

Comprobación del 2026-12-11 (paso 0 de la clarificación, del plan y de las tareas), con la `v0.1.2` de
OGR-CoreBlock fijada en `pyproject.toml` e instalada desde su etiqueta:

- C-006: **hecha** (roadmap de OGR-CoreBlock «Hecho», versión 0.1.0; la `v0.1.2` es posterior). Su
  `block_equilibrium` toma las fuerzas activas y pasivas (`active`, `passive`).
- S-004, S-005, S-006 y S-007: **hechas** (`spec/completed/`, roadmap «Hecho»). La 007 no estaba en la tabla del
  borrador; entra como blanda: sus casos de validación con agua y cargas se cierran aquí.
- C-009 (blanda): el roadmap de OGR-CoreBlock la marca «Hecho» con versión 0.3.0, pero su código está en la
  etiqueta fijada (`ogr_coreblock.design`: `design_load`, `design_seismic`, `LoadAction`, `LoadEffect`). Es la misma
  discrepancia de la columna «Versión» que anotaron las specs 003 y 007: cuenta como hecha y se usa desde el
  principio (RF-15). El borrador pedía «`v0.3.0` o posterior»; se cambia a «la etiqueta la incluye».

Última reevaluación: 2026-12-11 (`/sdd-clarify`, decisiones abajo).

## Contexto y objetivo

Sobre un talud actúan cargas que no son su peso ni el agua: presiones repartidas sobre la cara del talud o la
superior (una sobrecarga, una presión de sostenimiento equivalente), el sismo como fuerza pseudoestática y cargas
puntuales (la cimentación de una torre, un relleno al pie). En el vuelco, además, hay que decir a qué altura actúa
la fuerza que un bloque que desliza transmite al de abajo, y comprobar si las fuerzas externas lo hacen volcar
talud arriba. Esta spec define los datos de cada carga, cómo entra en cada rotura y cómo se combina con una norma de
diseño. En la cuña y la plana las fuerzas entran en el equilibrio de OGR-CoreBlock 006 (activas o pasivas, por el
centro de gravedad); en el vuelco, por la entrada de fuerzas externas por bloque de la spec 006 (su RF-15), con su
punto; los coeficientes parciales son de OGR-CoreBlock 009. El sismo pseudoestático es el de Hoek y Bray (1981) y
Wyllie y Mah (2004): una fuerza igual al coeficiente por el peso, por el centro de gravedad de cada bloque.

Las flechas que dibujan las cargas en las vistas son de la spec 010 (que todavía no existe, como en la 007): esta
spec les da los datos.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 080–085;
`03_dialogos_de_entrada.md`, «Loading»), su ayuda descargada (temas «Loading Overview», «Pressure Loads», «Seismic
Loads», «Point Loads», «Point of Force Application», «Bolt Implementation», tutorial 4), la ayuda y el manual de
teoría del programa de referencia de vuelco («Applied Forces», «Upslope Toppling», «Seismic Loads»), los manuales de
verificación (`../Referencias/Ejemplos/`) con sus modelos instalados y los resultados por lotes del tutorial 7.

## Usuarios / actores

- Geotécnico que comprueba un talud con sobrecargas, cimentaciones, sostenimiento equivalente o sismo.
- Las specs 004–006 (equilibrio), 009 (equivalencia con bulones), 010 (flechas), 012 (cargas aleatorias), 016
  (informe) y 017 (MCP).

## Historias de usuario

- H1: Como geotécnico quiero una presión repartida sobre la cara superior o la del talud, con su dirección, como activa o pasiva.
- H2: Como geotécnico quiero aplicar el sismo con un coeficiente horizontal en la dirección del talud y otro vertical, o en una dirección cualquiera.
- H3: Como geotécnico quiero cargas puntuales con su dirección y su posición, que en el vuelco caigan sobre el bloque que toca.
- H4: Como geotécnico quiero fijar el punto de aplicación de la fuerza de un bloque que desliza sobre el de abajo.
- H5: Como geotécnico quiero saber si las cargas hacen volcar los bloques talud arriba.

## Requisitos funcionales (EARS)

El modelo de las cargas:

- **RF-1** (ubicuo): EL SISTEMA tendrá un único modelo de cargas para las tres roturas: la presión sobre la cara
  del talud y la de la cara superior, el sismo, las cargas puntuales y la relación del punto de aplicación del
  vuelco; un proyecto nuevo no tiene cargas (presiones sin marcar, coeficientes 0, ninguna carga puntual) y la
  relación es 0,75.
- **RF-2** (no deseado): SI una dirección no es finita o está fuera de rango (dirección 0–360°, inmersión −90° a
  90°), una presión o una magnitud es negativa, un coeficiente no es finito, una distancia o una altura de una carga
  puntual es negativa, o la relación no está entre 0,5 y 1, ENTONCES EL SISTEMA lo rechazará nombrando el dato,
  igual al leer el fichero, en la API y en los diálogos.
- **RF-3** (ubicuo): EL SISTEMA guardará las cargas en la versión 8 del formato del proyecto; SI se abre un fichero
  anterior, ENTONCES EL SISTEMA le dará las cargas de RF-1 y dirá que lo convirtió.

Presiones:

- **RF-4** (ubicuo): EL SISTEMA permitirá una presión sobre la cara del talud y otra sobre la cara superior, cada
  una con su casilla («Slope face» / «Cara del talud», «Upper slope face» / «Cara superior»), su dirección
  (dirección e inmersión de la fuerza), su valor (kPa) y su modelo «Active» / «Activa» (por defecto) o «Passive» /
  «Pasiva».
- **RF-5** (ubicuo): EL SISTEMA aplicará en la cuña y en la plana cada presión marcada como la fuerza p · A · d̂
  por el centro de gravedad de cada bloque, con A el área de su cara del talud o de su cara superior (0 si el bloque
  no la tiene), activa (se suma a las fuerzas activas) o pasiva (aumenta la resistente) según su modelo
  (OGR-CoreBlock 006).
- **RF-6** (ubicuo): EL SISTEMA aplicará en el vuelco cada presión marcada solo sobre lo alto de los bloques, por
  metro de talud: a cada bloque la presión por la parte de su ancho que corresponde a esa cara, como una fuerza en
  el punto medio de esa parte, con su dirección proyectada en la sección; el bloque de la cresta reparte su ancho
  por la mitad, la parte delantera para la cara del talud y la trasera para la superior (decisión 5). En el vuelco
  todas las fuerzas son externas del bloque, sea cual sea el modelo, y el diálogo lo dice.

Sismo:

- **RF-7** (ubicuo): EL SISTEMA tendrá tres formas de dar la dirección del sismo: «Slope direction / Vertical
  coefficient» / «Dirección del talud / coeficiente vertical» (por defecto), «Trend / Plunge» / «Dirección e
  inmersión» y «Vector».
- **RF-8** (opcional): DONDE la forma sea «dirección del talud», EL SISTEMA aplicará el coeficiente horizontal en
  la dirección hacia la que mira el talud (hacia fuera del macizo) y el vertical hacia abajo; un coeficiente
  negativo se acepta y actúa en sentido contrario (decisión 3).
- **RF-9** (opcional): DONDE la forma sea «dirección e inmersión» o «vector», EL SISTEMA aplicará un coeficiente en
  esa dirección (el vector, de componentes este, norte y arriba, se normaliza; un vector nulo es no tener sismo).
- **RF-10** (ubicuo): EL SISTEMA aplicará a cada bloque de las tres roturas la fuerza sísmica igual al coeficiente
  por su peso, por su centro de gravedad, sin pedir g; en el vuelco, con su componente en la sección.

Cargas puntuales:

- **RF-11** (ubicuo): EL SISTEMA tendrá una tabla de cargas puntuales con dirección, inmersión, magnitud (kN), cara
  a la que se aplican («Slope» / «Talud» o «Upper slope» / «Cara superior»), altura bajo la cresta (en la cara del
  talud) y distancia horizontal desde la cresta (en la superior), con añadir una fila, añadir varias, copiar, pegar
  y borrar.
- **RF-12** (ubicuo): EL SISTEMA aplicará en la cuña y en la plana cada carga puntual a todo bloque que tenga la
  cara a la que se aplica, como fuerza activa por su centro de gravedad, igual que un bulón activo de la misma
  dirección y capacidad (spec 009); su posición no cuenta.
- **RF-13** (ubicuo): EL SISTEMA aplicará en el vuelco cada carga puntual, dividida por la longitud del talud (por
  metro), sobre lo alto del bloque bajo el punto de la cara dado por la altura bajo la cresta o la distancia desde
  la cresta, en ese punto de su ancho.
- **RF-14** (no deseado): SI el punto de una carga no cae sobre ningún bloque de vuelco (fuera de la cara, o más allá
  del último bloque), ENTONCES EL SISTEMA la ignorará en el vuelco de esa junta y lo dirá en el resultado; la fila
  de la tabla dice cuándo su punto no está en la cara del talud.

Normas:

- **RF-15** (ubicuo): EL SISTEMA pedirá en cada presión y cada carga puntual su acción («Permanent» / «Permanente» o
  «Variable», por defecto variable) y su efecto («Unfavourable» / «Desfavorable», «Favourable» / «Favorable» o
  «Neutral» / «Neutro», por defecto neutro: ×1; decisión 2), y aplicará con ellas el coeficiente de la norma de
  diseño del proyecto (OGR-CoreBlock 009, `design_load`); al sismo, el coeficiente sísmico de la norma
  (`design_seismic`). MIENTRAS la norma sea «Ninguna», la acción y el efecto quedarán grises diciendo por qué.

Punto de aplicación y vuelco talud arriba:

- **RF-16** (ubicuo): EL SISTEMA tendrá el diálogo «Point of Force Application» / «Punto de aplicación de fuerzas»
  con la relación del bloque superior que desliza (0,75, entre 0,5 y 1), multiplicada por la altura de la junta con
  el bloque superior (spec 006, su RF-12). Las relaciones de los bloques que rompen por corte y por flexión son de la
  spec 018 (decisión 7).
- **RF-17** (ubicuo): EL SISTEMA comprobará en el vuelco, con la resistencia de la norma y sin reducir (F = 1), si un
  grupo de bloques que llega hasta el último bloque vuelca talud arriba: de su pie al último, el giro de cada bloque
  respecto a la esquina superior de su base con su peso, sus fuerzas externas y el empuje del bloque de abajo en lo
  alto de su contacto, con el rozamiento de esa junta; SI el último bloque necesita una fuerza desde detrás para no
  girar, ENTONCES EL SISTEMA lo avisará en el resultado de esa junta y en la barra de estado: «The blocks of joint
  {joint} may topple upslope» / «Los bloques de la junta {joint} pueden volcar talud arriba» (decisión 1).
- **RF-18** (ubicuo): EL SISTEMA generará bloques de vuelco también cuando la base de los bloques esté tan inclinada
  como la base general (escalón nulo), como la referencia (decisión 1; cambia el RF-5 de la spec 006).

Resultados, historial y API:

- **RF-19** (ubicuo): EL SISTEMA dará con cada rotura las cargas con que se calculó y: en la cuña y la plana, por
  bloque, la fuerza de diseño de las presiones (activa y pasiva), de las cargas puntuales y del sismo; en el vuelco,
  por bloque, cada fuerza con su clase y su punto en la sección, y por junta las cargas puntuales ignoradas y el
  aviso de RF-17.
- **RF-20** (ubicuo): EL SISTEMA señalará como favorable de un bloque (B11) la presión, las cargas puntuales o el
  sismo cuando su fuerza empuje en contra de su movimiento (cuña y plana) o hacia el macizo a lo largo de la base
  (vuelco).
- **RF-21** (ubicuo): EL SISTEMA guardará cada cambio de cargas como un paso de deshacer con nombre («Pressure
  loads», «Seismic load», «Point loads», «Point of force application»).
- **RF-22** (evento): CUANDO el usuario elija «Loading > Pressure…» / «Cargas > Presión…», «Loading > Seismic…» /
  «Cargas > Sismo…», «Loading > Point Loads…» / «Cargas > Cargas puntuales…» o «Loading > Point of Force
  Application…» / «Cargas > Punto de aplicación de fuerzas…», EL SISTEMA abrirá su diálogo (Aplicar, Aceptar,
  Cancelar, gris con el motivo mientras un dato es malo), que hace un paso con Aplicar o Aceptar.
- **RF-23** (ubicuo): EL SISTEMA dará en la API las cargas del proyecto y las cambiará con una operación por
  diálogo; la ventana usa la API y da el mismo resultado.

## Requisitos no funcionales

Validación numérica (regla 1). Tolerancias: las cifras que imprime la fuente; las salidas del cálculo por lotes del
programa de referencia, con 15 cifras, a 1e-9 relativo.

| Caso | Fuente | Qué se compara |
|---|---|---|
| Tutorial 4, sismo horizontal 0,1 en la dirección del talud | Programa de referencia, resultados por lotes del tutorial 7 | Las tres cuñas (0,921263628056504, 0,573689837401479, 0,57368983740148), el bloque plano (0,57368983740148, deslizamiento 50,7298/44,9930) y el vuelco (0,701477790693149) |
| Tutorial 4, presión de 30 kPa 225/15 activa en la cara del talud | Programa de referencia (ayuda del tutorial 4) | FS mínimo 2,146 (cuña), 1,064 (plana) y 1,264 (vuelco) |
| Tutorial 4, equivalencias | Programa de referencia (ayuda del tutorial 4) | Una carga puntual de 7097,7 kN 225/15 da 2,146 en la cuña de la cara de 236,59 m², igual que la presión |
| Cuñas simétricas con sismo T27, T29, T30, T31 | Kovari y Fritz (1976); Kumsar, Aydan y Ulusay (2000); problema de cuña n.º 2 del manual de verificación de taludes | k = 0,2709, 0,2483, 0,2365, 0,2255 llevan el FS a 1 (±0,0005; k a 4 decimales) |
| Dinar | Kumsar et al. (2000); problema n.º 4 | k = 0,3303 en 320,75/0: FS 0,987 (±0,0005) |
| Monte Mayuyama | Kumsar et al. (2000); problema n.º 5, casos 1, 3 y 4 | k en 90/23,49: 0,325 → 1,078; 0,05 con 0,3537 MPa → 0,968; 0,02 con 0,3414 MPa → 1,066 (±0,0005; el agua de la spec 007) |
| Torre de 180 kN, 168/70 | Priest (1993); problema n.º 6 | Carga puntual en la cara superior y la presión media de la spec 007: FS 1,497 (±0,0005) |
| Sau Mau Ping con k = 0,08 | Hoek (2007); problema 1 del manual de verificación de rotura plana | Con el agua de la spec 007: FS 0,8184254 (±5e-7) sin grieta y 1,0654738 (±5e-6) con la grieta al 90 % |
| Lakhwar con k = 0,15 | Sharma, Raghuvanshi y Sahai (1993); problema 4 | Los 24 FS con sismo (4,07428 … 0,95257) con la grieta llena, a la mitad y seca (±5e-6) |
| Kliche | Kliche (1999); problema 7 | Fuerza externa de 37 t/m vertical, k = 0,1 y la grieta al 51 %: FS 1,22233 (±5e-6) |
| Vuelco con cargas puntuales | Problema de vuelco n.º 7 del manual de verificación de taludes | Cinco cargas de 6000 kN horizontales hacia el macizo: FS 1,04 (±0,005) |
| Vuelco con presiones | Problema n.º 8 | 11 kPa en la cara y 90 kPa en la cara superior, y sus cargas puntuales equivalentes: FS 1,04, 1,04, 1,01, 1,01 (±0,005) |
| Vuelco con sismo | Problema n.º 10 | Sismo horizontal 0,4: FS 0,643 (±0,0005) |
| Vuelco talud arriba | Problema n.º 12 | Presión de 500 kPa en la cara, −13° hacia el macizo, escalón nulo: FS 25 (límite) talud abajo y aviso de vuelco talud arriba; sin la presión, sin aviso; los problemas 7 y 8, sin aviso |
| Soluciones cerradas | Equilibrio de un bloque | Un plano sin rozamiento con sismo vertical hacia abajo k: el FS se divide por 1 + k; las normas: un coeficiente parcial de 2 equivale a la carga doble |

- Los modelos instalados de la referencia (`../Referencias/Ejemplos/`) dan la geometría y las cargas exactas de cada
  caso; los tests las copian en números (regla 9).
- Las flexiones (casos de flexión n.º 5–7 del borrador) son de la spec 018.
- Rendimiento: con 20 cargas puntuales, el recálculo de los proyectos de los tutoriales cumple los 400 ms de B2.

## UX

Reglas: B2, B5 (el aviso de vuelco talud arriba en la barra de estado), B6 (RF-6, RF-14, RF-15), B8, B9, B11
(RF-20), B12.

Lista por pieza (Block):
- [x] La acción está en un menú y en el buscador de órdenes.
- [x] Lo deshabilitado dice por qué.
- [x] Los colores de bloques, familias y estados coinciden con el resto de vistas y se distinguen también sin color (esta spec no trae colores: las flechas son de la 010).
- [x] Cada número lleva su unidad o criterio.
- [x] Cambiar un dato recalcula y redibuja (o muestra progreso y Cancelar).
- [x] Las entradas numéricas seleccionan al entrar y validan en línea.
- [x] Escape cierra solo el editor activo; todo se deshace.
- [x] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [x] Ningún nombre del programa de referencia (regla 9).

Lista de OGR-GUI que aplica: Diálogo, Acción y entrada de menú, Barra de estado, Texto.

## Casos límite

- Presión con dirección que sale del talud: se aplica; puede separar el bloque (FS 0).
- Coeficiente sísmico negativo: se acepta (sentido contrario).
- Vector sísmico nulo: equivale a sin sismo.
- Carga puntual con magnitud 0: no cambia nada, sin error.
- Altura bajo la cresta mayor que la altura del talud: el punto no está en la cara; se marca en la fila y se ignora
  en el vuelco (RF-14); en la cuña y la plana la posición no cuenta (RF-12).
- Una carga puntual en la cara superior más allá del último bloque de una junta: se ignora en esa junta.
- Bloque de cuña sin cara superior (área 0): la presión de la cara superior no le llega.
- Base de los bloques tan inclinada como la base general: escalón nulo, bloques válidos (RF-18).
- Fichero del formato 7 o anterior: abre sin cargas (RF-3).

## Fuera de alcance

- Sismo dinámico o con registro temporal (OGR Slip2D lo tiene para taludes de suelo).
- Cargas repartidas variables a lo largo de la cara.
- La fuerza de los bulones y la gunita (spec 009).
- Las flechas de las cargas en las vistas 2D y 3D, su color y su leyenda (spec 010).
- Distribuciones de las magnitudes, de los coeficientes y de la relación del punto de aplicación (spec 012).
- Las relaciones de corte y de flexión del punto de aplicación y los casos de flexión (spec 018, decisión 7).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Todos los casos de la tabla de validación dentro de su tolerancia, cada uno con su test.
- [x] Demostración manual (capturas) de los cuatro diálogos y del aviso de vuelco talud arriba en los dos idiomas y
  los dos temas: OK de la propietaria (2026-12-11).
- [x] Lista UX marcada.

## Decisiones de la reevaluación (2026-12-11)

Clarificación contra el código de las specs 001–007, la `v0.1.2` de OGR-CoreBlock y la bibliografía. Las decisiones
1 y 2 las tomó la propietaria; el resto son lecturas de la documentación y de los resultados de la referencia, con la
evidencia, que esta spec fija. Prototipos en el borrador de la sesión (no versionados).

1. **Vuelco talud arriba, aquí (RF-17, RF-18; decisión de la propietaria: «solucionalo aquí, investiga»).** El
   manual de teoría del programa de referencia de vuelco: «Upslope toppling is accounted for by checking the
   rotational equilibrium of group blocks. If the programme finds the very top group block rotationally unstable
   (P > 0), then the slope is considered to be unstable for upslope toppling. The programme only checks for upslope
   toppling when these group blocks extend all the way up to the very top. The rotational equilibrium is calculated
   in reference to the upper base block corner. Although the step length could be equal to 0, sliding upslope is not
   considered»; es un aviso, no un FS. La búsqueda de bibliografía (Goodman y Bray 1976; Sagaseta, Sánchez y Cañizal
   2001; Wyllie 1980) no da otra formulación. Se escribe el equilibrio de Goodman y Bray reflejado: de pie a cabeza
   del grupo, cada bloque gira sobre la esquina superior de su base con su peso, sus fuerzas externas, el empuje del
   de abajo en lo alto de su contacto y el rozamiento de esa junta (la cara delantera sube respecto al de abajo:
   el rozamiento la frena), y pasa al de arriba la fuerza que necesita; el último la necesitaría desde detrás. Con el
   bloque de arriba solo (sin el empuje de los de abajo) el problema 12 salía estable: la carga está en los bloques
   de la cara. Con la cadena: problema 12 inestable (500 kPa), estable sin la presión y con 100–300 kPa; problemas
   7 y 8, estables. Como en la referencia, se comprueba con la resistencia sin reducir. **Anomalía (regla 6):** el
   problema 12 tiene la base de los bloques a 13° como la base general (escalón nulo), que la spec 006 rechazaba
   («no menos inclinada»), aunque el manual de teoría admite «the step length could be equal to 0»: el límite pasa a
   rechazar solo una base más inclinada (RF-18; cambio del RF-5 de la 006 apuntado en ella).
2. **Clase por defecto de una carga (RF-15; decisión de la propietaria).** Variable y neutra (×1). La de la
   referencia, variable y favorable, multiplica por 0 la carga en los cuatro enfoques del Eurocódigo 7 (γQ,fav = 0)
   hasta que se reclasifica.
3. **Signos y dirección del sismo (RF-8; antes duda 1).** La ayuda de vuelco: «horizontal positive is directed OUT
   of the slope and vertical positive is directed DOWN. You can enter negative coefficients». El horizontal va en la
   dirección hacia la que mira el talud (la del buzamiento de la cara), no en la de deslizamiento de cada bloque: así
   salen a 15 cifras las tres cuñas, el bloque plano y el vuelco del tutorial 4 (las cuñas deslizan hacia 76,4° y
   50,7° con el talud a 45°).
4. **«Dirección e inmersión» y «Vector» (RF-9; antes duda 2).** Los modelos de la referencia guardan para las dos un
   coeficiente aparte del horizontal y del vertical, y la dirección o el vector (X, Y, Z: este, norte, arriba, como los
   extremos de sus bulones); el vector solo da la dirección. Dinar (320,75/0) y Mayuyama (90/23,49) usan «dirección
   e inmersión» y salen a sus cifras.
5. **La presión en el vuelco (RF-6).** El manual de teoría de vuelco: «the distributed loading on each block is
   resolved into a single line load and then treated as a force acting at the midpoint of the block's top surface»;
   el problema 8 la da equivalente a cargas puntuales de p · Δx (11 000 kN = 11 kPa · 10 m · 100 m) en lo alto de
   cada bloque. Para el bloque de la cresta, repartido por la mitad (cada mitad a su punto medio) da 1,2638 en el
   tutorial 4 (1,264 publicado); por la cresta exacta, 1,271; entero, 1,457. El problema 8d pone en ese bloque la
   mitad de la carga de la cara superior. Los problemas 8a y 8c salen 1,041 y 1,012 (1,04 y 1,01).
6. **Las cargas puntuales (RF-12, RF-13; antes duda 3).** La ayuda: «Height Below Crest and Horizontal Distance from
   Crest are not considered for the application of Point Loads on Wedge and Planar models»; la torre de Priest se
   aplica a la cuña y una carga de 7097,7 kN da el mismo FS que la presión de 30 kPa en el tutorial 4. En el vuelco, la
   altura se mide bajo la cresta (el problema 8b pone sus cargas a 13,13 … 87,8 m bajo la cresta, los puntos medios
   de lo alto de los bloques), y una carga de N kN en un talud de L m son N/L kN/m (el problema 7: 6000 kN en 100 m;
   la spec 006 ya validó así la fuerza del pie de Goodman y Bray).
7. **Punto de aplicación (RF-16; antes duda 4).** Solo la relación del bloque que desliza: las de corte y flexión
   solo sirven con el vuelco por flexión, que es de la spec 018; un campo que no mueve ningún número incumple la
   regla 7. El diálogo queda en el menú «Cargas», como en la referencia, y en el buscador de órdenes.
8. **Toda carga entra por la entrada de fuerzas de cada rotura (RF-5, RF-10, RF-12).** Las presiones activas, las
   cargas puntuales y el sismo se suman a las fuerzas activas del equilibrio (la del sismo, con el peso de diseño,
   como OGR-CoreBlock 006 la forma); las pasivas, a las pasivas. En el vuelco, todas por la entrada de fuerzas
   externas de cada bloque con su punto (la ayuda: «All forces in a Toppling Analysis are considered Active»).
9. **Validación cambiada.** El borrador citaba casos de flexión (spec 018) y «FS mínimo 0,574 / 0,574 / 0,701» del
   tutorial 4, que se validan con los resultados por lotes (15 cifras). Entran Lakhwar con sismo (24 FS), Kliche
   (fuerza externa y sismo, de la spec 007), las cuñas T27–T31 y los casos 3 y 4 de Mayuyama. Los tests de las specs
   006 y 007 que sumaban cargas por la entrada `active` no se tocan; los casos se validan además con el modelo de
   cargas.
10. **Fichero, versión 8 (RF-3).** Una sección `loads` nueva; un fichero anterior abre sin cargas.
11. **Probabilístico (antes RF-15).** Las distribuciones de las magnitudes y de la relación son de la spec 012.

## Recibido de la spec 005 (2026-12-08)

Al reevaluar la 005 (su decisión 6) los casos de rotura plana con sismo pasaron aquí: Sau Mau Ping con k = 0,08 y
Lakhwar con k = 0,15 (seco, a la mitad y lleno). Quedan integrados en la tabla de validación.

## Recibido de la spec 006 (2026-12-09)

Al reevaluar la 006 (sus decisiones 6 y 8) pasaron aquí el diálogo del punto de aplicación (RF-16; la relación es
`TopplingOptions.sliding_point`, ahora del fichero), el vuelco talud arriba (RF-17, decisión 1) y las cargas del
vuelco por la entrada de fuerzas externas (RF-6, RF-10, RF-13; problemas 7, 8 y 10). Quedan integrados.

## Recibido de la spec 007 (2026-12-11)

El caso de Kliche (fuerza externa y sismo) y los de Priest y Mayuyama con cargas. Quedan integrados.
