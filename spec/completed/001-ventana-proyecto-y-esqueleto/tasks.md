# Tareas 001 — Ventana, proyecto y esqueleto

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca
`[x]` al terminarla con la suite en verde. Una tarea cada vez.

Hasta T31 la suite se corrió con el núcleo del árbol (`--dev-core`; decisión de la propietaria del
2026-12-07). Desde T32 (2026-12-08) se corre con la `v0.1.0` instalada:
`$env:QT_QPA_PLATFORM='offscreen'; .venv\Scripts\python tests\_runner.py`.
T31 espera a la etiqueta de OGR-CoreBlock que fije `ogr-gui` `v0.2.1` (sección «Dependencias» de la spec).

## Esqueleto y reglas

- [x] **T1** Entorno y runner provisional — RF-1
  - Hace:
    - crear `.venv` con las dependencias declaradas (plan, «Entorno»);
    - instalar el programa con `pip install --no-deps -e .`;
    - pasar la licencia de `pyproject.toml` a la forma SPDX con `setuptools>=77`;
    - escribir `tests/_runner.py` como envoltorio fino. Usa `ogr_coreblock.testing.runner` si existe. Si no, solo con `--dev-core`, usa el `tests/_runner.py` del árbol de OGR-CoreBlock con `--tests`. Dice «--dev-core» antes y después de los totales;
    - escribir un primer `tests/test_package.py`: `__version__` igual a los metadatos.
  - Tests primero: el envoltorio sin `--dev-core` y sin `ogr_coreblock.testing` termina con código 1 y dice cómo seguir; con `--dev-core` corre y lo dice dos veces.
  - Comprobar que la corrida en serie se anota en el git de **este** repositorio. Si no, avisar antes de seguir (regla 6).
  - Hecho cuando: la suite con `--dev-core` da `Failed: 0` en serie y en paralelo, y aparece el registro de la serie en este `.git`.

- [x] **T2** Regla 9 y cabecera de licencia — RF-2, RF-3
  - Hace:
    - `tests/test_rules.py`: la regla 9 sobre los archivos versionados con `versioned_files`, `violations` y `binary_metadata` del árbol de OGR-CoreBlock (provisional, `--dev-core`);
    - la cabecera de dos líneas en todo `.py` y `.yml` versionado.
  - Tests primero: un archivo temporal con un nombre prohibido (armado a partir de fragmentos) falla y dice su línea; uno con una sola línea de cabecera falla.
  - Hecho cuando: los dos tests están en verde sobre el repositorio y fallan con los archivos de prueba.

- [x] **T3** Paquetes y capas — RF-4
  - Hace: crear `core/`, `core/project/`, `api/`, `api/ops/`, `gui/` e `i18n/` con su cabecera, y escribir `tests/test_layers.py`. Comprueba:
    - que `core` no importa Qt, VTK, `ogr_ui`, `ogr_coreblock.ui`, `ogr_coreblock.units`, `mcp` ni capas superiores;
    - que `api` no importa Qt, VTK, `ogr_ui`, `ogr_coreblock.ui`, `mcp`, `gui` ni `mcp_server`;
    - que ningún módulo nombra `ogr_core`;
    - mirando el código y `sys.modules`.
  - Tests primero: un módulo de prueba en una carpeta temporal que importa PySide6 desde `core` falla, nombrando el módulo y la importación.
  - Hecho cuando: `test_layers` está en verde y falla con el módulo de prueba.

## Proyecto y fichero (sin Qt)

- [x] **T4** Catálogo de mensajes y sección de ajustes — RF-6, RF-9, RF-23, RF-24
  - Hace:
    - `core/messages.py`: plantillas inglesas con campos;
    - `core/project/sections.py`: registro de secciones;
    - la sección `settings`: clave del sistema de unidades y análisis activos, con lectura que valida y nombra la ruta del campo, escritura, valores por defecto y campos fuera de la huella;
    - todos los análisis desmarcados se rechazan.
  - Tests primero: los valores por defecto (`metric_kpa`; todos los análisis registrados, activos); un sistema desconocido, un análisis no registrado y todos desmarcados se rechazan con la ruta y el motivo.
  - Hecho cuando: `test_sections` está en verde.

