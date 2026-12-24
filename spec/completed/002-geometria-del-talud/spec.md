# Spec 002 — Geometría del talud

> Estado: **hecha** (validada el 2026-12-08, con la `v0.1.1` de OGR-CoreBlock fijada; informe en
> `tasks.md`, T12). La propietaria dio por buena la demostración con las capturas de los diálogos el
> mismo día. Aprobada y reevaluada el 2026-12-08 contra el código de la spec 001, la
> `v0.1.1` de OGR-CoreBlock y la bibliografía. Las respuestas de la clarificación están en «Decisiones
> de la reevaluación»: las cuatro dudas abiertas las contestó la propietaria ese día, y pidió seguir
> con el plan, las tareas y la implementación. Las decisiones 18 y 19 salieron durante el plan y la
> implementación. **Cambiada por R01-25 (2026-12-16)**: con la longitud automática, la plana y el vuelco toman
> 25 m de talud (como el programa de referencia) y la cuña ningún límite (RF-8); el diálogo lo dice bajo la casilla.
> **Cambiada por R01-29 (2026-12-18)**: un buzamiento negativo de la cara superior se sigue rechazando (RF-16), pero
> el mensaje (API, fichero, lotes) dice cómo se escribe, en positivo y con la dirección girada 180°, y el diálogo lo
> dice y ofrece un botón que lo escribe así; el campo conserva el número fuera de rango con OGR-CoreBlock `v0.1.18`.
> **Cambiada por R02-04 (2026-12-21)**: la longitud automática son 25 unidades de longitud del proyecto (25 ft en
> imperial, como el programa de referencia), guardada en `slope.automatic_length` (formato 22); el diálogo y el
> informe la dicen en esas unidades.
> **Cambiada por R02-23 (2026-12-24)**: con la longitud automática, su casilla gris enseña la que se usa (25); la tecleada se
> guarda y vuelve al desmarcarla. El botón del buzamiento negativo dice los dos planos, el que queda y el escrito. Al
> cambiar la dirección de la cara del talud, un botón ofrece girar también la cara superior que tenía la misma.
> **Cambiada por R02-25 (2026-12-24)**: en un análisis probabilístico, la orientación de la grieta puede variar con una
> distribución de Fisher (σ en grados o K) en lugar de su buzamiento y su dirección por separado (`slope.crack_statistics`,
> formato 29); el diálogo y el informe la dicen.

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (clarificación,
> plan, tareas, implementación), como dice la regla 10 de `AGENTS.md`. Si una
> dependencia **dura** no está hecha, no se empieza: se avisa a la propietaria
> con la lista de lo que falta. Una **blanda** no bloquea: la spec se hace sin
> ella y la conecta cuando llega (el plan dice cómo). Antes del plan, además, la
> spec se **reevalúa** contra el estado actual del código y de las specs de las
> que depende (`/sdd-clarify`): el software avanza y lo escrito hoy puede haber
> quedado atrás.

Fase 2 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-002 Orientaciones y planos | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| C-012 Unidades | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| S-001 Ventana, proyecto y esqueleto | este repositorio | **dura** | `001-ventana-proyecto-y-esqueleto` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-016a Editores comunes (parte a: orientaciones y propiedades de junta, y las piezas comunes de los editores: caja numérica y diálogo con Aplicar) | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta que fija este repositorio la incluye (la `v0.1.1` ya la trae: ver abajo) |

La necesitan (dependencia dura): S-004, S-005, S-006.

Comprobación del 2026-12-08 (paso 0 de la clarificación y del plan), con la `v0.1.1` de OGR-CoreBlock
fijada en `pyproject.toml` e instalada desde su etiqueta:

- C-002 y C-012: **hechas** (roadmap de OGR-CoreBlock «Hecho», versión 0.1.0; la `v0.1.1` es
  posterior).
