# Spec 019 — Adopción de la automatización común de OGR-CoreBlock

> Estado: hecha (2026-12-14): implementada, validada y con la demostración manual de la propietaria («está probado, todo ok»). La propietaria pidió seguir con la adopción de la C-017 el 2026-12-14. Es un cambio
> de la spec 017 (fase 7 del flujo SDD), cuyas decisiones ya tomó con la C-017 para los dos programas (E1–E5, R1–R20).

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (regla 10 de `AGENTS.md`).

Fase 7 del roadmap de Block (`../../00_ROADMAP.md`).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| S-017 API, MCP y lotes | este repositorio | **dura** | `spec/completed/017-api-mcp-y-lotes/` y «Hecho» en el roadmap: **sí** (2026-12-13) |
| C-017 Automatización común | OGR-CoreBlock | **dura** | «Hecho» en su roadmap con la versión 0.1.7, y `pyproject.toml` fija la `v0.1.7` o posterior: **sí** (su roadmap la marca «Hecho» el 2026-12-14; fijada en `0d64860`, en `main` con `df074ab`) |

El 2026-12-14, antes de que OGR-CoreBlock la cerrara, la C-017 aún no estaba «Hecho» en su roadmap: le faltaban la
serie de tiempos y la demostración manual del diálogo con un agente (su R14), que solo puede hacerse adoptándola. Se
avisó a la propietaria, que decidió seguir. Al empezar el plan ya estaba «Hecho» (PR #45 de OGR-CoreBlock), así que la
decisión no hace falta.

La necesitan (dependencia dura): ninguna.

Última reevaluación: 2026-12-14, contra `main` en `df074ab` (núcleo `v0.1.7` instalado) y la spec C-017 cerrada
(`CoreBlock/OGR-CoreBlock/spec/completed/017-automatizacion-comun/`): sus decisiones E1–E5 y R1–R20, el `CHANGELOG.md`
de la `v0.1.7` y el aviso `../../Promps/2026_12_14_coreblock_avisa_infrablock_y_suprablock_v0.1.7_automatizacion.md`.

## Contexto y objetivo

La spec 017 dio a OGR SupraBlock su API, su servidor MCP y su canal con la ventana copiando, adaptado, lo que OGR
InfraBlock tenía en su spec 015. Dos copias de lo mismo se separan con el tiempo, y OGR SupraBlock pidió llevarlas al
núcleo (`../../Promps/2026_12_13_suprablock_pide_coreblock_canal_trabajos_y_mcp.md`). OGR-CoreBlock lo hizo en su spec
C-017 y lo publicó en la `v0.1.7`. Esta spec cambia la copia de OGR SupraBlock por la del núcleo, sin que cambie lo que
ve un agente salvo lo que la C-017 decidió para los dos programas: leer rutas en cualquier carpeta (E5), un «cancelar»
del agente que no para el cálculo del usuario (R4), las peticiones del agente que esperan a que acabe el cálculo del
usuario (anomalía A1) y el error de código desconocido por el canal (R1).

## Usuarios / actores

- Agente de IA que maneja el programa por MCP.
- Geotécnico que tiene la ventana abierta mientras un agente trabaja en ella.
- Quien mantiene OGR SupraBlock y OGR InfraBlock: una sola copia de la automatización.

## Historias de usuario

- H1: Como geotécnico quiero que el «cancelar» de un agente no pare el cálculo que lancé yo, para no perder mi trabajo
  sin aviso.
- H2: Como geotécnico quiero que el agente no cambie el modelo mientras calculo, para que el resultado sea del modelo
  que vi.
- H3: Como agente quiero leer un proyecto o unas juntas de cualquier carpeta del usuario, y escribir solo en la carpeta
  de trabajo, para no tener que copiar ficheros a mano y sin poder escribir fuera.
- H4: Como quien mantiene el programa quiero una sola copia de la automatización, para que un arreglo en el núcleo
  llegue a los dos programas.

## Requisitos funcionales (EARS)

- **RF-1** (ubicuo): EL SISTEMA usará la automatización de OGR-CoreBlock (C-017: mensajes, llamada por nombre,
  errores, trabajos, canal con la ventana, servidor MCP y lado de la ventana) y no tendrá copia propia de ella (E1,
  E2; H4).
- **RF-2** (ubicuo): EL SISTEMA declarará en su catálogo, por operación, los parámetros de ruta que lee y los que
  escribe, la operación que escribe el fichero de origen, el parámetro de los campos abiertos y las operaciones que
  abren y cierran un proyecto, y el núcleo no encontrará nada que falte (`program_problems` y `check_messages`
  vacíos).
- **RF-3** (ubicuo): EL SISTEMA conservará el nombre, el esquema, la descripción y las anotaciones de las 81
  herramientas de operaciones y el recurso de la guía; solo cambiará el texto de `server_info`, `job_get`,
  `job_cancel` y `job_list` (E3).
- **RF-4** (ubicuo; cambia el RF-9 de la spec 017): EL SISTEMA tomará las rutas relativas del servidor MCP desde la
  carpeta de trabajo, aceptará leer en cualquier carpeta y rechazará con `mcp.outside_workdir` escribir fuera de ella,
  también al guardar en el fichero de origen (E5, R11).
- **RF-5** (evento; cambia el RF-10 de la spec 017): CUANDO un agente cancele un trabajo que va a la ventana, EL
  SISTEMA parará solo el cálculo que lanzó el canal y quitará de la cola las peticiones del agente de ese proyecto, y
  nunca parará un cálculo que lanzó el usuario (R4; H1).
- **RF-6** (estado): MIENTRAS una ventana calcule algo que no lanzó el canal, EL SISTEMA hará esperar en la cola, en
  su orden, las peticiones del agente, y las atenderá al acabar (anomalía A1; H2).
- **RF-7** (no deseado): SI llega por el canal un error cuyo código no conoce el lado que lo recibe, ENTONCES EL
  SISTEMA lo dará como `api.internal` legible, con el código recibido y su inglés (R1).
- **RF-8** (ubicuo): EL SISTEMA conservará el cliente Python (`api.client.Api`), la llamada por nombre de la ventana y
  del lote, y la forma de sus errores (RF-3 de la spec 017) (R19).
- **RF-9** (ubicuo): EL SISTEMA dirá en el mensaje `mcp.outside_workdir`, en las instrucciones y la guía del servidor
  y en los README que los ficheros se leen de cualquier carpeta y se escriben solo dentro de la carpeta de trabajo, y
  que un «cancelar» del agente para solo lo que lanzó el agente.

## Requisitos no funcionales

- El servidor MCP sigue arrancando en menos de 2 s (test de la spec 017, decisión 31).
- Sin llamadas de red (RF-11 de la spec 017): el canal es una tubería con nombre o un socket Unix.
- Idiomas: el texto nuevo de `mcp.outside_workdir` con su español (regla 2).
- Sin cambio del formato de proyecto (sigue en 16).

## UX

No hay pantallas nuevas. Cambia el comportamiento de la ventana con un agente: el diálogo de progreso de un cálculo
del agente tiene su Cancelar, y un cálculo del usuario no lo para el agente.

- [x] Demostración manual (la R14 de la C-017): con la ventana abierta, un agente lanza un cálculo largo; se ve el
  diálogo de progreso y su Cancelar lo para; con un cálculo del usuario en marcha, una edición del agente espera a
  que acabe, y un `job_cancel` del agente no lo para. La hace la propietaria (con `offscreen` el diálogo no se ve).

## Casos límite

- Un cálculo por lotes del agente (sin proyecto) cancelado quita de la cola todas las peticiones del agente que
  esperan: el protocolo 1 no distingue peticiones (guía de la `v0.1.7`).
- Un `FieldError` que llega por el canal es el del núcleo, no la subclase del programa: nada en el programa la captura
  en ese camino.
- `batch_run`: lee sus `paths` de cualquier carpeta y escribe solo en `output_folder`, que debe estar dentro.
- `project_save` sin `path` de un proyecto abierto de fuera de la carpeta de trabajo: se rechaza (es escribir fuera).

## Fuera de alcance

- Cambiar las plantillas de `api.argument_unknown` y `api.project_needed` por las recomendadas por el núcleo: son
  textos del programa (regla 2) y cambiarlas cambia lo que lee un agente (E3).
- Un traductor para el servidor MCP (R2): OGR SupraBlock escribe en inglés por MCP.
- El fallo intermitente de `test_charts_window.py` (se cae al cerrar ventanas entre tests, también con la `v0.1.5`):
  avisado aparte.

## Criterios de finalización

- Todos los RF con su test en verde y la suite entera en verde.
- La demostración manual de la UX, por la propietaria.
- El aviso de la `v0.1.7` con la respuesta de OGR SupraBlock (commit y suite).

## Dudas abiertas

Ninguna: las decisiones son las de la C-017 (E1–E5, R1–R20), que la propietaria aprobó para los dos programas.
