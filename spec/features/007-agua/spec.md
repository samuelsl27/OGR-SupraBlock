# Spec 007 — Agua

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

Fase 4 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-005 Resistencia de juntas | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| C-006 Equilibrio de bloque rígido | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| C-007 Presiones de agua sobre una junta | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.2.0` o posterior |
| S-004 Rotura en cuña | este repositorio | **dura** | `004-rotura-en-cuna` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-005 Rotura plana | este repositorio | **dura** | `005-rotura-plana` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-006 Rotura por vuelco | este repositorio | **dura** | `006-rotura-por-vuelco` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): ninguna todavía.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

El agua es lo que más baja el FS de un talud rocoso. Hay dos efectos distintos: el agua
**encharcada** delante del talud (o sobre la cara superior), que empuja sobre las caras libres del
bloque y suele estabilizar, y el agua **en las juntas** y en la grieta de tracción, que reduce la
tensión normal efectiva y empuja el bloque. Esta spec fija cómo se define el agua en el talud (un
único modelo para las tres roturas), qué métodos hay para la presión en las juntas, la superficie
freática y su edición, a qué juntas se aplica, y los contornos de presión. La presión sobre un plano
(distribución, resultante y su punto) es de OGR-CoreBlock 007; la reducción de la resistencia, de
OGR-CoreBlock 005 y 006. El planteamiento es el clásico de Hoek y Bray (1981) y Wyllie y Mah (2004).

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 043–046,
056, 180–182; `03_dialogos_de_entrada.md`, «Slope Properties») y su ayuda descargada (temas «Water
Pressure Overview», «Ponded Water Pressure», «Joint Water Pressure», «Phreatic Surface», «Slope Water
Parameters», «Joint Water Parameters», «Show Water Contours», «Contour Options»).

Depende de: specs 001–006; OGR-CoreBlock 007; `ogr_ui` (opciones de contornos y leyenda de color).

## Usuarios / actores

- Geotécnico que estudia el talud en seco, con nivel freático o con un embalse al pie.
- Las specs 004–006, que reciben las fuerzas de agua de cada bloque; la 012, que muestrea cotas y Hu.

## Historias de usuario

- H1: Como geotécnico quiero dar una cota de agua subterránea y que las tres roturas la tengan en cuenta a la vez.
- H2: Como geotécnico quiero dibujar una superficie freática en la sección y editar sus puntos.
- H3: Como geotécnico quiero dar la presión media medida en cada junta y en la grieta.
- H4: Como geotécnico quiero un embalse delante del talud y saber si me ayuda o me perjudica.
- H5: Como geotécnico quiero ver la presión del agua en color sobre las juntas.

## Requisitos funcionales (EARS)

Agua encharcada:

- **RF-1** (opcional): DONDE «Apply ponded water» / «Aplicar agua encharcada» esté marcado, EL SISTEMA aplicará presión hidrostática sobre las caras libres de los bloques (cara del talud y cara superior) por debajo de la cota dada (medida desde el origen, por defecto 0 m), con su peso específico (por defecto 9,81 kN/m³; 62,4 lb/ft³ en imperiales).
- **RF-2** (ubicuo): EL SISTEMA tratará la cara del talud y la superior como impermeables: el agua encharcada no cambia la presión en las juntas.
- **RF-3** (ubicuo): EL SISTEMA permitirá un peso específico del agua encharcada distinto de 9,81 para simular relleno o estériles, y lo dirá en el informe.

Agua en las juntas:

- **RF-4** (ubicuo): EL SISTEMA tendrá cuatro métodos de agua subterránea: «Dry» / «Seco» (por defecto), «Elevation» / «Cota», «Water surface» / «Superficie freática» y «Custom pressure» / «Presión por junta».
- **RF-5** (opcional): DONDE el método sea «Cota», EL SISTEMA aplicará presión hidrostática en las juntas y la grieta por debajo de la cota dada (desde el origen), con peso específico del agua (9,81) y factor Hu (por defecto 1).
- **RF-6** (opcional): DONDE el método sea «Superficie freática», EL SISTEMA calculará la presión de cada punto de las juntas y la grieta con la altura de la superficie freática sobre él, multiplicada por Hu.
- **RF-7** (opcional): DONDE el método sea «Presión por junta», EL SISTEMA aplicará en cada junta la presión media de su propiedad de junta y en la grieta la suya, sin Hu ni peso específico.
- **RF-8** (ubicuo): EL SISTEMA multiplicará la presión nominal por Hu, entre 0 (seco) y 1 (hidrostático), para representar la pérdida de carga por filtración.
- **RF-9** (ubicuo): EL SISTEMA aplicará el agua a una junta solo si su propiedad tiene «Aplicar agua subterránea» marcado (spec 003) y a la grieta solo si su casilla de agua lo está.
- **RF-10** (ubicuo): EL SISTEMA aplicará en el vuelco la presión en las juntas entre bloques y en las bases con la misma superficie, y no añadirá agua encharcada si la superficie queda por encima del talud (se toma el nivel máximo dentro de los bloques) y lo dirá.

Superficie freática:

- **RF-11** (estado): MIENTRAS el método sea «Superficie freática» y no haya superficie, EL SISTEMA dirá en las tres vistas «Falta la superficie freática» y calculará en seco.
- **RF-12** (evento): CUANDO el usuario elija «Add phreatic surface» / «Añadir superficie freática», EL SISTEMA abrirá la sección 2D de la ventana del análisis activo y le dejará dibujar una polilínea con clics, terminando con Intro o el menú contextual.
- **RF-13** (ubicuo): EL SISTEMA tendrá una sola superficie freática para las tres roturas, como polilínea en la sección vertical en la dirección de buzamiento del talud, extruida a lo largo del talud.
- **RF-14** (ubicuo): EL SISTEMA prolongará en horizontal la superficie más allá de su primer y último punto y lo dibujará con trazo discontinuo.
- **RF-15** (evento): CUANDO el usuario elija «Edit phreatic surface» / «Editar superficie freática», EL SISTEMA abrirá una tabla de coordenadas (x, z) editable, con pegar e importar desde un fichero de texto o CSV.
- **RF-16** (evento): CUANDO el usuario elija «Delete phreatic surface» / «Borrar superficie freática», EL SISTEMA la borrará con deshacer, sin confirmación.
- **RF-17** (estado): MIENTRAS la vista activa sea «Todos los análisis», EL SISTEMA dejará añadir y editar la superficie freática abriendo la ventana de un análisis, en vez de dejar la orden gris sin explicar (B6).

Contornos:

- **RF-18** (evento): CUANDO el usuario active «Show water contours» / «Mostrar contornos de agua», EL SISTEMA pintará la presión del agua sobre las juntas y la grieta del bloque visto y la del agua encharcada sobre las caras, con su leyenda «Presión de agua» en la unidad del proyecto.
- **RF-19** (ubicuo): EL SISTEMA tendrá «Contour options» / «Opciones de contornos» con rango automático o dado, tamaño o número de intervalos (por defecto 8), tabla de colores (por defecto la de OGR-GUI) y vista previa, con la pieza de contornos de `ogr_ui`.
- **RF-20** (estado): MIENTRAS no haya agua en el modelo, EL SISTEMA dejará gris la orden de contornos diciendo «El modelo está en seco».
- **RF-21** (estado): MIENTRAS el análisis sea probabilístico, EL SISTEMA permitirá distribución en la cota del agua encharcada, la cota freática y Hu (spec 012).

## Requisitos no funcionales

Validación numérica (tolerancias propuestas: ±0,001 en FS frente al programa de referencia con los
mismos datos; ±0,005 frente a solución publicada):

| Caso | Fuente | Qué se compara |
|---|---|---|
| Tutorial 3, por cota | Programa de referencia | Cuña bloque 1: 1,096 en seco → 0,237; plana 0,335; vuelco 0,358 |
| Tutorial 3, con superficie freática igual a la cota | Programa de referencia | Los mismos FS que por cota |
| Tutorial 3, con agua encharcada | Programa de referencia | Cuña 0,401, plana 0,434, vuelco 0,217; los ficheros del cálculo por lotes del tutorial 7 dan cada fuerza |
| Contornos del tutorial 3 | Programa de referencia | Rango 0–147,15 kPa (15 m de agua) en 8 intervalos (captura 181) |
| Presión media por junta | Priest (1993), ejemplos de cuña | FS 1,497 y 0,849 (problemas de cuña n.º 6 y 7 del manual de verificación, `../Referencias/Ejemplos/`) |
| Plano con agua en el plano y en la grieta | Hoek (2000); Priest (1993); Kliche (1999) | Casos de la spec 005 |
| Agua encharcada | Hoek y Bray (1981) | Los casos de verificación del modelo de agua encharcada de los manuales de los programas de referencia de cuña y de rotura plana (FS 0,4903 sin sostenimiento en el caso común) |
| Vuelco con juntas llenas | Goodman y Bray (1976) modificado | FS 0,972 (problema de vuelco n.º 11) |

- Rendimiento: con superficie freática de 50 puntos, el recálculo cumple los 400 ms de B2; los contornos se pintan en < 200 ms.

## UX

Reglas: B2, B4 (el agua siempre del mismo color en 3D, 2D y leyenda), B6 (RF-11, RF-17, RF-20), B9
(borrar la superficie se deshace), B10, B11 (el agua encharcada que estabiliza se señala como fuerza
favorable).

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

Lista de OGR-GUI que aplica: Diálogo, Acción y entrada de menú, Barra de estado, leyenda, gráfico
(leyenda con números y unidad), Texto.

## Casos límite

- Cota de agua por debajo del pie o por encima de la cresta: presión nula o junta entera sumergida; las dos válidas.
- Superficie freática que corta la cara del talud: la presión es la de la superficie dentro del macizo; no hay agua encharcada salvo que se marque.
- Superficie con puntos de x no creciente: se rechaza el punto con el motivo.
- Hu fuera de 0–1: se rechaza en el campo.
- Presión por junta negativa: se rechaza.
- Subpresión mayor que el peso: el bloque se separa (FS 0, specs 004 y 005).

## Fuera de alcance

- Flujo, redes de filtración o presiones por elementos finitos (OGR FEM2D).
- Mallas de presión de agua 3D (las tiene el programa de túneles; no el de taludes).
- Drenes y su efecto.

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Todos los casos de la tabla de validación dentro de su tolerancia.
- [ ] Demostración manual de los cuatro métodos, de la superficie freática y de los contornos en los dos idiomas y los dos temas.
- [ ] Lista UX marcada.

## Recibido de la spec 003 (2026-12-08)

Al reevaluar la 003 (su decisión 4) pasó aquí: la casilla «Apply groundwater» / «Aplicar agua
subterránea» de cada propiedad de junta (marcada por defecto) y, con presión definida por junta, su
presión. Va como una página de la propiedad en el editor común de OGR-CoreBlock 016a (`add_page`) y en
la sección `joints` de la 003 (nueva versión del formato). RF-9 de esta spec la usa.

## Recibido de la spec 005 (2026-12-08)

Al reevaluar la 005 (su decisión 6) los casos de rotura plana con agua pasaron aquí; la geometría en seco
de cada uno ya está validada allí. Todos del manual de verificación de rotura plana del programa de
referencia (`../Referencias/Ejemplos/`), salvo el tutorial:

- Sau Mau Ping (Hoek 2007, cap. 7; problema 1): agua en el plano a media altura sin grieta, FS 0,818425,
  y con la grieta en la profundidad crítica y agua al 90 %, FS 1,06547; los dos con k = 0,08 (necesitan
  el sismo de la spec 008). [NECESITA ACLARACIÓN: el cálculo a mano del manual con grieta usa c = 0,01
  MPa y una profundidad de agua de 16,6082 m que no es el 90 % de 14,0092 m; con c = 0,1 MPa la fórmula de
  Hoek da 1,1024 y con 0,01 MPa, 0,6622: hay que rehacerlo antes de fijar el valor.]
- Sharma, Raghuvanshi y Anbalagan (1995; problema 2): grieta con 14 m de agua, los 18 FS de la tabla del
  programa de referencia (1,57049 … 1,57849; el manual dice que los pesos del artículo están mal).
- Froldi (1996; problema 3): FS frente a z/H con la grieta llena, de c = 0 a 1 t/m² (tabla a 6 cifras).
- Lakhwar (Sharma et al. 1993; problema 4): grieta llena al 50 % y al 100 %, sin sismo (4,64392 …).
- Priest (1993; problema 6): grieta al 25 %, FS 1,049.
- Kliche (1999; problema 7): grieta al 51 %, FS 1,222 sin refuerzo.
- Tutorial 3 del programa de referencia (resultados por lotes del tutorial 7): el bloque plano de la junta 4
  con agua, FS 0,433547813691274, N 44 224,81 kN, D 71 425,90 kN, R 30 966,54 kN, presión necesaria
  49,9266 kPa y la dirección de deslizamiento 53,1846/44,9939.

## Recibido de la spec 006 (2026-12-09)

Al reevaluar la 006 (su decisión 8) los casos de vuelco con agua pasaron aquí; la sección y el equilibrio
en seco ya están validados allí. El agua entra por su entrada de fuerzas externas por bloque (fuerza en la
sección y punto, kN/m; `TopplingOptions.active`), sobre las juntas entre bloques y sobre la base:

- Problema de vuelco n.º 11 del manual de verificación de taludes del programa de referencia (el ejemplo 1
  de Goodman y Bray con las juntas llenas de agua): FS 0,972.
- Tutorial 3 del programa de referencia (resultados por lotes del tutorial 7): junta 2, FS
  0,217382935676414, volúmenes que deslizan 477,707727416536, que vuelcan 6946,99398105733 y estables
  1071,45832173934 m³ (en seco, 0,722227901726882, validado en la 006).
- El manual de teoría de la referencia: con superficie freática, un bloque sumergido lleva la presión en
  toda la longitud de sus juntas (como el 100 % de llenado) y no se le suma agua encharcada.

## Dudas abiertas

- [NECESITA ACLARACIÓN: con superficie freática en una cuña 3D, ¿la superficie se extruye en la dirección del rumbo del talud (cilíndrica) o es un plano? La referencia la define en 2D para las tres roturas.]
- [NECESITA ACLARACIÓN: ¿el agua de la grieta de tracción con el método «Cota» sigue la ley hidrostática completa o la triangular de Hoek y Bray con la salida en el pie? Afecta a la presión en la junta con grieta.]
- [NECESITA ACLARACIÓN: ¿se añade el agua encharcada a la cara superior cuando la cota supera la cresta, o solo a la cara del talud?]
- [NECESITA ACLARACIÓN: con «Presión por junta», ¿la presión se da en la propiedad de junta (como la referencia) o en cada orientación?]
