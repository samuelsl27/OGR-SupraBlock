# Spec 001 — Ventana, proyecto y esqueleto

> Estado: **hecha** (validada el 2026-12-08, con la `v0.1.1` de OGR-CoreBlock fijada; informe en
> `tasks.md`, T33). Aprobada el 2026-12-07 tras la reevaluación. Las respuestas de la clarificación
> están en «Decisiones de la reevaluación», con su evidencia; la propietaria pidió evaluarlas y
> contestarlas y las aprobó el mismo día. **Corregida el 2026-12-17 (RF-14, aviso de OGR InfraBlock del 2026-12-07)**: el
> programa nuevo leía la respuesta del abierto con una sola espera larga; en Windows la tubería solo mueve sus bytes
> dentro de una espera, y la respuesta llegaba al final de los 2 s o no llegaba, con el fichero ya tomado por el abierto
> (dos programas). Ahora espera a pasos de 20 ms, como OGR InfraBlock: la respuesta llega en unas décimas de segundo.
> **Cambiada por R02-04 (2026-12-21)**: RF-25 y la decisión 5 tienen una excepción: la longitud automática del talud
> son 25 unidades de longitud del sistema (25 m o 25 ft), un dato del talud en unidades internas que la API pone al
> elegir el sistema (proyecto nuevo, cambio de unidades en el mismo paso, apertura); con ella marcada, el cambio de
> unidades deja la plana y el vuelco por calcular y lo dice. Formato 22.
> **Cambiada por R02-22 (2026-12-23)**: «Archivo» lleva tras «Abrir reciente» el submenú «Abrir ejemplo» (RF-17), con
> siete casos publicados. Cada uno se abre en su ventana como proyecto nuevo sin archivo, con el nombre del ejemplo y en
> el idioma de la ventana; no va a los recientes y «Guardar» pregunta dónde.
> **Cambiada por R02-23 (2026-12-24)**: los diálogos se abren centrados en su ventana y enteros en su pantalla, sea cual
> sea el resto de ventanas abiertas (`gui/dialog_place.py`); los que recuerdan su sitio siguen igual.
> **Cambiada por R02-25 (2026-12-24)**: «Ver > Tema oscuro» cambia el tema en todas las ventanas y lo recuerda, como las
> preferencias; su marca dice el tema activo, se cambie donde se cambie. «Archivo > Configurar página…» da la cabecera y
> el pie de las vistas impresas (spec 016). Formato 29.
> **Cambiada el 2026-12-25**, a petición de la propietaria para la 0.1.1: «Acerca de OGR SupraBlock» es un diálogo como el
> de OGR InfraBlock y OGR Slip2D (RF-31, decisión 47). Tarea T34.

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
| Runner y comprobación de la regla 9 como piezas del paquete (`ogr_coreblock.testing`), petición de esta spec (cambio de C-001) | OGR-CoreBlock | **dura** para RF-1 y RF-2 | la petición está respondida en `../../Promps/` y la etiqueta que fija este repositorio la incluye |
| Buscador de órdenes común, petición de esta spec | OGR-GUI (llega por el extra `[gui]` de OGR-CoreBlock) | **dura** para RF-28 | OGR-GUI lo publica en una etiqueta, OGR-CoreBlock la fija en su `[gui]` y la etiqueta de OGR-CoreBlock que fija este repositorio la incluye |

C-009 (normas de diseño) deja de ser dependencia de esta spec: la página «Norma de diseño» pasa a la
primera spec que aplica una norma (S-004; ver «Decisiones», 15). El roadmap de Block la cita como
blanda en S-001: se corrige allí si la propietaria lo aprueba.

La necesitan (dependencia dura): S-002, S-003, S-017.

[DECIDIDO 2026-12-07, propietaria: seguir con esta spec aunque las dependencias duras no cuenten
todavía como hechas. Ese día C-001 y C-012 están «Hecho» en el roadmap de OGR-CoreBlock, pero no
existe ninguna etiqueta publicada (falta la `v0.1.0` que fija `pyproject.toml`); C-009, blanda,
también está «Hecho» sin la `v0.3.0`. Hasta que salga la etiqueta se prueba contra el árbol del
núcleo (`--dev-core`), que no vale como evidencia de versión: la spec no se valida ni se cierra sin
la `v0.1.0` fijada.]

Comprobación del 2026-12-08 (tarea T32), con la `v0.1.0` de OGR-CoreBlock publicada (`5f81f42`) e
instalada desde su etiqueta:

- C-001, C-012 y `ogr_coreblock.testing`: **hechas** (roadmap de OGR-CoreBlock «Hecho», versión 0.1.0;
  la petición respondida en `../../Promps/`). La suite pasa sin `--dev-core`.
- Buscador de órdenes: **falta**. OGR-GUI lo publicó en su `v0.2.1` (spec 007 de OGR-GUI, respuesta
  en `../../Promps/`), pero la `v0.1.0` de OGR-CoreBlock fija `ogr-gui` `v0.2.0`; su aviso a
  OGR-CoreBlock para subir el `[gui]` está sin respuesta. RF-28 (y la parte de RF-29 y RF-30 que
  nombra el buscador) no se puede hacer ni validar hasta esa etiqueta.

Comprobación del 2026-12-08 (tarea T31): OGR-CoreBlock publicó la `v0.1.1` (`76021c7`), compatible, con
`ogr-gui` `v0.2.1` en su `[gui]`; este repositorio la fija. Todas las dependencias duras están hechas.
La `v0.1.1` trae además la spec 016 de OGR-CoreBlock (editores comunes) y `--skip-timed`, que esta spec
no usa.

[DECIDIDO 2026-12-08, propietaria: RF-28 escribe el texto del buscador con tres puntos, «Find
Command...» / «Buscar orden...», porque es el de la pieza común de OGR-GUI y lo fija ella (como
«Computing...» en el resto de la suite). Las acciones propias de esta spec siguen con «…» («Open…»,
«Project Settings…»), así que el menú mezcla las dos formas. Descartado: pedir a OGR-GUI que pase a «…»
o pasar las de este programa a tres puntos.]

