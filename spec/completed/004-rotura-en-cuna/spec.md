# Spec 004 — Rotura en cuña

> Estado: **hecha** (validada el 2026-12-08, con la `v0.1.1` de OGR-CoreBlock fijada; informe en
> `tasks.md`, T14). La propietaria dio por buena la demostración con las capturas de las páginas de ajustes
> y de la familia basal (inglés y español, tema claro y oscuro) el mismo día. Aprobada y reevaluada el 2026-12-08 contra el código de las specs 001–003, la `v0.1.1` de
> OGR-CoreBlock y la bibliografía. La propietaria pidió ese día reevaluarla, redactar el plan y las
> tareas e implementarla hasta completarla; contestó las dos preguntas abiertas (presión necesaria y
> junta basal) y el resto de la clarificación está en «Decisiones de la reevaluación».

> **Cambiada por R02-29 (2026-12-24)**: la grieta corta la cuña antes que la anchura de berma, no después (RF-2b, RF-8,
> decisión 4): si lo que queda cabe en la berma, no se reduce; si no, se reduce con su grieta por la misma homotecia. Da los
> volúmenes del programa de referencia; antes el FS salía del lado inseguro (1,060 en vez de 1,004). La longitud sigue
> aplicándose antes de la grieta. Una grieta más allá de la berma reduce la cuña igual (decisión de la propietaria,
> 2026-12-25; cambia ahí la R01-34); solo la que no llega a la cuña de antes de la berma la deja sin grieta.

> **Cambiada por R03-02 y R03-03 (aprobadas por la propietaria el 2026-12-26)**, las dos a la vez, solo con junta basal:
> - **Se dan todas las cuñas de cada par con la basal, no solo la mayor** (RF-6, RF-10, RF-11, decisión 13): la mayor de
>   cada código de bloque removible, cada una en su fila, y manda la de menor FS. La mayor de todas no es la peor en la
>   mayoría de las geometrías medidas: en un caso, 7090 m³ estables sin límite tapaban 6837 m³ con FS 0,773.
> - **La mayor de cada código es exacta** (RF-6b, decisión 14). La búsqueda anterior, por pasos de 5°, se la saltaba en 27 de
>   180 geometrías. Con grieta, también.
> - **Los proyectos anteriores con junta basal avisan al abrirse** de que los resultados pueden cambiar y de que se dan más
>   cuñas (RF-20). El formato del fichero no cambia.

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
| C-007 Presiones de agua sobre una junta | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio la incluye |
| C-008 Sostenimiento: bulones, gunita y presión | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio la incluye |
| C-009 Normas de diseño y coeficientes parciales | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio la incluye |
| C-013 Escalado de bloques | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio la incluye |
| C-016c Editores comunes (parte c: distribuciones y normas) | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio la incluye |

La necesitan (dependencia dura): S-007, S-008, S-009, S-010, S-011, S-012, S-015, S-017.

Comprobación del 2026-12-08 (paso 0 de la clarificación, del plan y de las tareas), con la `v0.1.1` de
OGR-CoreBlock fijada en `pyproject.toml` e instalada desde su etiqueta:

- C-004, C-005 y C-006: **hechas** (roadmap de OGR-CoreBlock «Hecho», versión 0.1.0; la `v0.1.1` es
  posterior).
- S-002 y S-003: **hechas** (`spec/completed/`, roadmap «Hecho»).
- Blandas: C-007, C-008, C-009, C-013 y C-016c están **en la `v0.1.1`** (`ogr_coreblock.water`,
  `support`, `design`, `geometry.scaling`, `ui.editors.standards`), aunque la columna «Versión» del
  roadmap de OGR-CoreBlock dice 0.2.0 o 0.3.0: la misma discrepancia que anotaron la 002 (decisión 12)
  y la 003; el código está en la etiqueta fijada. Esta spec usa C-009, C-013 (su `scale_to_line` no:
  ver decisión 7) y C-016c; C-007 y C-008 las conectan las specs 007 y 009.
- C-013 y C-016c no estaban en la tabla del borrador (el mapa de `../../00_ROADMAP.md` lista C-013 como
  blanda de S-004 y no lista C-016c): se avisa a la propietaria (regla 10).

