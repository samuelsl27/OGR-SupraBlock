# Spec 013 — Persistencia y diseño de banco

> Estado: hecha (2026-12-12), con el OK de la propietaria a la demostración. La propietaria pidió reevaluarla contra el código y la bibliografía,
> planificarla y hacer todas sus tareas en una vez; contestó ese día la única duda que ninguna fuente
> resolvía (decisión 12, la anchura de derrame de la rotura plana). **Cambiada por R01-11 (2026-12-16)**: con la
> longitud del talud dada y la longitud de junta por persistencia, la junta 1 de la rotura plana se mide por la mayor
> dimensión de su plano; el espaciado pequeño reduce la sección en la razón entre la persistencia y esa dimensión sin
> cambiar el largo, y el diálogo y el informe dicen qué se mide (RF-22 y RF-23; decisiones 6 y 8). **Cambiada por
> R01-25 (2026-12-16)**: la longitud automática es de 25 m y no por metro, así que con ella la junta 1 también se mide
> por la mayor dimensión de su plano; con la longitud de traza, en la sección. **R02-24 (2026-12-24)**: las gráficas de
> ocurrencia por celda dicen los bloques generados sin bloque válido (spec 014); las tablas no cambian. **R02-28 (2026-12-25)**: el volumen
> medio acumulado ya tiene definición y se dibuja (decisión 18; spec 014, RF-15).

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (clarificación,
> plan, tareas, implementación), como dice la regla 10 de `AGENTS.md`. Si una
> dependencia **dura** no está hecha, no se empieza: se avisa a la propietaria
> con la lista de lo que falta. Una **blanda** no bloquea: la spec se hace sin
> ella y la conecta cuando llega (el plan dice cómo). Antes del plan, además, la
> spec se **reevalúa** contra el estado actual del código y de las specs de las
> que depende (`/sdd-clarify`): el software avanza y lo escrito hoy puede haber
> quedado atrás.

Fase 6 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| S-012 Análisis probabilístico | este repositorio | **dura** | `012-analisis-probabilistico` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-002 a S-006 (talud, juntas, cuña, plana, vuelco) | este repositorio | **dura** | en `spec/completed/` y «Hecho»: sus bloques se escalan y se barren |
| S-015 Filtro de modos y escala | este repositorio | blanda | en `spec/completed/`: el escalado de bloques no se combina con la persistencia (RF-6) |

La necesitan (dependencia dura): S-014.

Comprobación del 2026-12-11 (paso 0 de la clarificación, del plan y de las tareas), con la `v0.1.2` de
OGR-CoreBlock fijada en `pyproject.toml` e instalada desde su etiqueta:

- S-012 y S-002 a S-006: **hechas** (`spec/completed/`, roadmap «Hecho»). S-002 a S-006 no estaban en la tabla del
  borrador y su texto las nombraba («Depende de: specs 002–006, 012 y 015»): se añaden.
- S-015: **no hecha**; el borrador la daba por dependencia sin decir de qué tipo. Solo la toca el RF-6 (el escalado no
  se combina con la persistencia): es **blanda**. Se avisa a la propietaria: el mapa de `../../00_ROADMAP.md` da para
  S-013 solo S-012 (regla 10).
- No necesita nada nuevo de OGR-CoreBlock: las distribuciones y el muestreo (C-010) ya están en la etiqueta.

Última reevaluación: 2026-12-11 (`/sdd-clarify`, decisiones abajo).

## Contexto y objetivo

Por defecto cada bloque se construye con juntas infinitas y tamaño máximo, lo que exagera la probabilidad de rotura:
en un talud real las juntas tienen longitud finita y los bloques que más ocurren son pequeños. El **análisis de
persistencia** da a la junta 1 y a la junta 2 de cada bloque una longitud aleatoria (persistencia o longitud de traza)
y decide, muestra a muestra, si el bloque puede formarse (espaciado grande) o hasta qué tamaño (espaciado pequeño). El
**diseño de banco** repite el probabilístico para una serie de ángulos de cara de banco y da, para cada ángulo, la
probabilidad de rotura, la frecuencia normalizada de bloques que fallan, su volumen, la anchura mínima de berma que
retiene el material caído y la probabilidad por celda de retroexcavación, para elegir el ángulo más empinado que deja
bermas suficientes (enfoque «gestionado») o para un análisis cuantitativo del riesgo.

