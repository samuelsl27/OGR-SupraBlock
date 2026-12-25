# Spec 005 — Rotura plana

> Estado: **hecha** (validada el 2026-12-08, con la `v0.1.2` de OGR-CoreBlock fijada; informe en
> `tasks.md`, T11). La propietaria dio por buena la demostración con las capturas de la página «Análisis» y
> de la barra de estado (inglés y español, tema claro y oscuro) el mismo día. Aprobada y reevaluada (2026-12-08) contra el código de
> las specs 001–004, la `v0.1.2` de OGR-CoreBlock y la bibliografía. La propietaria pidió ese día reevaluarla, redactar el plan y las
> tareas e implementarla hasta completarla; contestó la pregunta de la longitud automática (decisión 3)
> y el resto de la clarificación está en «Decisiones de la reevaluación». **Cambiada por R01-12 (2026-12-16)**: con
> el buzamiento real, una junta que buza igual o más que la cara no forma bloque plano (RF-19; Hoek y Bray 1981, cap. 7,
> ψp < ψf): antes, si buzaba menos en la sección, daba una lámina sin volumen. **Cambiada por R01-25 (2026-12-16)**: con la longitud
> automática el bloque tiene 25 m, como en el programa de referencia, y no 1 m (RF-3, RF-9, decisión 3): con una junta
> oblicua el bloque de 1 m es otro y una carga puntual entera sobre él daba un FS del lado inseguro (3,007 frente a
> 0,852 en el tutorial 1 del programa de cuñas de la referencia). Un caso por metro se da con 1 m de longitud.

> **Cambiada por R02-29 (2026-12-24)**: la grieta corta el bloque antes que la anchura de berma, no después (RF-3b, RF-4):
> si lo que queda cabe en la berma, no se mueve la junta; si no, se reducen juntas la junta y la distancia de la grieta, en
> la sección y desde la cresta, hasta que quepa. Antes el FS salía del lado inseguro (1,020 en vez de 0,984). Una grieta a
> más distancia que la berma reduce el bloque igual (decisión de la propietaria, 2026-12-25; cambia ahí la R01-34), y la
> grieta crítica (R01-35) se busca hasta el retranqueo del bloque sin berma ni, desde el 2026-12-25, el escalado del
> usuario (spec 015): el escalado se aplica después de la grieta, que corta el bloque entero.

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
| S-004 Rotura en cuña | este repositorio | blanda | `004-rotura-en-cuna` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-007 Presiones de agua sobre una junta | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio la incluye |
| C-009 Normas de diseño y coeficientes parciales | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio la incluye |
| C-012 Unidades | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |

La necesitan (dependencia dura): S-007, S-008, S-009, S-010, S-011, S-012, S-015, S-017.

Comprobación del 2026-12-08 (paso 0 de la clarificación, del plan y de las tareas), con la `v0.1.2` de
OGR-CoreBlock fijada en `pyproject.toml` e instalada desde su etiqueta:

- C-004, C-005 y C-006: **hechas** (roadmap de OGR-CoreBlock «Hecho», versión 0.1.0; la `v0.1.2` es
  posterior).
- S-002 y S-003: **hechas** (`spec/completed/`, roadmap «Hecho»).
- Blandas: S-004 **hecha** (2026-12-08): esta spec usa sus ajustes de diseño (FS de diseño y norma, RF-16
  y RF-17 de la 004) y su criterio de presión necesaria (su decisión 2). C-009 y C-012 están en la
  `v0.1.2`. C-007 también está en la etiqueta fijada (la columna «Versión» del roadmap de OGR-CoreBlock
  dice 0.2.0: la misma discrepancia que anotaron las specs 002–004); el agua la conecta la spec 007.
- **C-004 faltaba en la tabla del borrador** aunque el mapa de `../../00_ROADMAP.md` la lista como dura de
  S-005 (el bloque plano es un poliedro de OGR-CoreBlock 004); se añade y se avisa a la propietaria
  (regla 10). S-004 y C-009 no están en el mapa: se añaden aquí como blandas.

Última reevaluación: 2026-12-08 (`/sdd-clarify`, decisiones abajo).

## Contexto y objetivo

