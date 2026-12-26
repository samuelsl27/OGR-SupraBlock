# Spec 006 — Rotura por vuelco

> Estado: **hecha** (validada el 2026-12-09, con la `v0.1.2` de OGR-CoreBlock fijada; informe en `tasks.md`,
> T11). La propietaria dio por buena la demostración con las capturas de la página «Vuelco» y de la barra de
> estado (inglés y español, tema claro y oscuro) el 2026-12-10. Aprobada y reevaluada (2026-12-09) contra el código de las specs 001–005, la `v0.1.2` de
> OGR-CoreBlock y la bibliografía. La propietaria pidió ese día reevaluarla, redactar el plan y las tareas
> e implementarla hasta completarla. Contestó dos veces la pregunta del vuelco con flexión: primero pidió
> seguir investigando y, a la vista de lo averiguado, decidió llevarlo a una spec aparte (decisión 1). El
> resto de la clarificación está en «Decisiones de la reevaluación». **Cambiada por R01-25 (2026-12-16)**: con la longitud automática
> el talud tiene 25 m (RF-16): las cargas y los bulones se reparten en esa longitud y los volúmenes y pesos totales son
> los de 25 m; las fuerzas por bloque siguen por metro. **Cambiada por R01-28 (2026-12-18)**: cuando el FS de una junta
> es el límite inferior (0,1), la fila guarda qué bloque falla, en qué modo y por qué (`lower_limit`: el agua lo levanta
> de su base, otras fuerzas lo levantan o no se sostiene con sus resistencias por 10), y los detalles, el informe y la
> ayuda de la barra lo dicen. Ningún FS cambia; el fichero no cambia. **Cambiada por R02-05 (2026-12-22)**: con una
> anchura de berma dada, los bloques paran detrás del primero cuya esquina trasera del techo está a esa distancia de la
> cresta, en línea recta, y no del primero cuya junta corta la superficie a ella (RF-9 y decisión 4): en algunos taludes
> hay un bloque más, como en la referencia. El fichero no cambia. **Cambiada por R03-01 (2026-12-26)**: la anchura de
> berma dada solo corta en columnas cuya junta trasera sale detrás de la cresta (RF-9 y decisión 4). Con la cara
> empinada, la regla de R02-05 dejaba fuera columnas de la cara y daba un FS alto, del lado inseguro (1,223 en vez de
> 0,605 en el tutorial 4 con la cara a 85°). El fichero no cambia.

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
| S-002 Geometría del talud | este repositorio | **dura** | `002-geometria-del-talud` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-003 Familias de juntas | este repositorio | **dura** | `003-familias-de-juntas` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-004 Rotura en cuña | este repositorio | blanda | `004-rotura-en-cuna` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-009 Normas de diseño y coeficientes parciales | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio la incluye |
| C-008 Sostenimiento: bulones, gunita y presión | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.2.0` o posterior |

La necesitan (dependencia dura): S-007, S-008, S-009, S-011, S-012, S-017, S-018.

Comprobación del 2026-12-09 (paso 0 de la clarificación, del plan y de las tareas), con la `v0.1.2` de
OGR-CoreBlock fijada en `pyproject.toml` e instalada desde su etiqueta:

- C-005: **hecha** (roadmap de OGR-CoreBlock «Hecho», versión 0.1.0; la `v0.1.2` es posterior).
- S-002 y S-003: **hechas** (`spec/completed/`, roadmap «Hecho»).
- Blandas: S-004 **hecha** (la norma de diseño y el FS de diseño del proyecto, sus RF-16 y RF-17, valen
  también para el vuelco) y C-009 en la etiqueta fijada; se usan desde el principio (no estaban en la tabla
  del borrador: se añaden). C-008 también está en la etiqueta fijada; los bulones los conecta la spec 009
  (decisión 8).

Última reevaluación: 2026-12-09 (`/sdd-clarify`, decisiones abajo).

## Contexto y objetivo

El vuelco aparece cuando una familia de juntas buza contra el talud con fuerte inclinación: la roca
queda dividida en columnas que pueden volcar o deslizar. Es lo propio de un talud y no del núcleo común:
OGR-CoreBlock da la resistencia de las juntas (spec 005 del núcleo) y las normas (009), y esta spec
define la generación de los bloques, el equilibrio bloque a bloque y el FS con el **vuelco de bloques**
de Goodman y Bray (1976): bloques rectangulares sobre una base escalonada; de arriba abajo cada bloque
es estable, vuelca o desliza, y transmite al de abajo una fuerza normal y una de corte; la estabilidad
del conjunto depende del bloque del pie. El análisis es una sección por metro de talud, extruida a lo
largo de su longitud. El FS es el factor de reducción de la resistencia de las juntas que lleva el
bloque del pie al equilibrio límite (Alejano y Alonso 2005).

El vuelco con flexión de Amini, Majdi y Veshadi (2012) va en su propia spec (018, decisión 1). El agua,
las cargas, el sismo y el sostenimiento suman sus fuerzas al equilibrio de cada bloque en las specs
007–009, por la entrada de fuerzas externas que trae esta (decisión 8).

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 024, 050,
085, 140, 141; la tabla del proyecto por defecto en `04_resultados_y_salidas.md`), su ayuda descargada
(«Block Generation», «Slope Geometry», «Point of Force Application», «Program Assumptions»), su manual
de teoría del vuelco de bloques, su manual de verificación de vuelco, los modelos de verificación
instalados y los resultados por lotes del tutorial 7 (`../Referencias/Ejemplos/`). Fuentes científicas:
Goodman y Bray (1976); Hoek y Bray (1981, cap. 10); Wyllie y Mah (2004, cap. 9); Alejano y Alonso
(2005).

## Usuarios / actores

- Geotécnico que estudia el vuelco en taludes de pizarras, esquistos o estratos verticales.
- Las specs 007–009 (agua, cargas, sismo, sostenimiento: suman sus fuerzas al equilibrio de cada
  bloque), 010 (vistas, tabla y detalle de bloques), 011–015 (sensibilidad, probabilístico, banco,
  gráficas, filtro) y 017 (MCP y lotes).

## Historias de usuario

- H1: Como geotécnico quiero que el programa genere los bloques de vuelco con el espaciado de la familia y me diga qué hace cada bloque (estable, vuelca, desliza).
- H2: Como geotécnico quiero elegir entre generar los bloques por área igual o como Goodman y Bray.
- H3: Como geotécnico quiero tener en la API la geometría de los bloques y la línea de empuje para dibujarlas en una sección acotada.
- H4: Como geotécnico quiero saber por qué una junta no da bloques de vuelco.

## Requisitos funcionales (EARS)

Ajuste:

- **RF-1** (ubicuo): EL SISTEMA tendrá en «Ajustes del proyecto > Vuelco» la generación de bloques «Equal area» / «Igual área» (por defecto; la traducción que ya usa OGR-CoreBlock) o «Goodman and Bray» / «Goodman y Bray», deshabilitada, diciendo por qué, MIENTRAS el análisis de vuelco no esté marcado; la API la lee y la cambia (`block_generation`) en un paso «Project settings».
- **RF-2** (ubicuo): EL SISTEMA guardará el ajuste de RF-1 y el análisis de vuelco en la versión 6 del formato del proyecto; SI se abre un fichero de una versión anterior, ENTONCES EL SISTEMA le dará el área igual y el análisis de vuelco activo, y dirá que lo convirtió.

Formación:

- **RF-3** (ubicuo): EL SISTEMA probará el vuelco con cada orientación que la spec 003 deja pasar por los límites laterales de vuelco de su familia (por defecto ±30° de la dirección opuesta a la cara); las que no pasan llevan el motivo de la spec 003.
- **RF-4** (ubicuo): EL SISTEMA trabajará en la sección vertical en la dirección en que mira el talud, con el ángulo de la cara y el de la cara superior en sección de la spec 002, la altura del talud, la inclinación general de la base de la spec 002 y la base de los bloques perpendicular a la junta, con el buzamiento real de la junta (α = 90° − buzamiento; decisión 2).
- **RF-5** (no deseado): SI la cara no es más inclinada que la base general, o la base de los bloques es más inclinada que la base general (cambio del 2026-12-11, spec 008, su RF-18: igual de inclinada es un escalón nulo, que el manual de teoría de la referencia admite y su problema de vuelco 12 usa; antes «no es menos inclinada»), o la cara superior no es menos inclinada que la base general, o la cara superior buza hacia el macizo tanto o más que la junta, o la cara vuela por encima de la normal a la junta, ENTONCES EL SISTEMA no generará bloques para esa junta y guardará el motivo con los ángulos que lo causan, en ese orden.
- **RF-6** (ubicuo): EL SISTEMA generará bloques rectangulares de ancho igual al espaciado de la familia, con la base perpendicular a la junta, cuyas esquinas inferiores del lado de la cara están sobre la línea de la base general que sale del pie (escalón b = espaciado · tan(base general − α)), desde el pie hacia el macizo hasta que la altura se anula.
- **RF-7** (opcional): DONDE la generación sea por área igual, EL SISTEMA dará a cada bloque la altura con la que su cara superior corta la superficie del talud (la cara o, pasada la cresta, la cara superior) en la mitad de su ancho, de modo que el área de los bloques es la de la sección entre la superficie y la base escalonada (decisión 3).
- **RF-8** (opcional): DONDE la generación sea de Goodman y Bray, EL SISTEMA dará al primer bloque la altura a₁ − b, sumará a₁ − b a cada bloque hasta el que contiene la cresta y restará a₂ + b a cada uno de los de detrás, con a₁ = espaciado · tan(cara − α) y a₂ = espaciado · tan(α − cara superior) (Goodman y Bray 1976; decisión 3).
- **RF-9** (ubicuo): EL SISTEMA, con una anchura de berma dada, dejará de generar bloques detrás del primero cuya junta trasera corta la superficie detrás de la cresta (R03-01) y cuya esquina trasera del techo (la del lado del macizo) está detrás de la cresta y a esa distancia de ella o más, en línea recta (R02-05); con la anchura automática, genera todos (decisión 4).
- **RF-10** (ubicuo): EL SISTEMA clasificará cada bloque como «individual» si no toca a ninguno de sus vecinos (su altura no pasa del escalón y la del de abajo tampoco), «del pie» si es el más bajo de un grupo de bloques en contacto y «del grupo» en otro caso.

Equilibrio y FS:

- **RF-11** (ubicuo): EL SISTEMA resolverá el equilibrio de cada grupo de arriba abajo como Goodman y Bray (1976): para cada bloque, la fuerza normal que necesita del bloque de abajo para no volcar (momentos respecto a su esquina inferior del lado de la cara) y para no deslizar (fuerzas en la base y en la junta), con la resistencia de las juntas completamente movilizada y dividida por el factor F; el bloque es estable si ninguna es positiva (transmite 0), vuelca si la de vuelco es la mayor y desliza si lo es la de deslizamiento; la mayor positiva pasa al bloque de abajo con su corte.
- **RF-12** (ubicuo): EL SISTEMA aplicará la fuerza que transmite un bloque que vuelca en lo alto del contacto con el de abajo, y la de un bloque que desliza a 0,75 de esa altura medida desde la base del de abajo (la relación del punto de aplicación de la referencia; la spec 008 la hará editable, decisión 6).
- **RF-13** (ubicuo): EL SISTEMA usará como resistencia de las caras entre bloques la propiedad de la orientación de vuelco y como resistencia de la base la «propiedad de la base» de su familia, con su modelo de OGR-CoreBlock 005, su ondulación y, en la base, su resistencia a tracción (repartida en triángulo, Alejano y Alonso 2005), todas divididas por F; con los valores de cálculo de la norma de diseño del proyecto (spec 004, RF-17) y el peso de cálculo.
- **RF-14** (ubicuo): EL SISTEMA dará como FS de un grupo el menor F con el que el bloque del pie necesita fuerza para no volcar o no deslizar, y como FS de un bloque individual el de su vuelco o deslizamiento solo; el FS de la orientación es el menor de todos, entre 0,1 y 25, y dirá si quedó en uno de esos límites (decisión 5).
- **RF-15** (ubicuo): EL SISTEMA tendrá una entrada de fuerzas externas por bloque (fuerza en la sección y punto de aplicación) que suma al equilibrio de fuerzas y de momentos de cada bloque, para las specs 007–009 (decisión 8).

Resultados:

- **RF-16** (ubicuo): EL SISTEMA dará de cada orientación de vuelco: identificador, junta, FS, si quedó en un límite, generación, espaciado, buzamiento de la junta, ángulos en sección de la base de los bloques, de la cara y de la cara superior, inclinación de la base general, escalón, altura del talud, peso específico, longitud (la dada; 25 m con la longitud automática, R01-25), número de bloques, el del pie y el de la cresta, si la berma lo limitó, volúmenes de los bloques que deslizan, que vuelcan, estables y que fallan, volumen total, peso total y peso de lo que falla.
- **RF-17** (ubicuo): EL SISTEMA dará de cada bloque, contado desde el pie: tipo, altura, área de su sección, peso por metro, modo en el estado límite, fuerzas normales necesarias por vuelco y por deslizamiento, fuerza normal transmitida al bloque de abajo, altura y posición relativa del punto de aplicación de la fuerza del bloque de arriba, corte en la junta de abajo, fuerzas normal y de corte en la base, si la base trabaja a tracción, y sus cuatro esquinas en la sección (decisión 7).
- **RF-18** (ubicuo): EL SISTEMA dará la línea de empuje (los puntos de aplicación de las fuerzas entre bloques en la sección) para dibujarla en la sección 2D (spec 010).
- **RF-19** (ubicuo): EL SISTEMA marcará como crítica la orientación de menor FS (a igualdad, la de la junta de número menor) y dará su FS como el FS mínimo del vuelco.
- **RF-20** (no deseado): SI ninguna junta forma bloques de vuelco, ENTONCES EL SISTEMA dirá en la barra de estado «Toppling: no toppling block is formed» / «Vuelco: no se forma ningún bloque de vuelco» con el motivo más frecuente en su consejo, y la API dará la lista de motivos.
- **RF-21** (ubicuo): EL SISTEMA dará en la barra de estado el FS mínimo del vuelco («Toppling FS: 0.850» / «FS vuelco: 0.850», con el punto decimal de los números de OGR-GUI), con «≥» o «≤» si quedó en un límite y «(over-design factor)» / «(factor de sobredimensionamiento)» con una norma de diseño; en su consejo, la junta crítica y cuántos bloques vuelcan, deslizan y quedan estables.
- **RF-22** (ubicuo): EL SISTEMA calculará el mismo resultado en la ventana y en la API con los mismos datos (la ventana usa la API).

## Requisitos no funcionales

Validación numérica (regla 1). Tolerancias: las cifras que imprime la fuente; las salidas del cálculo
por lotes del programa de referencia, con 15 cifras, a 1e-9 relativo en la geometría y a 1e-6 en el FS.

| Caso | Fuente | Qué se compara |
|---|---|---|
| Tutorial 1 | Programa de referencia, resultados del cálculo por lotes del tutorial 7 | Junta 2 (65/220), espaciado 2 m, base 42°, juntas φ 35° y base c 5 kPa, φ 32°, ondulación 2°: FS 0,722227901726882; volúmenes que deslizan 100, que vuelcan 7563,55557218213, estables 832,604458031068, que fallan 7663,55557218213 y total 8496,1600302132 m³; pesos total 220 900,160785543 y que falla 199 252,444876735 kN |
| Proyecto por defecto | Programa de referencia (`04_resultados_y_salidas.md`) | Junta 4: FS 0,85 |
| Ejemplo 1 de Goodman y Bray (16 bloques) | Goodman y Bray (1976), con la generación de Goodman y Bray (problema de vuelco n.º 1 del manual de verificación de taludes) | FS 1,00 / 1,00 / 1,02 / 1,23 con φ 38,15° / 33,02° / 38,66° / 38,66° y la fuerza en el pie de 0,5 / 2013 / 0,5 / 2013 kN/m (por la entrada de RF-15) |
| Ejemplo 2 de Goodman y Bray | Goodman y Bray (1976), modificado (problema n.º 2) | 14 bloques con el primero suelto: FS 0,79; 13 bloques (espaciado 10,4 m): 0,99 |
| Talud de Alejano y Alonso | Alejano y Alonso (2005) (problema n.º 3) | FS 0,91 |
| Talud escarpado; bloques que deslizan | Problemas n.º 4 y 5 | FS 0,59 y 1,59 |
| Barton-Bandis | Problema n.º 6 | FS 1,34 / 0,79 / 0,51 |
| Mohr-Coulomb con cohesión | Problema n.º 9 | FS 1,259 / 1,118 / 1,123 / 0,618 / 0,167 (a ±0,0005) |

- Los modelos de verificación instalados (`../Referencias/Ejemplos/`) dan la geometría exacta de cada caso;
  los tests la copian en números (regla 9).
- Lo que necesita cargas, sismo, agua o bulones (problemas n.º 7, 8, 10, 11 y 12; tutoriales 3 y 4) se
  valida en las specs 007, 008 y 009 («Recibido de la spec 006» en cada una).
- Rendimiento: el proyecto por defecto y el tutorial 1 en < 50 ms; 10 orientaciones de 40 bloques con
  Mohr-Coulomb en < 400 ms (B2; decisión 9).

## UX

Reglas: B2, B5 (FS mínimo en la barra de estado), B6 (la condición geométrica que falla; el desplegable
en gris con su porqué), B9 (un paso por diálogo), B11 (FS en un límite). Las vistas, la tabla, el detalle
de los bloques y los colores de los modos son de la spec 010 (decisión 7).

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

Lista de OGR-GUI que aplica: Diálogo (página «Vuelco»), Barra de estado, Texto. Los colores de los modos y
las vistas no son de esta spec (decisión 7): la página y la barra de estado no traen colores nuevos.

## Casos límite

- Espaciado mayor que la altura del talud: pocos bloques o uno; un bloque suelto se analiza como individual.
- Primer bloque más bajo que el escalón: individual; el pie del grupo es el siguiente (ejemplo 2 de Goodman y Bray).
- Todos los bloques estables hasta F = 25: FS «≥ 25» (decisión 5).
- Bloque que necesita tracción en la base: «tracción en la base» en su detalle.
- Generación de Goodman y Bray con saltos del FS al variar el espaciado: es del método; no es un error.
- Juntas de vuelco verticales (buzamiento 90°): base de los bloques horizontal; válido si se cumplen las condiciones de RF-5.
- Cara superior que buza hacia el macizo (negativa en sección): válida mientras buce menos que la junta.
- Talud en voladizo: válido mientras la cara no pase de la normal a la junta (RF-5).
- Berma estrecha y cara empinada: se generan todos los bloques que nacen en la cara (R03-01).
- Junta con cohesión: el FS es el primer F en que falla el pie, aunque al seguir subiendo F vuelva a sostenerse un momento (decisión 5).
- Longitud automática: 25 m de talud (R01-25; antes, volúmenes y pesos por metro, como la plana).
- Talud que no es talud (spec 002, RF-17): ninguna junta forma bloques, con ese motivo.
- Fichero del formato 5 o anterior: abre convertido (RF-2).

## Fuera de alcance

- El vuelco con flexión (Amini, Majdi y Veshadi 2012), su modelo, la resistencia de la roca intacta y las relaciones de corte y flexión del punto de aplicación: spec 018 (decisión 1).
- Agua (007), cargas, sismo, vuelco talud arriba y el punto de aplicación editable (008), bulones y «Los bulones internos actúan como par» (009).
- Vistas 2D y 3D, tabla, «Detalle de los bloques de vuelco» con su exportación, y colores de los modos (010).
- Vuelco flexural puro sin juntas transversales (Aydan y Kawamoto 1992) y vuelco secundario.
- Vuelco en 3D de bloques no prismáticos; elementos distintos o finitos (otros programas).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Todos los casos de la tabla de validación dentro de su tolerancia, cada uno con su test.
- [x] Demostración manual (capturas) de la página «Vuelco» y de la barra de estado con las dos generaciones, en los dos idiomas y los dos temas.
- [x] Lista UX marcada.

## Decisiones de la reevaluación (2026-12-09)

Clarificación contra el código de las specs 001–005, la `v0.1.2` de OGR-CoreBlock y la bibliografía. La
decisión 1 la tomó la propietaria; el resto son lecturas de la documentación y de los resultados de la
referencia, con la evidencia, que esta spec fija.

1. **Vuelco con flexión fuera, a la spec 018 (antes RF-1, RF-2, RF-7, RF-9 y duda 4; decisión de la
   propietaria, 2026-12-09).** Con el manual de teoría de la referencia no se reproducen sus casos de
   verificación de flexión (384 variantes de lo que el manual deja abierto: qué bloques son de cada tipo,
   dónde actúa la fuerza en el bloque que flecta, qué corte entra en el momento…; el mejor error medio es
   de 0,15 en FS). Con el artículo de Amini et al. (2012) se reproducen, a sus 3 decimales, las fuerzas de
   vuelco, deslizamiento y flexión de casi todas las columnas de su tabla 1 (columna de arriba de tipo
   bloque, λ = 1), pero no los modos combinados de vuelco y deslizamiento (sus ecuaciones 6.1 y 6.2, de
   Aydan et al. 1989, que no está en `../Referencias/`) ni el FS publicado (2,6037). La propietaria
   decidió llevar la flexión a una spec propia, que se retoma con esa fuente. Sin un segundo modelo, el
   desplegable «Modelo de vuelco» no haría nada (regla 7): llega con la 018.
2. **Sección y buzamiento real (RF-4).** Los volúmenes del tutorial 1 (junta 65/220, cara 70/45) salen a
   1e-15 con α = 90° − 65° (el buzamiento real) y no con el aparente (64,92°): el bloque del pie mide
   exactamente 1 m (a₁/2 con a₁ = 2 · tan 45°) y su volumen, 100 m³ = 2 m² · 50 m. Las caras, en sección
   (spec 002). El análisis es por metro (ayuda, «Program Assumptions») y los volúmenes y pesos se dan por
   la longitud del talud.
3. **Generación (RF-6–RF-8; antes RF-3–RF-5).** Por área igual, cada bloque corta la superficie en la
   mitad de su ancho, también pasada la cresta: el área de los bloques del tutorial 1, 169,923200604264 m²,
   sale así a 1e-15 y no con la recurrencia del manual de teoría desde el bloque de la cresta (168,84). Con
   Goodman y Bray, la recurrencia del artículo, con el bloque de la cresta el que la contiene: el ejemplo 1
   da sus 16 bloques (3,99 … 39,92 … 4,56) y FS 1,0001, y el ejemplo 2, 14 bloques con espaciado 10 m (FS
   0,785) y 13 con 10,4 m (FS 0,994), como la referencia; con la regla del manual («punto medio de la cara
   superior por debajo de la altura») el ejemplo 2 daría 13 bloques con 10 m.
4. **Berma (RF-9).** La ayuda: «el número de bloques se trunca para aproximar la anchura de berma; la real
   es mayor o igual que la dada», medida en horizontal desde la cresta. Se deja de generar tras el primer
   bloque cuya junta del lado del macizo corta la cara superior a esa distancia o más. El proyecto por
   defecto (berma 7,5 m) da 9 de sus 11 bloques y el mismo FS 0,85; ningún caso publicado fija más.
   **Cambiada por R02-05 (2026-12-22)**: la distancia que tiene que llegar a la anchura dada es la recta de la
   cresta a la esquina trasera del techo del bloque, más corta que la de la superficie en su junta. Da el número de
   bloques de la referencia en los 47 vuelcos con berma comparados (anchuras de 6 a 25 m, espaciados de 2,4 a 5 m,
   cara superior de hasta 10°); la de antes fallaba en tres. Medida en horizontal, como dice la ayuda, acierta los
   mismos 47, pero la desmienten 17 de 6500 muestras probabilísticas; la recta, una, que no explica ninguna regla.
   **Cambiada por R03-01 (2026-12-26)**: solo cuentan los bloques cuya junta trasera corta la superficie detrás de la
   cresta. Con la cara empinada, la esquina de un bloque del pie está detrás de la cresta en planta y muy por debajo de
   ella, y la generación paraba allí: con el tutorial 4 y berma de 8 m, 5, 2, 1 y 1 bloques con la cara a 80, 82, 85 y
   88°. La referencia da cinco en los cuatro, con los mismos FS y volúmenes que la regla corregida.
5. **FS (RF-14; antes RF-11 y duda 2).** Se conservan los límites de la referencia, 0,1 y 25 (el tutorial
   6 da 0,1 en sus muestras), y el resultado dice si el FS quedó en uno («≥ 25», «≤ 0,1»: B11). Con juntas
   cohesivas el equilibrio del pie es discontinuo en F (la cohesión de un contacto aparece cuando su fuerza
   pasa de 0): el FS es el **primer** F en que falla el pie, que da el 0,618 del problema 9d (la raíz
   siguiente, 0,627, no); con juntas sin cohesión es la raíz. Para que el problema 9e salga (0,167 y no
   0,139), la resistencia al corte de Mohr-Coulomb sigue su recta bajo tracción hasta anularse, c·A + N tan φ
   ≥ 0: es la «función de corte» del manual de teoría de la referencia con su restricción S ≥ 0 (su ecuación
   9); con N < 0 el núcleo (OGR-CoreBlock 005) daría 0 y perdería la cohesión. Los otros modelos no dan
   resistencia a tracción. La tracción de la base también se divide por F, como la cohesión (reducción de
   corte y tracción de Alejano y Alonso 2005; ningún caso publicado tiene tracción en la base).
6. **Punto de aplicación (RF-12; antes RF-10 y duda 3).** La ayuda actual de la referencia sustituye la
   regla del manual de teoría («altura del escalón y un tercio de la junta») por la relación 0,75 de la
   altura de la junta con el bloque de arriba cuando este desliza; se usa esa. El diálogo para cambiarla
   ya está en la spec 008 (su RF-12) y llega con ella; aquí, sin diálogo, no hay ajuste que no haga nada
   (regla 7). Las relaciones de corte y flexión son de la 018.
7. **Resultados y detalle (RF-16–RF-18; antes RF-16–RF-18).** Las columnas del cálculo por lotes de la
   referencia más el detalle por bloque. Las fuerzas del detalle son por metro de talud; los volúmenes y
   los pesos de la orientación, por su longitud. La tabla «Detalle de los bloques de vuelco», su
   exportación a CSV y Excel y los colores de los modos son de la spec 010, que dibuja y tabula; aquí,
   todo en la API.
8. **Agua, cargas, sismo y sostenimiento (antes RF-12, RF-14 y RF-15).** Como en la cuña y la plana:
   las specs 007–009 dependen de esta; aquí, el peso y las juntas, y la entrada de fuerzas externas por
   bloque con su punto (RF-15), con la que ya se validan los ejemplos 1b y 1d de Goodman y Bray (la fuerza
   en el pie). El vuelco talud arriba solo aparece con fuerzas externas y su único caso necesita la
   presión de 500 kPa de la spec 008: va allí. «Los bulones internos actúan como par» no hace nada sin
   bulones: va a la 009.
9. **Rendimiento.** El borrador pedía 100 bloques por orientación y 10 orientaciones en < 100 ms; el
   equilibrio va bloque a bloque y el FS es una búsqueda (con los saltos de la cohesión, decisión 5): se
   fija lo que cabe en los 400 ms de B2 con orientaciones reales (decenas de bloques).
10. **Fichero, versión 6 (RF-2).** Registrar el análisis de vuelco cambia la sección `settings` (sus
    claves son las de los análisis registrados) y esta spec añade la generación de bloques.
11. **Un análisis más no rompe lo que había (hallado en la implementación, 2026-12-09).** Con tres
    análisis, el orden del registro dependía de qué módulo se importaba primero (vuelco, cuña, plana); el
    anfitrión del cálculo (spec 001) guarda ahora el orden del flujo de trabajo, cuña, plana y vuelco, entre
    los que registra. Y unos valores por defecto del usuario guardados antes de esta versión (sin el vuelco
    en sus análisis) se descartaban enteros al no leerse: ahora cada grupo guardado completa con los valores
    de fábrica lo que le falta, y el vuelco llega activo.

## Recibido de la spec 002 (2026-12-08)

Decisión de la propietaria al reevaluar la 002. Queda integrado (2026-12-09):

- SI la geometría no cumple las condiciones del vuelco, se calculan la cuña y la plana, y el vuelco dice
  qué condición falla: RF-5 (y su motivo en la barra de estado, RF-20; la vista es de la 010).
- La resistencia interna de la roca para el vuelco por flexión, en «Talud > Propiedades…»: pasa a la
  spec 018 con la flexión (decisión 1).
