# Spec 009 — Sostenimiento del talud

> Estado: hecha (2026-12-11), con el OK de la propietaria a la demostración. La propietaria pidió reevaluarla,
> planificarla y hacer todas sus tareas en una vez. **Cambiada por R01-25 (2026-12-16)**: con «normal a la cara», el diálogo enseña en gris
> la dirección e inmersión que toma el bulón (RF-5, RF-9), y «Sostenimiento > Colocar bulón suelto» pone uno donde se
> hace clic en la cara del talud o en la superior de una vista 3D (RF-9). **Cambiada por R01-31 (2026-12-18)**: los
> parámetros de cada propiedad de bulón en uso (las capacidades de su tipo, la de corte si la usa, la longitud adherida
> finita) son variables de sensibilidad y aleatorias, y su valor llega a todos sus bulones; «Sostenimiento > Estadística
> de bulones…» da sus distribuciones, que la propiedad guarda en `statistics` (formato 21).
> **Cambiada por R02-13 (2026-12-23)**: el espesor y la
> resistencia de la gunita aplicada (cuña y plana) y la longitud y los espaciados de cada malla son variables de
> sensibilidad; el espaciado de una malla optimizada es un resultado y no lo es.
> **Cambiada por R02-15 (2026-12-23)**: en el vuelco, la capacidad del diagrama donde el bulón entra en la roca (RF-13)
> queda comprobada para los tipos que no son de fuerza simple. El programa de referencia aplica solo la capacidad a
> tracción, y da más FS; «Bulones solo con su capacidad a tracción» («Ajustes del proyecto > Vuelco», sin marcar por
> defecto) hace lo mismo, para comparar, y el resultado lo avisa (formato 25).
> **Cambiada por R02-16 (2026-12-23)**: el bulón que acaba dentro de los bloques del vuelco (RF-14) sigue sin actuar o,
> con la casilla, como par (decisión de la propietaria del 2026-12-20). El programa de referencia lo trata como anclado en
> la roca, con la casilla y sin ella. Con la casilla el FS puede subir a saltos y superar el del bulón anclado.
> El resultado avisa, por junta, del bulón que actúa como par y del bulón suelto que acaba antes de la roca y no actúa.
> **Cambiada por R02-17 (2026-12-24)**: la longitud adherida de un inyectado puede darse en % de la de cada bulón
> (`bonded_percent`, mayor que 0 y hasta 100; formato 28), y todo el programa la resuelve con cada longitud. «Elegir en la
> vista…», en el diálogo de mallas (RF-7), fija la cara y los desfases con un clic: allí queda un bulón de la primera
> fila.
> **Cambiada por R03-04 (aprobada por la propietaria el 2026-12-26)**: con la optimización marcada, la separación
> tecleada no es la del cálculo, y solo la ventana decía cuál era. Ahora `support_get` da la separación aplicada en el
> cálculo y el resultado de la búsqueda (RF-25, RF-26, decisión 13). El informe es de la 016 (RF-24 a RF-27) y los lotes y la guía del
> MCP, de la 017. Ni la búsqueda ni el fichero cambian.
> **Cambiada por R03-35 (aprobada por la propietaria el 2026-12-27)**: cambiar la separación tecleada de una malla con la
> optimización marcada deja los resultados sin actualizar cuando el cálculo la usa: con varias mallas o en probabilístico,
> donde no hay búsqueda (RF-27, decisión 14). Antes seguían como actuales con el FS de la separación anterior.

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (clarificación,
> plan, tareas, implementación), como dice la regla 10 de `AGENTS.md`. Si una
> dependencia **dura** no está hecha, no se empieza: se avisa a la propietaria
> con la lista de lo que falta. Una **blanda** no bloquea: la spec se hace sin
> ella y la conecta cuando llega (el plan dice cómo). Antes del plan, además, la
> spec se **reevalúa** contra el estado actual del código y de las specs de las
> que depende (`/sdd-clarify`): el software avanza y lo escrito hoy puede haber
> quedado atrás.

Fase 4 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-006 Equilibrio de bloque rígido | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| C-008 Sostenimiento: bulones, gunita y presión | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta que fija este repositorio la incluye |
| C-016b Editores comunes (parte b: bulones y gunita) | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (su parte b) (roadmap «Hecho») **y** la etiqueta que fija este repositorio la incluye |
| S-004 Rotura en cuña | este repositorio | **dura** | `004-rotura-en-cuna` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-005 Rotura plana | este repositorio | **dura** | `005-rotura-plana` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-006 Rotura por vuelco | este repositorio | **dura** | `006-rotura-por-vuelco` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-009 Normas de diseño y coeficientes parciales | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta que fija este repositorio la incluye |
| S-007 Agua y S-008 Cargas | este repositorio | blanda | en `spec/completed/`: el sostenimiento entra por las mismas fuerzas activas y pasivas, y la equivalencia bulón activo ↔ carga puntual se comprueba con ellas |
| S-010 Vistas y resultados | este repositorio | blanda | en `spec/completed/`: dibuja las mallas, los bulones, la gunita y los diagramas de fuerza con los datos que esta spec deja en los resultados (decisión 1) |

