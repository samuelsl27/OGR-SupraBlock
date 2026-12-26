# Spec 016 — Informe y exportación

> Estado: hecha (2026-12-13), con el OK de la propietaria a la demostración y a la revisión de los ficheros generados.
> La propietaria pidió reevaluarla contra el código y la bibliografía, planificarla y hacer todas sus tareas en una
> vez; contestó el 2026-12-12 las cuatro dudas que ninguna fuente resolvía (decisiones 1–4) y pidió arreglar lo que la
> revisión de los ficheros dejó pendiente (decisiones 13–15). **Cambiada por R01-10 (2026-12-16)**: en un análisis
> probabilístico, «Project Settings» da las variables aleatorias con su distribución y las correlaciones; las tablas
> que no caben se parten por columnas, sin cortar palabras ni juntar números; sin códigos internos; ningún título solo
> al pie de una página; la ventana del informe dice que lo prepara (RF-19 a RF-23). **Cambiada por R01-27
> (2026-12-18)**: los datos del bloque del vuelco se titulan con la junta y el ID de su fila («… - Joint 17 (ID 3)»),
> con la nota de la rebanada de talud bajo su tabla de bloques, y los de la cuña y la plana dicen, si una cara en
> contacto tiene ondulación, que su resistencia la incluye y con qué ángulo. **Cambiada por R02-21 (2026-12-23)**: con
> varias familias, el informe nombra cada junta por su familia y su número en ella («Set 4: Joint 44»), y la tabla de
> juntas da los dos números.
> **Cambiada por R02-25 (2026-12-24)**: el informe lleva imágenes PNG o JPEG del usuario tras la sección que elija, con su
> pie, guardadas en el proyecto (hasta 10 MB cada una), y un color y una fuente propios; las vistas impresas, la cabecera
> y el pie de «Configurar página…» (`report_image_add`, `report_image_delete`, `report_options_set`). Formato 29.
> **Cambiada por R03-04 (aprobada por la propietaria el 2026-12-26)**: la separación de una malla optimizada es la del
> cálculo. El informe escribía la tecleada junto al FS de la hallada, del lado inseguro: «2,00 m» con 1,816, cuando con
> 2 × 2 m el FS es 0,854 (RF-24 a RF-27, decisión 16).

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (clarificación,
> plan, tareas, implementación), como dice la regla 10 de `AGENTS.md`. Si una
> dependencia **dura** no está hecha, no se empieza: se avisa a la propietaria
> con la lista de lo que falta. Una **blanda** no bloquea: la spec se hace sin
> ella y la conecta cuando llega (el plan dice cómo). Antes del plan, además, la
> spec se **reevalúa** contra el estado actual del código y de las specs de las
> que depende (`/sdd-clarify`): el software avanza y lo escrito hoy puede haber
> quedado atrás.

Fase 5 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| S-010 Vistas y resultados | este repositorio | **dura** | `010-vistas-y-resultados` está en `spec/completed/` y marcada en el roadmap («Hecho»): la tabla, el detalle, las imágenes de las vistas, el filtro de resultados |
| S-012 Análisis probabilístico | este repositorio | **dura** | `012-analisis-probabilistico` en `spec/completed/` y «Hecho»: el muestreo, la semilla usada y el resumen con los infinitamente estables aparte |
| S-014 Gráficas | este repositorio | **dura** | `014-graficas` en `spec/completed/` y «Hecho»: la imagen de cada gráfica y la exportación de sus datos |
| S-015 Filtro de modos y escala | este repositorio | **dura** | `015-filtro-de-modos-y-escala` en `spec/completed/` y «Hecho»: el filtro y los límites usados en el resultado |
| S-017 API, MCP y lotes | este repositorio | blanda | en `spec/completed/`: expone por MCP las operaciones del informe y de la geometría (plan) |

La necesitan (dependencia dura): ninguna todavía.

Comprobación del 2026-12-12 (paso 0 de la clarificación, del plan y de las tareas), con la `v0.1.5` de
OGR-CoreBlock fijada en `pyproject.toml` e instalada desde su etiqueta:

- S-010, S-012, S-014 y S-015: **hechas** (`spec/completed/`, roadmap «Hecho»). El borrador solo tenía S-010 en la
  tabla aunque decía «Depende de: specs 001–015»; se añaden las tres cuyo resultado el informe escribe (la semilla,
  las gráficas, el filtro y los límites). El mapa de `../../00_ROADMAP.md` da para S-016 solo S-010: se avisa a la
  propietaria (regla 10).
