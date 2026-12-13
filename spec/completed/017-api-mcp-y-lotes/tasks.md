# Tareas 017 — API, servidor MCP y cálculo por lotes

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la suite en
verde. Una tarea cada vez (la propietaria pidió el 2026-12-13 seguir hasta completar la spec).

- [x] **T1** `call` sin excepciones sin tratar (`api.argument_*`, `api.internal`), `api/errors.py`, `project_list`,
  `units_convert`, docstrings de `undo`, `redo`, `toppling_blocks_export` — RF-2, RF-3, RF-4
  - Hecho cuando: `test_api_catalog.py` (errores, lista, unidades) en verde.
- [x] **T2** Catálogo de operaciones: clase, ejemplo, largas, destructivas, parámetros; el recorrido de los ejemplos y la
  fachada `Api` — RF-1, RF-2, RF-5, H1, RNF documentación
  - Hecho cuando: `test_api_catalog.py` (recorrido: un paso por `edit`, `read` sin cambios; fachada) en verde.
- [x] **T3** Libro .xlsx de varias hojas y CSV por secciones — RF-13
  - Hecho cuando: `test_export_workbook.py` en verde.
- [x] **T4** `batch_run`: cola, duplicados, carpeta de salida, fichero por proyecto (todas las columnas, N/A), resumen,
  errores, cancelación, sin tocar los proyectos — RF-12 a RF-17
  - Hecho cuando: `test_batch.py` (API) en verde.
- [x] **T5** Línea de órdenes `ogr-suprablock-batch` y `python -m ogr_suprablock --batch` — RF-18
  - Hecho cuando: `test_batch.py` (orden) en verde.
- [x] **T6** Validación con el tutorial 7 (deterministas columna a columna; probabilísticos estadísticos) y tiempo del
  lote — RNF
  - Hecho cuando: `test_batch_validation.py` y `test_batch_timing.py` en verde.
- [x] **T7** Trabajos (`api/jobs.py`) — RF-10
  - Hecho cuando: `test_api_jobs.py` en verde.
- [x] **T8** Canal con la ventana sin Qt (`api/bridge.py`): descubrimiento, clave, `Router` — RF-8, RF-11
  - Hecho cuando: `test_bridge.py` (con un servidor de prueba) en verde.
- [x] **T9** Servidor MCP: herramientas generadas, carpeta de trabajo, guía, `server_info`, trabajos, sin red, orden de
  consola, tiempo de arranque — RF-4, RF-7 a RF-11
  - Hecho cuando: `test_mcp_server.py` y `test_mcp_timing.py` en verde.
- [x] **T10** Lado de la ventana del canal (`gui/agent_bridge.py`) y arranque en `__main__` — RF-5, RF-8
  - Hecho cuando: `test_bridge.py` (con la ventana real: historial, dos clientes, cálculo largo, cierre) en verde.
- [x] **T11** Ventana: «Cálculo por lotes…» (diálogo, cola, formato, carpeta, avance, terminados, avisos) — RF-12, RF-16, UX
  - Hecho cuando: `test_batch_window.py` en verde.
- [x] **T12** Igualdad API / ventana / MCP / lote; capas; inventario; i18n — RF-1, RF-6
  - Hecho cuando: `test_api_equality.py`, `test_layers.py`, `test_inventory.py`, `test_i18n.py` en verde.
- [x] **T13** Capturas offscreen (EN claro, ES oscuro) del diálogo y revisión UX; guía y README; roadmap; petición a
  OGR-CoreBlock — UX
  - Hecho cuando: las capturas se leen enteras a 1366×768 y lo corregido está hecho.
- [x] **T14** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde, la lista UX de la spec está marcada y la suite entera pasa.

## Validación (2026-12-13)

Dependencias duras comprobadas: S-001, S-004, S-005 y S-006 en `spec/completed/` y «Hecho» en el roadmap; nada de
OGR-CoreBlock más allá de la `v0.1.5` fijada (spec, «Dependencias»).