La rotura plana es el deslizamiento de un bloque sobre una única junta que aflora en la cara del
talud con un rumbo casi paralelo a ella, con superficies laterales de despegue sin resistencia y con
grieta de tracción opcional, de cualquier inclinación (no solo vertical). El planteamiento clásico es
el de Hoek y Bray (1981) y Wyllie y Mah (2004): todas las fuerzas pasan por el centro de gravedad y se
ignoran los momentos de vuelco. Esta spec define qué orientaciones dan bloque plano (spec 003, límites
laterales), cómo se construye el bloque máximo con la geometría del talud (spec 002), cómo lo limitan
la berma y la grieta, la opción de buzamiento real (bloque 3D) o aparente (bloque 2D equivalente
extruido) y los resultados. El bloque y su equilibrio no se escriben aquí: son los de OGR-CoreBlock
(poliedros, spec 004 del núcleo; resistencia con ondulación, 005; equilibrio de bloque rígido, 006;
normas, 009). El agua, las cargas, el sismo y el sostenimiento suman sus fuerzas a ese equilibrio en las
specs 007–009.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 021 y 050, la
tabla del proyecto por defecto en `04_resultados_y_salidas.md` y el diálogo de escala en
`03_dialogos_de_entrada.md`), su ayuda descargada (temas de las hipótesis del programa, los ajustes de
análisis, los ajustes de la plana, la ondulación, la grieta, la longitud y la berma), el manual de teoría
de rotura plana del programa de referencia de rotura plana (`../Referencias/Bibliografia/`), los
manuales de verificación de rotura plana y de taludes y los tutoriales instalados con sus resultados por
lotes (`../Referencias/Ejemplos/`). Ondulación: Miller (1988).

## Usuarios / actores

- Geotécnico que estudia el deslizamiento plano de un talud o un banco.
- Las specs 007–009 (agua, cargas, sismo, sostenimiento: suman sus fuerzas al equilibrio de cada bloque),
  010 (vistas y tabla), 011–015 (sensibilidad, probabilístico, banco, gráficas, filtro y escala) y 017
  (MCP y lotes).

## Historias de usuario

- H1: Como geotécnico quiero que cada junta casi paralela al talud que aflora en su cara se pruebe como plano de deslizamiento, con su FS y su modo.
- H2: Como geotécnico quiero incluir una grieta de tracción de cualquier inclinación.
- H3: Como geotécnico quiero elegir entre el bloque 3D con buzamiento real y el 2D equivalente con buzamiento aparente, para comparar con el cálculo clásico por metro.
- H4: Como geotécnico quiero que la ondulación del plano aumente la resistencia.
- H5: Como geotécnico quiero saber por qué una junta no da bloque plano.

## Requisitos funcionales (EARS)

Formación:

- **RF-1** (ubicuo): EL SISTEMA probará como plano de deslizamiento cada orientación que la spec 003 deja pasar por los límites laterales de deslizamiento de su familia (por defecto ±20° de la dirección de la cara); las que no pasan llevan el motivo de la spec 003.
- **RF-2** (no deseado): SI la junta no forma bloque, ENTONCES EL SISTEMA no le calculará FS y guardará el motivo: no aflora en la cara del talud (su buzamiento aparente en la dirección de la cara es igual o mayor que el ángulo de la cara), no corta la cara superior detrás de la cresta (su buzamiento aparente es igual o menor que el de la cara superior), la grieta no corta el bloque (RF-4), el talud no es un talud (spec 002, RF-17) o el bloque queda vacío.
- **RF-3** (ubicuo): EL SISTEMA formará el bloque plano máximo: el prisma limitado por la cara del talud, la cara superior, la junta y dos superficies laterales de despegue sin resistencia, verticales y perpendiculares a la cresta, separadas la longitud del talud y centradas en el origen; la junta, en la posición en que el vértice más bajo del bloque queda a la altura del talud H por debajo de la cresta (decisión 1). Con la longitud automática, el bloque tiene 25 m de longitud (R01-25; antes, 1 m y por metro, decisión 3).
- **RF-3b** (ubicuo): EL SISTEMA limitará el bloque plano con la anchura de berma dada: SI la retroexcavación del bloque máximo (la mayor distancia horizontal, perpendicular a la cresta, de la cresta a un vértice detrás de ella) es mayor que la berma, ENTONCES desplazará la junta paralela a sí misma hacia la cresta hasta que la retroexcavación sea la berma, y el resultado dirá que la berma lo limitó; un bloque que ya cumple no cambia. La longitud dada no escala el bloque: es su extensión (decisión 2).
- **RF-4** (ubicuo): EL SISTEMA cortará el bloque, antes que la berma (R02-29), con la grieta de tracción de la spec 002, un plano sin resistencia de cualquier orientación que pasa por el punto de la cara superior situado a su distancia de la cresta medida en horizontal y perpendicular a ella, a mitad de la longitud (decisión 4); la aceptará solo si recorta el bloque por encima del plano de deslizamiento: deja detrás algún vértice trasero (los de la junta con la cara superior detrás de la cresta) y del lado de la cara todos los vértices de la cara del talud (con la junta oblicua y buzamiento real puede recortar solo parte de la longitud, decisión 4); SI su área es menor que el área mínima con esa casilla marcada, ENTONCES EL SISTEMA calculará el bloque sin grieta, y SI no lo corta así, ENTONCES no hay bloque («No se forma ningún bloque: la grieta no corta el bloque»).
- **RF-5** (opcional): DONDE la definición de orientación sea «Use true dip» / «Buzamiento real» (por defecto), EL SISTEMA formará el bloque 3D con el buzamiento y la dirección de buzamiento de cada plano.
- **RF-6** (opcional): DONDE la definición de orientación sea «Use apparent dip» / «Buzamiento aparente», EL SISTEMA sustituirá la junta, la cara superior y la grieta por planos de su buzamiento aparente en la dirección de buzamiento de la cara del talud y esa dirección (o la opuesta, si el aparente es negativo), de modo que el bloque es la sección extruida a lo largo de la longitud: el 2D equivalente. Solo la rotura plana usa este ajuste (decisión 5).

Cálculo y resultados:

- **RF-7** (ubicuo): EL SISTEMA calculará el FS de cada bloque plano con el equilibrio de OGR-CoreBlock 006, con su peso y la resistencia de la propiedad de la junta (OGR-CoreBlock 005), con los valores de cálculo de la norma de diseño del proyecto (spec 004, RF-17); las specs 007 (agua en el plano y en la grieta, agua encharcada), 008 (cargas y sismo) y 009 (sostenimiento) suman sus fuerzas a ese mismo equilibrio, por el centro de gravedad.
- **RF-8** (ubicuo): EL SISTEMA aplicará la ondulación de la propiedad de la junta sumando σn·tan(i) a la resistencia, sea cual sea el modelo de resistencia (OGR-CoreBlock 005; Miller 1988).
- **RF-9** (ubicuo): EL SISTEMA dará de cada bloque plano: identificador, la junta que lo forma, FS, modo (estable sin límite, se separa del plano, desliza), volumen, peso, peso específico, altura del bloque (la distancia vertical de su vértice más bajo a la cresta), altura del talud, longitud del talud (la usada; 25 m con la longitud automática, R01-25), áreas de la junta, de la cara del talud, de la cara superior y de la grieta, ángulos en sección de la cara, del plano (su buzamiento aparente en la dirección de la cara), de la cara superior y de la grieta (de 0° a 180°, medido desde la horizontal hacia la cara; 0 sin grieta), dirección de deslizamiento (dirección e inmersión), ondulación, anchura de berma (la dada o, automática, la retroexcavación), retroexcavación, longitud del plano y de la grieta (la mayor distancia entre dos puntos de su cara), fuerza normal, tensión normal y resistencia al corte (kPa) en la junta, fuerzas motora y resistente, presión de sostenimiento necesaria, si la berma lo limitó y si la grieta lo corta.
- **RF-10** (ubicuo): EL SISTEMA marcará como crítico el bloque plano de menor FS (a igualdad, el de la junta de número menor) y dará su FS como el FS mínimo de la rotura; la dibujará la spec 010.
- **RF-11** (no deseado): SI el bloque se separa del plano (las fuerzas activas lo apartan de la junta: agua o cargas, specs 007 y 008), ENTONCES EL SISTEMA dará el FS de caída de OGR-CoreBlock 006 (0 sin resistencia a tracción ni sostenimiento) y el modo «se separa del plano», y no lo ocultará.
- **RF-12** (ubicuo): EL SISTEMA calculará la presión de sostenimiento necesaria como en la cuña (spec 004, RF-12): max(0, (FS de diseño · fuerza motora − fuerza resistente) / área de la cara del talud del bloque), 0 para el bloque estable sin límite.
- **RF-13** (ubicuo): EL SISTEMA distinguirá los bloques planos infinitamente estables (ningún movimiento posible, OGR-CoreBlock 006) y los dará como «Stable without limit» / «Estable sin límite»; MIENTRAS la junta tenga cohesión o resistencia a tracción, EL SISTEMA lo señalará en el resultado del bloque (B11).
- **RF-14** (no deseado): SI ninguna junta forma bloque plano, ENTONCES EL SISTEMA dirá en la barra de estado «Planar: no planar block is formed» / «Plana: no se forma ningún bloque plano» con el motivo más frecuente en su consejo, y la API dará la lista de motivos (la vista plana de la spec 010 lo repetirá en su título).
- **RF-15** (ubicuo): EL SISTEMA dará en la barra de estado el FS mínimo de la rotura plana («Planar FS: 1.213» / «FS plana: 1,213»), «estable sin límite», «(over-design factor)» / «(factor de sobredimensionamiento)» con una norma de diseño, y «(2D equivalent)» / «(2D equivalente)» con el buzamiento aparente; en su consejo, la junta del bloque crítico.
- **RF-16** (ubicuo): EL SISTEMA calculará el mismo bloque y el mismo FS en la ventana y en la API con los mismos datos (la ventana usa la API).