- [x] **T5** Fichero `.ogrsb` versión 1 — RF-6, RF-7
  - Hace: `core/project/model.py` (modelo inmutable y proyecto por defecto) y `fileformat.py`.
    - Escritura: envoltorio con formato, versión, `written_by`, `units`, `model` y `results`; `allow_nan=False`, `ensure_ascii=False`, sangría 2 y salto de línea final.
    - Lectura.
    - `"inf"`, `"-inf"` y `"nan"` en los resultados.
    - `tests/data/format_v1.ogrsb`.
  - Tests primero:
    - abrir y guardar el ejemplo da los mismos bytes;
    - el ejemplo abre;
    - un FS infinito en los resultados va y vuelve;
    - el fichero escrito es JSON estricto (`json.loads` con `parse_constant` que rechaza `NaN` e `Infinity`).
  - Hecho cuando: `test_project_file` (ida y vuelta, ejemplo, no finitos) está en verde.

- [x] **T6** Rechazos y conversión de versiones — RF-8, RF-9
  - Hace: la cadena de conversiones por versión y los rechazos: JSON roto, otro formato, versión posterior, clave desconocida, clave que falta, no finito en los datos. Cada uno con la ruta del campo y una plantilla del catálogo.
  - Tests primero:
    - uno por rechazo, comprobando la ruta y el motivo;
    - una versión 0 construida en el test (quitando claves, como OGR FEM2D) se convierte a la 1 con los valores por defecto y lo dice en el resultado de la lectura, sin reescribir el fichero.
  - Hecho cuando: `test_project_file` (rechazos y conversión) está en verde.

- [x] **T7** Guardado atómico y fichero cambiado en disco — RF-10, RF-11
  - Hace: escritura con un temporal en la misma carpeta y `os.replace`; el SHA-256 de los bytes leídos o escritos; la comprobación antes de guardar.
  - Tests primero:
    - un fallo provocado a mitad de escribir deja el fichero anterior intacto y sin temporales;
    - una ruta con «ñ» y espacios va y vuelve;
    - cambiar el fichero por fuera hace que guardar devuelva «cambiado en disco» en lugar de escribir;
    - una carpeta sin permiso da su error.
  - Hecho cuando: `test_project_file` (guardado) está en verde.

- [x] **T8** Huellas e historial — RF-15, RF-18, RF-19
  - Hace:
    - `fingerprint.py`: la huella del modelo sin unidades, nombres, colores ni visualización, y la del documento;
    - `history.py`: instantáneas con nombre, 200 pasos, ir a un punto, deshacer y rehacer;
    - `document.py`: «modificado» comparando la huella del documento con la guardada.
  - Tests primero:
    - el paso 201 tira el más viejo;
    - deshacer hasta el estado guardado deja el proyecto sin cambios;
    - cambiar las unidades cambia la huella del documento y no la del modelo;
    - ir a un punto del historial y rehacer desde él;
    - dos documentos con historiales independientes.
  - Hecho cuando: `test_history` está en verde.

- [x] **T9** Anfitrión del cálculo — RF-12, RF-19, RF-21, RF-22, RF-27
  - Hace: `core/project/compute.py`:
    - registro de análisis y motor que calcula los activos;
    - error por análisis sin parar a los demás;
    - resultado con huella y versiones;
    - desfasado si no coinciden;
    - señal de cancelación para los largos (el resultado anterior queda desfasado).
  - Tests primero, con análisis de prueba registrados solo en el test (y quitados al acabar, regla 5):
    - un análisis desmarcado no se calcula;
    - uno que lanza un error deja el suyo con el error y los otros calculados;
    - un resultado con otra huella, otra versión del programa u otra del núcleo sale desfasado;
    - uno largo cancelado deja el anterior desfasado.
  - Hecho cuando: `test_compute` está en verde.

## API

- [x] **T10** Espacio de trabajo y operaciones — RF-5, RF-12, RF-13, RF-26, RF-35
  - Hace: `api/workspace.py` y `api/ops/` con `project_new` (con valores por defecto del usuario opcionales), `project_open`, `project_save`, `project_close`, `project_validate`, `settings_get`, `settings_set`, `compute`, `history`, `undo` y `redo`; la tabla `OPERATIONS`.
    - Con el cálculo automático (parámetro de la API) cada edición recalcula; sin él, los resultados quedan desfasados.
  - Tests primero:
    - cada operación;
    - abrir un fichero ya abierto devuelve el mismo proyecto;
    - abrir un fichero con resultados de otra huella los marca desfasados y los recalcula con cálculo automático, o no sin él;
    - `project_new` con valores por defecto del usuario los usa, sin tocar los datos del modelo.
  - Hecho cuando: `test_api` está en verde.

