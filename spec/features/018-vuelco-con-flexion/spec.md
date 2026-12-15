# Spec 018 — Vuelco con flexión

> Estado: implementada y validada, **abierta** a falta del artículo completo de Aydan et al. (1989) (decisión de la
> propietaria del 2026-12-13, a la vista de la demostración). **Cambiada por R01-01 (2026-12-15)**: el pie es de tipo 1,
> el momento resistente es el calibrado y se valida contra los 22 casos de verificación del programa de referencia
> (ver «Cambio R01-01»; RF-6, RF-8, RF-9, RF-10 y la tabla de validación). Aprobada y reevaluada (2026-12-13). Sale de la spec 006 (su decisión 1): la propietaria decidió el
> 2026-12-09 llevar aquí el vuelco con flexión hasta tener una fuente que cerrara sus ecuaciones. El 2026-12-13 pidió
> reevaluarla contra el código y la bibliografía, redactar el plan y las tareas e implementarla hasta completarla; dejó
> ese día la parte disponible de Aydan et al. (1989), decidió seguir con ella (la versión completa está pedida) y
> contestó las dos dudas que ninguna fuente resolvía (decisiones 1 y 2).

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (regla 10 de
> `AGENTS.md`). Si una dependencia **dura** no está hecha, no se empieza: se
> avisa a la propietaria. Una **blanda** no bloquea. Antes del plan, la spec se
> reevalúa contra el estado actual (`/sdd-clarify`).

Fase 4 del roadmap de Block (`../../00_ROADMAP.md`; el mapa aún no la lista: se avisa a la propietaria).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| S-006 Rotura por vuelco | este repositorio | **dura** | `006-rotura-por-vuelco` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-005 Resistencia de juntas | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| Aydan, Shimizu e Ichikawa (1989) en `../Referencias/` | bibliografía | **dura** | el artículo está descargado: sus ecuaciones del vuelco y deslizamiento combinados son las 6.1 y 6.2 de Amini et al. (2012) |
| S-008 Cargas | este repositorio | blanda | en `spec/completed/`: trae el diálogo del punto de aplicación, al que esta añade las relaciones de corte y flexión (RF-4) |
| S-010 Vistas y resultados | este repositorio | blanda | en `spec/completed/`: los colores y las letras de corte y flexión, sus columnas y el detalle de bloques (RF-12, RF-13) |
| S-011 Análisis de sensibilidad | este repositorio | blanda | en `spec/completed/`: la resistencia de la roca y las dos relaciones entran en la lista del vuelco (su RF-5; RF-15) |
| S-012 Análisis probabilístico | este repositorio | blanda | en `spec/completed/`: la resistencia de la roca y las dos relaciones admiten distribución (su RF-2; RF-15) |
| S-016 Informe y exportación | este repositorio | blanda | en `spec/completed/`: el informe dice el modelo, la resistencia de la roca y las relaciones (RF-16) |

La necesitan (dependencia dura): ninguna todavía.

Comprobación del 2026-12-13 (paso 0 de la clarificación, del plan y de las tareas), con la `v0.1.5` de
OGR-CoreBlock fijada en `pyproject.toml` e instalada desde su etiqueta:

- S-006: **hecha** (`spec/completed/`, roadmap «Hecho» el 2026-12-10).
- C-005: **hecha** (roadmap de OGR-CoreBlock «Hecho», versión 0.1.0; la `v0.1.5` es posterior).
- Aydan et al. (1989): **parcial**. La propietaria dejó el 2026-12-13 las páginas 163–177
  (`../Referencias/Bibliografia/The effective failure modes and stability of slopes in rock mass with two discontinuity
  sets_parcial.pdf`): el texto y las ecuaciones 1–19, sin los apéndices A–E de las deducciones. La propietaria decidió
  ese día seguir con esa parte (la versión completa está pedida); las ecuaciones de los modos combinados se comprueban
  deduciéndolas otra vez de sus ecuaciones dinámicas 9–11 (decisión 2).
