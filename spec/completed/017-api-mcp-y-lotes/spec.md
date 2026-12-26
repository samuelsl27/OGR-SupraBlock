# Spec 017 — API, servidor MCP y cálculo por lotes

> Estado: aprobada (2026-12-13) tras la reevaluación. La propietaria pidió el 2026-12-13 reevaluarla contra el código,
> la bibliografía y la documentación, y seguir con plan, tareas e implementación hasta completarla. Las cuatro dudas
> del borrador se cierran con la evidencia de la referencia y del código en «Decisiones de la reevaluación» (1 a 33),
> para su revisión.
>
> **Hecha (2026-12-13).** Validada (`tasks.md`, «Validación»): T1–T14 hechas; la propietaria dio el OK a las capturas
> para cerrarla y pasarla a `spec/completed/`.
>
> **Cambiada por R02-22 (2026-12-23)**: dos operaciones más en RF-2, `example_list` y `example_open`, con sus
> herramientas: listan y abren los modelos de ejemplo instalados.
> **Cambiada por R02-23 (2026-12-24)**: «Cálculo por lotes» tiene una línea para teclear o pegar la ruta de una carpeta o de
> un proyecto; Intro la añade a la cola.
> **Cambiada por R03-04 (aprobada por la propietaria el 2026-12-26)**: el resumen de los lotes da la separación de las
> mallas aplicada en el cálculo y avisa si la optimización no encontró ninguna que cumpla, y la guía del MCP dice dónde se
> lee la separación aplicada (RF-13, RF-13b, RF-7b, decisión 20).

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (clarificación,
> plan, tareas, implementación), como dice la regla 10 de `AGENTS.md`. Si una
> dependencia **dura** no está hecha, no se empieza: se avisa a la propietaria
> con la lista de lo que falta. Una **blanda** no bloquea: la spec se hace sin
> ella y la conecta cuando llega (el plan dice cómo). Antes del plan, además, la
> spec se **reevalúa** contra el estado actual del código y de las specs de las
> que depende (`/sdd-clarify`): el software avanza y lo escrito hoy puede haber
> quedado atrás.

Fase 7 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| S-001 Ventana, proyecto y esqueleto | este repositorio | **dura** | `001-ventana-proyecto-y-esqueleto` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-004 Rotura en cuña | este repositorio | **dura** | `004-rotura-en-cuna` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-005 Rotura plana | este repositorio | **dura** | `005-rotura-plana` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-006 Rotura por vuelco | este repositorio | **dura** | `006-rotura-por-vuelco` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-007 a S-016 (los datos y los cálculos que la API expone) | este repositorio | blandas | RF-2 expone lo que cada una dejó en la API; las diez están hechas |
| S-018 Vuelco con flexión | este repositorio | blanda | abierta (implementada y validada): sus operaciones y columnas ya están en la API y entran solas |

Comprobada el 2026-12-13: S-001, S-004, S-005 y S-006 están en `spec/completed/` y el roadmap las marca «Hecho»; las
blandas S-007 a S-016 también; la S-018 está abierta, con su código en la API. Esta spec no pide nada a OGR-CoreBlock:
usa la `v0.1.5` fijada. El mapa del roadmap de Block (fila S-017: «—; S-001, S-004–S-006») coincide con esta tabla.

La necesitan (dependencia dura): ninguna.

Última reevaluación: 2026-12-13 (`/sdd-clarify`), contra las specs 001 a 016 terminadas, la 018 abierta y su código
(la API de la 001 con sus 83 operaciones en `api/ops/`, la tabla `OPERATIONS` y `call`, el espacio de trabajo, los
mensajes del núcleo como plantillas inglesas, el historial por instantáneas, el anfitrión del cálculo, la instancia
única por `QLocalServer` de la 001, el catálogo de columnas de la 010 en el orden de la salida por lotes de la
referencia —su decisión 6— y su escritor de .xlsx sin dependencias —su decisión 2—, el `mcp` 2.3 instalado en el
`.venv` por el extra `[mcp]`), la ayuda del programa de referencia («Batch Compute» y el tutorial 7), sus ficheros de
resultados (`../Referencias/Ejemplos/`, tutorial 7: los resultados en texto y en Excel de los tutoriales 1, 3, 4, 5 y
6), el análisis de su interfaz (`02_cinta_y_menus.md`, `04_resultados_y_salidas.md`), y la spec 015 de OGR InfraBlock
(API, MCP, lotes y automatización), terminada el 2026-12-12, cuyo diseño de servidor, canal y trabajos se sigue.

