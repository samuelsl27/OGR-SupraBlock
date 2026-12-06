# Spec 017 — API, servidor MCP y cálculo por lotes

> Estado: borrador (2026-12-06), pendiente de aprobación de la propietaria.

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

La necesitan (dependencia dura): ninguna todavía.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Todo lo que se hace en la ventana debe poder hacerse sin ella: desde un script, desde un agente de IA
por el protocolo MCP y en lote sobre muchos proyectos. Como en OGR Data y OGR Slip2D, la API es una
capa de **operaciones con nombre** sobre el modelo de proyecto (spec 001), sin Qt, y el servidor MCP
expone una herramienta por operación. El cálculo por lotes calcula varios proyectos guardados y
escribe sus resultados en CSV o Excel. Se mejora a la referencia en que el lote no escribe dentro de
los ficheros de entrada ni junto a ellos sin preguntarlo, y en que la API es la misma que usa la
ventana (un solo camino de cálculo).

Referencias: el modelo de capas y de servidor MCP de la suite (`AGENTS.md` de OGR Data, solo lectura;
el servidor de OGR Slip2D); análisis de interfaz del programa de referencia (`../Referencias/`,
captura 178; `02_cinta_y_menus.md`, «Batch Compute») y su ayuda descargada (tema «Batch Compute» y
tutorial 7, cuyos ficheros de resultados están en `../Referencias/Ejemplos/`).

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
- **RF-2** (ubicuo): EL SISTEMA ofrecerá en la API operaciones con nombre para: crear, abrir, guardar, cerrar y validar proyectos; leer y cambiar los ajustes del proyecto; la geometría y las propiedades del talud; familias, orientaciones y propiedades de junta; importar juntas; agua y superficie freática; presiones, sismo, cargas puntuales y punto de aplicación; propiedades de bulones, mallas, bulones sueltos, gunita y optimización; filtro de modos y escalado; calcular; leer resultados (resumen, tabla con filtro, detalle de un bloque, detalle de vuelco); sensibilidad, probabilístico, persistencia y diseño de banco; datos de gráficas; informe; exportar CSV, Excel y DXF; deshacer y rehacer.
- **RF-3** (ubicuo): EL SISTEMA validará en la API los mismos rangos y reglas que la interfaz y devolverá los errores con el campo, el valor y el motivo, sin excepciones sin tratar.
- **RF-4** (ubicuo): EL SISTEMA trabajará en la API en las unidades internas (kN, kPa, m, kN/m³, grados) y lo dirá en la descripción de cada operación; la conversión a la unidad del proyecto se pide explícitamente.
- **RF-5** (ubicuo): EL SISTEMA hará que cada operación de cambio de la API sea una entrada de deshacer con nombre, la misma que produciría la interfaz.
- **RF-6** (ubicuo): EL SISTEMA dará con la API exactamente los mismos resultados que la interfaz con el mismo proyecto (un solo camino de cálculo).

Servidor MCP:

- **RF-7** (ubicuo): EL SISTEMA tendrá un servidor MCP por stdio con una herramienta por operación de la API, con descripciones en inglés que dicen unidades, valores por defecto y efectos, y una guía como recurso.
- **RF-8** (opcional): DONDE el programa esté abierto, EL SISTEMA hará que las llamadas MCP actúen sobre su ventana: el usuario ve cada cambio y puede deshacerlo; una herramienta dice a dónde va la siguiente llamada.
- **RF-9** (ubicuo): EL SISTEMA limitará el servidor MCP a una carpeta de trabajo dada al arrancar para abrir y guardar ficheros, y rechazará rutas fuera de ella.
- **RF-10** (estado): MIENTRAS un cálculo largo (probabilístico, banco, lote) esté en marcha por MCP, EL SISTEMA devolverá un identificador de tarea que se consulta y se cancela.
- **RF-11** (ubicuo): EL SISTEMA no hará llamadas de red desde el servidor más allá del propio protocolo.

Cálculo por lotes:

- **RF-12** (ubicuo): EL SISTEMA tendrá «Batch compute» / «Cálculo por lotes» en el menú Archivo, en la API y en MCP, con una cola de proyectos a la que se añaden y quitan ficheros, el formato de salida (CSV o Excel) y la carpeta de salida.
- **RF-13** (ubicuo): EL SISTEMA escribirá por proyecto un fichero de resultados con una sección por rotura activa y una fila por bloque (por muestra en probabilístico) con las columnas de los resultados de las specs 004–006 y sus unidades, y un resumen con el FS mínimo o la probabilidad de cada rotura de cada proyecto.
- **RF-14** (ubicuo): EL SISTEMA escribirá «N/A» en los valores que no se forman o no aplican (sin bloque, sin junta basal) y nunca un cero en su lugar.
- **RF-15** (ubicuo): EL SISTEMA no modificará los ficheros de proyecto de la cola.
- **RF-16** (estado): MIENTRAS el lote esté en marcha, EL SISTEMA mostrará el progreso por fichero, los terminados y los avisos (no se pudo leer, no se formó bloque, error de cálculo), y permitirá cancelar entre ficheros.
- **RF-17** (no deseado): SI un proyecto de la cola falla, ENTONCES EL SISTEMA lo anotará con el motivo y seguirá con los demás.
- **RF-18** (ubicuo): EL SISTEMA permitirá lanzar el lote desde la línea de órdenes con la lista de ficheros, el formato y la carpeta de salida.

## Requisitos no funcionales

- Validación numérica: (a) identidad interfaz = API = MCP = lote en el proyecto por defecto y en los
  tutoriales (mismos números bit a bit); (b) los ficheros de resultados del tutorial 7 del programa de
  referencia (proyectos de los tutoriales 1, 3 y 4 en determinista, y 5 y 6 en probabilístico) se
  reproducen: deterministas columna a columna con la tolerancia de las specs 004–006; probabilísticos
  con la tolerancia estadística de la spec 012.
- Rendimiento: el lote de los tres proyectos deterministas de los tutoriales en < 5 s; arranque del
  servidor MCP en < 2 s.
- Documentación: cada operación con su docstring y su ejemplo; la guía MCP en inglés.
- Seguridad: el servidor solo lee y escribe en su carpeta de trabajo; ningún dato sale del equipo.

## UX

Reglas: B2 (el lote en segundo plano con Cancelar), B6, B7 (el lote está en el menú y en el buscador),
B9 (las llamadas MCP se deshacen en la ventana), B12.

Lista por pieza (Block):
- [ ] La acción está en un menú y en el buscador de órdenes.
- [ ] Lo deshabilitado dice por qué.
- [ ] Los colores de bloques, familias y estados coinciden con el resto de vistas y se distinguen también sin color.
- [ ] Cada número lleva su unidad o criterio.
- [ ] Cambiar un dato recalcula y redibuja (o muestra progreso y Cancelar).
- [ ] Las entradas numéricas seleccionan al entrar y validan en línea.
- [ ] Escape cierra solo el editor activo; todo se deshace.
- [ ] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [ ] Ningún nombre del programa de referencia (regla 9).

Lista de OGR-GUI que aplica: Diálogo (cola del lote), Acción y entrada de menú, Proceso largo, Texto.

## Casos límite

- Dos clientes MCP a la vez sobre el mismo proyecto: las llamadas se serializan.
- El usuario edita en la ventana mientras un agente llama por MCP: cada cambio entra en el historial en orden; ninguno se pierde.
- Proyecto de una versión antigua en el lote: se convierte en memoria (spec 001) sin tocar el fichero.
- Lote con el mismo fichero dos veces: se calcula una vez y se avisa.
- Carpeta de salida sin permiso: el lote no empieza y dice por qué.

## Fuera de alcance

- Un lenguaje de guiones propio dentro del programa (la API de Python lo cubre).
- Servidor MCP por red (HTTP) y autenticación.
- Cálculo distribuido en varios equipos.

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Los ficheros del tutorial 7 reproducidos dentro de tolerancia.
- [ ] Demostración manual: un agente MCP construye el proyecto por defecto y la ventana lo muestra; un lote de cinco proyectos.
- [ ] Lista UX marcada.

## Dudas abiertas

- [NECESITA ACLARACIÓN: nombre de la orden del servidor MCP (`ogr-suprablock-mcp`, como `ogr-data-mcp`).]
- [NECESITA ACLARACIÓN: ¿el lote escribe por defecto en una carpeta junto a cada proyecto (como la referencia) o en una carpeta única elegida?]
- [NECESITA ACLARACIÓN: ¿el lote acepta también variaciones de un proyecto (por ejemplo, una tabla de buzamientos) o solo ficheros guardados?]
- [NECESITA ACLARACIÓN: ¿Excel como .xlsx necesita una dependencia nueva (licencia compatible con AGPL); se acepta o basta CSV?]
