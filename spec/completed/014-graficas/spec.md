# Spec 014 — Gráficas

> Estado: hecha (2026-12-12), con el OK de la propietaria a la demostración. La propietaria
> pidió reevaluarla contra el código y la bibliografía, planificarla y hacer todas sus tareas en una vez. Las tres dudas
> del borrador se cierran con la documentación y las specs terminadas (decisiones 1–3); ninguna duda que mueva un número
> quedó abierta. **Cambiada por R02-20 (2026-12-23)**: doble clic en la dispersión, el histograma o la acumulada elige el
> bloque más cercano en pantalla entre los que se ven (en el histograma, por su valor), como su fila de la tabla, y abre
> la pestaña de su rotura con los detalles; una gráfica desfasada no elige y dice por qué. La API da el ID del bloque de
> cada valor del histograma y de la acumulada (RF-18). **Cambiada por R02-24 (2026-12-24)**: las gráficas de ocurrencia y de
> ocurrencia acumulada por celda dicen cuántos de los bloques generados no dan un bloque válido en cada ángulo, y con
> `zero_cell` empiezan en el retroceso 0 con esa probabilidad, también en su tabla (RF-15). Las leyendas y las notas
> largas se parten en líneas que caben. **Cambiada por R02-09 (2026-12-24)**: los diálogos del histograma y de la
> acumulada del FS de la cuña y la plana traen marcado el tope de 100, y la nota del tope sale solo si algún FS lo toma
> (RF-6). Las operaciones de la API siguen sin tope si no se pide.
> **Cambiada por R02-25 (2026-12-24)**: el xlsx de una gráfica y el de la sensibilidad (spec 011) llevan, junto a la
> tabla, el gráfico nativo de la hoja de cálculo: barras, puntos o líneas que toman sus valores de las celdas
> (`api/chart_xml.py`, con la biblioteca estándar). La tabla y el CSV no cambian.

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
| C-010 Distribuciones, muestreo y resultados probabilísticos | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta que fija este repositorio la incluye |
| S-010 Vistas y resultados | este repositorio | **dura** | `010-vistas-y-resultados` está en `spec/completed/` y marcada en el roadmap («Hecho»): las columnas, el filtro, las pestañas cerrables y la exportación |
| S-011 Análisis de sensibilidad | este repositorio | **dura** | `011-analisis-de-sensibilidad` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-012 Análisis probabilístico | este repositorio | **dura** | `012-analisis-probabilistico` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-013 Persistencia y diseño de banco | este repositorio | **dura** | `013-persistencia-y-diseno-de-banco` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-015 Filtro de modos y escala | este repositorio | blanda | en `spec/completed/`: sus columnas nuevas (factor de escala…) salen solas en la lista de variables |
| S-018 Vuelco con flexión | este repositorio | blanda | en `spec/completed/`: sus columnas salen solas en la lista de variables del vuelco |

La necesitan (dependencia dura): ninguna todavía (la 016 la usa como blanda: exporta los datos de cada gráfica).

Comprobación del 2026-12-12 (paso 0 de la clarificación, del plan y de las tareas), con la `v0.1.2` de
OGR-CoreBlock fijada en `pyproject.toml` e instalada desde su etiqueta:

- C-010: **hecha**. El roadmap de OGR-CoreBlock la marca «Hecho» (2026-12-07) con versión 0.3.0, pero su código está
  en la etiqueta fijada (`ogr_coreblock.statistics`: `histogram`, `best_fit`, `distribution_density`,
  `value_statistics`, `fs_statistics`, `reliability_index`). Es la discrepancia de la columna «Versión» que anotaron
  las specs 003, 007–009 y 012: cuenta como hecha. El borrador pedía «`v0.3.0` o posterior»; se cambia a «la etiqueta
  la incluye», como en la 012.
- S-010 a S-013: **hechas** (`spec/completed/`, roadmap «Hecho»). S-010 no estaba en la tabla del borrador aunque su
  texto decía «Depende de: specs 010…»: se añade (se avisa a la propietaria: el mapa de `../../00_ROADMAP.md` tampoco
  la lista para S-014, regla 10).
- Blandas: S-015 y S-018 no hechas; esta spec lee las columnas del catálogo de la spec 010, así que las suyas
  aparecerán solas.

Última reevaluación: 2026-12-12 (`/sdd-clarify`, decisiones abajo).

## Contexto y objetivo