## Contexto y objetivo

Todo lo que se hace en la ventana debe poder hacerse sin ella: desde un script, desde un agente de IA
por el protocolo MCP y en lote sobre muchos proyectos. Como en OGR Data, OGR Slip2D y OGR InfraBlock, la API es una
capa de **operaciones con nombre** sobre el modelo de proyecto (spec 001), sin Qt, y el servidor MCP
expone una herramienta por operación. El cálculo por lotes calcula varios proyectos guardados y
escribe sus resultados en CSV o Excel. Se mejora a la referencia en que el lote no escribe dentro de
los ficheros de entrada ni junto a ellos sin preguntarlo, y en que la API es la misma que usa la
ventana (un solo camino de cálculo).

Referencias: el modelo de capas y de servidor MCP de la suite (`AGENTS.md` de OGR Data, solo lectura;
el servidor de OGR Slip2D; la spec 015 de OGR InfraBlock); la ayuda del programa de referencia («Batch Compute»,
tutorial 7) y el análisis de su interfaz (`../Referencias/`; `02_cinta_y_menus.md`, «Batch Compute»), cuyos ficheros
de resultados están en `../Referencias/Ejemplos/`.

Depende de: specs 001–016 (cada operación es la de una spec); el SDK `mcp` (extra `[mcp]`).

## Usuarios / actores

- Ingeniero que automatiza estudios paramétricos con un script.
- Agente de IA que construye y calcula un modelo por MCP.
- Geotécnico que recalcula de una vez todos los proyectos de una obra.

## Historias de usuario

- H1: Como ingeniero quiero crear un talud, sus juntas y sus cargas desde Python y leer el FS de las tres roturas, sin ventana.
- H2: Como usuario de un agente quiero que el agente modele un talud por MCP y que, si tengo el programa abierto, vea cada cambio en mi ventana y pueda deshacerlo.
- H3: Como geotécnico quiero calcular veinte proyectos de una vez y tener sus resultados en una hoja de cálculo.

## Requisitos funcionales (EARS)

API:

- **RF-1** (ubicuo): EL SISTEMA tendrá una API sin ventana que no importa Qt, VTK ni el SDK de MCP (test de la spec 001, RF-4).
- **RF-2** (ubicuo): EL SISTEMA ofrecerá en la API operaciones con nombre para: crear, abrir, guardar, cerrar, listar y validar proyectos; leer y cambiar los ajustes del proyecto; la geometría y las propiedades del talud; familias, orientaciones y propiedades de junta; importar juntas; agua y superficie freática; presiones, sismo, cargas puntuales y punto de aplicación; propiedades de bulones, mallas, bulones sueltos, gunita y optimización; filtro de modos y escalado; calcular; leer resultados (resumen, tabla con filtro, detalle de un bloque, detalle de vuelco); sensibilidad, probabilístico, persistencia y diseño de banco; datos de gráficas; informe; exportar CSV, Excel y DXF; convertir unidades; el cálculo por lotes; deshacer y rehacer (decisiones 4, 5).
- **RF-3** (ubicuo): EL SISTEMA validará en la API los mismos rangos y reglas que la interfaz y devolverá los errores con el campo, el valor y el motivo, sin excepciones sin tratar (decisión 6).
- **RF-4** (ubicuo): EL SISTEMA trabajará en la API en las unidades internas (kN, kPa, m, kN/m³, grados) y lo dirá en la descripción de cada operación; la conversión a la unidad del proyecto se pide explícitamente (decisión 7).
- **RF-5** (ubicuo): EL SISTEMA hará que cada operación de cambio de la API sea una entrada de deshacer con nombre, la misma que produciría la interfaz (decisión 8).
- **RF-6** (ubicuo): EL SISTEMA dará con la API exactamente los mismos resultados que la interfaz con el mismo proyecto (un solo camino de cálculo) (decisión 9).

Servidor MCP:

- **RF-7** (ubicuo): EL SISTEMA tendrá un servidor MCP por stdio (orden `ogr-suprablock-mcp`) con una herramienta por operación de la API, con descripciones en inglés que dicen unidades, valores por defecto y efectos, y una guía como recurso (decisiones 11, 12).
- **RF-7b** (ubicuo; R03-04): EL SISTEMA dirá en la guía del servidor y en sus instrucciones que, con la optimización de una malla marcada, la separación del cálculo es la de `applied_spacings` de `support_get`, no la escrita en la malla.
- **RF-8** (opcional): DONDE el programa esté abierto, EL SISTEMA hará que las llamadas MCP actúen sobre su ventana: el usuario ve cada cambio y puede deshacerlo; una herramienta dice a dónde va la siguiente llamada (decisiones 14, 15).
- **RF-9** (ubicuo): EL SISTEMA limitará el servidor MCP a una carpeta de trabajo dada al arrancar para abrir y guardar ficheros, y rechazará rutas fuera de ella (decisión 13).
- **RF-10** (estado): MIENTRAS un cálculo largo (cálculo, incluido el probabilístico y el banco; sensibilidad; lote) esté en marcha por MCP, EL SISTEMA devolverá un identificador de tarea que se consulta y se cancela (decisión 16).
- **RF-11** (ubicuo): EL SISTEMA no hará llamadas de red desde el servidor más allá del propio protocolo (decisión 17).

Cálculo por lotes:

- **RF-12** (ubicuo): EL SISTEMA tendrá «Batch compute» / «Cálculo por lotes» en el menú Archivo, en la API y en MCP, con una cola de proyectos a la que se añaden y quitan ficheros, el formato de salida (CSV o Excel) y la carpeta de salida (decisiones 18, 25).
- **RF-13** (ubicuo): EL SISTEMA escribirá por proyecto un fichero de resultados con una sección por rotura activa y una fila por bloque (por muestra en probabilístico) con las columnas de los resultados de las specs 004–006 y sus unidades, y un resumen con el FS mínimo o la probabilidad de cada rotura de cada proyecto (decisiones 19, 20).
- **RF-13b** (ubicuo; R03-04): EL SISTEMA dará en el resumen de los lotes, por proyecto, la separación de cada malla aplicada en el cálculo, con su unidad («N/A» sin mallas o sin resultados), y en sus avisos lo que diga la optimización: que ninguna separación alcanza el FS de diseño y qué bloque lo impide, o que se alcanza sin bulones.
- **RF-14** (ubicuo): EL SISTEMA escribirá «N/A» en los valores que no se forman o no aplican (sin bloque, sin junta basal) y nunca un cero en su lugar (decisión 19).
- **RF-15** (ubicuo): EL SISTEMA no modificará los ficheros de proyecto de la cola (decisión 22).
- **RF-16** (estado): MIENTRAS el lote esté en marcha, EL SISTEMA mostrará el progreso por fichero, los terminados y los avisos (no se pudo leer, no se formó bloque, error de cálculo), y permitirá cancelar entre ficheros (decisiones 21, 23, 25).
- **RF-17** (no deseado): SI un proyecto de la cola falla, ENTONCES EL SISTEMA lo anotará con el motivo y seguirá con los demás (decisión 21).
- **RF-18** (ubicuo): EL SISTEMA permitirá lanzar el lote desde la línea de órdenes con la lista de ficheros, el formato y la carpeta de salida (decisión 24).

## Requisitos no funcionales

- Validación numérica: (a) identidad interfaz = API = MCP = lote en el proyecto por defecto y en el tutorial 1
  (mismos números bit a bit); (b) los ficheros de resultados del tutorial 7 del programa de referencia (proyectos de
  los tutoriales 1, 3 y 4 en determinista, y 5 y 6 en probabilístico) se reproducen: deterministas columna a columna
  con la tolerancia de las specs 004–006 (decisión 29); probabilísticos con la tolerancia estadística de la spec 012
  (decisión 30).
- Rendimiento: el lote de los tres proyectos deterministas de los tutoriales en < 5 s; arranque del
  servidor MCP en < 2 s (decisión 31).
- Documentación: cada operación con su docstring y su ejemplo (decisión 5); la guía MCP en inglés.
- Seguridad: el servidor solo lee y escribe en su carpeta de trabajo; ningún dato sale del equipo.

## UX

Reglas: B2 (el lote en segundo plano con Cancelar), B6, B7 (el lote está en el menú y en el buscador),
B9 (las llamadas MCP se deshacen en la ventana), B12.

Lista por pieza (Block):
- [x] La acción está en un menú y en el buscador de órdenes.
- [x] Lo deshabilitado dice por qué.
- [x] Los colores de bloques, familias y estados coinciden con el resto de vistas y se distinguen también sin color (no aplica: el diálogo no colorea).
- [x] Cada número lleva su unidad o criterio.
- [x] Cambiar un dato recalcula y redibuja (o muestra progreso y Cancelar).
- [x] Las entradas numéricas seleccionan al entrar y validan en línea (no aplica: el diálogo no tiene entradas numéricas).
- [x] Escape cierra solo el editor activo; todo se deshace.
- [x] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [x] Ningún nombre del programa de referencia (regla 9).

