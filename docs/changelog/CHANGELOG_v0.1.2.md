<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
# OGR SupraBlock v0.1.2 (in preparation)

[Español más abajo](#español)

These notes are open: the version is not published yet.

## On macOS

- **The program no longer closes by itself on a Mac** (review R03-53). The 0.1.1 ended
  a few seconds after opening, every time, when it drew the 3D view of a new project.
  A project with a single view could open. Windows and Linux were not affected.
  Results do not change.
- **The 3D view no longer misses faces or lines on a Mac.** Those that go out of the
  view, or go on behind the viewer, could be left undrawn without any warning: a whole
  slope, part of a block or a bolt, also in the images of the report. Checked on
  macOS 26 and 15 in machines that draw by software, not on a Mac with a graphics card.
  Windows and Linux were not affected. Results do not change.

## Corrections that change results

- **With a basal joint, every wedge is given, not only the largest** (review
  R03-03). Two joints and a basal joint cut several blocks out of the slope, and
  the largest is often not the worst. The program gave only one: in an example,
  7,170 m³ with an infinite factor of safety, while another wedge of 5,710 m³ of the
  same joints has 0.822. In 80 of 180 random geometries it gave 1 or more and
  another wedge was below 1. Now each pair gives the largest wedge of each block
  code, one row each, and the one with the least factor of safety is the critical
  one. The table shows the code and the shape of each. A wedge that the basal joint
  does not touch is given without it. The minimum size filter applies to all of
  them, and removes the slivers.
- **The largest wedge with a basal joint is found exactly** (review R03-02). The
  search tried a position every 5° and could step over the largest wedge: in 27 of
  180 random geometries, and in a published example, with an infinite factor of
  safety where 0.879 is right. It now goes to the exact positions at which the shape
  of the block changes, with and without a tension crack. With a crack, a larger
  wedge that fits once the crack has cut it is no longer passed over for the one
  the crack does not reach. It is also faster.
- **The probabilistic analysis counts each pair of joints with its basal joint once
  per sample**, although several of its wedges fail, with the least of their
  factors of safety. The summary, the report and the charts say so. The probability
  of failure can go up a lot with a basal joint: from 0.32 to 0.81 with the joints
  of a new project, varying the angle of the slope face and the friction.

- **Changing the spacing of a bolt pattern always asks for a new calculation**
  (review R03-35). With «Use intelligent support optimization» ticked, the program
  took the spacing typed as unused. But a probabilistic analysis, or a model with
  several patterns, does no search and uses it: after changing it, the results of the
  old spacing were still shown as up to date, and «Compute» did not redo them. In an
  example, from 0.5 to 5 m, a probabilistic analysis kept a least factor of safety of
  1.484 in the planar failure, where 0.816 is right. Now the results go out of date
  and are computed again, also when a project saved in one of these two cases is
  opened. **Check the results and reports made in these two cases with earlier
  versions.**

**Projects with a basal joint of earlier versions** say when they open that every
wedge is now given and that the factor of safety may be lower. The project file does
not change. Wedges of two joints, planar blocks and toppling do not change.

## Corrections to the report

- **The report of an optimized bolt pattern gives the spacing it was computed with**
  (review R03-04). With «Use intelligent support optimization» ticked, it printed
  the spacing typed beside the factor of safety of the one found: «2.00 m» with
  1.816, when a pattern of 2 × 2 m gives 0.854. Now it prints the one found, 0.50 ×
  0.3333 m, and apart, under «Search of the spacing», the interval, the ratio, the
  design factor of safety and whether a spacing that reaches it was found. If none
  does, it says so beside each factor of safety, with the block that prevents it. If
  the model has changed since the calculation, it gives no spacing. Factors of
  safety do not change. **Check the reports of optimized patterns made with earlier
  versions**: open the project, compute and make them again.
- The spacing applied is also in `support_get` (`applied_spacings` and
  `optimization`), in a new column of the summary of the batch, «Bolt Pattern
  Spacing», and in the guide of the MCP server. The new column goes before «Results
  File»: a script that reads the summary by the position of its columns has to be
  changed.

---

## Español

Estas notas están abiertas: la versión aún no está publicada.

### En macOS

- **El programa ya no se cierra solo en Mac** (revisión R03-53). La 0.1.1 se cerraba a los
  pocos segundos de abrirse, siempre, al dibujar el 3D de un proyecto nuevo. Un proyecto
  con una sola vista sí podía abrirse. Windows y Linux no estaban afectados. Los
  resultados no cambian.
- **A la vista 3D ya no le faltan caras ni líneas en Mac.** Las que se salen de la vista,
  o siguen por detrás del observador, podían no dibujarse, sin avisar: un talud entero,
  parte de un bloque o un perno, también en las imágenes del informe. Comprobado en macOS
  26 y 15 en máquinas que dibujan por software, no en un Mac con tarjeta gráfica.
  Windows y Linux no estaban afectados. Los resultados no cambian.

### Correcciones que cambian los resultados

- **Con junta basal se dan todas las cuñas, no solo la mayor** (revisión R03-03).
  Dos juntas y una basal separan del talud varios bloques, y el mayor muchas veces
  no es el peor. El programa solo daba uno: en un ejemplo, 7170 m³ con un factor de
  seguridad infinito, mientras otra cuña de 5710 m³ de las mismas juntas tiene
  0,822. En 80 de 180 geometrías al azar daba 1 o más y había otra cuña por debajo
  de 1. Ahora cada par da la cuña mayor de cada código de bloque, una fila cada una, y
  la crítica es la de menor factor de seguridad. La tabla dice el código y la forma
  de cada una. La cuña que la basal no toca se da sin ella. El filtro de tamaño
  mínimo se aplica a todas y quita las esquirlas.
- **La cuña mayor con junta basal se halla exactamente** (revisión R03-02). La
  búsqueda probaba una posición cada 5° y podía saltarse la mayor: en 27 de 180
  geometrías al azar y en un ejemplo publicado, con un factor de seguridad infinito
  donde lo correcto es 0,879. Ahora va a las posiciones exactas en que cambia la
  forma del bloque, con grieta de tracción y sin ella. Con grieta, una cuña mayor
  que cabe una vez cortada ya no se deja por la que la grieta no alcanza. Además es
  más rápida.
- **El análisis probabilístico cuenta cada par de juntas con su junta basal una vez
  por muestra**, aunque fallen varias de sus cuñas, con el menor de sus factores de
  seguridad. Lo dicen el resumen, el informe y las gráficas. La probabilidad de
  rotura puede subir mucho con junta basal: de 0,32 a 0,81 con las juntas de un
  proyecto nuevo, variando el ángulo de la cara del talud y el rozamiento.

- **Cambiar la separación de una malla de bulones pide siempre calcular de nuevo**
  (revisión R03-35). Con «Optimizar el espaciado» marcada, el programa daba la
  separación tecleada por no usada. Pero un análisis probabilístico, o un modelo con
  varias mallas, no hace la búsqueda y la usa: al cambiarla, los resultados de la
  separación anterior seguían como actuales, y «Calcular» no los rehacía. En un
  ejemplo, de 0,5 a 5 m, un probabilístico conservaba un factor de seguridad mínimo
  de 1,484 en la rotura plana, donde lo correcto es 0,816. Ahora los resultados
  quedan sin actualizar y se recalculan, también al abrir un proyecto guardado en uno
  de estos dos casos. **Conviene revisar los resultados y los informes hechos en
  estos dos casos con versiones anteriores.**

**Los proyectos con junta basal de versiones anteriores** dicen al abrirse que ahora se
dan todas las cuñas y que el factor de seguridad puede ser menor. El fichero de
proyecto no cambia. Las cuñas de dos juntas, los bloques planos y el vuelco no
cambian.

### Correcciones del informe

- **El informe de una malla optimizada da la separación con la que se calculó**
  (revisión R03-04). Con «Optimizar el espaciado» marcada, escribía la separación
  tecleada junto al factor de seguridad de la hallada: «2,00 m» con 1,816, cuando una
  malla de 2 × 2 m da 0,854. Ahora escribe la hallada, 0,50 × 0,3333 m, y aparte, en
  «Búsqueda del espaciado», el intervalo, la relación, el factor de seguridad de
  diseño y si se encontró una que lo alcance. Si ninguna lo alcanza, lo dice junto a
  cada factor de seguridad, con el bloque que lo impide. Si el modelo ha cambiado
  desde el cálculo, no da ninguna separación. Los factores de seguridad no cambian.
  **Conviene revisar los informes de mallas optimizadas hechos con versiones
  anteriores**: abrir el proyecto, calcular y volver a hacerlos.
- La separación aplicada está también en `support_get` (`applied_spacings` y
  `optimization`), en una columna nueva del resumen de los lotes, «Espaciado de la
  malla», y en la guía del servidor MCP. La columna nueva va antes de «Fichero de
  resultados»: un programa propio que lea el resumen por la posición de sus columnas
  hay que cambiarlo.
