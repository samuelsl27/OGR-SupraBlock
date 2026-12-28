# Spec 021 — Ejecutable e instaladores de Windows, macOS y Linux

> Estado: hecha (2026-12-20), validada en este PC y en GitHub Actions (ver tasks.md); sale en
> la release v0.1.0. Aprobada el 2026-12-20. Pedida por la propietaria el 2026-12-20
> («además de la versión actual, quiero que hagas un instalable, como tiene ya
> OGR-Data y OGR-Slip2D»), con la spec 020, en una sola orden: spec, plan,
> tareas e implementación. Decisiones de la propietaria del 2026-12-20: la
> versión es la v0.1.0; para Windows, como OGR Data: un `.zip` portátil, un
> instalador `.exe` con asistente y un `.msi`; PyInstaller como extra `build`
> del paquete; la release se publica en GitHub. El resto sigue lo decidido para
> OGR Data en sus specs 043, 044 y 045 (2026-12-06 y 2026-12-07): ejecutables
> sin firmar, solo la aplicación (sin el servidor MCP), asistente en español o
> en inglés según Windows, para todos los usuarios o solo para el actual, los
> proyectos vinculados al programa, la imagen del programa en los asistentes y
> la licencia de WiX v7 aceptada (el proyecto no genera ingresos).
> **Cambiada por R02-22 (2026-12-23)**: los modelos de ejemplo van en el `.zip` y en los dos instaladores, y la
> autocomprobación (RF-5) los abre todos y calcula uno publicado.
> **Cambiada el 2026-12-25**, a petición de la propietaria para la 0.1.1: además de los tres archivos de Windows, un
> `.pkg` para macOS y un `.deb` y un `.rpm` para Linux, como los de OGR InfraBlock (su spec 016). Cambian RF-2, RF-3,
> RF-11, RF-14, RF-16 a RF-19 y son nuevos RF-21 a RF-25; el cambio lo cierran las tareas T9 a T14. La versión la sube la
> coordinación de la 0.1.1, no este cambio.
> **Cambiada el 2026-12-28** (revisión R03-53): RF-26 nuevo, el programa de macOS se abre con pantalla antes de publicarlo.
> La 0.1.1 pasó todas las comprobaciones, que eran sin pantalla, y se cerraba sola en Mac al dibujar el 3D. Tarea T15.

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (regla 10 de
> `AGENTS.md`).

Fuera de las fases del roadmap de Block: es empaquetado, no cálculo.

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| 001 Ventana, proyecto y esqueleto (abrir un `.ogrsb` pasado como argumento, una sola instancia) | este repositorio | **dura** | en `spec/completed/` y «Hecho» en el roadmap: sí |
| 004 Rotura en cuña (el caso validado de la autocomprobación) | este repositorio | **dura** | ídem: sí |
| 012 Análisis probabilístico (los procesos, que el ejecutable congelado tiene que poder lanzar) | este repositorio | **dura** | ídem: sí |
| 020 Icono de la aplicación | este repositorio | **dura** | ídem |
| 018 Vuelco con flexión | este repositorio | blanda | sigue abierta por decisión de la propietaria; está implementada y va en el ejecutable como en el código |

Última reevaluación: 2026-12-25, para macOS y Linux: las cuatro duras siguen hechas. Antes, 2026-12-20; la 020 se hizo
antes, en la misma rama.

## Contexto y objetivo

OGR SupraBlock solo se puede usar hoy instalándolo con pip desde el código, lo
que exige Python y saber usarlo, y su versión es la 0.0.0. La Revisión 02
(2026-12-19/20) lo ha comparado caso por caso con el programa de referencia, y
el README dice dónde es fiable. Una versión etiquetada (v0.1.0) con un
ejecutable y dos instaladores de Windows permite usarlo sin Python, instalarlo
como cualquier programa y citar una versión fija. OGR Data ya lo hace (specs
043, 044 y 045 de su repositorio) y OGR Slip2D también: SupraBlock sigue la
misma forma, para que la suite se instale igual.

## Usuarios / actores

- Geotécnico con Windows, sin Python, que quiere instalar el programa como
  cualquier otro, con o sin permisos de administrador.
- Administrador de sistemas (universidad, empresa) que lo despliega en muchos
  equipos sin intervención.