Lista de OGR-GUI que aplica: Diálogo (cola del lote), Acción y entrada de menú, Proceso largo, Texto.

## Casos límite

- Dos clientes MCP a la vez sobre el mismo proyecto: las llamadas se serializan (decisión 15).
- El usuario edita en la ventana mientras un agente llama por MCP: cada cambio entra en el historial en orden; ninguno se pierde (decisión 15).
- Proyecto de una versión antigua en el lote: se convierte en memoria (spec 001) sin tocar el fichero (decisión 22).
- Lote con el mismo fichero dos veces: se calcula una vez y se avisa (decisión 18).
- Carpeta de salida sin permiso: el lote no empieza y dice por qué (decisión 18).
- Proyecto de un formato posterior en el lote: «No se abrió» con el motivo de la 001, y el lote sigue (decisión 21).

## Fuera de alcance

- Un lenguaje de guiones propio dentro del programa (la API de Python lo cubre).
- Servidor MCP por red (HTTP) y autenticación.
- Cálculo distribuido en varios equipos.
- Variaciones de un proyecto dentro del lote (una tabla de buzamientos): se hacen con la API de Python o con el
  análisis de sensibilidad de la 011 (decisión 28).
- Imágenes de las vistas por MCP (la API no dibuja; la ventana sí: se puede añadir en otra spec, como la de OGR
  InfraBlock).
- Mensajes de la API en español (la spec pide descripciones en inglés; los ficheros del lote salen en el idioma de la
  ventana cuando se lanzan desde ella: decisión 26).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde (salvo un test de tiempos ajeno, `tasks.md`).
- [x] Los ficheros del tutorial 7 reproducidos dentro de tolerancia.
- [x] Demostración: capturas del diálogo del lote (inglés claro, español oscuro) con el OK de la propietaria (2026-12-13); el agente sobre la ventana, en `test_bridge.py` con la ventana real.
- [x] Lista UX marcada.

## Decisiones de la reevaluación

**Evidencia**

1. **El cálculo por lotes de la referencia** (su ayuda «Batch Compute» y el tutorial 7; `02_cinta_y_menus.md`):
   «File → Batch Compute» pide los ficheros y abre un diálogo con la cola («File Queue», se añaden más), el formato
   de salida (texto separado por comas o Excel), los terminados («Completed Files»), los avisos («Warnings»: lo que
   falló al leer, calcular o escribir) y el avance total. Por cada modelo escribe un fichero «Results» en una carpeta
   **junto a los modelos** («Batch Compute Results Text Files» o «… Excel Files»): en texto, una sección por rotura
   (su título, la cabecera con las unidades y una fila por bloque); en Excel, una hoja por rotura; en probabilístico,
   una fila por muestra (los 500 del tutorial 5) y, como última, el bloque de las medias. «Si no se forma un bloque
   válido, el FS = N/A y los demás valores también; lo que depende de la junta basal es N/A si no la hay». Los
   ficheros del tutorial 7 (tutoriales 1, 3 y 4 deterministas; 5 y 6 probabilísticos) están en
   `../Referencias/Ejemplos/`; sus números, con 15 cifras, ya los transcriben los tests de las specs 004, 005, 006, 007,
   008 y 012 (regla 1).
2. **El código de hoy.** La API de la 001 tiene 83 operaciones de las specs 001 a 016 y 018 (`api/ops/`, `OPERATIONS`,
   `call`): RF-2 está casi entero. Faltan: listar los proyectos abiertos, convertir unidades y el lote; docstring en
   `undo`, `redo` y `toppling_blocks_export`; `call` deja pasar cualquier excepción (un argumento mal escrito da un
   `TypeError` sin tratar); `mcp_server/` no existe aunque `pyproject.toml` declara el extra `[mcp]` (`mcp` ≥ 2.1, < 3,
   MIT, compatible con AGPL; el `.venv` tiene la 2.3). La tabla de resultados de la 010 (`results_table` con
   `columns="all"`) ya da las columnas de las specs 004–006 en el orden de la salida por lotes de la referencia (su
   decisión 6) y su exportación escribe .xlsx de una hoja sin dependencias (su decisión 2).