Los resultados de muchas combinaciones o de miles de muestras se entienden con gráficas: el histograma del FS con la
probabilidad de rotura, la dispersión del FS frente a un dato muestreado, la distribución acumulada y las gráficas del
diseño de banco frente al ángulo de cara. Esta spec define las gráficas, cómo se abren (pestañas cerrables junto a las
vistas), su panel de opciones, el resaltado de datos por reglas, el ajuste de distribución y las salidas (copiar
datos, copiar imagen, exportar). También da a la gráfica de sensibilidad de la spec 011 el mismo panel de opciones. El
histograma, la acumulada, las estadísticas, la probabilidad, el índice de fiabilidad y el ajuste de distribuciones son
de OGR-CoreBlock 010; aquí se eligen los datos, se dibujan y se escriben.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 156–164;
`04_resultados_y_salidas.md`, «Gráficas») y su ayuda descargada (temas «Histogram», «Scatter Plot», «Cumulative
Plot», «Bench Design Results», «Best Fit Distribution», «Input Distribution», «Regression Line»), que se leen y no se
citan (regla 9).

## Usuarios / actores

- Geotécnico que interpreta un probabilístico o un barrido y prepara figuras para un informe.
- Un agente, por la API (spec 017), que pide los datos de una gráfica sin ventana.

## Historias de usuario

- H1: Como geotécnico quiero el histograma del FS de la cuña con la probabilidad de rotura y la distribución que mejor se ajusta.
- H2: Como geotécnico quiero ver el FS frente a la fricción muestreada y resaltar los bloques con FS < 1.
- H3: Como ingeniero de minas quiero las gráficas de banco frente al ángulo de cara para elegir el diseño.
- H4: Como usuario quiero copiar los datos y la imagen de cualquier gráfica.

## Requisitos funcionales (EARS)

Comunes:

- **RF-1** (ubicuo): EL SISTEMA tendrá «Histogram…» / «Histograma…», «Scatter Plot…» / «Gráfica de dispersión…», «Cumulative Plot…» / «Gráfica acumulada…» y «Bench Design Chart…» / «Gráfica del diseño de banco…» en el menú «Resultados» y en el buscador de órdenes, grises sin resultados del modelo actual diciendo por qué; cada una abre su diálogo y, al aceptarlo, la gráfica en una pestaña cerrable con su tipo y la rotura en el título («Histograma (cuña)»), no modal, junto a las vistas. Una gráfica nueva del mismo tipo y la misma rotura ocupa la pestaña de la anterior (como la sensibilidad, spec 011).
- **RF-2** (ubicuo): EL SISTEMA dará a cada gráfica un panel de opciones a su izquierda, que «Chart Options» / «Opciones de la gráfica» del menú «Resultados» muestra u oculta, con leyenda, etiquetas de los datos, marcadores y su tamaño, rejilla, datos al pasar el ratón y paleta, y en cada eje mínimo y máximo (automáticos por defecto), escala logarítmica e inversión, además de intercambiar los ejes; cada cambio redibuja la gráfica al momento. Las opciones son de la gráfica abierta, no del proyecto (decisión 6).
- **RF-3** (ubicuo): EL SISTEMA ofrecerá en cada gráfica, en el menú «Resultados», en una barra de la pestaña y en su menú contextual: cambiar los datos (reabre su diálogo con los de la gráfica), copiar los datos como tabla, copiar la imagen, exportar los datos a CSV o a Excel (`.xlsx`, escrito sin abrir otra aplicación: decisión 1), encuadrar todo y cerrar.
- **RF-4** (ubicuo): EL SISTEMA ofrecerá en el histograma y en la dispersión el resaltado de datos con reglas (variable, operador <, ≤, >, ≥ o rango, valor o valores); con varias reglas, un dato se resalta si las cumple todas (decisión 7). Los datos resaltados se dibujan en otro color y con otra trama o marcador (B4), con su leyenda y cuántos son, y las reglas escritas en la gráfica; si ninguno las cumple, la leyenda lo dice.
- **RF-5** (ubicuo): EL SISTEMA tomará los datos del histograma, la dispersión y la acumulada de las filas del resultado que pasan el filtro aplicado (spec 010, RF-14) y lo dirá en una nota al pie con el nombre del filtro y cuántas filas pasan; las probabilidades de RF-8 y las gráficas del banco son las del resultado entero (spec 010, RF-14).
- **RF-6** (ubicuo): EL SISTEMA no dibujará los bloques infinitamente estables (ni el vuelco en su tope de búsqueda, spec 006) como un FS numérico: el histograma, la dispersión y la acumulada dirán en la nota al pie cuántos son y su proporción, y las estadísticas serán las de los valores finitos (spec 012, B11). DONDE la variable sea el FS y se marque «limitar el FS a» (por defecto 100), los infinitos y los mayores que el tope tomarán el tope, entrarán en las estadísticas y la nota lo dirá (spec 012, RF-14; decisión 2).
- **RF-7** (ubicuo): EL SISTEMA tendrá en cada fila excluida por no tener valor (la fuerza en la junta basal de una cuña sin junta basal, una dirección de deslizamiento de un bloque que cae) una nota al pie con cuántas son.

