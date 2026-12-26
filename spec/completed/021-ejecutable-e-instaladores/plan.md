# Plan 021 — Ejecutable e instaladores de Windows, macOS y Linux

> Estado: hecho (2026-12-20). Sigue lo que hicieron las specs 043, 044 y 045 de OGR Data (sus archivos de
> `packaging/` son el punto de partida), con lo que cambia en SupraBlock: VTK, los procesos del probabilístico, la
> única instancia y una suite que no puede correr en la integración continua.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **La versión, en un solo sitio**: `ogr_suprablock.__version__ = "0.1.0"`, que `pyproject.toml` ya toma (`dynamic`); `build.py` la lee del archivo y `--check-tag` la compara con la etiqueta. | Escribirla también en `pyproject.toml`, como OGR Data: dos sitios que pueden discrepar. | RF-1, RF-3 |
| **PyInstaller en una carpeta** (`onedir`), sin consola, con el icono de la spec 020 en el `.exe`; Qt y PySide6 quedan como bibliotecas compartidas sustituibles (LGPL-3). | Un solo `.exe` (`onefile`): se descomprime en cada arranque (lento con VTK, ~560 MB) y no deja sustituir Qt. | RF-4 |
| **Módulos ocultos**: todos los submódulos de `ogr_suprablock`, `ogr_coreblock` y `ogr_ui` (`collect_submodules`) salvo los excluidos, y `pyvistaqt`. La vista 3D (`ogr_coreblock.ui.view3d`) se importa por su nombre al mostrarse la ventana y los editores del núcleo con `import_module`; `ogr_coreblock.ui` busca `pyvistaqt` con `find_spec` antes de que nadie lo importe (lo encontró la autocomprobación). | Listarlos a mano: un módulo nuevo del núcleo rompería el ejecutable sin que nada lo dijera hasta abrirlo. | RF-4, RF-5 |
| **Fuera del ejecutable**: el SDK `mcp`, `ogr_suprablock.mcp_server`, `ogr_coreblock.testing`, `ogr_coreblock.automation.mcp`, `ezdxf` (solo de los tests), WebEngine, QML, Quick, 3D, Multimedia, Charts, Graphs y QtPdf de Qt. El canal del servidor MCP con la ventana (spec 019) sí va: es de la biblioteca estándar. | Llevar el servidor MCP: necesita un intérprete y una consola; con pip ya se instala (como OGR Data). | RF-4 |
| **`launcher.py` llama a `multiprocessing.freeze_support()` primero**: los procesos del probabilístico arrancan con «spawn» y en un programa congelado cada uno es el mismo `.exe`. | Calcular en un solo proceso en el ejecutable: más lento y distinto de la instalación con pip. | RF-4, RF-5 |
| **La autocomprobación** (`--self-test INFORME.json`, `gui/selftest.py`) antes de la única instancia en `__main__` (nunca va a un programa abierto), con los ajustes en una carpeta temporal (`OGR_SETTINGS_DIR`): la cuña de Hoek y Bray (1981) con las tolerancias de `test_wedge_validation.py`; 200 muestras en dos procesos iguales bit a bit a las de uno y sin notas de procesos; guardar y abrir un `.ogrsb` en una carpeta con «ñ»; los iconos; el catálogo `qtbase_es`; la ventana, cargando VTK y dibujando la vista 3D (la ventana oculta en silencio que VTK falte); el informe en PDF. | Solo abrir la ventana, como OGR Data: no vería ni los procesos ni VTK, los dos riesgos propios de SupraBlock. | RF-5, RF-6 |
| **`build.py` solo para Windows**, con la forma del de OGR Data: congela, pasa la autocomprobación desde una carpeta temporal sin `PYTHONPATH`, exige `frozen` y la versión del paquete, empaqueta el `.zip` con `LICENSE.txt`, `THIRD-PARTY-NOTICES.md` y `README.txt`, y construye los dos instaladores desde esa carpeta. | Mantener las ramas de macOS y Linux de OGR Data: código sin probar (fuera de alcance). | RF-2, RF-4, RF-6, RF-18 |
| **Inno Setup y WiX como en OGR Data** (`.iss` en UTF-8 con BOM, `.wxs`, `.wxl`, `msi_tools.py` y `branding.py` adaptados), con identificadores propios: `AppId` `AC7F554F-…`, `UpgradeCode` `4485EA44-…` (y el espacio de nombres del `ProductCode` de cada versión), `ProgId` `OGRSupraBlock.Project`, extensión `.ogrsb`. | Compartir los de OGR Data: un instalador desinstalaría el otro programa. | RF-7 a RF-16 |
| **`check_installers.py`** el de OGR Data con el título de la ventana de SupraBlock («nombre — OGR SupraBlock»), la clave de ajustes de `ogr_ui` (`OpenGeoRock Suite\OGR SupraBlock`), un proyecto calculado y guardado con la API, y una parada si el programa está abierto (el doble clic iría a él por la única instancia). | Cerrar el programa abierto: es del usuario. | RF-17 |
| **El workflow de release solo en Windows y sin la suite**: etiqueta = versión y notas existentes; congela, autocomprueba, construye y comprueba los instaladores en los dos modos; publica solo con etiqueta. La suite se corre en el PC de desarrollo antes de la etiqueta (sus tests de validación leen `../Referencias/`, regla 9). | Correr la suite en la integración continua: fallarían los tests de validación sin sus casos, y saltarlos daría una suite verde que no valida nada. | RF-2, RF-3, RF-17 |
| **RF-20, copia local de la prueba de OpenGL** (`gui/opengl_probe.py`): en un programa congelado, antes de importar la vista 3D (en el hilo de fondo y en la carga directa), el programa se lanza a sí mismo con `--opengl-probe INFORME`, que ejecuta la prueba de OGR-CoreBlock (`scene.PROBE`) y escribe lo que imprime (un `.exe` sin consola no tiene salida estándar); si no dice `ok`, `set_rendering_allowed(False)` y la vista dice por qué. Una vez por proceso. Fuera de un programa congelado no hace nada. Se quita cuando OGR-CoreBlock lo haga (petición del 2026-12-20). La autocomprobación, en un equipo sin OpenGL 3.2, comprueba que VTK carga y que la vista lo dice. | Arreglarlo en OGR-CoreBlock: es su sitio, pero no se toca desde aquí (AGENTS.md) y la release no puede esperar (decisión de la propietaria). Llevar Mesa en el ejecutable: 60 MB más y otro riesgo, para dibujar donde hoy no se dibuja con pip tampoco. | RF-20 |
| **Python 3.12** en el workflow, el del PC de desarrollo. | 3.13, como OGR Data: el ejecutable publicado no sería el probado aquí. | RF-2 |

