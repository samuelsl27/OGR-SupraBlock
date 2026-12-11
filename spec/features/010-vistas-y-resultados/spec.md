# Spec 010 — Vistas y resultados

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

Fase 3 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-003 Proyección estereográfica (geometría) | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| C-014 Widget de estereográfica | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.2.0` o posterior |
| C-015 Vista 3D de bloques | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.2.0` o posterior |
| S-004 Rotura en cuña | este repositorio | **dura** | `004-rotura-en-cuna` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-005 Rotura plana | este repositorio | **dura** | `005-rotura-plana` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): S-011, S-016.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

La respuesta de un análisis de talud tiene que verse de un vistazo: las tres roturas a la vez con su
FS, la crítica dibujada, todas las combinaciones en una tabla y la estereográfica con lo que falla.
Esta spec define la vista «todos los análisis» (tres vistas 3D en mosaico), la ventana de cada
análisis (3D grande y sección 2D acotada), la tabla de resultados con columnas configurables y
filtros, el panel de detalles, la leyenda, la estereográfica como pestaña, las opciones de
visualización, la barra de estado y los datos al pasar el ratón. Los widgets de estereográfica y de
vista 3D son de OGR-CoreBlock (specs 014 y 015 del núcleo); aquí se define qué muestran y cómo se
conectan con la tabla. Se mejora lo que el análisis del programa de referencia señala: el foco de la
cinta, los botones que no responden, las órdenes grises sin explicación y el «no se forma ningún
bloque» sin motivo.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 001, 060,
062–064, 070–074, 110, 140, 141, 151, 180; `04_resultados_y_salidas.md`) y su ayuda descargada (temas
«Analysis Window», «Views», «Window», «Results Grid», «Result Details», «Advanced Filtering»,
«Legend», «Stereonet View», «Display Options»).

Depende de: specs 001–006 (y 007–009 para lo que dibujan); OGR-CoreBlock 003, 014 y 015.

## Usuarios / actores

- Geotécnico que interpreta resultados y prepara figuras para un informe.
- Las specs 011–016, que abren pestañas junto a estas vistas y leen el mismo conjunto de resultados.

## Historias de usuario

- H1: Como geotécnico quiero ver las tres roturas a la vez con su FS en el título y pasar a la ventana de una con doble clic.
- H2: Como geotécnico quiero una tabla con todos los bloques, elegir columnas, filtrar y exportar, y ver en 3D la fila que elijo.
- H3: Como geotécnico quiero una sección 2D acotada del bloque, con fuerzas y, en el vuelco, la línea de empuje.
- H4: Como geotécnico quiero la estereográfica con cada junta etiquetada con la rotura que la usa y si falla.
- H5: Como geotécnico quiero separar el bloque del talud arrastrándolo para verlo.

## Requisitos funcionales (EARS)

Vistas:

- **RF-1** (ubicuo): EL SISTEMA tendrá una barra de pestañas con «All analyses» / «Todos los análisis», «Wedge» / «Cuña», «Planar» / «Plana» y «Toppling» / «Vuelco», más las pestañas cerrables que abran otras órdenes (estereográfica, gráficas, sensibilidad).
- **RF-2** (ubicuo): EL SISTEMA mostrará en «Todos los análisis» tres vistas 3D en mosaico, cada una titulada con su rotura y su FS mínimo (o su probabilidad de rotura en probabilístico), con la activa resaltada y el número del bloque visto al pie.
- **RF-3** (evento): CUANDO el usuario haga clic en una de las tres vistas, EL SISTEMA la hará activa y la tabla mostrará sus resultados; con doble clic abrirá la ventana de ese análisis.
- **RF-4** (ubicuo): EL SISTEMA mostrará en la ventana de un análisis la vista 3D grande con cubo de orientación, ejes y norte, y la orden «2D» que añade a su lado la sección vertical acotada en la dirección de buzamiento del talud.
- **RF-5** (ubicuo): EL SISTEMA acotará en la sección 2D la altura y el ángulo del talud, el ángulo del plano o de la base de los bloques, la inclinación general de la base, la retroexcavación y, en el vuelco, el espaciado y la línea de empuje, con las fuerzas de agua, sismo, externas, motora y normal que se elijan.
- **RF-6** (ubicuo): EL SISTEMA dibujará el talud translúcido, el bloque opaco con el color de su estado, el agua, las cargas y los bulones, con los colores fijos de las opciones de visualización (B4, B10).
- **RF-7** (evento): CUANDO el usuario arrastre el bloque en la vista 3D, EL SISTEMA lo desplazará en su dirección de movimiento (en el vuelco, cada bloque según su modo) y «Reset block translation» / «Devolver el bloque» lo devolverá a su sitio, en esta vista o en todas.
- **RF-8** (no deseado): SI una rotura no forma ningún bloque, ENTONCES EL SISTEMA mostrará en su vista «No se forma ningún bloque» con el motivo (spec 003, RF-17) en lugar de un FS.
- **RF-9** (ubicuo): EL SISTEMA permitirá disponer las pestañas en mosaico vertical u horizontal, en cascada, volver a una sola y guardar y cargar la disposición.

