<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
# OGR SupraBlock v0.1.0

The first release of OGR SupraBlock, the rock slope program of the
[OpenGeoRock suite](https://opengeorock.org): planar, wedge and toppling
failure computed together on one model of the slope and its joint sets, with
water, loads, seismic, rock support, and sensitivity, probabilistic,
persistence and bench-design analyses. It now installs on Windows like any
other program, without Python.

[Español más abajo](#español)

## Download

Ready-to-run programs for Windows 10/11 (x64). You don't need to install
Python.

| File | How to start it |
|---|---|
| `OGR-SupraBlock-0.1.0-windows-x64-setup.exe` | **Recommended.** Run it and follow the wizard |
| `OGR-SupraBlock-0.1.0-windows-x64.msi` | The same installer, for administrators who deploy it on many PCs |
| `OGR-SupraBlock-0.1.0-windows-x64.zip` | Portable: unzip it and open `OGR SupraBlock.exe` |

**Use the `.exe` or the `.msi`, not both.** If you install both, Windows
lists OGR SupraBlock twice.

**The programs are not signed**, so the first time you open one Windows
SmartScreen may say "Windows protected your PC". Choose *More info*, then
*Run anyway*.

The **MCP server for AI agents**, the **batch calculation** from the command
line and the **Python API** are not in the programs. Install them with pip
from the source code, as the
[README](https://github.com/samuelsl27/OGR-SupraBlock#from-the-source-code) explains.
macOS and Linux: from the source code, for now.

## What's in it

- **The program** (specs 001 to 019): the slope, its joint sets and their
  combinations; wedge, planar and toppling failure (by blocks, and by flexure,
  spec 018, still open: calibrated, see the README); water, loads and seismic;
  bolt patterns and spot bolts of seven types and shotcrete; sensitivity and probabilistic analyses,
  persistence and bench design; 3D views, sections, stereonet, charts and a
  report in PDF, HTML or print; DXF and OBJ export; one window per project.
- **Validated case by case** against published cases, closed forms and the
  verification cases of the program of reference, and in two independent
  reviews against it (the second one, of 315 examples, on 2026-12-19/20). The
  README says, case by case, [where it is reliable and where it is not yet](https://github.com/samuelsl27/OGR-SupraBlock#where-it-is-reliable-and-where-not-yet):
  read it before you rely on a result.
- **Windows installers** (spec 021):
  - **Who it is for:** the wizard asks whether to install OGR SupraBlock for
    *all users* or *only for me*. Only the first one needs administrator
    rights.
  - **Language:** the wizard is in Spanish when Windows is in Spanish, and in
    English otherwise.
  - **Where it appears:** OGR SupraBlock is in the Start menu and in
    *Settings → Apps*. A desktop shortcut is created only if you tick it.
  - **Projects:** `.ogrsb` files open in OGR SupraBlock with a double click
    (in the program already open, if there is one).
  - **Updates:** a newer version replaces the installed one. An older version
    refuses to install over a newer one.
  - **Uninstalling:** from *Settings → Apps*. It removes the program and keeps
    your projects and settings.
  - **For administrators:**
    - `msiexec /i OGR-SupraBlock-0.1.0-windows-x64.msi /qn` installs for all users;
    - add `MSIINSTALLPERUSER=1` to install for the current user only;
    - the setup program takes `/VERYSILENT` with `/ALLUSERS` or `/CURRENTUSER`.
- **Its own icon** (spec 020) in the windows, the taskbar, the installers and
  the `.ogrsb` files.
- **Without 3D graphics** (a virtual machine, a remote desktop, a Windows
  without the graphics driver): the program opens and works, and the 3D view
  says it cannot draw because the computer gives no OpenGL 3.2.
- **A self-test of the program**: `"OGR SupraBlock.exe" --self-test report.json`
  checks, without opening a window, the classic wedge of Hoek and Bray (1981),
  a probabilistic analysis in parallel processes, saving and opening a project,
  the icons, the window with its 3D view and the PDF report. Every release is
  checked this way before it is published.
- **1549 tests** pass on the development PC (the suite reads private
  verification cases, so it does not run in the release workflow).

No warranty, as the licence says: check the results with an independent
calculation before you base a design on them.

---

## Español

La primera versión de OGR SupraBlock, el programa de taludes rocosos de la
[suite OpenGeoRock](https://opengeorock.org): rotura plana, en cuña y por
vuelco calculadas a la vez sobre un único modelo del talud y de sus familias
de juntas, con agua, cargas, sismo, sostenimiento y análisis de sensibilidad,
probabilístico, de persistencia y de diseño de banco. Ahora se instala en
Windows como cualquier programa, sin Python.

### Descarga

Programas listos para usar en Windows 10/11 (x64), sin instalar Python.

| Archivo | Cómo se abre |
|---|---|
| `OGR-SupraBlock-0.1.0-windows-x64-setup.exe` | **Recomendado.** Ejecútalo y sigue el asistente |
| `OGR-SupraBlock-0.1.0-windows-x64.msi` | El mismo instalador, para administradores que lo despliegan en muchos equipos |
| `OGR-SupraBlock-0.1.0-windows-x64.zip` | Portátil: descomprímelo y abre `OGR SupraBlock.exe` |

**Usa el `.exe` o el `.msi`, no los dos.** Si instalas ambos, Windows muestra
OGR SupraBlock dos veces.

**No están firmados**: la primera vez Windows SmartScreen puede decir
«Windows protegió su PC». Elige *Más información* y después *Ejecutar de
todas formas*.

El **servidor MCP** para agentes de IA, el **cálculo por lotes** desde la
línea de órdenes y la **API de Python** no van en los programas: se instalan
con pip desde el código fuente, como explica el
[README](https://github.com/samuelsl27/OGR-SupraBlock/blob/main/README.es.md#desde-el-código-fuente).
macOS y Linux, desde el código fuente por ahora.

### Qué trae

- **El programa** (specs 001 a 019): el talud, sus familias de juntas y sus
  combinaciones; rotura en cuña, plana y por vuelco (de bloques, y por
  flexión, spec 018, todavía abierta: calibrada, ver el README); agua, cargas
  y sismo; mallas de bulones y bulones sueltos de siete tipos y gunita; análisis de sensibilidad y
  probabilístico, persistencia y diseño de banco; vistas 3D, secciones,
  estereográfica, gráficas e informe en PDF, HTML o impreso; exportación a DXF
  y OBJ; una ventana por proyecto.
- **Validado caso por caso** contra casos publicados, soluciones cerradas y
  los casos de verificación del programa de referencia, y en dos revisiones
  independientes contra él (la segunda, de 315 ejemplos, el 2026-12-19/20). El
  README dice, caso por caso, [dónde es fiable y dónde todavía no](https://github.com/samuelsl27/OGR-SupraBlock/blob/main/README.es.md#dónde-es-fiable-y-dónde-todavía-no):
  léelo antes de fiarte de un resultado.
- **Instaladores de Windows** (spec 021): el asistente pregunta si se instala
  para *todos los usuarios* o *solo para mí* (solo lo primero pide permisos de
  administrador), sale en español si Windows está en español y en inglés en
  otro caso, deja OGR SupraBlock en el menú Inicio y en *Configuración →
  Aplicaciones*, crea el acceso en el escritorio solo si se marca, abre los
  `.ogrsb` con doble clic, actualiza sobre la versión instalada sin dejar dos
  entradas, no instala una versión anterior sobre una más nueva y al
  desinstalar conserva tus proyectos y tus ajustes. Para administradores:
  `msiexec /i OGR-SupraBlock-0.1.0-windows-x64.msi /qn` (con
  `MSIINSTALLPERUSER=1`, para el usuario actual) o el `.exe` con `/VERYSILENT`
  y `/ALLUSERS` o `/CURRENTUSER`.
- **Su icono** (spec 020) en las ventanas, la barra de tareas, los
  instaladores y los archivos `.ogrsb`.
- **Sin gráficos 3D** (una máquina virtual, un escritorio remoto, un Windows
  sin el controlador de la tarjeta gráfica): el programa abre y funciona, y la
  vista 3D dice que no puede dibujar porque el equipo no da OpenGL 3.2.
- **Una autocomprobación del programa**:
  `"OGR SupraBlock.exe" --self-test informe.json` comprueba, sin abrir
  ventana, la cuña clásica de Hoek y Bray (1981), un análisis probabilístico
  en procesos en paralelo, guardar y abrir un proyecto, los iconos, la ventana
  con su vista 3D y el informe en PDF. Cada versión se comprueba así antes de
  publicarse.
- **1549 tests** en verde en el PC de desarrollo (la suite lee casos de
  verificación privados, así que no corre en el flujo de publicación).

Sin garantía, como dice la licencia: contrasta los resultados con un cálculo
independiente antes de basar un diseño en ellos.