3. **OGR InfraBlock** terminó el 2026-12-12 su spec 015 (API, MCP, lotes y automatización) con el mismo esqueleto
   (espacio de trabajo, `call`, mensajes, historial, ventana): su catálogo de operaciones, su canal con la ventana, sus
   trabajos y sus herramientas MCP generadas de las operaciones se siguen aquí, adaptados. Esa parte es igual en un
   talud y en un túnel: se avisa a la propietaria (regla 6, «No reescribas aquí lo que es de OGR-CoreBlock») y se deja
   escrita una petición para llevarla a OGR-CoreBlock (`../../Promps/`); esta spec no espera a ella.

**API (RF-1 a RF-6)**

4. **Lista cerrada de operaciones** (RF-2). La de `OPERATIONS` más `project_list` (los proyectos abiertos: id,
   fichero, si cambió, unidades), `units_convert` (decisión 7) y `batch_run` (decisión 18). La optimización del
   sostenimiento va con `bolt_patterns_set` (spec 009) y la persistencia y el banco con `bench_set` (spec 013): no hacen
   falta operaciones nuevas.
5. **Catálogo de operaciones** (`api/catalog.py`): de cada operación, su clase (`read`: no cambia nada; `edit`: un
   paso del historial; `history`: se mueve en el historial; `compute`: guarda resultados sin paso; `file`: escribe un
   fichero; `project`: crea, abre, guarda o cierra) y su **ejemplo** (los argumentos de una llamada real), las que son
   largas (trabajos, decisión 16), las que quitan algo (anotación «destructiva» de MCP), la descripción de los
   parámetros comunes, los parámetros que son rutas (decisión 13) y los que una llamada de fuera no puede dar (funciones
   de cancelación, avance y traducción). Un test ejecuta todos los ejemplos en orden sobre el proyecto por defecto:
   cada ejemplo funciona (la documentación no miente), cada `edit` añade exactamente un paso (RF-5) y cada `read` deja
   el proyecto como estaba.
6. **Errores** (RF-3). `call` comprueba los argumentos contra la firma antes de llamar (uno que sobra o que falta:
   `api.argument_unknown` / `api.argument_missing`, con su nombre y los que hay) y convierte cualquier excepción que no
   sea un error del proyecto en `api.internal` (con su tipo y su texto); la cancelación de un cálculo pasa tal cual.
   `api/errors.py` da un error como `{code, message, field, value, reason}`: `field`, la ruta del campo
   (`model.slope.face.dip`) o el argumento; `value`, lo rechazado cuando el mensaje lo nombra; `reason`, el texto sin el
   campo delante. La validación es la del núcleo, la misma que usa la ventana.
7. **Unidades** (RF-4). Toda descripción de herramienta termina con «Values in internal units: kN, kPa, m, kN/m3,
   degrees.». `units_convert(values, quantity, units, to)` pasa números de internas a las de un sistema (`to="units"`)
   o al revés (`to="internal"`), con OGR-CoreBlock 012 (`api/units.py`): la conversión se pide explícitamente. Las
   operaciones de resultados de la 010 ya dan, además, la tabla en las unidades del proyecto.
8. **Deshacer** (RF-5). Toda operación `edit` pasa por `Document.edit` (un paso con nombre, el de la ventana): el test
   del catálogo lo comprueba en todas; por MCP con la ventana abierta el paso entra en el historial de la ventana y se
   deshace con Ctrl+Z (test del canal).
9. **Igualdad** (RF-6). La ventana ya edita y calcula por las operaciones de la API (001, RF-35): un test compara los
   resultados del proyecto por defecto y del tutorial 1 por la API, por la ventana, por MCP (cliente en memoria del SDK)
   y por el lote (su fichero), bit a bit.
10. **Python** (H1). `ogr_suprablock.api.client.Api`: un objeto con su espacio de trabajo cuyos métodos son las
    operaciones (`api.slope_geometry_set(p, face={"dip": 60})`), con `help(nombre)` (docstring, clase y ejemplo) y los
    errores como `ClientError` con `info` (campo, valor, motivo). En inglés, como la API (no importa `i18n`).

**Servidor MCP (RF-7 a RF-11)**