### Cambio del 2026-12-25: macOS y Linux

Lo de OGR InfraBlock (su spec 016), que ya trae lo aprendido en OGR Slip2D, con los identificadores de este programa.

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un solo `build.py`** para los tres sistemas, que construye lo del sistema en que corre; el `.zip`, solo en Windows. Sustituye a «`build.py` solo para Windows». | Un guion por sistema: la congelación, la autocomprobación y los documentos son los mismos. | RF-2, RF-21, RF-22 |
| **Los identificadores de Windows no cambian** (`AppId`, `UpgradeCode`, `ProgId`, espacio del `ProductCode`): son los de la 0.1.0. | Copiar los de OGR InfraBlock con lo demás: la 0.1.1 no sustituiría a la 0.1.0 y quitaría el otro programa. | RF-12 |
| **macOS 14.4** como mínimo, en el instalador y en la aplicación: lo que da la documentación de Qt 6.12. | 14.0, lo que dicen las ruedas de Qt: OGR InfraBlock 0.1.0 salió así y hubo que corregirlo. | RF-21 |
| **La aplicación se vuelve a sellar** (ad hoc) tras añadirle los documentos y el guion, y se verifica. | Dejar el sello de PyInstaller: queda roto y macOS no la abre. | RF-21 |
| **`BundleIsRelocatable` a falso** en el `.pkg`: siempre en Aplicaciones. | El valor por defecto: el Instalador actualiza la copia que encuentre, esté donde esté. | RF-21 |
| **`gui/file_open.py`** recoge el `QFileOpenEvent` del Finder y mira el documento, no el título, para cerrar la ventana vacía. | Solo los argumentos: macOS no los usa para un doble clic. | RF-23 |
| **`.deb` y `.rpm` del mismo árbol**: el programa en `/opt/ogr-suprablock`, un enlace en `/usr/bin`, `.desktop`, tipo MIME e iconos `hicolor`. | AppImage o Flatpak: no los gestiona el sistema de paquetes ni registran el tipo igual. | RF-22 |
| **Los documentos, en `/opt` y en `/usr/share/doc`**: `rpm` trata lo segundo como documentación y un contenedor no lo instala. | Solo `/usr/share/doc`: el programa iría sin su licencia. | RF-18 |
| **El tipo `.ogrsb` se comprueba en las bases del sistema** (`globs2`, `mimeinfo.cache`) y, en macOS, tras registrar la aplicación con `lsregister`. | `xdg-mime`: sin escritorio pregunta a `file`, que mira el contenido (JSON). | RF-17 |
| **`check_installers.py` importa lo de Windows solo en Windows** y en macOS y Linux no necesita más que la biblioteca estándar: en Fedora comprueba el paquete, no el código. | Instalar el programa con pip en el contenedor: taparía una biblioteca que faltara en el paquete. | RF-17 |
| **La bienvenida del `.exe`** (`DisableWelcomePage=no`). | El valor de Inno Setup: la salta. | RF-16 |