- Blandas: S-008, S-010, S-011, S-012 y S-016 **hechas**; se conectan desde el principio (no estaban en la tabla del
  borrador salvo la 008: se añaden; las specs 010, 011, 012 y 014 dejaron dicho qué recibe cada una de esta).
- El mapa de `../../00_ROADMAP.md` no lista S-018 (lo da como parte de S-006): se avisa a la propietaria.

Última reevaluación: 2026-12-13 (`/sdd-clarify`, decisiones abajo).

## Contexto y objetivo

El vuelco con flexión de Amini, Majdi y Veshadi (2012) alterna bloques que solo vuelcan o deslizan (tipo 1, «de
bloque») con columnas que además pueden romper por flexión (tracción por el momento en su base) o por corte a través de
la roca intacta (tipo 2, «de flexión»), con la roca intacta como material (c, φ y resistencia a tracción). La base de
las columnas es perpendicular a la junta, sin escalones. El FS es, como en la spec 006, el factor de reducción de la
resistencia que lleva el bloque del pie al equilibrio límite.

Es el segundo modelo de vuelco del proyecto: el de bloques de Goodman y Bray (spec 006) sigue siendo el de por defecto
y su cálculo no cambia.

Referencias: Amini, Majdi y Veshadi (2012), *Stability Analysis of Rock Slopes Against Block-Flexure Toppling
Failure*, Rock Mech Rock Eng 45:519–532 (ecuaciones 1–13 y tablas 1 y 2); Aydan, Shimizu e Ichikawa (1989), *The
Effective Failure Modes and Stability of Slopes in Rock Mass with Two Discontinuity Sets*, Rock Mech Rock Eng
22:163–188 (ecuaciones 1–19); Goodman y Bray (1976); Aydan y Kawamoto (1992) (punto de aplicación de la fuerza de una
columna que flecta); teoría de vigas para la tensión máxima de una sección rectangular bajo momento y axil. El
programa de referencia: su manual de teoría del vuelco con flexión, su ayuda («Toppling Model», «Point of Force
Application», «Internal Rock Strength», «Material Strength»), su manual de verificación de vuelco con flexión y sus
modelos instalados (`../Referencias/`).

## Usuarios / actores

- Geotécnico que estudia el vuelco de columnas que pueden romper por flexión o por corte de la roca.
- Las specs 007–009 (agua, cargas, sismo y bulones suman sus fuerzas a cada bloque), 010 (vistas, tabla y detalle),
  011, 012 y 014 (sensibilidad, probabilístico y gráficas), 016 (informe) y 017 (MCP y lotes).

## Historias de usuario

- H1: Como geotécnico quiero elegir entre el vuelco de bloques y el vuelco con flexión.
- H2: Como geotécnico quiero dar la resistencia de la roca intacta (c, φ, tracción).
- H3: Como geotécnico quiero saber qué columnas flectan, cuáles rompen por corte y cuánto volumen moviliza cada modo.
- H4: Como geotécnico quiero ajustar dónde empujan las columnas que flectan o rompen por corte.

## Requisitos funcionales (EARS)

Ajuste y datos:

- **RF-1** (ubicuo): EL SISTEMA tendrá en «Ajustes del proyecto > Vuelco» el modelo «Block toppling» / «Vuelco de bloques» (por defecto) o «Block flexure toppling» / «Vuelco con flexión», deshabilitado, diciendo por qué, MIENTRAS el análisis de vuelco no esté marcado; la API lo lee y lo cambia (`toppling_model`: `"block"` o `"block_flexure"`) en el paso «Project settings».
- **RF-2** (ubicuo): EL SISTEMA guardará el modelo, la resistencia de la roca (RF-3), las dos relaciones nuevas del punto de aplicación (RF-4) y los colores de los dos modos nuevos (RF-12) en la versión 16 del formato del proyecto; SI se abre un fichero de una versión anterior, ENTONCES EL SISTEMA le dará el vuelco de bloques y los valores por defecto, y dirá que lo convirtió.
- **RF-3** (estado): MIENTRAS el modelo sea vuelco con flexión, EL SISTEMA pedirá en «Talud > Propiedades…», página «Resistencia del material», la resistencia de la roca intacta con Mohr-Coulomb: ángulo de fricción (por defecto 38°), cohesión (0 kPa) y resistencia a tracción (0 kPa); con el vuelco de bloques los tres campos se ven deshabilitados y dicen por qué. La API los lee y los cambia como el peso específico (`material.rock_friction_angle`, `material.rock_cohesion`, `material.rock_tensile_strength`).
- **RF-4** (estado): MIENTRAS el modelo sea vuelco con flexión, EL SISTEMA pedirá en «Cargas > Punto de aplicación…» la relación de un bloque que rompe por corte (por defecto 0,75) y la de uno que flecta (0,9), de 0,5 a 1, junto a la del bloque que desliza (spec 008); con el vuelco de bloques las dos se ven deshabilitadas y dicen por qué.