11. **Orden y transporte** (duda 1). `ogr-suprablock-mcp` (como `ogr-data-mcp` y `ogr-infrablock-mcp`) y `python -m
    ogr_suprablock.mcp_server`, por `stdio`, con `--workdir` (por defecto, la carpeta actual), `--no-window`,
    `--log-file` y `--version`. Sin el SDK instalado dice cómo instalar el extra y sale con el código 3; una carpeta de
    trabajo que no existe, código 2. Nada por la salida estándar, que es el protocolo.
12. **Herramientas generadas de las operaciones**, no escritas a mano: el esquema sale de la firma de cada operación
    (los tipos, por el SDK), la descripción de su docstring con la línea de unidades (RF-4) y su ejemplo del catálogo,
    y la de cada parámetro del catálogo o del propio docstring, que lo nombra (un test lo exige). Los parámetros que no
    se pueden mandar no se publican. `project_id` se puede omitir con un solo proyecto abierto. Herramientas propias:
    `server_info` (RF-8: a dónde van las llamadas, la carpeta de trabajo, las unidades y los proyectos abiertos),
    `job_get`, `job_cancel` y `job_list` (RF-10); la guía corta va en las instrucciones del servidor y la entera como
    recurso `ogr-suprablock://guide`.
13. **La carpeta de trabajo** (RF-9). Toda ruta que llega a una herramienta (los parámetros de ruta del catálogo:
    `path`, `paths`, `output_folder`) se toma desde la carpeta de trabajo si es relativa y se resuelve (`..` y enlaces);
    si queda fuera de la carpeta, la herramienta no se ejecuta y da `mcp.outside_workdir` con la ruta y la carpeta. Lo
    mismo cuando la llamada va a la ventana: lo comprueba el servidor antes de mandarla. Una carpeta de proyectos dada
    al lote solo se recorre dentro de la de trabajo.
14. **La ventana como destino** (RF-8). La ventana abre al arrancar un canal local del sistema (tubería con nombre en
    Windows, socket Unix en los demás) con `multiprocessing.connection` de la biblioteca estándar, autenticado con una
    clave aleatoria; la dirección, la clave, el proceso y la versión van en un fichero de descubrimiento en la carpeta
    de ajustes del usuario, solo legible por él (la de `OGR_SETTINGS_DIR` en los tests), que se borra al salir. El
    servidor, en cada llamada, mira si hay ventana: si la hay, le manda la operación y sus argumentos; si no, la hace en
    sus proyectos propios. Descartado: TCP local con testigo (OGR Slip2D) — abre un puerto; ampliar el `QLocalServer` de
    la instancia única — el servidor MCP no puede importar Qt.
15. **Lo que hace la ventana con una llamada.** La pone en cola y la ejecuta en su hilo, una cada vez y en el orden de
    llegada (dos clientes se ordenan; lo que el usuario hace en la ventana va al mismo hilo: nada se pierde), con la
    misma `call` de sus acciones; después: un proyecto nuevo o abierto, en su ventana; uno cerrado, su ventana cerrada;
    otro cambio, la ventana del proyecto lo muestra y calcula como tras un cambio suyo («Cálculo automático»). Los
    cálculos largos corren con el diálogo de avance de la ventana, que tiene Cancelar.
16. **Trabajos** (RF-10). `compute`, `sensitivity_run` y `batch_run` corren en un hilo del servidor: si terminan en 2 s
    se responde su resultado; si no, `{job_id, state: running}`. `job_get` da el estado (`running`, `done`, `failed`,
    `cancelled`), el avance (hecho y total; por la ventana, `null`), el resultado o el error; `job_cancel` lo para (por
    la ventana, como su Cancelar), y un cálculo cancelado deja los resultados como estaban; `job_list` los lista.
    Mientras un trabajo calcula sobre los proyectos propios, las demás llamadas esperan su turno.
17. **Sin red** (RF-11). El canal es local (decisión 14) y el servidor solo habla por `stdio`: un test comprueba que
    `mcp_server/` y el canal no importan `socket`, `http`, `urllib`, `ssl` ni clientes de red, que la familia del
    canal es la tubería o el socket Unix, nunca `AF_INET`, y que una sesión entera del servidor no abre ninguna
    conexión fuera del equipo (el bucle de `asyncio` abre en Windows su par de sockets de bucle local, 127.0.0.1:
    es suyo y no sale del equipo; hallado al implementar, T9).

**Cálculo por lotes (RF-12 a RF-18)**