- S-001: **hecha** (`spec/completed/001-ventana-proyecto-y-esqueleto/`, roadmap «Hecho»).
- C-016a, blanda: **disponible**. El roadmap de OGR-CoreBlock la marca «Hecho» con versión 0.2.0,
  pero se publicó en la `v0.1.1` (su `CHANGELOG.md`: «Spec 016 … `ogr_coreblock.ui.editors`»). La
  columna «Versión» de ese roadmap no coincide con las etiquetas publicadas: se avisa a OGR-CoreBlock
  (decisión 12). Esta spec usa de ella la caja numérica con unidad (`ValueBox`) y el diálogo con
  Aplicar, Aceptar y Cancelar (`EditorDialog`).

Última reevaluación: 2026-12-08 (`/sdd-clarify`, decisiones abajo).

## Contexto y objetivo

Las tres roturas se calculan sobre un único talud: la cara del talud, la cara superior, la
inclinación general de la base (solo la usa el vuelco), la grieta de tracción opcional y el peso
específico de la roca. Esta spec define esos datos, sus valores por defecto, sus límites, su
validación y su significado geométrico (dónde quedan la cresta, el pie, la berma y la longitud), y
los dos diálogos que los editan: «Slope Geometry» / «Geometría del talud», con una figura
explicativa al lado (captura 040), y «Slope Properties» / «Propiedades del talud» (captura 042).

Esta spec **no forma ningún bloque**: los bloques llegan con las specs 004–006, que usan estos datos
(decisión de la propietaria del 2026-12-08, como en la 001). La altura, la longitud y la anchura de
berma limitan el tamaño máximo de los bloques, y eso cambia el FS; cómo lo limitan en cada rotura,
cómo corta la grieta una cuña o un bloque plano y cómo se generan los bloques de vuelco está en las
specs 004–006, con su validación numérica. Aquí se fija el dato, su medida y la geometría del talud
que forman.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 040, 041,
042 y 177; `03_dialogos_de_entrada.md`, «Slope Geometry» y «Slope Properties»; `_notas_sesion.md`)
y su ayuda descargada (temas «Slope Geometry», «Slope Height», «Slope Length», «Bench Width»,
«Overall Base Inclination», «Tension Crack», «Overhanging Slope», «Material Strength», «Slope
Geometry Statistics»). Convenio de orientaciones: buzamiento y dirección de buzamiento de
OGR-CoreBlock 002 (x Este, y Norte, z arriba). Fórmulas de planos y líneas: Hoek y Bray (1981),
apéndice 2; Wyllie y Mah (2004), apéndice III.

Depende de: spec 001; OGR-CoreBlock 002 (orientaciones y planos) y 012 (unidades); usa las piezas
comunes de los editores de OGR-CoreBlock 016.

## Usuarios / actores

- Geotécnico que describe un talud o un banco medido en campo.
- Las specs 004, 005 y 006, que construyen sus bloques con estos datos y su geometría.
- La API y el servidor MCP (spec 017), que leen y cambian el talud sin ventana.
- El análisis probabilístico (spec 012) y el de sensibilidad (spec 011), que varían estos datos.

## Historias de usuario

- H1: Como geotécnico quiero dar la orientación de la cara del talud y de la cara superior, la altura y la berma, viendo en una figura qué es cada cota, para no equivocarme de convenio.
- H2: Como geotécnico quiero limitar la longitud del talud y la anchura de berma, para que las cuñas casi paralelas al talud no salgan de tamaño irreal.
- H3: Como geotécnico quiero añadir una grieta de tracción con cualquier orientación, no solo vertical, y que se ignore si es despreciable.
- H4: Como usuario quiero saber en el momento por qué un dato no vale.

## Requisitos funcionales (EARS)

Datos y valores por defecto (los del proyecto por defecto, spec 001):

