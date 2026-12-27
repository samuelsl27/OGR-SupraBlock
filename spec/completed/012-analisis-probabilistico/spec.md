# Spec 012 — Análisis probabilístico

> Estado: hecha (2026-12-11), con el OK de la propietaria a la demostración. La propietaria pidió
> reevaluarla contra el código y la bibliografía, planificarla y hacer todas sus tareas en una vez; contestó ese día
> las dos dudas que ninguna fuente resolvía (decisiones 1 y 2). **Cambiada por R01-31 (2026-12-18)**: toman
> distribución el espaciado del vuelco de cada familia incluida (`spacing.<familia>`, con el vuelco activo) y los
> parámetros de cada propiedad de bulón en uso (`bolt.<clave>.<parámetro>`, en «Sostenimiento > Estadística de
> bulones…»); el formato 21 las guarda y la huella del probabilístico las toma solo si hay alguna (RF-2, RF-5, RF-22).
> **Cambiada el 2026-12-21 (aviso de OGR InfraBlock del 2026-12-18; hallado antes en R01-19)**: los procesos del grupo
> arrancan con un hilo de BLAS (NFR de memoria, decisión 18). No cambia ningún resultado.
> **Cambiada por R02-13 (2026-12-23)**: toman distribución la presión de
> cada cara y los coeficientes sísmicos, y se sortean solo los que el modelo usa: la cara marcada y la forma de dirección
> elegida, con un vector no nulo (formato 24).
> **Cambiada por R02-19 (2026-12-23)**: una propiedad de junta puede sortear su resistencia a corte en lugar de los
> parámetros de su modelo: un factor de media 1 por muestra (`property.<clave>.strength`), lognormal o gamma con su
> coeficiente de variación, que no toca la ondulación ni la resistencia a tracción (formato 27).
> **Cambiada por R02-09 (2026-12-24)**: las estadísticas del FS de la cuña y la plana llevan por defecto el tope de 100
> (RF-13, RF-14, RF-19) en el resumen, el informe y la API, que dicen el tope y cuántos FS lo toman. El vuelco no lo
> lleva: su búsqueda tiene su propio límite. El resumen que se guarda con el resultado sigue siendo el de los FS finitos.
> **Cambiada por R02-17 (2026-12-24)**: la longitud adherida dada en % no es variable aleatoria; su distribución se
> conserva para cuando vuelva a darse en metros.
> **Cambiada por R02-25 (2026-12-24)**: la grieta de tracción sortea su plano con Fisher (1953), como las juntas
> (`slope.tension_crack.orientation`); las distribuciones del buzamiento y de la dirección se guardan sin usarlas. La
> huella del probabilístico la toma solo si se usa (formato 29).
> **Cambiada por R03-35 (2026-12-27)**: la huella del probabilístico toma la separación tecleada de la malla con la
> optimización marcada, que es la que usan las muestras (decisión 10): cambiarla deja los resultados sin actualizar.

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
| C-016c Editores comunes (parte c: distribuciones y normas) | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (su parte c) (roadmap «Hecho») **y** la etiqueta que fija este repositorio la incluye |
| S-002 Geometría del talud, S-003 Familias de juntas | este repositorio | **dura** | en `spec/completed/` y «Hecho»: sus datos llevan la distribución |
| S-004 Rotura en cuña | este repositorio | **dura** | `004-rotura-en-cuna` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-005 Rotura plana | este repositorio | **dura** | `005-rotura-plana` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-006 Rotura por vuelco | este repositorio | **dura** | `006-rotura-por-vuelco` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-007 Agua, S-008 Cargas, S-009 Sostenimiento | este repositorio | **dura** | en `spec/completed/` y «Hecho»: dan variables (agua, cargas puntuales, punto de aplicación) y cada muestra se calcula con ellas |
| S-010 Vistas y resultados | este repositorio | **dura** | en `spec/completed/` y «Hecho»: el título, la tabla y el bloque visto |
| C-011 Importación de juntas | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta que fija este repositorio la incluye |
| S-011 Análisis de sensibilidad | este repositorio | blanda | en `spec/completed/`: su orden se deja gris en probabilístico (RF-18) |
| S-015 Filtro de modos y escala | este repositorio | blanda | en `spec/completed/`: los modos que excluye cuentan como inválidos (RF-12) |
| S-018 Vuelco con flexión | este repositorio | blanda | en `spec/completed/`: la resistencia de la roca intacta admite distribución (RF-2) |