Formación:

- **RF-5** (estado): MIENTRAS el modelo sea vuelco con flexión, EL SISTEMA formará los bloques de cada junta de vuelco como la spec 006 (RF-3, RF-6 a RF-9) pero sobre una base recta perpendicular a la junta, sin escalones (la inclinación general de la base es 90° − buzamiento); las condiciones de RF-5 de la spec 006 se comprueban con esa base; y SI la inclinación general de la base del talud no coincide con ella, ENTONCES EL SISTEMA lo avisará en el resultado de esa junta con los dos ángulos.
- **RF-6** (estado): MIENTRAS el modelo sea vuelco con flexión, EL SISTEMA hará de tipo 1 (de bloque) el bloque del pie de cada grupo y alternará hacia arriba: dos bloques vecinos nunca son del mismo tipo (Amini et al. 2012; el pie, R01-01, RF-1).

Equilibrio y FS:

- **RF-7** (estado): MIENTRAS el modelo sea vuelco con flexión, EL SISTEMA resolverá cada bloque de tipo 1 como la spec 006 (RF-11, RF-13, RF-15): la fuerza que necesita para no volcar y para no deslizar, y la mayor positiva pasa al de abajo.
- **RF-8** (estado): MIENTRAS el modelo sea vuelco con flexión, EL SISTEMA dará a cada bloque de tipo 2 la fuerza que necesita del de abajo para no flectar, por momentos respecto al centro de su base (Amini et al. 2012, ecuaciones 8 a 10) con el momento resistente **calibrado** ⅔·Δx²·(σt/F + N/Δx), siendo N la fuerza normal transmitida, W·cos α + Nₑ + máx(0, Qₙ − Qₙ₋₁) (R01-01, RF-2 y RF-3), y la que necesita para no romper por corte de la roca, c·Δx + máx(0, N′)·tan φ con N′ la normal de su equilibrio (su ecuación 13); la mayor positiva pasa al de abajo, y el bloque flecta si es la de flexión y rompe por corte si es la de corte. La fuerza de corte por la roca, y la de deslizamiento de un bloque de tipo 1, se calculan primero sin el corte de la junta de abajo, y con él solo si así necesita fuerza (R01-01, RF-2).
- **RF-9** (ubicuo): EL SISTEMA aplicará la fuerza que pasa un bloque a la relación de su modo (1 si vuelca; la del punto de aplicación, RF-4 y spec 008, si desliza, rompe por corte o flecta) de su altura, sin pasar de la altura del de abajo: Mₙ = mín(λ·hₙ₊₁, yₙ); la fuerza que recibe cada bloque del de abajo actúa en lo alto de su contacto (R01-01, RF-2). La junta entre dos bloques lleva su cohesión aunque el de arriba no empuje (R01-01, RF-4).
- **RF-10** (ubicuo): EL SISTEMA dividirá por F todas las resistencias del vuelco con flexión salvo la resistencia a tracción de la base de un bloque de tipo 1, σt·Δx²/3 (R01-01, RF-6): la de las juntas, la de la base, la cohesión y la fricción de la roca y su resistencia a tracción, con los valores de cálculo de la norma de diseño del proyecto (spec 004, RF-17; la roca con los factores de Mohr-Coulomb de OGR-CoreBlock 009); y dará el FS recorriendo F desde 0,1 con un paso de 0,01 hasta el primero con el que el pie necesita fuerza, con bisección entre ese y el anterior, entre 0,1 y 25 (R01-01, RF-5).