La necesitan (dependencia dura): ninguna todavía. La 010 dibuja lo que esta spec calcula; la 012 muestreará las
capacidades; la 016 lo lleva al informe; la 017 lo expone por MCP.

Comprobación del 2026-12-11 (paso 0 de la clarificación, del plan y de las tareas), con la `v0.1.2` de
OGR-CoreBlock fijada en `pyproject.toml` e instalada desde su etiqueta:

- C-006: **hecha** (roadmap de OGR-CoreBlock «Hecho», versión 0.1.0; la `v0.1.2` es posterior).
- C-008 y C-016b: **hechas**. El roadmap de OGR-CoreBlock las marca «Hecho» (2026-12-07 y 2026-12-08) con versión
  0.2.0, pero su código está en la etiqueta fijada (`ogr_coreblock.support`: `bolt_crossing`, `bolt_forces`,
  `force_diagram`, `shotcrete_force`; `ogr_coreblock.ui.editors`: `BoltPropertiesDialog`, `ShotcreteEditor`, en el
  árbol de la `v0.1.2`). Es la misma discrepancia de la columna «Versión» que anotaron las specs 003, 007 y 008: el
  código está en la etiqueta fijada, así que cuentan como hechas. El borrador pedía «`v0.2.0` o posterior»; se
  cambia a «la etiqueta la incluye».
- S-004, S-005 y S-006: **hechas** (`spec/completed/`, roadmap «Hecho»).
- Blandas: C-009 en la etiqueta fijada y usada desde el principio (`design_bolts`, `design_shotcrete`); S-007 y S-008
  hechas; S-010 **no** hecha (borrador): lo que es de dibujo pasa a ella (decisión 1). S-007, S-008 y S-010 no estaban
  en la tabla del borrador: se añaden; el mapa de `../../00_ROADMAP.md` tampoco las lista para S-009 (se avisa a la
  propietaria, regla 10).

Última reevaluación: 2026-12-11 (`/sdd-clarify`, decisiones abajo).

## Contexto y objetivo

Un talud inestable se sostiene con bulones (en malla o sueltos) y gunita. Las **propiedades** de los bulones (siete
tipos, capacidades, eficiencia por orientación, corte), cómo cruza cada bulón su bloque, la fuerza que da y su entrada
como fuerza activa o pasiva son comunes con el programa de túneles: están en OGR-CoreBlock 008 y su editor en
OGR-CoreBlock 016b. Esta spec define lo propio del talud: dónde se colocan los bulones (malla sobre la cara del talud o
la superior, bulones sueltos), la gunita sobre la cara del talud, cómo entra todo en las tres roturas, la
**optimización** del espaciado de la malla para alcanzar el FS de diseño y los resultados por bloque. El dibujo (las
mallas, la gunita en gris, los diagramas de fuerza con su leyenda) y la colocación con el ratón son de la spec 010
(decisión 1), como las flechas de las cargas de la 008.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 090–107;
`03_dialogos_de_entrada.md`, «Support») y su ayuda descargada (temas «Support Overview», «Add Bolt Pattern», «Edit
Bolt Pattern», «Add Spot Bolts», «Shotcrete Properties», «Bolt Implementation», «Bolt Support Force», tutoriales 4 y
9); la ayuda y el manual de teoría del programa de referencia de vuelco («Support Overview», «Adding Bolts», §6.2
«Bolts»); los manuales de verificación de cuñas, de rotura plana, de vuelco y del programa de taludes
(`../Referencias/Ejemplos/`) con sus modelos instalados; modos de deformación del bulón: Windsor (1996); resistencia
de la gunita: CSA A23.3 (forma simplificada).

## Usuarios / actores

- Geotécnico que diseña el sostenimiento de un talud o comprueba uno existente.
- Las specs 004–006 (fuerza de sostenimiento en el equilibrio), 010 (dibujo), 012 (capacidades aleatorias), 016
  (informe) y 017 (MCP).

## Historias de usuario