Tabla y detalles:

- **RF-10** (ubicuo): EL SISTEMA mostrará bajo las vistas la tabla de resultados de la rotura activa, una fila por bloque (por combinación en determinista, por bloque muestreado en probabilístico), con las columnas por defecto de cada rotura (cuña: identificador, FS, volumen, peso, fuerzas motora y resistente, presión necesaria, juntas; plana: además la altura; vuelco: identificador, FS, junta) y el resto elegibles entre los resultados de las specs 004–006.
- **RF-11** (evento): CUANDO el usuario elija una fila, EL SISTEMA dibujará ese bloque en las vistas, la estereográfica y el detalle, y la barra de estado dirá «Viendo: cuña bloque n».
- **RF-12** (ubicuo): EL SISTEMA resaltará en la tabla la fila crítica (menor FS) con un símbolo además del color, y ofrecerá «Ver el de FS mínimo» y, en probabilístico, «Ver el de FS medio».
- **RF-13** (ubicuo): EL SISTEMA tendrá filtros rápidos por FS, volumen y peso y un editor de filtros con condiciones combinadas sobre cualquier columna, con filtros con nombre guardados en el proyecto, exportables e importables.
- **RF-14** (ubicuo): EL SISTEMA aplicará el filtro de resultados a la tabla, las vistas, la estereográfica, las gráficas de muestras, el informe y las exportaciones, pero no a la probabilidad de rotura ni a las gráficas de banco, y lo dirá en la barra de estado («Filtro aplicado: nombre»).
- **RF-15** (no deseado): SI hay bloques pero ninguno pasa el filtro, ENTONCES EL SISTEMA dirá «Todos los bloques quedan fuera del filtro», distinto de «No se forma ningún bloque».
- **RF-16** (ubicuo): EL SISTEMA exportará la tabla, entera o filtrada, a CSV y a Excel con las unidades en la cabecera.
- **RF-17** (ubicuo): EL SISTEMA tendrá en la ventana de cada análisis un panel plegable «Result details» / «Detalles del resultado» con todos los datos y resultados del bloque visto (nombre, valor y unidad) y filtro por texto.
- **RF-18** (ubicuo): EL SISTEMA tendrá una leyenda plegable con la de los modos del vuelco, la de los diagramas de fuerza de bulones y la de presión de agua, con un selector de cuál mostrar.

Estereográfica:

- **RF-19** (evento): CUANDO el usuario abra la estereográfica, EL SISTEMA la abrirá como pestaña con el widget de OGR-CoreBlock 014, con la cara del talud, la superior y cada orientación etiquetada con su número, la rotura que la usa y su orientación («Junta 1 – Cuña 45/125»), y si falla.
- **RF-20** (ubicuo): EL SISTEMA mostrará en la estereográfica planos, polos, intersecciones y roturas a elección, proyección de igual ángulo (por defecto) o igual área, hemisferio inferior (por defecto) o superior, rejilla y leyenda, y la actualizará al elegir otra fila.
- **RF-21** (ubicuo): EL SISTEMA dibujará en la estereográfica los límites laterales de plana y vuelco y la zona crítica de cada rotura [NECESITA ACLARACIÓN: la referencia no los dibuja; es una mejora propuesta].

Barra de estado, datos al pasar y opciones:

- **RF-22** (ubicuo): EL SISTEMA mostrará en la barra de estado el FS mínimo de cada rotura con su icono, el bloque visto, el filtro aplicado y, al pasar sobre la vista, las coordenadas y el dato del elemento bajo el cursor (cara, junta, bulón) en modo mínimo o completo.
- **RF-23** (ubicuo): EL SISTEMA tendrá «Display options» / «Opciones de visualización» con decimales por magnitud (coordenadas 2, FS 3, gráficas 4, el resto 2), colores (talud, plano, bloque, agua, cargas, gunita, selección, fondo y modos del vuelco), vista 3D (transparencia, aristas, cubo, ejes, visibilidad del agua y de los bloques de vuelco), vista 2D (fuerzas y escala, cotas, relleno de agua, línea de empuje y su grosor) y resultados (transparencia de diagramas 50 %, probabilidad en porcentaje), con valores por defecto del usuario.
- **RF-24** (evento): CUANDO el usuario elija «Copy to clipboard» / «Copiar al portapapeles», EL SISTEMA copiará la vista activa como imagen.

## Requisitos no funcionales

- Rendimiento: cambiar de fila redibuja vistas, estereográfica y detalle en < 200 ms; la tabla
  admite 10 000 filas (probabilístico) con desplazamiento fluido y filtrado en < 500 ms.
- Validación: no es numérica; los valores de la tabla son los de las specs 004–006. Se comprueba que
  la tabla del proyecto por defecto y de los tutoriales 1 y 3 tiene las filas y los valores de los
  ficheros del cálculo por lotes del tutorial 7 (en `../Referencias/Ejemplos/`), con los decimales de
  las opciones.
- Idiomas: EN/ES en títulos de vista, columnas, leyendas y etiquetas de la estereográfica.

## UX

