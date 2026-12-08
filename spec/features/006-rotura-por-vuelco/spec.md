# Spec 006 — Rotura por vuelco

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

Fase 4 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-005 Resistencia de juntas | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| S-002 Geometría del talud | este repositorio | **dura** | `002-geometria-del-talud` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-003 Familias de juntas | este repositorio | **dura** | `003-familias-de-juntas` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-008 Sostenimiento: bulones, gunita y presión | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.2.0` o posterior |

La necesitan (dependencia dura): S-007, S-008, S-009, S-011, S-012, S-017.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

El vuelco aparece cuando una familia de juntas buza contra el talud con fuerte inclinación: la roca
queda dividida en columnas que pueden volcar, deslizar o romperse por flexión. Es lo propio de un
talud y no del núcleo común: OGR-CoreBlock da la resistencia de las juntas (spec 005 del núcleo) y la
fuerza de los bulones (spec 008), y esta spec define la generación de los bloques, el equilibrio
bloque a bloque y el FS. Hay dos modelos:

- **Vuelco de bloques** de Goodman y Bray (1976): bloques rectangulares sobre una base escalonada; de
  arriba abajo cada bloque es estable, vuelca o desliza, y transmite al de abajo una fuerza normal y
  una de corte; la estabilidad del conjunto depende del bloque del pie.
- **Vuelco de bloques con flexión** de Amini, Majdi y Veshadi (2012), que alterna bloques que solo
  vuelcan o deslizan con columnas que además rompen por flexión (tracción por momento), con la roca
  intacta como material (c, φ, resistencia a tracción); el punto de aplicación de la fuerza entre
  columnas sigue a Aydan y Kawamoto (1992).

El FS es el factor de reducción de la resistencia de las juntas que lleva el bloque del pie al
equilibrio límite. Referencias: análisis de interfaz del programa de referencia (`../Referencias/`,
capturas 024, 050, 085, 140, 141), su ayuda descargada (temas «Toppling Settings», «Overall Base
Inclination», «Point of Force Application», «Toppling Block Details», «Bolt Implementation») y los
manuales de teoría de vuelco de bloques y de vuelco con flexión (`../Referencias/Bibliografia/`), con
los artículos de Goodman y Bray (1976) y de Amini, Majdi y Veshadi (2012) descargados allí.

Depende de: specs 001–003; OGR-CoreBlock 005 y 008; specs 007–009 para agua, cargas y sostenimiento.

## Usuarios / actores

- Geotécnico que estudia el vuelco en taludes de pizarras, esquistos o estratos verticales.
- Las specs 010–014, que muestran y varían sus resultados.

## Historias de usuario

- H1: Como geotécnico quiero que el programa genere los bloques de vuelco con el espaciado de la familia y me diga qué hace cada bloque (estable, vuelca, desliza, rompe).
- H2: Como geotécnico quiero elegir entre el vuelco de bloques y el vuelco con flexión, y entre generar los bloques por área igual o como Goodman y Bray.
- H3: Como geotécnico quiero ver la línea de empuje y las fuerzas entre bloques en una sección acotada.
- H4: Como geotécnico quiero que los bulones que no pasan de la base cuenten como par interno si así lo decido.

## Requisitos funcionales (EARS)

Ajustes:

- **RF-1** (ubicuo): EL SISTEMA tendrá en «Ajustes del proyecto > Vuelco» la generación de bloques «Equal area» / «Área igual» (por defecto) o «Goodman and Bray» / «Goodman y Bray», el modelo «Block toppling» / «Vuelco de bloques» (por defecto) o «Block flexure toppling» / «Vuelco con flexión», y la casilla «Internal bolts act as a force couple» / «Los bulones internos actúan como par».
- **RF-2** (estado): MIENTRAS el modelo sea vuelco con flexión, EL SISTEMA pedirá en las propiedades del talud la resistencia de la roca intacta con Mohr-Coulomb (ángulo de fricción, cohesión y resistencia a tracción) [NECESITA ACLARACIÓN: valores por defecto].

Generación de bloques:

- **RF-3** (ubicuo): EL SISTEMA generará, para cada orientación de vuelco de la spec 003, bloques rectangulares de ancho igual al espaciado de su familia, con la base perpendicular a la junta, sobre una base escalonada cuya envolvente tiene la inclinación general de la base (spec 002).
- **RF-4** (opcional): DONDE la generación sea por área igual, EL SISTEMA dará al primer bloque la altura con la que su cara superior corta la cara del talud en su punto medio, de modo que el área total de los bloques sea la del triángulo entre la cara, la cara superior y la base general.
- **RF-5** (opcional): DONDE la generación sea de Goodman y Bray, EL SISTEMA calculará las alturas como en Goodman y Bray (1976), incluida la del primer bloque.
- **RF-6** (no deseado): SI la cara superior no es menos inclinada que la base general, o la cara superior buza más que la junta de vuelco, o el talud no es más inclinado que la base general, o la base de los bloques no es menos inclinada que la base general, ENTONCES EL SISTEMA no generará bloques y dirá qué condición falla.
- **RF-7** (estado): MIENTRAS el modelo sea vuelco con flexión, EL SISTEMA exigirá que la base general sea perpendicular a la junta de vuelco (sin escalones) y, si no lo es, lo dirá y usará la perpendicular [NECESITA ACLARACIÓN: ¿se ajusta sola o se pide al usuario?].
- **RF-8** (ubicuo): EL SISTEMA clasificará cada bloque como «individual», «del pie» o «del grupo» según su contacto con los bloques vecinos.

Equilibrio y FS:

- **RF-9** (ubicuo): EL SISTEMA resolverá el equilibrio de arriba abajo con Goodman y Bray (1976): para cada bloque, la fuerza normal necesaria del bloque inferior para que no vuelque y para que no deslice, el modo del bloque (estable, vuelca, desliza; y en flexión, rompe por flexión o por corte) y las fuerzas normal y de corte en su base.
- **RF-10** (ubicuo): EL SISTEMA aplicará la fuerza que el bloque superior transmite a la altura que fija la relación del punto de aplicación: bloque superior que desliza 0,75, que rompe por corte 0,75 y que rompe por flexión 0,9 (este, solo con flexión), cada una entre 0,5 y 1 y por defecto como en la referencia (captura 085).
- **RF-11** (ubicuo): EL SISTEMA calculará el FS como el factor que divide la resistencia de las juntas de vuelco y de la base y lleva al equilibrio límite el bloque del pie del grupo, y también el de cada bloque individual, y dará el menor.
- **RF-12** (ubicuo): EL SISTEMA comprobará el vuelco talud arriba de los bloques del grupo cuando haya fuerzas externas, como la referencia.
- **RF-13** (ubicuo): EL SISTEMA usará como resistencia de las caras entre bloques la propiedad de la orientación de vuelco y como resistencia de la base la «propiedad de la base» de su familia.
- **RF-14** (ubicuo): EL SISTEMA aplicará las cargas de presión y puntuales sobre las caras superiores de los bloques en el punto que fija la spec 008, el agua en las juntas de vuelco y en la base con la superficie freática de la spec 007, y el sismo por el centro de gravedad de cada bloque.
- **RF-15** (ubicuo): EL SISTEMA tendrá en cuenta solo los bulones que cruzan la base de los bloques y se anclan debajo; DONDE los bulones internos actúen como par, también los que se anclan dentro de los bloques, como un par de fuerzas sobre los bloques que cruzan (spec 009).

Resultados:

- **RF-16** (ubicuo): EL SISTEMA dará de cada orientación de vuelco: FS, volúmenes de bloques que deslizan, que vuelcan, que rompen por flexión, por corte, estables y que fallan, volumen y peso totales, peso de lo que falla, altura y ángulo del talud, peso específico, inclinación de la base y la junta.
- **RF-17** (ubicuo): EL SISTEMA dará en «Toppling block details» / «Detalle de los bloques de vuelco» una tabla por bloque: índice desde el pie, FS, altura, peso, posición relativa de la fuerza normal, tipo, tracción en la base, fuerzas normales necesarias por vuelco, deslizamiento, corte y flexión, fuerza normal transmitida, corte en la junta, normal y corte en la base y modo; exportable a CSV y Excel.
- **RF-18** (ubicuo): EL SISTEMA dará la línea de empuje (los puntos de aplicación de las fuerzas entre bloques) para dibujarla en la sección 2D (spec 010).

## Requisitos no funcionales

Validación numérica (tolerancia propuesta: ±0,01 en FS, la precisión con que publican los casos; el
FS de la referencia se da con dos decimales):

| Caso | Fuente científica | Qué se compara |
|---|---|---|
| Ejemplo 1 (16 bloques), 1a–1d | Goodman y Bray (1976) | FS 1,00 / 1,00 / 1,02 / 1,23 con la fuerza en el pie y φ del artículo (problema de vuelco n.º 1 del manual de verificación del programa de referencia de taludes, `../Referencias/Ejemplos/`) |
| Ejemplo 2, 14 y 13 bloques | Goodman y Bray (1976) | FS 0,79 y 0,99 |
| Talud de Alejano y Alonso | Alejano y Alonso (2005) | FS 0,91 (0,76 publicado por reducción de resistencia) |
| Talud escarpado; bloques que deslizan; Barton-Bandis; bulones y cargas lineales; cargas distribuidas; Mohr-Coulomb; sismo; agua; vuelco talud arriba | Casos n.º 4–12 del mismo manual, contrastados con un programa de elementos distintos y uno de elementos finitos | FS 0,59 (n.º 4), 0,972 (n.º 11, juntas llenas de agua) y los de cada tabla |
| Vuelco con flexión, ejemplos 1a–1d | Amini, Majdi y Veshadi (2012) | FS 2,01 / 1,27 / 2,78 / 3,01 (problema de flexión n.º 1) |
| Flexión, 2a–2e y 3a–3c | Amini et al. (2012) | FS 1,61 / 0,96 / 2,27 / 1,16 / 1,76 y 1,82 / 1,47 / 3,45 |
| Flexión con Barton-Bandis, bulones, presión de 300 kPa, sismo (0,3 h y 0,15 v) | Casos de flexión n.º 4–7 | FS de cada tabla |
| Proyecto por defecto | Programa de referencia | FS 0,85 (junta 4) |
| Tutoriales 1 y 3 | Programa de referencia (resultados por lotes del tutorial 7) | FS 0,72223 y volúmenes por modo en seco; 0,21738 con agua |

- Los modelos de verificación instalados (bloques y flexión, en `../Referencias/Ejemplos/`) dan la
  geometría exacta de cada caso.
- Rendimiento: 100 bloques por orientación y 10 orientaciones en < 100 ms.

## UX

Reglas: B2, B4 (colores fijos de modo: estable, vuelca, desliza, corte, flexión, iguales en 3D, 2D,
leyenda e informe, y con texto además del color), B5, B6 (la condición geométrica que falla), B10.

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

Lista de OGR-GUI que aplica: Diálogo (página de vuelco y tabla de detalle), Barra de estado, leyenda,
gráfico (leyenda de modos), Texto.

## Casos límite

- Espaciado mayor que la altura del talud: un solo bloque; se analiza como individual.
- Todos los bloques estables: FS del pie > 1; se da el número, no «estable» sin número.
- Bloque que necesita tracción en la base: se da «tracción en la base» en el detalle.
- Generación de Goodman y Bray con saltos del FS al variar el espaciado: se documenta en la ayuda; no es un error.
- FS muy bajo o muy alto: la referencia lo limita a 0,1 y 25; aquí se fija en la duda 2.
- Juntas de vuelco casi verticales (buzamiento 90°): base horizontal; válido si se cumplen las condiciones de RF-6.

## Fuera de alcance

- Vuelco flexural puro sin juntas transversales como modelo propio (Aydan y Kawamoto 1992) y vuelco secundario.
- Vuelco en 3D de bloques no prismáticos.
- Elementos distintos o finitos (otros programas).

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Todos los casos de la tabla de validación dentro de su tolerancia, cada uno con su test.
- [ ] Demostración manual con los dos modelos y las dos generaciones, en los dos idiomas y los dos temas.
- [ ] Lista UX marcada.

## Recibido de la spec 002 (2026-12-08)

Decisión de la propietaria al reevaluar la 002:

- SI la geometría no cumple las condiciones del vuelco (cara superior menos inclinada que la base
  general, talud más inclinado que la base general, base de los bloques menos inclinada que la base
  general), ENTONCES se aplica el diálogo de geometría, se calculan la cuña y la plana, y la vista del
  vuelco dice qué condición falla.
- La resistencia interna de la roca para el vuelco por flexión (RF-2) va en «Talud > Propiedades…»,
  el diálogo que trae la 002 con el peso específico.

## Dudas abiertas

- [DECIDIDO 2026-12-06, propietaria: el vuelco por flexión sigue a Amini, Majdi y Veshadi (2012), la fuente que usa la teoría del programa de referencia; Aydan y Kawamoto (1992) se cita solo para el punto de aplicación entre columnas.]
- [NECESITA ACLARACIÓN 2: la referencia limita el FS del vuelco a [0,1; 25]. ¿Se conserva, se cambia por «< 0,1» y «> 25» explícitos o se busca sin límite?]
- [NECESITA ACLARACIÓN 3: cuando un bloque desliza, la referencia sube la línea de empuje del bloque inferior a la altura del escalón y a un tercio de la junta; está en su manual de teoría pero no en Goodman y Bray (1976). ¿Se acepta sin fuente científica o se busca una?]
- [NECESITA ACLARACIÓN 4: valores por defecto de la resistencia de la roca intacta en flexión.]
- [NECESITA ACLARACIÓN 5: ¿el vuelco es 2D por unidad de longitud extruido a la longitud del talud (los volúmenes de la referencia lo sugieren) y se dibuja en 3D solo como extrusión?]
