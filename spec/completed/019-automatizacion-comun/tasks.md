# Tareas 019 — Adopción de la automatización común de OGR-CoreBlock

> En orden. Cada una deja la suite en verde (salvo lo que dice su «Hecho cuando»).

- [x] **T1** Guardar el contrato del servidor de hoy (`tests/data/mcp_contract_017.json`) y el test que compara el de
  después con él — RF-3
  - Hecho cuando: `test_mcp_contract.py` en verde contra el servidor de hoy.
- [x] **T2** Mensajes sobre el núcleo (`core/messages.py`): `CATALOGUE`, `Said`, `say`, `FieldError`, `ProjectError`,
  `said_of`; plantilla nueva de `mcp.outside_workdir` y su español — RF-1, RF-9
  - Hecho cuando: `check_messages(CATALOGUE) == []` en `test_api_catalog.py`; la suite en verde.
- [x] **T3** Catálogo y programa: `CATALOG` con rutas leídas y escritas, origen, campos abiertos, abrir y cerrar;
  `api/program.py` con `PROGRAM`; `api.ops.call` sobre la del núcleo; `api/errors.py` fuera — RF-1, RF-2, RF-8
  - Hecho cuando: `program_problems(PROGRAM) == []` y el reparto de rutas en `test_api_catalog.py`; la suite en verde.
- [x] **T4** Servidor MCP sobre `automation.mcp` (`server.py`, `cli.py`, `guide.py`); `api/jobs.py` y `api/bridge.py`
  fuera; textos de rutas y cancelar en la guía, las instrucciones y los README — RF-1, RF-3, RF-4, RF-9
  - Hecho cuando: `test_mcp_contract.py` con solo los cuatro textos cambiados; `test_mcp_server.py` (leer fuera vale,
    escribir fuera no) y `test_mcp_timing.py` en verde.
- [x] **T5** Ventana sobre `ui.agent_bridge` (`_Host`, `agent_bridge(app)`, `__main__.py`) — RF-5, RF-6, RF-7
  - Hecho cuando: `test_bridge.py` (la ventana con el canal; la espera tras el cálculo del usuario y el cancelar que no
    lo para; el código desconocido) en verde.
- [x] **T6** Borrar los tests de la maquinaria; suite entera; respuesta en el aviso de la `v0.1.7` — RF-1, RF-8
  - Hecho cuando: la suite entera sin fallos que vengan de esta spec.

## Validación (2026-12-14)

Suite entera (`tests/_runner.py`, sin `--dev-core`, núcleo `v0.1.7` instalado, en paralelo): **Passed: 1046
Failed: 0 Skipped: 1** (el omitido es el del runner con `--dev-core`); los 25 tests de tiempos, al final y solos,
pasaron.

| RF | Test | Resultado |
|---|---|---|
| RF-1 | `test_api_catalog.py::test_spec019_rf2_…` (`PROGRAM` sobre la tabla y el catálogo del programa); `api/errors.py`, `api/jobs.py`, `api/bridge.py` borrados y `test_layers.py` en verde | Cumple |
| RF-2 | `test_api_catalog.py::test_spec019_rf2_the_core_finds_nothing_missing_in_the_program_and_its_messages` | Cumple |
| RF-3 | `test_mcp_contract.py::test_rf3_the_tools_and_the_guide_are_those_of_spec_017_but_the_texts_of_the_server` | Cumple: 81 herramientas de operaciones y el recurso iguales; solo cambian los cuatro textos del servidor |
| RF-4 | `test_mcp_server.py::test_rf7_rf8_rf9_…` (lee un proyecto, unas juntas y un lote de fuera; rechaza guardar, exportar, la carpeta del lote y el fichero de origen de fuera; el fichero de fuera no cambia) | Cumple |
| RF-5 | `test_bridge.py::test_spec019_rf6_rf5_…` (el cancelar del agente da `compute.cancelled` a su petición y no toca el `stop` del cálculo del usuario) | Cumple |
| RF-6 | `test_bridge.py::test_spec019_rf6_rf5_…` (la edición espera sin cambiar el historial y entra al acabar el cálculo) | Cumple |
| RF-7 | `test_bridge.py::test_spec019_rf7_an_error_with_a_code_this_side_does_not_know_is_said_as_internal` | Cumple |
| RF-8 | `test_api_catalog.py::test_h1_…`, `test_api.py`, `test_batch*.py`, `test_api_equality.py`, `test_bridge.py::test_rf8_rf5_…` | Cumple |
| RF-9 | `test_mcp_contract.py` (texto de `server_info`), `test_mcp_server.py` (texto de `mcp.outside_workdir`), `test_i18n.py` (su español) | Cumple |
| RNF arranque | `test_mcp_timing.py::test_the_mcp_server_starts_in_less_than_2_s` | Cumple |
| RNF sin red | `test_mcp_server.py::test_rf11_…` (ahora también sobre `ogr_coreblock.automation`) | Cumple |

Demostración manual de la UX (R14 de la C-017): hecha por la propietaria el 2026-12-14 con la ventana abierta: el diálogo
de progreso de un cálculo del agente y su Cancelar, y la espera y el cancelar del agente durante un cálculo suyo; todo
correcto.