Resultados:

- **RF-11** (ubicuo): EL SISTEMA dará en cada orientación de vuelco el modelo usado y los volúmenes de los bloques que flectan y de los que rompen por corte (0 con el vuelco de bloques), contados en el volumen que falla; y en cada bloque, con el vuelco con flexión, su tipo (de bloque o de flexión) y, en los de tipo 2, las fuerzas que necesita para no flectar y para no romper por corte en lugar de las de vuelco y deslizamiento.
- **RF-12** (ubicuo): EL SISTEMA dibujará los bloques que flectan y los que rompen por corte en las vistas 2D y 3D con sus colores (los de la referencia: flexión gris, corte gris oscuro, editables en las opciones) y su letra (Fl y Sh en inglés, F y C en español), en la leyenda de modos de vuelco y en la barra de estado.
- **RF-13** (ubicuo): EL SISTEMA tendrá las columnas «Flexural Bending Block Volume» / «Volumen de bloques que flectan» y «Shearing Block Volume» / «Volumen de bloques que rompen por corte» en la tabla del vuelco, y en el detalle de los bloques el tipo de columna y las fuerzas de flexión y de corte.
- **RF-14** (ubicuo): EL SISTEMA calculará el mismo resultado en la ventana y en la API con los mismos datos (la ventana usa la API).

Otras specs:

- **RF-15** (estado): MIENTRAS el modelo sea vuelco con flexión, EL SISTEMA ofrecerá en el análisis de sensibilidad del vuelco (spec 011, RF-5) y admitirá distribución en el probabilístico (spec 012, RF-2) la resistencia de la roca intacta (fricción, cohesión, tracción) y las relaciones de corte y de flexión.
- **RF-16** (ubicuo): EL SISTEMA dirá en el informe (spec 016) el modelo de vuelco y, con el vuelco con flexión, la resistencia de la roca y las relaciones de corte y de flexión.

## Requisitos no funcionales

Validación numérica (regla 1; decisión 1). Tolerancias: las cifras que imprime la fuente.

| Caso | Fuente | Qué se compara |
|---|---|---|
| Los 22 casos de vuelco con flexión del manual de verificación del programa de referencia (R01-01) | Sus resultados por lotes (15 cifras) | El FS: los 21 sin presión en la cara a 1e-7 relativo; el de presión en la cara a menos del 3 % (fuera de alcance de R01-01, como en R01-02) |
| Las tablas por bloque de los casos 1a, 2b, 2e y 3a (R01-01) | Las tablas de la referencia, para 100 m de talud | Las fuerzas de cada bloque, la que recibe y el corte de su junta de arriba, al FS de la referencia, a 0,1 kN en los 100 m |
| Tutorial de vuelco con flexión de la referencia (R01-01) | Publicado | 0,912 con la roca por defecto (φ 38°) y 0,845 con φ 30°, a tres decimales |
| Elementos finitos del manual de verificación (R01-01) | Publicado (15 casos) | Error absoluto medio por debajo del 4,5 % |
| Chalus, columnas de tipo 1 | Amini et al. (2012), tabla 1 | Fuerzas de vuelco (8 columnas) y de deslizamiento con la cohesión de la base (7; la columna 2 tiene una errata, decisión 3) a F = 1, a ±0,001 MN (una unidad de la última cifra: las alturas van redondeadas al centímetro) |
| Chalus, columnas de tipo 2 | Amini et al. (2012), tabla 1 | Fuerzas de flexión y de corte por la roca (6; las columnas 15 y 13 reciben del bloque de arriba una fuerza que la tabla no imprime, decisión 3; φ de la roca 58,31°) a F = 1, a ±0,001 MN |
| Galandrood | Amini et al. (2012), tabla 2 | Fuerzas de vuelco de los 48 bloques de tipo 1 con la fuerza que reciben de la tabla; de flexión de los 42 de tipo 2 cuyo bloque de arriba no empata vuelco y deslizamiento (relación 1 si vuelca y 0,5 si desliza); de corte de los 47; de deslizamiento de los 28 bloques que no reciben fuerza; a ±0,001 MN |
| Columna en voladizo | Teoría de vigas (σ máx = 6M/Δx² − N/Δx) | El momento que resiste la sección con κ = ⅙ (``bending_capacity``), a 1e-12 relativo; el programa usa κ = ⅔ (R01-01) |
| Modos combinados | Aydan et al. (1989), ecuaciones 6–8 y 17–19 | Las fronteras de una columna suelta (vuelco, deslizamiento, ambos) que dan sus ecuaciones 17–19 a 1e-9; y que, mientras valen, las fuerzas de las 18 y 19 nunca pasan de la mayor de vuelco y deslizamiento (decisión 2) |

