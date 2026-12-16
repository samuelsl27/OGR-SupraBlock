# Spec 015 — Filtro de modos y escala de bloques

> Estado: hecha (2026-12-12), con el OK de la propietaria a la demostración. La propietaria pidió reevaluarla contra el
> código y la bibliografía, planificarla y hacer todas sus tareas en una vez; contestó ese día la única duda que ninguna
> fuente resolvía (decisión 3, cómo se escala el bloque plano). **Cambiada por R01-12 (2026-12-16)**: junto al filtro,
> un volumen y un peso mínimos; los bloques menores quedan fuera de los resultados y cuentan como válidos que no fallan
> (RF-18 a RF-21; formato 19). **Cambiada por R01-25 (2026-12-16)**: la longitud automática ya no es por metro
> sino de 25 m, así que el bloque plano se escala entero también con ella (la decisión 3 por metro solo vale con una
> longitud dada de 1 m).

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
| C-006 Equilibrio de bloque rígido | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio la incluye (`mode_allowed`) |
| C-013 Escalado de bloques | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio la incluye (`scale_block`, `block_measures`) |
| S-004 Rotura en cuña | este repositorio | **dura** | `004-rotura-en-cuna` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-005 Rotura plana | este repositorio | **dura** | `005-rotura-plana` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-010 Vistas y resultados | este repositorio | **dura** | `010-vistas-y-resultados` en `spec/completed/` y «Hecho»: la tabla, el detalle y la barra de estado |
| S-012 Análisis probabilístico | este repositorio | **dura** | `012-analisis-probabilistico` en `spec/completed/` y «Hecho»: los excluidos cuentan como inválidos (su RF-12) |
| S-013 Persistencia y diseño de banco | este repositorio | **dura** | `013-persistencia-y-diseno-de-banco` en `spec/completed/` y «Hecho»: no se combina con el escalado (su RF-6) |
| S-016 Informe y exportación | este repositorio | blanda | en `spec/completed/`: el informe dice el filtro y los límites (RF-3, RF-15) |

La necesitan (dependencia dura): ninguna todavía.

Comprobación del 2026-12-12 (paso 0 de la clarificación, del plan y de las tareas), con la `v0.1.5` de
OGR-CoreBlock fijada en `pyproject.toml` e instalada desde su etiqueta:

- C-006 y C-013: **hechas**. El roadmap de OGR-CoreBlock marca las dos «Hecho» (2026-12-07); la columna «Versión» da
  0.1.0 y 0.2.0, pero no hay etiqueta `v0.2.0` y el código de las dos está en la `v0.1.5` fijada
  (`ogr_coreblock.mechanics.mode_allowed`, `ogr_coreblock.geometry.scale_block`, `block_measures`,
  `scaled_half_spaces`). Es la misma discrepancia de la columna «Versión» que anotaron las specs 002, 003 y 007: el
  código está en la etiqueta fijada, así que cuentan como hechas. El borrador pedía «`v0.2.0` o posterior»; se cambia
  a «la etiqueta la incluye», como en la 007.
- S-004, S-005, S-010, S-012 y S-013: **hechas** (`spec/completed/`, roadmap «Hecho»). S-010, S-012 y S-013 no
  estaban en la tabla del borrador aunque su texto las nombraba («Depende de: specs 004, 005, 010 y 012… la spec 013
  excluye el escalado»): se añaden. El mapa de `../../00_ROADMAP.md` da para S-015 solo C-006, C-013, S-004 y S-005:
  se avisa a la propietaria (regla 10).
- S-016 (blanda): no hecha. El informe no existe todavía; el resultado de cada rotura lleva el filtro y los límites
  usados para que la 016 los escriba (plan, «Cómo se conecta lo que falta»).

Última reevaluación: 2026-12-12 (`/sdd-clarify`, decisiones abajo).

## Contexto y objetivo

Dos herramientas de análisis cambian **qué bloques cuentan** y **de qué tamaño son**:

- El **filtro de modos de rotura** excluye de los resultados los bloques de cuña y planos con un modo concreto
  (deslizar por las dos juntas, solo por una, solo por la basal o con ella, infinitamente estables, que deslizan talud
  arriba, que pierden contacto con las juntas). Los excluidos pasan a ser «inválidos»: cambian la probabilidad de
  rotura, las gráficas y las exportaciones. Sirve, por ejemplo, para saber la probabilidad de deslizar solo por la
  junta 1. Es distinto del filtro de resultados de la spec 010, que solo oculta filas y no cambia la probabilidad.
- El **escalado de bloques** reduce el bloque máximo a lo observado en campo (longitud de traza, persistencia,
  volumen o peso). El cálculo del escalado de un poliedro es de OGR-CoreBlock 013; aquí se define qué parámetros
  ofrece cada rotura, respecto a qué punto se escala y cómo se combinan.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 122 y 123;
`03_dialogos_de_entrada.md` y `_notas_sesion.md`, «Análisis complementarios»); su ayuda descargada (temas «Failure Mode
Filter», «Scale Block» y su figura del diálogo de la cuña); la ayuda y el tutorial de tamaño de cuña de su programa de
cuñas («Scale Wedge», «Failure Mode Filter»), la de su programa de rotura plana («Scale Wedge»); la teoría de cuñas
tetraédricas de su programa de cuñas (modos de movimiento); y los ficheros de sus tutoriales instalados (los datos de
`failureModeFilter`, `scaleWedge` y `scalePlanar`).

## Usuarios / actores

- Geotécnico que ajusta el tamaño de los bloques a las trazas medidas o estudia un modo concreto.

## Historias de usuario

- H1: Como geotécnico quiero excluir las cuñas que se separan de las juntas o que deslizan talud arriba, porque no son físicas en mi talud.
- H2: Como geotécnico quiero la probabilidad de deslizar solo por la junta 1.
- H3: Como geotécnico quiero limitar la cuña a la traza de 10 m que veo en la cara.
- H4: Como geotécnico quiero limitar el bloque plano a un volumen máximo observado.

## Requisitos funcionales (EARS)

Filtro de modos:

- **RF-1** (ubicuo): EL SISTEMA tendrá «Failure Mode Filter…» / «Filtro de modos de rotura…» en el menú
  «Análisis», para cuña y plana, con la casilla «Aplicar el filtro de modos», el botón «Seleccionar todo» y las
  opciones, todas marcadas por defecto, en dos grupos: **juntas** (admitir deslizar por las juntas 1 y 2, solo por la
  junta 1, solo por la junta 2, solo por la junta basal, por la junta 1 y la basal, por la junta 2 y la basal) y
  **bloques** (admitir bloques infinitamente estables, que deslizan talud arriba y que pierden contacto con las
  juntas). Las tres opciones de la junta basal solo actúan con la forma de cuña «junta basal» y lo dicen.
- **RF-2** (estado): MIENTRAS el filtro esté aplicado, EL SISTEMA excluirá todo bloque cuyo modo esté desmarcado
  (decisión 5) y lo tratará como no formado en la tabla, las vistas, el bloque crítico y el FS mínimo, la probabilidad
  de rotura (lo cuenta como generado e inválido, spec 012), las gráficas, las exportaciones, la sensibilidad, el
  sostenimiento optimizado y el diseño de banco.
- **RF-3** (ubicuo): EL SISTEMA dirá en la barra de estado que hay un filtro de modos aplicado y qué excluye, y lo
  guardará en el resultado de cada rotura para el informe (spec 016).
- **RF-4** (opcional): DONDE el usuario lo pida en la tabla, EL SISTEMA mostrará también los bloques excluidos por el
  filtro, distinguidos de los demás también sin color y con el modo que los excluye; no se eligen para las vistas.
- **RF-5** (no deseado): SI el filtro excluye todos los bloques de una rotura, ENTONCES EL SISTEMA dirá en su vista y
  en su tabla «El filtro de modos excluye todos los bloques», distinto de «No se forma ningún bloque».
- **RF-6** (ubicuo): EL SISTEMA no aplicará el filtro de modos al vuelco y lo dirá en el diálogo.

Escalado:

- **RF-7** (ubicuo): EL SISTEMA tendrá «Scale Block…» / «Escalar bloque…» en el menú «Análisis», para la rotura de
  la vista activa (cuña o plana), con una tabla «Tipo · Valor actual · Valor de escala» y una casilla por parámetro;
  el valor actual es el del bloque en vista (con su escala, «—» sin bloque) y el valor de escala de un parámetro sin
  marcar es su valor actual. Con otra vista activa, la orden está gris y dice por qué.
- **RF-8** (ubicuo): EL SISTEMA ofrecerá en la cuña: la longitud de traza de la junta 1, de la junta 2, de la grieta y
  de la junta basal (la mayor de su traza en la cara del talud y en la superior), su persistencia máxima (la mayor
  distancia entre dos puntos de su cara en el bloque), el volumen y el peso. Las filas de la grieta y de la basal
  están grises, diciendo por qué, cuando el talud no tiene grieta o la forma no es «junta basal».
- **RF-9** (ubicuo): EL SISTEMA ofrecerá en la plana: la persistencia máxima del plano de rotura y la de la grieta
  (gris sin grieta), el volumen y el peso.
- **RF-10** (ubicuo): EL SISTEMA escalará cada bloque con OGR-CoreBlock 013 (una homotecia: decisión 8) hasta cumplir
  los parámetros marcados, sobre el bloque que el modelo forma sin escalado (después de la berma, la longitud y la
  grieta); con varios marcados, aplicará el que da el bloque más pequeño.
- **RF-11** (ubicuo): EL SISTEMA no agrandará un bloque: si ya cumple un límite, ese límite no lo cambia.
- **RF-12** (ubicuo): EL SISTEMA aplicará los mismos límites a cada bloque de cada combinación y, en probabilístico, a
  cada muestra, cada uno con el parámetro que le da el bloque más pequeño (con su peso específico muestreado); la
  junta 1 y la junta 2 son las de cada pareja.
- **RF-13** (evento): CUANDO el usuario pulse «Maximize» / «Bloque máximo», EL SISTEMA desmarcará todos los
  parámetros de esa rotura en un paso del historial y volverá al bloque máximo; los valores de escala se conservan.
- **RF-14** (no deseado): SI el análisis de persistencia o el diseño de banco (spec 013) actúan, ENTONCES EL SISTEMA
  dejará gris el escalado diciendo por qué, y viceversa (spec 013, RF-6); si coinciden porque se cambió después otro
  dato, el cálculo de cuña y plana fallará diciéndolo.
- **RF-15** (ubicuo): EL SISTEMA dirá en el detalle de cada bloque su factor de escalado y el parámetro que lo
  gobierna («Factor de escalado», «Escalado por»), columnas también de la tabla y de las gráficas, y guardará en el
  resultado de cada rotura los límites usados para el informe (spec 016).

Datos y API:

- **RF-16** (ubicuo): EL SISTEMA guardará el filtro y los límites en el proyecto (formato 14); un fichero de una
  versión anterior abre sin filtro y sin escalado.
- **RF-17** (ubicuo): EL SISTEMA tendrá las operaciones de la API para leer y cambiar el filtro y los límites, cada
  cambio un paso del historial que se deshace.

El tamaño mínimo de los bloques (R01-12, 2026-12-16):

- **RF-18** (opcional): DONDE el usuario marque en el diálogo del filtro un volumen mínimo, un peso mínimo o los dos
  (grupo «Tamaño mínimo del bloque», activo con el filtro aplicado o sin él), EL SISTEMA dejará fuera de los
  resultados de cuña y plana los bloques menores que alguno de ellos (el volumen y el peso que da su fila: por metro en
  la plana por metro), antes de mirar su modo: de la tabla, las vistas, el bloque crítico y el FS mínimo, las
  estadísticas y las gráficas, la sensibilidad, el sostenimiento optimizado y el diseño de banco, en determinista y en
  cada muestra (con su peso específico).