Suite entera, última corrida (13 procesos, 10 min 13 s): **Passed: 1045  Failed: 1  Skipped: 1**. El fallo es de
tiempos y ajeno a esta spec: `test_flexure_timing.py` (0,426 s con límite de 0,4 s). Medido con y sin los cambios de
la spec (`git stash`), solo y dos veces: 0,51/0,52 s con ellos y 0,50/0,52 s sin ellos; el vuelco de la 006, 0,385/
0,406/0,385 s con ellos y 0,413/0,400/0,381 sin ellos (la importación diferida de `brentq` no cuesta nada). En la
corrida anterior fallaron además, con el equipo cargado, los otros tests de tiempos que ya están en su límite
(vuelco, histograma, arranque, banco del tutorial 6 y el arranque del servidor MCP, 2,35–2,55 s); solos pasan, el
del servidor en 1,85 s. El salto que se omite es el de siempre (una referencia que no está).

| RF | Tests | Resultado |
|---|---|---|
| RF-1 | `test_layers.py` (la API no importa Qt, VTK, `mcp` ni `i18n`; el servidor no importa la ventana), `test_api_catalog.py::test_h1_the_python_client…` | ✓ |
| RF-2 | `test_api_catalog.py::test_rf2_every_operation…`, `…::test_rf2_the_open_projects_are_listed`, `…::test_decision5_every_operation_has_its_kind_and_an_example…` (las 86 operaciones con clase, ejemplo y docstring; el recorrido de todos los ejemplos funciona), `test_api.py` (la tabla) | ✓ |
| RF-3 | `test_api_catalog.py::test_rf3_…` (argumento que sobra o falta, valor rechazado con campo, valor y motivo, fallo inesperado con su tipo, cancelación tal cual), `test_mcp_server.py` (`[código] mensaje; field: …; value: …`), `test_bridge.py` (el error vuelve de la ventana con su campo), `test_api_jobs.py` | ✓ |
| RF-4 | `test_mcp_server.py::test_rf7_…_rf4_the_units` (la línea de unidades en cada herramienta), `test_api_catalog.py::test_rf4_the_conversion…` (`units_convert`) | ✓ |
| RF-5 | `test_api_catalog.py::test_decision5…` (cada `edit`, un paso con nombre; cada `read`, nada), `test_bridge.py::test_rf8_rf5_…` (el paso del agente en el historial de la ventana; «Deshacer» lo deshace) | ✓ |
| RF-6 | `test_api_equality.py` (proyecto por defecto y tutorial 1: API, ventana, MCP y lote, bit a bit), `test_batch.py::test_rf12_rf13_rf15…` (cada celda del lote igual a la tabla de la API) | ✓ |
| RF-7 | `test_mcp_server.py::test_rf7_every_operation_has_its_tool…` (herramientas = operaciones + 4 propias; cada parámetro descrito; anotaciones), `…::test_decision11_the_command…`, la guía como recurso | ✓ |
| RF-8 | `test_bridge.py` (canal con clave, descubrimiento, fichero viejo, cuatro clientes en orden, la ventana real), `test_mcp_server.py::test_rf8_with_a_window…`, `server_info` en `…::test_rf7_rf8_rf9…` | ✓ |
| RF-9 | `test_mcp_server.py::test_rf7_rf8_rf9…` (rutas relativas desde la carpeta; absolutas fuera, `..`, la carpeta de salida y el fichero que abrir fuera: rechazados sin escribir nada) | ✓ |
| RF-10 | `test_api_jobs.py`, `test_mcp_server.py::test_rf10…` (trabajo con estado y resultado; un probabilístico de 100 000 muestras cancelado para y no guarda nada) | ✓ |
| RF-11 | `test_mcp_server.py::test_rf11…` (sin módulos de red; canal por tubería o socket Unix; ninguna conexión fuera del equipo en una sesión), `test_bridge.py` (un descubrimiento con familia de red no se usa) | ✓ |
| RF-12 | `test_batch.py`, `test_batch_window.py` (menú Archivo, diálogo, cola, formato, carpeta) | ✓ |
| RF-13 | `test_batch.py::test_rf12_rf13_rf15…` (una hoja por rotura activa, todas las columnas y filas, resumen con FS mínimo y bloque crítico), `…::test_rf13_a_probabilistic_project…` (una fila por bloque de cada muestra y la probabilidad de rotura), `test_export_workbook.py` | ✓ |
| RF-14 | `test_batch.py::test_rf12_rf13_rf15…` (N/A en la junta basal de una cuña sin ella y en las roturas sin bloque) | ✓ |
| RF-15 | `test_batch.py` (bytes y fecha de cada fichero sin cambios; un formato antiguo, convertido solo en memoria) | ✓ |
| RF-16 | `test_batch.py::test_rf16…` (avance por fichero, cancelación entre ficheros con el resumen escrito), `test_batch_window.py` (terminados y avisos) | ✓ |
| RF-17 | `test_batch.py::test_rf16_rf17…` (JSON roto, formato 999, fichero que no está, fichero que no es proyecto: «No se abrió» con el motivo; el lote sigue; un fichero repetido se calcula una vez) | ✓ |
| RF-18 | `test_batch.py::test_rf18…` (`python -m ogr_suprablock --batch` y `ogr_suprablock.api.batch_cli`: códigos 0, 1 y 2; la orden en `pyproject.toml`) | ✓ |

