# Plan 017 — API, servidor MCP y cálculo por lotes

Sin código. Cada apartado dice qué RF cubre. Spec aprobada el 2026-12-13 tras la reevaluación (la propietaria pidió
seguir hasta completarla); dependencias duras comprobadas ese día (spec, «Dependencias»: S-001, S-004, S-005 y S-006
hechas; nada de OGR-CoreBlock más allá de la `v0.1.5` fijada).

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Catálogo de operaciones** (`api/catalog.py`): clase (`read`, `edit`, `history`, `compute`, `file`, `project`), ejemplo de cada operación en un recorrido sobre el proyecto por defecto, las largas, las destructivas, la descripción de los parámetros comunes, los que son rutas y los ocultos. Un test recorre todos los ejemplos. | Ejemplos en los docstrings: no se podrían ejecutar ni comprobar. | RF-2, RF-5, RNF |
| **`call` sin excepciones sin tratar**: liga los argumentos con la firma (`api.argument_unknown`, `api.argument_missing`) y envuelve lo inesperado en `api.internal`; `api/errors.py` da `{code, message, field, value, reason}`. | Dejarlo a cada operación: 86 sitios, y uno olvidado sería una excepción sin tratar. | RF-3 |
| **`units_convert`** con OGR-CoreBlock 012 (`api/units.py`), de internas a un sistema y al revés. | Un parámetro `units` en cada operación: cambia 86 firmas y la spec pide que la conversión se pida aparte. | RF-4 |
| **Fachada de Python** `api/client.py` (`Api`): métodos por nombre, `help`, errores como `ClientError` con `info`. | Que el programador use `call(ws, "op", …)`: funciona, pero no se descubre ni se autocompleta. | RF-1, H1 |
| **Herramientas MCP generadas** (`mcp_server/server.py`): por cada operación, una función con su firma sin el espacio de trabajo ni los ocultos, `project_id` opcional, los tipos reales (`typing.get_type_hints`) y `Annotated[..., Field(description)]`; `MCPServer.add_tool`. | A mano, como OGR Data: 86 herramientas que se separan de la API. | RF-4, RF-7 |
| **Carpeta de trabajo** en el servidor: cada parámetro de ruta, resuelto desde ella y comprobado dentro (`Path.resolve` + `is_relative_to`), antes de llamar a nadie. | Comprobarlo en la API: la ventana y los scripts no tienen carpeta de trabajo. | RF-9 |
| **Trabajos** (`api/jobs.py`): hilo por trabajo, estado, avance, resultado o error, cancelación por bandera; espera corta (2 s). Un cerrojo ordena las llamadas sobre los proyectos propios. | `asyncio` del SDK: el cálculo es síncrono y el SDK no debe bloquearse. | RF-10 |
| **Canal con la ventana** (`api/bridge.py`): `multiprocessing.connection` (tubería con nombre / socket Unix, clave HMAC), mensajes JSON `{op, kwargs}` → `{ok, result}` / `{ok: false, error}`; fichero de descubrimiento en la carpeta de ajustes (`OGR_SETTINGS_DIR` en los tests); `Router`: a la ventana si responde, si no al espacio propio. | TCP local con testigo (OGR Slip2D): abre un puerto. Ampliar el `QLocalServer` de la instancia única: el servidor no puede importar Qt. | RF-8, RF-11 |
| **Lado de la ventana** (`gui/agent_bridge.py`): el canal en su hilo; cada petición a una cola y una señal al hilo de la ventana, que las atiende de una en una con `call` y luego abre, cierra o refresca la ventana del proyecto; `cancel`, al momento. Lo arranca `__main__`, no el controlador (los tests no abren canales sin pedirlo). | Atender en el hilo del canal: tocaría el documento de la ventana desde otro hilo. | RF-5, RF-8 |
| **Lote** (`api/ops/batch.py`): espacio de trabajo propio, `project_open` → `compute(everything)` → `results_table(columns="all", filtered=False)` por rotura activa → libro o CSV por secciones; resumen; `cancelled` y `progress` por fichero; `tr` para el idioma de la ventana. | Calcular sobre los proyectos abiertos: cambiaría su estado y su historial. | RF-12 a RF-17 |
| **Libro de varias hojas** en `api/export.py` (`workbook_bytes`), y CSV por secciones. | `openpyxl`: una dependencia para escribir celdas. | RF-13 |
| **Línea de órdenes** `api/batch_cli.py` (`ogr-suprablock-batch`) y `python -m ogr_suprablock --batch`, que la llama antes de importar Qt. | Solo dentro de la ventana: no se puede programar ni lanzar en un servidor. | RF-18 |
| **Diálogo del lote** (`gui/batch_dialog.py`), no modal; el cálculo con `run_task` (avance y Cancelar); las rutas por `questions`. | Modal: un test no puede contestarlo (AGENTS.md). | RF-12, RF-16, UX |
| **Órdenes de consola** en `pyproject.toml`: `ogr-suprablock-mcp` y `ogr-suprablock-batch`. | Solo `python -m`: un cliente MCP pide una orden. | RF-7, RF-18 |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}` (el núcleo no importa Qt):

- `ogr_suprablock/core/messages.py` — `api.argument_unknown`, `api.argument_missing`, `api.internal`,
  `api.project_needed`, `units.unknown`, `batch.*`, `job.unknown`, `mcp.outside_workdir`.
- `ogr_suprablock/api/catalog.py`, `errors.py`, `bridge.py`, `jobs.py`, `client.py`, `batch_cli.py` — nuevos.
- `ogr_suprablock/api/ops/__init__.py` (`call`, operaciones nuevas), `project.py` (`project_list`), `units.py`
  (`units_convert`), `batch.py` — nuevos o cambiados; docstrings de `undo`, `redo`, `toppling_blocks_export`.
- `ogr_suprablock/api/export.py` — `workbook_bytes`, `csv_sections_bytes`.
- `ogr_suprablock/mcp_server/__init__.py`, `__main__.py`, `cli.py`, `server.py`, `guide.py` — nuevos.
- `ogr_suprablock/gui/agent_bridge.py`, `batch_dialog.py` — nuevos; `actions.py`, `inventory.py`, `main_window.py`
  (`do_batch_compute`, `cancel_calculation`), `questions.py` (proyectos y carpeta), `__main__.py` (canal y `--batch`).
- `ogr_suprablock/i18n/es_batch.py` — nuevo (y registro).
- `pyproject.toml` — las dos órdenes.

## Modelo de datos

Ninguna parte nueva del proyecto: el formato sigue en 16.

- **Mensaje del canal**: petición `{"op", "kwargs"}`, `{"cancel": project_id | null}` o `{"hello": 1}`; respuesta
  `{"ok": true, "result"}` / `{"ok": false, "error": {"said", "path"}}`; bytes como `{"__bytes__": base64}`.
- **Descubrimiento**: `<ajustes>/ogr-suprablock-bridge.json` = `{protocol, address, family, authkey (hex), pid,
  version, title}`.
- **Resultado de `batch_run`**: `{output_folder, summary, kind, cancelled, projects: [{name, path, state, state_text,
  results, analysis_type, failures: {wedge|planar|toppling: {min_fs, critical, probability_of_failure, blocks,
  reason}}, warnings, reason}]}`.

## Validación numérica

- **Externa** (regla 1): el tutorial 7 del programa de referencia. Deterministas (tutoriales 1, 3 y 4): cada columna de
  su fichero frente a la nuestra a 1e-6 relativo, filas por sus juntas, con las excepciones de la decisión 29.
  Probabilísticos (tutoriales 5 y 6, 500 muestras de Monte Carlo): probabilidad de rotura dentro de 3 errores típicos
  binomiales combinados, y K-S al 0,01 del FS de la plana del 5.
- **Igualdad** (RNF a): proyecto por defecto y tutorial 1 por la API, la ventana, el MCP y el fichero del lote.

## Estrategia de tests

- `test_api_catalog.py`: docstrings, clase y ejemplo de cada operación; el recorrido (un paso por `edit`, nada por
  `read`); errores (`api.argument_*`, `api.internal`, campo y valor); `project_list`, `units_convert`; la fachada.
- `test_export_workbook.py`: libro de varias hojas leído con `zipfile` y su XML (sin dependencias), CSV por
  secciones.
- `test_batch.py`: cola de ficheros y carpetas, duplicados, ficheros sin tocar, N/A, fallos, cancelación, carpeta sin
  permiso, resumen, idioma, línea de órdenes (proceso).
- `test_batch_validation.py`: el tutorial 7; `test_batch_timing.py` (TIMED).
- `test_api_jobs.py`, `test_bridge.py` (canal con un servidor de prueba y con la ventana real), `test_mcp_server.py`
  (cliente en memoria del SDK: herramientas = operaciones, descripciones, carpeta de trabajo, trabajos, igualdad, sin
  red, orden de consola), `test_mcp_timing.py` (TIMED).
- `test_batch_window.py`: menú, buscador, diálogo, lo gris y su motivo, cálculo, avisos, español.
- `test_api_equality.py`: API = ventana = MCP = lote. `test_layers.py`, `test_inventory.py`, `test_i18n.py`: lo nuevo.

## Riesgos

- El SDK `mcp` cambia de interfaz entre versiones menores: se fija `<3` y los tests usan su cliente en memoria.
- El canal en Windows: una tubería que queda de una ventana que acabó mal; el descubrimiento guarda el pid y una
  conexión que falla se descarta.
- Los probabilísticos del tutorial 7 usan el conjunto de procesos de la 012: el test limita los procesos
  (`OGR_SUPRABLOCK_WORKERS`) y lo deja como estaba (regla 5).
- Esta infraestructura (canal, trabajos, herramientas generadas) es igual en OGR InfraBlock: se pide llevarla a
  OGR-CoreBlock (petición en `../../Promps/`); mientras, vive aquí.