Ajuste que trae esta spec (llega de la spec 001, decisión 15 de su reevaluación del 2026-12-07):

- **RF-17** (ubicuo): EL SISTEMA tendrá en «Ajustes del proyecto > Análisis» la «Orientation definition» / «Definición de orientación» de la rotura plana, «Use true dip» / «Buzamiento real» (por defecto) o «Use apparent dip» / «Buzamiento aparente», deshabilitada, diciendo por qué, MIENTRAS el análisis plano no esté marcado; la API la lee y la cambia (`orientation_definition`) en un paso «Project settings».
- **RF-18** (ubicuo): EL SISTEMA guardará el ajuste de RF-17 y el análisis plano en la versión 5 del formato del proyecto; SI se abre un fichero de una versión anterior, ENTONCES EL SISTEMA le dará el buzamiento real y el análisis plano activo, y dirá que lo convirtió.

La junta tan empinada como la cara (R01-12, 2026-12-16):

- **RF-19** (no deseado): SI, con el buzamiento real, una junta buza igual o más que la cara del talud (aunque en la
  sección buce menos, por tener otra dirección), ENTONCES EL SISTEMA no formará con ella un bloque plano y guardará el
  motivo («buza X°, no menos que la cara, Y°: no aflora»). La condición de afloramiento de la rotura plana es ψp < ψf
  (Hoek y Bray 1981, cap. 7). Validado con el tutorial 2 del programa de referencia (sus 35 planas y su FS mínimo,
  0,420727); con el buzamiento aparente la junta ya es su plano en la sección y vale RF-2.

## Requisitos no funcionales

Validación numérica (regla 1). Tolerancias: las cifras que imprime la fuente; las salidas del cálculo
por lotes del programa de referencia, con 15 cifras, a 1e-6 relativo (1e-9 en la geometría).