Última reevaluación: 2026-12-07 (`/sdd-clarify`), contra C-001, C-009 y C-012 terminadas y sus avisos
en `../../Promps/`; OGR-GUI `v0.2.0` (`ogr_ui`); los programas de la suite (OGR Slip2D, OGR FEM2D,
OGR Data y OGR-Core: formato de fichero, deshacer, idioma, recientes, runner, regla 9); la spec I-001
de OGR InfraBlock; las specs 002–017 de este repositorio donde se cruzan; y el análisis de interfaz,
las notas de sesión, la ayuda descargada y los ejemplos instalados del programa de referencia en
`../Referencias/`.

## Contexto y objetivo

OGR SupraBlock calcula a la vez la rotura en cuña, la plana y el vuelco de un talud rocoso sobre un
único modelo. Esta spec crea lo que las demás necesitan para existir: el paquete con su runner de
tests y las reglas de la suite comprobadas por tests (regla 9, SPDX, `tr()`, toda acción en un
menú), el modelo de proyecto y su fichero JSON, la ventana principal con la apariencia de OGR-GUI,
deshacer y rehacer, idioma, temas, buscador de órdenes, el diálogo de ajustes del proyecto y el
**anfitrión del cálculo**: el mecanismo por el que cada análisis (specs 004–006, 012) se registra,
se recalcula al cambiar el modelo, guarda sus resultados y los marca como desfasados.

Esta spec **no calcula ninguna rotura**: las roturas dependen de ella (004–006, por 002 y 003). El
proyecto por defecto se completa y se calcula a medida que llegan sus specs; el contraste de sus
tres FS con el programa de referencia está en las specs 004, 005 y 006.

Lo que se toma del programa de referencia: arranca con un modelo válido, recalcula al aceptar cada
diálogo, guarda las unidades en el proyecto, deshacer con historial. Lo que se mejora: abrir un
fichero no lanza otra copia del programa, ninguna orden depende del foco, nada sale gris sin decir
por qué, los resultados se guardan con el fichero (decisión de la propietaria del 2026-12-06) y
cambiar de unidades no toca los datos (análisis de interfaz en `../Referencias/`,
`01_ventana_y_flujo_de_trabajo.md`, `05_lecturas…`, capturas 000, 001, 010–013, 020–032, 061).

Usa de OGR-CoreBlock la 012 (unidades) y su runner común; de OGR-GUI (`ogr_ui`), temas, `tr()`,
`Preferences`, `PreferencesDialog`, `OgrStatusBar`, `disabled_reasons`, `background`,
`file_folders`, `numbers` y los ayudantes de test `testing.menus` y `testing.texts`.

## Usuarios / actores

- Geotécnico o ingeniero de minas que estudia la estabilidad de un talud o de un banco.
- Docente que enseña las tres roturas con un caso que ya funciona al abrir el programa.
- La API, sin ventana, que hace todo lo que hace la ventana; el servidor MCP y el cálculo por lotes
  la exponen en la spec 017.

## Historias de usuario

- H1: Como geotécnico quiero que al abrir el programa haya un talud con juntas ya calculado, para
  editar un caso en vez de construirlo desde cero.
- H2: Como geotécnico quiero guardar y abrir proyectos en un fichero legible, y tener varios abiertos
  en el mismo programa, para comparar alternativas.
- H3: Como geotécnico quiero deshacer cualquier cambio del modelo, para probar sin miedo.
- H4: Como usuario quiero encontrar cualquier orden escribiendo su nombre, para no buscarla en los menús.
- H5: Como usuario quiero saber siempre si lo que veo está calculado con el modelo actual.
- H6: Como usuario quiero la interfaz en español o en inglés y en tema claro u oscuro.

## Requisitos funcionales (EARS)

Esqueleto y reglas:

- **RF-1** (ubicuo): EL SISTEMA tendrá `tests/_runner.py`, que correrá la suite con el runner común de OGR-CoreBlock (el mismo comportamiento que C-001, RF-8 a RF-17, RF-27 y RF-29 a RF-31: en paralelo por defecto, en serie cada 100 commits, tests de tiempos al final y solos, ventanas cerradas entre tests, ajustes aislados) y terminará con sus totales y `Failed: 0` como veredicto; con `--dev-core` lo dirá antes y después de los totales.
- **RF-2** (ubicuo): EL SISTEMA tendrá un test que recorre todo archivo versionado (contenido de texto, nombre, ruta y metadatos de imágenes y PDF) y falla, con archivo, línea y nombre, ante el nombre de la empresa del programa de referencia, de cualquiera de sus programas o de sus extensiones de fichero, con la lista común de OGR-CoreBlock armada a partir de fragmentos y sin excepciones por línea; las palabras ordinarias de la geotecnia («dip», «slide», «sliding»…) están permitidas.
- **RF-3** (ubicuo): EL SISTEMA tendrá tests que fallan, nombrando el archivo o el texto: si un archivo Python o YAML de la integración continua no empieza por las dos líneas de licencia de la suite (`# SPDX-License-Identifier: AGPL-3.0-or-later` y `# Copyright (C) 2026 Samuel Sáez López`); si un texto visible no pasa por `tr()`, no tiene su español o una clave sobra (`ogr_ui.testing.texts`); y si una acción no está en la barra de menús o está deshabilitada sin su porqué (`ogr_ui.testing.menus`).
- **RF-4** (ubicuo): EL SISTEMA separará las capas `core → api → {gui, mcp_server}`, y un test fallará, nombrando el módulo y la importación, si `core` importa Qt, VTK, `ogr_ui`, `ogr_coreblock.ui`, `ogr_coreblock.units`, `mcp` o una capa superior; si `api` importa Qt, VTK, `ogr_ui`, `ogr_coreblock.ui`, `mcp`, `gui` o `mcp_server`; o si algún módulo nombra `ogr_core` (OGR-Core).

Proyecto y fichero:

- **RF-5** (evento): CUANDO el programa arranque o el usuario elija «Nuevo», EL SISTEMA abrirá el proyecto por defecto: cada sección del modelo con los valores por defecto que da su spec, que juntos forman el caso de la tabla «Proyecto por defecto», con los ajustes por defecto del usuario si los hay (RF-24), y lo calculará si el cálculo automático está activo.
- **RF-6** (ubicuo): EL SISTEMA guardará el proyecto en un fichero de extensión `.ogrsb`, JSON válido según RFC 8259 (sin `NaN` ni `Infinity`) y en UTF-8, con: el identificador y la versión del formato (un entero), la versión del programa y la de OGR-CoreBlock que lo escribieron, la clave del sistema de unidades (OGR-CoreBlock 012), los ajustes del proyecto, cada sección del modelo en unidades internas y los resultados de cada análisis con la huella del modelo y las versiones del programa y de OGR-CoreBlock que los calcularon. Los decimales y demás opciones de visualización no se guardan en él.
- **RF-7** (ubicuo): EL SISTEMA escribirá en los resultados un valor no finito como la cadena `"inf"`, `"-inf"` o `"nan"` y lo leerá de vuelta igual; en los datos del modelo no admitirá valores no finitos.
- **RF-8** (evento): CUANDO el usuario abra un fichero de una versión anterior del formato, EL SISTEMA lo convertirá paso a paso a la actual (una sección que falta toma los valores por defecto de su spec), lo dirá en la barra de estado («Convertido del formato N al M; se guardará en el M») y no reescribirá el fichero hasta que el usuario guarde.
- **RF-9** (no deseado): SI el fichero no es válido (JSON roto, otro formato, versión posterior, un campo que esta versión no conoce, un campo que falta, un valor fuera de rango o no finito en los datos), ENTONCES EL SISTEMA no abrirá nada, dirá qué campo (con su ruta en el fichero) o qué versión lo impide y por qué, y dejará como estaban los proyectos abiertos.
- **RF-10** (ubicuo): EL SISTEMA guardará escribiendo primero un fichero temporal en la misma carpeta y sustituyendo después el anterior, de modo que un fallo al guardar deje intacto el fichero que había; el fallo se dirá con su motivo y ofrecerá «Guardar como».
- **RF-11** (no deseado): SI al guardar el fichero ha cambiado en disco desde que se abrió o se guardó por última vez, ENTONCES EL SISTEMA lo dirá y ofrecerá sobrescribir, guardar como o cancelar.
- **RF-12** (evento): CUANDO se abra un fichero cuyos resultados guardados no correspondan a la huella del modelo o a las versiones del programa y de OGR-CoreBlock en uso, EL SISTEMA los marcará como desfasados y los recalculará si el cálculo automático está activo; si no lo está, los mostrará como «Resultados sin calcular».
- **RF-13** (evento): CUANDO el usuario abra un fichero teniendo otro proyecto abierto, EL SISTEMA lo abrirá en otra ventana del mismo proceso; si ese fichero ya está abierto, activará su ventana en lugar de abrirlo otra vez.
- **RF-14** (evento): CUANDO se lance el programa con un fichero (desde el explorador o la línea de órdenes) y ya haya un proceso del programa abierto por el mismo usuario, EL SISTEMA le pasará el fichero a ese proceso por un canal local del sistema operativo (sin red) y el nuevo proceso terminará; si el proceso abierto no responde en 2 s, el nuevo abrirá el fichero por su cuenta.
- **RF-15** (evento): CUANDO el usuario cierre un proyecto con cambios del modelo sin guardar, EL SISTEMA preguntará una sola vez por ese proyecto con «Guardar», «No guardar» y «Cancelar»; los cambios solo de visualización no cuentan, y un proyecto devuelto con deshacer al estado guardado no tiene cambios.
- **RF-16** (evento): CUANDO el usuario salga del programa, EL SISTEMA cancelará el cálculo en marcha y preguntará, proyecto a proyecto, por los que tengan cambios; «Cancelar» en cualquiera detiene la salida.
- **RF-17** (ubicuo): EL SISTEMA ofrecerá en «File» / «Archivo»: «New» / «Nuevo» (Ctrl+N), «Open…» / «Abrir…» (Ctrl+O), «Open Recent» / «Abrir reciente» (los 8 últimos; uno que ya no existe se quita de la lista y se dice), «Open File Location» / «Abrir la carpeta del fichero» (deshabilitada con su motivo si el proyecto no se ha guardado), «Save» / «Guardar» (Ctrl+S), «Save As…» / «Guardar como…» (Ctrl+Shift+S), «Close» / «Cerrar» (Ctrl+W), «Preferences…» / «Preferencias…» y «Exit» / «Salir» (Ctrl+Q).

Deshacer, cálculo y ajustes:

- **RF-18** (ubicuo): EL SISTEMA permitirá deshacer y rehacer (Ctrl+Z, Ctrl+Y) toda edición del modelo y de los ajustes del proyecto, con una entrada con nombre por diálogo aceptado o aplicado o por orden, hasta 200 pasos por proyecto, cada proyecto con su historial; el historial se ve en un desplegable junto a «Deshacer» y en «Edit» / «Editar» > «History…» / «Historial…», desde donde se vuelve a un punto concreto. El historial no se guarda en el fichero.
- **RF-19** (evento): CUANDO cambie el modelo (una edición, deshacer, rehacer o abrir un fichero) y el cálculo automático esté activo, EL SISTEMA recalculará los análisis activos y avisará a las vistas y a la barra de estado; la huella del modelo no incluye las unidades, los nombres, los colores ni la visualización.
- **RF-20** (opcional): DONDE el usuario desmarque «Auto Compute» / «Cálculo automático» en «Analysis» / «Análisis» (marcado por defecto; preferencia del usuario, no del proyecto), EL SISTEMA no recalculará hasta la orden «Compute» / «Calcular» (F9), la barra de estado dirá «Resultados sin calcular» mientras los resultados no correspondan al modelo, y al volver a marcarlo recalculará lo desfasado.
- **RF-21** (no deseado): SI un análisis falla al calcular, ENTONCES EL SISTEMA dirá en la barra de estado cuál y por qué, mantendrá abierto el proyecto sin tocarlo y seguirá con los demás análisis.
- **RF-22** (ubicuo): EL SISTEMA hará en segundo plano, con progreso y un «Cancel» / «Cancelar» que lo detiene y deja los resultados anteriores marcados como desfasados, todo cálculo que pueda tardar más de 1 s (`ogr_ui.background`).
- **RF-23** (ubicuo): EL SISTEMA tendrá «Project Settings…» / «Ajustes del proyecto…» en «Analysis» / «Análisis», un diálogo con árbol de páginas al que cada spec añade la suya (una página sin campos no se muestra). Esta spec trae «Units» / «Unidades» (los seis sistemas de OGR-CoreBlock 012, por defecto «Metric, stress as kPa», con la lista de unidades que resulta) y «Analysis» / «Análisis» (una casilla por análisis registrado, marcada por defecto; las specs 004–006 añaden la suya).
- **RF-24** (no deseado): SI el usuario intenta aceptar los ajustes con todos los análisis desmarcados, ENTONCES EL SISTEMA no lo aceptará y dirá en la página que al menos uno debe estar activo.
- **RF-25** (evento): CUANDO el usuario cambie el sistema de unidades, EL SISTEMA no cambiará ningún valor interno y escribirá a la vez en el nuevo sistema todo número que muestre (campos, tablas, barra de estado, gráficas e informe), con el símbolo de su unidad (OGR-CoreBlock 012).
- **RF-26** (ubicuo): EL SISTEMA tendrá en el diálogo de ajustes «Defaults…» / «Por defecto…» con «Make current settings the default» / «Hacer de estos los valores por defecto» (los guarda como ajustes de los proyectos nuevos, también el del arranque) y «Restore original program defaults» / «Restaurar los de fábrica» (pone los de fábrica en el diálogo y olvida los del usuario); los datos del modelo (talud, juntas…) no son ajustes y no les afecta.
- **RF-27** (estado): MIENTRAS un análisis esté desmarcado en los ajustes, EL SISTEMA no lo calculará y lo dirá donde se muestren sus resultados («Análisis desactivado en los ajustes del proyecto»).