- Ninguna de OGR-CoreBlock: el informe y la geometría se escriben aquí con lo que ya da el núcleo (la geometría de
  los bloques de la spec 010, las unidades de OGR-CoreBlock 012).
- S-017 (blanda): no hecha. Las operaciones nuevas entran en la tabla de la API y la 017 las expone.

Última reevaluación: 2026-12-12 (`/sdd-clarify`, decisiones abajo).

## Contexto y objetivo

El trabajo de un geotécnico acaba en un informe: datos de entrada, resultados de las tres roturas,
figuras, y quién lo hizo. Esta spec define el resumen del proyecto (título, análisis, autor, empresa,
comentarios), el informe con secciones que se eligen, su exportación a PDF y HTML y su impresión, y las
demás salidas: la geometría 3D a DXF y OBJ y la impresión de una vista o una gráfica. Las tablas y las
gráficas a CSV y Excel y la copia de una vista al portapapeles ya las dan las specs 010 y 014: aquí solo se
comprueban. Se mejora lo que el análisis señala: una sola elección de unidades en todo el informe (B12),
la semilla del probabilístico escrita, las fuerzas favorables señaladas (B11) y los bloques
infinitamente estables fuera de las estadísticas.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 124 y
130–133; `04_resultados_y_salidas.md`, «Informe» y «Otras salidas») y su ayuda descargada (temas
«Report Generator», «Project Summary», «Print», «Export 3D Geometry», «Copy to Clipboard»). Modelo de
informe de la suite: el de OGR Data (`ogr_data/core/report.py`: informe HTML autocontenido por secciones
que se muestran u ocultan).

Lo que dicen las fuentes:

- El resumen del proyecto tiene título, análisis, autor, empresa, fecha de creación y cinco líneas de
  comentario, con un botón «Defaults…»; sirve para las etiquetas de las impresiones y para el informe (ayuda
  «Project Summary», captura 124).
- El informe va en una ventana propia con vista previa paginada, panel de navegación (índice, páginas, búsqueda)
  y casillas de visibilidad de sección; guarda, imprime y exporta a PDF; inserta imágenes y comentarios; elige
  portada, estilos, marca de agua, saltos de página, cabecera y pie (ayuda «Report Generator», capturas 130–133).
  Sus secciones visibles por defecto, si hay datos: portada, índice, título, resumen del proyecto, ajustes del
  proyecto, propiedades del talud, de juntas, de bulones y de gunita, agua, cargas e información de los bloques.
  La captura 131 da el resumen de resultados del proyecto por defecto: FS mínimo de cuña 0,989, de plana 1,213 y de
  vuelco 0,85.
- «Export 3D Geometry» de la referencia exporta un fichero OBJ para otros programas 3D (su ayuda); el análisis de
  interfaz anotó DXF.
- «Print» envía cualquier vista (ventanas de análisis, gráficas, estereográfica) a la impresora; «Copy To
  Clipboard» copia la vista activa como imagen.

## Usuarios / actores

- Geotécnico que entrega un informe de estabilidad a un cliente o lo archiva con el proyecto.
- Revisor que comprueba los datos de entrada y los resultados de un informe ajeno.

## Historias de usuario

- H1: Como geotécnico quiero rellenar título, autor, empresa y comentarios una vez y que salgan en el informe y en las impresiones.
- H2: Como geotécnico quiero elegir las secciones del informe y exportarlo a PDF.
- H3: Como geotécnico quiero exportar la geometría de los bloques a DXF para llevarla a un programa de CAD, o a OBJ para otro programa 3D.
- H4: Como revisor quiero que el informe diga todo lo necesario para repetir el cálculo.

## Requisitos funcionales (EARS)

Resumen del proyecto:

- **RF-1** (ubicuo): EL SISTEMA tendrá «Project Summary…» / «Resumen del proyecto…» en el menú «File» / «Archivo»
  con título del proyecto, análisis, autor, empresa, fecha de creación (solo lectura, la de «Nuevo») y cinco líneas
  de comentario, guardados en el proyecto (formato 15) y aplicados en un paso del historial; el botón «Defaults…»
  guarda el autor y la empresa como valores del usuario para los proyectos nuevos, o los olvida.
