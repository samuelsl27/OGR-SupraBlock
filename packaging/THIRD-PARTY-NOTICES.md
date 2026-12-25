# Third-party software in the OGR SupraBlock installers

OGR SupraBlock is free software under the GNU Affero General Public License,
version 3 or later (`LICENSE.txt`). Its source code, for this version and every
other, is at <https://github.com/samuelsl27/OGR-SupraBlock>.

The program bundles the following libraries, each under its own licence.
Their files are in the program folder (`_internal/` on Windows and Linux,
`OGR SupraBlock.app/Contents/Frameworks/` on macOS); the full licence texts
travel with most of them in their `*.dist-info` folders.

## Of the OpenGeoRock suite

| Library | Licence | Source |
|---|---|---|
| OGR-CoreBlock (`ogr-coreblock`), the rock-block core shared with OGR InfraBlock | GNU AGPL 3 or later | <https://github.com/samuelsl27/OGR-CoreBlock> |
| OGR-GUI (`ogr-gui`), the common interface of the suite | GNU AGPL 3 or later | <https://github.com/samuelsl27/OGR-GUI> |

## Others

| Library | Licence | Source |
|---|---|---|
| Python | PSF License 2 | <https://www.python.org> |
| Qt 6 | GNU LGPL 3 | <https://download.qt.io/official_releases/qt/> |
| PySide6 and Shiboken6 (Qt for Python) | GNU LGPL 3 | <https://code.qt.io/cgit/pyside/pyside-setup.git/> |
| VTK (the Visualization Toolkit) | BSD 3-Clause | <https://gitlab.kitware.com/vtk/vtk> |
| PyVista | MIT | <https://github.com/pyvista/pyvista> |
| pyvistaqt | MIT | <https://github.com/pyvista/pyvistaqt> |
| QtPy | MIT | <https://github.com/spyder-ide/qtpy> |
| scooby | MIT | <https://github.com/banesullivan/scooby> |
| NumPy | BSD 3-Clause (bundled OpenBLAS: BSD 3-Clause; GCC runtime libraries: GPL 3 with the GCC Runtime Library Exception) | <https://github.com/numpy/numpy> |
| SciPy | BSD 3-Clause (bundled OpenBLAS and GCC runtime libraries as NumPy) | <https://github.com/scipy/scipy> |
| Matplotlib | Matplotlib License (PSF-based) | <https://github.com/matplotlib/matplotlib> |
| Pillow | MIT-CMU (HPND) | <https://github.com/python-pillow/Pillow> |
| contourpy | BSD 3-Clause | <https://github.com/contourpy/contourpy> |
| cycler | BSD 3-Clause | <https://github.com/matplotlib/cycler> |
| fontTools | MIT | <https://github.com/fonttools/fonttools> |
| kiwisolver | BSD 3-Clause | <https://github.com/nucleic/kiwi> |
| packaging | Apache 2.0 or BSD 2-Clause | <https://github.com/pypa/packaging> |
| pyparsing | MIT | <https://github.com/pyparsing/pyparsing> |
| python-dateutil | Apache 2.0 and BSD 3-Clause | <https://github.com/dateutil/dateutil> |
| QtAwesome | MIT | <https://github.com/spyder-ide/qtawesome> |
| Font Awesome Free 5 and 6 (fonts in QtAwesome) | SIL Open Font License 1.1 | <https://github.com/FortAwesome/Font-Awesome> |
| Elusive Icons (font in QtAwesome) | SIL Open Font License 1.1 | <https://github.com/dovy/elusive-icons> |
| Material Design Icons (fonts in QtAwesome) | Apache 2.0 | <https://github.com/Templarian/MaterialDesign> |
| Phosphor Icons (font in QtAwesome) | MIT | <https://github.com/phosphor-icons/homepage> |
| Remix Icon (font in QtAwesome) | Apache 2.0 | <https://github.com/Remix-Design/RemixIcon> |
| Codicons (font in QtAwesome) | Creative Commons Attribution 4.0 | <https://github.com/microsoft/vscode-codicons> |
| PyInstaller bootloader | GPL 2 or later, with the bootloader exception | <https://github.com/pyinstaller/pyinstaller> |

PyVista and the build tool bring with them some libraries the program does not
use (PyVista's, to download its example data, which OGR SupraBlock never does:
the program makes no network calls). They are in the folder under their own
licences: pyvista-validation (MIT), pooch (BSD 3-Clause), requests (Apache
2.0), urllib3 (MIT), idna (BSD 3-Clause), charset-normalizer (MIT), certifi
(MPL 2.0), platformdirs (MIT), cryptography (Apache 2.0 or BSD 3-Clause), cffi
(MIT-0), pycparser (BSD 3-Clause), typing-extensions (PSF 2.0), tzdata (Apache
2.0), setuptools (MIT) and pywin32 (PSF).

## Qt and PySide6 (LGPL 3)

Qt and PySide6 are linked dynamically: they are separate shared libraries in
the program folder, and you may replace them with your own builds of the same
version. The GNU Lesser General Public License, version 3, is at
<https://www.gnu.org/licenses/lgpl-3.0.html>; the source code of the Qt and Qt
for Python versions bundled here is at the addresses above.

## The Windows installers

The setup `.exe` and the `.msi` carry code of the tools that build them, which
is not part of OGR SupraBlock:

| Tool | Licence | Source |
|---|---|---|
| Inno Setup (the setup program and its uninstaller) | Inno Setup License (zlib-style) | <https://github.com/jrsoftware/issrc> |
| WiX Toolset v7 (the `.msi` wizard dialogs and their custom actions) | Microsoft Reciprocal License (MS-RL) | <https://github.com/wixtoolset/wix> |