- [x] **T11** Unidades en la frontera — RF-25
  - Hace: `api/units.py` escribe un valor interno en el sistema del proyecto con `ogr_coreblock.units` y los decimales por defecto de C-012.
  - Tests primero:
    - 15 m → «15.00 m» en métrico y «49.21 ft» en imperial;
    - 26 kN/m³ → «165.51 lbs/ft³» en psf;
    - cambiar el sistema con `settings_set` no toca ningún valor interno, se deshace y no deja desfasados los resultados.
  - Hecho cuando: `test_units` está en verde.

## Interfaz

- [x] **T12** Base de idiomas — RF-3
  - Hace: `i18n/__init__.py` (`spanish()` e `install()` con `ogr_ui.i18n.add_translations`) y `es_messages.py` con el español del catálogo de mensajes; `tests/test_i18n.py` con `ogr_ui.testing.texts` (`counted`, `ghost_exceptions`, `missing_translations`).
  - Tests primero: una plantilla nueva del catálogo sin su español hace fallar el test; `install()` no cambia ninguna clave de `ogr_ui`.
  - Hecho cuando: `test_i18n` está en verde con el catálogo completo.

- [x] **T13** Tabla de acciones — RF-29, RF-31, RF-34
  - Hace: `gui/actions.py`: clave, texto inglés, atajo, menú, orden, botón de barra y puerta con su motivo (`disabled_reasons.gate`), con atajos de ventana.
  - Tests primero:
    - toda acción tiene menú;
    - una puerta cerrada pone el motivo como pista de estado;
    - el orden de menús es el de RF-31 y no hay ningún menú sin entradas.
  - Hecho cuando: `test_actions` está en verde.

- [x] **T14** Ventana principal y arranque — RF-3, RF-5, RF-30, RF-31
  - Hace:
    - `ogr_suprablock/__main__.py` y `gui/app.py`: aplicación, tema e idioma guardados, controlador de ventanas;
    - `gui/main_window.py`: menús y barra de herramientas desde la tabla, `ElidingStatusBar`, título con el nombre del proyecto y su marca de cambios;
    - el arranque abre el proyecto por defecto.
  - Tests primero (offscreen):
    - la ventana se abre con el proyecto por defecto;
    - `menus.unreachable` y `menus.silent_disabled` están vacíos;
    - los menús de esta spec son Archivo, Editar, Ver, Análisis, Ventana y Ayuda;
    - «Acerca de» da las versiones del programa, de OGR-CoreBlock y de OGR-GUI.
  - Hecho cuando: `test_window` (arranque y menús) está en verde.

- [x] **T15** Menú Archivo — RF-9, RF-10, RF-11, RF-17
  - Hace: Nuevo, Abrir…, Guardar, Guardar como…, Cerrar, Abrir la carpeta del fichero y Salir por la API, con `ogr_ui.file_folders`. Los errores de lectura se dicen sin tocar los proyectos abiertos; el fallo al guardar ofrece «Guardar como»; un fichero cambiado en disco pregunta sobrescribir, guardar como o cancelar.
  - Tests primero:
    - «Abrir la carpeta del fichero» está deshabilitada con su motivo en un proyecto sin guardar;
    - abrir un fichero roto deja los otros abiertos y dice el campo;
    - el diálogo de fichero cambiado se contesta simulando la respuesta, sin ejecutarlo modal.
  - Hecho cuando: `test_window` (Archivo) está en verde.

- [x] **T16** Recientes — RF-17
  - Hace: «Abrir reciente» con los 8 últimos en `ogr_ui.Preferences` (`recent_files`); un fichero que ya no existe se quita y se dice en la barra de estado.
  - Tests primero:
    - el noveno tira el más viejo;
    - un reciente borrado se quita y se dice;
    - los recientes están en `OGR_SETTINGS_DIR`, no en los ajustes del usuario.
  - Hecho cuando: `test_window` (recientes) está en verde.