Fuentes científicas: el análisis de frecuencia acumulada para bancos y el enfoque gestionado de Carvalho (2002), la
anchura de derrame de Gibson, de Bruyn y Walker (2006), la selección del ángulo óptimo con cuñas distribuidas
uniformemente de Langford, Corkum y Curran (2014), y Miller (1983) y Miller, Girard y McHugh (2000) para la estabilidad
de bancos y las celdas de retroexcavación. Teoría: los manuales «persistencia y diseño de banco» de los programas de
referencia de cuña y de rotura plana y los artículos descargados (`../Referencias/Bibliografia/`). Interfaz: análisis
del programa de referencia (`../Referencias/`, capturas 152, 155, 163, 164) y su ayuda (temas de análisis de
persistencia, diseño de banco y sus resultados; tutorial 6), y la ayuda de los programas de referencia de cuña
(tutoriales 6 y 10) y de rotura plana (tutorial 6).

## Usuarios / actores

- Ingeniero de minas que diseña bancos de una corta.
- Geotécnico que quiere una probabilidad de rotura realista con juntas de longitud finita.
- Un agente, por la API (spec 017), que pide el diseño de banco y su tabla sin ventana.

## Historias de usuario

- H1: Como ingeniero de minas quiero dar la persistencia media de cada junta con su distribución y obtener una probabilidad de rotura con bloques de tamaño realista.
- H2: Como ingeniero de minas quiero barrer el ángulo de cara de banco de 45° a 90° y ver la probabilidad de rotura y la anchura mínima de berma de cada ángulo.
- H3: Como ingeniero de minas quiero la probabilidad de que falle un bloque de cada retroexcavación, para un análisis cuantitativo del riesgo.

## Requisitos funcionales (EARS)

Persistencia:

- **RF-1** (estado): MIENTRAS el análisis sea probabilístico, EL SISTEMA ofrecerá «Persistence Analysis…» / «Análisis de persistencia…» en el menú «Análisis» y en el buscador de órdenes; en determinista la dejará gris diciendo «Solo en análisis probabilístico» y no la aplicará aunque esté marcada.
- **RF-2** (ubicuo): EL SISTEMA definirá la longitud de junta como persistencia (la mayor distancia entre dos vértices de la cara del bloque sobre esa junta) o como longitud de traza (la mayor de sus trazas en la cara del talud y en la cara superior); en la rotura plana, que es por metro, las dos son la longitud del plano de deslizamiento en la sección (decisión 6).
- **RF-3** (ubicuo): EL SISTEMA permitirá dar a la junta 1 y a la junta 2 de cada bloque (las de cada pareja por su número; en la plana, la junta 1 es el plano de deslizamiento y la junta 2 no cuenta) su persistencia o traza media con distribución (por defecto 25 m sin distribución); una junta sin marcar es infinita. Cada muestra toma un valor de cada junta, el mismo para todas las parejas (decisión 7).
- **RF-4** (opcional): DONDE el espaciado sea grande, EL SISTEMA situará al azar, con distribución uniforme entre el pie y la cresta, el punto donde las juntas se cortan en la cara (una posición por muestra), construirá el bloque desde ese punto (el bloque máximo reducido por homotecia respecto de la cresta con la razón altura / altura del talud) y lo dará por no formado si pasa la anchura de berma o la longitud del talud dadas o si su longitud de junta supera la muestreada (cota inferior de la probabilidad de rotura).
- **RF-5** (opcional): DONDE el espaciado sea pequeño, EL SISTEMA reducirá el bloque máximo (ya limitado por la berma y la longitud) por homotecia respecto de la cresta hasta que su longitud de junta cumpla la muestreada, de modo que casi siempre se forma (cota superior).
- **RF-6** (no deseado): SI hay grieta de tracción, junta basal (forma «junta basal» de la cuña) o, con la spec 015, escalado de bloques activos, ENTONCES EL SISTEMA no permitirá activar la persistencia ni el diseño de banco y dirá cuál de ellos lo impide; si se añaden después, el cálculo de la cuña y de la plana fallará diciéndolo.
- **RF-7** (ubicuo): EL SISTEMA no aplicará la persistencia al vuelco (decisión 9) y lo dirá en el diálogo.