- H1: Como geotécnico quiero colocar una malla de bulones sobre la cara del talud con su espaciado, longitud y orientación, y ver el FS de las tres roturas con ella.
- H2: Como geotécnico quiero poner un bulón suelto en un punto concreto de la cara.
- H3: Como geotécnico quiero aplicar gunita y ver cuánto sube el FS.
- H4: Como geotécnico quiero que el programa me proponga el espaciado máximo que cumple el FS de diseño en todos los bloques.
- H5: Como geotécnico quiero ver a qué fuerza trabaja cada bulón y por qué modo falla.

## Requisitos funcionales (EARS)

El modelo del sostenimiento:

- **RF-1** (ubicuo): EL SISTEMA tendrá un único modelo de sostenimiento para las tres roturas: las propiedades de
  bulón, las mallas, los bulones sueltos y la gunita; un proyecto nuevo tiene una propiedad «Bolt property 1» con los
  valores por defecto de OGR-CoreBlock 016b, ninguna malla, ningún bulón suelto y la gunita sin aplicar (0,1 m,
  1000 kPa, 26 kN/m³).
- **RF-2** (no deseado): SI una longitud, un espaciado, un intervalo o una relación no es positivo, un desfase o una
  posición no es finito, una orientación está fuera de rango (dirección 0–360°, inmersión −90° a 90°), una malla o un
  bulón suelto nombra una propiedad que no existe, un parámetro de una propiedad es malo (OGR-CoreBlock 008) o un dato
  de la gunita es negativo, ENTONCES EL SISTEMA lo rechazará nombrando el dato, igual al leer el fichero, en la API y
  en los diálogos.
- **RF-3** (ubicuo): EL SISTEMA guardará el sostenimiento en la versión 9 del formato del proyecto; SI se abre un
  fichero anterior, ENTONCES EL SISTEMA le dará el sostenimiento de RF-1 y la casilla de RF-14 sin marcar, y dirá que
  lo convirtió.

Propiedades de bulón:

- **RF-4** (evento): CUANDO el usuario elija «Support > Bolt Properties…» / «Sostenimiento > Propiedades de bulón…»,
  EL SISTEMA abrirá el editor común de OGR-CoreBlock 016b (nombre, color, tipo y parámetros, activo o pasivo,
  eficiencia, corte, tabla del tipo definido por el usuario, diagrama de fuerza, coeficientes de la norma); una
  propiedad que usa una malla o un bulón suelto no se borra y dice quién la usa.

Mallas de bulones:

- **RF-5** (ubicuo): EL SISTEMA permitirá mallas de bulones con su propiedad, longitud (por defecto 15 m), orientación
  normal a la cara de instalación (hacia el macizo) o por dirección e inmersión (por defecto 5/25), cara de
  instalación (talud o superior), espaciado horizontal y vertical (0,5 m) y desfase horizontal y vertical (0 m).
- **RF-6** (ubicuo): EL SISTEMA colocará las cabezas de una malla en los puntos O + (i·Sh + dh)·ĉ + (j·Sv + dv)·ê,
  con O el origen del talud (el punto medio de la cresta), ĉ la cresta hacia la derecha de quien mira la cara, ê la
  dirección de la cara perpendicular a la cresta que se aleja de ella (hacia abajo en la cara del talud, hacia atrás
  en la superior), i entero cualquiera y j ≥ 0 (decisión 3); la malla cubre así cada bloque esté donde esté.
- **RF-7** (evento): CUANDO el usuario elija «Support > Bolt Patterns…» / «Sostenimiento > Mallas de bulones…», EL
  SISTEMA abrirá la lista de las mallas, cada una con sus datos de RF-5 y RF-15, para añadirlas, editarlas y borrarlas
  por separado; Aplicar o Aceptar hace un paso de deshacer.
- **RF-8** (ubicuo): EL SISTEMA aplicará en la cuña y en la plana cada bulón de una malla o suelto que entre en el
  bloque por una cara libre y salga por una junta con longitud anclada mayor que 0 (OGR-CoreBlock 008,
  `bolt_crossing`), con la fuerza de OGR-CoreBlock 008 (`bolt_forces`: modo de Windsor, eficiencia, corte) según la
  dirección de movimiento del bloque con las fuerzas activas sin los bulones activos, como fuerza activa o pasiva
  según su propiedad, por el centro de gravedad.

Bulones sueltos:

- **RF-9** (evento): CUANDO el usuario elija «Support > Spot Bolts…» / «Sostenimiento > Bulones sueltos…», EL
  SISTEMA abrirá la lista de bulones sueltos, cada uno con su cara, su posición (distancia horizontal a lo largo de la
  cresta desde el origen y distancia desde la cresta a lo largo de la cara, como los desfases de una malla),
  orientación, longitud y propiedad; un bulón suelto actúa como uno de malla en todo bloque de las tres roturas por
  cuya cara pasa (decisión 4).

