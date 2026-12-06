# Spec 001 — Ventana, proyecto y esqueleto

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

Fase 1 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-001 Esqueleto del paquete, runner de tests y reglas del repositorio | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| C-012 Unidades | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| C-009 Normas de diseño y coeficientes parciales | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.3.0` o posterior |

La necesitan (dependencia dura): S-002, S-003, S-017.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

OGR SupraBlock calcula a la vez la rotura en cuña, la plana y el vuelco de un talud rocoso sobre un
único modelo. Esta spec crea lo que las demás necesitan para existir: el paquete con su runner de
tests y las reglas de la suite comprobadas por tests (regla 9, SPDX, `tr()`, toda acción en un menú),
el modelo de proyecto y su fichero JSON, la ventana principal con la apariencia de OGR-GUI, deshacer
y rehacer, idioma, temas, buscador de órdenes, el diálogo de ajustes del proyecto y el cálculo
automático. El programa de referencia arranca con un modelo válido ya calculado y recalcula al
aceptar cada diálogo; eso se toma. Lo que se mejora: abrir un fichero no lanza otra copia del
programa, la cinta no pierde el foco, nada sale gris sin decir por qué (análisis de interfaz del
programa de referencia en `../Referencias/`, `01_ventana_y_flujo_de_trabajo.md`, `05_lecturas…`,
capturas 000, 001, 010–013, 020–032, 061).

Depende de: OGR-CoreBlock 012 (unidades) y 009 (normas de diseño), y de `ogr_ui` (temas, iconos,
`tr()`, barra de estado, `disabled_reasons`, tareas en segundo plano, preferencias). Las specs
002–017 cuelgan de esta.

## Usuarios / actores

- Geotécnico o ingeniero de minas que estudia la estabilidad de un talud o de un banco.
- Docente que enseña las tres roturas con un caso que ya funciona al abrir el programa.
- La API y el servidor MCP (spec 017), que usan el mismo modelo de proyecto sin ventana.

## Historias de usuario

- H1: Como geotécnico quiero que al abrir el programa haya un talud con juntas ya calculado, para
  editar un caso en vez de construirlo desde cero.
- H2: Como geotécnico quiero guardar y abrir proyectos en un fichero legible, y tener varios abiertos
  en la misma ventana, para comparar alternativas.
- H3: Como geotécnico quiero deshacer cualquier cambio del modelo, para probar sin miedo.
- H4: Como usuario quiero encontrar cualquier orden escribiendo su nombre, para no buscarla en los menús.
- H5: Como usuario quiero ver el FS mínimo de cada rotura en la barra de estado mientras edito.
- H6: Como usuario quiero la interfaz en español o en inglés y en tema claro u oscuro.

## Requisitos funcionales (EARS)

Esqueleto y reglas:

- **RF-1** (ubicuo): EL SISTEMA tendrá un runner de tests propio que ejecuta toda la suite en paralelo o en serie y termina con sus totales y `Failed: 0` como veredicto.
- **RF-2** (ubicuo): EL SISTEMA tendrá un test que falla si un archivo versionado nombra a la empresa del programa de referencia, a cualquiera de sus programas o a sus extensiones de fichero (regla 9), con la única excepción de las líneas marcadas `rule 9:`.
- **RF-3** (ubicuo): EL SISTEMA tendrá tests que fallan si un archivo de código no lleva la cabecera SPDX, si un texto visible no pasa por `tr()` o no tiene su español, y si una acción no está en la barra de menús.
- **RF-4** (ubicuo): EL SISTEMA separará las capas `core → api → {gui, mcp_server}` y un test fallará si el núcleo o la API importan Qt, VTK o el SDK de MCP.

Proyecto y fichero:

- **RF-5** (evento): CUANDO el usuario cree un proyecto nuevo o arranque el programa, EL SISTEMA abrirá el «proyecto por defecto» ya calculado: talud 65/185 de 15 m de altura y 25 m de longitud, cara superior 0/185 con berma de 7,5 m, inclinación general de la base 36°, sin grieta, peso específico 26 kN/m³, una familia con las orientaciones 45/125, 70/225, 30/185 y 60/5 y una propiedad de junta Mohr-Coulomb (c = 0, φ = 35°), que forma una cuña, un bloque plano y un vuelco (captura 001).
- **RF-6** (ubicuo): EL SISTEMA guardará el proyecto en un fichero JSON legible, con la versión del formato, la versión del programa, la etiqueta de OGR-CoreBlock usada y la unidad de visualización, con extensión `.ogrsb`, y con los resultados del análisis (spec 001, decisión del 2026-12-06).
- **RF-7** (evento): CUANDO el usuario abra un fichero de una versión anterior del formato, EL SISTEMA lo convertirá a la actual sin perder datos y lo dirá en la barra de estado.
- **RF-8** (no deseado): SI el fichero no es válido (JSON roto, versión futura, campo fuera de rango), ENTONCES EL SISTEMA no abrirá nada y dirá qué campo falla y por qué, sin cerrar los documentos abiertos.
- **RF-9** (evento): CUANDO el usuario abra un fichero teniendo otro abierto, EL SISTEMA lo abrirá como otro documento en la misma ventana (pestaña), sin lanzar otra instancia del programa.
- **RF-10** (evento): CUANDO el usuario cierre un documento con cambios del modelo sin guardar, EL SISTEMA preguntará si guardar; los cambios solo de visualización (vista, gráficas, contornos) no cuentan como cambios.
- **RF-11** (ubicuo): EL SISTEMA ofrecerá Nuevo, Abrir, Abrir recientes, Abrir la carpeta del fichero, Guardar, Guardar como y Cerrar en el menú «File» / «Archivo».

Deshacer, cálculo y ajustes:

- **RF-12** (ubicuo): EL SISTEMA permitirá deshacer y rehacer toda edición del modelo, con el historial nombrado de cada cambio en un desplegable desde el que se vuelve a un punto concreto.
- **RF-13** (evento): CUANDO cambie un dato del modelo (diálogo aceptado o aplicado, carga, sostenimiento, fichero abierto), EL SISTEMA recalculará las roturas activas y actualizará vistas, tabla, estereográfica y barra de estado.
- **RF-14** (opcional): DONDE el usuario haya desactivado el cálculo automático, EL SISTEMA no recalculará hasta la orden «Compute» / «Calcular», y la barra de estado dirá «Resultados sin calcular» mientras los resultados no correspondan al modelo.
- **RF-15** (ubicuo): EL SISTEMA tendrá el diálogo «Project Settings» / «Ajustes del proyecto» con las páginas Unidades (las de OGR-CoreBlock 012; por defecto métrico con tensiones en kPa), Análisis (FS de diseño, por defecto 1; casillas Cuña, Plana y Vuelco, las tres marcadas; definición de orientación con buzamiento real o aparente, spec 005), Cuña (spec 004), Vuelco (spec 006), Estadística (spec 012) y Norma de diseño (OGR-CoreBlock 009; por defecto ninguna).
- **RF-16** (evento): CUANDO el usuario desmarque un análisis en los ajustes, EL SISTEMA dejará de calcularlo y su vista y su pestaña dirán «Análisis desactivado en los ajustes del proyecto».
- **RF-17** (ubicuo): EL SISTEMA permitirá guardar los ajustes actuales como valores por defecto del usuario y volver a los de fábrica.

Ventana:

- **RF-18** (ubicuo): EL SISTEMA tendrá menús en el orden del flujo: Archivo, Editar, Proyecto, Talud, Juntas, Cargas, Sostenimiento, Análisis, Resultados, Ver, Ventana, Ayuda [NECESITA ACLARACIÓN: nombres y orden definitivos], y una barra de herramientas con las órdenes más usadas.
- **RF-19** (ubicuo): EL SISTEMA mostrará en la barra de estado el estado del cálculo, el FS mínimo de cada rotura activa con su icono (o su probabilidad de rotura en probabilístico), el bloque que se ve («Viendo: bloque plano 1»), el filtro de resultados aplicado si lo hay y las coordenadas del cursor en la vista.
- **RF-20** (ubicuo): EL SISTEMA tendrá un buscador de órdenes con atajo de teclado que encuentra por nombre, en el idioma activo y en inglés, toda acción de los menús y la ejecuta.
- **RF-21** (estado): MIENTRAS una orden esté deshabilitada, EL SISTEMA dirá por qué en la barra de estado al pasar sobre ella y en el buscador de órdenes.
- **RF-22** (evento): CUANDO el usuario cambie el idioma (inglés o español) o el tema (claro u oscuro), EL SISTEMA lo aplicará a toda la ventana sin reiniciar y lo recordará en la siguiente sesión.
- **RF-23** (ubicuo): EL SISTEMA no tendrá ninguna orden que dependa de dónde esté el foco: todas responden desde el menú, el buscador y su atajo justo después de cerrar un diálogo.

## Requisitos no funcionales

- Rendimiento: arranque con el proyecto por defecto calculado y dibujado en < 3 s en el PC de
  desarrollo; recálculo determinista y redibujado de las tres vistas en < 400 ms con hasta 20
  orientaciones (B2).
- Validación numérica: los FS del proyecto por defecto deben ser los del programa de referencia con
  los mismos datos: cuña 0,989, plana 1,213, vuelco 0,85 (captura 001, tabla de
  `04_resultados_y_salidas.md`), con la tolerancia que fijen las specs 004–006.
- Fichero: guardar y abrir es idempotente (abrir, guardar y comparar da el mismo JSON); cada versión
  del formato tiene un fichero de ejemplo en los tests que debe seguir abriendo.
- Idiomas: inglés y español completos; los nombres de interfaz se fijan en las dos lenguas.
- Sin red ni telemetría.

## UX

Reglas de la guía de interfaz (`spec/constitution/guia-de-interfaz.md`, que remite a la de
OGR-CoreBlock): B1 (modelo válido al abrir), B2 (cada cambio recalcula), B5 (resultado a la vista en
la barra de estado), B6 (nada gris sin decir por qué), B7 (una orden, un sitio fiable), B8 (entradas
tolerantes; Escape cierra solo el editor activo), B9 (deshacer antes que confirmar; sin otra
instancia), B12 (unidades coherentes).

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

Lista de OGR-GUI que aplica: Diálogo (título, unidades, validación al escribir, botón con verbo,
cabe en 1366×728, «Restaurar»); Acción y entrada de menú (deshabilitada con su porqué, mismo icono y
nombre que en los otros programas); Barra de estado (el color nunca solo, «…» legible entero);
Proceso largo (hilo, Cancelar de verdad); Texto (corto, verbo en el botón).

## Casos límite

- Fichero abierto dos veces: se activa la pestaña existente en lugar de duplicarlo.
- Fichero de solo lectura o en una carpeta sin permiso: Guardar dice por qué y ofrece Guardar como.
- Los tres análisis desmarcados: el sistema no lo permite y dice que al menos uno debe estar activo.
- Cambio de unidades con el proyecto abierto: los valores internos no cambian; se convierten todos los campos, tablas, gráficas e informe a la vez (OGR-CoreBlock 012).
- Deshacer tras abrir otro documento: cada documento tiene su propio historial.
- Cálculo automático desactivado y fichero guardado: el fichero guarda el modelo, no resultados viejos que no le correspondan.

## Fuera de alcance

- Importar los modelos de los programas anteriores del fabricante de referencia (sus formatos son
  propios y no se nombran: regla 9); ver duda.
- Atajos de teclado configurables por el usuario.
- Asistente con IA dentro del programa y comprobación de actualizaciones (sin red).
- Los diálogos de cada dato (specs 002–009) y las vistas y la tabla (spec 010).

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] El proyecto por defecto abre calculado con los tres FS de la referencia dentro de tolerancia.
- [ ] Demostración manual del flujo nuevo → editar → guardar → abrir otro → deshacer, en los dos idiomas y los dos temas.
- [ ] Lista UX marcada.

## Dudas abiertas

- [DECIDIDO 2026-12-06, propietaria: extensión `.ogrsb`. Los resultados del análisis se guardan en el fichero junto al modelo, con la versión del programa y de OGR-CoreBlock que los calculó; al abrir, si el modelo o esas versiones no coinciden, se marcan como desfasados y se recalculan.]
- [DECIDIDO 2026-12-06, propietaria: el buscador de órdenes va en **Ctrl+K** (libre en OGR Slip2D y OGR FEM2D, y habitual para buscar órdenes); Ctrl+Q sigue siendo «Salir», como en el resto de la suite. Decisión delegada en el desarrollo por la propietaria.]
- [NECESITA ACLARACIÓN: ¿barra de menús clásica (como OGR Slip2D) o cinta? La propuesta es menús + barra de herramientas, por la apariencia de OGR-GUI.]
- [NECESITA ACLARACIÓN: ¿se quiere importar modelos de los programas anteriores del fabricante de referencia? Exigiría leer formatos propios sin nombrarlos.]
- [NECESITA ACLARACIÓN: el proyecto por defecto copia el de la referencia para poder contrastarlo; ¿se acepta o se prefiere uno propio con los mismos tres modos de rotura?]