- Quien cita el programa en un trabajo y necesita una versión fija.

## Historias de usuario

- H1: Como geotécnico quiero descargar un instalador, seguir un asistente en mi
  idioma y encontrar OGR SupraBlock en el menú Inicio.
- H2: Como geotécnico sin permisos de administrador quiero instalarlo solo para
  mí.
- H3: Como geotécnico quiero abrir un proyecto `.ogrsb` con doble clic.
- H4: Como administrador quiero instalarlo en silencio en muchos equipos con
  las herramientas estándar de Windows.
- H5: Como usuario quiero actualizar a una versión nueva y desinstalar el
  programa desde la configuración de Windows sin perder mis proyectos.
- H6: Como investigador quiero una versión etiquetada con sus notas.

## Requisitos funcionales (EARS)

Versión y release:

- **RF-1** (ubicuo): EL SISTEMA declarará la versión 0.1.0 en un solo sitio
  (`ogr_suprablock.__version__`, del que la toma el paquete) y tendrá sus notas
  de la versión.
- **RF-2** (evento): CUANDO se suba a GitHub la etiqueta de una versión
  (`vX.Y.Z`), EL SISTEMA compilará en Windows (x64) el `.zip` portátil, el
  instalador `OGR-SupraBlock-<versión>-windows-x64-setup.exe` y el paquete
  `OGR-SupraBlock-<versión>-windows-x64.msi`; en macOS (Apple Silicon),
  `OGR-SupraBlock-<versión>-macos-arm64.pkg`; y en Linux (x86_64),
  `ogr-suprablock_<versión>_amd64.deb` y
  `ogr-suprablock-<versión>-1.x86_64.rpm`; los comprobará (RF-5, RF-17) y
  creará la release de GitHub con los seis y las notas de esa versión. (Cambio
  del 2026-12-25: hasta la 0.1.0, solo los tres de Windows.)
- **RF-3** (no deseado): SI la etiqueta no coincide con la versión que declara
  el paquete, faltan sus notas o falta alguno de los seis archivos, ENTONCES EL
  SISTEMA no creará la release y lo dirá.

Ejecutable:

- **RF-4** (ubicuo): EL SISTEMA entregará la aplicación portátil en un `.zip`
  con una carpeta y `OGR SupraBlock.exe`, que se abre sin instalar nada, con el
  icono de la spec 020 incrustado, y la misma ventana, idiomas, temas e iconos
  que la instalación con pip.
- **RF-5** (evento): CUANDO se ejecute el programa congelado con la opción de
  autocomprobación (`--self-test INFORME.json`), EL SISTEMA, sin pantalla y sin
  tocar los ajustes del usuario: resolverá un caso validado (la cuña clásica de
  Hoek y Bray, 1981, de la spec 004: V = 8262,8 m³ y FS = 1,751), lanzará un
  análisis probabilístico en procesos y comprobará que las muestras vienen de
  ellos, guardará y volverá a abrir un proyecto, comprobará los iconos, el
  catálogo de Qt en español, la ventana con su vista 3D y el informe en PDF; y
  saldrá con código 0 si todo coincide, o con otro código y el motivo si no.
- **RF-6** (ubicuo): EL SISTEMA comprobará el ejecutable con RF-5 desde una
  carpeta fuera del código, sin `PYTHONPATH`, antes de empaquetarlo.

Instaladores:

- **RF-7** (ubicuo): EL SISTEMA preguntará en el asistente de los dos
  instaladores si se instala para todos los usuarios del equipo o solo para el
  usuario actual; solo la primera opción pide permisos de administrador.
- **RF-8** (ubicuo): EL SISTEMA mostrará el asistente en español cuando el
  idioma del usuario sea el español (cualquier variante regional) y en inglés
  en cualquier otro caso, sin preguntar el idioma. En el `.exe`, el idioma del
  usuario es el de la interfaz de Windows; en el `.msi`, el que Windows
  Installer toma para el usuario (`UserLanguageID`: su formato regional), que
  es quien elige la traducción incrustada. Casi siempre coinciden; no en un
  Windows en español con el formato regional en inglés, como el PC de
  desarrollo (cambio del 2026-12-20, al validar: el `.msi` salió en inglés).
