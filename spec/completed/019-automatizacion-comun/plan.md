# Plan 019 — Adopción de la automatización común de OGR-CoreBlock

> Estado: hecho (2026-12-14). Sigue el orden de adopción del aviso de la `v0.1.7` (pasos 2 a 7; el paso 1, fijar
> la etiqueta, es `0d64860`).

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **El contrato de hoy, guardado antes de tocar nada** (`tests/data/mcp_contract_017.json`, con `automation.mcp.contract` sobre el servidor de `df074ab`). Un test compara el de después con él: solo cambian los textos de las cuatro herramientas del servidor. | Comparar con el contrato que dio OGR-CoreBlock en seco: es de su adaptador, no del servidor nuestro, y no está en el repositorio. | RF-3 |
| **Mensajes: el catálogo se queda, la maquinaria es del núcleo.** `core/messages.py` conserva `MESSAGES` (la única fuente de plantillas, que lee el test de textos); `CATALOGUE` es un `Messages` del núcleo que comparte ese diccionario. `Term`, `ProjectError` y `said_of` son los del núcleo; `Said` es una subclase cuyo catálogo por omisión es `CATALOGUE`, porque 15 sitios del programa escriben `Said(código, campos)` de un dict de resultado; `say` y `FieldError(código, ruta, **campos)` son envoltorios finos. | Pasar el catálogo en cada `Said(...)`: 15 cambios sin ganancia y uno olvidado falla al escribirse. Un `ProjectError` subclase del núcleo (como InfraBlock): un `FieldError` que llega por el canal es el del núcleo y no sería nuestro `ProjectError`; con el mismo, todo `except ProjectError` lo ve. | RF-1, RF-7 |
| **El programa** (`api/program.py`): `PROGRAM = Program("ogr-suprablock", "OGR SupraBlock", versión, OPERATIONS, CATALOGUE, CATALOG, cancelled=(CalculationCancelled,), translator_argument="translate", error=ApiError)`. `api.ops.call(workspace, name, **kw)` se queda como envoltorio de `automation.calls.call(PROGRAM, …)`, porque la ventana, el lote y los tests lo llaman así. | Llamar al núcleo desde cada sitio: cambia la ventana, el lote y decenas de tests sin cambiar nada. | RF-1, RF-8 |
| **El catálogo** (`api/catalog.py`): `CATALOG = Catalog(...)` con lo de hoy más las rutas por operación. Leídas: `project_open.path`, `project_validate.path`, `joints_import.path`, `result_filter_import.path`, `batch_run.paths`. Escritas: `project_save.path`, `results_export.path`, `toppling_blocks_export.path`, `result_filter_export.path`, `sensitivity_export.path`, `chart_export.path`, `report_save.path`, `geometry_export.path`, `batch_run.output_folder`. `writes_origin`: `project_save`. Campos abiertos: `fields` en `mode_filter_set`, `summary_set` y `report_options_set`, con sus textos de hoy. Abren: `project_new`, `project_open`; cierra: `project_close`. | Declarar `batch_run.paths` escrita, como InfraBlock: su lote escribe junto a cada proyecto; el nuestro escribe solo en `output_folder` (decisiones 19, 20 y 22 de la spec 017), así que leerlas fuera no deja escribir fuera. | RF-2, RF-4 |
| **Se borran** `api/errors.py`, `api/jobs.py` y `api/bridge.py`; `mcp_server/server.py` queda en la descripción del servidor y una llamada a `build_server`; `mcp_server/cli.py`, en una llamada a `automation.mcp.cli.main`; `gui/agent_bridge.py`, en el adaptador de la aplicación (`_Host`) y `agent_bridge(app)`. La descripción del servidor (`ServerDescription`) va en `mcp_server/guide.py`, que no importa el SDK. | Dejar los módulos como reexportaciones: dos nombres para lo mismo, y el test de capas tendría que vigilarlos. | RF-1 |
| **Ventana**: `_Host(app)` da `workspace`, `windows()`, `show_project` (la ventana del proyecto abierta o activada, calculada como tras un cambio suyo), `close_quietly`, `changed` y `refresh`, lo que hacía `_show`. Sin `handlers` ni `runners`: las tres largas toman `progress` y `cancelled`. | Un `runner` para `batch_run`: el lote ya toma `progress` y `cancelled`, y el `run_task` del núcleo le da el diálogo. | RF-5, RF-6 |
| **Tests**: se borran los que solo probaban la maquinaria (`test_api_jobs.py`; de `test_bridge.py`, el canal sin ventana y el fichero de descubrimiento), que prueba el núcleo. Se conservan y adaptan los de la ventana, el servidor y el catálogo. Nuevos: contrato, `program_problems` y `check_messages`, rutas leídas fuera, la espera tras el cálculo del usuario y el cancelar que no lo para, el código desconocido por el canal. | Conservar los de la maquinaria: prueban el núcleo dos veces y se rompen con sus cambios internos. | RF-1 a RF-7 |

## Capas y archivos

| Capa | Archivo | Cambio |
|---|---|---|
| core | `core/messages.py` | maquinaria del núcleo; plantilla nueva de `mcp.outside_workdir` |
| api | `api/catalog.py` | `CATALOG`; `OPEN_ENDED` pasa aquí desde el servidor |
| api | `api/program.py` (nuevo) | `PROGRAM` |
| api | `api/ops/__init__.py` | `call` envuelve la del núcleo |
| api | `api/client.py` | `error_info` del núcleo |
| api | `api/errors.py`, `api/jobs.py`, `api/bridge.py` | borrados |
| mcp_server | `server.py`, `cli.py`, `guide.py` | sobre `automation.mcp`; texto de rutas y cancelar |
| gui | `agent_bridge.py`, `__main__.py` | adaptador y `agent_bridge(app)` |
| i18n | `es_messages.py` | español de la plantilla nueva |
| docs | `README.md`, `README.es.md` | criterio de rutas |

## Modelo de datos

Sin cambio del formato de proyecto. El fichero de descubrimiento del canal sigue en la misma carpeta
(`OGR_SETTINGS_DIR` o la de datos del usuario, «OGR SupraBlock») con el mismo nombre; su dirección lleva ahora una
parte aleatoria (núcleo, RF-22).

## Validación numérica

No hay cálculo nuevo. La regla 1 se cumple con los tests de igualdad de la spec 017 (`test_api_equality.py`: API y
ventana dan lo mismo), que siguen pasando.

## Estrategia de tests

- `test_mcp_contract.py` (nuevo): contrato de ahora frente al guardado; solo cambian los cuatro textos — RF-3.
- `test_api_catalog.py`: `program_problems(PROGRAM) == []`, `check_messages(CATALOGUE) == []`, cada ruta declarada
  leída o escrita según su operación — RF-2.
- `test_mcp_server.py`: leer fuera vale (`project_open`, `joints_import`, `batch_run.paths`), escribir fuera no
  (`project_save`, `batch_run.output_folder`, guardar en el origen de fuera) — RF-4; el texto de `server_info` — RF-9.
- `test_bridge.py`: la ventana con el canal (lo que había); una edición del agente espera al cálculo del usuario y su
  cancelar no lo para (con un `task_worker` puesto como el del usuario) — RF-5, RF-6; un error de código desconocido
  por el canal — RF-7.
- La suite entera: cliente Python, lote, ventana — RF-8.

## Riesgos

- **Mensajes como dict con `terms`**: el `as_dict` del núcleo añade `terms` (y `said` para los anidados). Un test que
  compare un mensaje entero lo verá; es un añadido (E3) y se acepta.
- **La demostración R14** no se puede hacer con `offscreen`: queda para la propietaria.