- **RF-1** (ubicuo): EL SISTEMA situará el punto de origen del talud en el punto medio de su cresta, por defecto (0, 0, 0), editable; cambiarlo traslada todo el talud.
- **RF-2** (ubicuo): EL SISTEMA definirá la cara del talud por su buzamiento (por defecto 65°), su dirección de buzamiento (185°), su altura (15 m), la casilla «Overhanging» / «Talud en voladizo» (desmarcada) y su longitud, automática o dada (por defecto dada, 25 m).
- **RF-3** (ubicuo): EL SISTEMA medirá la altura del talud en vertical, desde la base horizontal del talud hasta un punto de la cresta de referencia: el origen en la geometría del talud; cada rotura puede fijar el suyo (la cuña, la intersección de la junta 1 con la cresta, spec 004).
- **RF-4** (ubicuo): EL SISTEMA definirá la cara superior por su buzamiento (por defecto 0°), su dirección de buzamiento (185°), que no tiene por qué coincidir con la de la cara del talud, y su anchura de berma, automática o dada (por defecto dada, 7,5 m).
- **RF-5** (ubicuo): EL SISTEMA medirá la anchura de berma en horizontal y perpendicular a la cresta en planta, aunque la cara superior tenga buzamiento: su límite es el plano vertical paralelo a la cresta a esa distancia por detrás de ella.
- **RF-6** (ubicuo): EL SISTEMA medirá la longitud del talud a lo largo de la cresta (la intersección de las dos caras), centrada en el origen.
- **RF-7** (opcional): DONDE «Talud en voladizo» esté marcado, EL SISTEMA pondrá la roca al otro lado del plano de la cara del talud, de modo que la cara baja desde la cresta hacia el interior del macizo, con el buzamiento y la dirección de buzamiento del plano tal como se dan.
- **RF-8** (ubicuo): EL SISTEMA dará a las roturas la longitud y la anchura de berma dadas como límites del tamaño de los bloques y ningún límite cuando sean automáticas.
- **RF-9** (ubicuo): EL SISTEMA definirá la inclinación general de la base para el vuelco (por defecto 36°) como el ángulo de la recta que va del pie del talud al punto de salida en la cara superior.
- **RF-10** (opcional): DONDE la casilla «Tension crack exists» / «Hay grieta de tracción» esté marcada (por defecto desmarcada), EL SISTEMA definirá la grieta por su buzamiento (por defecto 70°), su dirección de buzamiento (165°), una sola distancia a la cresta (0 m), que cada rotura mide a su manera (specs 004 y 005), y la casilla «Define minimum area» / «Área mínima de grieta» (desmarcada) con su área (0,01 m²).
- **RF-11** (ubicuo): EL SISTEMA definirá las propiedades del material del talud por su peso específico (por defecto 26 kN/m³); la resistencia interna de la roca para el vuelco por flexión la añade la spec 006.

Geometría que forman:

- **RF-12** (ubicuo): EL SISTEMA calculará de estos datos la geometría del talud: la dirección e inmersión de la cresta, la dirección hacia la que mira el talud, la cota de la base, el punto del pie bajo el origen, el punto de berma (si la berma es dada), los extremos de la cresta (si la longitud es dada) y el ángulo de cada cara medido perpendicular a la cresta.

Diálogos y validación:

- **RF-13** (ubicuo): EL SISTEMA tendrá «Slope» / «Talud» > «Geometry…» / «Geometría…», un diálogo con los campos agrupados a la izquierda (origen, cara del talud, cara superior, inclinación general de la base, grieta de tracción) y una figura explicativa a la derecha que señala los buzamientos, las direcciones, la altura, la longitud, la berma, la inclinación general de la base y la grieta, con «Apply» / «Aplicar» (aplica sin cerrar), «OK» / «Aceptar» y «Cancel» / «Cancelar».
- **RF-14** (evento): CUANDO el usuario pase el puntero por un campo o le dé el foco, EL SISTEMA resaltará en la figura la cota o el ángulo que ese campo define.
- **RF-15** (ubicuo): EL SISTEMA tendrá «Slope» / «Talud» > «Properties…» / «Propiedades…», un diálogo con el peso específico de la roca, con «Aplicar», «Aceptar» y «Cancelar».
- **RF-16** (no deseado): SI un dato está fuera de rango (buzamiento de una cara o de la grieta fuera de 0–90°, inclinación general de la base fuera de (0°, 90°), dirección fuera de 0–360°, altura, longitud, berma, peso específico o área mínima no positivos, distancia de grieta negativa, origen no finito), ENTONCES EL SISTEMA lo marcará en el campo con el motivo mientras se escribe y no aplicará el diálogo, con «Aplicar» y «Aceptar» en gris diciendo por qué.
- **RF-17** (no deseado): SI las dos caras no forman un talud (son paralelas y no tienen cresta, o la cara del talud sube desde la cresta, como pasa cuando la cara superior buza más que la cara en su misma dirección), ENTONCES EL SISTEMA lo dirá con el motivo y no aplicará el diálogo.
- **RF-17b** (evento): CUANDO el usuario cambie la orientación de una cara o la casilla «Talud en voladizo», EL SISTEMA mostrará en el diálogo hacia dónde mira el talud y el ángulo de la cara en sección (mayor de 90° si vuelca), para que un voladizo sin marcar o marcado de más se vea en el momento.
- **RF-18** (ubicuo): EL SISTEMA guardará cada «Aplicar» o «Aceptar» que cambie algo como una sola entrada de deshacer, con nombre («Slope geometry» / «Geometría del talud», «Slope properties» / «Propiedades del talud»); uno que no cambia nada no añade ninguna.
- **RF-19** (estado): MIENTRAS un diálogo del talud esté abierto, EL SISTEMA no dejará cambiar el modelo ni las unidades desde el resto de su ventana.
- **RF-20** (ubicuo): EL SISTEMA mostrará cada número de los diálogos en la unidad del sistema del proyecto, con su símbolo, y guardará el valor en unidades internas.

Fichero y API:

- **RF-21** (ubicuo): EL SISTEMA guardará el talud en el fichero del proyecto; un fichero de un formato anterior abrirá con el talud por defecto y lo dirá (spec 001, RF-8).
- **RF-22** (ubicuo): EL SISTEMA dará en la API, sin ventana, la lectura del talud con su geometría (RF-12) y sus problemas (RF-17), y el cambio de la geometría y de las propiedades, con el mismo resultado y la misma entrada de deshacer que la ventana.

## Lo que se comprueba en otras specs

Decisión de la propietaria del 2026-12-08: lo que solo se comprueba con un bloque pasa a la spec que
forma ese bloque. Aquí queda el dato y su medida.

| Qué | Antes (borrador) | Pasa a |
|---|---|---|
| La longitud y la berma dadas limitan el tamaño de la cuña y del bloque plano; si el bloque ya es menor no cambian | RF-7 | S-004 (RF-2), S-005 (RF-3) |
| Con longitud o berma automáticas, el talud se dibuja con el tamaño del bloque calculado | RF-8 | S-004, S-005, S-010 |
| Altura medida desde la intersección de la junta 1 con la cresta | RF-3 | S-004 |
| La grieta es un plano sin resistencia que solo recorta y puede recibir agua; nunca junta | RF-11 | S-004, S-005, S-007 |
| La grieta de área menor que la mínima se ignora en ese bloque | RF-12 | S-004, S-005 |
| La geometría no cumple las condiciones del vuelco: se dice en su vista | RF-18 | S-006 |
| La grieta no recorta el bloque de forma admitida: «No se forma ningún bloque» | RF-19 | S-004, S-005 |
| Botón de distribución junto a cada dato que la admite | RF-20 | S-012 (RF-2) |
| Resistencia interna de la roca para el vuelco por flexión | RF-13 | S-006 (RF-2) |
| Bloque plano del proyecto por defecto: 555,5 m³, altura 5,93 m, limitado por la berma de 7,5 m | validación (a) | S-005 (ya en su tabla) |
| Verificaciones de cuña y plana del programa de referencia (son de FS, no de geometría) | validación (c) | S-004, S-005 |

## Requisitos no funcionales