Diseño de banco:

- **RF-8** (estado): MIENTRAS el análisis sea probabilístico, EL SISTEMA ofrecerá «Bench Design…» / «Diseño de banco…» en el menú «Análisis» y en el buscador de órdenes, en el mismo diálogo de dos pestañas que la persistencia (decisión 16); en determinista gris con su motivo.
- **RF-9** (ubicuo): EL SISTEMA pedirá anchura de berma fija (por defecto 7 m) o ángulo entre rampas fijo (65°), número de celdas de retroexcavación (20, de 1 a 200), ángulos de cara de banco mínimo, máximo e intervalo (45°, 90°, 5°), umbral de diseño (80 %), coeficiente de esponjamiento (1,5) y ángulo de reposo del material caído (38°) (decisión 13).
- **RF-10** (ubicuo): EL SISTEMA calculará, para cada ángulo de la serie (del mínimo al máximo por el intervalo, con el máximo siempre incluido) y para cada rotura activa, el probabilístico con ese ángulo de cara fijo, la anchura de berma de la opción y las mismas muestras para todos los ángulos (decisión 15); con ángulo entre rampas fijo, la anchura es B = H (cot IRA − cot α) y un ángulo α ≤ IRA no se calcula y se dice.
- **RF-11** (ubicuo): EL SISTEMA calculará para cada ángulo: probabilidad total de rotura (bloques válidos con FS < FS de diseño / bloques generados), probabilidad de deslizamiento (que fallan / válidos), frecuencia normalizada de bloques que fallan (respecto al número a 90°, que se calcula aunque no esté en la serie; «no aplicable» si a 90° no falla ninguno) y volumen medio de los que fallan.
- **RF-12** (ubicuo): EL SISTEMA calculará en la cuña y la plana la anchura mínima de berma de cada ángulo como la suma del cuantil del umbral de diseño de la retroexcavación y del de la anchura de derrame de los bloques que fallan (decisión 11); el derrame de una cuña es el menor de los de Gibson et al. (2006), cono y pirámide, con su volumen y su longitud a lo largo de la cresta; el de un bloque plano, el del triángulo de material esponjado contra la cara (decisión 12).
- **RF-13** (ubicuo): EL SISTEMA dirá el ángulo más empinado cuya anchura mínima no supera la anchura de berma de ese ángulo, y el ángulo en que la frecuencia normalizada vale 1 − umbral (interpolado entre ángulos), o que no hay ninguno (decisión 17).
- **RF-14** (ubicuo): EL SISTEMA calculará en la cuña y la plana, para cada celda y ángulo, la probabilidad de ocurrencia (bloques válidos en la celda / generados) y su acumulada; y con un segundo análisis separado, de espaciado grande y juntas infinitas, la probabilidad de deslizamiento de la celda (que fallan / válidos en la celda) y la de rotura de la celda (ocurrencia × deslizamiento). La celda de un bloque es la de su retroexcavación, de ancho anchura / celdas.
- **RF-15** (ubicuo): EL SISTEMA dirá en los resultados que el segundo análisis es independiente del primero y con qué juntas se hizo.
- **RF-16** (no deseado): SI una celda tiene menos de 30 bloques válidos en el segundo análisis, ENTONCES EL SISTEMA marcará su probabilidad de deslizamiento como poco fiable en vez de darla sin aviso (decisión 14).
- **RF-17** (estado): MIENTRAS el diseño de banco esté activo, EL SISTEMA no muestreará el buzamiento de la cara del talud ni la anchura de berma (conserva sus distribuciones y el diálogo del talud lo dice: decisión 10), y calculará los resultados de las vistas con los valores dados.
- **RF-18** (estado): MIENTRAS calcule, EL SISTEMA lo hará en segundo plano con progreso que dice la rotura y que calcula su diseño de banco, contando las muestras de todos sus ángulos y análisis, y Cancelar (decisión 21).
- **RF-19** (ubicuo): EL SISTEMA tendrá «Bench Design Results…» / «Resultados del diseño de banco…» en el menú «Resultados» y en el buscador de órdenes, gris sin resultados diciendo por qué: una ventana no modal con, por rotura, la tabla por ángulo (RF-11 a RF-13) y la tabla por celda del ángulo elegido (RF-14 a RF-16), con su unidad o criterio en cada columna y copiar como tabla. Las gráficas son de la spec 014.