- **RF-9** (evento): CUANDO termine la instalación, EL SISTEMA habrá dejado el
  programa en la carpeta de programas del modo elegido, un acceso directo en el
  menú Inicio y una entrada en «Aplicaciones instaladas» con el nombre, la
  versión, el autor y el icono del programa.
- **RF-10** (opcional): DONDE el usuario marque la casilla del acceso directo en
  el escritorio (desmarcada por defecto), EL SISTEMA lo creará.
- **RF-11** (ubicuo): EL SISTEMA vinculará la extensión `.ogrsb` al programa
  instalado: los proyectos llevan el icono del programa, un nombre de tipo
  («OGR SupraBlock project» / «Proyecto de OGR SupraBlock») y se abren con OGR
  SupraBlock con doble clic (con el programa ya abierto, en él: spec 001,
  RF-14). En macOS y Linux también (RF-21, RF-22).
- **RF-12** (evento): CUANDO se instale una versión más nueva sobre una
  instalada con el mismo instalador, EL SISTEMA reemplazará la anterior sin
  dejar dos entradas en «Aplicaciones instaladas».
- **RF-13** (no deseado): SI se intenta instalar una versión más antigua que la
  instalada, ENTONCES EL SISTEMA no instalará nada y dirá que ya hay una versión
  más nueva.
- **RF-14** (evento): CUANDO se desinstale el programa, EL SISTEMA quitará sus
  archivos, sus accesos directos, su entrada en «Aplicaciones instaladas» y el
  vínculo de `.ogrsb`, y conservará los ajustes del usuario y sus proyectos.
  En macOS, que no tiene desinstalador de paquetes, lo hace un guion que va
  dentro de la aplicación; en Linux, el gestor de paquetes.
- **RF-15** (estado): MIENTRAS se instale sin interfaz (instalación
  silenciosa), EL SISTEMA instalará para todos los usuarios salvo que se pida
  expresamente para el usuario actual, sin ninguna pregunta.
- **RF-16** (ubicuo): EL SISTEMA mostrará el icono de la spec 020, y ninguna
  imagen por defecto de la herramienta, en la franja superior de las páginas
  interiores y en la imagen lateral de las de bienvenida y final de los dos
  asistentes, generado desde los PNG del icono en cada compilación y, en el
  `.exe`, en varias resoluciones (pantalla escalada del 100 % al 250 %). El
  asistente del `.exe` se abre por la página de bienvenida (cambio del
  2026-12-25: la herramienta la salta si no se le pide, y la 0.1.0 salió sin
  ella). El instalador de macOS lleva el icono de fondo.
- **RF-17** (ubicuo): EL SISTEMA comprobará cada instalador antes de
  publicarlo: instalarlo en silencio, pasar RF-5 al programa instalado,
  verificar el vínculo de `.ogrsb` abriendo un proyecto como lo hace un doble
  clic, la actualización y el rechazo de una versión anterior, y desinstalarlo
  sin dejar sus archivos. El `.pkg`, el `.deb` y el `.rpm` se instalan, se
  comprueban (sus archivos, el tipo `.ogrsb` y RF-5) y se quitan, cada uno en su
  sistema: el `.deb` en Ubuntu y el `.rpm` en Fedora.
- **RF-18** (ubicuo): EL SISTEMA mostrará la licencia AGPL-3.0 en el asistente
  de Windows y en el de macOS e instalará junto al programa, en los tres
  sistemas (y llevará en el `.zip`), la licencia, el enlace
  al código fuente de esa versión, los avisos de licencia de las bibliotecas
  que lleva dentro y un README con cómo arrancarlo.
- **RF-19** (ubicuo): EL SISTEMA tendrá una sección de descargas en los dos
  README, que dice qué archivo elegir en cada sistema, que no están firmados,
  qué aviso darán SmartScreen y macOS y cómo se desinstala.
- **RF-20** (no deseado): SI el equipo no da OpenGL 3.2 (una máquina virtual,
  un escritorio remoto, un Windows sin controlador de la tarjeta gráfica),
  ENTONCES EL SISTEMA congelado abrirá igual y la vista 3D dirá por qué no
  dibuja, como la instalación con pip, en vez de cerrarse. (Cambio del
  2026-12-20, al validar en GitHub Actions: el ejecutable se cerraba al pintar
  la vista 3D en su Windows sin OpenGL 3.2. Decisión de la propietaria del
  2026-12-20: copia local en SupraBlock hasta que OGR-CoreBlock lo haga, y
  petición a OGR-CoreBlock.)