- **RF-2** (ubicuo): EL SISTEMA pondrá el resumen en la portada del informe y en el pie de las páginas del informe
  y de las impresiones de una vista; sin título, el nombre del fichero (o «Proyecto N»).

Informe:

- **RF-3** (ubicuo): EL SISTEMA tendrá «Report Generator…» / «Generador de informes…» en el menú «File» /
  «Archivo», que abre una ventana propia (no modal) con la vista previa paginada, el índice navegable (un clic va a
  la página de la sección) y la búsqueda de texto (las páginas donde aparece).
- **RF-4** (ubicuo): EL SISTEMA permitirá mostrar u ocultar cada sección: portada, índice, título, resumen del
  proyecto, ajustes del proyecto, talud (geometría y propiedades), orientaciones de juntas (por familia, con sus
  ajustes de plana y vuelco, y la familia basal), propiedades de junta, agua, cargas, propiedades de bulones,
  mallas de bulones, bulones sueltos, gunita, resumen de resultados (FS mínimo o probabilidad de cada rotura),
  datos del bloque visto de cada rotura, tabla de bloques y figuras; las secciones sin datos se ocultan solas
  (decisión 6).
- **RF-5** (ubicuo): EL SISTEMA escribirá en el informe la versión del programa y la de OGR-CoreBlock, el sistema de
  unidades, la norma y sus coeficientes, el FS de diseño, el filtro de modos y los límites de escalado usados (los
  del resultado, spec 015), el filtro de resultados aplicado y, en probabilístico, el muestreo, el número de
  muestras y la semilla efectivamente usada (la del resultado, spec 012).
- **RF-6** (ubicuo): EL SISTEMA usará en todo el informe las unidades del proyecto, escritas junto a cada valor, y
  los decimales de las opciones de visualización (spec 010).
- **RF-7** (ubicuo): EL SISTEMA señalará en el resumen de resultados y en los datos de cada bloque las fuerzas que
  solo pueden subir el FS (cohesión, agua encharcada, cargas, sismo, sostenimiento pasivo, gunita, bulones activos
  que empujan en contra), con su nombre en el idioma del informe, y escribirá los bloques infinitamente estables
  aparte de las estadísticas del FS (B11).
- **RF-8** (ubicuo): EL SISTEMA permitirá insertar en el informe imágenes de las vistas y gráficas abiertas
  (elegidas al generarlo, sección «Figuras») y comentarios del usuario (cada uno tras la sección que se elija), y
  elegir el estilo (sin serifa o con serifa), la imagen de la portada (la vista «Todos los análisis»), el texto de
  la cabecera, el pie con el resumen y la página, la marca de agua, un salto de página antes de cada sección, el
  tamaño de página (A4 o Carta) y el número de filas de la tabla de bloques.
- **RF-9** (evento): CUANDO el usuario exporte el informe, EL SISTEMA lo guardará en PDF (texto seleccionable) o en
  HTML autocontenido (las imágenes dentro); también permitirá imprimirlo con el diálogo del sistema (decisión 2).
- **RF-10** (ubicuo): EL SISTEMA generará el informe en el idioma activo; el usuario puede elegir el otro idioma solo
  para el informe.
- **RF-18** (ubicuo): EL SISTEMA guardará las opciones del informe (secciones visibles, comentarios, estilo, portada,
  cabecera, pie, marca de agua, saltos, tamaño de página, filas de la tabla e idioma) en el proyecto (formato 15),
  cada cambio un paso del historial que se deshace; las imágenes se capturan al generar y no se guardan
  (decisión 3).

Otras salidas:

- **RF-11** (ubicuo): EL SISTEMA exportará la tabla de resultados, el detalle de los bloques de vuelco y los datos de
  cada gráfica a CSV y a Excel, con unidades en la cabecera. *Ya lo hacen las specs 010 (RF-16, RF-25) y 014
  (RF-3); esta spec solo lo comprueba.*