La persistencia en la rotura plana (R01-11, 2026-12-16):

- **RF-22** (opcional): DONDE el talud tenga longitud dada y la longitud de junta sea la persistencia, EL SISTEMA medirá
  la junta 1 del bloque plano por la mayor dimensión de su plano: con espaciado pequeño reducirá la sección del bloque
  máximo (ya limitado por la berma) moviendo el plano paralelo hacia la cresta, sin cambiar el largo, en la razón
  P / D entre la persistencia muestreada y esa dimensión; con espaciado grande no formará el bloque colocado cuya mayor
  dimensión del plano supere la persistencia. Por metro y con la longitud de traza, la longitud del plano en la sección
  (RF-2, RF-4 y RF-5 sin cambios).
- **RF-23** (ubicuo): EL SISTEMA dirá en el diálogo de persistencia y en «Project Settings» del informe qué mide la
  persistencia en la plana (la mayor dimensión del plano con longitud dada; la longitud del plano en la sección por
  metro o con la longitud de traza) y cómo reduce el espaciado pequeño la plana.

API y fichero:

- **RF-20** (ubicuo): EL SISTEMA ofrecerá por la API sin ventana leer y cambiar la persistencia y el diseño de banco (un paso del historial cada cambio) y las tablas de RF-19 de cada rotura (spec 017 lo expone por MCP).
- **RF-21** (ubicuo): EL SISTEMA guardará la persistencia y el diseño de banco en el fichero (formato 13, sección `bench`) y los resultados del banco dentro del resultado de cada rotura; los ficheros 1–12 abren sin persistencia ni banco.

## Requisitos no funcionales

- Validación numérica (regla 1):
  (a) el diseño de banco del tutorial 6 del programa de referencia (en `../Referencias/Ejemplos/`; el modelo del
  tutorial 5 con la berma de 7 m, el buzamiento de la cara sin distribución, espaciado pequeño y persistencia
  exponencial de media 25 m entre 20 y 35 m; 500 muestras de Montecarlo) contra su gráfica de probabilidad total de
  rotura (captura 164 y su ayuda): cuña 45° → 0,057, 50° → 0,263, 55° → 0,312, 60° → 0,321, 65° → 0,330, 70° → 0,344,
  75° → 0,358, 80° → 0,373, 85° → 0,384, 90° → 0,394; plana de 55° a 90°: 0,224, 0,233 y 0,234 de 65° en adelante
  (decisión 3); con 1000 muestras de hipercubo latino y tolerancia de ±3 errores estándar binomiales combinados;
  (b) el diseño de banco del tutorial 10 del programa de cuñas de la referencia (talud 60/190 de 15 m, berma de 7 m,
  juntas 60/110 y 75/230 con Fisher σ 10°, ondulación 5° uniforme ±5°, φ 32° normal σ 2° ±6°; 10 000 muestras de
  hipercubo latino; cuñas de menos de 1 kN fuera): probabilidad total de rotura de 40° a 90° (0, 0, 0,014, 0,10, 0,265,
  0,40, 0,463, 0,485, 0,489, 0,491) con ±3 errores estándar más la lectura de la gráfica (±0,005), y anchura mínima de
  berma al 80 % de 60° a 90° (6,65; 9,1; 11,8; 14,3; 15,2; 15,5; 15,7 m) a ±0,4 m;
  (c) el del tutorial 6 del programa de rotura plana de la referencia (talud de 60°, 15 m, berma de 7 m, plano 55°
  normal σ 10° ±30°, ondulación 10° uniforme ±5°, φ 35° normal σ 3° ±9°; 100 000 muestras; bloques de menos de 1 kN/m
  fuera): probabilidad a 60° 0,6004 (±3 errores estándar) y anchura mínima al 80 % de 75° a 90° (16,2; 16,7; 17,1;
  17,3 m) a ±0,4 m (decisión 12);
  (d) identidades: con persistencia infinita y espaciado pequeño, la probabilidad coincide con la del probabilístico
  sin persistencia; con un solo ángulo, el diseño de banco coincide con el probabilístico de ese ángulo;
  (e) soluciones cerradas de la persistencia: con orientaciones y resistencia fijas, espaciado grande y persistencia
  fija P, la proporción de bloques formados es min(1, P/J), J la longitud de junta del bloque máximo (la altura es
  uniforme); con espaciado pequeño el bloque se reduce a la razón min(1, P/J) y su volumen a su cubo (cuña) o su
  cuadrado (plana);
  (f) anchura de derrame de un bloque contra el cálculo a mano con las ecuaciones de Gibson et al. (2006) y con el
  triángulo de la decisión 12.