Gunita:

- **RF-10** (opcional): DONDE la gunita esté aplicada (solo a la cara del talud, en la cuña y la plana), EL SISTEMA
  usará su espesor (0,1 m), resistencia a corte (1000 kPa) y peso específico (26 kN/m³); el diálogo ofrece estimar la
  resistencia desde la compresión con la forma simplificada de la CSA A23.3 (editor común de OGR-CoreBlock 016b).
- **RF-11** (ubicuo): EL SISTEMA calculará la fuerza de la gunita como la suma de las longitudes de las trazas de las
  juntas del bloque en la cara del talud por el espesor y la resistencia a corte, normal a la cara y hacia el macizo,
  por el centro de gravedad y como fuerza pasiva (OGR-CoreBlock 008, `shotcrete_force`), y sumará al peso del bloque
  el de la gunita sobre su cara (γ·t·A). En la plana las trazas son las de la junta de deslizamiento: los planos
  laterales no son juntas (decisión 6).
- **RF-12** (estado): MIENTRAS haya gunita, EL SISTEMA dirá en el resultado del vuelco y en su diálogo «Shotcrete is
  not applied to the toppling» / «La gunita no se aplica al vuelco».

Vuelco:

- **RF-13** (ubicuo): EL SISTEMA aplicará al vuelco cada fila de una malla (los bulones de un mismo j) y cada bulón
  suelto como una fuerza externa por metro en su cabeza, sobre lo alto del bloque bajo su punto (como una carga
  puntual de la 008), con su dirección proyectada en la sección; su valor es la capacidad de tracción de su diagrama
  donde cruza la base de los bloques por el número de bulones de la fila a lo largo de la longitud del talud, dividido
  por esa longitud (por metro con la longitud automática: la capacidad dividida por el espaciado horizontal; un bulón
  suelto, su capacidad); solo actúa si su extremo queda en la roca bajo la base de los bloques; sin eficiencia ni corte
  (decisión 5).
- **RF-14** (opcional): DONDE esté marcada «Internal bolts act as a force couple» / «Los bulones internos actúan como
  par» («Ajustes del proyecto > Vuelco»), EL SISTEMA aplicará también los bulones cuyo extremo queda dentro de otro
  bloque de vuelco: la misma fuerza en su cabeza y la contraria en su extremo (el manual de teoría del programa de
  referencia de vuelco, §6.2: «a force equivalent to the tensile capacity is applied at the two bolt ends»).

Optimización:

- **RF-15** (opcional): DONDE una malla tenga marcada «Use intelligent support optimization» / «Optimizar el
  espaciado», EL SISTEMA buscará, con patrón cuadrado o rectangular, intervalo del espaciado horizontal Δ (por
  defecto 0,5 m) y relación horizontal/vertical r (por defecto 1; el cuadrado es r = 1), el mayor espaciado
  Sh = k·Δ, Sv = Sh / r con el que todos los bloques de las roturas activas (cada combinación de juntas, cada junta
  de vuelco) alcanzan el FS de diseño: de k = 1 hacia arriba mientras se cumpla (decisión 7).
- **RF-16** (estado): MIENTRAS haya una malla optimizada, EL SISTEMA mostrará en la barra de estado su espaciado
  («Bolt pattern spacing: Sh × Sv» / «Espaciado de la malla: Sh × Sv») y lo recalculará con cada cambio del modelo, en
  segundo plano con progreso y Cancelar.
- **RF-17** (no deseado): SI ni el espaciado mínimo Δ alcanza el FS de diseño, ENTONCES EL SISTEMA lo dirá con el FS
  mínimo alcanzado y aplicará el espaciado mínimo; SI el FS de diseño se alcanza sin bulones, ENTONCES aplicará el
  mayor espaciado que busca y lo dirá.
- **RF-18** (no deseado): SI hay más de una malla, ENTONCES EL SISTEMA dejará gris la optimización diciendo por qué
  («Only one bolt pattern can be optimized» / «Solo se puede optimizar una malla»); el análisis probabilístico (spec
  012) añadirá su motivo.

Resultados, normas, historial y API:

- **RF-19** (ubicuo): EL SISTEMA dará con cada rotura el sostenimiento con que se calculó y, por bloque, cada bulón
  que actúa (de qué malla o bulón suelto, su cabeza, su punto de salida, sus longitudes dentro y anclada, su capacidad,
  su eficiencia, su modo de deformación, su modo de fallo, su fuerza y si es activa o pasiva), las sumas activa y
  pasiva y la gunita (trazas, fuerza y peso); en el vuelco, por bloque, cada fuerza de bulón con su punto en la
  sección. Lo que la 010 necesita para dibujar está ahí.