Reglas: B4, B5 (FS mínimo en título y barra de estado, crítico destacado), B6, B7 (todas las órdenes
de vista en menú y buscador; ninguna depende del foco de la vista 3D), B10, B11 (los bloques
infinitamente estables se rotulan como tales), B12. Lo propio del programa en
`guia-de-interfaz.md`: las tres vistas a la vez, la tabla con la crítica destacada, la estereográfica
etiquetada por rotura.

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

Lista de OGR-GUI que aplica: Diálogo (opciones de visualización, filtros), Acción y entrada de menú,
Barra de estado, leyenda, gráfico (color nunca solo, «…» legible, no modal), Texto.

## Casos límite

- Un análisis desactivado en los ajustes: su vista dice por qué y su pestaña sigue visible pero gris.
- Un solo análisis activo: «Todos los análisis» muestra una vista grande.
- Pantalla de 1366×768: las tres vistas, la tabla y la barra de estado caben sin desplazar; la leyenda y el detalle se pliegan.
- Probabilístico con 30 000 bloques: la tabla pagina o virtualiza; la estereográfica no dibuja 30 000 polos sin agruparlos.
- Valores infinitos en la tabla: se muestran como «∞ (estable)» y se ordenan al final.
- Etiquetas que se solapan en la estereográfica: se desplazan, nunca se corrompen.

## Fuera de alcance

- Las gráficas (spec 014), la sensibilidad (spec 011) y el informe (spec 016).
- Animaciones de la rotura.
- Ventanas flotantes en varios monitores.

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Las tablas de los tutoriales 1 y 3 coinciden con los ficheros de referencia.
- [ ] Demostración manual del recorrido vistas → tabla → estereográfica → 2D en los dos idiomas y los dos temas, a 1366×768.
- [ ] Lista UX marcada.

## Recibido de la spec 006 (2026-12-09)

Al reevaluar la 006 (su decisión 7) pasaron aquí:

- La tabla «Toppling block details» / «Detalle de los bloques de vuelco» (antes RF-17 de la 006), una fila
  por bloque desde el pie, con lo que la 006 da de cada uno en `results.toppling.data` (tipo, altura, área,
  peso, FS, modo, fuerzas de vuelco y de deslizamiento, fuerza transmitida, altura y posición relativa del
  punto de aplicación, corte en la junta, normal y corte en la base, tracción en la base), exportable a CSV
  y Excel.
- El dibujo de los bloques de vuelco en 2D y 3D (extruidos a lo largo de la longitud), con sus esquinas en
  la sección (x hacia el macizo desde el pie, z arriba) y la línea de empuje (`thrust_line`), y los colores
  de los modos (RF-18, RF-23 y su duda abierta).
- El motivo de una junta sin bloques de vuelco (la condición geométrica que falla) en el título de la vista.

## Dudas abiertas

- [NECESITA ACLARACIÓN: ¿pestañas dentro de la ventana (como la referencia) o paneles acoplables? La propuesta es pestañas con mosaico.]
- [NECESITA ACLARACIÓN: el filtro de selección de la referencia («Selection Filter») no está documentado; ¿se necesita?]
- [NECESITA ACLARACIÓN: los colores por defecto de los modos del vuelco (verde estable, azul vuelco, amarillo deslizamiento, grises corte y flexión) deben pasar el contraste del tema oscuro; ¿se mantienen o se toma la paleta de OGR-GUI?]
- [NECESITA ACLARACIÓN: ¿la sección 2D de la cuña es la vertical por la línea de intersección o por la dirección de buzamiento del talud?]

## Recibido de la spec 007 (2026-12-11)

Decisión de la propietaria al reevaluar la 007 (su decisión 1): lo que necesita las vistas pasa aquí.

- Dibujar la superficie freática con clics en la sección 2D de la ventana del análisis activo, terminando con
  Intro o el menú contextual («Add Phreatic Surface» / «Añadir superficie freática»; con la tecla «t», la tabla
  de coordenadas de la 007), y su prolongación horizontal más allá del primer y último punto con trazo
  discontinuo.
- Con la vista activa «Todos los análisis», añadir y editar la superficie abriendo la ventana de un análisis,
  en vez de dejar la orden gris sin explicar (B6).
- «Show Water Contours» / «Mostrar contornos de agua»: la presión del agua sobre las juntas y la grieta del
  bloque visto y la del agua encharcada sobre las caras, con su leyenda «Presión de agua» en la unidad del
  proyecto; gris con «El modelo está en seco» sin agua. La presión en cualquier punto la da la API de la 007
  (`water_pressure`). Validación: el tutorial 3 da 0–147,15 kPa en 8 intervalos (captura 181).
- «Contour Options» / «Opciones de contornos»: rango automático o dado, tamaño o número de intervalos (8 por
  defecto), tabla de colores (la de OGR-GUI) y vista previa, con la pieza de contornos de `ogr_ui`.
- Las fuerzas de agua de cada cara y de cada bloque de vuelco (su punto y su cara) las da el resultado de la 007
  (su RF-25) para dibujarlas en la sección 2D (RF-5 de esta spec).