- **RF-12** (evento): CUANDO el usuario elija «Export 3D Geometry…» / «Exportar geometría 3D…» del menú «File» /
  «Archivo», EL SISTEMA guardará en DXF o en OBJ (por la extensión que
  elija: decisión 1) el talud, el bloque visto de cada rotura activa (o todos los de la tabla filtrada, a elección),
  las caras del bloque sobre cada junta (las juntas recortadas por el bloque), la superficie freática y los bulones
  de los bloques exportados, cada uno en su capa (DXF) o grupo (OBJ) con nombre, en la unidad de longitud del
  proyecto (decisión 8); a elección, todo en sus coordenadas o cada rotura con su talud, una al lado de otra a lo
  largo de la cresta (decisión 13).
- **RF-13** (evento): CUANDO el usuario elija «Print…» / «Imprimir…» del menú «File» / «Archivo», EL SISTEMA
  imprimirá la vista o la gráfica activa con el resumen del proyecto al pie, con vista previa.
- **RF-14** (ubicuo): EL SISTEMA copiará al portapapeles la vista o la gráfica activa como imagen. *Ya lo hacen las
  specs 010 (RF-24) y 014 (RF-3); esta spec solo lo comprueba.*
- **RF-15** (no deseado): SI el fichero de destino no se puede escribir, ENTONCES EL SISTEMA dirá por qué y no perderá
  el informe generado (la ventana sigue abierta con su vista previa).
- **RF-16** (estado): MIENTRAS el informe se genera, EL SISTEMA lo hará en segundo plano con progreso y Cancelar
  (decisión 9).
- **RF-17** (ubicuo): EL SISTEMA tendrá las operaciones de la API para leer y cambiar el resumen y las opciones del
  informe, generar el HTML del informe y guardarlo, y exportar la geometría 3D.

El informe probabilístico y las tablas (R01-10, 2026-12-16):

- **RF-19** (estado): MIENTRAS el análisis sea probabilístico, EL SISTEMA dará en «Project Settings» / «Ajustes del
  proyecto», bajo «Random Variables» / «Variables aleatorias», cada variable que se muestrea con su distribución, su
  media (el valor del dato), su desviación (si el tipo la usa), sus mínimo y máximo relativos y los límites que dan;
  cada orientación de Fisher con θ y K (K = (81°/θ)², Butler 1992); y, bajo «Correlations» / «Correlaciones», las
  correlaciones que se aplican. SI una distribución no es válida, ENTONCES dirá por qué en su lugar.
- **RF-20** (ubicuo): EL SISTEMA partirá por columnas una tabla que no quepa en el ancho de la página de las opciones,
  repitiendo la primera columna y con «Part n of N» / «Parte n de N» antes de cada parte, en el PDF y en el HTML; no
  partirá palabras y las celdas tendrán relleno para que los números de dos columnas no se toquen.
- **RF-21** (ubicuo): EL SISTEMA no enseñará códigos internos en el informe.
- **RF-22** (ubicuo): EL SISTEMA no dejará al pie de una página un título, el nombre de un grupo de datos ni el rótulo
  de una parte de tabla sin, al menos, la cabecera y la primera fila de lo que encabeza.
- **RF-23** (estado): MIENTRAS prepara el informe, EL SISTEMA lo dirá en la barra de estado de la ventana del informe,
  que se enseña antes de prepararlo, con el puntero de espera.

La malla optimizada (R03-04, 2026-12-26):

- **RF-24** (evento): CUANDO el informe describa una malla con la optimización marcada y haya resultados del modelo
  actual, EL SISTEMA escribirá como «Espaciado horizontal» y «Espaciado vertical» los aplicados en ese cálculo, en la
  unidad del proyecto y con los decimales que hagan falta para no redondearlos, hasta cuatro (decisión 16).
- **RF-25** (ubicuo): EL SISTEMA dará aparte, bajo «Search of the spacing» / «Búsqueda del espaciado», los datos de la
  búsqueda (patrón, intervalo, relación horizontal/vertical y FS de diseño) y su resultado: se encontró una separación
  que cumple, el FS de diseño se alcanza sin bulones, ninguna cumple, o no hubo búsqueda y se usa la dada. No
  escribirá la separación tecleada que el cálculo no usó.
- **RF-26** (no deseado): SI ninguna separación alcanza el FS de diseño, ENTONCES EL SISTEMA lo dirá en el resumen de
  resultados, junto al FS mínimo de cada rotura, con la separación aplicada, el FS alcanzado y el bloque o la junta de
  vuelco que lo impide.
