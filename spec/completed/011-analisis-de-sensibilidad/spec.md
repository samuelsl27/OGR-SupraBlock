# Spec 011 — Análisis de sensibilidad

> Estado: hecha (2026-12-11), con el OK de la propietaria a la demostración. La propietaria pidió
> reevaluarla contra el código y la bibliografía, planificarla y hacer todas sus tareas en una vez; las dudas que
> ninguna fuente resolvía las contestó ella el mismo día (decisiones 1, 2 y 3). **Cambiada por R01-31 (2026-12-18)**:
> las variables `bolt.<clave>.<parámetro>` (los parámetros de cada propiedad de bulón en uso), al final de la lista de
> cada bloque; a diferencia de una propiedad de junta, el valor llega a todos los bulones de la propiedad, y cada punto
> toma el sostenimiento resuelto una vez con ese valor (RF-4, RF-7).
> **Cambiada por R02-13 (2026-12-23)**: también la presión de
> cada cara marcada, la magnitud de cada carga puntual, el espesor y la resistencia de la gunita y la longitud y los
> espaciados de cada malla (`loads.…`, `support.…`); un espaciado menor que la milésima parte de la mayor dimensión de la
> cara deja el punto sin valor.
> **Cambiada por R02-24 (2026-12-24)**: los puntos seguidos a menos de 1e-9 (relativo) del FS de diseño son un tramo,
> «FS = 1 de 45 ° a 55 °», con una banda y sus dos extremos en el dibujo; antes, cada cambio de la última cifra era un
> cruce (RF-9; `stretches` en la curva, y `crossings` da sus extremos). La leyenda se parte en líneas que caben en el
> gráfico.
> **Cambiada por R02-17 (2026-12-24)**: la longitud adherida dada en % no es variable; en metros, como antes.
> **Cambiada por R03-03 (2026-12-26)**: con junta basal un par forma varias cuñas; la curva sigue a la elegida por su código.
> Si en algún punto sus códigos dan cuñas distintas, el punto toma la de menor FS.

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (clarificación,
> plan, tareas, implementación), como dice la regla 10 de `AGENTS.md`. Si una
> dependencia **dura** no está hecha, no se empieza: se avisa a la propietaria
> con la lista de lo que falta. Una **blanda** no bloquea: la spec se hace sin
> ella y la conecta cuando llega (el plan dice cómo). Antes del plan, además, la
> spec se **reevalúa** contra el estado actual del código y de las specs de las
> que depende (`/sdd-clarify`): el software avanza y lo escrito hoy puede haber
> quedado atrás.

Fase 5 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| S-004 Rotura en cuña | este repositorio | **dura** | `004-rotura-en-cuna` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-005 Rotura plana | este repositorio | **dura** | `005-rotura-plana` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-006 Rotura por vuelco | este repositorio | **dura** | `006-rotura-por-vuelco` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-007 Agua, S-008 Cargas, S-009 Sostenimiento | este repositorio | **dura** | en `spec/completed/` y «Hecho»: el agua y el sismo dan variables (RF-4) y el barrido calcula con las cargas y el sostenimiento del modelo |
| S-010 Vistas y resultados | este repositorio | **dura** | `010-vistas-y-resultados` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-012 Análisis probabilístico | este repositorio | blanda | en `spec/completed/`: la orden se deja gris en probabilístico (RF-1) cuando exista ese tipo de análisis |
| S-018 Vuelco con flexión | este repositorio | blanda | en `spec/completed/`: la resistencia de la roca intacta entra en la lista del vuelco (RF-5) |

La necesitan (dependencia dura): S-014.

Comprobación del 2026-12-11 (paso 0 de la clarificación, del plan y de las tareas), con la `v0.1.2` de OGR-CoreBlock
fijada en `pyproject.toml`: S-004 a S-010 **hechas** (`spec/completed/`, roadmap «Hecho»). Ninguna dependencia de
OGR-CoreBlock. S-007 a S-009 no estaban en la tabla del borrador y le dan variables o fuerzas: se añaden. S-012 y
S-018 no están hechas (blandas). El borrador decía «Depende de: … 014»: es al revés (la 014 depende de esta y aloja
después sus gráficas); se quita (decisión 5).