Última reevaluación: 2026-12-08 (`/sdd-clarify`, decisiones abajo).

## Contexto y objetivo

La rotura en cuña es el deslizamiento de un bloque formado por dos juntas que se cortan, la cara del
talud y la cara superior, con grieta de tracción, longitud y anchura de berma opcionales; con una
tercera junta (la «junta basal») el bloque puede ser pentaédrico y aparecen más formas, entre ellas las
cuñas de encaje («socket»), que no llegan a la cresta. Esta spec define qué cuñas se forman en un talud
a partir de las combinaciones de la spec 003, cómo se limitan con los datos del talud (spec 002), qué
se calcula de cada una y cuál es la crítica. El **cálculo** del bloque y de su FS no se escribe aquí: se
usa el de OGR-CoreBlock (poliedros y removibilidad por la teoría de bloques, spec 004 del núcleo;
equilibrio de bloque rígido con los modos de Goodman y Shi, spec 006 del núcleo; normas de diseño,
spec 009 del núcleo), que sigue el planteamiento vectorial de Hoek y Bray (1981) y Wyllie y Mah (2004)
con la teoría de bloques de Goodman y Shi (1985). Lo propio del talud es la construcción de la cuña
máxima limitada por altura, longitud y berma, la grieta, las formas con junta basal, la presión
necesaria del talud y los resultados.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 022, 023,
060; tabla del proyecto por defecto en `04_resultados_y_salidas.md`), su ayuda descargada (temas de la
cuña, la junta basal, el cálculo, las hipótesis del programa, la escala del bloque), los manuales de
teoría de cuñas tetraédricas, pentaédricas, de tipos de cuña con junta basal y de persistencia
(`../Referencias/Bibliografia/`), los tutoriales y modelos de verificación instalados
(`../Referencias/Ejemplos/`) y ORWA (R. Geraili Mikola, `../Referencias/Bibliografia/Otros_programas/ORWA/`).

## Usuarios / actores

- Geotécnico que comprueba la estabilidad de cuñas en un talud o un banco.
- Las specs 007–009 (agua, cargas, sostenimiento: suman sus fuerzas al equilibrio de cada cuña), 010
  (vistas y tabla), 011–015 (sensibilidad, probabilístico, banco, gráficas, filtro y escala) y 017
  (MCP y lotes).

## Historias de usuario

- H1: Como geotécnico quiero ver todas las cuñas que forman mis juntas, con su FS, volumen, peso y modo, y cuál es la crítica.
- H2: Como geotécnico quiero incluir una junta basal para estudiar cuñas pentaédricas y de encaje.
- H3: Como geotécnico quiero saber por qué un par de juntas no forma cuña.
- H4: Como geotécnico quiero la presión de sostenimiento necesaria para llevar cada cuña al FS de diseño.
- H5: Como geotécnico quiero calcular con una norma de diseño (Eurocódigo 7) y saber que el FS es entonces un factor de sobredimensionamiento.

## Requisitos funcionales (EARS)

Forma y formación:

- **RF-1** (ubicuo): EL SISTEMA tendrá en «Ajustes del proyecto» la página «Wedge» / «Cuña» con la forma del bloque, «Wedge» / «Cuña» (tetraédrica, por defecto) o «Basal joint» / «Junta basal», y la casilla «Include socket wedges» / «Incluir cuñas de encaje» (desmarcada por defecto), habilitada solo con junta basal y, deshabilitada, diciendo por qué.
- **RF-2** (ubicuo): EL SISTEMA formará para cada par de orientaciones de la spec 003 (la de número menor es la junta 1) la cuña máxima: la junta 1, la junta 2 y la cara del talud pasan por el vértice más bajo de la cuña, a la altura del talud H por debajo del punto en que la traza de la junta 1 en la cara alcanza la cresta (la de la junta 2 si la de la junta 1 no la alcanza), y la cara superior pasa por la cresta (Hoek y Bray 1981, apéndice 2).
- **RF-2b** (ubicuo): EL SISTEMA limitará la cuña máxima con la anchura de berma dada (la distancia horizontal, perpendicular a la cresta, de la cresta al vértice más alejado detrás de ella) y con la longitud dada (la extensión de toda la cuña a lo largo de la cresta), escalándola por homotecia respecto al punto de la junta 1 en la cresta con el menor cociente límite / medida; una cuña que ya cumple no cambia, y el resultado dice qué límite la escaló.
- **RF-3** (ubicuo): EL SISTEMA aceptará como cuña el bloque acotado y no vacío de las dos juntas, la cara del talud y la cara superior, solo si es finito y removible hacia las caras libres según la teoría de bloques (Goodman y Shi 1985), con el criterio de OGR-CoreBlock 004.
- **RF-4** (no deseado): SI un par no forma cuña admisible, ENTONCES EL SISTEMA no le calculará FS y guardará el motivo: juntas paralelas (spec 003), ninguna traza en la cara alcanza la cresta, la línea de intersección no aflora en la cara del talud, no es removible, la grieta no la corta (RF-8), el talud no es un talud (spec 002, RF-17) o, con junta basal, lo de RF-6.
- **RF-5** (no deseado): SI ningún par forma cuña, ENTONCES EL SISTEMA dirá en la barra de estado «Wedge: no wedge is formed» / «Cuña: no se forma ninguna cuña» con el motivo más frecuente en su consejo, y la API dará la lista de motivos (la vista de cuña de la spec 010 lo repetirá en su título).
- **RF-6** (opcional): DONDE la forma sea «junta basal», EL SISTEMA formará con cada par de la spec 003 y cada orientación de la familia basal (RF-18) la mayor cuña acotada por las tres juntas, cada una desplazada paralela a sí misma, la cara del talud y la cara superior que quepa en el talud: sus vértices a no más de H por debajo de la cresta (medido en vertical, en la misma posición a lo largo de la cresta), a no más de la anchura de berma detrás de la cresta y con una extensión a lo largo de la cresta no mayor que la longitud; la mayor **de cada código** de las tres juntas que da bloque finito y removible, cada una como una cuña distinta (R03-03; antes, solo la de mayor volumen de todas). CUANDO dos códigos den la misma cuña (la basal o una junta no es cara de ella), EL SISTEMA la dará una vez, con sus códigos; si la basal no es cara, la dará sin basal (es la cuña de las dos juntas) y una sola vez aunque la den varias orientaciones basales. Con junta basal, la longitud y la anchura de berma deben darse (sin ellas la cuña crece sin límite): SI falta alguna, ENTONCES EL SISTEMA no calculará la cuña y dirá por qué. Con grieta de tracción, lo de R01-21, cuña a cuña: la mayor de cada código cuya cara del talud no corta la grieta; sin grieta, si su grieta no la alcanza y ninguna mayor del mismo código cabe ya cortada por la suya.
- **RF-6b** (ubicuo; R03-02): EL SISTEMA dará para cada código la cuña mayor con un volumen que no sea menor que el de una búsqueda con paso de 0,05° en más de un 0,1 %, con grieta y sin ella, y la misma en el determinista, la sensibilidad y el probabilístico; la búsqueda sin grieta no tardará más de 150 ms por par.
- **RF-7** (opcional): DONDE se incluyan las cuñas de encaje, EL SISTEMA aceptará cuñas que no cortan la cresta (la arista de la cara del talud con la cara superior no es parte de la cuña); si no se incluyen, tomará la mayor cuña de RF-6 que corta la cresta, y lo marcará en el resultado.
- **RF-8** (ubicuo): EL SISTEMA cortará la cuña tetraédrica, después de la longitud y antes de la anchura de berma de RF-2b (R02-29), con la grieta de tracción de la spec 002, un plano sin resistencia por el punto situado a su distancia de la cresta sobre la traza de la junta 1 en la cara superior; la aceptará solo si deja detrás el vértice trasero (juntas 1 y 2 con la cara superior) y del lado de la cara los otros tres; SI su área es menor que el área mínima con esa casilla marcada, ENTONCES EL SISTEMA calculará la cuña sin grieta, y SI no la corta así, ENTONCES no hay bloque («No se forma ningún bloque: la grieta no corta la cuña»).

Cálculo y resultados:

- **RF-9** (ubicuo): EL SISTEMA calculará el FS de cada cuña con el equilibrio de OGR-CoreBlock 006, con su peso y la resistencia de la propiedad de cada junta (OGR-CoreBlock 005), con los valores de cálculo de la norma de diseño (RF-17); las specs 007 (agua), 008 (cargas y sismo) y 009 (sostenimiento) suman sus fuerzas a ese mismo equilibrio.
- **RF-10** (ubicuo): EL SISTEMA dará de cada cuña: identificador, juntas que la forman (y la basal), código de semiespacios (con junta basal, los que dan esa cuña y su forma: las juntas 1 y 2 se cortan o no, de encaje, sin basal; R03-03), FS, modo (estable sin límite, se separa, se levanta, desliza por la junta 1, por la 2, por la basal o por la intersección de dos de ellas), volumen, peso, altura de la cuña (la de RF-2 escalada; con junta basal, la mayor distancia vertical entre la junta basal y la cresta), área de cada junta, de la cara del talud, de la cara superior y de la grieta, fuerza normal, tensión normal y resistencia al corte (kPa: τ(σn) de su propiedad con los valores de cálculo; 0 en la junta que la cuña deja) en cada junta (decisión 12), fuerza motora, fuerza resistente, presión de sostenimiento necesaria, dirección de deslizamiento (inmersión y dirección), línea de intersección de las juntas 1 y 2 (inmersión, dirección y longitud dentro de la cuña), longitud de traza (la mayor de sus trazas en la cara del talud y en la cara superior) y persistencia (la mayor distancia entre dos puntos de su cara) de cada junta, los seis ángulos entre trazas (J1/J2, J1/cresta y J2/cresta en la cara del talud y en la cara superior), la anchura de berma (la dada o, automática, la de la cuña), la retroexcavación (la distancia horizontal de la cresta al vértice más alejado detrás de ella, perpendicular a la cresta), el factor de escala y el límite que lo dio, y si es de encaje.
- **RF-11** (ubicuo): EL SISTEMA marcará como crítica la cuña de menor FS (a igualdad, la primera en el orden de los pares, de la basal y del código) y dará su FS como el FS mínimo de la rotura; la dibujará la spec 010.
- **RF-12** (ubicuo): EL SISTEMA calculará la presión de sostenimiento necesaria de cada cuña como (FS de diseño · fuerza motora − fuerza resistente) / área de la cara del talud de la cuña, y dará 0 si la cuña ya alcanza el FS de diseño o es estable sin límite (decisión 2).
- **RF-13** (ubicuo): EL SISTEMA distinguirá las cuñas infinitamente estables (ningún modo de movimiento posible, OGR-CoreBlock 006) de las que tienen FS finito, y las dará como «Stable without limit» / «Estable sin límite» en lugar de con un número (B11; spec 012).
- **RF-14** (estado): MIENTRAS alguna junta de la cuña tenga cohesión o resistencia a tracción, EL SISTEMA lo señalará en el resultado de esa cuña (B11); el sostenimiento pasivo lo señalará la spec 009.
- **RF-15** (ubicuo): EL SISTEMA calculará el mismo bloque y el mismo FS en la ventana y en la API con los mismos datos (la ventana usa la API).

Ajustes que trae esta spec (llegan de la spec 001, decisión 15 de su reevaluación del 2026-12-07):

- **RF-16** (ubicuo): EL SISTEMA tendrá en «Ajustes del proyecto > Análisis» el «Design factor of safety» / «FS de diseño» (por defecto 1), que usan la presión necesaria (RF-12) y, cuando lleguen, la optimización del sostenimiento (spec 009) y la probabilidad de rotura (spec 012); SI no es un número finito mayor que 0, ENTONCES EL SISTEMA lo marcará en el campo con el motivo y no aceptará el diálogo.
- **RF-17** (ubicuo): EL SISTEMA tendrá en «Ajustes del proyecto» la página «Design standard» / «Norma de diseño» con el editor de normas de OGR-CoreBlock 016c (las normas de OGR-CoreBlock 009, «Ninguna», por defecto, y las del Eurocódigo 7 DA1-C1, DA1-C2, DA2 y DA3, de solo lectura, y las de usuario); guardará en el proyecto la norma elegida por su nombre y sus quince coeficientes, y las de usuario; MIENTRAS la norma no sea «Ninguna», EL SISTEMA dirá en la barra de estado junto al FS mínimo que es un factor de sobredimensionamiento (OGR-CoreBlock 009, RF-14).