Ventana:

- **RF-28** (ubicuo): EL SISTEMA tendrá un buscador de órdenes (Ctrl+K, y «Find Command...» / «Buscar orden...» en «View» / «Ver») que encuentra por su nombre, en el idioma activo y en inglés, sin distinguir mayúsculas ni tildes, toda acción de los menús (también las dinámicas, como los recientes) y la ejecuta; una acción deshabilitada aparece con su motivo y no se ejecuta; Escape cierra solo el buscador.
- **RF-29** (estado): MIENTRAS una orden esté deshabilitada, EL SISTEMA dirá por qué en la barra de estado al pasar sobre ella (`ogr_ui.disabled_reasons`) y en el buscador de órdenes.
- **RF-30** (ubicuo): EL SISTEMA tendrá una ventana principal por proyecto con barra de menús, barra de herramientas (Nuevo, Abrir, Guardar, Deshacer con su historial, Rehacer, Calcular, Ajustes del proyecto, Buscar orden) y la barra de estado de OGR-GUI; sin cinta.
- **RF-31** (ubicuo): EL SISTEMA ordenará los menús según el flujo: «File» / «Archivo», «Edit» / «Editar», «View» / «Ver», «Analysis» / «Análisis», «Slope» / «Talud», «Joints» / «Juntas», «Loading» / «Cargas», «Support» / «Sostenimiento», «Results» / «Resultados», «Window» / «Ventana», «Help» / «Ayuda»; un menú aparece con la spec que trae su primera orden, nunca vacío ni con entradas «llegará más tarde». Esta spec trae Archivo, Editar, Ver, Análisis, Ventana (los proyectos abiertos) y Ayuda («About» / «Acerca de», con las versiones del programa, de OGR-CoreBlock y de OGR-GUI, el autor, la licencia, el sitio web de la suite y el aviso de que los resultados deben comprobarse — cambio del 2026-12-25, decisión 47).
- **RF-32** (ubicuo): EL SISTEMA mostrará en la barra de estado el estado del cálculo («Ready» / «Listo», «Computing…» / «Calculando…», «Results not computed» / «Resultados sin calcular», el error de RF-21) y los avisos de esta spec, y dejará en ella el sitio de lo que traen otras specs (FS mínimo de cada rotura, bloque visto, filtro y coordenadas, spec 010; aviso de norma de diseño, spec 004).
- **RF-33** (evento): CUANDO el usuario cambie el idioma (inglés o español) o el tema (claro u oscuro) en «Preferencias…» (`ogr_ui` `PreferencesDialog`), EL SISTEMA aplicará el tema al momento y el idioma sin reiniciar, rehaciendo las ventanas con los mismos proyectos, historiales y resultados, y recordará los dos en la siguiente sesión (`ogr_ui.Preferences`).
- **RF-34** (ubicuo): EL SISTEMA no tendrá ninguna orden que dependa de dónde esté el foco: todas responden desde el menú, el buscador y su atajo con el foco en cualquier parte de la ventana, también justo después de cerrar un diálogo.

API:

- **RF-35** (ubicuo): EL SISTEMA dará en la API, sin ventana, cada operación de esta spec (nuevo, abrir, guardar, cerrar y validar un proyecto; leer y cambiar los ajustes; calcular; deshacer, rehacer e historial), y la ventana las usará en lugar de repetirlas; el servidor MCP y el cálculo por lotes las exponen en la spec 017.

## Requisitos no funcionales

- Rendimiento: del arranque a la ventana con el proyecto por defecto, < 3 s en el PC de desarrollo
  (test de tiempos). El objetivo de B2 (recalcular y redibujar en < 400 ms con hasta 20
  orientaciones) lo miden las specs 004–006 y 010, que traen el cálculo y las vistas.
- Fichero: abrir y guardar sin cambios da los mismos bytes (orden fijo de las claves, sangría de 2,
  salto de línea final); cada versión del formato tiene un fichero de ejemplo en los tests que debe
  seguir abriendo.
- Validación: esta spec no tiene cálculo propio. Lo externo que comprueba es el proyecto por defecto
  (los datos de la tabla, contra la captura 001 y las notas de sesión del programa de referencia) y
  las unidades (de OGR-CoreBlock 012, ya validadas). Los FS del proyecto por defecto (cuña 0,989,
  plana 1,213, vuelco 0,85) se validan en las specs 004, 005 y 006.
- Idiomas: inglés y español completos; los nombres de interfaz se fijan en las dos lenguas.
- Sin red ni telemetría: el canal de RF-14 es local del sistema operativo (tubería con nombre en
  Windows, socket local en Linux y macOS), propio del usuario, y no abre ningún puerto.

## Proyecto por defecto

El caso con que arranca el programa de referencia (captura 001, `_notas_sesion.md` y
`03_dialogos_de_entrada.md` en `../Referencias/`). Cada spec define y prueba su parte; esta tabla es
el contraste de conjunto (RF-5).