- Validación numérica (regla 1), contra cálculo a mano con las fórmulas de Hoek y Bray (1981,
  apéndice 2) y Wyllie y Mah (2004, apéndice III), tolerancia 1e-6 relativa en longitudes y ángulos:
  - (a) proyecto por defecto: cresta horizontal de dirección 95°; el talud mira a 185°; pie bajo el
    origen a 15 / tan 65° = 6,9946 m en horizontal hacia 185° y 15 m por debajo; punto de berma a
    7,5 m en horizontal hacia 5° y cota 0; extremos de la cresta a ±12,5 m hacia 95°.
  - (b) cara superior de 15° hacia 185°: el punto de berma sigue a 7,5 m en horizontal y sube
    7,5 · tan 15° = 2,0096 m; sobre la cara superior quedan 7,5 / cos 15° = 7,7646 m.
  - (c) cara superior con otra dirección (10° hacia 215°): la cresta es la intersección de las dos
    caras (dirección e inmersión por la fórmula de Hoek y Bray, independiente del producto
    vectorial) y la berma se mide perpendicular a la cresta en planta.
  - (d) talud en voladizo (plano 70° hacia 5°, voladizo marcado, cara superior 0°): el talud mira a
    185° y el pie queda 15 / tan 70° = 5,4596 m por detrás de la cresta.
- Rendimiento: aplicar un cambio del talud y redibujar lo que haya < 400 ms (B2). En esta spec lo
  que se redibuja es la barra de estado; las vistas lo miden en la spec 010.
- Idiomas: nombres de campo en inglés y español; la figura lleva textos traducibles, no imágenes con texto.

## UX

Reglas: B1, B2, B3 (los datos que más mueven el FS, a mano), B6, B8 (entradas tolerantes,
seleccionar al entrar, Escape solo cancela el editor; la coma decimal, ver decisión 19), B9 (cada
cambio se deshace), B12.
Lo propio del programa (`guia-de-interfaz.md`): «La geometría del talud se edita con una figura
explicativa al lado».

Lista por pieza (Block), marcada en la validación del 2026-12-08 (`tasks.md`, T12):
- [x] La acción está en un menú y en el buscador de órdenes.
- [x] Lo deshabilitado dice por qué.
- [x] Los colores de bloques, familias y estados coinciden con el resto de vistas y se distinguen también sin color. (No aplica: esta spec no dibuja bloques.)
- [x] Cada número lleva su unidad o criterio.
- [x] Cambiar un dato recalcula y redibuja (o muestra progreso y Cancelar).
- [x] Las entradas numéricas seleccionan al entrar y validan en línea.
- [x] Escape cierra solo el editor activo; todo se deshace.
- [x] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [x] Ningún nombre del programa de referencia (regla 9).

Lista de OGR-GUI que aplica: Diálogo (todos los puntos), Acción y entrada de menú, Texto.

## Casos límite

- Talud vertical (90°): forma talud; el pie queda bajo la cresta.
- Talud en voladizo: la cara baja hacia el interior del macizo (RF-7); marcar el voladizo en un plano que no lo es da un talud que mira al lado contrario, y la figura y la geometría lo dicen (dirección hacia la que mira).
- Cara superior con dirección de buzamiento distinta de la del talud: cresta no horizontal; la altura se mide según RF-3.
- Cara superior más inclinada que la cara del talud en su misma dirección: no forma talud (RF-17), con o sin voladizo.
- Caras paralelas o coincidentes: no hay cresta (RF-17).
- Dirección de buzamiento 360°: vale y es la misma que 0°.
- Distancia de grieta 0 con área mínima > 0: el dato vale; su efecto, en las specs 004 y 005.
- Datos de la grieta con la casilla desmarcada: se guardan (al volver a marcarla reaparecen) y no cambian ningún resultado; lo mismo la longitud y la berma cuando son automáticas y el área mínima desmarcada.
- Cambio de unidades con el diálogo abierto: no se puede (RF-19).
- Fichero del formato 1 (spec 001): abre con el talud por defecto y se guarda en el formato 2.
- Escribir con coma decimal en español: la caja numérica común de OGR-GUI solo admite punto decimal, en todos los idiomas (decisión 19).

## Fuera de alcance