- [x] **T17** Varios proyectos, cerrar y salir — RF-13, RF-15, RF-16
  - Hace:
    - una ventana por proyecto en el controlador;
    - un fichero ya abierto activa su ventana;
    - «Ventana» lista los proyectos abiertos;
    - al cerrar con cambios se pregunta Guardar, No guardar o Cancelar;
    - al salir se cancela el cálculo y se pregunta proyecto a proyecto (Cancelar detiene la salida).
  - Tests primero:
    - abrir el mismo fichero dos veces deja una ventana;
    - cerrar con un cambio de visualización no pregunta;
    - cerrar tras deshacer hasta el guardado no pregunta;
    - salir con dos proyectos cambiados y Cancelar en el segundo deja los dos abiertos.
  - Hecho cuando: `test_window` (proyectos) está en verde.

- [x] **T18** Instancia única — RF-14
  - Hace: `gui/single_instance.py` con `QLocalServer` y `QLocalSocket`; el nombre lleva un hash del usuario; mensaje JSON de rutas; espera de 2 s; `removeServer` del nombre viejo; ficheros de la línea de órdenes.
  - Tests primero:
    - un servidor y un cliente del mismo test se pasan dos rutas y el servidor las abre;
    - con un servidor que no lee, el cliente devuelve «abrir aquí» antes de 2,5 s;
    - el test de capas sigue sin red (no se abre ningún socket TCP).
  - Hecho cuando: `test_single_instance` está en verde.

- [x] **T19** Deshacer en la ventana — RF-18
  - Hace:
    - «Deshacer» y «Rehacer» (Ctrl+Z, Ctrl+Y) con el nombre del paso («Deshacer: Ajustes del proyecto»);
    - el desplegable de historial junto a Deshacer;
    - «Editar > Historial…», no modal, para volver a un punto.
  - Tests primero:
    - el texto de la acción lleva el nombre del paso;
    - elegir un punto del desplegable vuelve a él;
    - sin pasos, Deshacer está deshabilitado con su motivo.
  - Hecho cuando: `test_window` (deshacer) está en verde.

- [x] **T20** Cálculo en la ventana y barra de estado — RF-19, RF-20, RF-21, RF-22, RF-32
  - Hace:
    - «Análisis > Cálculo automático» (casilla, preferencia `auto_compute`, marcada por defecto) y «Calcular» (F9);
    - la barra de estado con «Listo», «Calculando…», «Resultados sin calcular» y el error de un análisis;
    - los análisis largos con `ogr_ui.background.run_task` y Cancelar;
    - los huecos con nombre para otras specs.
  - Tests primero, con análisis de prueba:
    - sin cálculo automático, editar deja «Resultados sin calcular» y F9 calcula;
    - al volver a marcarlo, recalcula lo desfasado;
    - un error se dice en la barra;
    - uno largo cancelado deja el anterior desfasado.
  - Hecho cuando: `test_window` (cálculo) está en verde.

- [x] **T21** Diálogo de ajustes del proyecto — RF-23, RF-24, RF-25, RF-27
  - Hace: `gui/project_settings.py`:
    - árbol de páginas desde un registro, sin mostrar las páginas sin campos;
    - página Unidades: los seis sistemas con su lista de unidades;
    - página Análisis: una casilla por análisis registrado, y no acepta si están todos desmarcados;
    - un paso de deshacer al aceptar;
    - se abre con `open_at_content_size`;
    - un análisis desmarcado dice «Análisis desactivado en los ajustes del proyecto» en la barra de estado.
  - Tests primero:
    - sin análisis registrados no hay página Análisis;
    - con dos de prueba, desmarcar los dos no deja aceptar y lo dice;
    - cambiar a imperial cambia el texto escrito;
    - aceptar hace un paso de deshacer;
    - Escape en un editor de la página cierra solo el editor;
    - el diálogo cabe en 1366×768 en inglés y en español.
  - Hecho cuando: `test_project_settings` está en verde.

- [x] **T22** «Por defecto…» — RF-5, RF-26
  - Hace: «Hacer de estos los valores por defecto» (JSON de la sección en `ogr_ui.Preferences`) y «Restaurar los de fábrica» (los pone en el diálogo y olvida los del usuario); «Nuevo» y el arranque los usan.
  - Tests primero:
    - guardar imperial como defecto hace que un proyecto nuevo salga en imperial;
    - restaurar vuelve a `metric_kpa` y olvida lo guardado;
    - el test devuelve las preferencias como estaban (regla 5).
  - Hecho cuando: `test_project_settings` (por defecto) está en verde.