| Sección (spec) | Valores |
|---|---|
| Ajustes (001) | Métrico, tensiones en kPa; cuña, plana y vuelco activos |
| Ajustes (004–006, 012) | FS de diseño 1; buzamiento real; cuña tetraédrica sin cuñas de encaje; vuelco por área igual, de bloques, sin par de bulones internos; determinista (hipercubo latino, 1000 muestras, semilla constante 10116); norma «Ninguna» |
| Talud (002) | Origen (0, 0, 0); cara 65/185, altura 15 m, sin voladizo, longitud dada 25 m; cara superior 0/185, berma dada 7,5 m; inclinación general de la base 36°; sin grieta (si se activa: 70/165, distancia 0 m, sin área mínima); peso específico 26 kN/m³ |
| Agua (007) | En seco; sin agua embalsada (cota 0 m, 9,81 kN/m³) |
| Juntas (003) | Una familia, «Joint Set 1»: límites laterales 20° (plana) y 30° (vuelco), espaciado 2,4 m, junta de base «Joint Property 1»; orientaciones 45/125, 70/225, 30/185 y 60/5, todas con «Joint Property 1» |
| Propiedades de junta (003) | «Joint Property 1»: Mohr-Coulomb, c = 0 kPa, φ = 35°, resistencia a tracción 0 kPa, ondulación 0°, con agua subterránea |
| Cargas (008) | Sin presiones ni cargas puntuales; sismo nulo en la dirección del talud; punto de aplicación del vuelco 0,75 / 0,75 / 0,9 |
| Sostenimiento (009) | Ninguno |

Resultado esperado en la referencia (specs 004–006): cuña con las juntas 1 y 2, FS 0,989; plana con
la junta 3, FS 1,213; vuelco con la junta 4, FS 0,85.

## UX

Reglas de la guía de interfaz (`spec/constitution/guia-de-interfaz.md`, que remite a la de
OGR-CoreBlock): B1 (modelo válido al abrir: RF-5), B2 (cada cambio recalcula: RF-19, RF-22), B5 (estado
del cálculo a la vista: RF-32), B6 (nada gris sin decir por qué: RF-17, RF-29), B7 (una orden, un
sitio fiable: RF-28, RF-31, RF-34), B8 (Escape cierra solo el editor activo), B9 (deshacer antes que
confirmar, sin otra instancia: RF-13, RF-14, RF-18), B12 (unidades coherentes: RF-25).

Lista por pieza (Block):
- [x] La acción está en un menú y en el buscador de órdenes.
- [x] Lo deshabilitado dice por qué.
- [x] Los colores de bloques, familias y estados coinciden con el resto de vistas y se distinguen también sin color. (No aplica: esta spec no tiene vistas, spec 010.)
- [x] Cada número lleva su unidad o criterio.
- [x] Cambiar un dato recalcula y redibuja (o muestra progreso y Cancelar).
- [x] Las entradas numéricas seleccionan al entrar y validan en línea. (No aplica: esta spec no tiene entradas numéricas.)
- [x] Escape cierra solo el editor activo; todo se deshace.
- [x] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [x] Ningún nombre del programa de referencia (regla 9).

(Marcada en la validación del 2026-12-08, sobre capturas sin pantalla en los dos idiomas y los dos temas.)

Lista de OGR-GUI que aplica: Diálogo (título, unidades, validación al escribir, botón con verbo,
cabe en 1366×728, «Restaurar»); Acción y entrada de menú (deshabilitada con su porqué, mismo icono y
nombre que en los otros programas); Barra de estado (el color nunca solo, «…» legible entero);
Proceso largo (hilo, Cancelar de verdad); Texto (corto, verbo en el botón).

## Casos límite

- Fichero ya abierto: se activa su ventana (RF-13), también si llega desde el explorador (RF-14).
- Fichero de solo lectura o en una carpeta sin permiso: Guardar dice por qué y ofrece Guardar como
  (RF-10).
- Fichero cambiado en disco por otro programa, la API o el MCP mientras está abierto (RF-11).
- Ruta o nombre con «ñ», tildes o espacios, o en una carpeta sincronizada (OneDrive).
- Fichero con un campo desconocido o de una versión posterior (RF-9); de una versión posterior del
  programa con el mismo formato: se abre y sus resultados se recalculan (RF-12).
- FS infinito de un bloque estable en los resultados (RF-7).
- Los tres análisis desmarcados (RF-24).
- Cambio de unidades con el proyecto abierto: los valores internos no cambian (RF-25); se deshace y
  marca el proyecto como cambiado, pero no deja desfasados los resultados (RF-19).
- Deshacer tras abrir otro proyecto: cada proyecto tiene su historial (RF-18); deshacer hasta el
  estado guardado deja el proyecto sin cambios (RF-15); al pasar de 200 pasos se pierde el más viejo.
- Cálculo automático desactivado y fichero guardado: el fichero guarda los resultados con su huella,
  y al abrirlo se ven como desfasados (RF-12).
- Un análisis que falla (RF-21); salir con un cálculo en marcha (RF-16).
- Lista de recientes con ficheros borrados o movidos (RF-17).
- El proceso abierto que no responde al recibir un fichero (RF-14).
- Cambio de idioma con un diálogo abierto o un cálculo en marcha: se aplica al cerrar el diálogo y
  al terminar o cancelar el cálculo.

## Fuera de alcance

- Importar los modelos del programa de referencia o de sus predecesores: exigiría nombrar sus
  extensiones en el diálogo de abrir (regla 9); los casos de contraste se teclean en los tests.
- Atajos de teclado configurables por el usuario.
- Asistente con IA dentro del programa y comprobación de actualizaciones (sin red).
- Autoguardado y recuperación tras un cierre inesperado (ningún programa de la suite lo tiene; spec
  propia si se quiere).
- Asociar la extensión al programa en el instalador de Windows (RF-14 cubre el lanzamiento con un
  fichero).
- Los diálogos de cada dato (specs 002–009), las vistas, la tabla, los decimales y las opciones de
  visualización (spec 010), el resumen del proyecto (spec 016), y el servidor MCP y el cálculo por
  lotes (spec 017).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde, con la `v0.1.0` de OGR-CoreBlock
      fijada (no con `--dev-core`). (Con la `v0.1.1`: 98 pasados, 0 fallos, 1 omitido.)