- Formar bloques y su validación numérica (specs 004–006; tabla «Lo que se comprueba en otras specs»).
- Taludes con varias caras o bancos múltiples en un mismo modelo (el diseño de banco es la spec 013).
- Topografía irregular o superficies no planas.
- El agua (spec 007), las cargas (spec 008), la generación de bloques de vuelco (spec 006) y las
  distribuciones (spec 012).
- La vista 3D del talud (spec 010): la figura del diálogo es un esquema, no está a escala.

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde, con la etiqueta de OGR-CoreBlock fijada. (Con la `v0.1.1`: 143 pasados, 0 fallos, 1 omitido.)
- [x] Los casos geométricos de la validación numérica dentro de tolerancia.
- [x] Demostración manual de los diálogos con la figura en los dos idiomas y los dos temas (la propietaria, con las capturas, el 2026-12-08).
- [x] Lista UX marcada.

## Decisiones de la reevaluación

[DECIDIDO 2026-12-08, propietaria: las cuatro dudas abiertas, con la opción recomendada; el resto,
aprobado al pedir seguir con el plan, las tareas y la implementación.]

**Ambigüedades**

1. **Altura con cresta inclinada (RF-3).** La ayuda de la referencia mide la altura «desde la
   intersección de la junta 1 con la cresta»: depende de una junta, que es de la 003 y la 004. La
   base es horizontal (si no, el punto de referencia no importaría). Aquí la referencia es el origen;
   la cuña fija el suyo en la 004.
2. **Berma (RF-5).** «Horizontal y perpendicular a la cresta» se concreta en planta: el límite es el
   plano vertical paralelo a la cresta a esa distancia. Con cresta horizontal es lo mismo que la
   distancia horizontal en la dirección de buzamiento del talud.
3. **Voladizo (RF-7).** La ayuda dice que con la casilla marcada se dan «el buzamiento y la dirección
   apropiados» y que sin ella la entrada «no se interpreta bien». Se concreta: el plano es el mismo y
   la roca queda al otro lado, como el factor η = −1 de la solución completa de la cuña de Hoek y Bray
   (1981, apéndice 2). Un plano 70/5 con voladizo es una cara de 110° que mira a 185°.
4. **Distancia de la grieta (RF-10).** [DECIDIDO 2026-12-08, propietaria: un solo dato, la distancia a
   la cresta (m, ≥ 0); en la cuña se mide sobre la traza de la junta 1 en la cara superior (ayuda de
   la referencia, la fija la 004); en la plana lo decide la 005, que tiene la duda abierta.]
5. **Área mínima (RF-10).** Ni la ayuda ni las capturas dan su valor por defecto. Los ficheros de
   ejemplo de la referencia guardan 0,01 m² con la casilla desmarcada: se toma ese.
6. **Rejilla de propiedades (RF-13).** La referencia usa una rejilla Tipo | Dato. Aquí, campos
   agrupados por cara con la caja numérica común de OGR-CoreBlock 016, que ya valida en línea,
   selecciona al entrar y lleva la unidad (B8, B12). Las mismas filas y el mismo orden.

**Contradicciones**

7. **Validación por bloques.** La spec decía que la geometría se valida «a través de los bloques que
   forma», pero no forma ninguno: los bloques son de las specs 004–006, que dependen de esta.
   [DECIDIDO 2026-12-08, propietaria: lo que solo se comprueba con un bloque pasa a la spec que lo
   forma (tabla «Lo que se comprueba en otras specs»); aquí, la geometría del talud contra cálculo a
   mano.]
8. **Hojas de cálculo de verificación.** Las dos hojas de la referencia (`Planar Geometry
   Verifications_Calculations.xlsx`, `Wedge Geometry Verifications_Calculations.xlsx`) son tablas de
   FS frente a altura, resistencia y sismo, no cálculos de geometría: pasan a la 004 y la 005.
9. **Diálogos (RF-11, RF-15).** [DECIDIDO 2026-12-08, propietaria: dos diálogos, «Geometría…» y
   «Propiedades…», como la referencia (capturas 040 y 042).] La spec 006 (RF-2) ya pide la
   resistencia de la roca «en las propiedades del talud» y la 007 pondrá allí el agua.