La necesitan (dependencia dura): S-013, S-014.

Comprobación del 2026-12-11 (paso 0 de la clarificación, del plan y de las tareas), con la `v0.1.2` de
OGR-CoreBlock fijada en `pyproject.toml` e instalada desde su etiqueta:

- C-010 y C-016c: **hechas**. El roadmap de OGR-CoreBlock las marca «Hecho» (2026-12-07 y 2026-12-08) con versión
  0.3.0, pero su código está en la etiqueta fijada (`ogr_coreblock.statistics`: `Sampling`, `FisherVariable`,
  `PlaneVariable`, `fs_statistics`, `reliability_index`; `ogr_coreblock.ui.editors`: `DistributionDialog`,
  `JointPropertiesEditor(probabilistic=True)`, `JointOrientationTable.set_statistics`, en el árbol de la `v0.1.2`). Es
  la discrepancia de la columna «Versión» que anotaron las specs 003, 007, 008 y 009: cuentan como hechas. El borrador
  pedía «`v0.3.0` o posterior»; se cambia a «la etiqueta la incluye».
- S-002 a S-010: **hechas** (`spec/completed/`, roadmap «Hecho»). S-002, S-003 y S-007 a S-010 no estaban en la tabla
  del borrador y esta spec cambia o usa sus datos: se añaden (se avisa a la propietaria: el mapa de `../../00_ROADMAP.md`
  tampoco las lista para S-012, regla 10).
- Blandas: C-011 hecha (en la etiqueta: `set_statistics`, usada por la importación de la spec 003); S-011 hecha (su
  orden se deja gris aquí); S-015 y S-018 no hechas.

Última reevaluación: 2026-12-11 (`/sdd-clarify`, decisiones abajo).

## Contexto y objetivo

Las orientaciones, la geometría y las resistencias no se conocen con exactitud. En el análisis probabilístico cada
dato con distribución se muestrea N veces; cada muestra es un modelo determinista completo que forma sus bloques en
las tres roturas con el mismo cálculo de las specs 004–009, y de todos los bloques resulta una distribución del FS y
una probabilidad de rotura. Esta spec define qué datos pueden ser aleatorios, cómo se muestrean, cómo se cuentan los
bloques, qué se informa (probabilidad de rotura y de deslizamiento, bloque de FS mínimo y bloque medio,
estadísticas, índice de fiabilidad) y cómo se tratan los bloques infinitamente estables. Las distribuciones, el
muestreo por Montecarlo e hipercubo latino (McKay, Beckman y Conover 1979), la correlación de rangos de Iman y
Conover (1982), la distribución de Fisher (1953) con la desviación de Butler (1992), la semilla y los resúmenes son de
OGR-CoreBlock 010; el editor de distribuciones, de OGR-CoreBlock 016. Lo propio de este programa: qué datos del talud
son variables, cómo se guardan, el cálculo de las muestras, la cuenta de bloques de las tres roturas y los
resultados.

Se mejora un defecto de la referencia: recorta el FS de los bloques estables a 100 y lo mete en la media y la
desviación (tutorial 6: media 1,3523 y desviación 4,3512 por ese tope; captura 162).

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 025, 026, 151, 153, 154,
156, 162, 170–177; `03_dialogos_de_entrada.md`, `04_resultados_y_salidas.md` y `_notas_sesion.md`), su ayuda
descargada (temas de análisis probabilístico, estadística de los ajustes, variables aleatorias, distribuciones,
probabilidad de rotura, resultados de FS mínimo y medio, estadística de orientaciones, de propiedades de junta, de
geometría, del talud y de cargas, coeficiente de correlación; tutorial 5), los ficheros de los tutoriales 5 y 6 y sus
resultados por lotes (`../Referencias/Ejemplos/`, tutorial 7). Teoría: Hoek, *Practical Rock Engineering*, cap. 8
(factor de seguridad y probabilidad de rotura), en `../Referencias/Bibliografia/`.