Junta basal y fichero (de la spec 003, decisiones 1, 3 y 14 de su reevaluación):

- **RF-18** (estado): MIENTRAS la forma sea «junta basal», EL SISTEMA mostrará en el diálogo de orientaciones de la spec 003 la familia «Basal joint set» / «Familia basal», que no se borra, ni se excluye, ni se renombra, con una orientación 40/180 con la primera propiedad por defecto; sus orientaciones se editan como las de cualquier familia y no entran en las combinaciones de la spec 003.
- **RF-19** (ubicuo): EL SISTEMA guardará los ajustes de esta spec y la familia basal en la versión 4 del formato del proyecto; SI se abre un fichero de una versión anterior, ENTONCES EL SISTEMA le dará los valores por defecto (cuña tetraédrica, sin cuñas de encaje, FS de diseño 1, norma «Ninguna», análisis de cuña activo y la familia basal por defecto) y dirá que lo convirtió.
- **RF-20** (evento; R03-02, R03-03): CUANDO se abra un proyecto con junta basal cuyo resultado de cuña calculó una versión que solo daba la mayor, EL SISTEMA dirá, en la ventana y en la API, que ahora se dan todas las cuñas de cada par y que los resultados pueden cambiar. Se reconoce por el propio resultado guardado (no lleva las combinaciones probadas), así que el formato no cambia.

## Requisitos no funcionales

Validación numérica (regla 1). Tolerancias: las cifras que imprime la fuente; las salidas del
cálculo por lotes del programa de referencia, con 15 cifras, a 1e-6 relativo.

| Caso | Fuente | Qué se compara |
|---|---|---|
| Proyecto por defecto | Programa de referencia (`04_resultados_y_salidas.md`) | Cuña de las juntas 1 y 2, limitada por la berma: FS 0,989, V 245,6 m³, W 6385,71 kN, D 4212,42 kN, R 4164,35 kN, presión necesaria 0,44 kPa; los otros cinco pares no forman cuña |
| Tutorial 1 | Programa de referencia, resultados del cálculo por lotes del tutorial 7 | Tres cuñas (1-3, 1-4, 3-4): FS 1,09639411375778 / 0,70020753820971 / 0,700207538209709, V 191,878288357813 / 418,170372062323 / 438,396449929903 m³, áreas, fuerzas, altura (20 / 9,3595 / 9,5398 m, las dos últimas limitadas por la longitud), presión necesaria 0 / 9,256 / 10,213 kPa |
| Ejemplo clásico de Hoek y Bray | Hoek y Bray (1981) vía ORWA | V 8262,8 m³; FS 1,751 (desliza por la intersección) |
| Cuña por defecto del programa de cuñas | Tutorial de sostenimiento del programa de referencia de cuñas | Talud 65/185 de 33 m, cara superior 12/185: W 80,258 MN; FS 0,9886 |
| Ejemplos de Priest (1993) | Problemas 6 y 7 del manual de verificación de cuñas | Volúmenes 45,20 y 81,74 m³ y áreas de las cuatro caras (el FS, con agua y carga, en las specs 007 y 008) |
| Cuñas de Kovari y Fritz (1976) y Kumsar et al. (2000) | Problemas 1–4 del manual de verificación | Inmersión de la intersección 35,645 / 37,852 / 40,301°; FS estáticos 1,6325, 0,7123 y 2,0203 con la geometría de su talud |
| Norma de diseño | EN 1997-1 (Frank et al. 2004), solución cerrada | Con c = 0, DA1-C2 da FS / 1,25 (tan φ / 1,25) y DA2 FS / 1,1 |
| Junta basal: la mayor de cada código (R03-02) | Búsqueda independiente con paso de 0,05° (todas las ternas de planos, volumen por Lawrence 1991, removibilidad por programación lineal) | 27 geometrías al azar: ningún código con menos del 99,9 % de su volumen |
| Junta basal: todas las cuñas (R03-03) | Programa de referencia y cálculo independiente | Menor FS 0,8666 / 0,8757 / 0,8788 (con sus volúmenes), 0,7734, 0,8219, 0,8055 y 0,5276; y 0,676, 0,588 y 1,010 en el caso en que la referencia se deja tres |
| Junta basal: las quince formas | Manual de teoría de los tipos de cuña con junta basal | Cada forma sale con algún código |
| Junta basal | Casos construidos a mano (decisión 5) | Prisma de juntas verticales sobre una basal horizontal: V = min(B, L/2)² · H, limitado por la berma y por la longitud; toda cuña cabe en el talud y llega a un límite; cuña de encaje con y sin la casilla |