Histograma, dispersión y acumulada:

- **RF-8** (ubicuo): EL SISTEMA tendrá el histograma con la rotura, la variable (las columnas numéricas de la tabla de resultados de esa rotura, spec 010 —el FS y cualquier dato del bloque—, y en probabilístico las variables muestreadas, spec 012), el número de intervalos (por defecto 30, de 1 a 500) entre el mínimo y el máximo de los valores, la frecuencia relativa opcional y el ajuste opcional de la mejor distribución con un filtro de distribuciones candidatas (decisión 3).
- **RF-9** (ubicuo): EL SISTEMA escribirá al pie del histograma y de la acumulada las estadísticas de la muestra (media, desviación con n − 1, mínimo, máximo y cuántos valores), las del ajuste si se dibuja (distribución, media, desviación, mínimo, máximo y el estadístico de Kolmogorov-Smirnov), y, si la variable es el FS de un resultado probabilístico, la probabilidad de rotura, la de deslizamiento y los índices de fiabilidad normal y lognormal del resumen de la spec 012 (con el mismo tope si se marcó).
- **RF-10** (opcional): DONDE la variable sea un dato muestreado con distribución (no una orientación de Fisher), EL SISTEMA permitirá superponer su distribución de entrada al histograma, en la misma escala que las barras; si no, la opción queda gris diciendo por qué.
- **RF-11** (ubicuo): EL SISTEMA tendrá la dispersión con la rotura, la variable horizontal y la vertical, la recta de regresión opcional y el coeficiente de correlación y los parámetros de la recta (ordenada α y pendiente β) escritos en la gráfica.
- **RF-12** (estado): MIENTRAS el resultado de la rotura sea probabilístico, EL SISTEMA ofrecerá la acumulada con la rotura, la variable y el número de intervalos: la frecuencia relativa acumulada hasta el borde superior de cada intervalo, con las estadísticas al pie (RF-9); en determinista la dejará gris diciendo «Solo en análisis probabilístico».
- **RF-13** (ubicuo): EL SISTEMA permitirá el histograma y la dispersión también en determinista, sobre las combinaciones de juntas.
- **RF-14** (ubicuo): EL SISTEMA marcará en el histograma y la acumulada del FS el FS de diseño con una línea y su leyenda (B5).

Diseño de banco:

- **RF-15** (estado): MIENTRAS haya resultados de diseño de banco de la rotura (spec 013), EL SISTEMA ofrecerá frente al ángulo de cara las gráficas de probabilidad total de rotura, probabilidad total de deslizamiento, frecuencia normalizada de bloques que fallan, volumen medio de los que fallan y anchura mínima de berma; y frente a la celda de retroexcavación, una curva por ángulo, las de probabilidad de ocurrencia, ocurrencia acumulada, probabilidad de deslizamiento y probabilidad de rotura. Los puntos sin valor («no aplicable») dejan un hueco; las celdas poco fiables (spec 013, RF-16) llevan un marcador hueco y la leyenda lo dice. En el vuelco solo están las tres primeras; las demás quedan grises diciendo por qué (spec 013, decisión 9).
- **RF-16** (ubicuo): EL SISTEMA marcará en la gráfica de anchura mínima de berma la anchura de berma de cada ángulo (una línea discontinua) y escribirá en su título el umbral de diseño usado.

Sensibilidad y API:

- **RF-17** (ubicuo): EL SISTEMA dará a la gráfica de sensibilidad de la spec 011 el panel de opciones de RF-2, con las mismas acciones (RF-3).
- **RF-18** (ubicuo): EL SISTEMA ofrecerá por la API sin ventana las variables que se pueden dibujar de cada rotura y los datos de cada gráfica (histograma, dispersión, acumulada y banco) con sus estadísticas y notas, como tabla y exportados a CSV o Excel (spec 017 lo expone por MCP).