- Rendimiento: 10 ángulos × 500 muestras × 3 roturas, con los dos análisis de la cuña y de la plana, en < 60 s en el
  PC de desarrollo con los procesos en paralelo (medido: ~1,4 s por ángulo y rotura con 1000 muestras).
- Reproducibilidad: misma semilla y mismos datos dan el mismo diseño de banco, en serie y en paralelo.

## UX

Reglas: B2 (segundo plano con Cancelar), B5, B6 (RF-1, RF-6, RF-8, RF-19), B11 (se dice que el espaciado grande es
cota inferior y el pequeño cota superior), B12.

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

Lista de OGR-GUI que aplica: Diálogo, Acción y entrada de menú, Proceso largo, Texto.

## Casos límite

- Persistencia media mayor que cualquier bloque posible: equivale a juntas infinitas.
- Ángulo de cara menor que el buzamiento de todas las juntas: ningún bloque plano aflora; probabilidad 0 en ese ángulo,
  con «0 bloques válidos de N generados».
- Intervalo que no divide el rango: se incluye el máximo.
- Umbral de diseño 100 %: la anchura mínima es la del bloque más desfavorable.
- Ningún bloque falla en un ángulo: anchura mínima 0 («ningún bloque falla»), no un número sin más.
- Ángulo entre rampas fijo mayor o igual que un ángulo de cara: se dice y no se calcula ese ángulo.
- Ángulo de cara menor o igual que el de reposo: el material queda en la cara; derrame 0, dicho.
- Vuelco en el diseño de banco: se calcula la probabilidad por ángulo; celdas, volumen y anchura mínima no aplican.
- Persistencia activa en determinista: se conserva y no actúa.

## Fuera de alcance

- Persistencia en determinista (el escalado de la spec 015 es la herramienta determinista).
- Redes de fracturas discretas (DFN) y análisis de la corta entera.
- Diseño económico (coste de limpieza frente a ángulo).
- El tamaño mínimo de bloque (no existe en las specs
  004–005; los casos (b) y (c) lo aplican en el test).
- Las gráficas del banco (spec 014).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Los casos (a)–(f) de la validación dentro de su tolerancia.
- [x] Demostración manual de persistencia y diseño de banco con su ventana de resultados en los dos idiomas y los dos
  temas.
- [x] Lista UX marcada.

## Decisiones de la reevaluación (2026-12-11)

Clarificación contra el código de las specs 001–012, OGR-CoreBlock `v0.1.2`, la ayuda y el análisis de interfaz de la
referencia, los ficheros de su tutorial 6 y sus resultados por lotes, la ayuda de sus programas de cuña y de rotura
plana (sus tutoriales de banco, con todos sus datos) y los artículos de Langford et al. (2014) y Carvalho (2002). Las
cinco dudas del borrador se cierran con la documentación (1, 6, 13, 14) o con la propietaria (12).

1. **Carvalho (2002) (antes duda 1).** El artículo es de la revista de abril de 2002 (su dirección lo dice); el «2012»
   de la teoría descargada es una errata.
2. **El caso (a) era otro (NFR).** El borrador decía «persistencia exponencial de media 40 m entre 20 y 80 m»: es el
   paso del análisis de persistencia del tutorial, no el del banco. El fichero final (el de la captura 164) tiene
   espaciado pequeño, persistencia exponencial de media 25 m entre 20 y 35 m, berma de 7 m y el buzamiento de la cara
   sin distribución. Las retroexcavaciones «más probables» del texto del tutorial (0 m hasta 55°, 1,8 m a 60°…) no
   coinciden con su propia gráfica de ocurrencia (pico en la primera celda en todos los ángulos): anomalía de la
   referencia (regla 6), no se usan.