- **RF-27** (no deseado): SI ningún resultado es del modelo actual, ENTONCES EL SISTEMA no escribirá ningún espaciado
  de la malla optimizada y dirá que hay que calcular antes.

## Requisitos no funcionales

- Validación (regla 1):
  - (a) El informe del proyecto por defecto (un test lee el HTML de origen) da el resumen de resultados de la
    captura 131 del programa de referencia: FS mínimo de cuña 0,989, de plana 1,213 y de vuelco 0,850 (los decimales
    de las opciones, 3), y los datos de entrada exactos del modelo (cada valor del talud, de las juntas y de los
    ajustes, con su unidad).
  - (b) El DXF exportado se relee con una biblioteca de DXF independiente (ezdxf) y sus vértices coinciden con los
    del bloque a 1e-6 m; en un proyecto imperial, a 1e-6 ft con el factor 0,3048. El OBJ se relee línea a línea y da
    los mismos vértices.
  - (c) El PDF lo abre un lector de PDF independiente (el de Qt, `QPdfDocument`) con las páginas del documento.
  - (d) R03-04: el FS que escribe el informe con una malla optimizada es, a 1e-9 y en las tres roturas, el de una malla
    fija con la separación que escribe. En el tutorial 9 de la referencia, las separaciones publicadas de sus cuatro
    pasos (3 × 3, 2,5 × 2,5, 3 × 2 y 2 × 1,333 m) con sus FS publicados.
- Rendimiento: el informe del proyecto por defecto, sin figuras, se genera en < 3 s.
- Idiomas: EN/ES completos, sin claves internas ni textos sin traducir.
- Formatos: PDF legible y con texto seleccionable; DXF R12 (AC1009) ASCII, que abren los programas de CAD libres;
  OBJ de Wavefront (vértices y caras, grupos con nombre).

## UX

Reglas: B5, B6, B11, B12. Checklist Design: estados vacíos (sección sin datos). Humane by Design:
nada se envía fuera del equipo.

Lista por pieza (Block):
- [x] La acción está en un menú y en el buscador de órdenes.
- [x] Lo deshabilitado dice por qué.
- [x] Los colores de bloques, familias y estados coinciden con el resto de vistas y se distinguen también sin color.
- [x] Cada número lleva su unidad o criterio.
- [x] Cambiar un dato recalcula y redibuja (o muestra progreso y Cancelar).
- [x] Las entradas numéricas seleccionan al entrar y validan en línea.
- [x] Escape cierra solo el editor activo; todo se deshace.
- [x] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [x] Ningún nombre del programa de referencia (regla 9).

Lista de OGR-GUI que aplica: Diálogo, Acción y entrada de menú, Proceso largo, Texto.

## Casos límite

- Probabilístico con 30 000 bloques: la tabla de bloques del informe da los N de menor FS (N de las opciones, 50 por
  defecto) y dice cuántos hay y que la tabla completa va a CSV.
- Proyecto sin resumen rellenado: la portada usa el nombre del fichero (o «Proyecto N») y la fecha de hoy.
- Una rotura sin bloques: su sección dice «No se forma ningún bloque» con el motivo; con resultados desfasados o sin
  calcular, lo dice en lugar de los números.
- Imágenes de vistas en tema oscuro: el informe las genera con fondo claro (decisión 10).
- Ruta con caracteres no ASCII: se guarda bien (informe, HTML, DXF y OBJ).
- Un fichero de la versión 14 abre con el resumen y las opciones por defecto y sus resultados siguen al día.
- Cara de más de cuatro vértices en DXF: se escribe en triángulos (3DFACE admite tres o cuatro).

## Fuera de alcance

- Edición libre del informe como un procesador de textos.
- Plantillas de informe de empresa: logo y estilos guardados (decisión 4).
- DOCX (decisión 2); STL u otras mallas (decisión 1).
- Exportar el informe en PDF desde la API sin ventana: la API da el HTML; el PDF necesita la ventana (Qt). La
  spec 017 puede añadirlo con Qt sin pantalla.

## Decisiones de la reevaluación (2026-12-12)

1. **DXF y OBJ** (la propietaria). La ayuda de la referencia exporta OBJ; el borrador pedía DXF. Los dos se escriben
   con la biblioteca estándar, el formato por la extensión.