## Requisitos no funcionales

- Validación numérica (regla 1):
  (a) las estadísticas al pie coinciden con las calculadas directamente sobre los datos exportados (identidad, 1e-9);
  (b) el ajuste de distribución se valida en OGR-CoreBlock 010; aquí, el de los FS de la cuña del tutorial 6 con el
  tope de 100 es la lognormal, como dice su captura 162;
  (c) histograma del FS de la cuña del tutorial 6 por lotes (sus 1634 FS de 500 muestras × 6 parejas, ya limitados a
  100 por la referencia), contra su captura 162: con el tope de 100, media 1,3523, desviación 4,3512, mínimo 0,5903,
  máximo 100, probabilidad de deslizamiento 0,6304, de rotura 0,3433 e índice lognormal −0,5857 (cuatro decimales);
  30 intervalos con centros 2,2471, 5,5608, 8,8744… 98,3432 (cuatro decimales) y 1621 bloques en el primero
  (exacto); sin tope, con infinitos, las estadísticas son las de los finitos y la nota cuenta los infinitos (datos
  construidos, exacto);
  (d) gráficas de banco: cada punto es el valor de la tabla del banco de la spec 013 (`bench_table`, identidad 1e-12),
  que la spec 013 validó contra el tutorial 6 (captura 164) y los otros dos de banco;
  (e) regresión: pendiente, ordenada y coeficiente de correlación contra un cálculo de mínimos cuadrados a mano en un
  caso de 5 puntos (1e-12).
- Rendimiento: histograma de 30 000 valores en < 300 ms y dispersión de 30 000 puntos en < 500 ms, del pedido a la API
  a la gráfica dibujada.
- Idiomas: títulos, ejes, notas y leyendas en EN/ES; los números con punto decimal en los dos idiomas (decisión de la
  suite del 2026-11-28, `ogr_ui.numbers`; decisión 8); la exportación usa punto decimal y cabeceras con unidades.

## UX

Reglas: B4 (colores de rotura y de estado iguales que en las vistas; el resaltado, también con trama o marcador), B5
(el FS de diseño y la probabilidad marcados), B6 (RF-1, RF-10, RF-12, RF-15), B11 (RF-6), B12. GoodUI: acciones a mano
en la barra de la pestaña; Humane by Design: la gráfica no bloquea la ventana.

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

Lista de OGR-GUI que aplica: Diálogo (de cada gráfica), Acción y entrada de menú, Barra de estado,
leyenda, gráfico (color nunca solo, gráfico no modal), Texto.

## Casos límite

- Variable constante (sin distribución): histograma de una barra y aviso; el ajuste no se ofrece (la nota lo dice).
- Variable sin ningún valor finito en las filas: la gráfica no se abre y se dice por qué.
- Variable con valores no aplicables en algunas filas: se excluyen y la nota dice cuántos (RF-7).
- Escala logarítmica con valores ≤ 0 en ese eje: la casilla queda gris diciendo por qué.
- Mínimo mayor o igual que el máximo de un eje en el panel: se rechaza en la casilla con su motivo y no se aplica.
- Etiquetas de los datos con más de 200 puntos: la casilla queda gris diciendo por qué (no se leerían).
- El modelo cambia con una gráfica abierta: al volver a haber resultados del modelo, la gráfica se recalcula con sus
  mismos datos pedidos; mientras no los haya, sigue dibujando los de antes y dice que está desfasada.
- La variable o la rotura pedidas dejan de existir (se borró la grieta, se desactivó la rotura): la gráfica dice que
  no puede recalcularse y por qué; «Cambiar los datos» deja elegir otra.
- Resaltado que no selecciona ningún dato: se dice en la leyenda.
- Cambio de idioma o de tema con gráficas abiertas: la ventana se rehace y las vuelve a abrir con sus datos y sus
  opciones.

## Fuera de alcance

- Gráficas 3D (el histograma 3D de la referencia) y de contornos de resultados.
- Editar la gráfica como dibujo (anotaciones libres).
- Abrir una hoja de cálculo externa con la gráfica copiada (la exportación escribe el fichero).
- Guardar las gráficas abiertas y sus opciones en el proyecto (decisión 6).
- El «volumen medio acumulado» del banco (spec 013, decisión 18).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde (`tasks.md`, «Validación»).
- [x] Los casos de la validación dentro de su tolerancia.
- [x] Demostración manual de cada tipo de gráfica, con resaltado, ajuste y copiar, en los dos idiomas y los dos temas
  (OK de la propietaria, 2026-12-12).