- [x] El proyecto por defecto abre con los datos de la tabla que ya tengan su spec.
- [x] Demostración manual del flujo nuevo → editar ajustes → guardar → abrir otro → deshacer, y de
      abrir un fichero desde el explorador con el programa abierto, en los dos idiomas y los dos
      temas. (La propietaria, 2026-12-08.)
- [x] Lista UX marcada.

## Decisiones de la reevaluación

[DECIDIDO 2026-12-07, propietaria: aprobadas todas tal como están. El número es el de la lista de la
clarificación.]

**Ambigüedades**

1. **Runner (RF-1).** Igual que el de OGR-CoreBlock (C-001), sin copiarlo: la suite ya resuelve esto
   con un runner común en un paquete y un `tests/_runner.py` fino en cada programa (OGR Slip2D, OGR
   FEM2D, OGR-GUI y OGR-Core usan `ogr_core.testing.runner`; OGR Data tiene uno propio). Aquí no se
   puede usar OGR-Core, y el de OGR-CoreBlock vive en su `tests/`, fuera del paquete: se le pide que
   lo publique como `ogr_coreblock.testing` antes de etiquetar la `v0.1.0`, que todavía no existe.
   Descartado: copiarlo (dos runners que se separan; principio 1).
2. **Versión del núcleo en el fichero (RF-6).** Se guarda `ogr_coreblock.__version__` (la etiqueta es
   «v» más esa versión). Con `--dev-core` se escribe la del árbol, y el runner ya avisa de que esa
   corrida no vale como evidencia.
3. **Unidades y decimales (RF-6).** Se guarda la clave del sistema (`UnitSystem.key`, «metric_kpa»),
   como el programa de referencia (lo guarda en el proyecto) y como OGR Slip2D, OGR FEM2D y OGR Data.
   Los valores van siempre en unidades internas (aviso de C-012). Los decimales no van al fichero: son
   del usuario, en las opciones de visualización (spec 010, RF-23). En los ejemplos de la referencia no
   aparecen decimales.
4. **Resultados (RF-6).** Una sección por análisis, con la huella del modelo y las versiones que los
   calcularon (decisión del 2026-12-06). Su contenido lo define cada análisis (004–006, 012); las
   muestras del probabilístico también se guardan, como decidió la propietaria en I-001. La referencia
   no guarda resultados (no hay sección de resultados en sus ejemplos) y recalcula al abrir: aquí se
   guardan y se recalcula solo lo desfasado (RF-12).
5. **Qué es un cambio del modelo.** Las unidades se guardan en el fichero, se deshacen y marcan el
   proyecto como cambiado, pero quedan fuera de la huella: no dejan desfasados los resultados (como OGR
   FEM2D, cuya huella excluye unidades, nombres y colores). El cálculo automático es una preferencia del
   usuario: ni se guarda en el proyecto ni se deshace. El FS de diseño es un dato del cálculo (spec 004).
6. **Cálculo automático (RF-20).** La versión de la ayuda descargada (posterior a la evaluada) lo pone
   en el desplegable de «Compute», activo por defecto, con «Results Not Computed» en la barra de estado;
   OGR InfraBlock (I-001, RF-25) lo quiere igual. Aquí: casilla en «Análisis», preferencia del usuario.
   Atajo de «Calcular»: F9, como OGR FEM2D (OGR Slip2D usa Ctrl+T); ninguno de los dos tiene cálculo
   automático.
7. **Buzamiento aparente.** Según la ayuda de la referencia, proyecta cada superficie sobre un plano
   vertical en la dirección de buzamiento del talud y extruye el bloque: un bloque 2D equivalente, para
   la rotura plana. El campo pasa a la spec 005, que ya dice que vive en «Ajustes del proyecto >
   Análisis».
8. **Valores por defecto del usuario (RF-26).** Son ajustes, no datos del modelo: el proyecto por
   defecto conserva su talud y sus juntas (B1 y contraste). Se aplican a los proyectos nuevos, como en
   la referencia («for future projects», ayuda de las opciones de visualización).
9. **Varios proyectos (RF-13).** Una ventana por proyecto dentro del mismo proceso, como OGR Slip2D
   («New Window») y como pide I-001 (RF-12: «activará su ventana»). Pestañas de documento encima de las
   pestañas de análisis de la spec 010 serían dos niveles de pestañas. «Ventana» lista los proyectos
   abiertos (la spec 010 añade sus vistas).
10. **Qué recalcula y redibuja esta spec (RF-19).** El anfitrión recalcula los análisis registrados y
    avisa a quien escucha; en esta spec solo escucha la barra de estado. Las vistas, la tabla y la
    estereográfica se suscriben en la spec 010.
11. **Rendimiento.** El arranque se mide hasta la ventana con el proyecto por defecto (sin VTK todavía:
    llega con la 010). Los 400 ms de B2 los miden quienes traen el cálculo y las vistas.
12. **Buscador (RF-28).** Busca también las órdenes dinámicas y las deshabilitadas (con su motivo, sin
    ejecutarlas), sin distinguir mayúsculas ni tildes («calculo» encuentra «Cálculo»). La clave de
    `tr()` es el texto inglés, así que buscar en inglés y en el idioma activo no cuesta nada.

**Contradicciones**

13. **Dependencia circular.** El roadmap de Block da a la fase 1 «programas que abren y guardan»; las
    roturas llegan en las fases 3 y 4. Esta spec trae el anfitrión del cálculo y el proyecto por
    defecto como datos. Cada spec trae sus valores por defecto (la 002 ya escribe los del talud), y la
    tabla «Proyecto por defecto» queda como contraste de conjunto. Las specs 004, 005 y 006 ya tienen
    en su tabla de validación los tres FS del proyecto por defecto: el RNF que los repetía aquí se
    quita.
14. **Barra de estado.** Esta spec trae la barra y el estado del cálculo (RF-32). El FS mínimo, el
    bloque visto, el filtro y las coordenadas son de la spec 010 (su RF-22), que ya los define.