- **RF-20** (ubicuo): EL SISTEMA señalará como favorable de un bloque (B11) el sostenimiento pasivo y la gunita, y los
  bulones activos cuando su fuerza empuje en contra del movimiento.
- **RF-21** (estado): MIENTRAS haya una norma de diseño, EL SISTEMA aplicará a cada propiedad de bulón sus
  coeficientes (OGR-CoreBlock 009, `design_bolts`) y a la resistencia de la gunita el suyo (`design_shotcrete`).
- **RF-22** (ubicuo): EL SISTEMA guardará cada cambio como un paso de deshacer con nombre («Bolt properties», «Bolt
  patterns», «Spot bolts», «Shotcrete»; la casilla de RF-14, «Project settings»).
- **RF-23** (evento): CUANDO el usuario elija «Support > Shotcrete…» / «Sostenimiento > Gunita…», EL SISTEMA abrirá
  su diálogo; todos los diálogos de esta spec tienen Aplicar, Aceptar y Cancelar, grises con el motivo mientras un dato
  es malo, y están en el menú «Support» / «Sostenimiento» y en el buscador de órdenes.
- **RF-24** (ubicuo): EL SISTEMA dará en la API el sostenimiento del proyecto y lo cambiará con una operación por
  diálogo; la ventana usa la API y da el mismo resultado.
- **RF-25** (ubicuo; R03-04): EL SISTEMA dará en la API, junto al sostenimiento, la separación horizontal y vertical con
  la que se calcularon los resultados del modelo actual, malla por malla (`applied_spacings`), y de una malla con la
  optimización marcada, si se encontró una separación que cumple, el FS de diseño, el menor FS de cada rotura y, si no
  se encontró, el bloque que lo impide (`optimization`).
- **RF-26** (no deseado; R03-04): SI ningún resultado es del modelo actual, ENTONCES EL SISTEMA no dará una separación
  aplicada ni hallada: dirá que falta calcular.
- **RF-27** (evento; R03-35): CUANDO cambie la separación tecleada de una malla y el cálculo la use tal como está escrita
  (sin la optimización marcada, con varias mallas o en un análisis probabilístico), EL SISTEMA dará los resultados por no
  actualizados, también los guardados en un fichero; MIENTRAS la búsqueda se haga (una malla con la optimización marcada,
  determinista), esa separación no cuenta.

## Requisitos no funcionales

Validación numérica (regla 1). Tolerancias: las cifras que imprime la fuente; las salidas del cálculo por lotes del
programa de referencia, con 15 cifras, a 1e-9 relativo.

| Caso | Fuente | Qué se compara |
|---|---|---|
| Tutorial 4, malla 2 × 2 m de 20 m, fuerza simple de 100 kN activa, 225/15 | Programa de referencia (ayuda del tutorial 4 y su captura de resultados) | FS mínimo 2,079 / 1,015 / 2,093; las tres cuñas 2,22, 2,079 y 2,432 con sus fuerzas motora y resistente (±0,005 kN) |
| Tutorial 4, malla 1,5 × 1,5 m | Programa de referencia | FS mínimo 3,781 / 1,32 / 2,899 |
| Tutorial 4, gunita de 0,2 m | Programa de referencia | FS mínimo 2,15 (cuña) y 0,837 (plana) |
| Tutorial 4, bulón suelto = presión = carga puntual | Programa de referencia | Un bulón suelto de fuerza simple activa de 7097,7 kN, 225/15, en la cuña de 236,59 m²: FS 2,146 (spec 008) |
| Tutorial 4 con sismo, bloque plano | Resultados por lotes del tutorial 7 (recibido de la spec 005) | N 67 760,1288260842 kN, D 82 703,4922023229 kN, R 47 446,1529940852 kN, presión necesaria 43,5073216597673 kPa (1e-9) |
| Optimización | Regla de la ayuda (decisión 7) sobre los FS ya validados | Con el tutorial 4, el espaciado hallado es el último que cumple contando a mano espaciado a espaciado; el mínimo y el máximo con su aviso |
| Bulones en cuña | Manual de verificación de cuñas, §2, problema 1 (tabla 2.1.5) | Los 18 FS con un bulón suelto horizontal de 17 m (±0,0001) |
| Bulones en plana | Manual de verificación de rotura plana, §2, problema 2 | FS 0,4903 sin sostenimiento y los 36 FS de su tabla (±0,0001) |
| Plano reforzado | Kliche (1999); problema plano n.º 7 | Un bulón de 111 t/m activo a 30° lleva el FS de 1,22233 a 1,50059 (±5e-6) |
| Vuelco con bulones | Manual de verificación del programa de taludes, vuelco n.º 7A | Cinco bulones de 6000 kN horizontales de 40 m: FS 1,04 de su tabla (±0,005; su figura, 1,039) |
| Soluciones cerradas | Equilibrio de un bloque | Un bulón activo simple equivale a una carga puntual; la gunita sin juntas en la cara no da fuerza; la eficiencia nula de un bulón paralelo a la junta |