- Lo que necesita agua, cargas o sismo (problemas 2, 5–7 con sus fuerzas, tutorial 3 con agua) se valida
  en las specs 007 y 008, que suman esas fuerzas.
- Rendimiento: 190 pares (20 orientaciones) de cuña tetraédrica en < 200 ms de cálculo, dentro de los
  400 ms de B2; con junta basal, los 6 pares del proyecto por defecto en < 400 ms.

## UX

Reglas: B2, B5 (FS mínimo en la barra de estado; en el título de la vista, spec 010), B6 (el motivo de
«no se forma» y de lo deshabilitado), B11 (estable sin límite; cohesión; factor de sobredimensionamiento).
Las vistas y la tabla son de la spec 010; aquí, las páginas «Cuña» y «Norma de diseño» de los ajustes,
el FS de diseño, la familia basal en el diálogo de orientaciones y la barra de estado.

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

Lista de OGR-GUI que aplica: Diálogo, Texto.

## Casos límite

- Junta casi paralela al rumbo del talud con longitud automática: cuña muy larga; con longitud dada, se escala (RF-2b).
- Traza de la junta 1 en la cara paralela a una cresta horizontal: la altura se mide en la junta 2; si tampoco, no hay cuña (RF-4).
- Cuña que se separa de las dos juntas (empuje hacia fuera, spec 007 u 008): FS 0 y modo «se separa».
- Cuña que desliza talud arriba o que pierde contacto: se calcula y se marca; el filtro de modos (spec 015) puede excluirla.
- Línea de intersección que aflora exactamente en la cresta o en el pie: tolerancia geométrica de OGR-CoreBlock 004.
- Cuña de volumen despreciable tras limitar: se calcula y se muestra; no se descarta sin decirlo.
- Talud en voladizo: la cuña se forma igual si es removible (las normales exteriores de la spec 002).
- Talud cuyas caras no forman talud (spec 002, RF-17): ninguna cuña, con ese motivo.
- Todas las cuñas estables sin límite: FS mínimo «estable sin límite».
- 100 orientaciones (4950 pares): el cálculo no bloquea más de lo que tarda; la spec 003 ya pide el progreso de las combinaciones.
- Fichero del formato 3: abre convertido (RF-19); un FS de diseño ≤ 0 o una norma con un coeficiente inválido en el fichero se rechaza por su ruta.

## Fuera de alcance

- La resistencia de las juntas, el equilibrio, la removibilidad y las normas (OGR-CoreBlock 004–006, 009).
- Agua, cargas, sismo y sostenimiento (specs 007–009); vistas, tabla y dibujo de la crítica (spec 010).
- Persistencia finita y diseño de banco (spec 013); escalado por el usuario y filtro de modos (spec 015).
- La grieta de tracción en las cuñas con junta basal (las once formas con grieta del manual de tipos): una spec posterior, con casos de validación (hecha: R01-21).
- Las roturas en las que se mueven a la vez varias de las cuñas de un par con la basal (R03-03).
- Cuñas formadas por más de tres juntas (bloques generales); el «hundimiento» por la intersección de las juntas 1 y 2 sin la basal (manual de cuñas pentaédricas, §3.2.8).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Todos los casos de la tabla de validación dentro de su tolerancia, cada uno con su test.
- [x] Demostración manual (capturas) de las páginas de ajustes y de la familia basal en los dos idiomas y los dos temas.
- [x] Lista UX marcada.

## Decisiones de la reevaluación (2026-12-08)

Clarificación contra el código de las specs 001–003, la `v0.1.1` de OGR-CoreBlock y la bibliografía.
Las preguntas 2 y 5 las contestó la propietaria; el resto son lecturas de la documentación y del
código, con la evidencia, que esta spec fija.