macOS y Linux (cambio del 2026-12-25):

- **RF-21** (ubicuo): EL SISTEMA dará para macOS 14.4 o posterior (el mínimo de
  Qt 6.12) un `.pkg` con bienvenida en inglés y español, licencia y el icono del
  programa, que deja «OGR SupraBlock» en Aplicaciones con su icono y su sello
  (sin firma de Apple) entero, vincula `.ogrsb` y lleva el guion para
  desinstalarla (RF-14). En un macOS más antiguo el instalador no instala y lo
  dice.
- **RF-22** (ubicuo): EL SISTEMA dará para Linux (x86_64) un `.deb` y un `.rpm`
  que el gestor de paquetes instala, actualiza y quita, con la entrada del menú
  en inglés y español, los iconos, la orden `ogr-suprablock` y el tipo de archivo
  `.ogrsb` vinculado al programa.
- **RF-23** (evento): CUANDO el Finder de macOS entregue un proyecto al programa,
  abierto o recién arrancado, EL SISTEMA lo abrirá en su ventana y cerrará la
  ventana vacía con la que arrancó solo si nadie la ha tocado.
- **RF-24** (ubicuo): EL SISTEMA congelará el programa de Linux en una
  distribución con una glibc antigua (Ubuntu 22.04), para que arranque también en
  las anteriores a la última.
- **RF-25** (evento): CUANDO se lance a mano el flujo de la versión, EL SISTEMA
  hará lo mismo que con la etiqueta (compilar y comprobar los seis archivos en
  sus sistemas) y no publicará nada: los archivos quedan en la ejecución.
- **RF-26** (evento): CUANDO se compruebe el `.pkg` (RF-17), EL SISTEMA abrirá
  dos veces el programa instalado, con pantalla y con el proyecto inicial, y
  exigirá que a los 40 s siga abierto y que el 3D esté dibujado: que en la
  captura de la pantalla esté el color de la cuña. (Cambio del 2026-12-28,
  revisión R03-53. En Linux no se hace todavía: no hay pantalla en su
  comprobación.)

## Requisitos no funcionales

- Sin cambios en el cálculo. Validación (regla 1): la autocomprobación compara
  con Hoek y Bray (1981), el mismo caso y la misma tolerancia que
  `tests/test_wedge_validation.py`, no con lo que el programa imprime hoy.
- Herramientas de compilación, no dependencias del programa: PyInstaller
  (GPL-2.0 con excepción de distribución, compatible con AGPL; extra `build`),
  Inno Setup 6 para el `.exe` y WiX Toolset 7 para el `.msi`, con las mismas
  licencias y decisiones que en OGR Data; `pkgbuild` y `productbuild` (de macOS)
  para el `.pkg`, `dpkg-deb` para el `.deb` y `rpmbuild` para el `.rpm`.
- Sin telemetría ni llamadas de red, ni en el programa ni en los instaladores.
- Regla 9: nada de lo nuevo nombra al programa de referencia ni a su empresa.
- La puerta de la suite: el workflow de release no corre la suite de tests,
  porque sus tests de validación leen los casos privados de `../Referencias/`,
  que no se publican (regla 9); la suite entera se corre en el PC de
  desarrollo antes de subir la etiqueta, y el número de tests en verde va en
  las notas de la versión.
- Los ejecutables y los instaladores no están firmados.

## UX

La ventana no cambia. Lo que ve quien descarga e instala:

- U4 (convenciones de la plataforma): asistente estándar de Windows, acceso en
  el menú Inicio, entrada en «Aplicaciones instaladas», desinstalación desde
  allí; los `.ogrsb` se abren con doble clic.
- U15 (transparencia): el asistente dice qué modo pide permisos de
  administrador; las notas y el README dicen que no están firmados y qué aviso
  dará SmartScreen.
- Patrones prohibidos: nada marcado por defecto que el usuario no haya pedido
  (el acceso directo en el escritorio va desmarcado).

- En macOS, el Instalador del sistema (bienvenida, licencia, destino); en Linux,
  el gestor de paquetes, la entrada en el menú de aplicaciones y el tipo de
  archivo del escritorio.