- Los modelos instalados de la referencia (`../Referencias/Ejemplos/`) dan la geometría, los bulones y los resultados
  exactos de cada caso; los tests los copian en números (regla 9).
- Los casos de flexión (n.º 5 del borrador) son de la spec 018.
- Rendimiento: una malla de 0,5 m sobre la cara del proyecto por defecto (unos 1500 bulones) recalcula las tres
  roturas en < 400 ms; la optimización corre en segundo plano con progreso y Cancelar.

## UX

Reglas: B2, B4 (el color de cada propiedad de bulón se repite en las listas y lo usará la 010), B6 (RF-12, RF-18), B9,
B10, B11.

Lista por pieza (Block):
- [x] La acción está en un menú y en el buscador de órdenes.
- [x] Lo deshabilitado dice por qué.
- [x] Los colores de bloques, familias y estados coinciden con el resto de vistas y se distinguen también sin color (el color de cada propiedad de bulón, en las listas; el dibujo es de la 010).
- [x] Cada número lleva su unidad o criterio.
- [x] Cambiar un dato recalcula y redibuja (o muestra progreso y Cancelar).
- [x] Las entradas numéricas seleccionan al entrar y validan en línea.
- [x] Escape cierra solo el editor activo; todo se deshace.
- [x] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [x] Ningún nombre del programa de referencia (regla 9).

Lista de OGR-GUI que aplica: Diálogo, Acción y entrada de menú, Barra de estado, Proceso largo (optimización), Texto.

## Casos límite

- Bulón más corto que el bloque: no sale por una junta; no aporta (su motivo en el resultado).
- Malla con espaciado mayor que el bloque: ningún bulón cae sobre él; el bloque no lleva bulones.
- Bulón paralelo a la junta por la que desliza: modo E, eficiencia nula (OGR-CoreBlock 008).
- Gunita en un bloque sin trazas de junta en la cara del talud: fuerza nula; su peso sí cuenta.
- Optimización con el FS de diseño ya alcanzado sin bulones: el mayor espaciado buscado y aviso (RF-17).
- Bulón suelto fuera de todo bloque: no actúa en ninguno; en el vuelco, fuera de la cara, se ignora.
- Bloques que cambian al editar la geometría: los bulones se recolocan con la malla o su posición (no siguen a un
  bloque).
- Un bulón de vuelco que acaba dentro de su propio bloque: no hace nada, con o sin par.
- Fichero del formato 8 o anterior: abre sin sostenimiento (RF-3).

## Fuera de alcance

- Propiedades y fuerza de cada tipo de bulón (OGR-CoreBlock 008).
- Mallas de cable, redes y pantallas.
- Optimización con varias mallas o en probabilístico.
- El dibujo de mallas, bulones, gunita y diagramas de fuerza, su leyenda y su transparencia, «Select location» y la
  colocación de bulones sueltos con el ratón, recorrer las mallas con una tecla y lo gris de la vista 2D: spec 010
  (decisión 1).
- Las capacidades aleatorias (spec 012) y el vuelco por flexión (spec 018).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde (salvo el test de tiempos de la 006, que ya fallaba antes: anomalía apuntada en el plan).
- [x] Todos los casos de la tabla de validación dentro de su tolerancia, cada uno con su test.
- [x] Demostración manual (capturas) de los cuatro diálogos, la casilla del par y la barra de estado con la malla
  optimizada, en los dos idiomas y los dos temas: OK de la propietaria (2026-12-11).
- [x] Lista UX marcada.

## Decisiones de la reevaluación (2026-12-11)

Clarificación contra el código de las specs 001–008, la `v0.1.2` de OGR-CoreBlock y la bibliografía. Ninguna duda
quedó sin fuente: las cuatro del borrador se cierran con la documentación y con los resultados de la referencia, con la
evidencia, que esta spec fija. Prototipos en el borrador de la sesión (no versionados).