| Caso | Fuente | Qué se compara |
|---|---|---|
| Proyecto por defecto | Programa de referencia (`04_resultados_y_salidas.md`; diálogo de escala) | Bloque de la junta 3, limitado por la berma de 7,5 m: FS 1,213, V 555,5 m³, altura 5,93 m, W 14 443,1 kN, D 7221,55 kN, R 8758,26 kN, presión necesaria 0, longitud del plano 27,67 m |
| Tutorial 1, buzamiento real | Programa de referencia, resultados del cálculo por lotes del tutorial 7 | Junta 4 (45/52) con traza inclinada en la cara: cada columna (FS 0,70020753820971, V 4091,79462268172 m³, áreas de la cara y de la cara superior, ángulo del plano 44,7857°, deslizamiento 52/45, berma y retroexcavación 14,1150 m, longitud del plano 56,0466 m, N, σn, τ, D, R, presión necesaria 27,8295 kPa) |
| Berma con traza inclinada | Programa de referencia, resultados por lotes del tutorial 5 (filas 1–3) | Berma de 10 m: V, altura, áreas de la cara y de la cara superior y longitud del plano de tres bloques muestreados (el buzamiento de la cara de cada muestra no se imprime: se deduce de su altura y se comprueban las otras cuatro columnas) |
| Buzamiento aparente | Hoek y Bray (1981), solución cerrada en sección | Tutorial 1 con buzamiento aparente: sección con el plano a 44,7857°, V = área de la sección · 50 m, FS = tan φ / tan ψp |
| Sau Mau Ping en seco | Hoek (2007), *Practical Rock Engineering*, cap. 7, como lo calcula el manual de verificación de rotura plana (problema 1) | Por metro: W 28,6278 MN y A 104,6068 m² sin grieta; con la grieta a 15,3357 m de la cresta, W 24,8439 MN y A 80,1826 m²; FS en seco con c = 0,1 MPa, φ = 35° por la fórmula cerrada de Hoek |
| Berma inclinada y grieta inclinada | Sharma, Raghuvanshi y Anbalagan (1995), manual de verificación de rotura plana (problema 2) | Los 18 pesos por metro (berma de 0° a 30°, grieta de 70° a 90°, a 15,33576 m de la cresta): de 2267,76 a 2568,90 t, ±0,005 t |
| Lakhwar en seco | Sharma, Raghuvanshi y Sahai (1993), manual de verificación de rotura plana (problema 4) | Talud 58°, plano 53°, grieta de 134° en la cresta, c = 10 t/m², φ = 40°, γ = 2,75 t/m³, H de 20 a 160 m: los 8 FS en seco y sin sismo (5,06271 … 1,18611), ±5e-6 |
| Cedar Bluff | Watts y West (1985), manuales de verificación de rotura plana (problema 8) y de taludes (plana, problema 2) | Talud 85°, H 95 ft, plano 45°, γ 0,18192 t/ft³: FS 0,364, 0,644 y 1,260 (en t y ft) |
| Resistencia a bajas tensiones con ondulación | Miller (1988), manuales de verificación de rotura plana (problema 5) y de taludes (plana, problema 1) | Los 96 FS (alturas 30/15/6/3 m, planos de 35° y 50°, curva potencial y lineales con ondulación, Barton-Bandis), ±0,001 |
| Estable sin límite | Solución cerrada | Junta horizontal con la cara superior subiendo detrás de la cresta: ningún movimiento posible |

- Lo que necesita agua, sismo o sostenimiento (Sau Mau Ping con agua y k = 0,08; Froldi 1996; Priest
  1993, grieta al 25 %; Kliche 1999, grieta al 51 % y refuerzo; Lakhwar con agua y sismo; tutoriales 3
  y 4) se valida en las specs 007, 008 y 009, que suman esas fuerzas («Recibido de la spec 005» en cada
  una).
- Rendimiento: 20 orientaciones planas en < 100 ms de cálculo, dentro de los 400 ms de B2.

## UX

Reglas: B2, B5 (FS mínimo en la barra de estado; en el título de la vista, spec 010), B6 (por qué una
junta no da bloque plano; por qué la definición de orientación está en gris), B11 (estable sin límite;
cohesión; factor de sobredimensionamiento). La definición de orientación vive en «Ajustes del proyecto >
Análisis» (decisión 15 de la reevaluación de la spec 001); su efecto se dice en la barra de estado
(«2D equivalente») y, cuando llegue, en el título de la vista plana (spec 010). Las vistas y la tabla
son de la spec 010.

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