- Los FS publicados de Amini (2,6037 y 1,3802) no son reproducibles (decisión 1). Los de los casos de verificación del
  programa de referencia sí, desde R01-01 (arriba).
- Rendimiento: 10 orientaciones de 40 bloques con el vuelco con flexión en < 400 ms (B2), como el vuelco de bloques.

## UX

Reglas: B2, B4 (letra en cada modo), B5 (FS mínimo en la barra de estado), B6 (los campos y las relaciones
deshabilitados dicen por qué), B9 (un paso por diálogo).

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

Lista de OGR-GUI que aplica: Diálogo (páginas «Vuelco», «Resistencia del material», «Punto de aplicación»), Barra de
estado, Texto.

## Casos límite

- Un solo bloque: es de tipo 1 y se analiza suelto, como en la spec 006.
- Dos bloques: el de arriba de tipo 1 y el del pie de tipo 2.
- Resistencia a tracción y cohesión de la roca nulas (los valores por defecto): la columna aún resiste por su peso
  (N/Δx en el momento resistente) y por la fricción de la roca.
- Base del talud distinta de 90° − buzamiento: se usa la recta y se avisa (RF-5).
- Junta de buzamiento 90°: base horizontal; válido si se cumplen las condiciones de la spec 006 con esa base.
- Fichero del formato 15 o anterior: abre con el vuelco de bloques (RF-2).
- Cambiar al vuelco con flexión sin tocar nada más mueve el FS (regla 7): el modelo cambia la base, los tipos y las
  fuerzas.

## Fuera de alcance

- El vuelco de bloques (spec 006).
- Los modos combinados de vuelco y deslizamiento como modo de rotura en los resultados (decisión 2).
- Reproducir el código de Amini (sus erratas, decisión 1) o el algoritmo no publicado del programa de referencia.
- El vuelco flexural puro sin juntas transversales (Aydan y Kawamoto 1992) y el vuelco secundario.
- La resistencia de la roca con otros modelos que Mohr-Coulomb (la referencia solo admite Mohr-Coulomb).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Todos los casos de la tabla de validación dentro de su tolerancia, cada uno con su test.
- [ ] Demostración manual (capturas) de las páginas «Vuelco», «Resistencia del material» y «Punto de aplicación», de un
  vuelco con flexión en las vistas y de la barra de estado, en los dos idiomas y los dos temas.
- [x] Lista UX marcada.

## Decisiones de la reevaluación (2026-12-13)

Clarificación contra el código de las specs 001–016, la `v0.1.5` de OGR-CoreBlock y la bibliografía. Las decisiones
1 y 2 las tomó la propietaria; el resto son lecturas de las fuentes, con la evidencia, que esta spec fija.