- [x] **T23** Órdenes sin depender del foco — RF-34
  - Hace: revisar que cada atajo de la tabla es de ventana y responde tras cerrar un diálogo.
  - Tests primero: con el foco en un widget hijo y justo después de cerrar el diálogo de ajustes, Ctrl+S, Ctrl+Z, F9 y Ctrl+N actúan.
  - Hecho cuando: `test_window` (foco) está en verde.

- [x] **T24** Idioma y tema sin reiniciar — RF-33
  - Hace:
    - «Archivo > Preferencias…» con `PreferencesDialog`;
    - el tema se aplica al momento;
    - el idioma rehace cada ventana con su documento, su historial, su geometría y su página activa;
    - el cambio espera a que se cierre un diálogo abierto o acabe el cálculo;
    - los dos se guardan en `ogr_ui.Preferences`.
  - Tests primero:
    - cambiar a español rehace la ventana con el mismo documento y el mismo historial y los menús en español;
    - el tema oscuro se aplica sin rehacer;
    - una sesión nueva arranca en español y en oscuro;
    - el test deja idioma y tema como estaban.
  - Hecho cuando: `test_i18n` (cambio en vivo) está en verde.

- [x] **T25** Textos en español completos — RF-3
  - Hace: `es_window.py` y `es_project.py` con todos los textos de menús, acciones, motivos, diálogos, barra de estado y preguntas; `identical_translations` con su lista de excepciones justificada.
  - Tests primero: `missing_translations` de las claves de `tr()`, de las acciones y del catálogo, vacío; una sesión en español muestra «Deshacer: Ajustes del proyecto».
  - Hecho cuando: `test_i18n` (español completo) está en verde.

- [x] **T26** Inventario de la API — RF-35
  - Hace: `gui/inventory.py`: cada acción, la operación de la API que usa o por qué es solo de la interfaz.
  - Tests primero:
    - toda acción está en el inventario;
    - toda operación citada existe en `OPERATIONS`;
    - ningún motivo de «solo de la interfaz» está vacío;
    - la misma edición por la API y por la ventana da el mismo documento.
  - Hecho cuando: `test_api` (inventario) está en verde.

- [x] **T27** Rendimiento del arranque — RNF
  - Hace: un test de tiempos declarado: un proceso nuevo, offscreen, con una variable de entorno de prueba que cierra el programa al mostrar la primera ventana.
  - Tests primero: el propio test, que mide < 3 s.
  - Hecho cuando: el test de tiempos está en verde en la fase final del runner.

- [x] **T28** Documentación del repositorio — RF-1
  - Hace:
    - `AGENTS.md`: la estructura con `core/project/compute.py`, el modo provisional del runner y los comandos con `--dev-core`;
    - `tests/README.md`;
    - `README.md` y `README.es.md`: cómo arrancar.
  - Hecho cuando: los comandos de `AGENTS.md` funcionan tal como están escritos y la suite está en verde.

- [x] **T29** Demostración manual — RF-5, RF-13–RF-18, RF-33
  - Hace: recorrer nuevo → ajustes → guardar → abrir otro → deshacer, y abrir un fichero desde el explorador con el programa abierto, en los dos idiomas y los dos temas, a 1366×768, con capturas para la propietaria.
  - Hecho cuando: las capturas están en el informe de la tarea y la propietaria las ha visto.
  - 2026-12-07: capturas de la ventana, el menú Archivo, los ajustes del proyecto y el historial en
    inglés y español, tema claro y oscuro, a 1366×728, hechas sin pantalla (fuera del repositorio,
    en la carpeta temporal de la sesión), y el programa abierto en el escritorio con un segundo
    lanzamiento que le pasó un `.ogrsb` al proceso abierto (RF-14) en 0,5 s.
  - 2026-12-07, propietaria: probó los menús y la interfaz en su escritorio («funciona bien») y dio
    por buenas las capturas.

## Esperan a las piezas pedidas y a la etiqueta