- **RF-19** (ubicuo): EL SISTEMA contará los bloques que deja fuera por tamaño como **válidos que no fallan** (en el
  probabilístico y en las celdas del banco), no como inválidos (los del filtro de modos): la ayuda del programa de
  referencia los descarta del análisis, y su tutorial de diseño de banco de cuñas publica 7607 válidas de 10 000 con
  1 kN, las que da SupraBlock contándolos así (contándolos como inválidos bajarían a unas 7495).
- **RF-20** (ubicuo): EL SISTEMA dirá cuántos deja fuera: la barra de estado («Tamaño mínimo: N bloques fuera», con el
  reparto por rotura), la tabla con los excluidos («Menor que el tamaño mínimo»), el resumen probabilístico y el
  informe (la fila «Tamaño mínimo del bloque» en los ajustes y la cuenta en los resultados); sin bloques, «Todos los
  bloques son menores que el tamaño mínimo» o «El filtro de modos y el tamaño mínimo excluyen todos los bloques». El
  vuelco no tiene tamaño mínimo y el diálogo lo dice.
- **RF-21** (ubicuo): EL SISTEMA no tendrá mínimo por defecto; lo guardará en `mode_filter.minimum` (formato 19:
  volumen 0,1 m³ y peso 1 kN, sin marcar) y un fichero anterior abre sin él; un valor sin marcar no entra en la huella;
  `mode_filter_get` y `mode_filter_set` lo leen y lo cambian (lo dado se mezcla con lo que hay).

## Requisitos no funcionales

- Validación numérica (regla 1):
  - (a) Identidad: escalar al valor actual no cambia el bloque (volumen y FS a 1e-9 relativo).
  - (b) Homotecia de la cuña (Hoek y Bray 1981): con un límite de volumen, V = V₀·s³ y las áreas ∝ s²; sin cohesión,
    agua ni otras fuerzas el FS no cambia; con cohesión, FS(s) − FS_φ = (FS(1) − FS_φ)/s, FS_φ el de la misma cuña
    sin cohesión.
  - (c) Priest (1993), problema 7 del manual de verificación de cuñas en taludes: la cuña de un talud más alto
    escalada a 81,741 m³ es la de altura 6,8471 m: sus cuatro áreas (±0,0005 m²) y su FS 0,849 con el agua del
    problema (±5e-4).
  - (d) Valores actuales del programa de referencia en el proyecto por defecto: la cuña (figura del diálogo de la
    ayuda «Scale Block»): trazas 20,95 y 16,34 m, persistencias 22,45 y 22,45 m, volumen 245,6 m³ y peso 6385,71 kN;
    el bloque plano (captura 122): persistencia del plano 27,67 m, volumen 555,5 m³ y peso 14 443,1 kN (media unidad
    de la última cifra).
  - (e) Plana con longitud dada (decisión 3): un límite de persistencia del plano P da s = P/27,67, V = 555,5·s³ y la
    longitud 25·s; con longitud automática, la longitud sigue en 1 m y V ∝ s².
  - (f) Filtro de modos, en un probabilístico (identidades de los recuentos de la spec 012): los bloques generados son
    los mismos con filtro y sin él; válidos más inválidos suman los generados; los que fallan deslizando solo por la
    junta 1, solo por la 2 y por las dos (tres análisis con filtro) suman los que fallan por deslizamiento sin filtro.
- Rendimiento: aplicar el filtro o el escalado en determinista cumple los 400 ms de B2.

## UX

Reglas: B5 (los excluidos se distinguen sin color), B6 (RF-6, RF-7, RF-8, RF-14), B9 (filtro y escalado se
deshacen), B11 (la casilla de infinitamente estables explica qué cambia en las estadísticas).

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

Lista de OGR-GUI que aplica: Diálogo, Acción y entrada de menú, Texto.

## Casos límite

- Valor de escala 0 o negativo: se rechaza en línea y en la API.
- Traza o persistencia de una junta que no es cara del bloque (vale 0): ese límite nunca gobierna (OGR-CoreBlock 013).
- Peso como límite con peso específico aleatorio: el escalado se hace por muestra.
- Filtro aplicado con todas las casillas marcadas: no cambia nada y no se marca como aplicado.
- Talud sin grieta: las filas de la grieta se dejan grises; con grieta y un límite de la grieta, la grieta se escala
  con el bloque (decisión 7).