1. **Contra qué se valida (antes la duda abierta y la tolerancia de la tabla; decisión de la propietaria,
   2026-12-13).** Ningún FS publicado de vuelco con flexión es reproducible:
   - Con las ecuaciones de Amini et al. (2012) y las alturas de su tabla 1 salen a 3 decimales las fuerzas de vuelco,
     de deslizamiento y de flexión de las columnas de Chalus, y las de su tabla 2 (Galandrood). Las de corte por la
     roca solo salen si la tangente de su fricción se toma de 45 **radianes** (tan 45 = 1,6198): un fallo de su código,
     no de sus ecuaciones. En Galandrood, además, su deslizamiento cuando el bloque recibe fuerza escala esa fuerza por
     1 − tan φ₁ tan φ₂ en vez de pasarla entera, al revés que su ecuación 5. Sus modos combinados de la tabla no salen
     de sus ecuaciones 6.1 y 6.2 ni de las de Aydan (decisión 2), y su FS de Chalus (2,6037) tampoco: con sus ecuaciones
     sale en torno a 5,6.
   - Con el manual de teoría del programa de referencia (tipo 1 como Goodman y Bray, tipo 2 por momentos respecto al
     centro de la base) no salen sus casos de verificación: en la spec 006 el mejor de 384 variantes daba un error
     medio de 0,15 en el FS; con las fuerzas de Amini se queda entre un 3 % y un 27 % por debajo en los casos 1a–4c.
   La propietaria decidió validar cada fuerza contra las tablas de Amini y el FS con soluciones cerradas (la columna en
   voladizo y el corte de la roca de un pie bajo un bloque estable) y con las fronteras de Aydan; los FS publicados
   quedan como anomalías documentadas, comparados en el informe de validación sin tolerancia.
2. **Los modos combinados no cambian el FS (antes RF-5, «con los modos combinados de Aydan»; decisión de la
   propietaria, 2026-12-13).** Las ecuaciones 18 y 19 de Aydan et al. (1989) son las 6.1 y 6.2 de Amini. Se deducen otra
   vez de sus ecuaciones dinámicas 9–11 (los apéndices no están en la parte disponible): la 18 con S = μ₁N, e = 0,
   a_y = a_θ = 0 y a_x ≥ 0, y la 19 con a_x = a_θh/2, a_y = −a_θt/2 y a_θ ≥ 0, añadiendo a la 11 el momento de la fuerza
   de inercia. El término de cos α de la 19 impresa por Aydan, 4μ₁(t² + h²), es una errata: con P = Q = 0 su frontera
   debe ser su ecuación 7, que pide μ₁(t² + 4h²), y así lo escribe Amini. De las ecuaciones 9 y 10 sale que a_x ≥ 0 y
   a_θ ≥ 0 equivalen a que la fuerza no pase de la de deslizamiento puro: mientras valen, los modos combinados nunca
   necesitan más fuerza que la mayor de vuelco y deslizamiento; solo dicen cómo se mueve el bloque cuando falla.
   Amini los mete en el máximo fuera de ese rango, y el denominador K de su 6.2 se anula y dispara la fuerza. El tipo 1
   necesita, pues, la mayor de vuelco y deslizamiento, como dice el manual de teoría de la referencia; un test lo
   comprueba con las ecuaciones de Aydan.
3. **Los datos de las tablas que no se usan (requisitos no funcionales).** En la tabla 1, el deslizamiento de la
   columna 2 (−0,334) no sale con la altura 2,53 m con la que sí sale su vuelco (0,001): sale −0,344, una errata. La
   columna 15 recibe de la 16 una fuerza de unos 0,06 MN (sus fuerzas de flexión y de corte salen con ella) aunque
   las cuatro de la 16 son negativas, y la 13 recibe de la 14 unos 0,007 MN (su vuelco) y no los 0,011 de su modo
   combinado, el mayor impreso: vienen de sus modos combinados y no se usan. Las fuerzas de corte se comparan con
   la fricción de la roca que su código usó de verdad, arctan(tan 45 rad) = 58,31°. Las juntas de Amini siguen
   Q = P tan φ₁ también con P negativa (sus ecuaciones 4 y 12); el programa deja en 0 el corte de una junta a tracción
   (spec 006, decisión 5), lo que solo cambia las necesidades menores que 0 y nunca el FS: los tests dan a las
   funciones de necesidad la ley de Amini para comparar su tabla. En la tabla 2, los bloques de
   tipo 2 cuyo bloque de arriba empata vuelco y deslizamiento (42, 40, 38) dependen de cuál eligió su código, y el
   deslizamiento con fuerza recibida sigue el fallo del punto 1: se dejan fuera.
