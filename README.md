<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

<div align="center">

# OGR SupraBlock

### part of the **OpenGeoRock** suite

**Open-source geotechnical software, built in the open.**

Rock slope stability against **planar**, **wedge** and **toppling** failure,
computed together on one model of the slope and its joint sets, with water,
loads, seismic, rock support, sensitivity, probabilistic, persistence and
bench-design analyses. Written in Python, readable, tested and free.

[![status](https://img.shields.io/badge/version-0.1.1-orange)](#where-it-is-reliable-and-where-not-yet)
[![tests](https://img.shields.io/badge/tests-1897%20passing-brightgreen)](#tests)
[![specs](https://img.shields.io/badge/specs-20%20of%2021%20done-blue)](#how-it-is-built)
[![validation](https://img.shields.io/badge/published%20FS-164%20of%20164-brightgreen)](#validation)
[![licence](https://img.shields.io/badge/licence-AGPL--3.0--or--later-blue)](LICENSE)
[![python](https://img.shields.io/badge/python-3.11%2B-informational)](#from-the-source-code)

**English** · [Español](README.es.md)

[opengeorock.org](https://opengeorock.org) ·
[What it does](#what-ogr-suprablock-does) ·
[Validation](#validation) ·
[Reliability](#where-it-is-reliable-and-where-not-yet) ·
[Download](#download) ·
[From source](#from-the-source-code) ·
[Tests](#tests) ·
[Licence](#licence)

<img src="docs/images/all-analyses-en.png" alt="The «All Analyses» tab of a quarry slope: the critical wedge (FS 1.249), the planar block (FS 1.117) and the toppling columns (FS 0.705) of the same slope and joint sets, side by side in 3D, with the joint table at the right and the wedge results below" width="900">

</div>

---

## Why it exists

Almost every program a geotechnical engineer depends on is closed, expensive
and opaque: a black box at the centre of decisions about quarries, open pits,
road cuts and dams. When a wedge comes out with a factor of safety of 1.3,
there is no way to read *why*.

OpenGeoRock rebuilds those tools in the open: a computation core in plain
Python, a desktop interface and a test suite anyone can inspect. Results can
be checked instead of believed.

**OGR SupraBlock** is the rock-slope program of the suite's rock-block family.
The three kinematic failures of a jointed rock slope are usually computed in
three separate programs; here they are computed **at once on the same model**:
one slope geometry, one table of joint sets, one water condition, one set of
loads and one support layout feed the planar block, every wedge and the
toppling columns, and the window shows the three factors of safety side by
side. Every calculation is checked against a published case, a closed-form
solution or a verification case, never against a snapshot of what the code
prints today.

---

## What OGR SupraBlock does

### The slope

- **Slope face** (dip, dip direction, height, overhanging or not, length given
  or automatic), **upper face** (positive or falling back, bench width given or
  automatic), the **overall base inclination** of the toppling columns and an
  optional **tension crack** (orientation and distance to the crest, or the
  **critical crack**: *Analysis → Critical Crack…* finds the distance that
  gives the lowest factor of safety).
- Unit weight of the rock and, for flexural toppling, the strength of the
  intact rock (friction, cohesion, tensile strength).
- **Units**: six systems, metric with kPa, MPa or tonnes and imperial with
  tons, ksf or psf; a project keeps its values in SI internally and shows them
  in its own units.
- **Design factor of safety** and **design standards**: Eurocode 7 (DA1-C1,
  DA1-C2, DA2, DA3), BS 8006-1:2010 (reinforced slopes) and user-defined
  partial factors, each with the text of what it multiplies.

### Joints

- A table of **joint sets**, each with its orientations, colour and the
  options of each failure (lateral limits of planar and toppling, spacing of
  the toppling columns and the property of their base), and an optional
  **basal joint set** for wedges that rest on a third plane.
- **Joint properties**: Mohr-Coulomb, Barton-Bandis (with the 70° cap) and
  power-curve strength, waviness and water.
- Every pair of joints is tried as a wedge, every joint within its lateral
  limits as a planar block and as a toppling set; what is not tried says why
  (*Results → «See what is not tested»*).
- With several sets, a result names each joint by its set and its number in it
  («Set 4: Joint 44»), as the panel of joints does.
- **Example models** (*File → «Open Example»*): seven published cases of the three
  failures, one of them probabilistic, with their published result and its
  source in the project summary.
- **Import** of joints from a CSV table (dip and dip direction, strike and dip,
  or the pole) or from a stereonet program: its projects of versions 7 and 8 and
  the results file of version 9, with the count of poles, sets and repeated planes
  and what was left out.

<img src="docs/images/stereonet-en.png" alt="The stereonet tab: great circles of the slope face, the upper face and the four joints, the sliding directions of the wedge and the planar block, the lateral limits of planar and toppling failure, the failures circled in red and a legend with each plane and its result" width="860">

### Wedge failure

Tetrahedral wedges and wedges on a **basal joint** (pentahedral, with or
without socket wedges), with or without tension crack, bench and slope
length. With a basal joint, a pair of joints can form several wedges: the program
gives them all, each with its block code and its shape, and the one with the
least factor of safety is the critical one. For each wedge: factor of safety, failure mode (sliding on one joint,
on both, falling), volume, weight, the areas and normal forces of every face,
driving and resisting forces and the **support pressure needed** for the
design factor of safety.

<img src="docs/images/wedge-en.png" alt="The Wedge tab of a 25 m slope with groundwater at 50 % and a pattern of rock bolts: the wedge in 3D with its bolts, and the 2D section with the bolts, the water force, the driving force, the weight and the dimensions (FS 0.953 for a design FS of 1.5)" width="860">

### Planar failure

Planar blocks per metre or of a given length, with tension crack (given or
critical), persistence and the choice of true or apparent dip. Same results
as the wedge, plus block height and the force diagram in section.

<img src="docs/images/planar-en.png" alt="The Planar tab: a 30 m slope at 60° sliding on a bedding plane at 35° with a tension crack 6 m behind the crest, groundwater at 60 % and a seismic coefficient of 0.1; the 2D section shows the water, seismic, driving and weight forces (FS 0.613)" width="860">

### Toppling failure

- **Block toppling** by the limit-equilibrium method of Goodman and Bray
  (1976), with its extensions for cohesion and tension in the joints and the
  base, non-linear strength (Barton-Bandis, power curve), water, loads, seismic
  and bolts; the blocks are generated by equal area or as Goodman and Bray do.
- **Block-flexure toppling** (see the
  [reliability notes](#where-it-is-reliable-and-where-not-yet)).
- The **toppling block details** window gives, block by block from the toe,
  the type, mode, forces to prevent toppling and sliding, transmitted force,
  height of the thrust and normal and shear force on the base, and says which
  block fails, in what mode and why when the result reaches the lower limit.

<img src="docs/images/toppling-en.png" alt="The Toppling tab: 3D toppling columns over the overall base and the 2D section with each block, the slope height, bench width, block spacing and base inclination (FS 0.772)" width="860">

<img src="docs/images/toppling-blocks-en.png" alt="The toppling block details window: one row per block from the toe with its height, area, weight, factor of safety, mode (sliding toe, toppling group) and the forces between blocks" width="860">

### Water

Dry, **water table by elevation**, a **phreatic surface** drawn in the 2D
section, **custom pressure** per joint property, **percent filled** (wedge and
planar), ponded water in front of the face and water in the tension crack,
with its unit weight and the pore-pressure coefficient where it applies. The
ponded water only pushes on the faces, or **also enters the joints** of the
wedge and the planar failure when they are pervious; the 2D section then draws
its free surface and the pressure on the plane. Water contours can be drawn over
the block faces.

### Loads and support

- **Loads**: pressure on the slope face or the upper face, **point loads**,
  **seismic** load (horizontal and vertical coefficients, by trend and plunge or
  as a vector) and the application point of the forces in toppling.
- **Rock support**: bolt patterns on the slope face or the upper face and spot
  bolts, placed by typing two distances or with a click in 3D (a double click on
  a bolt opens its data), **shotcrete** and
  **seven bolt types** (simple bolt force, mechanically anchored, grouted
  dowel, cable bolt, split set, swellex, user-defined), active or passive, with
  cosine, linear or binary orientation efficiency and optional shear, the capacity
  diagram along the bolt (in its property and, on request, drawn on
  every bolt of the block in view, in 3D and in section), and the
  **optimization of the pattern spacing** for the design factor of safety. The **bolts that act on each wedge and planar
  block** (mode, capacity, efficiency, force and force against the sliding)
  and their sums, and the traces, force and weight of the shotcrete, are in the
  result details, the report and the export.

<img src="docs/images/bolt-properties-en.png" alt="The Bolt properties dialog: bolt type, force application, orientation efficiency, tensile, plate and anchor capacities, and the tensile capacity diagram along a 15 m bolt" width="760">

### Sensitivity, probabilistic and bench design

- **Sensitivity**: a datum of the slope, the joints, the water, the loads
  (pressure on each face, point loads, seismic coefficients) or the support
  (bolt properties, shotcrete, length and spacings of each pattern) swept over
  a range, for the critical block or a chosen
  one; each curve marks its lowest point and the value at which the design
  factor of safety is reached.
- **Probabilistic analysis**: random variables for orientations (Fisher or by
  dip and dip direction), strength (each parameter, or the whole shear
  strength by its coefficient of variation), unit weight, water, pressures, point loads,
  seismic coefficients, toppling spacing and bolt capacities; Latin hypercube or Monte Carlo sampling with a
  fixed or random seed, in parallel processes; probability of failure (and of
  not reaching the design factor of safety), reliability index, the block of
  mean FS, and the samples as a table.
- **Persistence and bench design**: joint persistence and trace length, and
  the bench design by bench face angle, with the probability of failure of
  each cell and a warning where a cell has fewer than 30 blocks.

<img src="docs/images/histogram-en.png" alt="A probabilistic analysis of the bolted wedge with 2000 Latin-hypercube samples: the histogram of the factor of safety with its best-fit normal distribution, the design FS of 1.5 marked, and the statistics (mean 0.962, standard deviation 0.079, probability of FS below 1.5 = 1.0, reliability index)" width="860">

<img src="docs/images/sensitivity-en.png" alt="A sensitivity analysis of the quarry wedge: the factor of safety against the percent of range of the slope face dip, its dip direction and the slope height, each curve with its lowest point in the legend and the design FS line" width="860">

### Views, charts and report

**All Analyses** and one tab per failure, each with its 3D view (camera,
framing, opacity, edges, the block moved out of the slope, filters of modes
and data), the 2D section with dimensions and forces, the result details and
the table of every block with filters, chosen columns and export to CSV or
Excel (a chart goes to Excel with its table and drawn). The **stereonet** with kinematic limits; **histograms**, **scatter** and
**cumulative** plots with distribution fitting, where a double click shows the
nearest block; the **mode filter** with a
minimum volume or weight, and the **scaling** of a block to what is seen in the
field.

A **report** in the program's language (or another) and the project's units:
cover, summary, settings, slope, joints, water, loads, support, results
summary, data of each block, the table of blocks, figures and your
own pictures, with the colour and the font you choose; saved as PDF or
self-contained HTML, printed or copied. The 3D geometry goes to **DXF** or
**OBJ**, the whole result to an Excel workbook.

<img src="docs/images/report-en.png" alt="The Report Generator: a navigation index, the cover page of the report with the three failures in 3D, and the options of section visibility and design" width="860">

### And also

**Spanish / English** interface, light and dark themes, **undo and redo** with
a history to jump through, a command search that reaches every action, one
window per project, a project file `.ogrsb` in plain JSON that keeps the
results, and the 30 versions of the format still opening.

### From Python, from an AI agent, in batches

Every operation of the window is an operation of a **Python API without a
window** (88 operations, values in kN, kPa, m, kN/m³ and degrees):

```python
from ogr_suprablock.api.client import Api

api = Api()
p = api.project_new()["project_id"]                  # the default project
api.slope_geometry_set(p, face={"dip": 70.0, "height": 20.0})
api.seismic_load_set(p, horizontal=0.1)
for analysis in ("wedge", "planar", "toppling"):
    print(analysis, round(api.results_table(p, analysis=analysis)["min_fs"], 3))
api.project_save(p, path="slope.ogrsb")
print(api.help("bolt_patterns_set"))                 # every operation documents itself
```

The **MCP server** (the `[mcp]` extra) gives an AI agent one tool per
operation. If the program is open, the agent works on *its* windows: the user
sees every edit and undoes it with Ctrl+Z. It reads files from any folder and
writes only inside the working folder; its calls wait while the user computes,
and its cancel never stops the user's calculation.

```bash
ogr-suprablock-mcp --workdir path/to/projects
```

**File → Batch Compute…** (or the command line) computes saved projects
without changing them and writes their results to Excel or CSV:

```bash
ogr-suprablock-batch slope1.ogrsb projects/ --output results --format xlsx
```

---

## Validation

### Each calculation against an external reference

The tests check numbers against **published cases, closed-form solutions and
verification cases**, never against a snapshot of the program's own output: a
snapshot locks in whatever bug may be there. The behaviour reference is a
commercial rock-slope program (and the three older programs it replaced, one
for each failure) whose verification manuals, tutorials and theory are read
but not published or named (a rule of the project); their numbers are
transcribed into the tests with their source. Formulas are cited by their
original scientific source.

| What | Reference | Result |
|---|---|---|
| Wedges | Hoek and Bray (1981); Priest (1993); Kovari and Fritz (1976); Kumsar, Aydan and Ulusay (2000); the verification manual of wedges | as published |
| Planar blocks | Hoek (2007), Priest (1993), Miller (1988), Sharma et al. (18 slopes), Froldi (84 factors), Lakhwar slope and the rest of the verification manual of planar sliding | as published |
| Block toppling | Goodman and Bray (1976), examples 1 and 2; Alejano and Alonso; the problems of the verification manual of toppling (Barton-Bandis, cohesion, steep and sliding slopes) | as published |
| Block-flexure toppling | 22 verification problems of the reference program; the equations of Aydan et al. (1989); finite-element results | 21 problems to 1e-7, one to 3 %; finite elements within 4.1 % on average |
| Water | the verification manuals (Sau Mau Ping, Mount Mayuyama, Priest, Froldi, Lakhwar) and a water tutorial to 15 digits | as published |
| Loads, seismic and support | the verification manuals of wedges, planar sliding and slopes; batch outputs of the reference with 15 digits | 1e-9 relative |
| Sensitivity | Miller (1988): FS against the height (1.519, 1.395, 1.253, 1.158) | ±0.001 |
| Probabilistic | two tutorials, Monte Carlo and Latin hypercube | PF 0.345 / 0.237 / 0.242 against 0.344 / 0.236 / 0.244 |
| Bench design | three tutorials, read from their charts | within the reading; in a fourth one, the planar bench width comes out up to 1.6 m short ([below](#use-with-care)) |
| Report and batch | the report of the default project (0.989, 1.213, 0.850); every column of the batch results of a tutorial | equal |
| API, window, MCP and batch | the same project computed by the four routes | identical |
| Project format | one sample file of each of the 30 format versions | all open |

### Three reviews against the reference program

Besides the tests, the program has been reviewed three times against the
reference program installed on the development PC, running both on the same
models: **Review 01** (2026-12-14), **Review 02** (2026-12-19 and 20) and
**Review 03** (2026-12-25). No code was changed during a review: each one
measures a version and ends in written specifications. The corrections of
Reviews 01 and 02 are in version 0.1.1. Review 03 measured the calculation of
0.1.1 itself. One defect it found, in toppling with a given bench width, was
corrected before the release; the rest is **not corrected yet** and is listed in
the [next section](#where-it-is-reliable-and-where-not-yet).

| Review 03 (version 0.1.1) | Compared | Result |
|---|---|---|
| Example models computed and exported | 329 | none failed |
| Factors of safety published in the verification manuals of the older planar and wedge programs | 164 | all within 0.06 % |
| Result columns of the deterministic models, field by field with the reference | 10 694 fields | 9 946 agree within 0.1 %; the cause of each difference is noted (many are fields the reference leaves at 0 and sign conventions) |
| Factor of safety with bolts, patterns, shotcrete and pressure, against an independent calculation | 2 129 cases | no difference |
| Published examples typed by hand in the window | 94 | the same result as from Python |

| Review 02 (`main` 3f96ab2) | Compared | OGR SupraBlock agrees |
|---|---|---|
| Factors of safety published in the verification manuals of the older planar and wedge programs | 164 | **164** (the reference program itself: 122) |
| Factors of safety published in the tutorials | 65 | 57; the other 8 explained (rounded values, another step's value, results from outside limit equilibrium) |
| Every result column of 315 example models, field by field with the reference | 10 278 fields | 9 523; the rest are differences of convention, of the reference's own defects or of findings corrected since |
| Examples typed by hand in both programs, with captures and exported tables | 65 | all explained, block by block in toppling |
| Probabilistic (500 Monte Carlo samples) | PF of three failures | 0.345 / 0.237 / 0.242 against 0.344 / 0.236 / 0.244 |

Where the two programs disagree, the review found the reference to be wrong
in several cases: it does not apply Eurocode 7 to simple bolts, point loads
or toppling (OGR SupraBlock gives the published values); it applies bolts that
do not cross the block; it leaves the toe block of a toppling slope out of
equilibrium with water; it forms no block when the tension crack starts at
the crest; and it crashed twice during the review. OGR SupraBlock did not
fail in any case.

---

## Where it is reliable, and where not yet

This section describes **version 0.1.1**, with what Review 03 found in it. One
defect, in toppling with a given bench width, was corrected before the release;
the rest will be corrected in later versions. It also has what the checks of 28
December 2026 found; the code of this repository still has those defects, except
the one of macOS, which is already corrected. The
[page of known limitations](https://opengeorock.org/docs/suprablock/verification/known-limitations.html)
gives more detail on each one.

> **On macOS, version 0.1.1 closes by itself** a few seconds after it opens with a new
> project, and on most current Linux systems it does not draw the 3D view: see
> [macOS and Linux](#macos-and-linux).

### Reliable

- **Wedges of two joints and planar blocks**, dry or with water, loads, seismic
  and a tension crack: they give the published factors of safety (164 of 164 in
  the verification manuals), with the forces and the geometry of each block.
- **Block toppling**, with the bench width given or by default, and with the water
  given by a water surface.
- **The factor of safety with bolts, patterns, shotcrete and pressure**: 2,129
  cases compared with an independent calculation, without a difference. The exception
  is active bolts on a joint oblique to the slope ([where it fails](#where-it-fails)),
  which that calculation missed because it started from the same assumption. Read
  also what [to use with care](#use-with-care): the factor is right, but some of
  what the program says around it can mislead.
- **Eurocode 7** partial factors, applied to every force the standard names.
- **Probabilistic and sensitivity analyses**: the probabilities of failure agree
  with the published ones within the sampling error. With persistence, about 15,000
  blocks agree with an independent calculation; the exceptions are in
  [where it fails](#where-it-fails).
- **Block-flexure toppling** reproduces the verification problems of the
  reference program and stays within 4.1 % of finite elements on average.

### Where it fails

These are known defects and limits of version 0.1.1. All of them can lead to a
design **on the unsafe side**.

Version 0.1.1 also fails in the **wedges with a basal joint**: it gives only the
largest wedge of each pair of joints and sometimes misses it, so do not accept one as
stable with that version. The code of this repository already gives every wedge,
and the next version will have it
([notes](docs/changelog/CHANGELOG_v0.1.2.md)).

| Situation | What happens | What to do |
|---|---|---|
| **Wedge with a tension crack and a given slope length** | The length is measured before the crack cuts the wedge. A wedge that would fit once cut can come out smaller and, with cohesion, with too high a factor of safety: 6.51 where 4.14 is right in one sample of a published example. It happens in 41 of 1,368 random geometries (median 7.6 %, at most almost double); none of them went from below 1 to above it. Version 0.1.0 does the same | Compute also with «Use default length» ticked, which does not limit the wedges. If the crest length of that wedge fits in your slope, its factor of safety is the right one |
| **Active bolts with orientation efficiency on a joint oblique to the slope** (a new bolt is active and has it) | The efficiency is measured with the direction in which the block would slide without the bolts, and comes out too high. With a joint 7° away from the slope, 1.672 where 1.620 is right; with 18°, 1.593 where 1.381 is right. Also in wedges that slide on one plane without the bolts and along the line of intersection with them: 2.749 where 2.102 is right. Version 0.1.0 does the same | Compute also with the bolts as passive, which are not affected, and do not rely on a small margin |
| **Persistence in the planar failure, with small spacing, trace length and an oblique joint** (true dip) | The block is reduced too much and the probability of failure comes out too low: 0.49 where 0.83 is right, with a joint 20° away from the slope and no bolts. Even 1° has some effect. Version 0.1.0 does the same | Do not combine «Trace length» with small spacing in the planar failure |
| **Probability of failure of wedges held by a pattern, with persistence** | Every wedge is centred under a column of bolts, although on site it may fall between two. In one example the program gives 0.04; the mean over 16 positions of the pattern is 0.55, and between two columns it is 0.83. There is no warning | Repeat with «Horizontal offset» at half the spacing and keep the higher probability |
| **The report of a pattern with «Use intelligent support optimization»** | It prints the spacing that was typed next to the factor of safety of the spacing found: «2.00 m» with 1.816, when a pattern of 2 × 2 m gives 0.854. The code of this repository already prints the spacing found, and the next version will have it ([notes](docs/changelog/CHANGELOG_v0.1.2.md)) | Take the spacing from the status bar or the dialog of the pattern, type it, turn the optimization off and compute again before making the report |
| **Changing the spacing of a pattern with «Use intelligent support optimization», in a probabilistic analysis or with several patterns** | The calculation uses the spacing typed, but after changing it the results of the old one are still shown as up to date, and «Compute» does not redo them: 1.484 where 0.816 is right, from 0.5 to 5 m. The code of this repository already computes again, and the next version will have it ([notes](docs/changelog/CHANGELOG_v0.1.2.md)) | Turn the optimization of the pattern off, type its spacing and compute. In a probabilistic analysis the box is greyed out: do it in a deterministic one and go back |
| **Typing a number with a decimal comma** | The comma does not go in, a note says so, and the next figure does: «12,5» becomes 125 | Type the point: 12.5 |
| **«Required Support Pressure»** | The program says that this pressure brings the block to the design factor of safety. It is not the pressure to put on the face: asking for 1.5, it gives 1.43 as an active load and 1.24 as a passive one | Put the pressure in the model and compute the factor of safety |
| **Pure flexural toppling** (continuous columns, without joints at their base) | There is no such model. With block-flexure, a published slope gives 1.068 where 0.76 is published | Do not use the program for this failure |

### macOS and Linux

The packages of 0.1.1 were installed and opened on virtual machines with two versions of
macOS and nine Linux systems. None of these faults affects the calculation.

| System | What happens | What to do |
|---|---|---|
| **macOS** | The program closes by itself between 5 and 18 seconds after it starts with a new project: 8 of 8 times on macOS 26 and, from its source code, 8 of 8 on macOS 15. A project with a single analysis stays open. It is already corrected in the code of this repository, and the next version will have it ([notes](docs/changelog/CHANGELOG_v0.1.2.md)) | Use it on Windows. On a Mac, open a project with a single analysis by double click, with the program closed, or compute with the Python API |
| **Ubuntu 24.04 and 26.04, Debian 13, Fedora 45, openSUSE Tumbleweed** | The program computes but does not draw the 3D view, and blames the graphics driver. The cause is an old copy of `libstdc++` in the package. On Ubuntu 22.04 and Debian 12 the view is drawn | `sudo mv /opt/ogr-suprablock/_internal/libstdc++.so.6{,.bak}` and open it again. NVIDIA's own drivers have not been tried |
| **Ubuntu 20.04, RHEL 9 and equivalents** | The package installs and the program does not start: it needs glibc 2.35 or later | Check it with `ldd --version` before installing |
| **openSUSE** | `zypper` stops because the package is not signed | Accept it when it asks |

The window may also show a generic icon on a Linux desktop.

### Report, printing and window

None of these faults changes the calculation.

- **Printing the report with «Print…»**: the footer covers the page number and, in 10 of 19
  prints at 600 dpi, some figure came out with its characters on top of each other:
  «18.66» reads as «1866». It was seen with the PDF printer of Windows; no paper printer
  has been tried. **Use «Export PDF…» and print that file**, which comes out right.
- **Report**: the table of contents may give the page before (76 of 186 reports), and
  a row, or a heading and its table, may be split between two pages. The larger the window,
  the smaller the lettering of the figures (3.6 points at 1920 × 1080): make it smaller
  before opening the report. Every bolt is listed: 950 bolts take 62 pages and 30 s, and
  3,700, 210 pages and almost 2 minutes. Each option that is changed takes 5 to 9 s.
- **Printing a view** with the dark theme gives a black background: switch to the light
  one. In black and white, stable and toppling blocks can hardly be told apart, and the
  printed stereonet does not carry its table of planes.
- **Units**: in imperial projects the named filters compare in m³, m and kN, the spacing
  found for a pattern is given in metres, and some error messages quote the value in metres
  or kN. The range of the water contours fixed by hand does not change with the units.
- **Messages**: when toppling keeps an optimized pattern below the design factor of
  safety, the notice can name another joint; look for it in the results table. With persistence, the
  result of toppling lists variables that it does not use.
- **Screen**: at 1366 × 768 some dialogs leave their buttons half under the task bar
  («Slope Geometry» also at 1600 × 900 and at 1920 × 1080 with a scale of 125 %), and in a
  probabilistic model the results table usually opens with no complete row: drag its upper
  edge. In the 2D section, bolts and external forces share their colour.

### Use with care

| Situation | What happens | What to do |
|---|---|---|
| **Toppling held by bolts** | A high factor of safety may hide a small margin, because the bolt force is taken as constant. In a published example with 1.85, 5 % less bolt force gives 1.31; an earthquake of 0.02 g, 0.50; and the same pattern moved along the face, 0.94 | Repeat the calculation with less bolt force, with the pattern moved and with some seismic load |
| **Active or passive, and the orientation efficiency** | The defaults (active, cosine) ask for 2 to 4 times more bolts than a passive calculation without efficiency, which is what the slope literature uses for untensioned bolts | Choose both on purpose in each bolt property |
| **Persistence in the planar failure, with large spacing** | With «Use default length» the slope is 25 m long and the persistence is compared with the largest dimension of the plane, although the note of the window says otherwise. If it never reaches 25 m, no block is formed and the probability is 0 | Do not read that 0 as a stable slope: give the slope length, or choose «Trace length» |
| **Bolts that add nothing** | A very steep pattern (80° in a test wedge) counts 55 bolts with 0 kN, and in toppling some rows may not act. There is no warning for patterns. A spot bolt placed with a click on the background can end up 100 m behind the crest | Check the force of each bolt in the details of the block, and the coordinates of the spot bolts |
| **Patterns whose spacing does not divide the slope length** | Whole bolts are counted: a slope 25 m long with bolts every 6 m takes five, 20 % more force per metre | Give a slope length that is a multiple of the spacing |
| **Patterns of more than 600 bolts** | The window stops while it shows the result: about 2 s with 600 bolts, 9 s with 1,100 and 20 to 30 s with 1,600. The calculation itself takes less than a second and is not affected | Wait, or compute with the API |
| **Shotcrete** | Only its direct shear is checked, not its bond nor its bending | Check them apart |
| **BS 8006** | It is a standard for reinforced soil, not for rock bolts. The factors of the reinforcement material (fm) and of the consequences of failure (fn) are taken as 1, and the program does not say so | Include fm and fn in the bolt capacity, or use Eurocode 7 |
| **Sizing the support** | The program checks the support you give it. It does not look for the force, the length or the angle needed for a factor of safety; it only optimizes the spacing of one pattern | Try values, or use the sensitivity analysis |
| **Minimum bench width in the planar failure** | Between 40° and 75° it comes out 0.3 to 1.6 m less than published, on the unsafe side: 7.15 m where 7.9 m is published, at 50° | Add that margin |
| **«Percent filled» in toppling** | The toppling is computed dry, and the result says so: 0.80 where 0.715 is published | Give the water with a water surface |
| **Bolt patterns in toppling** | Each row acts on the first block its bolts enter, and each bolt counts once. The reference counts twice the column that falls exactly on each end of the slope (tutorial 9: it publishes 1.333, OGR SupraBlock gives 1.290, on the safe side). With the 2 × 2 m pattern of tutorial 4, OGR SupraBlock gives 1.570 where the reference publishes 2.093: the toe fails in a narrow window of F that the reference seems to step over; still to be confirmed by hand | Check the force and the rows of each block in the toppling details |
| **Bolts in toppling other than a simple force** | They give the least force of their diagram where they enter the rock (tension, pullout, plate or anchor). The reference applies the tensile capacity alone and gives a higher FS: 0.892 where OGR SupraBlock gives 0.480 with a cable bolt that pulls out at 501 kN | To compare, tick “Bolts with their tensile capacity alone” in the toppling settings; not for design |
| **Bolts that end inside the toppling blocks** | They do not act, or act as a couple with “Internal bolts act as a force couple”. The reference always takes them as anchored in the rock, against its own help: 0.683 where OGR SupraBlock gives 0.671 without the box (on the safe side) and 0.821 with it. With the box, the FS may jump as the force of the bolt grows and exceed that of the same bolt anchored in the rock. The result warns in both cases | Make the bolt long enough to reach the rock; do not rest a design on the box alone |
| **Water in toppling** | The water forces of each block are those of Wyllie and Mah (2004) and are given in the block table. The reference takes a higher pressure under an inclined water table and the forces of the two sides with their sign changed, so its forces per block differ (up to 14 % in the normal force) even where the FS nearly agrees (0.06 %) | Compare the forces of each block, not only the FS |
| **A spot bolt that crosses no block** | It is not applied, and the result warns of it with its number. The reference applies every spot bolt of the model to every wedge and planar block, crossed or not, and gives a higher FS: 1.627 where OGR SupraBlock gives 1.402 with one of three bolts beside the wedge | If the warning comes up, check the place and the length of the bolt |
| **Wedges of almost no volume** | They are computed like any other, even with a few cubic centimetres, and may give the least FS or one of hundreds (up to 896 in tutorial 2). The statistics of the wedge and the planar failure count the FS above 100 as 100, as the reference does, and say so; the table gives their value | Leave them out with the minimum volume or weight |
| **Block-flexure toppling** (spec 018) | It uses the resisting moment of the reference, calibrated, documented as such, and a base perpendicular to the layers: two published slopes with another base give 4.11 and 5.07 where 2.60 and 1.38 are published. The specification stays open until the full paper of Aydan et al. (1989) is checked | Treat it as calibrated, not as independent |

Not read: the projects of versions 5, 6 and 9 of the stereonet program. From version 9,
export the results file; open an older project with version 8 and save it.

**And in general:**

- **Memory**: each project closed keeps 190 to 340 MB until the program ends.
  After working with many projects, close the program and open it again.
- **From Python**: in a probabilistic analysis the spacing of a pattern is not
  optimized, and the API does not say so. Called from a worker of
  `multiprocessing.Pool`, a probabilistic analysis of 200 samples or more ends as
  failed, without a result; set `OGR_SUPRABLOCK_WORKERS=1`.
- **Version 0.1.0** gives factors of safety on the unsafe side that 0.1.1
  corrects ([notes](docs/changelog/CHANGELOG_v0.1.1.md)): install 0.1.1 over it.
- **Out of scope** in the 0.x series: circular and general slope failure (that
  is OGR Slip2D), stress-strain analysis of the rock mass (OGR FEM2D) and
  rockfall.
- The 27 timing tests measure wall time against limits set on the development
  PC; with the machine heavily loaded, the tightest ones can fail. They run at
  the end of the suite, on their own.

As the licence says, **there is no warranty**: check the results against an
independent calculation before basing a design on them. A project is signed
by a person, not by a program.

---

## Download

Ready-to-run programs for Windows, macOS and Linux, without installing Python, on the
**[releases page](https://github.com/samuelsl27/OGR-SupraBlock/releases/latest)**:

| System | File | How to start it |
|---|---|---|
| Windows 10/11 (x64) | `OGR-SupraBlock-<version>-windows-x64-setup.exe` | Run it: the wizard asks *Install for me only* (no administrator rights) or *for all users* |
| Windows 10/11 (x64) | `OGR-SupraBlock-<version>-windows-x64.msi` | The same installer for deployments: `msiexec /i … /qn` installs for all users (`MSIINSTALLPERUSER=1`, for the current user) |
| Windows 10/11 (x64) | `OGR-SupraBlock-<version>-windows-x64.zip` | Portable: unzip it and open `OGR SupraBlock.exe` |
| macOS 14.4+ (Apple Silicon) | `OGR-SupraBlock-<version>-macos-arm64.pkg` | The macOS Installer; the app goes to Applications |
| Debian, Ubuntu (x86_64) | `ogr-suprablock_<version>_amd64.deb` | `sudo apt install ./ogr-suprablock_<version>_amd64.deb` |
| Fedora, RHEL, openSUSE (x86_64) | `ogr-suprablock-<version>-1.x86_64.rpm` | `sudo dnf install ./ogr-suprablock-<version>-1.x86_64.rpm` |

**Before installing on macOS or Linux**, read [what fails there](#macos-and-linux): on
macOS the program closes by itself, and on most current Linux systems the 3D view needs
one more command. The Linux packages need glibc 2.35 or later.

Once installed (on Windows with the `.exe` or the `.msi`, not both), OGR
SupraBlock is in the menu of the system with its icon and `.ogrsb` projects open
with a double click. The `.exe` wizard is in Spanish when Windows is in Spanish,
and the `.msi` one when the regional format is; otherwise they are in English.

A newer version installs over the old one. To uninstall: on Windows, *Settings →
Apps*; on Linux, `sudo apt remove ogr-suprablock` or
`sudo dnf remove ogr-suprablock`; on macOS,
`sudo "/Applications/OGR SupraBlock.app/Contents/Resources/uninstall.sh"`.
Your projects and settings stay.

The programs are not signed: the first time, Windows SmartScreen asks for
confirmation (*More info → Run anyway*) and macOS may refuse to open the package
(*System Settings → Privacy & Security → Open Anyway*). The `README.txt` of each
one explains it. The Python API, the MCP server and the batch calculation are
installed from the source code (below).

To build them: `python -m pip install -e ".[build]"` and then
`python packaging/build.py` (it freezes the program with PyInstaller, runs its
self-test, `--self-test`, and builds the files of the system it runs on in
`build/release/`; on Windows, with [Inno Setup 6](https://jrsoftware.org/isinfo.php) and
[WiX Toolset 7.0.1](https://wixtoolset.org):
`dotnet tool install --global wix --version 7.0.1`);
`python packaging/check_installers.py` (on Windows, with `--scope user`)
installs them, checks them and uninstalls them.

---

## From the source code

Python **3.11 or newer** and **git**. The shared core `ogr-coreblock` is
installed from its GitHub repository at the tag that `pyproject.toml` pins
(today `v0.1.34`), so the install needs access to that repository.

```bash
git clone https://github.com/samuelsl27/OGR-SupraBlock.git
cd OGR-SupraBlock
python -m venv .venv
.venv/bin/python -m pip install -e ".[mcp]"        # Windows: .venv\Scripts\python
.venv/bin/python -m ogr_suprablock                 # the window (optionally: project.ogrsb …)
.venv/bin/ogr-suprablock-mcp --workdir projects    # the MCP server
```

What it brings: **OGR CoreBlock** (`ogr-coreblock`, the core shared with the
underground program: block geometry, kinematics, joint strength, factor of
safety, bolts, stereonet, statistics, the 3D block widget), **OGR GUI**
(`ogr-gui`, the suite's common look), PySide6, VTK (pyvista), NumPy, SciPy and
matplotlib. It does not depend on `ogr-core`.

---

## Tests

```bash
QT_QPA_PLATFORM=offscreen python tests/_runner.py
```

In PowerShell: `$env:QT_QPA_PLATFORM='offscreen'; .venv\Scripts\python tests\_runner.py`.

- The project uses **its own runner** (OGR CoreBlock's
  `ogr_coreblock.testing.runner`, set up by `tests/_runner.py`): **pytest is not
  needed**. Test files are `tests/test_<area>.py` with argument-less `test_*`
  functions.
- `QT_QPA_PLATFORM=offscreen` is needed because the interface tests build real
  Qt windows, 3D views included, that never reach a screen.
- It runs in parallel by default (half the logical processors), in series
  every 100 commits (`--serial`, `--parallel`, `-j N`); the timing tests
  (`TIMED`) run at the end, on their own.
- Each run starts with `tree:` and `shared:` and **refuses** (exit code 2) if
  the installed core is not the version `pyproject.toml` pins.
  `--dev-core` with `PYTHONPATH` pointing at an OGR-CoreBlock tree tests an
  unreleased change of the core; it says `DEV CORE` and is never evidence for
  a version.
- Preferences go to a folder of the run (`OGR_SETTINGS_DIR`), and every test
  puts back what it changes: language, theme, settings, seeds, caches.
- The tests that read the reference program's own example files are skipped,
  saying why, where those private files are not present; the numbers
  transcribed into the tests run everywhere.

Besides the numbers, the suite enforces the project's rules: every visible
text goes through `tr()` with its Spanish entry (and no key is left over),
every action is reachable from a menu and from the command search, every
Python file carries its SPDX licence header, and no versioned file names the
reference program or its company.

At this commit: **1897 tests passed, 0 failed**, 1 skipped on purpose (it only
runs when the installed core is not the pinned one), in 223 files; about
51,000 lines of program and 47,000 of tests; the full suite takes about 10
minutes with 8 processes on the development PC.

---

## Layout

| Path | Contents |
|---|---|
| `ogr_suprablock/core/slope/` | Slope geometry, tension crack, bench (spec 002) |
| `ogr_suprablock/core/joints/` | Joint sets, properties, combinations, import (spec 003) |
| `ogr_suprablock/core/wedge/` | Wedge failure (spec 004) |
| `ogr_suprablock/core/planar/` | Planar failure (spec 005) |
| `ogr_suprablock/core/toppling/` | Block and block-flexure toppling (specs 006, 018) |
| `ogr_suprablock/core/water/`, `loads/`, `support/` | Water, loads and support (specs 007–009) |
| `ogr_suprablock/core/views/`, `charts/`, `modes/`, `scale/` | Views, charts, mode filter and scaling (specs 010, 014, 015) |
| `ogr_suprablock/core/sensitivity/` | Sensitivity analysis (spec 011) |
| `ogr_suprablock/core/probabilistic/` | Probabilistic analysis (spec 012) |
| `ogr_suprablock/core/bench/` | Persistence and bench design (spec 013) |
| `ogr_suprablock/core/report/`, `summary/` | Report and project summary (spec 016) |
| `ogr_suprablock/core/project/` | Project model, `.ogrsb` file, undo, the host of the analyses (spec 001) |
| `ogr_suprablock/api/` | Named operations without a window, batch and exports (specs 016, 017) |
| `ogr_suprablock/mcp_server/` | MCP server (OGR CoreBlock's): one tool per operation (specs 017, 019) |
| `ogr_suprablock/gui/` | PySide6 window, dialogs and views; `actions.py` is the table of every action and menu; the icon and the self-test (specs 020, 021) |
| `ogr_suprablock/i18n/` | Spanish dictionaries and the translator, without Qt |
| `tests/` | One file per area, helpers, a sample of each project format version |
| `spec/` | Constitution and the specifications, done ones in `spec/completed/` |
| `docs/images/` | The captures of this README |
| `docs/changelog/` | The notes of each release |
| `packaging/` | The executable and the installers of Windows, macOS and Linux: `build.py`, `check_installers.py`, `windows/`, `macos/`, `linux/` (spec 021) |
| `.github/workflows/release.yml` | The release, on a tag `vX.Y.Z` (spec 021) |

Layers go one way: `core → api → {gui, mcp_server}`; the core imports neither
Qt nor VTK. What is the same in a slope and in a tunnel is not written here:
it belongs to OGR CoreBlock.

---

## How it is built

Spec-driven development
([hello-sdd](https://github.com/mouredev/hello-sdd)), like the rest of the
suite: every feature is a written specification with requirements in EARS
form, a plan, small tasks with tests first, and a validation report that maps
each requirement to its test. Each phase waits for the owner's approval.

| Spec | What | Done |
|---|---|---|
| 001 | Window, `.ogrsb` project and skeleton | 2026-12-08 |
| 002 | Slope geometry | 2026-12-08 |
| 003 | Joint sets | 2026-12-08 |
| 004 | Wedge failure | 2026-12-08 |
| 005 | Planar failure | 2026-12-08 |
| 006 | Block toppling | 2026-12-10 |
| 007 | Water | 2026-12-11 |
| 008 | Loads | 2026-12-11 |
| 009 | Slope support | 2026-12-11 |
| 010 | Views and results | 2026-12-11 |
| 011 | Sensitivity analysis | 2026-12-11 |
| 012 | Probabilistic analysis | 2026-12-11 |
| 013 | Persistence and bench design | 2026-12-12 |
| 014 | Charts | 2026-12-12 |
| 015 | Mode filter and scaling | 2026-12-12 |
| 016 | Report and export | 2026-12-13 |
| 017 | API, MCP and batch | 2026-12-13 |
| 018 | Block-flexure toppling | open (implemented and validated; see above) |
| 019 | The automation common with OGR CoreBlock | 2026-12-14 |
| 020 | The program's icon | 2026-12-20 |
| 021 | First release (v0.1.0) with the Windows executable and installers | 2026-12-20 |

Since then, the findings of Reviews 01 and 02 changed the specifications they
touched (each change is written in its specification and in
[`spec/constitution/roadmap.md`](spec/constitution/roadmap.md)). The
specifications are in Spanish, in [`spec/completed/`](spec/completed/).

---

## The suite

OGR SupraBlock belongs to the **Block** family of OpenGeoRock:

| Program | Scope |
|---|---|
| OGR CoreBlock | Shared core of the rock-block programs |
| **OGR SupraBlock** | Rock slopes: planar, wedge and toppling failure |
| OGR InfraBlock | Wedges around underground excavations |

The rest of the suite: OGR Slip2D (2D slope stability, finite-element seepage
and probabilistic analysis), OGR Data (material properties), OGR FEM2D (2D
elastoplastic finite elements), and OGR Slip3D and OGR FEM3D, planned.

---

## Contributing

Read [`AGENTS.md`](AGENTS.md) (in Spanish) before changing anything: stack,
commands, the ten rules, the workflow and what not to do; and the
constitution in [`spec/constitution/`](spec/constitution/). The first rule
matters most: **numerical work is validated against something external**,
never against a snapshot of the current output. The most valuable
contribution is a validation case: a rock slope whose factor of safety you
know from a publication, another program or a hand calculation.

AI-assisted code is accepted by the same standard as everything else: if you
cannot explain why a line is there, do not submit it.

---

## Licence

**GNU Affero General Public License v3.0 or later** (AGPL-3.0-or-later). The
full text is in [`LICENSE`](LICENSE).

In practice:

- You may use OGR SupraBlock freely, **including for professional engineering
  work**, and bill that work without paying or publishing anything.
- If you **modify** it and let others use your version **remotely over a
  network** (a web service or SaaS), you must offer them the source of your
  version.
- **There is no warranty of any kind.** Results must be checked against
  independent calculations before anything is based on them.

Every Python file carries its SPDX identifier, and a test fails if any is
missing.

---

## Team

**Samuel Sáez López**: author, copyright holder and maintainer. Mining
engineer and PhD candidate at the **Universidad Politécnica de Cartagena
(UPCT)**, in the *Technology and Modelling in Civil, Mining and Environmental
Engineering* programme.

**Prof. Emilio Trigueros Tornero**: academic supervisor of the doctoral
research at UPCT and collaborator in the scientific direction of the project.

Professional collaborator: **IMGA S.L.P.**, Ingeniería Minera, Geológica y
Ambiental.

---

## Citing

```bibtex
@software{ogr_suprablock,
  author  = {Sáez López, Samuel},
  title   = {{OGR SupraBlock}: open-source rock slope stability against
             planar, wedge and toppling failure ({OpenGeoRock} suite)},
  year    = {2026},
  url     = {https://github.com/samuelsl27/OGR-SupraBlock},
  note    = {AGPL-3.0-or-later}
}
```

---

<div align="center">

**[opengeorock.org](https://opengeorock.org)**

© 2026 Samuel Sáez López · AGPL-3.0-or-later

</div>