Última reevaluación: 2026-12-11 (`/sdd-clarify`, decisiones abajo).

## Contexto y objetivo

Antes de un probabilístico conviene saber qué datos mueven el FS. El análisis de sensibilidad varía
un dato cada vez entre dos valores, con los demás fijos en su valor, y dibuja el FS del bloque elegido
frente a ese dato; con varias variables, en la misma gráfica frente al porcentaje del rango. Una
curva empinada señala un dato crítico; una plana, uno que no importa. También sirve para leer el
valor de un dato que da FS = 1 (análisis inverso sencillo). Es un barrido determinista sobre el
mismo cálculo de las specs 004–009: cada punto es un modelo con ese dato cambiado, calculado con las
mismas funciones que el cálculo normal y solo para el bloque elegido.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 120 y 121;
`03_dialogos_de_entrada.md`, «Análisis complementarios»), su ayuda descargada (tema «Sensitivity
Analysis» y tutorial 5, con sus figuras) y las de sus tres programas anteriores, y los manuales de
verificación de rotura plana (problemas 5 y 6).

Depende de: specs 001–010.

## Usuarios / actores

- Geotécnico que decide qué datos medir mejor o qué variables hacer aleatorias.
- Docente que enseña el efecto de cada dato en cada rotura.
- Un agente, por la API (spec 017), que pide la lista de variables y el barrido sin ventana.

## Historias de usuario

- H1: Como geotécnico quiero ver cómo cambia el FS de la cuña que miro al variar la cohesión de una junta entre 0 y 10 kPa.
- H2: Como geotécnico quiero comparar en una gráfica el efecto de varios datos a la vez.
- H3: Como geotécnico quiero leer el valor de un dato con el que el FS vale 1.

## Requisitos funcionales (EARS)