## Usuarios / actores

- Geotécnico que diseña con criterio de probabilidad de rotura (bancos de mina, taludes de carretera).
- Las specs 013 (persistencia y banco) y 014 (gráficas), que se apoyan en estas muestras.
- Un agente, por la API (spec 017), que pide el análisis y su resumen sin ventana.

## Historias de usuario

- H1: Como geotécnico quiero dar a las orientaciones una dispersión de Fisher y a la fricción una distribución, y obtener la probabilidad de rotura de cada rotura.
- H2: Como geotécnico quiero ver cada bloque muestreado en la tabla y en 3D.
- H3: Como geotécnico quiero repetir exactamente un análisis (misma semilla).
- H4: Como geotécnico quiero estadísticas del FS que no deformen los bloques que nunca deslizan.

## Requisitos funcionales (EARS)

Ajustes y variables:

- **RF-1** (ubicuo): EL SISTEMA tendrá en «Ajustes del proyecto > Estadística» el tipo de análisis «Deterministic» / «Determinista» (por defecto) o «Probabilistic» / «Probabilístico», el método de muestreo Montecarlo o hipercubo latino (por defecto), el número de muestras (por defecto 1000, de 1 a 1 000 000) y la semilla, constante (por defecto, con valor editable, 10116 por defecto) o variable según la hora.
- **RF-2** (ubicuo): MIENTRAS el análisis sea probabilístico, EL SISTEMA ofrecerá junto a cada dato que la admite un botón de distribución con el editor de OGR-CoreBlock 016 (ninguna, normal, uniforme, triangular, beta, exponencial, lognormal, gamma; la media es el valor del dato; desviación, mínimo y máximo relativos) en: buzamiento, dirección, altura y longitud de la cara del talud; buzamiento, dirección y berma de la cara superior; inclinación general de la base; buzamiento, dirección y distancia de la grieta; peso específico (spec 002); cota del agua encharcada, cota freática y Hu (spec 007); parámetros del modelo de resistencia y ondulación de cada propiedad de junta (spec 003); magnitud de cada carga puntual y relación del punto de aplicación (spec 008); y, con la spec 018, resistencia de la roca intacta. El botón dice la distribución que tiene; un dato que no se usa (la longitud automática, la grieta que no existe) guarda la suya y no se muestrea.
- **RF-3** (ubicuo): EL SISTEMA permitirá dar la variabilidad de las orientaciones de cada familia, y de la familia de juntas basales, por buzamiento y dirección independientes, cada uno con su distribución, o por Fisher (1953), cada orientación con su desviación estándar (Butler 1992: K = (81°/θ)²) o con su K; una orientación sin distribución, con desviación 0 o sin K es fija (decisión 5).
- **RF-4** (opcional): DONDE el modelo de resistencia de una propiedad sea Mohr-Coulomb y su cohesión y su fricción tengan distribución, EL SISTEMA permitirá correlacionarlas con un coeficiente entre −1 y 1 (por defecto −0,5), como correlación de rangos de Iman y Conover (1982).
- **RF-5** (ubicuo): EL SISTEMA tendrá un diálogo «Joint Statistics» / «Estadística de juntas» con todas las variables de las propiedades de junta en una tabla (propiedad, parámetro, distribución, media, desviación, mínimo y máximo relativos), con copiar, pegar y el botón «3σ».
- **RF-6** (ubicuo): EL SISTEMA tratará todo dato sin distribución como exacto (su valor).

Cálculo:

- **RF-7** (evento): CUANDO el tipo pase a probabilístico o cambie un dato en probabilístico, EL SISTEMA generará N muestras de cada variable con el método y la semilla elegidos (una secuencia por variable, que no cambia al añadir o quitar otras) y calculará cada muestra como un modelo determinista completo, con las mismas funciones de las specs 004–009, en todas las combinaciones de juntas de las roturas activas.
- **RF-8** (estado): MIENTRAS calcule, EL SISTEMA lo hará en segundo plano, en varios procesos (decisión 2), con progreso que dice la rotura y Cancelar; al cancelar conservará los resultados anteriores, desfasados, y lo dirá.
- **RF-9** (ubicuo): EL SISTEMA usará el generador de OGR-CoreBlock 010 (PCG64, sin periodo corto) y guardará en el resultado (y en el fichero) la semilla usada, también con semilla variable, que se elige una vez por cálculo para las tres roturas, para poder repetir el análisis.
- **RF-10** (ubicuo): EL SISTEMA calculará además el «bloque medio» de cada rotura: el resultado determinista con todas las variables en su media (el modelo tal cual).

Resultados:

- **RF-11** (ubicuo): EL SISTEMA calculará por rotura la probabilidad de rotura = bloques que fallan (válidos con FS menor que el FS de diseño) / bloques generados, y la probabilidad de deslizamiento = bloques que fallan / bloques válidos; generados son todas las combinaciones de juntas de todas las muestras (decisión 3); y dará los recuentos de generados, válidos, inválidos, que fallan y estables.
- **RF-11b** (opcional; R03-03, 2026-12-26): DONDE la cuña tenga junta basal, cada par de juntas con cada orientación basal será UNA combinación de cada muestra, aunque forme varias cuñas: contará como un bloque generado, válido si forma alguna que pasa el filtro de modos, y fallará una sola vez, con la de menor FS, que es la que entra en las estadísticas. EL SISTEMA lo dirá en el resumen, en el informe y en la API.
- **RF-12** (ubicuo): EL SISTEMA contará como inválida la combinación que no forma bloque con la muestra; con la spec 015, también la que excluye el filtro de modos.
- **RF-13** (ubicuo): EL SISTEMA contará los bloques infinitamente estables (y los de vuelco en el tope de su búsqueda, spec 006) como estables en la probabilidad de rotura, los separará en las estadísticas del FS (número y proporción aparte) y calculará media, desviación (n − 1), mínimo y máximo del FS solo con los bloques de FS finito, salvo con el tope de RF-14.
- **RF-14** (ubicuo, R02-09): EL SISTEMA dará por defecto las estadísticas de la cuña y la plana con el FS recortado a 100, el convenio de la referencia (los infinitos toman el tope), diciendo el tope y cuántos FS lo toman; el usuario podrá cambiarlo o quitarlo. Los recuentos, las probabilidades, el FS mínimo y la tabla no cambian.
- **RF-15** (ubicuo): EL SISTEMA mostrará en el título de cada vista la probabilidad de rotura con su criterio («Wedge PF (FS < 1): 0.342»), en tanto por uno o por ciento según las opciones de presentación, y en la barra de estado el FS mínimo de cada rotura.
- **RF-16** (ubicuo): EL SISTEMA mostrará en la tabla una fila por bloque muestreado con su número de muestra, sus datos muestreados y sus resultados, y dibujará al principio el bloque de FS mínimo; «Show Mean FS Result» / «Ver el de FS medio» y «Show Minimum FS Result» / «Ver el de FS mínimo», en el menú «Resultados» y en el buscador de órdenes, cambian entre ese bloque y el bloque medio.
- **RF-17** (ubicuo): EL SISTEMA dará junto a la probabilidad de rotura el índice de fiabilidad con la hipótesis normal, β = (μ − FS_d)/σ, y con la lognormal, β_LN = ln((μ/FS_d)/√(1 + V²))/√(ln(1 + V²)), V = σ/μ, de los FS finitos, diciendo la hipótesis de cada uno (decisión 4).
- **RF-18** (estado): MIENTRAS el análisis sea probabilístico, EL SISTEMA dejará gris el análisis de sensibilidad y la optimización del sostenimiento diciendo «Solo en análisis determinista», y calculará el sostenimiento con el espaciado dado; persistencia, diseño de banco y gráficas acumuladas llegan con las specs 013 y 014.
- **RF-19** (ubicuo): EL SISTEMA tendrá «Probabilistic Summary…» / «Resumen probabilístico…» en el menú «Resultados» y en el buscador de órdenes, gris en determinista diciendo por qué: una ventana no modal con, por rotura, los recuentos de RF-11, las probabilidades, las estadísticas de RF-13 con su criterio, los índices de RF-17, el método, el número de muestras y la semilla usada, la casilla del tope de RF-14 con su valor, y copiar como tabla.
- **RF-20** (estado): MIENTRAS el análisis sea probabilístico, EL SISTEMA mostrará en la tabla de orientaciones la estadística de cada familia (`set_statistics` de OGR-CoreBlock 016a), y la importación de planos medios (spec 003) dará a cada familia importada Fisher con su K (OGR-CoreBlock 011).
- **RF-21** (ubicuo): EL SISTEMA ofrecerá por la API sin ventana: los ajustes de estadística (con los demás ajustes), las distribuciones de cada dato con las operaciones de su sección, el resumen probabilístico de cada rotura (con o sin tope) y el modelo de una muestra (spec 017 lo expone por MCP).
- **RF-22** (ubicuo): EL SISTEMA guardará las distribuciones, los ajustes de estadística y los resultados probabilísticos en el fichero (formato 12); los ficheros 1–11 abren sin distribuciones y en determinista.