- Plano con el mismo buzamiento aparente que la cara: no aflora; motivo «el plano no aflora en la cara».
- Plano igual de tendido o más que la cara superior: no la corta detrás de la cresta; su motivo.
- Plano casi horizontal con φ alto: FS muy alto; se da el número, no «infinito», salvo fuerza motora nula (junta horizontal: estable sin límite).
- Grieta que cae fuera del bloque (detrás de la salida del plano en la cara superior): el bloque sin grieta, y se dice (R01-34); más allá de la berma lo reduce (R02-29).
- Grieta que corta la cara del talud: no recorta de forma admitida; no hay bloque y se dice.
- Grieta de área menor que la mínima (casilla marcada): se calcula sin ella.
- Grieta en la cresta inclinada hacia el macizo (ángulo > 90° en sección, Lakhwar): admitida si deja detrás el vértice trasero.
- Grieta llena de agua que empuja más que el peso: el bloque se separa (RF-11; spec 007).
- Dirección de buzamiento del plano justo en el límite lateral: se incluye (spec 003).
- Junta de rumbo distinto del de la cara con buzamiento real: la traza en la cara es inclinada; el bloque llega a la altura H solo en un extremo de la longitud (tutorial 1).
- Buzamiento aparente con planos de dirección muy distinta de la cara: el aparente puede ser casi nulo; se calcula (los límites laterales de la spec 003 lo evitan por defecto).
- Talud en voladizo: el bloque se forma igual; toda junta que buza hacia fuera aflora.
- Talud cuyas caras no forman talud (spec 002, RF-17): ningún bloque, con ese motivo.
- Longitud automática: bloque de 25 m (R01-25; antes, por metro, decisión 3).
- Fichero del formato 4 o anterior: abre convertido (RF-18).

## Fuera de alcance

- La resistencia de las juntas, el equilibrio y las normas (OGR-CoreBlock 004–006, 009).
- Agua, cargas, sismo y sostenimiento (specs 007–009); vistas, tabla y dibujo del crítico (spec 010).
- Superficies de rotura escalonadas o curvas (OGR Slip2D).
- Momentos de vuelco del bloque plano (lo trata el vuelco, spec 006).
- El buzamiento aparente en la cuña y en el vuelco (decisión 5).
- Persistencia y banco (spec 013); escalado por el usuario y filtro de modos (spec 015).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Todos los casos de la tabla de validación dentro de su tolerancia, cada uno con su test.
- [x] Demostración manual (capturas) de la página «Análisis» y de la barra de estado con buzamiento real y aparente, en los dos idiomas y los dos temas.
- [x] Lista UX marcada.

## Decisiones de la reevaluación (2026-12-08)

Clarificación contra el código de las specs 001–004, la `v0.1.2` de OGR-CoreBlock y la bibliografía.
La pregunta 3 la contestó la propietaria; el resto son lecturas de la documentación y de los resultados
de la referencia, con la evidencia, que esta spec fija.

1. **Superficies laterales y altura (RF-3; antes duda 1).** Planos verticales perpendiculares a la
   cresta, separados la longitud, con la junta por el pie en el extremo en que queda más baja: el
   tutorial 1 (junta 45/52, cara 70/45, traza inclinada) da con esa construcción su volumen, sus áreas de
   la cara y de la cara superior, su retroexcavación y su longitud del plano a 1e-12; con planos laterales
   paralelos a la dirección de deslizamiento da 4059,9 m³ y con la junta por el pie en el otro extremo,
   10 610 m³. El bloque del proyecto por defecto, 555,5 m³ = 22,22 m² · 25 m, también.
2. **Berma (RF-3b; antes «limitado por la altura, la berma, la longitud y la grieta»).** La berma no
   escala el bloque entero como en la cuña: desplaza la junta paralela a sí misma hasta que la
   retroexcavación es la berma, y la longitud queda (el proyecto por defecto conserva sus 25 m y su altura
   pasa a 15 · 7,5 / 18,986 = 5,93 m). Comprobado en tres bloques del tutorial 5 con berma de 10 m y traza
   inclinada: volumen, áreas y longitud del plano a 1e-10. La longitud dada no limita: es la extensión.
   La ayuda dice que la longitud y la berma «limitan o escalan»: la longitud, en la plana, siempre la
   fija.
3. **Longitud automática (RF-3).** Con la junta paralela a la cresta el bloque máximo no tiene fin, y
   ninguna fuente dice qué hace la referencia. **La propietaria decidió el 2026-12-08 calcularlo por
   metro** (1 m de longitud, en buzamiento real y aparente), como el cálculo clásico en sección; el FS no
   cambia y el resultado dice que es por metro.
