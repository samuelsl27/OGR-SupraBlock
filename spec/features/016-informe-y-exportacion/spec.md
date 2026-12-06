# Spec 016 — Informe y exportación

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

Fase 5 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| S-010 Vistas y resultados | este repositorio | **dura** | `010-vistas-y-resultados` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): ninguna todavía.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

El trabajo de un geotécnico acaba en un informe: datos de entrada, resultados de las tres roturas,
figuras, y quién lo hizo. Esta spec define el resumen del proyecto (título, autor, empresa,
comentarios), el informe con secciones que se eligen, su exportación a PDF y su impresión, y las
demás salidas: tablas y gráficas a CSV y Excel, la geometría 3D a DXF y la impresión o copia de una
vista. Se mejora lo que el análisis señala: una sola elección de unidades en todo el informe (B12),
la semilla del probabilístico escrita, las fuerzas favorables señaladas (B11) y los bloques
infinitamente estables fuera de las estadísticas.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 124 y
130–133; `04_resultados_y_salidas.md`, «Informe» y «Otras salidas») y su ayuda descargada (temas
«Report Generator», «Project Summary», «Print», «Export 3D Geometry», «Copy to Clipboard»). Modelo de
informe de la suite: el de OGR Data (informe HTML con exportación).

Depende de: specs 001–015.

## Usuarios / actores

- Geotécnico que entrega un informe de estabilidad a un cliente o lo archiva con el proyecto.
- Revisor que comprueba los datos de entrada y los resultados de un informe ajeno.

## Historias de usuario

- H1: Como geotécnico quiero rellenar título, autor, empresa y comentarios una vez y que salgan en el informe y en las impresiones.
- H2: Como geotécnico quiero elegir las secciones del informe y exportarlo a PDF.
- H3: Como geotécnico quiero exportar la geometría de los bloques a DXF para llevarla a un programa de CAD.
- H4: Como revisor quiero que el informe diga todo lo necesario para repetir el cálculo.

## Requisitos funcionales (EARS)

Resumen del proyecto:

- **RF-1** (ubicuo): EL SISTEMA tendrá «Project summary» / «Resumen del proyecto» con título del proyecto, análisis, autor, empresa, fecha de creación y comentarios (cinco líneas), guardados en el proyecto, con valores por defecto del usuario para autor y empresa.
- **RF-2** (ubicuo): EL SISTEMA pondrá el resumen en la portada del informe y en el pie de las impresiones.

Informe:

- **RF-3** (ubicuo): EL SISTEMA generará un informe en una ventana propia con vista previa paginada, índice navegable y búsqueda.
- **RF-4** (ubicuo): EL SISTEMA permitirá mostrar u ocultar cada sección: portada, índice, título, resumen del proyecto, ajustes del proyecto, geometría y propiedades del talud, orientaciones de juntas (por familia, con sus ajustes de plana y vuelco y la junta basal), propiedades de junta, agua, cargas, propiedades de bulones, gunita, mallas y bulones sueltos, resumen de resultados (FS mínimo o probabilidad de cada rotura), datos del bloque visto de cada rotura y tabla de bloques; las secciones sin datos se ocultan solas.
- **RF-5** (ubicuo): EL SISTEMA escribirá en el informe la versión del programa y la etiqueta de OGR-CoreBlock, la norma y los coeficientes usados, el filtro de modos y el escalado aplicados, el filtro de resultados aplicado y, en probabilístico, el muestreo, el número de muestras y la semilla efectivamente usada.
- **RF-6** (ubicuo): EL SISTEMA usará en todo el informe las unidades del proyecto, escritas junto a cada valor.
- **RF-7** (ubicuo): EL SISTEMA señalará en los resultados las fuerzas solo favorables (cohesión, sostenimiento pasivo, agua encharcada que estabiliza) y separará los bloques infinitamente estables de las estadísticas (B11).
- **RF-8** (ubicuo): EL SISTEMA permitirá insertar en el informe imágenes de las vistas y gráficas abiertas y comentarios del usuario, y elegir portada, estilo, cabecera y pie, marca de agua y saltos de página.
- **RF-9** (evento): CUANDO el usuario exporte el informe, EL SISTEMA lo guardará en PDF; también permitirá imprimirlo y guardarlo en HTML [NECESITA ACLARACIÓN: formatos].
- **RF-10** (ubicuo): EL SISTEMA generará el informe en el idioma activo; el usuario puede elegir el otro idioma solo para el informe.