RNF:
- Validación externa (regla 1; decisiones 29 y 30), `test_batch_validation.py`: los ficheros del tutorial 7 de la
  referencia. Tutoriales 1, 3 y 4 por el lote: cada columna de las tres cuñas, el bloque plano y el vuelco a 1e-6
  relativo, con las excepciones de la decisión 29 (el «Slope Angle» de la plana y del vuelco que la referencia
  escribe 0; la junta basal; la línea de intersección comparada como línea; el vuelco del tutorial 3, ya no
  reproducible en la spec 007). Tutoriales 5 y 6 (500 muestras de Monte Carlo): la probabilidad de rotura de las tres
  roturas dentro de 3 errores típicos binomiales combinados, y el FS de la plana del 5 por K-S al 0,01.
- Igualdad (a): `test_api_equality.py`.
- Rendimiento: el lote de los tutoriales 1, 3 y 4 en 0,2–0,3 s (`test_batch_timing.py`, < 5 s); el servidor MCP
  construido en ≈ 1,85 s desde un proceso nuevo (`test_mcp_timing.py`, < 2 s), tras diferir la importación de los
  optimizadores de SciPy del vuelco (decisión 31).
- Documentación: cada operación con su docstring, su clase y su ejemplo ejecutado (`api/catalog.py`); la guía corta
  (instrucciones) y la entera (recurso) del servidor; `README.md` y `README.es.md`.

UX (capturas offscreen con `QT_QPA_FONTDIR`, inglés claro y español oscuro, el diálogo vacío y tras calcular, y el
menú Archivo): todo se lee; el diálogo mide 760×602 y cabe en 1366×768 en los dos idiomas; la acción está en
«Archivo» y en el buscador de órdenes (que lee los menús); lo gris dice por qué (cola vacía, sin carpeta, nada que
quitar, nada calculado); el cálculo, con el diálogo de avance de la ventana y Cancelar; Escape cierra el diálogo. No
hubo nada que corregir al mirarlas.

Hallado al implementar (regla 6):
- La línea de intersección: la referencia escribe el sentido hacia arriba y la 004 el de hacia abajo; es la misma
  línea (decisión 29). No es un error de ninguna de las dos.
- `test_inventory.py::test_the_same_edit_by_the_api_and_by_the_window…` falló una vez en la suite entera y pasa solo
  y en `main`: la huella del proyecto incluye la fecha de creación de la spec 016, al segundo, y dos proyectos creados
  a caballo de un segundo difieren. Anomalía anterior a esta spec; no se ha corregido.
- La infraestructura del canal, los trabajos y las herramientas MCP es la misma que la de OGR InfraBlock: petición a
  OGR-CoreBlock en `../../Promps/2026_12_13_suprablock_pide_coreblock_canal_trabajos_y_mcp.md`.

La propietaria dio el OK a las capturas el 2026-12-13: la spec pasa a `spec/completed/` y el roadmap la marca «Hecho».