4. **Grieta (RF-4; antes duda 3).** La distancia a la cresta de la spec 002 se mide en la plana en
   horizontal y perpendicular a la cresta, como en la teoría de rotura plana de la referencia (el punto
   de la grieta en la cara superior es C = B + (T, T tan ψs)): los 18 pesos de Sharma et al. (1995), con
   berma de hasta 30°, salen exactos así y no medida a lo largo de la cara superior (hasta 5 % menos). La
   grieta de 134° de Lakhwar (inclinada hacia el macizo) se admite: da los 8 FS en seco. Su punto, a mitad
   de la longitud (donde se centra el bloque). Su aceptación es la de la cuña (spec 004, RF-8) en sección;
   en 3D, con la junta oblicua, la traza de la junta en la cara superior se acerca a la cresta a lo largo
   de la longitud (y puede llegar a ella), y una grieta recorta solo la parte en que el bloque llega más
   atrás que ella: se admite si quita algún vértice trasero y no corta la cara del talud (hallado en la
   implementación, 2026-12-08, con un caso de 20 orientaciones).
5. **Buzamiento aparente solo en la plana (RF-6; antes duda 2).** La ayuda lo presenta para el «análisis
   plano 3D» («permite definir cada superficie por buzamiento y dirección»); la cuña necesita las tres
   dimensiones y el vuelco ya es una sección (spec 006). Los planos se proyectan en la dirección de
   buzamiento de la cara, como dice la ayuda.
6. **Agua, cargas, sismo y sostenimiento (RF-7, RF-11).** Como en la cuña (spec 004, decisión 7): las
   specs 007–009 dependen de esta; aquí solo el peso y la junta, y la entrada de fuerzas activas para
   ellas. Los casos de validación con esas fuerzas pasan a ellas. El borrador decía «FS 0» al separarse:
   es el FS de caída del núcleo, que es 0 sin tracción ni sostenimiento.
7. **Tabla de validación (antes duda 4).** Los casos 2 a 4 del manual de verificación de rotura plana
   no se leen de figuras: el manual imprime tablas (pesos a 0,01 t, FS a 6 cifras); se comparan a esas
   cifras. El caso de Sau Mau Ping con grieta y agua al 90 % (el «c = 0,01» del manual) es de la spec
   007: aquí, su geometría en seco, que coincide con la del manual a sus cifras.
8. **Resultados que se dan (RF-9).** Las columnas del cálculo por lotes de la referencia: la «longitud
   del plano» es la mayor distancia entre dos puntos de su cara (56,0466 m en el tutorial 1, 27,67 m en el
   proyecto por defecto, el «Maximum persistence» de su diálogo de escala), no la longitud en sección; la
   resistencia al corte es una tensión (kPa: 45,7237 en el tutorial 1).
9. **Norma de diseño y FS de diseño (RF-7, RF-12).** Los de la spec 004 (sus RF-16 y RF-17), que son de
   todo el proyecto: la plana divide la resistencia y el peso como la cuña, y su presión necesaria es la
   de taludes (27,8295 kPa en el tutorial 1 = (75 226,73 − 52 674,32) / 810,377).
10. **La vista plana (RF-14, RF-15).** Es de la spec 010, que depende de esta: hasta entonces el FS
    mínimo, el motivo de «no se forma», el factor de sobredimensionamiento y el «2D equivalente» van en
    la barra de estado, y todo el resultado en la API.
11. **Fichero, versión 5 (RF-18).** Registrar el análisis plano cambia la sección `settings` (sus claves
    son las de los análisis registrados) y esta spec añade la definición de orientación.

## Recibido de la spec 002 (2026-12-08)

Decisión de la propietaria al reevaluar la 002: lo que solo se comprueba con un bloque pasa aquí. Queda
integrado en los RF de esta spec (2026-12-08):

- La longitud y la anchura de berma dadas limitan el tamaño del bloque plano; si ya es menor, no lo
  cambian: RF-3 y RF-3b; validación con el proyecto por defecto.
- La grieta: plano sin resistencia que solo recorta y puede recibir agua; nunca junta; con área menor
  que la mínima (casilla marcada) se calcula sin ella; si no recorta de forma admitida, «No se forma
  ningún bloque: la grieta no corta el bloque»: RF-4; la distancia a la cresta, decisión 4.
- Las hojas de cálculo de verificación de rotura plana de la referencia: la de Miller (FS frente a
  altura y resistencia) está en la tabla de validación.