Lista de comprobación (se marca al validar):

- [x] El ejecutable del `.zip` se abre en este PC con ventana real («Project 1
  — OGR SupraBlock») y el icono de la spec 020 en la barra de título, en la
  barra de tareas y en el `.exe` (captura del 2026-12-20); pasa `--self-test`
  congelado (`frozen: true`), con los procesos en paralelo y la vista 3D.
- [x] El `.exe` se instala en este PC solo para el usuario actual, sin permisos
  de administrador, en español (Windows en español): `check_installers.py
  --scope user` del 2026-12-20, con el tipo de archivo «Proyecto de OGR
  SupraBlock».
- [x] El `.msi` se instala en este PC solo para el usuario actual; su asistente
  sale en el idioma del formato regional (en este PC, inglés: RF-8), con la
  licencia AGPL y el icono del programa en la franja (captura del
  2026-12-20); con `TRANSFORMS=:3082`, en español.
- [x] Un `.ogrsb` se abre con doble clic en el programa instalado (la
  asociación del sistema abre el `.exe` instalado, en una carpeta con espacios
  y «ñ»), con los dos instaladores.
- [x] Las dos desinstalaciones dejan la carpeta del programa vacía, quitan la
  asociación y dejan los ajustes intactos.
- [x] Las instalaciones para todos los usuarios y el asistente en inglés se
  comprueban en GitHub Actions (Windows en inglés, con permisos de
  administrador): ejecución 50634220604, los dos instaladores en los dos
  modos, en inglés, y en un Windows sin OpenGL 3.2 (RF-20: la vista 3D lo
  dice y el programa no se cierra).

## Casos límite

- El programa está abierto mientras se actualiza o se desinstala: el
  instalador pide cerrarlo.
- Instalado para el usuario actual y luego para todos: dos instalaciones
  distintas, como en cualquier programa de Windows.
- Instalado con el `.exe` y con el `.msi` a la vez: dos entradas; las notas
  dicen que se use uno u otro.
- Una ruta de proyecto con espacios o acentos, abierta con doble clic.
- Un Linux sin escritorio (un servidor, un contenedor): el paquete se instala
  igual; lo que registra el tipo de archivo y el menú se salta si no está.
- Una instalación de `.rpm` sin documentación (`tsflags=nodocs`): la licencia, los
  avisos y el README están también junto al programa.
- La ventana vacía del arranque con un cambio que el título aún no enseña, cuando
  llega un archivo del Finder: no se cierra (se mira el documento, no el título).
- Una etiqueta subida dos veces: la release se rehace con los archivos nuevos.
- Ajustes del usuario: el ejecutable usa los mismos que la instalación con pip
  (no se pisan ni se duplican).
- Interfaz de Windows en español y formato regional en inglés (o al revés): el
  `.exe` sale en el idioma de la interfaz y el `.msi` en el del formato
  regional (RF-8). Para forzarlo en un despliegue:
  `msiexec /i … TRANSFORMS=:3082` (español) o `TRANSFORMS=` (inglés).

## Fuera de alcance

- Mac con Intel y Linux en ARM; una versión portátil para macOS o Linux; tiendas y
  repositorios de paquetes.
- Firmar los ejecutables y los instaladores.
- El servidor MCP y el cálculo por lotes en el ejecutable: siguen instalándose
  con pip (`ogr-suprablock-mcp`, `ogr-suprablock-batch`).
- Actualización automática o aviso de versión nueva; publicar en PyPI.
- Correr la suite de tests en la integración continua.
- Dar OpenGL por software (Mesa) al ejecutable para que dibuje la vista 3D en un
  equipo sin OpenGL 3.2: RF-20 solo evita que se cierre y dice por qué.

## Criterios de finalización

- Todos los RF con su test o su comprobación en verde y la suite entera en
  verde.
- Los dos instaladores compilados, instalados, comprobados y desinstalados en
  este PC para el usuario actual.
- La release v0.1.0 existe en GitHub con los tres archivos y sus notas, y su
  workflow ha comprobado los dos instaladores en los dos modos.
- Cambio del 2026-12-25: el flujo, lanzado a mano sobre la rama del cambio, compila
  y comprueba los seis archivos en verde.

## Dudas abiertas

Ninguna: resueltas por la propietaria el 2026-12-20.