## Requisitos no funcionales

- Validación numérica (regla 1):
  (a) el muestreo, las distribuciones y los resúmenes se validan en OGR-CoreBlock 010;
  (b) la cuenta y los resúmenes, contra los resultados por lotes del programa de referencia (exactos: es la misma
  aritmética sobre sus FS): tutorial 6, sus 1634 FS de cuña con 500 muestras × 6 parejas generadas, dan probabilidad
  de rotura 0,3433 y de deslizamiento 0,6304 y, con el tope de 100 (RF-14), media 1,3523, desviación 4,3512, mínimo
  0,5903, máximo 100 e índice lognormal −0,5857 (captura 162, cuatro decimales); tutorial 5, sus FS de cuña, plana y
  vuelco dan 1033/3000, 471/2000 y 487/2000;
  (c) el bloque medio del tutorial 5 (RF-10) contra sus resultados por lotes: cuñas 1–3 1,31387316799146, 1–4 y 3–4
  0,83909963117728, plana 0,83909963117728 (1e-9) y vuelco 0,820387948987517 (1e-6, la búsqueda del vuelco);
  (d) el tutorial 5 entero (1000 muestras, hipercubo latino) contra la probabilidad de rotura que da su texto, con
  tolerancia estadística porque el generador es otro: 0,342 (cuña), 0,236 (plana), 0,243 (vuelco), dentro de ±3
  errores estándar binomiales con n = 1000 muestras (≈ ±0,045 en la cuña, ±0,040 en plana y vuelco);
  (e) con todas las desviaciones nulas, cada muestra da el resultado determinista y la probabilidad es 0 o 1
  (identidad);
  (f) solución cerrada: plano seco sin cohesión, FS = tan φ/tan ψ, con φ normal truncada: P(FS < 1) = P(φ < ψ) de
  esa normal truncada; con 2000 muestras de hipercubo latino, ±0,001 (decisión 12);
  (g) distribuciones contra las del programa de referencia (tutorial 5 por lotes, 499 muestras sin el bloque medio):
  el ángulo de la cara superior, el buzamiento de deslizamiento de la plana y el FS de la plana, prueba de
  Kolmogorov-Smirnov de dos muestras a nivel 0,01 (decisión 13).
- Rendimiento: 1000 muestras × 3 roturas del tutorial 5 en < 10 s en el PC de desarrollo con los procesos en paralelo
  (decisión 2).