- [x] **T30** Runner y regla 9 desde `ogr_coreblock.testing` — RF-1, RF-2
  - Hace: cuando OGR-CoreBlock responda a la petición, `tests/_runner.py` y `test_rules.py` usan el paquete y se quita la carga desde el árbol.
  - Hecho cuando: la suite está en verde sin leer nada de `tests/` de OGR-CoreBlock.
  - Hecho el 2026-12-07, con la respuesta de OGR-CoreBlock (C-001, RF-32 a RF-45, rama `spec-001-testing`):
    - `tests/_runner.py` llama a `runner.cli` con `own`, `shared`, `pinned` (leído de `pyproject.toml`) y `label="ogr-suprablock"`; el aviso propio de `--dev-core` se quita, porque lo da el runner común (`DEV CORE`);
    - `_shared.rule9()` importa `ogr_coreblock.testing.rule9` sin vía de reserva, y la cabecera sale de `ogr_coreblock.testing.header`;
    - tests: con `--dev-core` corre y dice `DEV CORE` antes y después de los totales; sin él, un núcleo que no es el fijado no corre (código 2);
    - suite con `--dev-core`: 88 pasados, 0 fallos, en serie y en paralelo; el registro de la serie es ahora `ogr-suprablock-serial-run.json`.
  - Contra el árbol del núcleo, no la etiqueta: RF-1 y RF-2 no cuentan como hechos hasta T32 (hecha el 2026-12-08).

- [x] **T31** Buscador de órdenes — RF-28, RF-29
  - Hace: cuando llegue de OGR-GUI por el `[gui]` de OGR-CoreBlock:
    - conectarlo a la tabla de acciones y a los motivos;
    - «Ver > Buscar orden…» y Ctrl+K;
    - un botón en la barra.
  - Tests primero:
    - encuentra «calculo» → «Calcular» en español y «compute» en inglés;
    - un reciente aparece;
    - una deshabilitada sale con su motivo y no se ejecuta;
    - Escape cierra solo el buscador;
    - responde tras cerrar un diálogo.
  - Hecho cuando: `test_command_search` está en verde.
  - Hecho el 2026-12-08, con OGR-CoreBlock `v0.1.1` fijada (su `[gui]` trae OGR-GUI `v0.2.1`, en un commit propio):
    - la acción es la de `ogr_ui.command_search.install(window)`; la tabla de acciones la declara (`common=True`) para que menús, barra e inventario la traten como a las demás;
    - «Ver > Buscar orden...», Ctrl+K como atajo de ventana, y el último botón de la barra (orden de RF-30 en `TOOLBAR`);
    - cada acción propia lleva su clave inglesa (`tr_key`), así que se encuentra en inglés con la interfaz en español;
    - `test_command_search.py`: está en Ver y en la barra con Ctrl+K y ninguna otra acción lo usa; «calculo» → «Calcular» en español y «compute» en inglés; «Calcular» deshabilitada sale con su motivo y no se ejecuta; un reciente aparece (y el proyecto abierto, en Ventana); una orden habilitada se ejecuta; Escape cierra solo el buscador y devuelve el foco; Ctrl+K responde después de cerrar un diálogo;
    - suite: 94 pasados, 0 fallos, 1 omitido (el de T32), en serie y en paralelo.
  - El texto de RF-28 lleva tres puntos, como la pieza de OGR-GUI (decisión de la propietaria del 2026-12-08, en la spec).

- [x] **T32** Fijar la `v0.1.0` de OGR-CoreBlock — RF-1
  - Hace: cuando exista la etiqueta (con lo de T30 y T31 dentro, o la que lo traiga), `pip install -e ".[mcp]"` normal, la suite sin `--dev-core`, y avisar a OGR-CoreBlock para su `docs/consumidores.md`.
  - Hecho cuando: la suite está en verde sin `--dev-core` y la fila de consumidores está pedida.
  - Hecho el 2026-12-08:
    - la `v0.1.0` existe (`5f81f42`) y trae lo de T30, pero no lo de T31: su `[gui]` fija `ogr-gui` `v0.2.0` y el buscador llega en la `v0.2.1`;
    - `pip install -e ".[mcp]"` normal, sin `--no-deps` (`ogr-coreblock` 0.1.0 y `ogr-gui` 0.2.0 desde sus etiquetas; `pip check` limpio);
    - suite sin `--dev-core` ni `PYTHONPATH`: 87 pasados, 0 fallos, 1 omitido, en serie y en paralelo. El omitido es el test de que el runner rechaza un núcleo distinto del fijado, que no aplica cuando el núcleo es el fijado;
    - la fila de `docs/consumidores.md` ya la escribió OGR-CoreBlock al etiquetar (`v0.1.0`, suite en verde);
    - se quita de `AGENTS.md`, `pyproject.toml` y `tests/` el modo provisional «sin etiqueta».
  - Lo que queda: T31 sube la fijación a la etiqueta de OGR-CoreBlock que fije `ogr-gui` `v0.2.1`.