## Capas y archivos

| Capa | Archivo | Cambio |
|---|---|---|
| — | `ogr_suprablock/__init__.py` | versión 0.1.0 |
| — | `ogr_suprablock/__main__.py` | `--self-test` antes de la única instancia |
| gui | `gui/selftest.py` (nuevo) | la autocomprobación |
| gui | `gui/opengl_probe.py` (nuevo), `gui/views/controller.py` | la prueba de OpenGL del programa congelado (RF-20) |
| — | `pyproject.toml` | extra `build` |
| packaging | `build.py`, `launcher.py`, `ogr-suprablock.spec`, `check_installers.py`, `README.txt`, `THIRD-PARTY-NOTICES.md` (nuevos) | congelar, empaquetar, comprobar |
| packaging | `windows/ogr-suprablock.iss`, `windows/ogr-suprablock.wxs`, `windows/en-US.wxl`, `windows/es-ES.wxl`, `windows/msi_tools.py`, `windows/branding.py` (nuevos) | los instaladores |
| CI | `.github/workflows/release.yml` (nuevo) | la release |
| packaging | `macos/` y `linux/` (nuevos, 2026-12-25) | los instaladores de macOS y Linux |
| gui | `gui/file_open.py` (nuevo, 2026-12-25), `__main__.py` | el archivo que entrega el Finder (RF-23) |
| docs | `docs/changelog/CHANGELOG_v0.1.0.md` (nuevo), `README.md`, `README.es.md` | notas y descargas |

## Tests

`tests/test_packaging.py`: versión y etiqueta (RF-1, RF-3), el workflow (RF-2), la autocomprobación desde el código en
su propio proceso y un fallo que se dice sin ocultar los demás (RF-5), lo que el `.spec` y el lanzador declaran (RF-4,
RF-6), los documentos (RF-18), el guion de Inno y el paquete de WiX (RF-7 a RF-15, RF-18), la transformación de idioma
del `.msi` (RF-8), las imágenes de los asistentes (RF-16) y las descargas de los README (RF-19). El ejecutable y los
instaladores reales: `build.py` (RF-6) y `check_installers.py` (RF-17), en este PC y en el workflow. RF-20: el hijo
que no dibuja (o que se cae sin decir nada) prohíbe pintar, una sola vez; el hijo del programa responde aquí lo mismo
que el del núcleo; y, congelado, en el Windows sin OpenGL 3.2 de GitHub Actions.