3. **La plana a 45° y 50° no se valida (NFR a).** La curva de la referencia da 0,078 y 0,189; sus propias 500 muestras
   a 70° (resultados por lotes), con la condición de afloramiento de la spec 005, darían 0,122 y 0,227, y nuestro
   cálculo 0,111 y 0,222: su curva no es coherente con sus muestras. Anomalía de la referencia, apuntada; de 55° a 90°
   coinciden.
4. **La probabilidad de deslizamiento por celda sigue su definición (RF-14).** La gráfica del programa de referencia
   integrado no pasa de 0,012 (no es «que fallan / válidos en la celda»); la del tutorial 10 del de cuñas, sí (hasta
   100 %). Se sigue la definición de la teoría y de Langford et al. (2014).
5. **Langford et al. (2014) no es reproducible (antes caso d).** Su tabla 1 da orientaciones, fricción y persistencia,
   pero no el número de muestras, la longitud del talud ni si su «(15)» de orientación es Fisher; sus figuras no
   tienen escala legible. Se sustituye por los tutoriales de banco de los programas de cuña y de rotura plana de la
   referencia, que dan todos sus datos (casos b y c). Medido antes del plan con el cálculo de la spec 012: probabilidad
   a 60° 0,2661 frente a 0,2629 (cuña) y 0,6009 frente a 0,6004 (plana).
6. **Longitud de junta (RF-2; antes duda 3).** Persistencia, «la mayor longitud de la junta medida en cualquier
   dirección sobre el plano de deslizamiento», y traza, «la expuesta en la cara del talud o en la superior» (ayuda de
   la referencia): en la cuña, la mayor distancia entre vértices de su cara triangular y la mayor de sus dos trazas.
   La plana es 2D en la referencia («la persistencia es simplemente la longitud del plano de rotura»): aquí el bloque
   es por metro o de la longitud dada, y su longitud de junta es la del plano en la sección (área de su cara / longitud);
   la junta 2 no cuenta. El vuelco no tiene junta 1 y 2. **Cambiada por R01-11 (2026-12-16)**: con la longitud del talud
   dada y la persistencia, la longitud de la junta 1 de la plana es la mayor dimensión de su plano, a lo ancho también
   (RF-22); por metro y con la longitud de traza, la de la sección.
7. **Junta 1 y junta 2, una vez por muestra (RF-3).** La referencia tiene dos juntas; con varias familias, la junta 1 de
   un bloque es la de menor número de su pareja (como la spec 004). Cada muestra toma una persistencia de cada una y
   una posición del punto de corte, las mismas para todas sus parejas (la ayuda: «para cada simulación se muestrea un
   valor de persistencia»). Son variables del catálogo de la spec 012 (salen en la tabla).
8. **Homotecia respecto de la cresta (RF-4, RF-5).** El bloque con el punto de corte más alto es el bloque máximo
   reducido respecto del punto de la cresta (spec 004: la misma homotecia que la berma); la longitud de junta escala
   con la razón, así que la reducción del espaciado pequeño es exacta: min(1, P₁/J₁, P₂/J₂). En la plana, en la
   sección, con la longitud a lo largo de la cresta fija. Con espaciado grande, un bloque que pasa la berma o la
   longitud «excede la geometría» y no se forma (diagrama de la teoría). **Cambiada por R01-11 (2026-12-16)**: medida por la mayor
   dimensión, la sección se reduce una vez, en la razón P / D del bloque antes de reducirlo, y el largo queda; el plano
   reducido puede medir más que P. Es la regla del programa de referencia, que reproduce las 500 muestras de la plana
   de su tutorial 6 (RF-22).
9. **El vuelco solo se barre (RF-7, RF-11).** Ni la teoría ni el modelo de Goodman y Bray tienen junta 1 y 2 ni un
   bloque con retroexcavación y volumen propios; la referencia lo barre (su probabilidad casi no cambia). Aquí: la
   probabilidad, la de deslizamiento y la frecuencia normalizada por ángulo.
10. **El buzamiento de la cara no se borra (RF-17; antes RF-15).** La referencia quita su distribución al aplicar el
    banco; aquí se conserva y no se muestrea mientras el banco esté activo: no se pierde ningún dato y no hace falta
    deshacer.