- Cuña de encaje (no llega a la cresta): se escala respecto a su vértice más alto de la cara del talud (decisión 8).
- Bloque excluido que además está escalado: se escala igual (el filtro mira el modo del bloque escalado).
- Sin resultado de la rotura activa: el diálogo de escalado abre con los valores actuales «—».

## Fuera de alcance

- Persistencia aleatoria (spec 013).
- Filtro de modos en el vuelco (la referencia no lo tiene: decisión 4).
- El filtro de resultados que solo oculta filas (spec 010).
- La altura y la anchura de cuña como parámetros de escala (el programa de cuñas antiguo los tenía; la referencia
  integrada ya no).
- Escribir el filtro y los límites en el informe (spec 016; aquí solo se guardan en el resultado).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Los casos (a)–(f) de la validación dentro de tolerancia.
- [x] Demostración manual de filtro y escalado en los dos idiomas y los dos temas.
- [x] Lista UX marcada.

## Decisiones de la reevaluación (2026-12-12)

Clarificación contra el código de las specs 001–014, OGR-CoreBlock `v0.1.5` (`mode_allowed`, `scale_block`), la
ayuda y el análisis de interfaz de la referencia, la figura de su diálogo de la cuña, los ficheros de sus tutoriales
instalados y la ayuda y el tutorial de sus programas de cuña y de rotura plana. Las cuatro dudas del borrador se
cierran con la documentación (1, 2, 4) o con la propietaria (3).

1. **Límites globales por rotura (antes duda 3).** El fichero de la referencia guarda un valor por parámetro para la
   cuña (`scaleWedge`) y otro para la plana (`scalePlanar`), no por combinación; su ayuda dice que en probabilístico o
   con varias combinaciones a cada bloque se le aplica el parámetro que da el bloque más pequeño. Los límites de la
   junta 1 y la junta 2 actúan sobre la junta 1 y la junta 2 de cada pareja.
2. **Volumen y peso (antes duda 2).** «Por unidad de peso específico del talud» de la ayuda es una errata de «por
   unidad de anchura» (el programa de rotura plana, del que se copió, es 2D). Los dos se ofrecen (las filas Volume y
   Weight de la referencia), en los mismos términos que el valor actual que se ve: el volumen total, o por metro con
   la longitud automática de la plana; el peso en la unidad de fuerza del proyecto, el volumen por el peso específico
   de la roca (sin la gunita), por muestra si es aleatorio.
3. **El bloque plano se escala entero (antes duda 4; propietaria, 2026-12-12).** Con longitud dada, homotecia 3D
   respecto al punto de la cresta en el centro de la longitud: la junta, la grieta y los dos planos laterales se
   acercan a él y la longitud se reduce con el bloque (la referencia muestra como valor actual la diagonal del plano,
   27,67 m de 11,85 × 25 m, que solo se puede bajar así; «todas las dimensiones lineales se escalan por el mismo
   factor»). Con longitud automática, solo la sección: la junta y la grieta se acercan a la cresta y el bloque sigue
   siendo de 1 m.
4. **Sin filtro en el vuelco (antes duda 1).** La ayuda: «solo aplicable a la cuña y a la plana»; el fichero no tiene
   modos de vuelco. El diálogo lo dice (RF-6).
5. **Qué es cada modo (RF-2).** Los modos de OGR-CoreBlock 006 (`FailureMode`, Goodman y Shi 1985): deslizar por las
   dos = por la intersección de las juntas 1 y 2; solo por la junta 1 o la 2 = por una cara; con la junta basal, las
   tres opciones del fichero de la referencia (`allowSlidingBasal`, `allowSlidingJ1Basal`, `allowSlidingJ2Basal`);
   infinitamente estable = sin dirección posible (FS ∞); pierde contacto = cae o se levanta separándose de todas sus
   caras (la teoría de cuñas tetraédricas de la referencia los trata como un solo modo, «lifting», con la dirección
   de caída o de levantamiento); talud arriba = desliza (por una o por dos caras) con una dirección que sube (inmersión
   negativa). Un bloque que desliza por la junta 1 talud arriba se excluye si cualquiera de las dos opciones está
   desmarcada; se dice la primera en el orden del diálogo. En la plana, deslizar por su plano es deslizar por la junta
   1 (el fichero de la referencia guarda el plano de rotura de la plana en el lugar de la junta 1, `tl_Joint1`
   «Failure plane»). La decisión de admitir la toma `mode_allowed` de OGR-CoreBlock 006; aquí solo se añade la de talud
   arriba, que el núcleo no tiene.