- Memoria (2026-12-21, decisión 18): cada proceso del grupo arranca con un hilo de BLAS, y el entorno de la ventana
  queda como estaba después de crearlos.
- Reproducibilidad: misma semilla y mismos datos dan resultados idénticos bit a bit en la misma máquina, en serie y en
  paralelo.

## UX

Reglas: B2 (segundo plano con Cancelar), B5 (probabilidad en el título con su criterio escrito), B6 (RF-18, RF-19),
B11 (bloques infinitamente estables fuera de la media), B12. Humane by Design: el cálculo largo se puede cancelar y
la ventana no se bloquea.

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

Lista de OGR-GUI que aplica: Diálogo, Acción y entrada de menú, Barra de estado, Proceso largo, Texto.

## Casos límite

- Ninguna variable con distribución: se calcula y el resumen avisa de que equivale al determinista.
- Ninguna muestra forma bloque en una rotura: probabilidad 0 con «0 bloques válidos de N generados», no «0 %» sin más.
- Todas las muestras infinitamente estables: estadísticas del FS «no aplicables»; probabilidad 0.
- Una distribución que no se define con la media del dato (lognormal de una cohesión 0, truncada vacía): el editor la
  rechaza en línea; si el dato cambia después, el cálculo de esa rotura falla diciendo qué variable y por qué.
- Fisher con K muy grande o desviación 0: orientación fija.
- Más de 100 000 muestras: el diálogo de ajustes pide confirmación con el tiempo estimado.
- Un dato con distribución que no se usa (grieta que no existe, longitud automática, cota freática con otro método,
  familia excluida): no se muestrea ni sale en la tabla.

## Fuera de alcance

- Distribuciones y muestreo (OGR-CoreBlock 010).
- Persistencia y diseño de banco (spec 013); gráficas (spec 014).
- Métodos de fiabilidad de primer orden (FORM) o estimación puntual.
- (La resistencia a corte como variable, con su coeficiente de variación, la añade R02-19.)
- La presión dada del agua de una junta, los coeficientes sísmicos y las capacidades del sostenimiento como variables
  (el formato de la referencia los admite; su ayuda de estadística no los lista; decisión 15).
- La probabilidad del bloque crítico de cada muestra en lugar de todas las combinaciones (decisión 3).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Los casos (b)–(g) de la validación dentro de su tolerancia.
- [x] Demostración manual de un análisis de 1000 muestras con Cancelar, en los dos idiomas y los dos temas.
- [x] Lista UX marcada.

## Recibido de la spec 002 (2026-12-08)

Decisión de la propietaria al reevaluar la 002: el botón de distribución de la geometría del talud
(antes RF-20 de la 002) es de esta spec. Datos que la admiten, según la captura 177 y las notas de
sesión del programa de referencia: dirección de buzamiento, altura y longitud de la cara del talud;
buzamiento, dirección y berma de la cara superior; inclinación general de la base; buzamiento,
dirección y distancia de la grieta; peso específico. El buzamiento de la cara del talud no la admite
(el diseño de banco, spec 013, lo barre). **Corregido por la decisión 7**: el buzamiento de la cara sí la admite.

## Recibido de la spec 003 (2026-12-08)

Al reevaluar la 003 (su decisión 5) pasó aquí (RF-19 de su borrador): MIENTRAS el análisis sea
probabilístico, la tabla de orientaciones muestra las columnas de estadística de orientación
(buzamiento y dirección con distribución, o Fisher con desviación o K: `set_statistics` de la tabla
común de OGR-CoreBlock 016a) y la importación de planos medios trae también la K de Fisher de cada
familia (OGR-CoreBlock 011). Necesita una versión nueva del formato del proyecto. Es el RF-20.

## Decisiones de la reevaluación (2026-12-11)

Clarificación contra el código de las specs 001–011, OGR-CoreBlock `v0.1.2`, la ayuda y el análisis de interfaz de
la referencia, los ficheros de los tutoriales 5 y 6 y sus resultados por lotes. Las cinco dudas del borrador se
cierran con la propietaria (1, 2) o con la documentación (3, 4, 5).