- [x] Lista UX marcada.

## Decisiones de la reevaluación (2026-12-12)

Clarificación contra el código de las specs 001–013, OGR-CoreBlock `v0.1.2`, el análisis de interfaz y la ayuda de la
referencia, y sus resultados por lotes del tutorial 6.

1. **Excel es un `.xlsx` sin dependencias (RF-3; antes duda 1).** La spec 010 (decisión 2, elección de la
   propietaria) ya escribe Office Open XML de una hoja con la biblioteca estándar (`api/export.py`); la sensibilidad lo
   usa. Las gráficas usan lo mismo.
2. **Los infinitos van en la nota, y el tope es una opción (RF-6; antes duda 2).** Ninguna barra «∞»: B11 pide decir
   cuántos son sin dibujarlos como un número. La referencia los dibuja a 100 porque siempre limita el FS (captura 162,
   máximo 100); aquí eso es la casilla «limitar el FS a» de la spec 012 (RF-14), apagada por defecto. Con ella, el
   histograma de la captura 162 sale igual (NFR c).
3. **Ajuste: las siete distribuciones y Kolmogorov-Smirnov (RF-8, RF-9; antes duda 3).** Lo decidió OGR-CoreBlock 010
   (`best_fit`): normal, uniforme, triangular, beta, exponencial, lognormal y gamma con la media, la desviación, el
   mínimo y el máximo de la muestra, y la de menor D. El filtro de candidatas elige entre las D que da el núcleo; no se
   calcula aquí ningún estadístico. Con el tope de 100, los FS del tutorial 6 dan la lognormal, como la captura 162.
4. **Variables = las columnas de la tabla (RF-8).** La referencia ofrece «~50 variables del bloque» (capturas
   158–161): son las columnas de su tabla de resultados. Aquí, las columnas numéricas del catálogo de la spec 010 de
   cada rotura (sin el identificador ni los textos) y las columnas muestreadas de la spec 012, con su unidad. Las de
   las specs 015 y 018 saldrán solas.
5. **Sin «volumen medio acumulado» (RF-15).** La spec 013 lo dejó fuera (su decisión 18): la referencia lo grafica sin
   definirlo. Las gráficas por celda dibujan todos los ángulos a la vez, una curva por ángulo (la ayuda de la
   referencia, «Cell … Plot»). El vuelco solo tiene las tres primeras (spec 013, decisión 9).
6. **Las opciones son de la gráfica abierta (RF-2).** La referencia las tiene por gráfica y no las guarda en el
   proyecto. Aquí viven en la ventana (se conservan al cambiar de idioma) y el formato de proyecto no cambia. Guardar
   gráficas en el proyecto queda fuera.
7. **Varias reglas: todas (RF-4).** La referencia deja varias filas de reglas sin decir cómo se combinan; con «y» se
   resalta lo que la última regla añadida restringe, que es lo que pide la historia H2 («FS < 1» y, si se quiere,
   «volumen > 10 m³»). No mueve ningún número.
8. **Punto decimal en los dos idiomas (NFR).** El borrador pedía «el separador del idioma»; la suite decidió el
   2026-11-28 escribir siempre punto (`ogr_ui.numbers`), como las tablas y la gráfica de sensibilidad.
9. **Probabilidades del resultado entero (RF-5, RF-9).** La spec 010 (RF-14) dice que el filtro no se aplica a la
   probabilidad de rotura: el pie del histograma da la del resumen de la spec 012 aunque las barras sean las filas
   filtradas, y la nota dice que las barras están filtradas.
10. **Una pestaña por tipo y rotura (RF-1).** Como la sensibilidad (spec 011): la gráfica nueva del mismo tipo y rotura
    sustituye a la anterior; tipos o roturas distintos abren pestañas aparte (la captura 164 tiene a la vez
    «Histogram (Wedge)» y «Bench (Wedge)»).
11. **La API dibuja nada y lo da todo (RF-18).** Los datos de la gráfica (barras, puntos, curvas, estadísticas, notas)
    salen de operaciones de la API en las unidades del proyecto; la ventana solo los dibuja. Requisito nuevo, para que
    la exportación y la spec 017 no dependan de la ventana (como la tabla de la sensibilidad, spec 011).
12. **Lo que la referencia tiene y aquí no.** La alineación de los ejes y su visibilidad del panel de opciones de la
    referencia no están en los RF del borrador ni cambian nada que se lea: fuera.