18. **`batch_run(paths, output_folder, kind="xlsx")`** (duda 2): cada ruta es un `.ogrsb` o una carpeta (sus `.ogrsb`,
    sin subcarpetas), en el orden dado. La carpeta de salida es **una, elegida** (la mejora de la spec: nada se escribe
    junto a los proyectos sin pedirlo): en la API, en MCP y en la línea de órdenes es obligatoria; la ventana propone
    «Batch Results» junto al primer proyecto, a la vista y editable antes de «Calcular». Se crea si no existe; si no se
    puede escribir en ella, el lote no empieza y dice por qué (`batch.output_not_writable`). Un mismo fichero dos veces
    (también por una carpeta) se calcula una vez y se avisa (`batch.duplicate`). Una cola vacía: `batch.empty`.
19. **El fichero de cada proyecto** (RF-13, RF-14): `<carpeta>/<nombre> results.xlsx` (una hoja por rotura activa,
    «Wedge», «Planar», «Toppling», con su nombre traducido desde la ventana) o `… results.csv` (una sección por rotura:
    su título, la cabecera y las filas, y una línea en blanco), como la referencia. Las filas son las de la tabla de la
    010 con **todas** sus columnas y sin filtro (`results_table(columns="all", filtered=False)`, lo mismo que «Exportar
    todo»): los valores enteros en las unidades del proyecto y la unidad en la cabecera; en probabilístico, una fila
    por bloque de cada muestra con el número de muestra y los valores muestreados (spec 012). «N/A» donde no hay valor:
    lo que la fila no tiene, las columnas de la junta basal de una cuña sin junta basal (la tabla de la 010 escribe 0
    como la referencia; su ayuda dice N/A y la spec lo pide) y, si una rotura no forma ningún bloque, una fila con
    «N/A» en cada columna (y el motivo en los avisos). Un FS infinito se escribe como en la exportación de la 010. Dos
    proyectos de carpetas distintas con el mismo nombre: el segundo, `<nombre> (2) results…`.
20. **El resumen** (RF-13): `batch summary.xlsx` (o `.csv`) en la carpeta de salida, una fila por proyecto: proyecto,
    fichero, estado, tipo de análisis (determinista o probabilístico) y, por cada rotura (cuña, plana, vuelco), el FS
    mínimo y su bloque crítico en determinista o la probabilidad de rotura en probabilístico («N/A» si la rotura no
    está activa o no forma bloque), el fichero de resultados y los avisos. **R03-04**: antes del fichero de resultados,
    «Bolt Pattern Spacing» / «Espaciado de la malla», la separación aplicada («0.50 m × 0.3333 m»; con varias mallas,
    una detrás de otra). Va como texto con su unidad porque cada proyecto de la cola puede llevar otra.
21. **Estados y errores** (RF-16, RF-17): «Computed», «Calculation failed» (un análisis falló: se escribe lo demás y su
    motivo), «Not opened» (no se pudo leer, también un formato posterior: el motivo de la 001), «Not written» (no se
    pudo escribir su fichero), «Not computed» (tras Cancelar) y «Duplicate». Un proyecto que falla queda anotado y el
    lote sigue. Avisos: lo que no se formó (la razón de cada rotura sin bloques) y los análisis que fallaron.
22. **Sin tocar los proyectos** (RF-15): cada proyecto se abre en un espacio de trabajo propio del lote (nunca en los
    de la ventana), se calcula con `compute(everything=True)` y se cierra sin guardar; uno de formato antiguo se
    convierte en memoria. Un test compara los bytes y la fecha de cada fichero antes y después.
23. **Avance y Cancelar** (RF-16): `progress(hecho, total)` por fichero y `cancelled()` entre ficheros y dentro del
    cálculo de cada uno (el de un probabilístico para entre muestras); tras Cancelar, los que faltan quedan «Not
    computed» y el resumen se escribe igual.
24. **Línea de órdenes** (RF-18): `ogr-suprablock-batch FICHEROS… --output CARPETA [--format xlsx|csv]` y `python -m
    ogr_suprablock --batch …` (la misma función, sin abrir Qt). Escribe una línea por proyecto con su estado; sale con 0
    si todos se calcularon, 1 si alguno falló y 2 si los argumentos no valen.
25. **Ventana**: «Archivo → Cálculo por lotes…» abre un diálogo no modal: la cola (Añadir proyectos…, Añadir carpeta…,
    Quitar, Vaciar), el formato de salida (Excel o CSV, desplegable con el valor en `itemData`), la carpeta de salida
    (con «Examinar…»), «Calcular» (en segundo plano, avance por fichero y Cancelar), los terminados (uno por proyecto
    con su estado), los avisos y «Abrir carpeta de resultados». Lo gris dice por qué (cola vacía, sin carpeta de salida,
    nada calculado aún).