- **RF-1** (estado): MIENTRAS la rotura de la vista activa tenga resultados del modelo actual y un bloque visto, EL SISTEMA ofrecerá «Sensitivity Analysis…» / «Análisis de sensibilidad…» en el menú «Análisis» y en el buscador de órdenes; si no, la dejará gris diciendo por qué («calcula antes», «la rotura no forma ningún bloque»). Cuando exista el análisis probabilístico (spec 012), en probabilístico la dejará gris diciendo «Solo en análisis determinista».
- **RF-2** (ubicuo): EL SISTEMA analizará el bloque visto en la vista activa (la fila elegida en la tabla; por defecto, la crítica), identificado por su combinación de juntas (cuña: sus dos juntas y la orientación basal; plana y vuelco: su junta), y lo dirá en el título de la gráfica.
- **RF-3** (ubicuo): EL SISTEMA tendrá un diálogo con la rotura (las activas con resultados), el número de intervalos (por defecto 100, entre 1 y 1000) y una tabla de variables con tipo, desde, hasta y el valor actual (solo lectura), con añadir y borrar filas; «desde» igual a «hasta» se rechaza en la fila con su motivo.
- **RF-4** (ubicuo): EL SISTEMA ofrecerá como variables de la cuña y la plana: buzamiento, dirección y altura de la cara del talud y su longitud si no es automática; buzamiento y dirección de la cara superior y la berma si no es automática; buzamiento, dirección y ondulación de cada junta del bloque (y de la orientación basal en la cuña con junta basal) y los parámetros de su modelo de resistencia; distancia, buzamiento y dirección de la grieta si existe; la cota del agua encharcada si se aplica, la cota freática con el método «cota», Hu con «cota» o «superficie freática» y la presión del agua de cada junta del bloque y de la grieta con «presión dada»; los coeficientes sísmicos si hay sismo; y el peso específico de la roca.
- **RF-5** (ubicuo): EL SISTEMA ofrecerá en el vuelco las variables de la cara del talud, de la cara superior, del agua, del sismo y el peso específico como en RF-4, y además: buzamiento, dirección y parámetros de resistencia de la junta de vuelco, el espaciado de su familia, la inclinación general de la base, los parámetros de resistencia de la propiedad de su base y la relación del punto de aplicación de la fuerza de un bloque que desliza (spec 008, RF-16). Con la spec 018, la resistencia de la roca intacta.
- **RF-6** (evento): CUANDO el usuario elija una variable, EL SISTEMA propondrá «desde» y «hasta» alrededor del valor actual: ±10° en los ángulos, ±50 % del valor en las demás magnitudes y, si el valor es 0, de 0 a 10 kPa en tensiones, de −5 a 5 m en cotas, de 0 a 5 m en longitudes y de 0 a 0,1 sin unidad; recortados a su rango válido.
- **RF-7** (ubicuo): EL SISTEMA dividirá el rango de cada variable en el número de intervalos y calculará el FS del bloque en cada valor (intervalos + 1 puntos), variando solo esa variable; una variable de resistencia o de presión de agua de una junta cambia solo esa junta, aunque su propiedad la usen otras (decisión 1); el sostenimiento optimizado se resuelve una vez con el modelo actual y queda fijo en todo el barrido.
- **RF-8** (evento): CUANDO termine el barrido, EL SISTEMA abrirá la gráfica de sensibilidad en una pestaña cerrable «Sensibilidad (cuña)», junto a las vistas: con una variable, el eje horizontal en su unidad; con varias, en porcentaje del rango (0 % = desde, 100 % = hasta), con una curva por variable y una línea en el FS de diseño.
- **RF-9** (ubicuo): EL SISTEMA mostrará al pasar el ratón el valor de la variable y el FS del punto más cercano, y señalará y escribirá en la leyenda los valores en que cada curva cruza el FS de diseño (interpolados entre dos puntos con valor).
- **RF-10** (no deseado): SI en un punto el bloque no se forma (por ejemplo, al girar una junta fuera de los límites laterales) o el valor sale de su rango válido, ENTONCES EL SISTEMA dejará ese punto sin valor, cortará la curva sin unir los tramos y dirá en la leyenda cuántos puntos no tienen bloque.
- **RF-11** (no deseado): SI en un punto el bloque es infinitamente estable (o el FS del vuelco llega a su tope de búsqueda, spec 006), ENTONCES EL SISTEMA lo marcará fuera de escala con un símbolo en el borde superior y lo dirá en la leyenda, sin dibujarlo como un número grande.
- **RF-12** (ubicuo): EL SISTEMA hará el barrido en segundo plano con progreso y Cancelar (B2); al cancelar no abrirá ninguna gráfica ni cambiará nada.
- **RF-13** (ubicuo): EL SISTEMA no cambiará el modelo con el barrido: al terminar, el modelo y sus resultados son los de antes y siguen siendo del modelo actual.
- **RF-14** (ubicuo): EL SISTEMA ofrecerá en la gráfica, en el menú «Resultados», en una barra de la pestaña y en su menú contextual: cambiar los datos (reabre el diálogo con los de la gráfica), copiar los datos como tabla, copiar la imagen, exportar los datos a CSV o Excel, encuadrar todo y cerrar. El panel de opciones de la gráfica es de la spec 014 (decisión 5).
- **RF-15** (ubicuo): EL SISTEMA guardará en el proyecto, por rotura, el número de intervalos y las variables con sus rangos del último análisis de sensibilidad, como un paso del historial que no cambia la huella del modelo, y los propondrá al volver a abrir el diálogo (las filas cuya variable ya no existe se descartan).
- **RF-16** (ubicuo): EL SISTEMA ofrecerá el análisis por la API sin ventana: la lista de variables del bloque de una rotura con sus valores actuales, rangos válidos y magnitudes, y el barrido con sus puntos (spec 017 lo expone por MCP).

## Requisitos no funcionales