1. **Se guardan los resultados (RF-22; propietaria; antes duda 5).** Como en determinista: una fila por bloque
   muestreado con sus datos y resultados, el resumen, la semilla y los valores muestreados; la fila del vuelco sin su
   lista de bloques, que se recalcula al ver esa muestra. El fichero crece unos megabytes con 1000 muestras y abre con
   los resultados al instante.
2. **Procesos en paralelo (RF-8, NFR; propietaria; antes duda 4).** Medido: ~27 ms por muestra para las tres roturas
   del tutorial 5 en un núcleo (1000 muestras ≈ 27 s); con 8 procesos ≈ 5 s, más ≈ 2 s al arrancarlos la primera vez.
   Se calcula en procesos (núcleos − 1, como mucho 16), con el objetivo de 1000 × 3 en < 10 s; el resultado es el
   mismo bit a bit que en serie. Reescribir los análisis para calcular muchos modelos a la vez queda fuera, como en la
   spec 011.
3. **Se cuentan todas las combinaciones de cada muestra (RF-11; antes duda 1).** Es la definición de la ayuda de la
   referencia («Number of Blocks Generated = total number of blocks formed from the Deterministic run of each
   realization»: hasta m·n(n − 1)/2 en cuña) y la del tutorial 5 (2049/6000, 943/4000, 972/4000); sus resultados por
   lotes la confirman (decisión 8). Mezcla bloques de distinto tamaño, como dice el borrador; la probabilidad del
   crítico de cada muestra queda fuera.
4. **Índice de fiabilidad (RF-17; antes duda 2).** La referencia da el lognormal con FS crítico 1: su RI = −0,5857 del
   tutorial 6 sale exacto de su media 1,3523 y desviación 4,3512 recortadas (es `reliability_index` de OGR-CoreBlock
   010). Aquí se dan los dos (normal y lognormal), con el FS de diseño en lugar de 1 (β de μ/FS_d y σ/FS_d con la
   misma función del núcleo: con FS_d = 1 es el de la referencia) y solo con los FS finitos; con el tope de RF-14 se
   reproduce el de la referencia.
5. **Fisher por orientación, método por familia (RF-3; antes duda 3).** El fichero del tutorial 5 guarda la
   desviación de Fisher en cada junta (`FisherStDv` 7 en la junta 2 y 4 en la 4) y el método (buzamiento y dirección,
   o Fisher con desviación o K) en cada familia, también en la de juntas basales. Es lo que da la tabla común de
   OGR-CoreBlock 016a (`set_statistics` por tabla, la dispersión por fila).
6. **Cada dato lleva su distribución en su sección (RF-2, RF-22).** Como los editores comunes de OGR-CoreBlock 016
   (`JointProperty.distributions`, la estadística de cada fila de orientación): las distribuciones de la geometría,
   del agua y del punto de aplicación en su sección por la clave del dato; las de una propiedad en la propiedad, con
   su correlación; la estadística en cada orientación y el método en cada familia; la de una carga puntual en la
   carga. Así se mueven con su dato al borrar o reordenar filas. La media es siempre el valor del dato. Formato 12.
7. **El buzamiento de la cara del talud admite distribución (RF-2).** Lo «recibido de la spec 002» decía que no, pero
   el tutorial 5 le da una normal (σ 3°, ±9°) y la ayuda («Slope Face dip, dip direction, and length») la lista: es
   una anomalía de aquella nota, que se corrige aquí (regla 6). La altura la admite (el fichero de la referencia tiene
   su estadística y la captura 177, según la spec 002). La spec 013 barrerá el buzamiento por su cuenta.
8. **El bloque medio va aparte (RF-10).** Los resultados por lotes de la referencia ponen como última fila de cada
   rotura el bloque medio (la plana 45/052 con la cara superior a 5°, FS 0,83909963117728) y lo cuentan entre sus N
   muestras (tutorial 6: 1030/3000 = 0,3433 con él). Aquí las N muestras son todas aleatorias y el bloque medio es
   aparte; la diferencia es de una muestra en N. Anomalía de la referencia, apuntada (regla 6), no se sigue.
