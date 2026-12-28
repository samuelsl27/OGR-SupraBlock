# Tareas 021 — Ejecutable e instaladores de Windows, macOS y Linux

> En orden. Cada una deja la suite en verde.

- [x] **T1** Versión 0.1.0 y extra `build` — RF-1
  - Hecho cuando: `test_rf1_*` de `test_packaging.py` en verde.
- [x] **T2** La autocomprobación (`gui/selftest.py`, `--self-test` en `__main__`) — RF-5
  - Hecho cuando: `test_rf5_*` en verde; pasa desde el código.
- [x] **T3** `build.py`, `launcher.py` y `ogr-suprablock.spec`: congelar, autocomprobar fuera del código y el `.zip`
  con sus documentos — RF-4, RF-6, RF-18
  - Hecho cuando: el ejecutable pasa `--self-test` (`frozen: true`) y se abre a mano en este PC con su icono.
- [x] **T4** Los instaladores: `.iss`, `.wxs`, `.wxl`, `msi_tools.py`, `branding.py` — RF-7 a RF-16, RF-18
  - Hecho cuando: los tests de Inno, WiX, idioma e imágenes en verde; los dos instaladores compilados.
- [x] **T5** `check_installers.py` y los dos instaladores comprobados en este PC para el usuario actual — RF-17
  - Hecho cuando: `check_installers.py --scope user` termina con «all checks passed».
- [x] **T6** El workflow de release, las notas de la v0.1.0 y las descargas de los README — RF-2, RF-3, RF-19
  - Hecho cuando: `test_rf2_*`, `test_rf3_*` y `test_rf19_*` en verde; la suite entera en verde.
- [x] **T8** RF-20: la prueba de OpenGL del programa congelado en un proceso hijo (`gui/opengl_probe.py`,
  `--opengl-probe`), la autocomprobación sin OpenGL 3.2 y la petición a OGR-CoreBlock — RF-20
  - Hecho cuando: `test_rf20_*` en verde; el workflow, a mano, pasa en el Windows de GitHub.
  - Hecho el 2026-12-20: ejecución 50634220604, a mano, en verde. Por el camino, dos arreglos de la comprobación
    (ejecuciones 50631904322 y 50633219915): esperar a que termine el proceso del programa, no solo su ventana, y a
    que no quede ninguno; y que el hijo de la prueba, si VTK lo tumba, termine al momento, sin el informe de errores
    de Windows, que lo retenía con los archivos en uso.
- [x] **T7** Publicar: merge a `main`, push, etiqueta `v0.1.0`; el workflow comprueba los instaladores en los dos
  modos y crea la release — RF-2, RF-17
  - Hecho cuando: la release v0.1.0 existe en GitHub con los tres archivos y sus notas.
  - Hecho el 2026-12-20: ejecución 50636966329 (etiqueta `v0.1.0` sobre `4a5d52c`), en verde; la release
    <https://github.com/samuelsl27/OGR-SupraBlock/releases/tag/v0.1.0> con el `-setup.exe` (120 MB), el `.msi`
    (144 MB) y el `.zip` (192 MB) y las notas de `docs/changelog/CHANGELOG_v0.1.0.md`.

## Cambio del 2026-12-25: macOS y Linux

- [x] **T9** `build.py` y `ogr-suprablock.spec` para los tres sistemas — RF-2, RF-3, RF-24
  - Hecho cuando: los nombres de los seis archivos y los identificadores de Windows de la 0.1.0 tienen su test en verde.
- [x] **T10** macOS: `.app` con su icono y el tipo `.ogrsb`, `.pkg`, `uninstall.sh` — RF-14, RF-16, RF-18, RF-21
- [x] **T11** El archivo que entrega el Finder (`gui/file_open.py`) — RF-23
- [x] **T12** Linux: `.deb` y `.rpm` — RF-14, RF-18, RF-22
- [x] **T13** `check_installers.py` y `release.yml` para los tres sistemas; la bienvenida del `.exe` — RF-2, RF-3, RF-16,
  RF-17, RF-25
- [x] **T14** `README.txt`, avisos de licencias, los dos README, las notas de la 0.1.1 y validación — RF-18, RF-19
  - Hecho cuando: la suite entera en verde y el flujo, a mano sobre la rama, en verde en los tres sistemas.

## Validación (2026-12-20)

Suite entera (`tests/_runner.py`, sin `--dev-core`, núcleo `v0.1.19` instalado, en paralelo): **Passed: 1549
Failed: 0 Skipped: 1** (el omitido es el del runner con `--dev-core`); los 26 tests de tiempos, al final y solos,
pasaron.

En este PC (Windows 11 en español con el formato regional en inglés, Python 3.12.16, PyInstaller 6.22.3, Inno Setup 6,
WiX 7.0.1): `build.py` congeló el programa (565 MB en la carpeta), su autocomprobación pasó congelada (`frozen: true`:
cuña de Hoek y Bray FS 1,7506, 200 muestras en 2 procesos iguales a las de uno, proyecto, iconos, ventana con su vista
3D y PDF de 8 páginas) y salieron el `.zip` (192 MB), el `-setup.exe` (121 MB) y el `.msi` (144 MB).
`check_installers.py --scope user`, desde una consola normal: «all checks passed» con los dos instaladores.