Otras salidas:

- **RF-11** (ubicuo): EL SISTEMA exportará la tabla de resultados, el detalle de los bloques de vuelco y los datos de cada gráfica a CSV y a Excel, con unidades en la cabecera (specs 010 y 014).
- **RF-12** (evento): CUANDO el usuario elija «Export 3D geometry» / «Exportar geometría 3D», EL SISTEMA guardará en DXF el talud, el bloque visto de cada rotura activa (o todos los de la tabla, a elección), las juntas recortadas, la superficie freática y los bulones, cada uno en su capa con nombre.
- **RF-13** (evento): CUANDO el usuario elija «Print» / «Imprimir», EL SISTEMA imprimirá la vista o la gráfica activa con el resumen del proyecto al pie, con vista previa.
- **RF-14** (ubicuo): EL SISTEMA copiará al portapapeles la vista o la gráfica activa como imagen (spec 010).
- **RF-15** (no deseado): SI el fichero de destino no se puede escribir, ENTONCES EL SISTEMA dirá por qué y no perderá el informe generado.
- **RF-16** (estado): MIENTRAS el informe tarde más de 1 s en generarse, EL SISTEMA lo hará en segundo plano con progreso y Cancelar.

## Requisitos no funcionales

- Validación: el informe del proyecto por defecto contiene los datos de entrada exactos y los FS de
  las tres roturas con los decimales de las opciones; un test lee el PDF (o el HTML de origen) y
  compara cada valor con el modelo. El DXF exportado se relee con una biblioteca de DXF y sus
  vértices coinciden con los del bloque a 1e-6 m.
- Rendimiento: informe del proyecto por defecto (unas 10 páginas) en < 3 s.
- Idiomas: EN/ES completos, sin claves internas ni textos sin traducir.
- Formatos: PDF legible y con texto seleccionable; DXF en una versión que abren los programas de CAD
  libres [NECESITA ACLARACIÓN: versión de DXF].

## UX

Reglas: B5, B6, B11, B12. Checklist Design: estados vacíos (sección sin datos). Humane by Design:
nada se envía fuera del equipo.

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

Lista de OGR-GUI que aplica: Diálogo, Acción y entrada de menú, Proceso largo, Texto.

## Casos límite

- Probabilístico con 30 000 bloques: la tabla de bloques del informe se resume (estadísticas y los N peores) y se dice; la tabla completa va a CSV.
- Proyecto sin resumen rellenado: la portada usa el nombre del fichero y la fecha.
- Una rotura sin bloques: su sección dice «No se forma ningún bloque» con el motivo.
- Imágenes de vistas en tema oscuro: el informe las genera con fondo claro.
- Ruta con caracteres no ASCII: se guarda bien.

## Fuera de alcance

- Edición libre del informe como un procesador de textos.
- Plantillas de informe de empresa (logos y estilos guardados) [ver duda].
- Exportación de la geometría a formatos de malla (OBJ, STL) para otros programas 3D [ver duda].

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Informe del proyecto por defecto y de un probabilístico revisados en los dos idiomas.
- [ ] DXF abierto en un programa de CAD libre en la demostración.
- [ ] Lista UX marcada.

## Dudas abiertas

- [NECESITA ACLARACIÓN: la ayuda de la referencia exporta la geometría 3D en OBJ y el análisis de interfaz anotó DXF; ¿DXF solo (encargo) o también OBJ/STL para programas 3D?]
- [NECESITA ACLARACIÓN: formatos del informe: PDF obligatorio; ¿HTML y DOCX también?]
- [NECESITA ACLARACIÓN: ¿se guardan en el proyecto las opciones del informe (secciones, imágenes, comentarios) o en las preferencias del usuario?]
- [NECESITA ACLARACIÓN: ¿logo de empresa en la portada como dato del usuario?]