11. **Cuantil del umbral (RF-12).** El menor valor cuya frecuencia acumulada alcanza el umbral (la inversa de la
    distribución empírica); con 100 %, el máximo. Las dos sumas son de los bloques que fallan del primer análisis.
12. **Derrame (RF-12; antes duda 2; propietaria).** Cuña: R = min(∛(6KV/π · (tan α − tan φ)/(tan φ tan α)),
    √(6KV/L · (tan α − tan φ)/(tan φ tan α))), α la cara, φ el reposo, L la longitud de la cuña a lo largo de la cresta
    (Gibson et al. 2006, ecuaciones 1 y 2 de Langford et al. 2014; con ella se reproduce el caso b a ±0,25 m de 60° a
    90°). Plana, por metro: el triángulo entre el banco, la cara de ángulo θ y el talud del material a φ, de área K·A
    (A el área del bloque en la sección): W = √(2KA sin(θ − φ)/(sin φ sin θ)), con θ el ángulo de la cara si el bloque
    aflora en la mitad superior de la cara y el del plano de deslizamiento si no. Con esa regla se reproduce el caso c
    de 75° a 90° y queda 1–1,5 m por debajo de 60° a 70° (regla 6, apuntado); la propietaria la eligió el 2026-12-11.
13. **K y el reposo son datos (RF-9; antes duda 4).** Los programas de cuña y de plana de la referencia los dejan
    cambiar; el integrado los fija. Aquí son datos del diálogo con 1,5 y 38° por defecto, y un test demuestra que
    mueven la anchura mínima (regla 7).
14. **Mínimo por celda (RF-16; antes duda 5).** Ninguna fuente lo da; 30 bloques válidos, la regla habitual para que la
    proporción binomial tenga un error relativo razonable. Es una constante del código, dicha junto al aviso.
15. **Las mismas muestras para todos los ángulos (RF-10).** Con la misma semilla y sin el buzamiento de la cara entre
    las variables, cada ángulo usa los mismos valores: las curvas no tienen ruido entre ángulos y el banco de un solo
    ángulo es el probabilístico de ese ángulo (NFR d). El segundo análisis usa los mismos valores sin las
    persistencias.
16. **Un diálogo, dos órdenes (RF-1, RF-8).** Como la referencia: «Análisis de persistencia…» abre su pestaña y
    «Diseño de banco…» la suya. Con el banco activo la persistencia es la del primer análisis.
17. **Ángulo recomendado (RF-13).** El borrador decía «para elegir el ángulo más empinado que deja bermas suficientes»
    sin pedirlo; la teoría lo define (Langford et al. 2014; Carvalho 2002: la frecuencia normalizada con el 20 % de
    roturas admitido, 1 − umbral). Se dan los dos ángulos; elegir es del usuario.
18. **«Volumen medio acumulado» (cambiada por R02-28, 2026-12-25).** La referencia lo grafica sin definirlo en su ayuda ni
    en su teoría, y por eso quedó fuera. Leída su gráfica del tutorial 6 ángulo a ángulo, es la suma, en orden, de los
    volúmenes medios de los bloques que fallan en los ángulos de la serie hasta cada uno. Depende del intervalo entre
    ángulos, y la gráfica lo dice. Un ángulo en que no falla ningún bloque no suma nada: decisión propia, sin caso
    externo. Se saca de la columna del volumen medio: ni los resultados guardados ni las tablas cambian.
19. **Dónde vive (RF-21).** La persistencia y el banco son datos del modelo (sección `bench`, formato 13); solo entran
    en la huella del modelo en probabilístico. Los resultados del banco van en el resultado probabilístico de cada
    rotura (`bench`), con los recuentos por ángulo y celda (no las filas de cada bloque, que crecerían decenas de MB).
20. **La berma del banco no cambia el talud (RF-10).** La anchura del banco (fija o por IRA) se usa en sus cálculos; la
    berma de la cara superior del talud queda como está para los resultados de las vistas.
21. **El progreso cuenta los ángulos (RF-18).** El diálogo de progreso común (OGR-GUI) traduce cada fase por una
    tabla fija de textos: no puede escribir un ángulo que cambia. La fase dice «Cuña, diseño de banco: muestras» y su
    cuenta recorre las muestras de todos los ángulos y de los dos análisis, así que avanza de un ángulo al siguiente.
    El borrador pedía el ángulo en el texto.