Hallazgos de la validación, resueltos:

- En GitHub Actions (ejecución 50629529583, a mano) el ejecutable congelado se cerró al pintar la vista 3D: su
  Windows no da OpenGL 3.2 y, congelado, OGR-CoreBlock lo pregunta en el propio proceso. Pasaría igual en una máquina
  virtual o un escritorio remoto. RF-20 y T8 (copia local; petición a OGR-CoreBlock).

- La primera congelación no abría la ventana: `ogr_coreblock.ui` busca `pyvistaqt` con `find_spec` y nadie lo importa
  antes; lo encontró la autocomprobación. Va en los módulos ocultos del `.spec`.
- El `.msi` sale en el idioma que Windows Installer toma para el usuario (`UserLanguageID`, su formato regional), no en
  el de la interfaz: en este PC, inglés. Es de Windows Installer (el `.msi` de OGR Data hace lo mismo); RF-8 lo dice y
  `check_installers.py` comprueba esa regla. `TRANSFORMS=:3082` lo fuerza en español (comprobado).
- Una consola dentro de un contenedor de aplicación (la de la app de escritorio de Claude) ve su propia copia de
  `HKCU\Software\Classes` y de `%LOCALAPPDATA%`: el `.msi`, que escribe el servicio de Windows Installer, parecía no
  dejar la asociación. Desde una consola normal la deja y la quita bien; el docstring de `check_installers.py` lo
  avisa.

| RF | Test o comprobación | Resultado |
|---|---|---|
| RF-1 | `test_packaging.py::test_rf1_the_version_is_written_once_and_the_package_takes_it` | Cumple |
| RF-2 | `test_packaging.py::test_rf2_rf3_the_release_workflow_gates`; la release v0.1.0 (T7, ejecución 50636966329) | Cumple |
| RF-3 | `test_packaging.py::test_rf3_the_tag_must_be_the_package_version` | Cumple |
| RF-4 | `test_packaging.py::test_rf4_rf6_…`; el `.zip` abierto a mano (captura) | Cumple |
| RF-5 | `test_packaging.py::test_rf5_*` (desde el código, en su propio proceso; un fallo dicho sin ocultar los demás; el caso validado) | Cumple |
| RF-6 | `build.py` (autocomprobación congelada fuera del código) | Cumple |
| RF-7, RF-15 | `test_packaging.py::test_rf7_rf15_*`; `check_installers.py --scope user` aquí y `--scope machine` en el workflow (ejecución 50634220604) | Cumple |
| RF-8 | `test_packaging.py::test_rf8_*`; `check_installers.py` (el `.exe` en español, el `.msi` en el idioma de `UserLanguageID`) | Cumple |
| RF-9, RF-10 | `test_packaging.py::test_rf9_*`; `check_installers.py` | Cumple |
| RF-11 | `test_packaging.py::test_rf11_rf14_*`; `check_installers.py` (doble clic en un `.ogrsb` en una carpeta con «ñ») | Cumple |
| RF-12, RF-13 | `test_packaging.py::test_rf12_rf13_*`; `check_installers.py` (reinstalar, actualizar a 0.1.1, rechazar 0.1.0 sobre 0.1.1 y sobre 99.0.0) | Cumple |
| RF-14 | `check_installers.py` (sin restos; los ajustes intactos) | Cumple |
| RF-16 | `test_packaging.py::test_rf16_*`; captura del asistente del `.msi` con el icono | Cumple |
| RF-17 | `check_installers.py --scope user` en este PC; los dos modos en el workflow (ejecución 50634220604: «all checks passed» para todos los usuarios y para el usuario actual) | Cumple |
| RF-18 | `test_packaging.py::test_rf18_*`; `check_installers.py` (los tres documentos junto al programa) | Cumple |
| RF-19 | `test_packaging.py::test_rf19_both_readmes_say_what_to_download` | Cumple |
| RF-20 | `test_packaging.py::test_rf20_*`; el ejecutable congelado e instalado en el Windows de GitHub Actions, sin OpenGL 3.2: «3D view loaded, not drawn» y ningún proceso que quede (ejecución 50634220604) | Cumple |

## Validación del cambio del 2026-12-25 (T9 a T14)

Suite entera sobre el commit 4c0704b (`tests/_runner.py -j 6`, núcleo `v0.1.31` instalado): **Passed: 1887 Failed: 5
Skipped: 1**. Los cinco son tests de tiempo (arranque, servidor MCP, histograma, muestras del probabilístico y diseño de
banco), con la CPU ocupada por otras sesiones. El arranque, alternado bajo la misma carga con el de `main` (cdb2ab2), no
es más lento (medianas de 5,0 s y 6,5 s en cinco arranques de cada uno). **T14 quedó abierta hasta que los cinco
pasaran en una misma corrida** (cerrada el 2026-12-28, abajo).

