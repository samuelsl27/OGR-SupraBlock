<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
# OGR SupraBlock v0.1.2 (in preparation)

[Español más abajo](#español)

These notes are open: the version is not published yet.

## Corrections that change results

- **With a basal joint, every wedge is given, not only the largest** (review
  R03-03). Two joints and a basal joint cut several blocks out of the slope, and
  the largest is often not the worst. The program gave only that one: 7,090 m³,
  stable whatever the forces, while another wedge of 6,837 m³ of the same joints has a
  factor of safety of 0.773. In 80 of 180 random geometries it gave 1 or more and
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

**Projects with a basal joint of earlier versions** say when they open that every
wedge is now given and that the factor of safety may be lower. The project file does
not change. Wedges of two joints, planar blocks and toppling do not change.

---

## Español

Estas notas están abiertas: la versión aún no está publicada.

### Correcciones que cambian los resultados

- **Con junta basal se dan todas las cuñas, no solo la mayor** (revisión R03-03).
  Dos juntas y una basal separan del talud varios bloques, y el mayor muchas veces
  no es el peor. El programa solo daba ese: 7090 m³, estables con cualquier fuerza,
  mientras otra cuña de 6837 m³ de las mismas juntas tiene un factor de seguridad
  de 0,773. En 80 de 180 geometrías al azar daba 1 o más y había otra cuña por debajo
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

**Los proyectos con junta basal de versiones anteriores** dicen al abrirse que ahora se
dan todas las cuñas y que el factor de seguridad puede ser menor. El fichero de
proyecto no cambia. Las cuñas de dos juntas, los bloques planos y el vuelco no
cambian.