1. **Cuña máxima, altura y límites (RF-2, RF-2b; antes «limitada por … la anchura de berma y la
   grieta»).** La ayuda del programa de referencia dice que la longitud y la anchura de berma «limitan
   o escalan» la cuña y que, al escalar, «todas las dimensiones lineales se escalan por el mismo
   factor»; la anchura de berma es la distancia a la cresta del vértice más alejado en la cara superior
   y la longitud, la extensión de toda la cuña a lo largo de la cresta. Comprobado: el proyecto por
   defecto da 255,256 m³ sin límites y 245,604 m³ escalado por 7,5/7,597 (berma), el valor de la
   referencia; el tutorial 1 da sus tres volúmenes a 15 cifras, dos de ellos escalados por la longitud.
   El borrador hablaba de «recortar»: es escalar.
2. **Presión necesaria (RF-12; sustituye para taludes la decisión del 2026-12-06).** El criterio
   decidido el 2026-12-06 (presión pasiva normal a la cara, el de OGR-CoreBlock 006, comprobado en el
   programa de túneles) da 0,375 kPa en el proyecto por defecto, no los 0,44 de la referencia. Los
   0,44 salen de (FS de diseño · D − R) / área de la cara del talud = 48,07 / 108,40, y la misma
   relación da las presiones de las tres cuñas del tutorial 1 y del tutorial 3 con agua (inferida, la
   ayuda no la escribe). **La propietaria decidió el 2026-12-08 usar en taludes el criterio de
   taludes**; es aritmética sobre D y R del núcleo y se escribe aquí. Se avisa a OGR-CoreBlock de que el
   programa de taludes no usa su `required_pressure` (prompt en `../../Promps/`).
3. **La cuña es el bloque acotado (RF-3).** De los cuatro códigos de las dos juntas, cuatro planos en
   posición general acotan una sola celda: la cuña es la que es acotada y no vacía (en el tutorial 1 el
   par 3-4 queda debajo de la junta 3); luego la removibilidad de OGR-CoreBlock 004.
4. **Grieta (RF-8).** Su punto, su aceptación y el orden (después de los límites) son los de la ayuda
   de la referencia y de ORWA: la grieta debe cortar las tres aristas que llegan al vértice trasero; la
   anchura de berma no puede dejar la cuña más corta que la grieta (entonces no hay bloque).
5. **Junta basal y cuñas de encaje (RF-1, RF-6, RF-7, RF-18; antes dudas 1 y 3).** La documentación da
   quince formas con figuras y sin algoritmo, dos manuales en parte contradictorios sobre los modos,
   ninguna orientación basal por defecto documentada (los tutoriales instalados guardan 40/180) y
   ningún caso con resultados. **La propietaria decidió el 2026-12-08 que entren en esta spec las formas
   sin grieta**, validadas con casos construidos a mano. La cuña máxima con junta basal no está definida
   en ninguna fuente: esta spec la define como la mayor que cabe en el talud (RF-6), que coincide con la
   tetraédrica cuando la basal no forma cara y explica por qué la ayuda antigua obliga a dar longitud y
   berma («si no, las cuñas crecen sin límite»). Los modos son los de OGR-CoreBlock 006 para tres caras
   (el manual de cuñas pentaédricas), sin el «hundimiento». La grieta con junta basal queda fuera.
6. **Cuñas de encaje (RF-7).** La ayuda dice que, sin la casilla, la cuña «se escala hacia abajo hasta
   que corta la cresta», sin decir respecto a qué; OGR-CoreBlock 013 dejó el centro al programa y avisa
   de que con el centro en la cresta no hay solución. Esta spec toma la mayor cuña de RF-6 que corta la
   cresta: la misma idea (una cuña menor que llega a la cresta) sin un centro arbitrario.
7. **Agua, cargas, sismo y sostenimiento (RF-9).** Las specs 007–009 dependen de esta: aquí solo el
   peso y las juntas; los casos de validación con esas fuerzas pasan a ellas (el núcleo ya los valida).
8. **La vista de cuña (RF-5, RF-11).** Es de la spec 010, que depende de esta: hasta entonces el FS
   mínimo, el motivo de «no se forma» y el factor de sobredimensionamiento van en la barra de estado, y
   todo el resultado en la API.