10. **Distribuciones (RF-20 del borrador).** El botón de distribución vive en el análisis
    probabilístico (spec 012, RF-2), que necesita C-010 y C-016c. Pasa allí con la lista de datos de
    la captura 177 y de las notas de sesión (dirección de la cara, altura, longitud, buzamiento y
    dirección de la cara superior, berma, inclinación de la base, buzamiento, dirección y distancia
    de la grieta, peso específico): la altura admite distribución y el buzamiento de la cara no (la
    ayuda tampoco lo lista, y el diseño de banco lo barre).

**Casos límite**

11. Recogidos en «Casos límite»: dirección 360°, datos guardados con la casilla desmarcada (no
    entran en la huella del modelo, así que no dejan desfasado ningún resultado), fichero del
    formato 1, coma decimal.

**Desfasado**

12. **Versiones de OGR-CoreBlock.** La columna «Versión» de su roadmap planeaba 0.2.0 para C-016a,
    pero todas sus specs hechas salieron en la `v0.1.0` y la `v0.1.1`. La dependencia blanda está
    disponible con la etiqueta que ya fija este repositorio. Se dice en el informe final para que
    OGR-CoreBlock corrija su roadmap (regla 6).
13. **Formato del proyecto.** La spec 001 dejó el formato en la versión 1, con la sección `settings`;
    esta spec añade el talud, sube a la 2 y trae la conversión (spec 001, plan, «Compatibilidad»).
14. **Menú «Talud».** La spec 001 lo deja preparado y oculto hasta que llegue su primera orden: esta
    spec lo muestra. La barra de herramientas no cambia (RF-30 de la 001).
15. **Origen (RF-1).** [DECIDIDO 2026-12-08, propietaria: editable, como en la referencia.] Mueve las
    coordenadas del talud (regla 7) y, cuando llegue la 007, las cotas de agua, que son absolutas.

**Choques con la constitución**

16. **Regla 7.** Los datos de esta spec no son ajustes, pero sus casillas (voladizo, longitud y berma
    automáticas, grieta, área mínima) sí lo parecen. Aquí cada una mueve un número de la geometría
    (RF-12: el lado de la roca, los límites que se dan a las roturas, la huella del modelo); su efecto
    sobre el FS lo prueban las specs 004–006.
17. **Regla 1.** Las cuatro comprobaciones de la validación son cálculo a mano con fórmulas
    publicadas, no lo que imprime el código.

**Cambio durante el plan (2026-12-08), regla 6**

18. **RF-17 no podía proponer el voladizo.** La spec aprobada decía «propondrá marcar el voladizo si
    eso lo arregla». Con la lectura de la decisión 3 (el plano es el mismo y la roca cambia de lado),
    marcar el voladizo no cambia nunca si las dos caras forman talud: el tramo de cara que sale de la
    cresta es el mismo, solo cambia de qué lado está la roca. Lo que cambia es hacia dónde mira el
    talud. Se comprobó con 200 000 pares de caras al azar: ninguna diferencia. Un voladizo olvidado no
    da un error, sino un talud válido que mira al lado contrario. Por eso RF-17 ya no propone nada y
    RF-17b muestra hacia dónde mira el talud y el ángulo de la cara en sección, que delatan la casilla
    olvidada. Se dice a la propietaria en el informe de la spec.

19. **Coma decimal (B8).** La guía de Block dice que una entrada numérica «acepta coma y punto según
    el idioma». La caja común de la suite (`NumberBox` de OGR-GUI, que usa `ValueBox` de OGR-CoreBlock
    016) «muestra y admite punto decimal, y solo punto, sea cual sea el idioma» (su documentación).
    Esta spec usa la caja común y no la cambia (principio 1: lo común se pide, no se escribe): en
    español se escribe con punto. El choque entre B8 y OGR-GUI se dice a la propietaria para que lo
    resuelva en la suite (cambiar B8 o pedir la coma a OGR-GUI).
