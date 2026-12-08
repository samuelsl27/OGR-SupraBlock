# Spec 004 — Rotura en cuña

> Estado: borrador (2026-12-06), pendiente de aprobación de la propietaria.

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
| C-004 Poliedros convexos y teoría de bloques | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| C-005 Resistencia de juntas | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| C-006 Equilibrio de bloque rígido | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| S-002 Geometría del talud | este repositorio | **dura** | `002-geometria-del-talud` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-003 Familias de juntas | este repositorio | **dura** | `003-familias-de-juntas` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-007 Presiones de agua sobre una junta | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.2.0` o posterior |
| C-008 Sostenimiento: bulones, gunita y presión | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.2.0` o posterior |
| C-009 Normas de diseño y coeficientes parciales | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.3.0` o posterior |

La necesitan (dependencia dura): S-007, S-008, S-009, S-010, S-011, S-012, S-015, S-017.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

La rotura en cuña es el deslizamiento de un bloque formado por dos juntas que se cortan, la cara del
talud y la cara superior, con grieta de tracción y berma opcionales; con una tercera junta (la
«junta basal») el bloque es pentaédrico y aparecen más formas, entre ellas las cuñas de encaje
(«socket»), que no llegan a la cresta. Esta spec define qué cuñas se forman en un talud a partir de
las combinaciones de la spec 003, cómo se recortan con los límites del talud (spec 002), qué se
calcula de cada una y cuál es la crítica. El **cálculo** del bloque y de su FS no se escribe aquí: se
usa el de OGR-CoreBlock (poliedros y removibilidad por la teoría de bloques, spec 004 del núcleo;
equilibrio de bloque rígido con modos de separación, deslizamiento por una junta y por dos, spec 006
del núcleo), que sigue el planteamiento vectorial de Hoek y Bray (1981) y Wyllie y Mah (2004) con la
teoría de bloques de Goodman y Shi (1985). Lo propio del talud es la construcción del bloque máximo
limitado por altura, longitud, berma y grieta, las formas con junta basal y los resultados.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 022, 023,
060; tabla del proyecto por defecto en `04_resultados_y_salidas.md`), su ayuda descargada (temas
«Wedge Settings», «Basal Joint Set», «Compute», «Program Assumptions»), los manuales de teoría de
cuñas tetraédricas, pentaédricas y de tipos de cuña con junta basal (`../Referencias/Bibliografia/`)
y ORWA (R. Geraili Mikola, `../Referencias/Bibliografia/Otros_programas/ORWA/`).

Depende de: specs 001–003; OGR-CoreBlock 004, 005, 006 (y 007, 008 cuando haya agua, cargas o
sostenimiento: specs 007–009).

## Usuarios / actores

- Geotécnico que comprueba la estabilidad de cuñas en un talud o un banco.
- Las specs 010 (vistas y tabla), 011–015 (sensibilidad, probabilístico, banco, gráficas, filtro y escala).

## Historias de usuario

- H1: Como geotécnico quiero ver todas las cuñas que forman mis juntas, con su FS, volumen, peso y modo, y que se dibuje la crítica.
- H2: Como geotécnico quiero incluir una junta basal para estudiar cuñas pentaédricas y de encaje.
- H3: Como geotécnico quiero saber por qué un par de juntas no forma cuña.
- H4: Como geotécnico quiero la presión de sostenimiento necesaria para llevar cada cuña al FS de diseño.

## Requisitos funcionales (EARS)

Forma y formación:

- **RF-1** (ubicuo): EL SISTEMA tendrá en «Ajustes del proyecto > Cuña» la forma del bloque, «Wedge» / «Cuña» (tetraédrica, por defecto) o «Basal joint» / «Junta basal» (pentaédrica), y la casilla «Include socket wedges» / «Incluir cuñas de encaje», activa solo con junta basal.
- **RF-2** (ubicuo): EL SISTEMA formará para cada par de orientaciones de la spec 003 la cuña de tamaño máximo limitada por la cara del talud, la cara superior, la altura del talud y, si se dan, la longitud del talud, la anchura de berma y la grieta de tracción (spec 002).
- **RF-3** (ubicuo): EL SISTEMA aceptará una cuña solo si es un bloque finito y removible hacia la cara libre según la teoría de bloques (Goodman y Shi 1985), con el criterio de OGR-CoreBlock 004.
- **RF-4** (no deseado): SI un par no forma cuña admisible, ENTONCES EL SISTEMA no le calculará FS y guardará el motivo (juntas paralelas, la línea de intersección no aflora en la cara, no es removible, la grieta no la recorta de forma admitida, la cuña queda vacía al recortar).
- **RF-5** (no deseado): SI ningún par forma cuña, ENTONCES EL SISTEMA mostrará en la vista de cuña «No se forma ninguna cuña» con el motivo más frecuente y un enlace a la lista de motivos.
- **RF-6** (opcional): DONDE la forma sea «junta basal», EL SISTEMA formará con cada par y cada orientación basal las formas posibles (tetraedro de las tres juntas, las pentaédricas y, con grieta, las que la incluyen) y calculará el FS con los modos de deslizamiento sobre una, dos o tres juntas de OGR-CoreBlock 006.
- **RF-7** (opcional): DONDE se incluyan las cuñas de encaje, EL SISTEMA aceptará cuñas removibles que no cortan la cresta; si no se incluyen, reducirá cada cuña de encaje hasta que una arista corte la cresta.
- **RF-8** (ubicuo): EL SISTEMA situará la grieta de tracción en las cuñas tetraédricas por su distancia a la cresta medida sobre la traza de la junta 1 en la cara superior, y en las de junta basal como se fije en la duda 1.

Cálculo y resultados:

- **RF-9** (ubicuo): EL SISTEMA calculará el FS de cada cuña con el equilibrio de OGR-CoreBlock 006, con peso, agua (spec 007), cargas y sismo (spec 008) y sostenimiento activo o pasivo (spec 009), y la resistencia de la propiedad de cada junta (OGR-CoreBlock 005).
- **RF-10** (ubicuo): EL SISTEMA dará de cada cuña: identificador, FS, modo (se separa de las juntas, desliza por la junta 1, por la 2, por la basal o por una intersección), volumen, peso, altura, área de cada junta, de la cara del talud, de la cara superior y de la grieta, fuerza normal, tensión normal y resistencia en cada junta, fuerza motora, fuerza resistente, presión de sostenimiento necesaria, dirección de deslizamiento (inmersión y dirección), línea de intersección (inmersión, dirección y longitud), longitud de traza y persistencia de cada junta, ángulos entre trazas en las caras (J1/J2, J1/cresta, J2/cresta), anchura de berma y retroexcavación, y las juntas que la forman.
- **RF-11** (ubicuo): EL SISTEMA marcará como crítica la cuña de menor FS y la dibujará por defecto en las vistas (spec 010).
- **RF-12** (ubicuo): EL SISTEMA calculará la presión de sostenimiento necesaria como la presión normal a la cara del talud que lleva el FS de la cuña al FS de diseño, con el criterio de OGR-CoreBlock 006, y dará 0 si la cuña ya lo alcanza.
- **RF-13** (ubicuo): EL SISTEMA distinguirá las cuñas infinitamente estables (sin fuerza motora en ningún modo) de las que tienen FS finito, y las dará como «estable sin límite» en lugar de con un número (B11; spec 012).
- **RF-14** (estado): MIENTRAS la cuña tenga cohesión, sostenimiento pasivo u otra fuerza solo favorable, EL SISTEMA lo señalará en el detalle del resultado (B11).
- **RF-15** (ubicuo): EL SISTEMA calculará el mismo bloque y el mismo FS que la API y el servidor MCP (spec 017) con los mismos datos.

Ajustes que trae esta spec (llegan de la spec 001, decisión 15 de su reevaluación del 2026-12-07):

- **RF-16** (ubicuo): EL SISTEMA tendrá en «Ajustes del proyecto > Análisis» el «Design factor of safety» / «FS de diseño» (por defecto 1), que usan la presión necesaria (RF-12) y, cuando lleguen, la optimización del sostenimiento (spec 009) y la probabilidad de rotura (spec 012); SI no es un número finito mayor que 0, ENTONCES EL SISTEMA lo marcará en el campo con el motivo y no aceptará el diálogo.
- **RF-17** (ubicuo): EL SISTEMA tendrá en «Ajustes del proyecto» la página «Design standard» / «Norma de diseño» con las normas de OGR-CoreBlock 009 («Ninguna», por defecto, y las del Eurocódigo 7 DA1-C1, DA1-C2, DA2 y DA3, de solo lectura) y las de usuario con el editor de OGR-CoreBlock 016c; guardará la norma del proyecto por su nombre y sus quince coeficientes, y MIENTRAS la norma no sea «Ninguna» dirá junto a cada FS y en la barra de estado que es un factor de sobredimensionamiento (OGR-CoreBlock 009, RF-14).

## Requisitos no funcionales

Validación numérica (tolerancias propuestas: ±0,005 en FS y ±0,5 % en volumen y fuerzas frente a
una solución analítica o un valor publicado; ±0,001 en FS frente al programa de referencia con los
mismos datos, porque es el mismo planteamiento):

| Caso | Fuente científica | Qué se compara |
|---|---|---|
| Cuñas simétricas en seco, φ = 33°, 35°, 37° | Kovari y Fritz (1976); Kumsar, Aydan y Ulusay (2000) | Inmersión de la intersección con FS = 1: 35,65°, 37,85° y 40,30° (problema de cuña n.º 1 del manual de verificación, `../Referencias/Ejemplos/`) |
| Cuña con sismo | Kovari y Fritz (1976); Kumsar et al. (2000) | Juntas 50/119 y 50/241, φ = 35°: FS 1,632 estático y FS = 1 con k = 0,2365 (problema n.º 2; el sismo es la spec 008) |
| Bent Deresi (Ankara) | Kumsar et al. (2000), caso 3 | FS 0,712 frente a 0,73 publicado (problema n.º 3) |
| Dinar | Kumsar et al. (2000), caso 4 | FS 2,02 estático y 0,987 con k = 0,3303 (problema n.º 4) |
| Monte Mayuyama | Kumsar et al. (2000), caso 5 | Cuatro condiciones con FS ≈ 1 (1,078; 0,961; 0,968; 1,066), problema n.º 5 |
| Deslizamiento por dos planos con carga | Priest (1993), primer ejemplo | FS 1,497, V 45,20 m³, desliza por las juntas 1 y 2 (problema n.º 6) |
| Deslizamiento por un plano | Priest (1993), segundo ejemplo | FS 0,849, V 81,74 m³, desliza por la junta 2 (problema n.º 7) |
| Ejemplo clásico de Hoek y Bray | Hoek y Bray (1981) vía ORWA | FS 1,751, V 8262,8 m³, desliza por la intersección (`00_analisis_ORWA.md`) |
| Proyecto por defecto | Programa de referencia | FS 0,989, V 245,6 m³, W 6385,71 kN, fuerza motora 4212,42 kN, resistente 4164,35 kN, presión necesaria 0,44 kPa |
| Tutoriales 1 y 3 | Programa de referencia (resultados del cálculo por lotes del tutorial 7) | Tres cuñas: FS 1,09639 / 0,70021 / 0,70021 en seco y 0,40080 / 0,60927 / 0,60816 con agua, con volúmenes, áreas y fuerzas de cada columna |

- Las hojas de cálculo de las verificaciones de geometría de cuña (en `../Referencias/Ejemplos/`) dan
  los valores intermedios (normales, ángulos) para tests de la construcción.
- Rendimiento: 190 pares (20 orientaciones) en < 200 ms de cálculo, dentro de los 400 ms de B2.
- Las cuñas con junta basal se validan con los modelos de verificación instalados que la usen y, si no
  hay, contra un caso construido a mano [NECESITA ACLARACIÓN: no hay caso publicado de junta basal a
  la vista].

## UX

Reglas: B2, B5 (FS mínimo en el título de la vista y en la barra de estado), B6 (el motivo de «no se
forma»), B10 (cuña opaca sobre talud translúcido, separable), B11. Las vistas y la tabla son de la
spec 010; aquí solo la página «Cuña» de los ajustes y los mensajes.

Lista por pieza (Block):
- [ ] La acción está en un menú y en el buscador de órdenes.
- [ ] Lo deshabilitado dice por qué.
- [ ] Los colores de bloques, familias y estados coinciden con el resto de vistas y se distinguen también sin color.
- [ ] Cada número lleva su unidad o criterio.
- [ ] Cambiar un dato recalcula y redibuja (o muestra progreso y Cancelar).
- [ ] Las entradas numéricas seleccionan al entrar y validan en línea.
- [ ] Escape cierra solo el editor activo; todo se deshace.
- [ ] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [ ] Ningún nombre del programa de referencia (regla 9).

Lista de OGR-GUI que aplica: Diálogo, Texto.

## Casos límite

- Junta casi paralela al rumbo del talud con longitud automática: cuña muy larga; con longitud dada, se recorta (spec 002).
- Cuña que se separa de las dos juntas (empuje de agua o carga hacia fuera): FS 0 y modo «se separa».
- Cuña que desliza talud arriba o que pierde contacto: se calcula y se marca; el filtro de modos (spec 015) puede excluirla.
- Línea de intersección que aflora exactamente en la cresta o en el pie: tolerancia geométrica de OGR-CoreBlock 004.
- Cuña de volumen despreciable tras recortar con berma y grieta: se calcula y se muestra; no se descarta sin decirlo.
- Talud en voladizo: la cuña se forma igual si es removible.

## Fuera de alcance

- La resistencia de las juntas, el equilibrio y la removibilidad (OGR-CoreBlock 004–006).
- Persistencia finita y diseño de banco (spec 013); escalado y filtro de modos (spec 015).
- Cuñas formadas por más de tres juntas (bloques generales).

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Todos los casos de la tabla de validación dentro de su tolerancia, cada uno con su test.
- [ ] Demostración manual con junta basal y cuñas de encaje en los dos idiomas y los dos temas.
- [ ] Lista UX marcada.

## Recibido de la spec 002 (2026-12-08)

Decisión de la propietaria al reevaluar la 002: lo que solo se comprueba con un bloque pasa aquí. Se
integra en los RF de esta spec al reevaluarla.

- La longitud y la anchura de berma dadas limitan el tamaño de la cuña; si la cuña ya es menor, no
  la cambian. Con las dos automáticas, no hay límite y el talud se dibuja con el tamaño de la cuña.
- La altura se mide desde la intersección de la junta 1 con la cresta cuando la cresta no es
  horizontal (la 002 la mide desde el origen; la base es horizontal).
- La grieta es un plano sin resistencia que solo recorta la cuña y puede recibir agua (007); nunca
  es junta. Su distancia a la cresta se mide sobre la traza de la junta 1 en la cara superior. Si su
  área en una cuña es menor que el área mínima (casilla marcada), se calcula sin grieta.
- Si la grieta no recorta la cuña de forma admitida: «No se forma ningún bloque: la grieta no corta
  el bloque».
- Las hojas de cálculo de verificación de cuña de la referencia (FS frente a resistencia y sismo).
- La geometría del talud (normales exteriores, cresta, base, berma, extremos, semiespacios) la da
  `core/slope/geometry.py` de la 002.

## Recibido de la spec 003 (2026-12-08)

Al reevaluar la 003 (sus decisiones 1, 3 y 14) pasaron aquí. Se integra en los RF de esta spec al
reevaluarla.

- La familia «Basal joint set» / «Junta basal» (RF-6 y RF-14 del borrador de la 003): MIENTRAS la forma
  sea «junta basal», se muestra en el diálogo de orientaciones de la 003 una familia que no se borra, ni
  se excluye, ni se renombra, con una orientación 40/180 con la primera propiedad, espaciado 2,4 m y
  límites 20° / 30° (los proyectos de tutorial instalados de la referencia la guardan así). Cada par de
  la 003 lleva como tercer plano cada orientación de esa familia. Necesita una versión nueva del formato
  del proyecto.
- Las combinaciones que prueba la cuña las da `core/joints/combinations.py` de la 003 (pares de una
  familia con una sola incluida, de familias distintas con varias, sin las paralelas); esta spec añade
  a su lista los motivos de lo que no forma cuña y cuántas la forman.
- Validación con bloque: proyecto por defecto, cuña de las juntas 1 y 2 (FS 0,989); tutorial 8 con la
  familia 2 añadida, 6 cuñas con FS mínimo 0,7 (con los pares de una misma familia serían más: comprueba
  la decisión 1 de la 003); tutorial 8 importado 0,342 y con familias excluidas 0,357; tutorial 2,
  0,408; tutorial 3, tres cuñas (1-4, 1-3, 3-4).
- Las combinaciones en segundo plano con progreso y Cancelar con 100 orientaciones (4950 pares).

## Dudas abiertas

- [NECESITA ACLARACIÓN 1: posición de la grieta en las cuñas con junta basal: la ayuda de la referencia remite a otro documento que no está descargado.]
- [DECIDIDO 2026-12-06, propietaria: la presión necesaria es la presión uniforme normal a cada polígono de la cara expuesta (resultante Σ pᵢ aᵢ n̂ᵢ hacia la roca) que, aplicada como sostenimiento **pasivo** (método B: sus componentes suman a la resistencia y sus normales a la de las juntas, sin cambiar la dirección de deslizamiento), da exactamente el FS de diseño. Comprobado el 2026-12-06 en el programa de referencia de túneles: Tutorial 01 con FS de diseño 1,5, cuña inferior izquierda [6] → 0,042 MPa (pasivo calculado a mano 0,0424; activo daría 0,0324); techo [8] → 0,048 MPa = 1,5 × 0,032. Con FS de diseño 1 activo y pasivo coinciden ((R+P)/D = 1 ⇔ R/(D−P) = 1), por eso los 0,44 kPa del proyecto por defecto de taludes no los distinguen. Evidencia en el análisis privado (`../Referencias/`, capturas 120–121).]
- [DECIDIDO 2026-12-07, propietaria, al aprobar la reevaluación de la spec 001 (decisión 15): el FS de diseño y la página «Norma de diseño» pasan de la 001 a esta spec, la primera que los usa (RF-16, RF-17). La norma se guarda por su nombre y sus quince coeficientes (aviso de OGR-CoreBlock sobre C-009, `../../Promps/2026_12_07_coreblock_avisa_suprablock_normas.md`); el tutorial de diseño con el Eurocódigo 7 del programa de referencia de cuñas ya sale en el núcleo a ±0,0001 (0,9886; 1,0110; 0,8072 con DA1-C2) y es caso de validación de esta spec.]
- [NECESITA ACLARACIÓN 3: ¿qué formas de cuña con junta basal entran en la primera versión? El manual de tipos describe el tetraedro de tres juntas, tres pentaédricas y once con grieta.]
- [NECESITA ACLARACIÓN 4: ¿«retroexcavación» (backbreak) de una cuña es la distancia horizontal máxima detrás de la cresta? Se usa también en el diseño de banco (spec 013).]