Repetidos esa noche, uno a uno y con la CPU todavía al 60-90 %: el histograma, el probabilístico y el banco pasan; el
servidor MCP pasa una vez de tres (2,1 a 3,7 s, límite 2 s) y el arranque ninguna de cuatro (3,2 a 3,3 s, y 14,9 s la
primera; límite 3 s). Alternados otra vez con ocho arranques de cada uno, la ventana sale a los 2,55 s en `main` y a los
2,65 s en la rama (medianas), con los intervalos solapados.

GitHub Actions, a mano sobre la rama `release-0.1.1-packaging` (la versión todavía es 0.1.0):

- ejecución 51830547360 (commit bf8597d): en verde en Windows, macOS 15, Ubuntu 22.04 y Fedora; no publicó nada;
- ejecución 51832585309 (commit 4c0704b, ya sin la universidad como editora): en
  verde en los cuatro, tampoco publicó nada. macOS necesitó un segundo intento, porque en el primero GitHub no le
  asignó máquina.

| RF | Test o comprobación | Resultado |
|---|---|---|
| RF-2, RF-3, RF-25 | `test_rf2_the_files_of_each_system`, `test_rf2_rf3_rf17_rf24_rf25_the_release_workflow_gates`; los seis archivos en las ejecuciones, sin release | Cumple; la publicación de los seis, con la etiqueta |
| RF-11 | `test_rf11_rf21_*`, `test_rf11_rf22_*`; `check_installers.py` en los tres sistemas | Cumple |
| RF-14 | `check_installers.py`: sin restos en los tres; `uninstall.sh` en macOS | Cumple |
| RF-16 | `test_rf16_*` (bienvenida del `.exe`); el icono en la `.app` y en los paquetes de Linux | Cumple |
| RF-17 | Windows para todos y para el usuario actual, `.pkg`, `.deb` y `.rpm` instalados, comprobados y quitados | Cumple en GitHub Actions |
| RF-18, RF-19 | `test_rf18_*`, `test_rf19_*`; los documentos dentro de cada paquete | Cumple |
| RF-21 | `test_rf14_rf21_*`; el sello de la `.app` entero y su mínimo, 14.4 | Cumple |
| RF-22 | `test_rf11_rf22_*`; el tipo y la entrada del menú en las bases del sistema | Cumple |
| RF-23 | `test_rf23_*`, con el evento de Qt simulado | Cumple; falta un doble clic real en un Mac |
| RF-24 | El trabajo de Linux corre en `ubuntu-22.04` | Cumple |

El `.zip` descargado de la segunda ejecución pasó su autocomprobación en este PC, con la vista 3D pintada (el Windows de
GitHub no da OpenGL 3.2).

Sin comprobar: los asistentes y el aviso de macOS a la vista, el doble clic en un Mac y en un escritorio de Linux, la
actualización sobre la 0.1.0 publicada y `check_installers.py --scope user` en este PC.

### Cierre de T14 (2026-12-28)

- **Publicación** (2026-12-26): la ejecución 51919809810, de la etiqueta `v0.1.1`, en verde en Windows, macOS 15,
  Ubuntu 22.04 y Fedora, y la versión publicada con los seis archivos (RF-2, RF-3, RF-25).
- **Suite entera** sobre el código de la `v0.1.1` (`tests/_runner.py -j 6`, núcleo `v0.1.32` instalado): Passed: 1894
  Failed: 3 Skipped: 1. Los tres son de tiempo (histograma, 361 ms; servidor MCP, 2,4 s; arranque, 3,75 s), con otro
  programa calculando en 13 de los 32 núcleos. Pasan al repetirlos: los cinco de la validación, seguidos en una misma
  corrida. Alternados tres veces con el código anterior a este cambio (cdb2ab2), ese falla en dos de las tres rondas en
  los tres tests; la `v0.1.1`, en una en el servidor MCP y en el arranque y en ninguna en el histograma.
- Sigue sin comprobar lo del último párrafo de la validación.

## Cambio del 2026-12-28 (revisión R03-53): el programa de macOS, abierto con pantalla

- [x] **T15** `check_installers.py` abre el programa instalado del `.pkg` y exige que siga abierto con el 3D dibujado. — RF-26
  - Hecho cuando: falla con un programa que se cierra y con una pantalla sin la cuña, y pasa con ella.
  - Hecha el 2026-12-28. `test_rf26_*` de `tests/test_packaging.py`. Medido con las capturas de la 0.1.1 en macOS: de 3274 a
    6564 píxeles del color de la cuña con el 3D dibujado, y de 71 a 203 sin él; el mínimo exigido es 1500.
  - Probada en Mac (2026-12-28, macOS 15.8 y 26.7, máquinas de GitHub): rechaza el `.pkg` publicado de la 0.1.1, que se cierra,
    y acepta el de esta rama con el núcleo corregido (de 7351 a 7394 píxeles).