6. **La grieta y la basal en la cuña (RF-8).** La figura del diálogo de la cuña en la ayuda tiene, en trazas y en
   persistencias, las filas de la junta 1, la junta 2, la grieta y la junta basal (grises cuando no hay); el borrador
   solo tenía la persistencia de la grieta. Se añaden.
7. **La grieta se escala con el bloque (RF-10).** El tutorial de tamaño de cuña: «todas las dimensiones lineales de la
   cuña se escalan por el mismo factor», y la traza de la junta 1 en la cara superior coincide con la distancia de la
   grieta «si se ve la cuña máxima» (escalada ya no). La grieta forma parte del bloque que se escala.
8. **Respecto a qué punto (RF-10) [SIN FUENTE para el punto].** Para que el bloque escalado siga en el talud, la cara
   del talud y la superior no se mueven, así que el centro de la homotecia está en las dos (OGR-CoreBlock 013,
   «Decisiones»). Cuña: un vértice del bloque en la cresta (con varios, el más alto; el resultado es el mismo salvo un
   desplazamiento a lo largo de la cresta, y la cuña se centra después en el origen como en la spec 009, decisión 3);
   una cuña de encaje no llega a la cresta y su cara superior no es cara del bloque: su vértice más alto de la cara
   del talud. Plana: el punto de la cresta en el origen (el centro de la longitud). Así es la homotecia exacta de
   OGR-CoreBlock 013 (su fórmula), salvo la plana por metro, que lo resuelve por barrido.
9. **Los excluidos se guardan aparte (RF-2, RF-4).** El resultado de cada rotura lleva sus bloques admitidos donde
   siempre (los que leen la tabla, las vistas, las gráficas y la probabilidad) y los excluidos en `excluded`, cada uno
   con el modo que lo excluye (`excluded_by`). En determinista los bloques se numeran antes de filtrar (su número no
   cambia con el filtro); en probabilístico, los excluidos después de los admitidos.
10. **El «Factor de escala» de la spec 004 no cambia.** Sigue siendo el que dan la berma y la longitud; el del
    usuario es la columna nueva «Factor de escalado» y su parámetro «Escalado por» (RF-15). La altura, el volumen y
    las demás medidas son las del bloque escalado.
11. **Alcance del filtro y del escalado (RF-2).** La ayuda: el filtro «afecta también a las gráficas, a los datos
    estadísticos exportados y a otros resultados del análisis». Los dos entran en el cálculo de cuña y plana desde el
    proyecto, así que llegan a la sensibilidad (spec 011), al sostenimiento optimizado (spec 009) y, el filtro, al
    diseño de banco (spec 013; el escalado no se combina con él, RF-14).
12. **Formato 14 (RF-16).** Dos secciones nuevas: `mode_filter` y `scale`. Su huella solo tiene lo que cambia un
    resultado (el filtro aplicado con alguna casilla desmarcada; los límites marcados), así que marcar «Aplicar» con
    todo marcado no desfasa nada.
13. **«Bloque máximo» (RF-13).** En la referencia el botón devuelve el bloque a su tamaño máximo; su fichero conserva
    los valores de escala aunque no estén marcados. Aquí desmarca todos los parámetros de la rotura en un paso y deja
    los valores.
14. **Las demás dudas del texto.** El diálogo de escalado sin bloque en vista abre con «—» (no hay valor actual); el
    filtro aplicado con todo marcado no cuenta como aplicado (no lo dice la barra de estado).

## Dudas abiertas

Ninguna. La decisión marcada **[SIN FUENTE]** queda para la revisión de la propietaria.
