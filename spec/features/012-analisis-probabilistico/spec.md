# Spec 012 — Análisis probabilístico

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

Fase 6 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-010 Distribuciones, muestreo y resultados probabilísticos | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.3.0` o posterior |
| C-016c Editores comunes (parte c: distribuciones y normas) | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (su parte c: distribuciones y normas) (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.3.0` o posterior |
| S-004 Rotura en cuña | este repositorio | **dura** | `004-rotura-en-cuna` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-005 Rotura plana | este repositorio | **dura** | `005-rotura-plana` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-006 Rotura por vuelco | este repositorio | **dura** | `006-rotura-por-vuelco` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-011 Importación de juntas | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.3.0` o posterior |

La necesitan (dependencia dura): S-013, S-014.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Las orientaciones y las resistencias de las juntas no se conocen con exactitud. En el análisis
probabilístico cada dato con distribución se muestrea N veces; cada muestra es un modelo
determinista completo que forma sus bloques en las tres roturas, y de todos los bloques resulta una
distribución del FS y una probabilidad de rotura. Esta spec define qué datos pueden ser aleatorios,
cómo se muestrean, cómo se cuentan los bloques, qué se informa (probabilidad de rotura y de
deslizamiento, bloque de FS mínimo y bloque medio, estadísticas) y cómo se tratan los bloques
infinitamente estables. Las distribuciones, el muestreo por Montecarlo e hipercubo latino (McKay,
Beckman y Conover 1979), la correlación de Iman y Conover (1982), la distribución de Fisher (1953)
para orientaciones y la semilla son de OGR-CoreBlock 010; el editor de distribuciones, de
OGR-CoreBlock 016. Lo propio de este programa: qué datos del talud son variables, la cuenta de
bloques de las tres roturas y los resultados.

Se mejora un defecto de la referencia: recorta el FS de los bloques estables a 100 y lo mete en la
media y la desviación (tutorial 6: media 1,35 y desviación 4,35 por ese tope; captura 162).

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 025, 026,
151, 153, 154, 156, 162, 170–177; `03_dialogos_de_entrada.md` y `04_resultados_y_salidas.md`) y su
ayuda descargada (temas de análisis probabilístico, variables aleatorias, estadística, probabilidad
de rotura, resultado de FS mínimo y medio, estadística de orientaciones, de propiedades, de geometría
y de cargas, coeficiente de correlación). Teoría: Hoek, *Practical Rock Engineering*, cap. 8 (factor
de seguridad y probabilidad de rotura), en `../Referencias/Bibliografia/`.

Depende de: specs 001–010; OGR-CoreBlock 010 y 016.

## Usuarios / actores

- Geotécnico que diseña con criterio de probabilidad de rotura (bancos de mina, taludes de carretera).
- Las specs 013 (persistencia y banco) y 014 (gráficas), que se apoyan en estas muestras.

## Historias de usuario

- H1: Como geotécnico quiero dar a las orientaciones una dispersión de Fisher y a la fricción una distribución, y obtener la probabilidad de rotura de cada rotura.
- H2: Como geotécnico quiero ver cada bloque muestreado en la tabla y en 3D.
- H3: Como geotécnico quiero repetir exactamente un análisis (misma semilla).
- H4: Como geotécnico quiero estadísticas del FS que no deformen los bloques que nunca deslizan.

## Requisitos funcionales (EARS)

Ajustes y variables:

- **RF-1** (ubicuo): EL SISTEMA tendrá en «Ajustes del proyecto > Estadística» el tipo de análisis «Deterministic» / «Determinista» (por defecto) o «Probabilistic» / «Probabilístico», el método de muestreo Montecarlo o hipercubo latino (por defecto), el número de muestras (por defecto 1000) y la semilla, constante (por defecto, con valor editable) o variable según la hora.
- **RF-2** (ubicuo): EL SISTEMA permitirá distribución, con el editor de OGR-CoreBlock 016 (normal, uniforme, triangular, beta, exponencial, lognormal, gamma; media, desviación, mínimo y máximo relativos), en: geometría del talud (spec 002, RF-20), peso específico, cota del agua encharcada, cota freática y Hu (spec 007), parámetros de resistencia y ondulación de cada propiedad de junta, magnitud de cargas puntuales y relaciones del punto de aplicación (spec 008), y, con flexión, resistencia de la roca intacta.
- **RF-3** (ubicuo): EL SISTEMA permitirá dar la variabilidad de cada orientación por buzamiento y dirección independientes, cada uno con su distribución, o por Fisher (1953) con desviación estándar o con K.
- **RF-4** (opcional): DONDE el modelo de resistencia sea Mohr-Coulomb y la cohesión y la fricción sean aleatorias, EL SISTEMA permitirá correlacionarlas con un coeficiente (por defecto −0,5).
- **RF-5** (ubicuo): EL SISTEMA tendrá un diálogo «Joint statistics» / «Estadística de juntas» con todas las variables de las propiedades en una tabla (propiedad, distribución, media, desviación, mínimo y máximo relativos), con copiar, pegar y el botón «3σ».
- **RF-6** (ubicuo): EL SISTEMA tratará todo dato sin distribución como exacto (su valor).

Cálculo:

- **RF-7** (evento): CUANDO el tipo pase a probabilístico o cambie un dato en probabilístico, EL SISTEMA generará N muestras de cada variable con el muestreo y la semilla elegidos y calculará para cada muestra todas las combinaciones de las tres roturas activas.
- **RF-8** (estado): MIENTRAS calcule, EL SISTEMA lo hará en segundo plano con progreso por rotura y Cancelar; al cancelar conservará los resultados anteriores y lo dirá.
- **RF-9** (ubicuo): EL SISTEMA usará un generador de números aleatorios de calidad sin repetición de periodo corto y guardará en el proyecto y en el informe la semilla usada, también con semilla variable, para poder repetir el análisis.
- **RF-10** (ubicuo): EL SISTEMA calculará además el «bloque medio»: el resultado determinista con todas las variables en su media.

Resultados:

- **RF-11** (ubicuo): EL SISTEMA calculará por rotura la probabilidad de rotura = bloques que fallan (FS menor que el FS de diseño) / bloques generados, y la probabilidad de deslizamiento = bloques que fallan / bloques válidos, y dará los recuentos de generados, válidos, inválidos, que fallan y estables.
- **RF-12** (ubicuo): EL SISTEMA contará como inválido el bloque que no se forma con la muestra y el que excluye el filtro de modos (spec 015).
- **RF-13** (ubicuo): EL SISTEMA contará los bloques infinitamente estables como estables en la probabilidad de rotura, los separará en las estadísticas del FS (número y proporción aparte) y calculará media, desviación, mínimo y máximo del FS solo con los bloques de FS finito, diciéndolo junto a cada estadística.
- **RF-14** (no deseado): SI el usuario pide estadísticas con un tope de FS (para comparar con la referencia), ENTONCES EL SISTEMA las dará como opción explícita con el tope escrito en la etiqueta, nunca por defecto.
- **RF-15** (ubicuo): EL SISTEMA mostrará en el título de cada vista la probabilidad de rotura (en tanto por uno o por ciento según las opciones) y en la barra de estado el FS mínimo de cada rotura.
- **RF-16** (ubicuo): EL SISTEMA mostrará en la tabla una fila por bloque muestreado con su número de muestra, sus datos muestreados y sus resultados, y dibujará al principio el bloque de FS mínimo, con «Ver el de FS medio» para el bloque medio.
- **RF-17** (ubicuo): EL SISTEMA dará el índice de fiabilidad (media menos FS de diseño entre desviación, de los FS finitos) junto a la probabilidad de rotura, diciendo que supone normalidad [NECESITA ACLARACIÓN: definición].
- **RF-18** (estado): MIENTRAS el análisis sea probabilístico, EL SISTEMA dejará gris el análisis de sensibilidad y la optimización del sostenimiento diciendo por qué, y activará persistencia, diseño de banco y gráficas acumuladas (specs 013 y 014).

## Requisitos no funcionales

- Validación numérica: (a) el muestreo se valida en OGR-CoreBlock 010; (b) aquí, contra el
  programa de referencia, con tolerancia estadística porque su generador es otro: probabilidad de
  rotura dentro de ±3 errores estándar binomiales (con 1000 muestras, unos ±0,045 para p ≈ 0,3);
  tutorial 5: 0,342 (cuña), 0,236 (plana), 0,243 (vuelco); tutorial 6: 0,343 / 0,234 / 0,25, con
  probabilidad de deslizamiento de la cuña 0,6304; (c) con todas las desviaciones nulas, cada
  muestra da el resultado determinista y la probabilidad es 0 o 1 (identidad); (d) con 100 000
  muestras de un caso con solución cerrada (plano con fricción normal y FS lineal en tan φ), la
  probabilidad coincide con la normal teórica a ±0,005; (e) los ficheros de resultados por lotes de
  los tutoriales 5 y 6 (en `../Referencias/Ejemplos/`) dan media y dispersión de cada columna para
  comparar distribuciones (prueba de Kolmogorov-Smirnov a nivel 0,01).
- Rendimiento: 1000 muestras × 3 roturas × 6 pares en < 10 s en el PC de desarrollo, por lotes en
  el núcleo (principio 6) [NECESITA ACLARACIÓN: objetivo].
- Reproducibilidad: misma semilla y mismos datos dan resultados idénticos bit a bit en la misma
  máquina.

## UX

Reglas: B2 (segundo plano con Cancelar), B5 (probabilidad en el título con su criterio escrito), B6
(RF-18), B11 (bloques infinitamente estables fuera de la media), B12. Humane by Design: el cálculo
largo se puede cancelar y la ventana no se bloquea.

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

Lista de OGR-GUI que aplica: Diálogo, Acción y entrada de menú, Barra de estado, Proceso largo, Texto.

## Casos límite

- Ninguna variable con distribución: se calcula y se avisa de que equivale al determinista.
- Ninguna muestra forma bloque en una rotura: probabilidad 0 con «0 bloques generados», no «0 %» sin más.
- Todas las muestras infinitamente estables: estadísticas del FS «no aplicables»; probabilidad 0.
- Distribución truncada con mínimo mayor que el máximo: se rechaza en el editor.
- Fisher con K muy grande o desviación 0: orientación fija.
- Más de 100 000 muestras: se pide confirmación por el tiempo estimado, no por el número.

## Fuera de alcance

- Distribuciones y muestreo (OGR-CoreBlock 010).
- Persistencia y diseño de banco (spec 013); gráficas (spec 014).
- Métodos de fiabilidad de primer orden (FORM) o estimación puntual.

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Los casos (b)–(e) de la validación dentro de su tolerancia.
- [ ] Demostración manual de un análisis de 1000 muestras con Cancelar, en los dos idiomas y los dos temas.
- [ ] Lista UX marcada.

## Recibido de la spec 002 (2026-12-08)

Decisión de la propietaria al reevaluar la 002: el botón de distribución de la geometría del talud
(antes RF-20 de la 002) es de esta spec. Datos que la admiten, según la captura 177 y las notas de
sesión del programa de referencia: dirección de buzamiento, altura y longitud de la cara del talud;
buzamiento, dirección y berma de la cara superior; inclinación general de la base; buzamiento,
dirección y distancia de la grieta; peso específico. El buzamiento de la cara del talud no la admite
(el diseño de banco, spec 013, lo barre).

## Recibido de la spec 003 (2026-12-08)

Al reevaluar la 003 (su decisión 5) pasó aquí (RF-19 de su borrador): MIENTRAS el análisis sea
probabilístico, la tabla de orientaciones muestra las columnas de estadística de orientación
(buzamiento y dirección con distribución, o Fisher con desviación o K: `set_statistics` de la tabla
común de OGR-CoreBlock 016a) y la importación de planos medios trae también la K de Fisher de cada
familia (OGR-CoreBlock 011). Necesita una versión nueva del formato del proyecto.

## Dudas abiertas

- [NECESITA ACLARACIÓN: ¿la probabilidad de rotura cuenta los bloques de todas las combinaciones de una muestra (como la referencia: hasta m·n(n−1)/2 en cuña) o solo el crítico de cada muestra? Lo primero mezcla bloques de distinto tamaño.]
- [NECESITA ACLARACIÓN: definición exacta del índice de fiabilidad que se informa (la referencia da RI = −0,5857 en el tutorial 6 con media y desviación deformadas por el tope).]
- [NECESITA ACLARACIÓN: ¿las orientaciones de Fisher se muestrean por junta (cada orientación de la familia con su dispersión) o por familia?]
- [NECESITA ACLARACIÓN: objetivo de rendimiento aceptable para 1000 y 10 000 muestras.]
- [NECESITA ACLARACIÓN: ¿se guardan las muestras en el proyecto o solo los datos y la semilla (se recalculan al abrir)?]