- [x] **T33** Validación final — todos los RF
  - Hecho cuando:
    - cada RF tiene su test en verde;
    - la lista UX de la spec está marcada;
    - la suite entera pasa con la etiqueta fijada (no con `--dev-core`).
  - Validación del 2026-12-08 (`/sdd-validate`): **completa**. La primera pasada dio «incompleta», por las cuatro cosas de abajo; quedaron resueltas el mismo día.
    - Suite con la `v0.1.1` fijada: 96 pasados, 0 fallos, 1 omitido, en serie y en paralelo. Se añadieron dos tests de cosas que ya estaban hechas pero que nada comprobaba: RF-8 en la ventana, y RF-30 y RF-32 en la barra de estado («Computing…» y los huecos).
    - Lista UX marcada sobre capturas en inglés y español, temas claro y oscuro, a 1366×768.
    - Lo que faltaba (la propietaria dio el OK a todo el 2026-12-08):
      1. RF-16, **corregido**: salir cancela primero los cálculos en marcha de cualquier ventana y vuelve a salir cuando han terminado, y entonces pregunta proyecto a proyecto (`test_exit_cancels_the_calculation_running_in_another_window_then_asks`).
      2. RF-28, **decidido**: el texto lleva tres puntos, como la pieza de OGR-GUI.
      3. La demostración manual de los criterios de finalización: **hecha por la propietaria** («ok con todo», 2026-12-08): nuevo → ajustes → guardar → abrir otro → deshacer, abrir desde el explorador con el programa abierto y Ctrl+K, en los dos idiomas y los dos temas.
      4. Caso límite del idioma, **corregido**: una ventana con un diálogo abierto o un cálculo en marcha se rehace al cerrar el diálogo o al terminar el cálculo (`test_a_new_language_waits_for_an_open_dialog_and_a_running_calculation`).
    - Suite: 98 pasados, 0 fallos, 1 omitido, en serie y en paralelo (cuatro corridas seguidas).

## Cambio del 2026-12-25 (decisión 47; «Acerca de»)

- [ ] **T34** «Acerca de OGR SupraBlock» como el de OGR InfraBlock (`tests/test_about.py`) — RF-31
  - Hecho cuando: el diálogo dice sus datos en los dos idiomas, con el icono de la aplicación o sin él; el enlace pasa por
    una sola función, que los tests sustituyen, y la barra de estado dice la dirección; los textos se leen a 4,5:1 en los
    dos temas, también si el tema cambia con el diálogo abierto; comparado en capturas con los otros dos.

## Cobertura

| RF | Tareas |
|---|---|
| RF-1 | T1, T28, T30, T32 |
| RF-2 | T2, T30 |
| RF-3 | T2, T12, T14, T25 |
| RF-4 | T3 |
| RF-5 | T10, T14, T22 |
| RF-6 | T4, T5 |
| RF-7 | T5 |
| RF-8 | T6 |
| RF-9 | T4, T6, T15 |
| RF-10, RF-11 | T7, T15 |
| RF-12 | T9, T10 |
| RF-13 | T10, T17 |
| RF-14 | T18 |
| RF-15 | T8, T17 |
| RF-16 | T17 |
| RF-17 | T15, T16 |
| RF-18 | T8, T19 |
| RF-19 | T8, T9, T20 |
| RF-20 | T20 |
| RF-21, RF-22 | T9, T20 |
| RF-23, RF-24 | T4, T21 |
| RF-25 | T11, T21 |
| RF-26 | T10, T22 |
| RF-27 | T9, T21 |
| RF-28 | T31 |
| RF-29 | T13, T31 |
| RF-30 | T14 |
| RF-31 | T13, T14, T34 |
| RF-32 | T20 |
| RF-33 | T24 |
| RF-34 | T13, T23 |
| RF-35 | T10, T26 |