1. **Lo que es de dibujo, a la spec 010 (antes RF-2, RF-3 en parte, RF-5 en parte, RF-6, RF-9 en parte y RF-15).** La
   vista 3D y la 2D son de la 010, que no está hecha; como las flechas de la 008, aquí quedan los datos (RF-19) y los
   diálogos: la posición de un bulón suelto y los desfases de una malla se escriben (en la referencia también; «Select
   location» solo los rellena). Un bulón suelto se da por su cara y su posición en ella, no por un clic sobre un
   bloque.
2. **El origen de la malla (RF-6; nueva).** La ayuda no dice desde dónde se cuentan los espaciados. Con el tutorial 4
   (fuerza simple, así el FS solo depende del número de bulones que actúan), su captura de resultados da 25, 69 y 75
   bulones en las tres cuñas (FS 2,22, 2,079 y 2,432 con sus fuerzas motora y resistente a 2 decimales) y 215 en el
   bloque plano (1,015); con 1,5 m, 47 en la cuña crítica (3,781) y 373 en el plano (1,32). Los seis números salen a la
   vez con las cabezas en O + i·Sh·ĉ + j·Sv·ê (j ≥ 0 desde la cresta, el espaciado vertical medido **a lo largo de la
   cara**, no en vertical), sin recortar la malla a la longitud del talud. Otros orígenes (el pie, un extremo de la
   cresta) y el espaciado vertical medido en vertical fallan en dos o más.
3. **Dónde está cada cuña a lo largo de la cresta (anomalía, regla 6; cambia el plan de la 004).** La 004 centraba en
   el origen la extensión de la cuña a lo largo de la cresta («no number depends on it»); ahora la malla depende de
   ello. Los seis números de la decisión 2 salen solo si se centra en el origen la **traza de la cuña en la cresta**
   (el segmento entre las trazas de sus dos juntas); centrando la extensión, la cuña 3–4 lleva 70 bulones (69 en la
   referencia) y la 1–3 con 1,5 m, 46 (47). Se cambia el centrado (sin la traza en la cresta, la extensión); ningún
   número de la 004 cambia. El bloque plano ya está centrado en el origen (spec 005).
4. **Los bulones sueltos son del modelo, no de una rotura (RF-9).** La referencia los guarda en el proyecto con sus
   puntos y los aplica a cada vista; este programa tiene un único modelo de talud. Su posición se da como los desfases
   de una malla: el bulón suelto es una malla de un bulón.
5. **Bulones en el vuelco (RF-13; recibido de la 006).** El manual de teoría de vuelco, §6.2: «a force equivalent to
   the tensile capacity is applied at the two bolt ends. The bolt should pass through the base of a block and be
   anchored into the bedrock», y «bolt unit capacity = input capacity / spacing»; la ayuda del programa de taludes:
   «For the Toppling Analysis, bolts are modeled as an equivalent End-Anchored bolt and ONLY the tensile capacity of
   the bolt is taken into consideration»; un bulón anclado en la roca equivale a una carga puntual en su cabeza (el
   otro extremo está en la roca, no en un bloque). En 3D cada fila de la malla es una fila de bulones: con el tutorial
   4, la fuerza por metro **número de bulones de la fila en la longitud del talud × capacidad / longitud** da 2,0931
   (2,093) y 2,8988 (2,899); capacidad / espaciado da 2,9229 con 1,5 m (33 bulones de 1,5 m en 50 m no son
   50/1,5). El problema 7A (cinco bulones de 6000 kN en 100 m, 60 kN/m) da el FS de su equivalente con cargas. El texto
   «en sus dos extremos» del recibido de la 006 vale para el par de RF-14; un bulón anclado debajo solo empuja en la
   cabeza.
6. **La gunita (RF-11; antes duda 3).** En la plana cuenta solo la traza de la junta de deslizamiento en la cara:
   0,8371 en el tutorial 4 (0,837); los planos laterales no son juntas (la ayuda: «the trace lengths of Joint 1 and
   Joint 2 on the slope face»). En la cuña, 2,1501 (2,15). Su peso se suma al del bloque («The weight of shotcrete is
   added to the block weight»), también para el sismo. La estimación de la resistencia (antes duda 4) es la del editor
   común de OGR-CoreBlock 016b, que ya cita la CSA A23.3.
7. **La búsqueda de la optimización (RF-15; antes dudas 1 y 2).** La ayuda: «The value of the interval represents the
   change in horizontal spacing in each iteration», «If a pattern that satisfies the specified Factor of Safety …
   for all analyzed blocks cannot be found …, [the program] will notify the user and apply the minimum defined
   vertical and horizontal pattern»: se empieza por el intervalo y se sube de Δ en Δ mientras todos los bloques cumplan; el
   resultado es el último que cumple (si el FS no es monótono con el espaciado, el primer hueco manda). «Todos los
   bloques analizados» son todos los de las roturas activas, como el FS mínimo de cada una; el tutorial 9 lo
   comprueba con sus 9233 cuñas. El mayor espaciado buscado es la mayor dimensión de la cara (su longitud o su altura
   a lo largo de la cara).