26. **El idioma de los ficheros**: el de la ventana desde la ventana (títulos de columna y de hoja, estados, avisos;
    como la exportación de la 010); inglés desde la API, MCP y la línea de órdenes.
27. **Excel de varias hojas** (duda 4): el escritor de la 010 (`api/export.py`, ECMA-376 con la biblioteca estándar)
    pasa a escribir un libro de varias hojas; ninguna dependencia nueva. CSV con BOM, coma y punto decimal, como la 010.
28. **Variaciones de un proyecto** (duda 3): fuera de alcance; el lote calcula solo ficheros guardados. Una tabla de
    variaciones se hace con la API de Python (la guía lo muestra) o con el análisis de sensibilidad de la 011.

**Validación y rendimiento**

29. **Tutorial 7, deterministas** (RNF b). Los proyectos de los tutoriales 1, 3 y 4 se construyen con los datos que ya
    transcriben los tests de las specs 004–008, se guardan como `.ogrsb` y se calculan por el lote en CSV. Cada columna
    del fichero de la referencia se compara con la nuestra por su título (una tabla título → clave: «Force (Joint 1)» es
    «Normal Force (Joint 1)»…), y cada fila por sus juntas (la referencia numera las cuñas en su propio orden), con
    1e-6 relativo (la tolerancia de las specs 004–006; 15 cifras en la referencia). No se comparan, con su motivo: el
    «Slope Angle» de la plana y del vuelco (la referencia escribe 0 con una cara de 70°: test de la 005) y las columnas
    de la junta basal (N/A aquí, 0 allí: decisión 19). Las sumas del vuelco que el fichero de texto escribe con «?»
    (la Σ perdida al guardarlo en Latin-1: «Σ Sliding Block Vol.») sí se comparan. La línea de intersección se
    compara como línea: la referencia escribe su sentido hacia arriba (inmersión −51,84, dirección 256,40) y la 004 el
    de hacia abajo (51,84, 76,40). El vuelco del tutorial 3 no se compara: la spec 007 lo encontró no reproducible
    (su decisión 2, anomalía avisada entonces: 0,705 aquí, 0,217 allí); su cuña y su plana sí, a 15 cifras.
    Comprobado al implementar (T6): todo lo demás coincide dentro de 1e-6.
30. **Tutorial 7, probabilísticos** (RNF b). Los tutoriales 5 y 6 (sus modelos, de los tests de las specs 012 y 013,
    con 500 muestras de Monte Carlo como sus ficheros) por el lote: la probabilidad de rotura de cada rotura que da
    nuestro fichero, frente a la que dan las filas del suyo (sin la fila de las medias), dentro de 3 errores típicos
    binomiales combinados (la tolerancia de la 012; sus generadores son otros), y la distribución del FS de la plana
    del tutorial 5 con Kolmogorov-Smirnov de dos muestras al 0,01, como la 012.
31. **Rendimiento**: el lote de los tutoriales 1, 3 y 4 en < 5 s (test de tiempos); el servidor MCP construido (sus
    herramientas y la guía) en < 2 s desde un proceso nuevo (test de tiempos). Hallado al implementar (T9): el
    servidor tardaba 2,4–2,6 s, 0,8 s de ellos en importar los optimizadores de SciPy por el `brentq` del vuelco
    (specs 006 y 018); ahora se importan la primera vez que el vuelco los usa, sin cambiar ningún número (≈ 1,8 s).

**Capas**

32. `api/catalog.py`, `api/errors.py`, `api/bridge.py` (cliente y servidor del canal, solo biblioteca estándar),
    `api/jobs.py`, `api/client.py`, `api/ops/batch.py`, `api/batch_cli.py` (sin Qt, `mcp` ni `i18n`); `mcp_server/`
    (solo la API y el SDK); `gui/agent_bridge.py`, `gui/batch_dialog.py`. El test de capas lo comprueba.
33. **Formato de proyecto**: no cambia (sigue en 16): el lote no guarda nada en el proyecto.

## Dudas abiertas

Ninguna: las cuatro del borrador se cierran en las decisiones 11 (orden `ogr-suprablock-mcp`), 18 (una carpeta de
salida elegida, propuesta por la ventana), 28 (solo ficheros guardados) y 27 (.xlsx sin dependencia nueva, y CSV).