2. **PDF, HTML e imprimir** (la propietaria). Salen del mismo documento con Qt, sin dependencias; DOCX queda fuera.
3. **Las opciones del informe van en el proyecto** (la propietaria): una sección `report` en el formato 15, junto
   al resumen (`summary`). Las imágenes se capturan al generar.
4. **ezdxf solo para los tests** (la propietaria): extra opcional `[test]` de `pyproject.toml` (MIT, compatible con
   AGPL); el programa escribe el DXF sin ella. Logo de empresa: fuera de alcance (plantillas, sin fuente que lo pida
   más allá de la portada de la referencia).
5. **El resumen y las opciones no tocan los resultados**: sus secciones quedan fuera de la huella del modelo (ni
   siquiera como clave vacía), de modo que un fichero de la versión 14 abre con sus resultados al día.
6. **Secciones vacías**: el agua se oculta con el talud seco y sin encharcamiento; las cargas sin ninguna aplicada;
   las propiedades de bulones sin mallas ni bulones sueltos; la gunita sin aplicar; mallas y bulones sueltos sin
   ninguno; los datos del bloque y la tabla sin resultados al día; las figuras sin imágenes. El índice no las
   nombra.
7. **El API ya tiene `project_summary`** (spec 001: el estado del proyecto). El resumen de esta spec se llama en la
   API `summary_get` / `summary_set`; la sección del fichero, `summary`.
8. **Unidades de la geometría**: la unidad de longitud del proyecto (B12: una sola elección); el DXF lo dice en un
   texto de su cabecera (`$MEASUREMENT` no existe en R12) y el OBJ en un comentario. Las capas, con nombres en
   inglés (datos del fichero, como las claves del `.ogrsb`) y solo letras, cifras y «_» (R12).
9. **Segundo plano siempre**: generar el HTML va en segundo plano con el progreso de `ogr_ui.background` (sin
   pantalla, en línea, como el resto de cálculos); la paginación de Qt, en la ventana.
10. **Fondo claro**: con el tema oscuro, la ventana pasa un momento al tema claro para capturar las figuras y vuelve.
11. **RF-11 y RF-14 ya hechos**: se dejan en la spec con su test de las specs 010 y 014.
12. **Las fuerzas favorables con nombre**: el panel de detalle de la spec 010 escribe con «_» las claves que no
    conoce («passive support», sin traducir: anomalía avisada, regla 6); los nombres pasan a una tabla de la API
    que usan el informe y el panel.

Decisiones de la revisión de los ficheros generados (2026-12-13, la propietaria pidió arreglar lo pendiente):

13. **Las roturas una al lado de otra.** En sus coordenadas, las tres roturas son bloques alternativos del mismo talud y
    se superponen dentro de él. La exportación ofrece además ponerlas a lo largo de la cresta, cada una con su talud y
    su freática (capas `SLOPE_WEDGE`, `BOLTS_WEDGE`…), como la vista «Todos los análisis»: la primera queda en sus
    coordenadas y las demás solo se trasladan, con un hueco de una altura de talud. La ventana lo ofrece por defecto;
    la API, en sus coordenadas.
14. **Números de las tablas** (cambia lo que escriben las columnas de la spec 010): un recuento sin decimales
    («Número de bloques 9»), y un valor menor que 1e-9 en unidades internas, resto de una suma que es cero, se
    escribe 0 (la regla de OGR-CoreBlock de no escribir un cero falso lo daba como «0.00000000»).
15. **Figuras en el idioma del informe**: las vistas se dibujan un momento en el idioma del informe para capturarlas
    (como el tema claro de la decisión 10) y vuelven al de la ventana. Las gráficas guardan los textos con los que se
    calcularon.
16. **Los decimales del espaciado de una malla optimizada (RF-24; R03-04).** Con los dos decimales de fábrica, 1,3333 m
    sale «1.33 m» y 0,6667 m sale «0.67 m», que ya es más de lo calculado. Se escriben los decimales de las opciones y, si
    con ellos se redondea, los que falten hasta cuatro (la décima de milímetro). Con una relación que no da un número
    exacto (0,5 / 1,5), el espaciado vertical exacto es el horizontal entre la relación, y los dos están en el informe.

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Informe del proyecto por defecto y de un probabilístico revisados en los dos idiomas.
- [x] DXF abierto en un programa de CAD libre en la demostración (o releído con ezdxf si no hay ninguno instalado).
- [x] Lista UX marcada.