9. **La semilla variable se elige una vez por cálculo (RF-9).** El anfitrión del cálculo la elige antes de calcular
   las roturas, así las tres usan las mismas muestras; el resultado guarda la usada. La huella del modelo no incluye
   el valor de la semilla cuando es variable.
10. **En probabilístico no se optimiza el sostenimiento (RF-18).** Cada muestra se calcula con el espaciado dado de
    la malla; la casilla de optimización queda gris diciendo por qué.
11. **La fila de un bloque muestreado (RF-16).** La fila determinista de ese bloque con su número de muestra, los
    valores muestreados y los datos del talud que las columnas leen del proyecto (altura, ángulo de la cara y peso
    específico de la muestra). La vista dibuja la muestra con su modelo, rehecho con esos valores.
12. **Caso cerrado con hipercubo latino (NFR f).** El borrador pedía 100 000 muestras de Montecarlo a ±0,005: unos
    2 min con los procesos. Con una sola variable monótona, el hipercubo latino pone una muestra en cada intervalo de
    probabilidad 1/N: el error de la probabilidad es menor que 1/N. Con 2000 muestras, ±0,001.
13. **Distribuciones contra la referencia (NFR g).** El borrador decía «media y dispersión de cada columna»: se
    comparan por Kolmogorov-Smirnov de dos muestras (nuestras 1000 de hipercubo latino contra sus 499 de Montecarlo,
    sin su bloque medio). Su fichero por lotes es el del tutorial final (Montecarlo, 500 muestras; la correlación −1
    de su propiedad 1 no actúa: solo su fricción tiene distribución).
14. **Correlación de rangos (RF-4).** La referencia no dice cómo correlaciona; OGR-CoreBlock 010 usa la de rangos de
    Iman y Conover (1982), que no cambia la distribución de cada variable.
15. **Variables de la ayuda (RF-2).** Se ofrecen las que listan la ayuda de estadística y el borrador; las que su
    formato admite y su ayuda no lista quedan fuera (Fuera de alcance).
16. **El resumen probabilístico (RF-19).** El borrador no decía dónde se leen los recuentos, las estadísticas y la
    semilla; la referencia los pone al pie del histograma (spec 014) y en el informe (spec 016). Se añade una ventana
    propia, que la 014 y la 016 reutilizan.
17. **Tanto por uno o por ciento (RF-15).** Opción nueva de las opciones de presentación de la spec 010 (la
    referencia: «Show probability of failure as percentage»), fuera de la huella del modelo.
18. **Un hilo de BLAS en cada proceso del grupo (NFR de memoria; 2026-12-21).** Al importar NumPy y SciPy, cada proceso
    reservaba un búfer de BLAS por hilo de la máquina: 1,48 GB comprometidos por proceso en el PC de desarrollo, unos
    25 GB con 16 procesos, para muestras que calculan lotes pequeños y no ganan nada con esos hilos (medido en R01-19:
    la misma velocidad con uno). El límite (`OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS` a 1) solo vale
    si está en el entorno antes de que el proceso importe NumPy: se pone en el entorno de la ventana mientras se crea el
    grupo y se le dan las tareas (Python crea los procesos al pedir tareas, no con el grupo) y después se devuelve lo
    que había, también con dos cálculos a la vez. Con él, 0,036 GB por proceso. Lo avisó OGR InfraBlock (su R01-30,
    `Promps/2026_12_18_infrablock_avisa_suprablock_hilos_de_blas.md`); el modelo es el suyo y el de OGR FEM2D. El
    bloqueo que InfraBlock tenía con el proyecto en los `initargs` no aplica: aquí el modelo va con cada tarea.
    Alternativa descartada: ponerlo dentro del proceso, al empezar, que llega tarde (NumPy ya está importado al leer
    la tarea).