- Validación numérica: cada punto de la curva es un cálculo determinista de las specs 004–009 y coincide con el
  cálculo directo del modelo con ese valor (identidad, tolerancia 1e-9). Contra referencias externas:
  (a) Miller (1988), problema 5 del manual de verificación de rotura plana: plano a 50°, JRC 7 (Barton-Bandis) y
  altura de 3 a 30 m en 9 intervalos: los FS de su tabla a 30, 15, 6 y 3 m (1,158; 1,253; 1,395; 1,519), ±0,001;
  (b) Priest (1993), problema 6 del mismo manual: la cohesión de 0 a 4 t/m² y la fricción de 28° a 36° con el agua de
  la spec 007, contra la figura del manual (lectura gráfica de los extremos: 0,905 → 1,195 y 0,977 → 1,283), ±0,02;
  las curvas del ángulo del plano y del porcentaje de grieta llena no se comparan (decisión 6);
  (c) tutorial 5 de la referencia, sus dos figuras: la cuña de las juntas 3 y 4 con la cohesión de la junta 4 de 0 a
  10 kPa va de 0,700207538209709 a 1,10646717590659 (1e-9) en línea recta (decisión 2); el vuelco con el buzamiento de
  la cara de 55° a 80° y la base de 30° a 50°: 1,37819838153973 a 55° y 0,689643797601471 a 80° (1e-6, la tolerancia
  de la búsqueda del FS del vuelco), la base sube de 0,70 a 0,77 y las dos curvas pasan por 0,722227901726882 al 60 %
  (el valor actual de cada una).
- Rendimiento: una variable de 100 intervalos de la cuña del tutorial 1 en < 2,5 s (decisión 3).
- Idiomas: nombres de variable en EN/ES con su unidad.

## UX

Reglas: B2 (progreso y Cancelar), B5 (FS de diseño marcado), B6 (RF-1), B11 (puntos infinitamente
estables), B12. Humane by Design: cancelar para de verdad.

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

Lista de OGR-GUI que aplica: Diálogo, Acción y entrada de menú, Barra de estado, leyenda, gráfico
(no modal), Proceso largo, Texto.

## Casos límite

- «Desde» igual a «hasta»: se rechaza en la fila.
- «Desde» mayor que «hasta»: se acepta y el eje va en ese sentido (con varias variables, 0 % es siempre «desde»).
- Variable que cambia qué juntas forman el bloque (orientación de una junta): se sigue la misma combinación de juntas; si deja de formarse, RF-10.
- Rango que sale del válido (buzamiento > 90°): el diálogo lo recorta al válido y lo dice; un punto en un extremo abierto del rango (la fricción a 90°) queda sin valor (RF-10).
- Número de intervalos: entre 1 y 1000.
- La variable de una fila guardada ya no existe (se borró la grieta, el bloque es otro): la fila se descarta al abrir el diálogo.
- La pestaña de sensibilidad abierta y el modelo cambia: la gráfica sigue siendo la del modelo con que se calculó y su título dice que está desfasada; «Cambiar los datos» la calcula otra vez.
- Cambio de idioma con la gráfica abierta: la ventana se rehace y la gráfica se vuelve a abrir con los mismos puntos.

## Fuera de alcance

- Sensibilidad de dos variables a la vez (superficies) y análisis inverso automático.
- El mínimo de todas las combinaciones como curva (decisión 2).
- Sensibilidad en probabilístico (probabilidad de rotura frente a un dato).
- Sensibilidad del diseño de banco (spec 013 barre el ángulo de cara).
- Variables del sostenimiento y de las cargas puntuales y de presión (la referencia no las ofrece).
- El panel de opciones de la gráfica (ejes, paleta, marcadores): spec 014.

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde (salvo dos tests de tiempos de otras specs que ya fallaban; `tasks.md`, «Validación»).
- [x] Los casos de Miller (1988), Priest (1993) y del tutorial 5 dentro de tolerancia.
- [x] Demostración manual de una y varias variables en los dos idiomas y los dos temas.
- [x] Lista UX marcada.

## Decisiones de la reevaluación (2026-12-11)