9. **Retroexcavación (antes duda 4).** La distancia horizontal, perpendicular a la cresta, del vértice
   más alejado detrás de ella (la «anchura de la cuña a la cresta en la cara superior» del manual de
   persistencia); con la berma automática es también la anchura de berma de la cuña (tutorial 1).
10. **Normas de usuario (RF-17).** Se guardan en el proyecto con la elegida, para que el editor no las
    pierda; la huella del modelo solo lleva los coeficientes de la elegida.
11. **Fichero, versión 4 (RF-19).** Registrar el análisis de cuña cambia la sección `settings` (sus
    claves son las de los análisis registrados) y esta spec añade sus ajustes y la familia basal.
12. **Resistencia al corte de cada junta en kPa (RF-10; cambio del 2026-12-08, decisión de la
    propietaria).** El resultado daba la fuerza resistente de cada cara (J = τ · A · cos θ de OGR-CoreBlock
    006, kN) con la clave `strength`; los resultados por lotes de la referencia dan una tensión (tutorial 1:
    17,0934 kPa = 24,4120 · tan 35° en la junta 1 de la cuña 1, y 0 en la junta que la cuña deja). Se da
    τ(σn) de la propiedad con los valores de cálculo de la norma (OGR-CoreBlock 005 y 009), 0 en la junta
    sin contacto, con la clave `shear_strength`, la misma que la rotura plana (spec 005). Hallado al validar
    la spec 005 (regla 6).
13. **Todas las cuñas de un par con la basal (RF-6; R03-03, decisión de la propietaria del 2026-12-26; sustituye lo que
    la decisión 5 decía de cuál se toma).** Dos juntas y una basal parten el talud en varios bloques removibles, uno por
    código. Se dan todos y manda el de menor FS; se descartó dar solo el de menor FS, y dejar solo el mayor con un aviso.
    El filtro de tamaño mínimo (R01-12) se aplica a cada una: así se quitan las esquirlas. En el probabilístico, el par con
    su basal sigue siendo una combinación de cada muestra y falla una vez como mucho (spec 012, RF-11).
14. **La búsqueda es exacta, no por pasos (RF-6b; R03-02).** Sin grieta, la cuña de cada código depende solo de la
    dirección θ en que está el vértice de las tres juntas, en el plano perpendicular a la cresta. La forma del bloque
    solo cambia en los ángulos en que cuatro de los cinco planos pasan por un punto, que tienen solución cerrada (diez como
    mucho). Entre dos seguidos los vértices son lineales en la posición del vértice: el volumen es un cúbico de raíz
    cúbica cóncava (Brunn–Minkowski) y la medida que lo limita, convexa; el cociente tiene un solo máximo, que se halla
    sin riesgo de saltárselo. Con grieta el tamaño no se puede sacar por homotecia y la posición tiene dos variables: las
    rectas en que cuatro de los seis planos concurren parten el plano en celdas convexas, y en cada una se maximiza el
    mismo cúbico dentro de los límites. Se descartó la rejilla fija: la de 0,25° cumple la tolerancia en lo medido, pero
    tarda 238 ms por par, y ninguna rejilla cae en los picos, que están justo en los ángulos en que cambia la forma.
15. **La grieta que no alcanza una cuña (R01-34, R01-21) se mira cuña a cuña**: si la grieta que toca a la mayor de un
    código sin grieta no entra en ella, esa cuña se da sin grieta, a la última cifra, como antes la mayor de todas; salvo
    que otra mayor del mismo código quepa en el talud una vez cortada por su grieta: entonces es esa (R03-02, RF-2), igual
    que en la cuña de dos juntas la grieta corta antes que la berma (R02-29). Pasa en 9 de 213 códigos medidos al azar; en
    el peor, 5018 m³ en vez de 424.

## Cambio del 2026-12-11 (spec 009, su decisión 3)

La cuña se coloca a lo largo de la cresta con su **traza en la cresta** (el segmento entre las trazas de sus juntas)
centrada en el origen del talud, en lugar de su extensión; sin traza en la cresta, como antes. Ningún número de esta
spec cambia (el FS, las fuerzas, las áreas y los volúmenes no dependen de dónde está la cuña), pero sí cuántos bulones
de una malla caen sobre ella: así salen los del tutorial 4 de la referencia. Lo mismo para la cuña con junta basal.
