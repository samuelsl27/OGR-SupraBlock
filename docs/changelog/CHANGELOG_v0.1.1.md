<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
# OGR SupraBlock v0.1.1

[Español más abajo](#español)

> **Before installing on macOS or Linux** (added on 2026-12-28, after the release).
> None of these faults affects the calculation, and the Windows version has none of them.
>
> - **macOS:** the program closes by itself between 5 and 18 seconds after it starts
>   with a new project. Use it on Windows. On a Mac, a project with a single analysis
>   can be opened with a double click when the program is closed.
> - **Ubuntu 24.04 and 26.04, Debian 13, Fedora 45 and openSUSE Tumbleweed:** the 3D
>   view is not drawn, and the program blames the graphics driver. Run
>   `sudo mv /opt/ogr-suprablock/_internal/libstdc++.so.6{,.bak}` and open it again.
> - **Ubuntu 20.04, RHEL 9 and equivalents:** the package installs and the program does
>   not start. It needs glibc 2.35 or later (`ldd --version`).
> - **openSUSE:** `zypper` stops because the package is not signed, and you have to
>   accept it.
>
> [Which systems were tried and what to do](https://opengeorock.org/docs/suprablock/verification/known-limitations.html#systems).

## Where it is reliable and where it fails

This version was reviewed against the reference program, published cases and an
independent calculation of the support (Review 03, 2026-12-25). One defect it
found, in toppling with a given bench width, is corrected here; the rest is **not
corrected in 0.1.1** and will be in later versions. The faults marked *added
on 2026-12-28* were found after the release. The
[README](https://github.com/samuelsl27/OGR-SupraBlock#where-it-is-reliable-and-where-not-yet)
has the full list.

**Reliable:** wedges of two joints and planar blocks, dry or with water, loads,
seismic and a tension crack (164 of 164 published factors of safety within
0.06 %); block toppling, with the bench width given or by default; the factor of safety with
bolts, patterns, shotcrete and pressure (2,129 cases without a difference), except
with active bolts on a joint oblique to the slope, as said below; the
partial factors of Eurocode 7; the probabilistic and sensitivity analyses, except for
the two cases with persistence below.

**It fails, and can lead to an unsafe design, in these cases:**

- **Wedges with a basal joint.** The search can miss the largest wedge (an infinite
  factor of safety instead of 0.879 in a published example), and only the largest
  one is given, which may not be the worst. Do not accept as stable a wedge with a
  basal joint. Version 0.1.0 has the same defect.
- **Wedges with a tension crack and a given slope length.** The length is measured
  before the crack cuts the wedge, and a wedge that would fit once cut can come out
  smaller and, with cohesion, with too high a factor of safety (6.51 instead of 4.14
  in one sample of a published example; 41 of 1,368 random geometries, by a
  median of 7.6 %). Compute also with «Use default length» ticked: if the crest length
  of that wedge fits in your slope, its factor is the right one. Version 0.1.0 does
  the same.
- **Active bolts with orientation efficiency on a joint oblique to the slope**
  (*added on 2026-12-28*). A new bolt is active and has it. The efficiency is measured
  with the direction in which the block would slide without the bolts, and comes out
  too high: with a joint 7° away from the slope, 1.672 where 1.620 is right; with 18°,
  1.593 where 1.381 is right. It also happens in wedges that slide on one plane without
  the bolts and along the line of intersection with them (2.749 where 2.102 is right).
  Compute also with the bolts as passive, which are not affected, and do not rely on a
  small margin. Version 0.1.0 does the same.
- **Persistence in the planar failure, with small spacing, trace length and an oblique
  joint** (*added on 2026-12-28*). With the true dip, the block is reduced too much and
  the probability of failure comes out too low: 0.49 where 0.83 is right, with a joint
  20° away from the slope and no bolts. Do not combine «Trace length» with small spacing
  in the planar failure. Version 0.1.0 does the same.
- **The probability of failure of wedges held by a pattern, with persistence** (*added
  on 2026-12-28*). Every wedge is centred under a column of bolts, although on site it
  may fall between two. In one example the program gives 0.04; the mean over 16 positions
  of the pattern is 0.55, and between two columns it is 0.83. There is no warning. Repeat
  with «Horizontal offset» at half the spacing and keep the higher probability.
- **The report of a pattern with «Use intelligent support optimization».** It prints
  the spacing that was typed next to the factor of safety of the spacing found. Type
  the spacing found, turn the optimization off and compute again before making the
  report. Version 0.1.0 has the same defect.
- **Changing the spacing of a pattern with «Use intelligent support optimization», in a
  probabilistic analysis or with several patterns** (*added on 2026-12-28*). After the
  change, the results of the old spacing are still shown as up to date, and «Compute»
  does not redo them: 1.484 where 0.816 is right, from 0.5 to 5 m. Turn the optimization
  of the pattern off, type its spacing and compute. In a probabilistic analysis the box
  is greyed out: do it in a deterministic one and go back.
- **A decimal comma.** Typing «12,5» leaves 125: the comma does not go in and the 5
  does. Type 12.5.
- **«Required Support Pressure»** is not the pressure to put on the face: asking for
  1.5, it can leave the block at 1.24. Put the pressure in the model and compute.
- **Pure flexural toppling**, of columns without joints at their base, is not
  modelled: 1.068 with block-flexure where 0.76 is published.

**With care:** toppling held by bolts, whose high factor may hide a small margin
(1.85 goes down to 0.50 with an earthquake of 0.02 g); bolts that add nothing
without a warning; the defaults of the bolts (active, cosine efficiency), which ask
for 2 to 4 times more bolts than a passive calculation; the minimum bench width of
the planar failure, 0.3 to 1.6 m short between 40° and 75°; BS 8006, a standard for
reinforced soil whose factors fm and fn are taken as 1; and shotcrete, checked only
in direct shear. The program checks a support, it does not size it.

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
- **The tension crack cuts the block before the bench width limits it** (review
  R02-29). With a tension crack and a given bench width, the whole block was
  first reduced to fit the bench and then cut, although what the crack leaves
  often fits already. The block came out too small and, with cohesion, its
  factor of safety too high, on the unsafe side (1.060 instead of 1.004 in a
  wedge and 1.020 instead of 0.984 in a planar block, both 30 m high with a
  bench of 25 m). Now the bench width measures the cut block and, when it does
  not fit, reduces it together with its crack, also when the crack is farther
  from the crest than the bench width (until now, the block without crack, with
  a factor of safety up to three times higher). «Critical Tension Crack…»
  searches those distances too, and all the distances at which the crack cuts
  the planar block when the user scales it (until now it could stop short of
  the lowest factor of safety). Without a crack, with an
  automatic bench width or with a basal joint nothing changes. A saved project
  keeps its results until it is computed again.
- **In the toppling, a bolt acts on the first block it enters** (reviews R02-01
  and R02-03). A spot bolt, and each row of a pattern, acted on the block under
  its head, although it may enter another one first. Near the edge of two blocks
  the factor of safety came out too high, on the unsafe side (0.888 instead of
  0.742 with a spot bolt and 1.248 instead of 1.069 with a pattern of 3 × 2.5 m).
  The 2D section and the 3D view draw the force on that block, and a spot bolt
  that enters no block is left out and said.
- **The toppling gives the first failure of the toe** (review R02-03). Without
  cohesion, the search of the factor of safety could step over a narrow range in
  which the toe already fails and give a higher one, on the unsafe side, also
  without bolts (0.791 instead of 0.732 in a published example with water).
- **With a given bench width, the last block of the toppling is formed** (review
  R02-05). The block under the bench could be left out. The volume and the weight
  come out larger (6209 m³ instead of 5496 m³ in an example), usually with the
  same factor of safety; in one joint of a published example it goes down from
  5.77 to 5.09.
- **The automatic slope length is 25 units of length of the project** (review
  R02-04): 25 ft in imperial units, where it was 25 m. In an imperial project
  with the automatic length, the volumes, weights and areas of the planar failure
  and the toppling were 3.28 times larger; with loads or bolts, the factor of
  safety may change too. An imperial project of 0.1.0 says so when it opens.
  Metric projects do not change.
- **The failure modes of the toppling blocks at the limit state** (review
  R02-06). Blocks at their own limit could be counted as sliding or toppling
  because of the rounding of the search. The volumes by failure mode change; the
  factor of safety does not.
- **The statistics of the factor of safety are capped at 100** (review R02-09).
  The mean, the deviation, the maximum and the reliability indices of the wedge
  and the planar failure count as 100 the larger and the infinite factors, as the
  program of reference does: a single wedge of almost no volume moved the mean.
  The probabilistic summary and the report say the cap and how many factors take
  it, and the dialogs of the histogram and of the cumulative plot come with it
  ticked. It can be removed or changed (`cap` and `uncapped` in the API and the
  MCP server). The tables, the minimum factor and the probabilities do not change.
- **The wedges of almost no volume are computed** (review R02-09), since
  OGR-CoreBlock v0.1.23: until now they were lost. A published example gives its
  2300 wedges, three more than before.

## New

- **The ponded water can enter the joints** (review R02-10). «Slope >
  Properties… > Water Parameters» has a new box, «The ponded water enters the
  joints», off by default. Until now the faces of the slope were always
  impermeable and the ponded water could only hold the block; with pervious
  faces the factor of safety is lower (0.824 instead of 1.082 in the published
  planar case). With it, each point of the joints and of the tension crack of a
  wedge or a planar block takes the larger of the pressure of the ponded water
  and that of the groundwater method. With «Percent filled» the pressure is that
  of the depth under the surface of the water, so the factor may change even with
  the ponded water below the block; the place of the peak is not used. The 2D
  section draws the free surface and, in the planar failure, the pressure on the
  plane with its values. Toppling does not change, and the program says so.
- **The shear strength of a joint can be the random variable** (review R02-19).
  In a probabilistic analysis, «Joints > Properties…» has a new page, «Random
  Variables»: each property draws the parameters of its model, as before, or its
  shear strength, lognormal or gamma, with one coefficient of variation (0.25 by
  default; 0.15 to 0.35 are typical: Miller, Girard and McHugh, 2000). It is the
  practical way with Barton-Bandis and the power curve, whose parameters seldom
  have known distributions. Each sample multiplies the strength of the mean
  parameters by one factor per property, in the wedge, the planar failure and
  the toppling; the waviness and the tensile strength do not take it. The
  factor is one more column of the samples, the charts and the report.
- **A double click on a chart shows the block** (review R02-20). On a scatter
  plot, a histogram or a cumulative plot of the results, it takes the block
  nearest to the pointer among those in view, as its row of the table does: the
  tab of its failure opens with the block in the 3D view, the 2D section and the
  result details, and the row is selected. With the tabs tiled, the chart stays
  beside it. It is the way to look at the odd blocks of a probabilistic analysis
  of thousands of samples without a filter. A chart that is out of date shows no
  block and says why. In the API, the histogram and the cumulative plot give the
  ID of the block of each value (`ids`).
- **A joint is named by its set** (review R02-21). With several joint sets, the
  table, the details, the views, the status bar and the report say «Set 4: Joint
  44», the number the joint has in its own set, instead of «Joint 83», so a row
  can be found in the project the joints came from. The number in the project is
  in the help of the cell. With one set nothing changes. The set of each joint
  and its number in it are new columns, to show, to filter by and, with several
  sets, in the exported table, whose joint column keeps the number in the
  project. The panel of joints and the table of joints of the report give the
  two numbers.
- **The panel of joints tells the sets out of the analysis**: «(not in the
  analysis)» after the name, in italics, and *View → «Joint Sets Not in the
  Analysis»* hides them.
- **The bonded length of a grouted dowel can be a percentage of the bolt**
  (review R02-17). In «Support > Bolt Properties…», the box «In %»: each pattern
  and each spot bolt takes that part of its own length, measured from its end,
  in the three failures, the force diagram, the views and the report. Given so
  it is not a sensitivity or random variable; in metres nothing changes.
- **The place of a bolt pattern with a click** (review R02-17). «Select
  Location…», in the dialog of the patterns, puts the dialog aside; a click on
  the slope face or the upper face of a 3D view brings it back with that face
  and the offsets of the point, where a bolt of the first row goes. Esc leaves
  everything as it was, and nothing changes in the project until Apply or OK.
- **A double click on a bolt of a 3D view opens its data** (review R02-17): its
  pattern or its spot bolt, chosen in its dialog. With the pointer over it, the
  view says which it is, its property and its length. Off the bolts, a double
  click opens the tab of the failure, as before.
- **Joints from versions 7 and 9 of the stereonet program** (review R02-18).
  *Joints > Import Joints…*, the API and the MCP server read, besides the
  projects of version 8, those of version 7 and the results file that version 9
  exports, with its sets and its Terzaghi weights. The results file of tutorial 8
  gives the published factors of safety: 0.342, 0.342 and 0.814 with every set.
  The projects of versions 5, 6 and 9 are not read. A damaged file says that it is
  damaged.
- **The orientation of the tension crack with a Fisher distribution** (review
  R02-25). In a probabilistic analysis, «Slope > Geometry…» lets the crack vary
  around its mean plane, with a standard deviation in degrees or a K, as the
  joints do, instead of its dip and its dip direction apart.
- **Your pictures, colour and font in the report** (review R02-25). The Report
  Generator puts PNG or JPEG pictures (up to 10 MB each) after the section you
  choose, with their caption; they are kept in the project. The titles, the
  headers of the tables and the rules take the colour you choose, and the text
  the font.
- **The Excel file of a chart has the chart** (review R02-25), drawn by the
  spreadsheet from the cells of the table: the histogram, the scatter and
  cumulative plots, the bench design and the sensitivity analysis.
- The project file goes to version 30. Older projects open with the ponded water
  out of the joints and the parameters as random variables, and keep their
  results.
- **Installers for macOS and Linux** (spec 021), besides those of Windows. The
  program goes to the applications of the system with its icon, and `.ogrsb`
  projects open with a double click. macOS needs 14.4 or later on Apple Silicon.

  | System | File |
  |---|---|
  | Windows 10/11 (x64) | `OGR-SupraBlock-0.1.1-windows-x64-setup.exe`, the usual one |
  | Windows 10/11 (x64) | `OGR-SupraBlock-0.1.1-windows-x64.msi`, for deployments |
  | Windows 10/11 (x64) | `OGR-SupraBlock-0.1.1-windows-x64.zip`, portable |
  | macOS 14.4+ (Apple Silicon) | `OGR-SupraBlock-0.1.1-macos-arm64.pkg` |
  | Debian, Ubuntu (x86_64) | `ogr-suprablock_0.1.1_amd64.deb` |
  | Fedora, openSUSE (x86_64) | `ogr-suprablock-0.1.1-1.x86_64.rpm` |

  They are not signed: the first time, Windows SmartScreen asks for confirmation
  (*More info → Run anyway*) and macOS may refuse to open the package (System
  Settings → Privacy & Security → *Open Anyway*). On Windows, install over 0.1.0;
  your projects and settings stay.
- **A complete «About OGR SupraBlock»** (Help menu, spec 001): the versions of the
  program, of OGR-CoreBlock and of OGR-GUI, the licence, the author and
  the site of the suite, as in the other programs of the suite.
  The site opens in the browser only when you click its link.
- **The force diagram of the bolts** (review R02-11). *Results > Show Force
  Diagrams* draws on each bolt of the block in view the tensile force available
  along it, each stretch in the colour of its failure mode, in the 3D view and in
  the 2D section, in the three failures. Off by default. The bolts now take the
  colour of their property and are drawn thicker along the bonded length.
- **The support of each block** (review R02-12). The details of the wedge or the
  planar block in view, and the report, give the bolts that act on it, one by one,
  with their failure mode, capacity, efficiency and force, and the traces, the
  force and the weight of the shotcrete. *Results > Export Block Bolts…* writes
  them to CSV or Excel (`block_bolts` and `block_bolts_export` in the API and the
  MCP server).
- **The loads and the support as variables** (review R02-13). The sensitivity
  analysis also takes the pressure on each face, the point loads, the thickness
  and the strength of the shotcrete, and the length and the spacings of each bolt
  pattern. In a probabilistic analysis, the pressures and the seismic coefficients
  can have a distribution.
- **The water forces of each toppling block** (review R02-07): on the base, the
  rear face, the front face and the top, in the table of blocks, the report and
  the exports. The heading of the normal force says that it is the effective one.
- **Warnings about bolts that do not hold, or hold too much** (reviews R02-08,
  R02-15 and R02-16): the spot bolts that go through no wedge or planar block;
  those that end before the rock under the toppling blocks; and the joints whose
  internal bolts act as a force couple, whose factor of safety may be too high.
- **«Bolts with their tensile capacity alone»** (review R02-15), in the toppling
  settings and off by default, to compare with programs that do so. It leaves out
  the pullout, the plate and the anchor, so the factor of safety may be too high:
  do not use it to design.
- **The optimization of a bolt pattern takes a fifth of the time** (review
  R02-14) with thousands of wedges. No number changes.

## Small improvements

- **The `.exe` installer opens with a welcome page** with the icon of the program,
  and uninstalling it leaves nothing of the `.ogrsb` file type in the registry.
- **The editors write enough decimals in MPa, tonnes, tons/ft² and ksf**: five
  in MPa («0.02417», before «0.02»), three in tonnes. In kPa and psf nothing
  changes, nor do the decimals chosen in the display options.
- **Most number boxes say why they do not take a key**: a comma, a figure that
  takes the number out of its range or one decimal too many does not go in, and
  a note under the box says so. Before, «150» in a box up to 100 was shown and
  counted as 15.
- The arrows of the numeric fields and the chosen row of a list are easy to see
  in both themes.
- **A click on the header of a column of text sorts the table** («Joint 1»,
  «Scaled By»…), with «Joint 9» before «Joint 83». Before, it gave an error.
- The button that gives a joint property to the chosen rows says «Assign to
  selected rows», without the colon that made it look like a label.
- **Example models** (review R02-22). *File → «Open Example»* opens seven
  published cases: three planar failures (one with bolts and an earthquake, one
  probabilistic), two wedges and two topplings. Each opens as a new project, in
  the language of the window, and its project summary says what it is, how it was
  built, its published result, the program's and the source. The API and the MCP
  server list and open them (`example_list`, `example_open`).
- **Dialogs that say what they mean** (review R02-23). With the default length,
  the grey box shows the length computed with. The button of a negative dip of
  the upper face names both planes, and when the slope face turns, turning the
  upper face too is offered. «Percent filled» says of what height it is a percent
  and to what elevation the water comes in the critical planar block; the ponded
  water, where the toe is and how deep it is. A joint pressure that is not used
  says why, and a waviness kept with a new strength model is said.
- The question that offers the method «Water surface» closes when it is no
  longer true; it stayed after the method had been changed (review R02-23).
- The dialogs open centred on their window, whatever other windows are open
  (review R02-23).
- *Batch Compute* takes the path of a folder or a project, written or pasted
  (review R02-23).
- The statistics row of the joint orientations is always in its place, grey with
  its reason in a deterministic analysis; and the bolt efficiency methods have
  their names in Spanish.
- *View > Dark Theme* changes the theme in one click, in every window (review
  R02-25).
- *File > Page Setup…* gives the header and the footer of the printed views and
  charts; without it, the project summary at the foot, as before (review R02-25).
- **Both faces of each toppling block** (review R02-24). The details of the
  toppling blocks give, besides the force each passes to the one below, the one
  it takes from the block above, its part by mode and the shear on that joint.
  The tip of each header says which face it is of.
- *Export All Rows and Columns…* writes the whole table without changing the
  columns shown. The dialog of the columns has *Show All*, opens with fourteen in
  view and says that they are saved with the project (review R02-24).
- A sensitivity curve that runs along the design factor of safety says so,
  «FS = 1 from 45 ° to 55 °»; the last figure of each point was taken for a
  crossing. The legends and the notes of the charts fit in them (review R02-24).
- The charts of occurrence by backbreak cell say how many of the blocks generated
  give no valid block at each angle, and can start with them at a backbreak of 0
  (`zero_cell` in the API and the MCP server; review R02-24).
- Bench chart *Cumulative Mean Volume of Failed Blocks*, for the wedge and the
  planar failure: at each bench face angle, the sum of the mean volumes of the
  angles of the series up to it. A note says that it depends on the interval
  between angles (`cumulative_mean_volume` in the API and the MCP server; review
  R02-28).
- **Drawing options** (review R02-28), kept with the project. In the stereonet,
  the shape and the size of the poles and of the intersections. In the contours,
  the palettes Turbo, Magma, Plasma, Cividis and Batlow, the bands by their size
  and a table of colours of one's own. In the 3D view, *Wireframe*, also in its
  menu, and the *Width of the edges*. *Show edges* chosen in the menu of the view
  is now kept too. The projects of before are drawn as they were.
- Turning the 3D views with the mouse, the slope follows the cursor vertically too:
  dragging down shows it more from above, dragging up more from below. It went the
  other way round.

## Under the hood

- OGR-CoreBlock v0.1.32 (from v0.1.19) and OGR-GUI v0.2.11: the dialogs that keep
  their size, the colour scheme of the theme, the faces of a block drawn in
  front of the slope and the OpenGL test of the Windows program now come from
  the shared libraries, and this program's own copies are gone.

## Español

> **Antes de instalar en macOS o Linux** (añadido el 2026-12-28, después de publicar).
> Ninguno de estos fallos afecta al cálculo, y la versión de Windows no los tiene.
>
> - **macOS:** el programa se cierra solo entre 5 y 18 segundos después de arrancar con
>   un proyecto nuevo. Úsalo en Windows. En un Mac, un proyecto con un solo análisis se
>   puede abrir con doble clic si el programa está cerrado.
> - **Ubuntu 24.04 y 26.04, Debian 13, Fedora 45 y openSUSE Tumbleweed:** la vista 3D no
>   se dibuja, y el programa culpa al controlador gráfico. Ejecuta
>   `sudo mv /opt/ogr-suprablock/_internal/libstdc++.so.6{,.bak}` y vuelve a abrirlo.
> - **Ubuntu 20.04, RHEL 9 y equivalentes:** el paquete se instala y el programa no
>   arranca. Necesita glibc 2.35 o posterior (`ldd --version`).
> - **openSUSE:** `zypper` se para porque el paquete no lleva firma, y hay que
>   aceptarlo.
>
> [En qué sistemas se probó y qué hacer](https://opengeorock.org/es/docs/suprablock/verification/known-limitations.html#systems).

### En qué es fiable y en qué falla

Esta versión se ha revisado contra el programa de referencia, casos publicados y un
cálculo independiente del sostenimiento (Revisión 03, 2026-12-25). Un fallo de los
que encontró, el del vuelco con una anchura de berma dada, está corregido aquí; los
demás **no están corregidos en la 0.1.1** y lo estarán en versiones posteriores.
Los marcados como *añadido el 2026-12-28* se encontraron después de publicarla.
La lista completa está en el
[README](https://github.com/samuelsl27/OGR-SupraBlock/blob/main/README.es.md#dónde-es-fiable-y-dónde-todavía-no).

**Fiable:** cuñas de dos juntas y bloques planos, en seco o con agua, cargas, sismo y
grieta de tracción (164 de 164 factores de seguridad publicados, a menos del 0,06 %);
vuelco de bloques, con la anchura de berma dada o automática; el factor de seguridad con
bulones, mallas, gunita y presión (2129 casos sin ninguna diferencia), salvo con
bulones activos y una junta oblicua al talud, como se dice más abajo; los
coeficientes parciales del Eurocódigo 7; y los análisis probabilístico y de
sensibilidad, salvo en los dos casos con persistencia de más abajo.

**Falla, y puede llevar a un diseño inseguro, en estos casos:**

- **Cuñas con junta basal.** La búsqueda puede saltarse la cuña mayor (factor de
  seguridad infinito en vez de 0,879 en un ejemplo publicado), y solo se da la mayor,
  que puede no ser la peor. No des por estable una cuña con junta basal. La 0.1.0
  tiene el mismo defecto.
- **Cuñas con grieta de tracción y longitud del talud dada.** La longitud se mide
  antes de que la grieta corte la cuña, y una que cabría ya cortada puede salir más
  pequeña y, con cohesión, con un factor de seguridad demasiado alto (6,51 en vez de
  4,14 en una muestra de un ejemplo publicado; 41 de 1368 geometrías al azar, un
  7,6 % de mediana). Calcula también con «Longitud automática» marcada: si
  la longitud en la cresta de esa cuña cabe en tu talud, su factor es el correcto. La
  0.1.0 hace lo mismo.
- **Bulones activos con eficiencia por orientación y una junta oblicua al talud**
  (*añadido el 2026-12-28*). Un bulón nuevo es activo y la tiene. La eficiencia se mide
  con la dirección en que deslizaría el bloque sin los bulones, y sale demasiado alta:
  con una junta desviada 7° del talud, 1,672 donde lo correcto es 1,620; con 18°, 1,593
  donde lo correcto es 1,381. También pasa en cuñas que deslizan por un plano sin los
  bulones y por la línea de intersección con ellos (2,749 donde lo correcto es 2,102).
  Calcula también con los bulones como pasivos, que no están afectados, y no te fíes de
  un margen pequeño. La 0.1.0 hace lo mismo.
- **Persistencia en la rotura plana, con espaciado pequeño, longitud de traza y una
  junta oblicua** (*añadido el 2026-12-28*). Con el buzamiento real, el bloque se reduce
  de más y la probabilidad de rotura sale demasiado baja: 0,49 donde lo correcto es
  0,83, con una junta desviada 20° del talud y sin bulones. No combines la longitud de
  traza con el espaciado pequeño en la rotura plana. La 0.1.0 hace lo mismo.
- **La probabilidad de rotura de las cuñas sostenidas con una malla, con persistencia**
  (*añadido el 2026-12-28*). Cada cuña queda centrada bajo una columna de bulones, aunque
  en obra puede caer entre dos. En un ejemplo, el programa da 0,04; la media de 16
  posiciones de la malla es 0,55, y entre dos columnas es 0,83. No hay ningún aviso.
  Repite el cálculo con «Desfase horizontal» a la mitad del espaciado y quédate con la probabilidad más alta.
- **El informe de una malla con «Optimizar el espaciado».** Escribe la separación
  tecleada junto al factor de seguridad de la hallada. Teclea la separación hallada,
  quita la optimización y vuelve a calcular antes de hacer el informe. La 0.1.0 tiene
  el mismo defecto.
- **Cambiar el espaciado de una malla con «Optimizar el espaciado», en un análisis
  probabilístico o con varias mallas** (*añadido el 2026-12-28*). Después del cambio se
  siguen viendo como actuales los resultados del espaciado anterior, y «Calcular» no los
  rehace: 1,484 donde lo correcto es 0,816, al pasar de 0,5 a 5 m. Quita la optimización
  de la malla, teclea su espaciado y calcula. En un análisis probabilístico la casilla
  sale en gris: hazlo en uno determinista y vuelve.
- **La coma decimal.** Al teclear «12,5» queda 125: la coma no entra y el 5 sí.
  Teclea 12.5.
- **«Presión de sostenimiento necesaria»** no es la presión que hay que poner en la
  cara: pidiendo 1,5, puede dejar el bloque en 1,24. Pon la presión en el modelo y
  calcula.
- **El vuelco por flexión pura**, de columnas sin juntas en la base, no está
  modelado: 1,068 con el de bloques con flexión donde lo publicado es 0,76.

**Con cuidado:** el vuelco sostenido con bulones, cuyo factor alto puede esconder poco
margen (1,85 baja a 0,50 con un sismo de 0,02 g); los bulones que no aportan nada sin
que se avise; los valores de fábrica de los bulones (activo, eficiencia coseno), que
piden de 2 a 4 veces más bulones que un cálculo pasivo; la anchura mínima de berma de
la rotura plana, de 0,3 a 1,6 m corta entre 40 y 75°; BS 8006, una norma de suelos
reforzados cuyos factores fm y fn se toman como 1; y la gunita, que solo se comprueba
a corte directo. El programa comprueba un sostenimiento, no lo dimensiona.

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
- **La grieta de tracción corta el bloque antes de que lo limite la berma**
  (revisión R02-29). Con grieta y anchura de berma dadas, el bloque entero se
  reducía primero hasta caber en la berma y se cortaba después, aunque lo que
  deja la grieta a menudo ya cabe. El bloque salía demasiado pequeño y, con
  cohesión, su factor de seguridad demasiado alto, del lado inseguro (1,060 en
  vez de 1,004 en una cuña y 1,020 en vez de 0,984 en un bloque plano, los dos
  de 30 m de altura con una berma de 25 m). Ahora la berma mide el bloque
  cortado y, si no cabe, lo reduce junto con su grieta, también cuando la grieta
  queda más allá de la berma (hasta ahora, el bloque sin grieta, con un factor
  de seguridad hasta tres veces mayor). «Grieta crítica…» busca
  también en esas distancias, y en todas las que cortan el bloque plano cuando
  el usuario lo escala (hasta ahora podía quedarse antes del factor de seguridad
  más bajo). Sin grieta, con la berma
  automática o con junta basal no cambia nada. Un proyecto guardado conserva sus
  resultados hasta que se vuelve a calcular.
- **En el vuelco, un bulón actúa sobre el primer bloque que atraviesa**
  (revisiones R02-01 y R02-03). Un bulón suelto, y cada fila de una malla,
  actuaban sobre el bloque que hay bajo su cabeza, aunque entraran antes en otro.
  Cerca del borde de dos bloques el factor de seguridad salía demasiado alto, del
  lado inseguro (0,888 en vez de 0,742 con un bulón suelto y 1,248 en vez de 1,069
  con una malla de 3 × 2,5 m). La sección 2D y la vista 3D dibujan la fuerza en
  ese bloque, y un bulón suelto que no entra en ninguno se deja fuera y se dice.
- **El vuelco da la primera rotura del pie** (revisión R02-03). Sin cohesión, la
  búsqueda del factor de seguridad podía saltarse un intervalo estrecho en el que
  el pie ya falla y dar uno más alto, del lado inseguro, también sin bulones
  (0,791 en vez de 0,732 en un ejemplo publicado con agua).
- **Con una anchura de berma dada, se forma el último bloque del vuelco**
  (revisión R02-05). El bloque que queda bajo la berma podía faltar. El volumen y
  el peso salen mayores (6209 m³ en vez de 5496 m³ en un ejemplo), casi siempre
  con el mismo factor de seguridad; en una junta de un ejemplo publicado baja de
  5,77 a 5,09.
- **La longitud automática del talud son 25 unidades de longitud del proyecto**
  (revisión R02-04): 25 pies en unidades imperiales, donde eran 25 m. En un
  proyecto imperial con la longitud automática, los volúmenes, pesos y áreas de la
  rotura plana y del vuelco eran 3,28 veces mayores; con cargas o bulones puede
  cambiar también el factor de seguridad. Un proyecto imperial de la 0.1.0 lo dice
  al abrirse. Los proyectos métricos no cambian.
- **Los modos de rotura de los bloques de vuelco en el estado límite** (revisión
  R02-06). Los bloques en su propio límite podían contarse como deslizamiento o
  vuelco por el redondeo de la búsqueda. Cambian los volúmenes por modo; el factor
  de seguridad, no.
- **Tope de 100 en las estadísticas del FS** (revisión R02-09). La media, la
  desviación, el máximo y los índices de fiabilidad de la cuña y la plana cuentan
  como 100 los factores mayores y los infinitos, como el programa de referencia:
  una sola cuña casi sin volumen movía la media. El resumen probabilístico y el
  informe dicen el tope y cuántos lo toman, y los diálogos del histograma y de la
  acumulada lo traen marcado. Se puede quitar o cambiar (`cap` y `uncapped` en la
  API y el servidor MCP). Las tablas, el FS mínimo y las probabilidades no cambian.
- **Se calculan las cuñas casi sin volumen** (revisión R02-09), desde
  OGR-CoreBlock v0.1.23: hasta ahora se perdían. Un ejemplo publicado da sus 2300
  cuñas, tres más que antes.

### Nuevo

- **El agua encharcada puede entrar por las juntas** (revisión R02-10). «Talud >
  Propiedades… > Parámetros de agua» tiene una casilla nueva, «El agua encharcada
  entra por las juntas», sin marcar por defecto. Hasta ahora las caras del talud
  eran siempre impermeables y el agua encharcada solo podía sujetar el bloque; con
  caras permeables el coeficiente de seguridad baja (0,824 en vez de 1,082 en el
  caso publicado de rotura plana). Con ella, cada punto de las juntas y de la
  grieta de tracción de una cuña o de un bloque plano toma la mayor entre la
  presión del agua encharcada y la del método del agua subterránea. Con «Por
  llenado» la presión es la de la profundidad bajo la superficie del agua, así que
  el coeficiente puede cambiar aunque el agua encharcada quede por debajo del
  bloque; el lugar de la presión máxima no se usa. La sección 2D dibuja la
  superficie libre y, en la rotura plana, la presión sobre el plano con sus
  valores. El vuelco no cambia, y el programa lo dice.
- **La resistencia a corte de una junta puede ser la variable aleatoria**
  (revisión R02-19). En un análisis probabilístico, «Juntas > Propiedades…» tiene
  una página nueva, «Variables aleatorias»: cada propiedad sortea los parámetros
  de su modelo, como hasta ahora, o su resistencia a corte, lognormal o gamma, con
  un solo coeficiente de variación (0,25 por defecto; lo típico es de 0,15 a 0,35:
  Miller, Girard y McHugh, 2000). Es la forma práctica con Barton-Bandis y la curva
  potencial, cuyos parámetros casi nunca tienen distribuciones conocidas. Cada
  muestra multiplica la resistencia de los parámetros medios por un factor por
  propiedad, en la cuña, la rotura plana y el vuelco; la ondulación y la
  resistencia a tracción no lo llevan. El factor es una columna más de las
  muestras, las gráficas y el informe.
- **Un doble clic en una gráfica enseña el bloque** (revisión R02-20). En una
  gráfica de dispersión, un histograma o una acumulada de los resultados, toma el
  bloque más cercano al puntero entre los que se ven, como hace su fila de la
  tabla: se abre la pestaña de su rotura con el bloque en la vista 3D, la sección
  2D y los detalles del resultado, y la fila queda elegida. Con las pestañas en
  mosaico, la gráfica sigue al lado. Es la forma de mirar los bloques raros de un
  probabilístico de miles de muestras sin un filtro. Una gráfica desfasada no
  enseña ningún bloque y dice por qué. En la API, el histograma y la acumulada
  dan el ID del bloque de cada valor (`ids`).
- **Una junta se nombra por su familia** (revisión R02-21). Con varias familias,
  la tabla, los detalles, las vistas, la barra de estado y el informe dicen «Set
  4: Junta 44», el número de la junta en su familia, en vez de «Junta 83», y una
  fila se encuentra en el proyecto del que vienen las juntas. El número en el
  proyecto está en la ayuda de la celda. Con una familia no cambia nada. La
  familia de cada junta y su número en ella son columnas nuevas, para enseñar,
  para filtrar y, con varias familias, en la tabla exportada, cuya columna de la
  junta conserva el número en el proyecto. El panel de juntas y la tabla de
  juntas del informe dan los dos números.
- **El panel de juntas distingue las familias fuera del análisis**: «(fuera del
  análisis)» tras el nombre, en cursiva, y una orden del menú «Ver» las esconde.
- **La longitud adherida de un inyectado puede darse en % de la del bulón**
  (revisión R02-17). En «Sostenimiento > Propiedades de bulón…», la casilla
  «En %»: cada malla y cada bulón suelto toma esa parte de su propia longitud,
  medida desde su extremo, en las tres roturas, el diagrama de fuerza, las
  vistas y el informe. Dada así no es variable de sensibilidad ni aleatoria; en
  metros nada cambia.
- **El sitio de una malla de bulones con un clic** (revisión R02-17). «Elegir en
  la vista…», en el diálogo de las mallas, lo aparta; un clic en la cara del
  talud o en la superior de una vista 3D lo devuelve con esa cara y los desfases
  del punto, donde va un bulón de la primera fila. Esc lo deja todo como estaba,
  y nada cambia en el proyecto hasta «Aplicar» o «Aceptar».
- **Un doble clic en un bulón de una vista 3D abre sus datos** (revisión R02-17):
  su malla o su bulón suelto, ya elegido en su diálogo. Con el puntero encima, la
  vista dice cuál es, su propiedad y su longitud. Fuera de los bulones, el doble
  clic abre la pestaña de la rotura, como antes.
- **Juntas de las versiones 7 y 9 del programa de redes estereográficas**
  (revisión R02-18). *Juntas > Importar juntas…*, la API y el servidor MCP leen,
  además de los proyectos de la versión 8, los de la 7 y el archivo de resultados
  que exporta la 9, con sus familias y sus pesos de Terzaghi. El archivo de
  resultados del tutorial 8 da los factores de seguridad publicados: 0,342, 0,342
  y 0,814 con todas las familias. Los proyectos de las versiones 5, 6 y 9 no se
  leen. Un archivo dañado dice que lo está.
- **La orientación de la grieta de tracción con una distribución de Fisher**
  (revisión R02-25). En un análisis probabilístico, «Talud > Geometría…» deja que
  la grieta varíe alrededor de su plano medio, con una desviación típica en
  grados o una K, como las juntas, en lugar de su buzamiento y su dirección de
  buzamiento por separado.
- **Imágenes, color y fuente propios en el informe** (revisión R02-25). El
  generador de informes pone imágenes PNG o JPEG (hasta 10 MB cada una) tras la
  sección que se elija, con su pie; se guardan en el proyecto. Los títulos, las
  cabeceras de las tablas y las reglas toman el color elegido, y el texto, la
  fuente.
- **El Excel de una gráfica lleva la gráfica** (revisión R02-25), dibujada por la
  hoja de cálculo con las celdas de la tabla: el histograma, la dispersión, la
  acumulada, el diseño de banco y la sensibilidad.
- El archivo de proyecto pasa a la versión 30. Los proyectos anteriores se abren
  con el agua encharcada fuera de las juntas y los parámetros como variables
  aleatorias, y conservan sus resultados.
- **Instaladores para macOS y Linux** (spec 021), además de los de Windows. El
  programa queda entre las aplicaciones del sistema con su icono, y los proyectos
  `.ogrsb` se abren con doble clic. En macOS hace falta la 14.4 o posterior, con
  Apple Silicon.

  | Sistema | Archivo |
  |---|---|
  | Windows 10/11 (x64) | `OGR-SupraBlock-0.1.1-windows-x64-setup.exe`, el habitual |
  | Windows 10/11 (x64) | `OGR-SupraBlock-0.1.1-windows-x64.msi`, para despliegues |
  | Windows 10/11 (x64) | `OGR-SupraBlock-0.1.1-windows-x64.zip`, portátil |
  | macOS 14.4+ (Apple Silicon) | `OGR-SupraBlock-0.1.1-macos-arm64.pkg` |
  | Debian, Ubuntu (x86_64) | `ogr-suprablock_0.1.1_amd64.deb` |
  | Fedora, openSUSE (x86_64) | `ogr-suprablock-0.1.1-1.x86_64.rpm` |

  No están firmados: la primera vez, Windows SmartScreen pide confirmación (*Más
  información → Ejecutar de todas formas*) y macOS puede negarse a abrir el paquete
  (Ajustes del Sistema → Privacidad y seguridad → *Abrir igualmente*). En Windows,
  instálalo encima de la 0.1.0; tus proyectos y ajustes se conservan.
- **Un «Acerca de OGR SupraBlock» completo** (menú Ayuda, spec 001): las versiones
  del programa, de OGR-CoreBlock y de OGR-GUI, la licencia, el autor y el
  sitio de la suite, como en los demás programas de la suite. El
  sitio se abre en el navegador solo al pulsar su enlace.
- **El diagrama de fuerza de los bulones** (revisión R02-11). *Resultados >
  Mostrar diagramas de fuerza* dibuja sobre cada bulón del bloque en vista la
  fuerza de tracción disponible a lo largo de él, cada tramo con el color de su
  modo de fallo, en la vista 3D y en la sección 2D, en las tres roturas. Apagado
  por defecto. Los bulones toman ahora el color de su propiedad y se dibujan más
  gruesos en la longitud adherida.
- **El sostenimiento de cada bloque** (revisión R02-12). Los detalles de la cuña o
  del bloque plano en vista, y el informe, dan los bulones que actúan sobre él, uno
  a uno, con su modo de fallo, capacidad, eficiencia y fuerza, y las trazas, la
  fuerza y el peso de la gunita. *Resultados > Exportar bulones del bloque…* los
  escribe en CSV o Excel (`block_bolts` y `block_bolts_export` en la API y el
  servidor MCP).
- **Las cargas y el sostenimiento como variables** (revisión R02-13). El análisis
  de sensibilidad admite también la presión en cada cara, las cargas puntuales, el
  espesor y la resistencia de la gunita, y la longitud y los espaciados de cada
  malla. En un análisis probabilístico, las presiones y los coeficientes sísmicos
  pueden tener una distribución.
- **Las fuerzas del agua de cada bloque de vuelco** (revisión R02-07): en la base,
  la cara trasera, la delantera y el techo, en la tabla de bloques, el informe y
  las exportaciones. La cabecera de la fuerza normal dice que es la efectiva.
- **Avisos de los bulones que no sostienen, o que sostienen de más** (revisiones
  R02-08, R02-15 y R02-16): los bulones sueltos que no atraviesan ninguna cuña ni
  bloque plano; los que acaban antes de la roca bajo los bloques de vuelco; y las
  juntas cuyos bulones internos actúan como par, cuyo factor de seguridad puede
  ser demasiado alto.
- **«Bulones solo con su capacidad a tracción»** (revisión R02-15), en los ajustes
  del vuelco y apagada por defecto, para comparar con programas que lo hacen así.
  Deja fuera el arrancamiento, la placa y el anclaje, así que el factor de
  seguridad puede ser demasiado alto: no la uses para diseñar.
- **La optimización de una malla tarda la quinta parte** (revisión R02-14) con
  miles de cuñas. No cambia ningún número.

### Mejoras pequeñas

- **El instalador `.exe` empieza con una página de bienvenida** con el icono del
  programa, y al desinstalarlo no queda nada del tipo de archivo `.ogrsb` en el
  registro.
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
- **Un clic en la cabecera de una columna de texto ordena la tabla** («Junta 1»,
  «Escalado por»…), con «Junta 9» antes que «Junta 83». Antes daba un error.
- El botón que da una propiedad de junta a las filas elegidas dice «Asignar a las
  filas seleccionadas», sin los dos puntos que lo hacían parecer un rótulo.
- **Modelos de ejemplo** (revisión R02-22). *Archivo → «Abrir ejemplo»* abre siete
  casos publicados: tres roturas planas (una con bulones y sismo, otra
  probabilística), dos cuñas y dos vuelcos. Cada uno se abre como proyecto nuevo,
  en el idioma de la ventana, y su resumen del proyecto dice qué es, cómo se ha
  montado, el resultado publicado, el del programa y la fuente. La API y el
  servidor MCP los listan y los abren (`example_list`, `example_open`).
- **Diálogos que dicen lo que piden** (revisión R02-23). Con la longitud
  automática, la casilla gris enseña la longitud con la que se calcula. El botón
  del buzamiento negativo de la cara superior dice los dos planos, y al girar la
  cara del talud se ofrece girar también la superior. «Por llenado» dice de qué
  altura es el porcentaje y hasta qué cota llega el agua en el bloque plano
  crítico; el agua encharcada, dónde está el pie y cuánta hay sobre él. La
  presión de una junta que no se usa dice por qué, y la ondulación que se
  conserva al cambiar de modelo de resistencia se avisa.
- La pregunta que ofrece el método «Superficie freática» se cierra cuando deja
  de ser cierta; se quedaba tras haber cambiado el método (revisión R02-23).
- Los diálogos se abren centrados en su ventana, haya las que haya abiertas
  (revisión R02-23).
- *Cálculo por lotes* admite la ruta de una carpeta o de un proyecto, tecleada o
  pegada (revisión R02-23).
- La fila de la estadística de las orientaciones está siempre en su sitio, en
  gris con su motivo en un análisis determinista; y los métodos de eficiencia de
  los bulones tienen su nombre en español.
- *Ver > Tema oscuro* cambia el tema con un clic, en todas las ventanas
  (revisión R02-25).
- *Archivo > Configurar página…* da la cabecera y el pie de las vistas y gráficas
  impresas; sin ella, el resumen del proyecto al pie, como antes (revisión R02-25).
- **Las dos caras de cada bloque de vuelco** (revisión R02-24). Los detalles de los
  bloques de vuelco dan, además de la fuerza que cada uno pasa al de abajo, la que
  recibe del de encima, su parte por modo y el corte de esa junta. La ayuda de
  cada cabecera dice de qué cara es.
- *Exportar todas las filas y columnas…* escribe la tabla entera sin cambiar las
  columnas que se ven. El diálogo de columnas tiene *Mostrar todas*, abre con
  catorce a la vista y dice que se guardan con el proyecto (revisión R02-24).
- Una curva de sensibilidad que va por el factor de seguridad de diseño lo dice,
  «FS = 1 de 45 ° a 55 °»; la última cifra de cada punto se tomaba por un cruce.
  Las leyendas y las notas de las gráficas caben en ellas (revisión R02-24).
- Las gráficas de ocurrencia por celda de retroceso dicen cuántos de los bloques
  generados no dan un bloque válido en cada ángulo, y pueden empezar con ellos en
  el retroceso 0 (`zero_cell` en la API y el servidor MCP; revisión R02-24).
- Gráfica del banco *Volumen medio acumulado de los bloques que fallan*, en la
  cuña y la plana: en cada ángulo de cara, la suma de los volúmenes medios de los
  ángulos de la serie hasta él. Una nota avisa de que depende del intervalo entre
  ángulos (`cumulative_mean_volume` en la API y el servidor MCP; revisión R02-28).
- **Opciones de dibujo** (revisión R02-28), que se guardan con el proyecto. En la
  estereográfica, la forma y el tamaño de los polos y de las intersecciones. En
  los contornos, las paletas Turbo, Magma, Plasma, Cividis y Batlow, las bandas
  por su tamaño y una tabla de colores propia. En la vista 3D, *Alámbrico*,
  también en su menú, y el *Grosor de las aristas*. *Mostrar las aristas*,
  elegido en el menú de la vista, ahora también se guarda. Los proyectos
  anteriores se dibujan como hasta ahora.
- Al girar las vistas 3D con el ratón, el talud sigue al cursor también en
  vertical: arrastrar hacia abajo lo enseña más desde arriba, y hacia arriba, más
  desde abajo. Iba al revés.

### Por dentro

- OGR-CoreBlock v0.1.32 (antes v0.1.19) y OGR-GUI v0.2.11: los diálogos que no
  cambian de tamaño, el esquema de color del tema, las caras de un bloque
  dibujadas delante del talud y la prueba de OpenGL del programa de Windows
  vienen ahora de las bibliotecas comunes, y las copias propias de este
  programa se han quitado.