4. **Base recta (RF-5; antes RF-3 y su duda).** El manual de teoría de la referencia: «en el modelo de flexión la
   ladera es lineal: la inclinación general de la base es 90 − buzamiento», y sus modelos de verificación cumplen
   base = 90° − buzamiento. La inclinación general de la base del talud es un solo dato para todas las juntas de vuelco,
   que pueden tener buzamientos distintos: se usa la recta de cada junta sin preguntar y se avisa cuando no coincide.
5. **Tipos (RF-6).** Amini: «dos bloques del mismo tipo no están juntos»; en sus dos tablas el bloque más alto es de
   tipo 1 (columnas 16 y 95) y se alternan hacia el pie.
6. **Flexión (RF-8).** La ecuación 10 de Amini, con su fuerza normal N ≅ W cos α (su 8.1: los cortes de las dos juntas
   se desprecian en N) y los cortes de las juntas en el momento con la función de corte de la spec 006 (con la
   cohesión de la junta, que Amini no tiene). El manual de la referencia mete los cortes en N y repite el cálculo sin
   ellos tomando el menor; no se reproduce con él ningún caso (decisión 1) y la tabla de Amini sale con N ≅ W cos α.
   **Cambiada por R01-01**: con el momento calibrado, la N del manual de la referencia (máx(0, Qₙ − Qₙ₋₁), que es
   tomar el menor de los dos cálculos) sí reproduce sus casos; la de Amini queda para validar su tabla.
7. **Puntos de aplicación (RF-9; antes RF-4).** La ayuda de la referencia: relaciones de 0,5 a 1 de la altura de la
   junta con el bloque de arriba, 0,75 si desliza o rompe por corte y 0,9 si flecta (Aydan y Kawamoto 1992 dan 0,75–1;
   Amini usa 1 en sus tablas y 0,5 para el bloque que desliza). La spec 008 ya tiene el diálogo con la del bloque que
   desliza; las dos nuevas solo mueven el número con la flexión y se ven deshabilitadas con el vuelco de bloques
   (regla 7).
8. **Resistencias reducidas por F (RF-10).** Las ecuaciones impresas de Amini dividen por FS de forma desigual (la 5
   divide el producto tan φ₁ tan φ₂ una sola vez; la 10 no divide la fricción de la junta). Se reduce todo por F, como
   en la spec 006 (Alejano y Alonso 2005); a F = 1, con lo que se valida, las dos lecturas coinciden.
9. **Roca intacta (RF-3).** La ayuda de la referencia: «solo con Mohr-Coulomb»; su diálogo «Material Strength» la pide
   con el peso específico (φ 38°, c 0, σt 0 por defecto, los valores de sus ficheros de ejemplo). Va en el material del
   talud (spec 002 la dejó prevista: «spec 006 adds its internal strength»).
10. **Colores, letras y columnas (RF-12, RF-13).** Los de la referencia: «Shear (gris oscuro), Flexural toppling (gris)»
    en sus opciones, y las columnas «Flexural Bending Block Vol.» y «Shearing Block Vol.» de su cálculo por lotes,
    que la spec 010 dejó para esta.

## Cambio R01-01 (2026-12-15)

La revisión 01 del programa (spec R01-01, fuera del repositorio porque nombra el programa de referencia) comparó este
vuelco con flexión con los 22 casos del manual de verificación del programa de referencia: no acertaba ninguno, con un
error medio del 24,5 % frente a sus elementos finitos, en los dos sentidos (el 2b daba por estable un talud en el
límite). De la tabla por bloque de la referencia se dedujeron sus reglas, que reproducen los 21 casos sin presión en la
cara a 1e-7 y sus tablas al céntimo. La propietaria decidió el 2026-12-14 adoptarlas, con el momento calibrado. Cambian
RF-6, RF-8, RF-9, RF-10 y la decisión 6:

1. **El pie es de tipo 1** y los tipos alternan hacia arriba (antes, el bloque más alto).
2. **El momento resistente es ⅔·Δx²·(σt/F + N/Δx)**, cuatro veces el de la teoría de vigas, con N = W cos α + Nₑ +
   máx(0, Qₙ − Qₙ₋₁). **Está calibrado**: no tiene deducción publicada. Es el que mejor se ajusta a los elementos
   finitos publicados en ese manual: un 4,1 % de diferencia media en valor absoluto, frente a un 14,7 % por debajo con
   ½ (sección agotada) y un 33,8 % por debajo con ⅙ (teoría de vigas). Lo dicen el informe y la nota del modelo.
3. **El empuje del bloque de arriba** actúa a la relación de su modo de su propia altura, sin pasar de la del bloque
   que lo recibe, Mₙ = mín(λ·hₙ₊₁, yₙ); **el de abajo**, en lo alto del contacto (antes, a la relación de flexión).
4. **La cohesión de la junta actúa aunque el bloque de arriba no empuje.** En el vuelco de bloques no (spec 006,
   decisión 5), y los dos modelos difieren a propósito. En el de bloques, los bloques giran sobre su esquina y se
   separan, y una junta sin empuje está abierta. En el de flexión, las columnas siguen en contacto. Así lo calibra la
   referencia: sin cohesión no sale ninguna de sus tablas, y su vuelco de bloques la aplica solo con empuje
   (R01-33). El informe lo dice.
5. **El corte por la roca y el deslizamiento del tipo 1 se calculan primero sin el corte de la junta de abajo**, y
   con él solo si así el bloque necesita fuerza. El corte por la roca es c·Δx + máx(0, N′)·tan φ: la cohesión de la
   roca actúa en toda la base.
6. **La tracción de la base de un bloque de tipo 1**, σt·Δx²/3, no se divide por F.
7. **La búsqueda del FS recorre F con un paso de 0,01.** La necesidad del pie no es monótona: cuando un bloque de
   arriba pasa de deslizar a volcar, la altura de su empuje salta y el pie puede fallar en un intervalo estrecho de F.
   La referencia no ve el de 1a (un 0,08 % de F, en 1,963; da 2,012) y sí el de 4a con Barton-Bandis (un 1,1 %, en
   1,595). Cualquier paso entre 0,005 y 0,1 da los 22 casos. El vuelco de bloques conserva su búsqueda (spec 006,
   decisión 5).

Las tablas de Amini et al. (2012) siguen validando la ecuación de flexión con el momento de la teoría de vigas, que
queda como su forma publicada (``flexure.bender`` con κ = ⅙). Las pruebas del voladizo y del corte de un pie de tipo 2
dejan de aplicarse (el pie es de tipo 1) y se sustituyen por un caso cerrado de dos bloques y por las ecuaciones del
estado límite (`tests/test_flexure_analysis.py`); la validación externa nueva está en `tests/test_flexure_reference.py`.

## Recibido de la spec 006 (2026-12-09)

Lo averiguado en la reevaluación de la 006, de donde se partió:

- Con el manual de teoría del programa de referencia (tipo 1 como Goodman y Bray; tipo 2, el máximo de la fuerza de
  flexión, por momentos respecto al centro de la base con M = 2I/t · (σt/FS + R/t) y el menor de dos cálculos, y la de
  corte por la roca) no se reproducen sus casos de verificación de flexión 1a–3c: 384 variantes de lo que el manual
  deja abierto, con un error medio de 0,15 en FS en la mejor.
- Con el artículo de Amini et al. (2012) y las alturas de su tabla 1 (Chalus) se reproducen a 3 decimales las fuerzas
  de vuelco de bloque, de deslizamiento y de flexión de casi todas las columnas: la columna de arriba es de tipo 1 y se
  alternan hacia abajo; la fuerza del bloque que flecta actúa a λ = 1 de su altura; en el deslizamiento con cohesión de
  la base, P = Pₙ + [w(sin α − cos α tan φ₂) − c t] / (1 − tan φ₁ tan φ₂). No salían los modos combinados ni el corte
  por la roca, y por eso tampoco el FS publicado (2,6037): ahora se sabe por qué (decisiones 1 a 3).