8. **La dirección de movimiento para la fuerza de los bulones (RF-8).** La de OGR-CoreBlock 006 con las fuerzas
   activas sin los bulones activos (agua, cargas, peso de la gunita), como pide `bolt_forces`; así salen los 32 FS del
   manual de rotura plana y los 18 del de cuñas.
9. **Validación cambiada.** El borrador daba el tutorial 4 solo con su FS mínimo; la captura de sus resultados da cada
   cuña con sus fuerzas. Entran el manual de rotura plana (32 FS) y Kliche con el bulón; el «Recibido de la spec 005»
   decía «con sostenimiento» para un caso que es el del sismo (el modelo final del tutorial 4 no lleva bulones):
   **anomalía de redacción**, se valida aquí lo que pedía (N, D, R y presión necesaria a 15 cifras). La flexión n.º 5
   pasa a la 018.
10. **Fichero, versión 9 (RF-3).** Una sección `support` nueva y `settings.toppling.bolt_force_couple`; un fichero
    anterior abre sin sostenimiento y sin la casilla.

11. **El tutorial 9 no valida la optimización (anomalía, regla 6; fuera de la tabla).** Sus 284 orientaciones en 8
    familias dan aquí 9230 cuñas (9233 en la referencia), 13 bloques planos (12) y, **sin sostenimiento**, FS mínimos
    0,3415 / 0,3265 / 0,7837 frente a 0,342 / 0,342 / 0,814 de su captura: la cuña coincide, la plana y el vuelco no.
    Es una diferencia de las specs 003, 005 y 006 con muchas familias (cómo se aplican los límites laterales o qué
    juntas entran), no de esta. Además, sus cuñas mínimas de 0,02 m³ junto a la cresta deslizan hacia arriba y ninguna
    malla las sube de 0,49. Se avisa a la propietaria; la optimización se valida por su regla (la ayuda) sobre FS que
    sí están validados (tutorial 4), y el tutorial 9 vuelve a la tabla cuando se resuelva la anomalía.
12. **Los bulones de cada bloque en el resultado (RF-19).** Los resultados se guardan con el proyecto: con más de 5000
    bulones en todos los bloques de una rotura, cada bulón se da solo para el bloque crítico (los demás, sus sumas y su
    número). La 010 recalcula los de otro bloque si los dibuja.
13. **La separación aplicada sale del resultado, no del modelo (RF-25; R03-04).** Cada rotura guarda el sostenimiento
    con que se calculó (RF-19): de ahí se lee. El modelo guarda la separación tecleada, que con la optimización
    marcada no interviene en el cálculo. Caso medido: tecleada 2 × 2 m y hallada 0,5 × 0,333 m, con FS plana 1,816;
    con 2 × 2 m el FS es 0,854. Donde la casilla está marcada y no hay búsqueda (varias mallas, RF-18, o
    probabilístico, spec 012), la aplicada es la tecleada, y así sale también del resultado.
14. **La separación tecleada entra en la huella cuando el cálculo la usa (RF-27; R03-35).** La huella la dejaba fuera
    siempre que la optimización estuviera marcada. Con varias mallas la lleva la sección `support`; en probabilístico,
    los datos del probabilístico (`typed_spacing`), porque la sección no sabe qué análisis se hace. Las demás huellas no
    cambian: los resultados guardados de otros modelos siguen actuales, y los de estos dos casos se recalculan al
    abrirlos. Caso medido, de 0,5 × 0,5 a 5 × 5 m (cuña, plana y vuelco): con dos mallas seguían 4,739, 2,145 y 25
    donde son 1,128, 0,824 y 0,802; en probabilístico con 20 muestras, 2,930, 1,484 y 4,488 donde son 1,107, 0,816 y
    0,772. El fichero no cambia.

## Recibido de la spec 005 (2026-12-08)

Al reevaluar la 005 (su decisión 6) los casos de rotura plana con sostenimiento pasaron aquí: Kliche (1999) con el
refuerzo, y el bloque plano de la junta 4 del tutorial 4 con sus fuerzas y su presión necesaria (decisión 9). Quedan
integrados en la tabla de validación.

## Recibido de la spec 006 (2026-12-09)

La casilla «Los bulones internos actúan como par» (RF-14, en «Ajustes del proyecto > Vuelco») y los bulones del vuelco
por la entrada de fuerzas externas por bloque (RF-13, decisión 5; problema 7A). Quedan integrados.