15. **Páginas de ajustes.** Cada página la define una sola spec: Cuña (004, RF-1), Vuelco (006, RF-1),
    Estadística (012, RF-1) y buzamiento real o aparente (005). El FS de diseño y la «Norma de diseño»
    pasan a la 004, la primera que los usa (presión necesaria, su RF-12; tutorial de diseño con el
    Eurocódigo 7 ya reproducido en el núcleo: 0,9886 / 1,0110 / 0,8072). Por eso C-009 deja de ser
    dependencia de la 001. Hay que cambiar la spec 004 y el roadmap.
16. **Idioma sin reiniciar (RF-33).** OGR-GUI recoge una decisión antigua: guardar el idioma y
    reiniciar (`ogr_ui.user_prefs`, la siguen OGR Slip2D y OGR FEM2D). Después, OGR Data cambia de
    idioma al momento rehaciendo la ventana, que adopta el proyecto, el historial y las vistas, sin
    retraducir widget a widget. Las dos specs de Block (RF-22 aquí, RF-28 en I-001), escritas el
    2026-12-06, piden «sin reiniciar». Se propone el camino de OGR Data. `PreferencesDialog` ya emite
    `language_changed` y deja la decisión al programa. Descartado reiniciar: va contra lo que pidió la
    propietaria en las dos specs.
17. **Regla 9 sin excepciones (RF-2).** Como C-001 (RF-21 y S-1): los nombres se arman a partir de
    fragmentos y la lista no se escribe en ningún archivo versionado. Lo mejor es que esa lista viva en
    un solo sitio para los tres repositorios: va en la misma petición que el runner
    (`ogr_coreblock.testing`).
18. **Importar modelos de la referencia.** Fuera de alcance (regla 9, abajo, 37). Se cierra la duda.

**Casos límite**

19. **Abrir desde el explorador (RF-14).** Ningún programa de la suite lo hace: OGR Data y OGR FEM2D
    abren otro proceso y OGR Slip2D no acepta fichero. B9 dice «abrir otro proyecto no lanza otra
    copia». Un canal local del sistema (Qt `QLocalServer`: tubería con nombre en Windows) no es una
    llamada de red ni abre puertos.
20. **Fichero cambiado en disco (RF-11).** Se comprueba al guardar, no con un vigilante continuo: es lo
    mínimo que evita pisar un cambio de la API o del MCP.
21. **Salir con varios proyectos (RF-16).** Una pregunta por proyecto, como I-001 (RF-19). OGR Slip2D
    pregunta ventana a ventana y OGR Data y OGR Slip2D usan Guardar / Descartar / Cancelar.
22. **Autoguardado.** Ningún programa de la suite lo tiene: fuera de alcance. La escritura atómica
    (RF-10) evita al menos el fichero roto por un fallo a mitad de guardar.
23. **Recientes (RF-17).** Ocho, como OGR FEM2D y OGR Data, en las preferencias del usuario
    (`ogr_ui.Preferences`, aislables en los tests con `OGR_SETTINGS_DIR`, regla 5). Uno que ya no existe
    se quita y se dice, como en los dos. La referencia solo ofrece carpetas de ejemplos en «Recent».
24. **Resultados de otra versión con el cálculo automático apagado (RF-12).** Se marcan desfasados y no
    se recalculan hasta «Calcular».
25. **FS infinito en JSON (RF-7).** El JSON estándar no admite `Infinity`. OGR FEM2D escribe con
    `allow_nan=False`. Para los mensajes, OGR-Core guarda `"inf"`/`"nan"` como cadenas y las lee de
    vuelta: se toma eso para los resultados. En los datos, un no finito es un error.
26. **Campos desconocidos (RF-9).** Se rechazan nombrándolos, como OGR FEM2D («nothing is dropped in
    silence»). OGR Slip2D y OGR Data los ignoran y pierden datos sin avisar.
27. **Otra versión del programa con el mismo formato.** Se abre. Sus resultados se recalculan según la
    decisión del 2026-12-06 (RF-12).
28. **Rutas con tildes y OneDrive.** El fichero va en UTF-8 sin escapar (`ensure_ascii=False`) y hay un
    test con «ñ» en la ruta. La sustitución atómica cubre la sincronización a medio escribir.
29. **Historial (RF-18).** 200 pasos, como `CommandStack` de OGR-Core y OGR FEM2D; OGR Data usa 100.
    Volver al estado guardado deja el proyecto sin cambios: OGR FEM2D y OGR Data comparan la huella con
    la guardada, y OGR Slip2D, que usa una bandera, falla en esto.
30. **FS de diseño cero o negativo.** Pasa a la spec 004 con el campo.
31. **Fallo de un análisis (RF-21).** Se dice y no se cierra nada.
32. **API (RF-35).** Esta spec trae a la API sus operaciones y la ventana las usa, como OGR FEM2D (su
    ventana deshace por la API) e I-001 (RF-31). La spec 017 las expone en MCP y en lotes.
33. **Versión anterior del formato (RF-8).** El formato empieza en la versión 1, con su fichero de
    ejemplo. La conversión se prueba con una versión anterior construida en el test, como hace OGR
    FEM2D (quita claves a un fichero de hoy). Cada spec que añada una sección sube la versión y trae su
    conversión: falta la sección → sus valores por defecto.

**Choques con la constitución**

34. **Regla 7.** Los ajustes cuyo efecto no llega en esta spec salen de ella (15). Quedan las unidades,
    cuyo cambio se prueba en lo que muestra el programa (RF-25), y las casillas de análisis, que
    aparecen con cada análisis registrado (RF-23). En esta spec se prueban con un análisis de prueba
    registrado solo en el test.
35. **Regla 1 y principio 3.** La validación numérica de los FS va a las specs 004 a 006 (13).
36. **Lo común se pide.** El runner y la lista de la regla 9 se piden a OGR-CoreBlock (1, 17). El
    buscador de órdenes se pide a OGR-GUI: lo usarían todos los programas de la suite, ninguno lo
    tiene y OGR-GUI no lo planea. Llega por el extra `[gui]` de OGR-CoreBlock. El historial de deshacer
    se queda aquí: `AGENTS.md` pone «deshacer (spec 001)» en `core/project/`, y es un historial de
    instantáneas del modelo de este programa, de pocas líneas (OGR Data y OGR FEM2D lo hacen igual,
    cada uno con el suyo). Descartado: el buscador en `ogr_coreblock.ui`, porque no es una pieza
    propia de Block.
