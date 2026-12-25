OGR SupraBlock {version}
========================

Rock slope stability against planar, wedge and toppling failure, for the
OpenGeoRock suite.
Estabilidad de taludes rocosos frente a rotura plana, en cuna y por vuelco,
para la suite OpenGeoRock.

(c) 2026 Samuel Saez Lopez, Universidad Politecnica de Cartagena.
Free software: GNU Affero General Public License, version 3 or later
(LICENSE.txt). Software libre: licencia AGPL-3.0 o posterior.

Source code of this version / codigo fuente de esta version:
  {repository}/tree/v{version}
Bundled libraries and their licences / bibliotecas incluidas y sus
licencias: THIRD-PARTY-NOTICES.md


Starting the program
--------------------

* Windows, installer: run OGR-SupraBlock-{version}-windows-x64-setup.exe
  and choose "Install for me only" (no administrator rights) or "Install
  for all users". The .msi does the same and suits deployments
  ("msiexec /i OGR-SupraBlock-{version}-windows-x64.msi /qn" installs for
  all users; add MSIINSTALLPERUSER=1 for the current user). Use one of the
  two, not both. OGR SupraBlock then appears in the Start menu, .ogrsb
  projects open with a double click, and it is uninstalled from
  Settings > Apps.
* Windows, portable .zip: nothing to install; keep the whole folder
  together and open "OGR SupraBlock.exe".
  Neither is signed, so the first time Windows SmartScreen may say
  "Windows protected your PC": choose "More info" and then "Run anyway".
  Windows 10 or 11, 64-bit.
* macOS 14.4 or later (Apple Silicon): open
  OGR-SupraBlock-{version}-macos-arm64.pkg and follow the installer; OGR
  SupraBlock goes to Applications. It is not signed by Apple, so the first
  time macOS refuses to open the package: go to System Settings > Privacy
  & Security and choose "Open Anyway". To uninstall it, run in Terminal:
    sudo "/Applications/OGR SupraBlock.app/Contents/Resources/uninstall.sh"
* Linux (x86_64): install the package of your distribution,
    sudo apt install ./ogr-suprablock_{version}_amd64.deb    (Debian, Ubuntu)
    sudo dnf install ./ogr-suprablock-{version}-1.x86_64.rpm (Fedora, RHEL)
  OGR SupraBlock appears in the applications menu and "ogr-suprablock"
  runs it from a terminal. Uninstall it with "sudo apt remove
  ogr-suprablock" or "sudo dnf remove ogr-suprablock".

Uninstalling keeps your projects and your settings. The 3D views need
OpenGL 3.2, which any graphics card of the last ten years has; without it
the program works and the view says so.


Arrancar el programa
--------------------

* Windows, instalador: ejecuta OGR-SupraBlock-{version}-windows-x64-setup.exe
  y elige "Instalar solo para mi" (sin permisos de administrador) o
  "Instalar para todos los usuarios". El .msi hace lo mismo y sirve para
  despliegues ("msiexec /i OGR-SupraBlock-{version}-windows-x64.msi /qn"
  instala para todos; con MSIINSTALLPERUSER=1, para el usuario actual).
  Usa uno de los dos, no ambos. OGR SupraBlock aparece en el menu Inicio,
  los proyectos .ogrsb se abren con doble clic y se desinstala desde
  Configuracion > Aplicaciones.
* Windows, .zip portatil: no hay que instalar nada; deja la carpeta entera
  junta y abre "OGR SupraBlock.exe".
  Ninguno esta firmado: la primera vez Windows SmartScreen puede decir
  "Windows protegio su PC"; elige "Mas informacion" y despues "Ejecutar
  de todas formas".
  Windows 10 u 11 de 64 bits.
* macOS 14.4 o posterior (Apple Silicon): abre
  OGR-SupraBlock-{version}-macos-arm64.pkg y sigue el instalador; OGR
  SupraBlock queda en Aplicaciones. No esta firmado por Apple: la primera
  vez macOS no abre el paquete; ve a Ajustes del Sistema > Privacidad y
  seguridad y elige "Abrir igualmente". Para desinstalarlo, ejecuta en el
  Terminal:
    sudo "/Applications/OGR SupraBlock.app/Contents/Resources/uninstall.sh"
* Linux (x86_64): instala el paquete de tu distribucion,
    sudo apt install ./ogr-suprablock_{version}_amd64.deb    (Debian, Ubuntu)
    sudo dnf install ./ogr-suprablock-{version}-1.x86_64.rpm (Fedora, RHEL)
  OGR SupraBlock aparece en el menu de aplicaciones y "ogr-suprablock" lo
  abre desde un terminal. Se desinstala con "sudo apt remove
  ogr-suprablock" o "sudo dnf remove ogr-suprablock".

Al desinstalar se conservan tus proyectos y tus ajustes. Las vistas 3D
necesitan OpenGL 3.2, que tiene cualquier tarjeta grafica de los ultimos
diez anos; sin el, el programa funciona y la vista lo dice.


The MCP server for AI agents and the batch calculation from the command
line are not in the executable: install the program with pip from the
source code ("python -m pip install .[mcp]" in a copy of the repository)
and run ogr-suprablock-mcp or ogr-suprablock-batch.
El servidor MCP para agentes de IA y el calculo por lotes desde la linea
de ordenes no van en el ejecutable: instala el programa con pip desde el
codigo fuente ("python -m pip install .[mcp]" en una copia del
repositorio) y ejecuta ogr-suprablock-mcp u ogr-suprablock-batch.
