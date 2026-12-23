<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
# OGR SupraBlock v0.1.1 (in preparation)

Not released yet: these notes grow with each change until the release.

[Español más abajo](#español)

## Corrections that change results

- **A bolt that gets shorter no longer pushes the block** (review R02-02). With
  the bolt orientation efficiency and the shear capacity both off, a tension
  bolt that crosses the sliding joint at an angle that shortens it (Windsor's
  mode F) applied its whole tension along its axis, part of it down the slope:
  the factor of safety came out too high, on the unsafe side (0.81 instead of
  0.49 in the verification problem of planar sliding with a 3000 kN anchor at
  60°). It now applies nothing and is reported as failing by compression, as it
  already was with the efficiency on. Wedges and planar blocks, deterministic,
  sensitivity and probabilistic analyses all change alike; toppling does not
  use this rule. Comes with OGR-CoreBlock v0.1.24.

## Small improvements

- **The editors write enough decimals in MPa, tonnes, tons/ft² and ksf**: five
  in MPa («0.02417», before «0.02»), three in tonnes. In kPa and psf nothing
  changes, nor do the decimals chosen in the display options.
- **Most number boxes say why they do not take a key**: a comma, a figure that
  takes the number out of its range or one decimal too many does not go in, and
  a note under the box says so. Before, «150» in a box up to 100 was shown and
  counted as 15.
- The arrows of the numeric fields and the chosen row of a list are easy to see
  in both themes.
- The statistics row of the joint orientations is always in its place, grey with
  its reason in a deterministic analysis; and the bolt efficiency methods have
  their names in Spanish.

## Under the hood

- OGR-CoreBlock v0.1.27 (from v0.1.19) and OGR-GUI v0.2.8: the dialogs that keep
  their size, the colour scheme of the theme, the faces of a block drawn in
  front of the slope and the OpenGL test of the Windows program now come from
  the shared libraries, and this program's own copies are gone.

## Español

### Correcciones que cambian resultados

- **Un bulón que se acorta ya no empuja el bloque** (revisión R02-02). Con la
  eficiencia de orientación y la capacidad a cortante apagadas, un bulón de
  tracción que cruza la junta de deslizamiento con un ángulo que lo acorta
  (modo F de Windsor) aplicaba su tracción entera a lo largo de su eje, en parte
  talud abajo: el coeficiente de seguridad salía alto, del lado inseguro (0,81 en
  vez de 0,49 en el problema de verificación de rotura plana con un anclaje de
  3000 kN a 60°). Ahora no aplica nada y se informa como fallo por compresión,
  como ya pasaba con la eficiencia. Cambian igual las cuñas y los bloques
  planos, en el análisis determinista, de sensibilidad y probabilístico; el
  vuelco no usa esta regla. Llega con OGR-CoreBlock v0.1.24.

### Mejoras pequeñas

- **Los editores escriben decimales suficientes en MPa, toneladas, tons/ft² y
  ksf**: cinco en MPa («0.02417», antes «0.02») y tres en toneladas. En kPa y
  psf no cambia nada, ni cambian los decimales elegidos en las opciones de
  visualización.
- **La mayoría de las casillas numéricas dicen por qué no admiten una tecla**: una
  coma, una cifra que saca el número de su rango o un decimal de más no entran, y
  un aviso bajo la casilla lo dice. Antes, «150» en una casilla de hasta 100 se
  veía y valía 15.
- Las flechas de los campos numéricos y la fila elegida de una lista se ven bien
  en los dos temas.
- La fila de la estadística de las orientaciones está siempre en su sitio, en
  gris con su motivo en un análisis determinista; y los métodos de eficiencia de
  los bulones tienen su nombre en español.

### Por dentro

- OGR-CoreBlock v0.1.27 (antes v0.1.19) y OGR-GUI v0.2.8: los diálogos que no
  cambian de tamaño, el esquema de color del tema, las caras de un bloque
  dibujadas delante del talud y la prueba de OpenGL del programa de Windows
  vienen ahora de las bibliotecas comunes, y las copias propias de este
  programa se han quitado.