37. **Regla 9 e importación.** Los filtros del diálogo de abrir nombrarían las extensiones prohibidas:
    fuera de alcance (18).
38. **Cabecera.** Dos líneas, como OGR-CoreBlock, OGR-GUI, OGR Slip2D y OGR FEM2D (RF-3). Hay que
    corregir la regla 4 de `AGENTS.md` (constitución: necesita el visto bueno de la propietaria) y
    `ogr_suprablock/__init__.py`.
39. **B3, panel lateral.** Sus ejemplos son las orientaciones de las juntas: lo trae la spec 003 (su
    regla B3). Esta spec no pone panel lateral.

**Desfasado**

40. **`pyproject.toml`.** La licencia pasa a la forma SPDX (`license = "AGPL-3.0-or-later"`, con
    `setuptools>=77`), como OGR-CoreBlock: la forma de tabla deja de admitirse el 2027-02-18. La
    fijación `v0.1.0` se queda. Hasta que exista la etiqueta, el plan dice cómo se monta el `.venv`
    sin ella.
41. **Unidades.** Ver 3 y RF-25. La conversión se hace solo en la frontera: la API y la interfaz
    importan `ogr_coreblock.units` y `core` no (RF-4).
42. **Normas.** Ver 15. Cuando llegue (spec 004), la norma del proyecto se guarda por su nombre y sus
    quince coeficientes, como pide el aviso de C-009.
43. **C-001 ha crecido** (tiempos, binarios, dos líneas): recogido en RF-1 a RF-3.
44. **OGR-GUI 0.2.0**: las piezas que se usan están en «Contexto».
45. **Proyecto por defecto completo**: la tabla de arriba (de la captura, las notas y los diálogos).
46. **FS de la cuña ya contrastado en el núcleo** (C-006, 0,989 ± 0,001): la spec 004 lo reproduce con
    su geometría.

## Decisión del cambio del 2026-12-25 («Acerca de»)

A petición de la propietaria, para la 0.1.1.

47. **«Acerca de OGR SupraBlock», como el de OGR InfraBlock y OGR Slip2D** (RF-31). Era un aviso con cuatro líneas. Ahora
    es un diálogo con los datos del de OGR InfraBlock (su spec 001, decisión 74) y en su orden, menos la institución:
    - el icono de la aplicación (sin él no queda hueco), el nombre y la suite;
    - la versión, el núcleo, la interfaz, la licencia, el autor y el sitio web, que se pueden seleccionar y copiar;
    - qué hace este programa, qué permite la licencia y el aviso de que los resultados deben comprobarse.

    **Sin institución** (indicación de la propietaria del 2026-12-25): la universidad es solo donde se hace el
    doctorado y no tiene otra vinculación con el programa, así que no figura en el cuadro ni como editora en los
    instaladores (spec 021), ni como colaboradora en los README.

    **El enlace no es la llamada de red que prohíbe `AGENTS.md`**: el programa no envía ni recibe nada; entrega una
    dirección pública al navegador del sistema, y solo cuando el usuario lo pide. La barra de estado dice qué dirección se
    abre; sin navegador, la da para escribirla a mano, sin otro diálogo. El enlace se vuelve a escribir al cambiar de
    tema, porque Qt le da el color al leer el texto.

    No lleva fecha de compilación, que el de OGR Slip2D tiene: el repositorio no guarda ninguna. OGR-GUI y OGR-CoreBlock
    no traen este diálogo, así que se escribe aquí.

48. **Tampoco en la cabecera de los archivos** (RF-3; decisión de la propietaria del 2026-12-25): la línea de copyright
    pasa a `# Copyright (C) 2026 Samuel Sáez López`, y lo mismo `AGENTS.md` y el aviso de `LICENSE`. La exige la `v0.1.32`
    de OGR-CoreBlock, que se fija en el mismo commit.

## Consecuencias en otros documentos (2026-12-07)

Hechas al aprobar las decisiones:

- Spec 004: recibe el FS de diseño y la página «Norma de diseño» (decisión 15).
- Roadmap de Block (`../../00_ROADMAP.md`): C-009 deja de ser blanda de S-001; S-001 añade las dos
  peticiones.
- Regla 4 de `AGENTS.md` y `ogr_suprablock/__init__.py`: cabecera de dos líneas (decisión 38).
- Peticiones en `../../Promps/`: a OGR-CoreBlock, runner y regla 9 en `ogr_coreblock.testing`
  (decisiones 1 y 17); a OGR-GUI, el buscador de órdenes (decisión 36).
- Respuestas de este programa a los avisos de OGR-CoreBlock sobre unidades y normas.
- Pendiente fuera de este repositorio: I-001 tiene las mismas dudas (menús, importación, idioma);
  conviene que su sesión las conteste igual.

## Dudas abiertas

- [DECIDIDO 2026-12-06, propietaria: extensión `.ogrsb`. Los resultados del análisis se guardan en el fichero junto al modelo, con la versión del programa y de OGR-CoreBlock que los calculó; al abrir, si el modelo o esas versiones no coinciden, se marcan como desfasados y se recalculan.]
- [DECIDIDO 2026-12-06, propietaria: el buscador de órdenes va en **Ctrl+K** (libre en OGR Slip2D y OGR FEM2D, y habitual para buscar órdenes); Ctrl+Q sigue siendo «Salir», como en el resto de la suite. Decisión delegada en el desarrollo por la propietaria.]
- [DECIDIDO 2026-12-07, propietaria: barra de menús clásica más barra de herramientas, sin cinta. OGR-GUI no tiene
  cinta, la regla 3 pide menús, I-001 ya lo dice para los dos programas de Block y la cinta de la
  referencia es la que perdía el foco. Los nombres y el orden de los menús están en RF-31, con OGR
  Slip2D como modelo (File, Edit, View, Analysis… Window, Help). El menú «Proyecto» del borrador
  desaparece: sus ajustes van a «Análisis», como en OGR Slip2D.]
- [DECIDIDO 2026-12-07, propietaria: no se importan los modelos de la referencia ni de sus predecesores (regla 9,
  decisión 37).]
- [DECIDIDO 2026-12-07, propietaria: el proyecto por defecto es el de la referencia. Es el único caso con los
  tres FS publicados para contrastar sus tres roturas a la vez, lo permite el principio 3 del
  programa, y son datos, no texto de un manual.]