Clarificación contra el código de las specs 001–010, la ayuda y el análisis de interfaz de la referencia, el
tutorial 5 y sus figuras, y los manuales de verificación. Las dudas del borrador se cierran con la propietaria (1, 2,
3) o con la documentación (4–8).

1. **Las variables de una junta cambian solo esa junta (RF-4, RF-7; propietaria).** La referencia nombra las
   variables por número de junta («Joint 4 Cohesion»), y su programa de cuñas añadía aparte variables «de todas las
   juntas». En el modelo de esta suite los parámetros viven en la propiedad, que pueden compartir varias juntas: el
   barrido da a la junta una copia de su propiedad con el valor cambiado. Los nombres llevan el número de la junta y
   su orientación actual («Junta 4 (45/052) · cohesión»), para no confundirlas (antes duda 2).
2. **Solo el bloque visto (RF-2; propietaria).** La misma combinación de juntas en todo el rango, como la referencia;
   el mínimo de todas las combinaciones queda fuera (antes duda 1). La figura del tutorial 5 es la de la cuña de las
   juntas 3 y 4: sus extremos son, a 15 cifras, el FS de esa cuña con la cohesión de la junta 4 a 0 y a 10 kPa,
   aunque el texto del tutorial dice «bloque 2» (juntas 1 y 4), que da 1,0789 a 10 kPa. Las dos cuñas empatan a 1e-15
   en el valor actual; esta suite toma como crítica la primera (specs 004–006) y la validación elige la cuña 3–4 a
   mano. Anomalía de la referencia, apuntada aquí (regla 6).
3. **Rendimiento medido (NFR; propietaria).** El borrador pedía 100 intervalos × 5 variables de una cuña en < 1 s. Los
   análisis calculan por lotes los bloques de un modelo, no muchos modelos: medido, 14 ms por punto en la cuña del
   tutorial 1 aunque se calcule solo esa cuña. Se pide lo medido con margen (una variable de 100 intervalos en
   < 2,5 s) y el barrido va siempre en segundo plano con progreso y Cancelar. Reescribir los análisis para calcular
   muchos modelos a la vez queda fuera.
4. **Propuesta de rango (RF-6; antes duda).** La referencia deja «desde» y «hasta» a 0 y enseña el valor actual; aquí
   se propone un rango alrededor del valor (la regla de RF-6), que el usuario cambia. No mueve ningún número.
5. **La gráfica vive en esta spec (RF-8, RF-14).** El borrador ponía la gráfica en una pestaña de la spec 014, pero la
   014 depende de esta. Aquí se hace la pestaña de la gráfica con matplotlib y los colores del tema (como la gráfica de
   los editores de OGR-CoreBlock) y sus órdenes; la 014 le añadirá su panel de opciones (su RF-15). Las órdenes de la
   gráfica van en el menú «Resultados» (regla 3) y la exportación usa el CSV y el `.xlsx` de la spec 010.
6. **Priest (1993), dos de sus cuatro curvas (NFR).** El agua de su problema es «grieta llena al 25 %», que el modelo de
   la spec 007 da como una superficie freática fija; al girar el plano o llenar la grieta, la referencia mueve el agua
   con la geometría y aquí la superficie freática es un dato que no cambia. Las curvas de cohesión y fricción (agua
   fija) se comparan; las del ángulo del plano y del porcentaje lleno no tienen un dato equivalente.
7. **Variables del agua, del sismo y del vuelco precisadas (RF-4, RF-5).** Con los nombres del modelo de las specs 007
   y 008: cota del agua encharcada, cota freática, Hu, presión dada de cada junta y de la grieta; coeficientes
   horizontal y vertical (dirección del talud) o el coeficiente (las otras dos formas); la única relación del punto de
   aplicación del modelo es la del bloque que desliza. Sostenimiento y cargas no son variables (antes duda 3: la
   referencia no los ofrece).
8. **Fichero, formato 11 (RF-15).** Una sección `sensitivity` con, por rotura, los intervalos y las filas
   (variable, desde, hasta), fuera de la huella del modelo; los ficheros 1–10 abren con la sección vacía.
