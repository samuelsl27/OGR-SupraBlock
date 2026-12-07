# Plan 001 — Ventana, proyecto y esqueleto

Sin código. Cada apartado dice qué RF cubre. Spec aprobada el 2026-12-07 (reevaluada ese día).

**Paso 0, dependencias (regla 10).**
- **Duras que faltan:**
  - la etiqueta `v0.1.0` de OGR-CoreBlock (C-001 y C-012 ya están «Hecho»);
  - las dos peticiones del 2026-12-07: `ogr_coreblock.testing` y el buscador de órdenes de OGR-GUI.
- La propietaria decidió seguir el 2026-12-07 (sección «Dependencias» de la spec). Se trabaja contra
  el árbol del núcleo (`--dev-core`), que no vale como evidencia.
- RF-1, RF-2 y RF-28 quedan sin dar por hechos hasta que lleguen sus piezas, y la spec no se cierra
  sin la `v0.1.0` fijada.
- Blandas: ninguna (C-009 pasó a S-004).

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **El modelo es un valor inmutable** (dataclasses congeladas) hecho de **secciones registradas**. Cada sección da su nombre en el fichero, sus valores por defecto, su lectura con validación (ruta del campo y motivo), su escritura, los campos que no entran en la huella y su conversión desde versiones anteriores. La 001 registra la sección `settings`; la 002 añadirá `slope`, la 003 `joints`, etc. | Un diccionario libre: cada spec validaría a su manera y los errores no dirían la ruta. Una clase con todo el modelo: la 001 tendría que conocer el talud y las juntas, que son de la 002 y la 003 (decisión 13). | RF-5, RF-6, RF-9 |
| **Deshacer por instantáneas del modelo inmutable**: el historial guarda pares (nombre, modelo), como OGR FEM2D (`Document` + `Edit`) y OGR Data. Tiene hasta 200 pasos y vuelve a cualquier punto. «Modificado» compara la huella del documento con la guardada. | Órdenes con `do`/`undo` (como `CommandStack` de OGR-Core): cada spec tendría que escribir la inversa de cada edición. Con un modelo inmutable, la instantánea no cuesta y no hay inversas que mantener. Una bandera «sucio», como la ventana de OGR Slip2D, no se entera de que deshacer volvió al estado guardado (decisión 29). | RF-15, RF-18 |
| **Dos huellas SHA-256 del JSON canónico.** La **del modelo** deja fuera las unidades, los nombres, los colores y la visualización (cada sección declara lo suyo) y decide si un resultado está desfasado. La **del documento** lo incluye todo menos los resultados y decide «modificado». | Una sola huella: cambiar de unidades dejaría desfasados los resultados, o no marcaría el proyecto como cambiado (decisión 5). Comparar objetos en memoria: no sirve para los resultados leídos de un fichero. | RF-12, RF-15, RF-19 |
| **Anfitrión del cálculo en `core`.** Un registro de análisis, vacío en la 001. Cada análisis da su clave, su nombre (clave de `tr()`), si puede tardar y su función `compute(modelo) → resultado JSON`. El motor calcula los activos y recoge el error de cada uno por separado. Guarda cada resultado con la huella del modelo y las versiones del programa y de OGR-CoreBlock. | Que cada spec 004–006 conecte su cálculo a la ventana: tres maneras de marcar resultados desfasados y de guardarlos. | RF-12, RF-19, RF-21, RF-27 |
| **El núcleo no escribe textos.** Los avisos y errores son plantillas inglesas con campos, en un catálogo (`core/messages.py`). La API las devuelve en inglés y la ventana las traduce con `tr()`. El test de textos recorre el catálogo (como OGR FEM2D con sus mensajes). | Mensajes en español en el núcleo: el principio 5 de Block lo prohíbe y la API los daría en un idioma fijo. | RF-8, RF-9, RF-21, RF-32 |
| **Fichero.** JSON con `allow_nan=False`, `ensure_ascii=False`, sangría 2 y salto de línea final. Las claves van en el orden fijo en que las escribe el código, para que abrir y guardar dé los mismos bytes. En los resultados, un no finito se escribe `"inf"`, `"-inf"` o `"nan"`. La versión del formato es un entero (empieza en 1), con una conversión por versión. Lo desconocido se rechaza nombrándolo. | `sort_keys`: lo leería peor una persona (las secciones saldrían por orden alfabético, no por el flujo). `jsonschema`: una dependencia nueva para lo que hacen las lecturas de cada sección. Ignorar lo desconocido (OGR Slip2D, OGR Data): pierde datos sin avisar (decisión 26). | RF-6–RF-9 |
| **Guardado atómico**: un temporal en la misma carpeta y `os.replace`. Para RF-11 se recuerda el SHA-256 de los bytes leídos o escritos y, antes de guardar, se compara con lo que hay en disco. | Comparar la fecha de modificación: OneDrive y las copias la cambian sin cambiar el contenido. Un vigilante continuo (`QFileSystemWatcher`): más piezas para un caso que basta comprobar al guardar (decisión 20). | RF-10, RF-11 |
| **La API es un espacio de trabajo con proyectos abiertos y operaciones con nombre** (`project_new`, `project_open`, `project_save`, `project_close`, `project_validate`, `settings_get`, `settings_set`, `compute`, `history`, `undo`, `redo`), que devuelven diccionarios. La ventana llama a esas mismas operaciones. Un inventario dice qué operación usa cada acción del menú y por qué es solo de la interfaz la que no usa ninguna (como el `inventory` de OGR FEM2D). | Que la ventana edite el modelo directamente y la API después: dos caminos que acaban distintos (I-001, RF-31). | RF-35 |
| **Una ventana por proyecto dentro de un proceso.** Un controlador de aplicación (`gui/app.py`) guarda la lista de documentos y ventanas: abre, activa, sale y rehace las ventanas al cambiar de idioma. Los documentos viven fuera de los widgets, así que rehacer una ventana no pierde nada. | Pestañas de documento: dos niveles de pestañas con las de la spec 010 (decisión 9). `QMdiArea`: aspecto ajeno al resto de la suite. | RF-13, RF-16, RF-33 |
| **Una sola instancia con `QLocalServer`/`QLocalSocket`** (QtNetwork, local: tubería con nombre en Windows). El nombre lleva un hash del usuario. El mensaje es una lista JSON de rutas absolutas. Si en 2 s no responde, el proceso nuevo se queda y abre el fichero. | `QSharedMemory` más un fichero de bloqueo: no lleva el mensaje. Un puerto TCP local: es red (regla «sin red») (decisión 19). | RF-13, RF-14 |
| **Idioma sin reiniciar rehaciendo las ventanas**, como OGR Data. Se usa `ogr_ui.i18n.set_language`; el controlador cierra cada ventana sin preguntar y abre otra con el mismo documento, su historial, la geometría de la ventana y la página activa. El cambio espera a que se cierren los diálogos abiertos y a que acabe o se cancele el cálculo. El tema se aplica al momento con `ogr_ui.themes.apply_theme`. | Retraducir widget a widget: obliga a que cada pieza sepa retraducirse y se rompe con cada texto nuevo. Reiniciar: lo descartó la propietaria (decisión 16). | RF-33 |
| **Acciones declaradas en una tabla** (clave, texto inglés, atajo, menú, orden, botón de barra, puerta de habilitación con su motivo). Los menús, la barra de herramientas y el inventario de la API salen de ella. `actions_by_key` sirve a `ogr_ui.testing.menus` y, cuando llegue, al buscador. Los atajos van con `Qt.WindowShortcut` en la ventana, no en un widget, para que no dependan del foco. | Crear cada acción a mano en la ventana: una acción olvidada en un menú es lo que la regla 3 vigila (en OGR Slip2D se publicó un módulo invisible). | RF-17, RF-29–RF-31, RF-34 |
| **Barra de estado**: `ogr_ui.widgets.status_bar.ElidingStatusBar`, con una etiqueta permanente para el estado del cálculo y huecos con nombre que llenan otras specs. | `OgrStatusBar`: es la del dibujo CAD (SNAP, GRID, ORTHO, coordenadas X/Y en 2D) y no sirve aquí. | RF-32 |
| **Ajustes del proyecto**: un diálogo con árbol a la izquierda y páginas apiladas, que salen de un registro de páginas. La 001 registra «Unidades» y «Análisis». Una página sin campos no se muestra. El diálogo edita una copia y al aceptar hace un solo paso de deshacer («Ajustes del proyecto»). | Un diálogo fijo con todas las páginas: cada spec tendría que tocarlo (decisión 15). | RF-23–RF-26 |
| **Los valores por defecto del usuario** se guardan como un JSON de la sección `settings` en `ogr_ui.Preferences` (QSettings, aislable con `OGR_SETTINGS_DIR`). La ventana se lo pasa a `project_new`. La API sin ventana usa los de fábrica salvo que se le pasen otros. | Guardarlos en un fichero propio del programa: otro sitio de ajustes que aislar en los tests (regla 5). | RF-5, RF-26 |
| **Cálculo automático y recientes** como preferencias del usuario en `ogr_ui.Preferences` (claves `auto_compute` y `recent_files`, 8). | En el proyecto: es la forma de trabajar del usuario, no un dato del caso (decisión 5). | RF-17, RF-20 |
| **Segundo plano**: cada análisis dice si puede tardar. Los que sí van con `ogr_ui.background.run_task` (progreso y Cancelar). Los deterministas, en línea. Cancelar deja el resultado anterior marcado como desfasado. | Todo en segundo plano: un diálogo de progreso que parpadea en cada edición rápida (B2 pide < 400 ms en determinista). | RF-22 |
| **Runner provisional sin copia.** `tests/_runner.py` es un envoltorio fino. Si `ogr_coreblock.testing.runner` existe, lo usa. Mientras no existe, y solo con `--dev-core`, carga el `tests/_runner.py` del árbol de OGR-CoreBlock y le pasa `--tests` (ese runner ya admite otra carpeta). El envoltorio dice «--dev-core» antes y después de los totales. La regla 9 hace lo mismo con `violations` y `versioned_files` de `tests/test_rule9.py` del árbol. **Cambio del 2026-12-07 (T30):** OGR-CoreBlock respondió con `ogr_coreblock.testing` (C-001, RF-32 a RF-45). El envoltorio llama a `runner.cli` con la configuración del repositorio; el aviso `DEV CORE` y el rechazo de un núcleo que no es el fijado son del runner común. La regla 9 y la cabecera salen de `ogr_coreblock.testing.rule9` y `.header`. Ya no se lee nada de `tests/` del núcleo. | Copiar `_suite.py` (≈ 700 líneas) y la lista de la regla 9: es lo que la petición quiere evitar (decisión 1). | RF-1, RF-2 |
| **Entorno**: `.venv` con las dependencias que ya declara el núcleo (`numpy`, `scipy`, `matplotlib`, `PySide6`, `pyvista`, `pyvistaqt`, `ogr-gui@v0.2.0`) y `mcp`. El programa se instala con `pip install --no-deps -e .`, porque la etiqueta `v0.1.0` no existe todavía. El núcleo entra solo por `PYTHONPATH` (`--dev-core`). Cuando exista la etiqueta, `pip install -e ".[mcp]"` normal. | Instalar el núcleo en modo editable desde su árbol: `AGENTS.md` lo prohíbe. Instalarlo desde una rama: la regla dice «nunca una rama». | RF-1 |
| **El buscador de órdenes no se escribe aquí.** Llega de OGR-GUI. Mientras tanto no hay entrada «Buscar orden…» (la spec prohíbe entradas «llegará más tarde»). Cuando llegue, se conecta a `actions_by_key` y a los motivos de `disabled_reasons`, y se añade a «Ver» y a la barra. | Escribir uno provisional: sería una copia por adelantado de una pieza común (decisión 36). | RF-28 |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}`. `core` no importa Qt, VTK, `ogr_ui`, `ogr_coreblock.ui`
ni `ogr_coreblock.units`.

- `ogr_suprablock/__init__.py`: la versión (`__version__`), una sola vez.
- `ogr_suprablock/core/project/`:
  - `sections.py`: el registro de secciones y la sección `settings` (clave del sistema de unidades y
    análisis activos). RF-5, RF-6, RF-23.
  - `model.py`: el modelo inmutable y el proyecto por defecto, que reúne los valores por defecto de
    cada sección más los del usuario. RF-5.
  - `fileformat.py`: lectura y escritura del `.ogrsb`, envoltorio y versión, conversiones, no
    finitos, rechazo de lo desconocido con su ruta, escritura canónica y atómica, y huella de los
    bytes. RF-6–RF-11.
  - `fingerprint.py`: las dos huellas. RF-12, RF-15, RF-19.
  - `history.py`: el historial de instantáneas, con nombres, límite e ir a un punto. RF-18.
  - `document.py`: un documento (modelo, historial, ruta, huella guardada, huella del fichero en
    disco y resultados). RF-11, RF-15.
  - `compute.py`: el registro de análisis y el motor. RF-12, RF-19, RF-21, RF-22, RF-27.
- `ogr_suprablock/core/messages.py`: el catálogo de plantillas inglesas. RF-8, RF-9, RF-21, RF-32.
- `ogr_suprablock/api/`:
  - `workspace.py`: los proyectos abiertos y el que ya está abierto por ruta. RF-13.
  - `ops/project.py`, `ops/settings.py`, `ops/compute.py`, `ops/history.py`: las operaciones. RF-35.
  - `units.py`: escribe un valor interno en el sistema del proyecto con `ogr_coreblock.units`, con
    los decimales por defecto de C-012 hasta que la 010 traiga los del usuario. RF-25.
  - `OPERATIONS`: la tabla de operaciones. La 017 la expone por MCP.
- `ogr_suprablock/gui/`:
  - `__main__.py` (en el paquete raíz) y `app.py`: arranque, preferencias, tema e idioma guardados,
    instancia única, ficheros de la línea de órdenes, controlador de ventanas, salida y
    reconstrucción por idioma. RF-5, RF-13, RF-14, RF-16, RF-33.
  - `single_instance.py`: el servidor y el cliente locales. RF-14.
  - `actions.py`: la tabla de acciones, puertas y motivos. RF-17, RF-29, RF-31, RF-34.
  - `main_window.py`: los menús, la barra, la barra de estado, los recientes y las preguntas al
    cerrar. RF-15, RF-17, RF-30–RF-32.
  - `project_settings.py`: el diálogo y el registro de páginas (Unidades y Análisis), y «Por
    defecto…». RF-23–RF-26.
  - `history_dialog.py`: el historial y el desplegable de deshacer. RF-18.
  - `inventory.py`: acción → operación de la API, o motivo de que sea solo de la interfaz. RF-35.
- `ogr_suprablock/i18n/`: `__init__.py` (`spanish()` e `install()`, que registra con
  `ogr_ui.i18n.add_translations` y devuelve las claves que cambiaría, que deben ser ninguna),
  `es_window.py`, `es_project.py` y `es_messages.py`. RF-3, RF-33.
- `ogr_suprablock/mcp_server/`: nada en esta spec (spec 017).
- `tests/`: `_runner.py` (envoltorio), `data/format_v1.ogrsb` y un `test_<área>.py` por área (abajo).
- `pyproject.toml`: licencia en forma SPDX, `setuptools>=77`, y la fijación `v0.1.0` se queda.
- `AGENTS.md`: la tabla de estructura gana `core/project/compute.py` (anfitrión del cálculo) y el
  modo provisional del runner.

## Modelo de datos

El fichero, versión 1 (ejemplo abreviado; los nombres de las claves los fija la primera tarea):

```
{
  "format": "ogrsb",
  "format_version": 1,
  "written_by": {"program": "0.1.0", "ogr_coreblock": "0.1.0"},
  "units": "metric_kpa",
  "model": {
    "settings": {"analyses": {"wedge": true, "planar": true, "toppling": true}}
  },
  "results": {
    "<análisis>": {"model_fingerprint": "…", "program": "…", "ogr_coreblock": "…", "data": {…}}
  }
}
```

- `units` es `UnitSystem.key` de OGR-CoreBlock 012. Todos los valores del modelo van en unidades
  internas.
- Las casillas de `analyses` solo admiten análisis registrados. En la 001, el test registra uno de
  prueba, y la sección acepta las claves de los análisis registrados.
- Compatibilidad: la versión 1 es la primera. Cada spec que añade una sección sube la versión y
  registra su conversión (la sección que falta toma sus valores por defecto) y su fichero de
  ejemplo en `tests/data/`. Un fichero de versión posterior, de otro formato, con una clave
  desconocida o sin una obligatoria se rechaza nombrándola.
- No se guardan el historial, los decimales, las opciones de visualización, el cálculo automático
  ni los recientes.

## Validación numérica

Esta spec no tiene fórmulas propias.

- **Unidades (RF-25):** la conversión y la escritura son de OGR-CoreBlock 012, validada allí contra
  NIST SP 811. Aquí se comprueba que el programa las usa: 15 m se escribe «15.00 m» en métrico y
  «49.21 ft» en imperial (15 / 0,3048 = 49,2126); 26 kN/m³ se escribe «165.51 lbs/ft³» en psf
  (26 / 0,1570874638462 = 165,514). Tolerancia: el texto exacto con los decimales por defecto.
- **Proyecto por defecto (RF-5):** sus datos, contra la captura 001 y las notas de sesión del
  programa de referencia (tabla de la spec). La 001 solo comprueba sus propios ajustes. Cada sección
  la comprueba su spec.
- **Huellas e idempotencia:** abrir y guardar el ejemplo de la versión 1 da los mismos bytes. Es una
  comprobación de identidad, no una instantánea de un número.
- **Los tres FS del proyecto por defecto:** se validan en las specs 004, 005 y 006, no aquí.

## Estrategia de tests

Runner propio, sin pytest; todo con `QT_QPA_PLATFORM=offscreen` y sin diálogos modales que esperen.
El runner común ya bloquea los modales y aísla los ajustes.

- **Esqueleto** (`test_rules.py`, `test_layers.py`):
  - la regla 9 sobre los archivos versionados;
  - la cabecera de dos líneas en `.py` y `.yml`;
  - las capas, nombrando el módulo y la importación, con un módulo de prueba que importa Qt desde
    `core` y debe fallar;
  - que nada nombra `ogr_core`.
- **Fichero** (`test_project_file.py`, sin Qt):
  - ida y vuelta byte a byte;
  - el ejemplo de la versión 1 abre;
  - conversión desde una versión 0 construida en el test, quitando claves como OGR FEM2D;
  - rechazos con su ruta: JSON roto, otro formato, versión 2, clave desconocida, clave que falta,
    no finito en los datos;
  - `"inf"` en los resultados de ida y vuelta;
  - escritura atómica (un fallo provocado deja el fichero anterior);
  - ruta con «ñ»;
  - fichero cambiado en disco.
- **Historial y huellas** (`test_history.py`):
  - 200 pasos y el 201 tira el más viejo;
  - volver al guardado deja el proyecto sin cambios;
  - las unidades cambian la huella del documento y no la del modelo;
  - un historial por documento.
- **Cálculo** (`test_compute.py`, con análisis de prueba registrados solo en el test):
  - recalcula al editar con el cálculo automático;
  - no recalcula sin él;
  - resultados desfasados al abrir con otra huella u otra versión;
  - un análisis que falla no para a los demás;
  - uno desmarcado no se calcula;
  - todos desmarcados se rechaza;
  - uno largo se cancela y deja el anterior desfasado.
- **API** (`test_api.py`):
  - cada operación de la tabla;
  - el mismo resultado por la API que por la ventana;
  - el inventario: toda acción tiene operación o motivo.
- **Unidades** (`test_units.py`): los textos de «Validación numérica» y que cambiar de sistema no
  toca los valores internos.
- **Ventana** (`test_window.py`, offscreen):
  - menús en el orden de RF-31 y sin menús vacíos;
  - `menus.unreachable` y `menus.silent_disabled` vacíos;
  - el menú Archivo completo;
  - «Abrir la carpeta del fichero» deshabilitada con su motivo;
  - recientes (8; uno borrado se quita y se dice);
  - preguntas al cerrar y al salir, con la respuesta simulada sobre el diálogo sin ejecutarlo;
  - un fichero ya abierto activa su ventana;
  - atajos que responden con el foco en otro widget y tras cerrar un diálogo;
  - barra de estado con «Resultados sin calcular» y el error de un análisis;
  - diálogo de ajustes: páginas, una página vacía no se ve, «Por defecto…» guarda y restaura, un
    paso de deshacer por aceptar;
  - desplegable e historial.
- **Instancia única** (`test_single_instance.py`):
  - un servidor y un cliente en el mismo proceso de test pasan rutas;
  - un servidor que no lee hace que el cliente abra por su cuenta en 2 s.
- **Idioma y tema** (`test_i18n.py`):
  - `ogr_ui.testing.texts.counted` y `ghost_exceptions` vacíos;
  - `missing_translations` de las claves de `tr()`, el catálogo de mensajes y las acciones;
  - `install()` no cambia ninguna clave de `ogr_ui`;
  - cambiar a español rehace las ventanas con el mismo documento, el mismo historial y los menús en
    español («Deshacer: Ajustes del proyecto»);
  - el tema oscuro se aplica sin rehacer;
  - los dos se recuerdan en la siguiente sesión (preferencias en `OGR_SETTINGS_DIR`), y el test
    devuelve idioma y tema como los encontró (regla 5).
- **Rendimiento** (declarado como test de tiempos): un proceso nuevo con `QT_QPA_PLATFORM=offscreen`
  y una variable de entorno de prueba que cierra el programa al mostrar la primera ventana tarda
  < 3 s.
- **Regla 7:**
  - Unidades: el número escrito cambia (test de unidades).
  - Casillas de análisis: un análisis desmarcado no se calcula (test de cálculo).
  - Cálculo automático: sin él no se recalcula.
  - «Por defecto…»: un proyecto nuevo sale con el ajuste guardado.

**UX (RF y guía):**
- B1: arranque con el proyecto por defecto.
- B2: recalcula y redibuja la barra de estado.
- B5: estado del cálculo.
- B6: motivos, con `gate` y los tests de menús.
- B7: tabla de acciones, atajos de ventana y test de foco.
- B8: Escape en el diálogo de ajustes cierra solo un editor abierto (prueba con la rejilla de la
  página Análisis).
- B9: deshacer, sin otra instancia.
- B12: unidades.
- 1366×768: el diálogo de ajustes se abre con `ogr_ui.dialog_size.open_at_content_size` y un test
  comprueba que cabe en los dos idiomas.

Textos nuevos en `i18n/es_window.py`, `es_project.py` y `es_messages.py`: menús y acciones, motivos,
barra de estado, diálogos de ajustes, historial, preguntas al cerrar y mensajes del núcleo.

## Riesgos

- **Dependencias que no llegan.**
  - Si `ogr_coreblock.testing` o el buscador de OGR-GUI tardan, la spec se queda sin cerrar con todo
    lo demás hecho. Lo provisional (runner y regla 9 desde el árbol) vale solo con `--dev-core`.
  - El buscador llega por una cadena de tres pasos: OGR-GUI publica, OGR-CoreBlock sube su `[gui]` y
    saca etiqueta, y este programa sube la suya.
- **El runner común registra su corrida en serie en el git de la carpeta de tests.** Con `--tests`
  apuntando a este repositorio debería anotarla aquí: se comprueba en la primera tarea. Si no, se
  avisa a OGR-CoreBlock antes de seguir (regla 6).
- **Instancia única en macOS y Linux** (un socket local huérfano tras un cierre inesperado): el
  servidor borra el nombre viejo antes de escuchar (`QLocalServer.removeServer`). Solo se prueba en
  la CI.
- **Rehacer la ventana al cambiar de idioma** puede dejar referencias Qt colgadas. Se cierra con
  `deleteLater`, como OGR Data, y lo vigilan la limpieza de ventanas del runner y `ogr_ui.gc_guard`.
- **Una sección que aún no existe** (talud, juntas): hasta la 002 y la 003 el proyecto por defecto
  solo tiene ajustes. B1 se cumple del todo cuando llega la última sección del proyecto por defecto.
- **QtNetwork** viene con PySide6: no es una dependencia nueva. No abre puertos y se comprueba en el
  test de la instancia única.
