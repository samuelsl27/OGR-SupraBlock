# Spec 005 — Rotura plana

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
| C-005 Resistencia de juntas | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| C-006 Equilibrio de bloque rígido | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| S-002 Geometría del talud | este repositorio | **dura** | `002-geometria-del-talud` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-003 Familias de juntas | este repositorio | **dura** | `003-familias-de-juntas` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-007 Presiones de agua sobre una junta | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.2.0` o posterior |
| C-012 Unidades | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |

La necesitan (dependencia dura): S-007, S-008, S-009, S-010, S-011, S-012, S-015, S-017.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

La rotura plana es el deslizamiento de un bloque sobre una única junta que aflora en la cara del
talud con un rumbo casi paralelo a ella, con superficies laterales de despegue sin resistencia y con
grieta de tracción opcional, de cualquier inclinación (no solo vertical). El planteamiento clásico es
el de Hoek y Bray (1981) y Wyllie y Mah (2004): todas las fuerzas pasan por el centro de gravedad y se
ignoran los momentos de vuelco. Esta spec define qué orientaciones dan bloque plano (spec 003, límites
laterales), cómo se construye el bloque máximo con la geometría del talud (spec 002), la opción de
buzamiento real (bloque 3D) o aparente (bloque 2D equivalente extruido), la ondulación, y los
resultados. El equilibrio y la resistencia son los de OGR-CoreBlock 005 y 006; el agua sobre la junta
y la grieta, el de OGR-CoreBlock 007 con lo que fija la spec 007.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 021, 050 y
la tabla del proyecto por defecto en `04_resultados_y_salidas.md`), su ayuda descargada (temas
«Program Assumptions», «Analysis Settings», «Planar Analysis Settings», «Waviness Angle») y el manual
de teoría de rotura plana (`../Referencias/Bibliografia/`). Ondulación: Miller (1988).

Depende de: specs 001–003; OGR-CoreBlock 005, 006 y 007; specs 007–009 para agua, cargas y
sostenimiento.

## Usuarios / actores

- Geotécnico que estudia el deslizamiento plano de un talud o un banco.
- Las specs 010–015, que muestran, varían y filtran sus resultados.

## Historias de usuario

- H1: Como geotécnico quiero que cada junta casi paralela al talud que aflora en su cara se pruebe como plano de deslizamiento, con su FS y su modo.
- H2: Como geotécnico quiero incluir una grieta de tracción inclinada y agua en la grieta y en el plano.
- H3: Como geotécnico quiero elegir entre el bloque 3D con buzamiento real y el 2D equivalente con buzamiento aparente, para comparar con el cálculo clásico por metro.
- H4: Como geotécnico quiero que la ondulación del plano aumente la resistencia.

## Requisitos funcionales (EARS)

Formación:

- **RF-1** (ubicuo): EL SISTEMA probará como plano de deslizamiento cada orientación que la spec 003 deja pasar por los límites laterales de su familia (por defecto ±20° de la dirección de buzamiento de la cara).
- **RF-2** (no deseado): SI la junta no aflora en la cara del talud (buzamiento mayor o igual que el aparente de la cara en la dirección de deslizamiento) o no corta la cara superior dentro de la berma, ENTONCES EL SISTEMA no formará bloque con ella y guardará el motivo.
- **RF-3** (ubicuo): EL SISTEMA formará el bloque plano de tamaño máximo limitado por la altura del talud, la anchura de berma, la longitud del talud y la grieta de tracción, con superficies laterales de despegue sin resistencia (spec 002).
- **RF-4** (ubicuo): EL SISTEMA admitirá grietas de tracción de cualquier inclinación menor de 90° sobre la horizontal además de la vertical, y solo las que recortan el bloque por encima del plano de deslizamiento.
- **RF-5** (opcional): DONDE la definición de orientación sea «Use true dip» / «Buzamiento real» (por defecto), EL SISTEMA formará el bloque 3D con el buzamiento y la dirección de buzamiento de cada plano.
- **RF-6** (opcional): DONDE la definición de orientación sea «Use apparent dip» / «Buzamiento aparente», EL SISTEMA proyectará cada plano sobre el plano vertical de la dirección de buzamiento de la cara del talud y extruirá la sección a lo largo de la longitud del talud.

Cálculo:

- **RF-7** (ubicuo): EL SISTEMA calculará el FS con el equilibrio de OGR-CoreBlock 006, con todas las fuerzas por el centro de gravedad (peso, agua en el plano y en la grieta, agua encharcada, sismo, cargas, sostenimiento) y la resistencia de la propiedad de la junta, incluida la ondulación (Miller 1988).
- **RF-8** (ubicuo): EL SISTEMA aplicará la ondulación sumando a la resistencia σn·tan(i), con i el ángulo de ondulación, sea cual sea el modelo de resistencia (OGR-CoreBlock 005).
- **RF-9** (ubicuo): EL SISTEMA dará de cada bloque plano: identificador, FS, modo, volumen, peso, altura del bloque, altura del talud, áreas de la cara del talud y de la cara superior, peso específico, ángulos de la cara, del plano, de la cara superior y de la grieta, dirección de deslizamiento (dirección e inmersión), ondulación, anchura de berma, retroexcavación, longitud del plano, longitud del talud, longitud de la grieta, fuerza normal, tensión normal, resistencia al corte, fuerzas motora y resistente, presión de sostenimiento necesaria y la junta que lo forma.
- **RF-10** (ubicuo): EL SISTEMA marcará como crítico el bloque plano de menor FS y lo dibujará por defecto (spec 010).
- **RF-11** (no deseado): SI el bloque se separa del plano (fuerza normal efectiva negativa por agua o cargas), ENTONCES EL SISTEMA dará FS 0, el modo «se separa del plano» y no lo ocultará.
- **RF-12** (ubicuo): EL SISTEMA calculará la presión de sostenimiento necesaria con el mismo criterio que la cuña (spec 004, RF-12).
- **RF-13** (ubicuo): EL SISTEMA distinguirá los bloques infinitamente estables como en la spec 004 (RF-13) y señalará las fuerzas solo favorables (B11).

## Requisitos no funcionales

Validación numérica (tolerancias propuestas: ±0,005 en FS frente a solución publicada o analítica;
±0,001 frente al programa de referencia con los mismos datos; ±1,5 % frente a Miller, la tolerancia
que da la propia comparación):

| Caso | Fuente científica | Qué se compara |
|---|---|---|
| Talud de Sau Mau Ping (Hong Kong) sin grieta | Hoek (2000), *Practical Rock Engineering* | H 60 m, talud 50°, plano 35°, c 100 kPa, φ 35°, agua en el plano, k = 0,08: FS 0,818 (problema plano n.º 1 del manual de verificación del programa de referencia de rotura plana, `../Referencias/Ejemplos/`) |
| Sau Mau Ping con grieta y agua al 90 % | Hoek (2000) | FS del manual con grieta [NECESITA ACLARACIÓN: el cálculo del manual usa c = 0,01 MPa en ese caso y parece una errata; se recalcula a mano antes de fijar el valor] |
| Berma inclinada y grieta inclinada | Sharma, Raghuvanshi y Anbalagan (1995) | FS con berma de 0° a 30° y grieta de 90° a 70° (problema n.º 2) |
| Profundidad de grieta frente a FS | Froldi (1996) | Curva FS–profundidad de grieta (problema n.º 3) |
| Lakhwar (Himalaya) | Sharma, Raghuvanshi y Sahai (1993) | FS y su sensibilidad a la altura (problema n.º 4) |
| Resistencia a bajas tensiones | Miller (1988) | 96 casos: alturas 30/15/6/3 m, planos 35° y 50°, Barton-Bandis y curva potencial con ondulación (tabla 2.1.4 del manual de verificación del programa de referencia de taludes) |
| Bloque rígido con grieta al 25 % de agua | Priest (1993) | FS 1,049 (problema n.º 6) |
| Bloque con grieta al 51 % y refuerzo | Kliche (1999) | FS 1,222 sin refuerzo (problema n.º 7; el refuerzo es la spec 009) |
| Cedar Bluff, unidades imperiales | Watts y West (1985) | FS 0,364, 0,644 y 1,260 en los tres casos (en unidades imperiales, OGR-CoreBlock 012) |
| Proyecto por defecto | Programa de referencia | FS 1,213, V 555,5 m³, altura 5,93 m, peso 14 443,1 kN, fuerza motora 7221,55 kN, resistente 8758,26 kN, presión necesaria 0 |
| Tutoriales 1 y 3 | Programa de referencia (resultados por lotes del tutorial 7) | FS 0,70021 y V 4091,79 m³ en seco; FS 0,43355 con agua; cada columna del fichero |

- Rendimiento: dentro de los 400 ms de B2 con 20 orientaciones.

## UX

Reglas: B2, B5, B6 (por qué una junta no da bloque plano), B10, B11. La opción de buzamiento real o
aparente («Orientation definition» / «Definición de orientación», por defecto buzamiento real) vive en
«Ajustes del proyecto > Análisis» y la trae esta spec, la primera que la usa (decisión 15 de la
reevaluación de la spec 001, 2026-12-07); su efecto se dice en el título de la vista plana («2D
equivalente» cuando es aparente). Las vistas y la tabla son de la spec 010.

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

Lista de OGR-GUI que aplica: Texto.

## Casos límite

- Plano con el mismo buzamiento que la cara: no aflora; motivo «el plano no aflora en la cara».
- Plano casi horizontal con φ alto: FS muy alto; se da el número, no «infinito», salvo fuerza motora nula.
- Grieta que cae fuera del bloque (detrás de la salida del plano en la cara superior): no recorta; se calcula sin grieta y se dice.
- Grieta llena de agua que empuja más que el peso: el bloque se separa (RF-11).
- Dirección de buzamiento del plano justo en el límite lateral: se incluye (spec 003).
- Buzamiento aparente con planos de dirección muy distinta de la cara: el aparente puede ser casi nulo; se calcula y se avisa.

## Fuera de alcance

- Superficies de rotura escalonadas o curvas (OGR Slip2D).
- Momentos de vuelco del bloque plano (lo trata el vuelco, spec 006).
- Persistencia y banco (spec 013); escalado y filtro de modos (spec 015).

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Todos los casos de la tabla de validación dentro de su tolerancia, cada uno con su test.
- [ ] Demostración manual con y sin grieta, con buzamiento real y aparente, en los dos idiomas y los dos temas.
- [ ] Lista UX marcada.

## Recibido de la spec 002 (2026-12-08)

Decisión de la propietaria al reevaluar la 002: lo que solo se comprueba con un bloque pasa aquí. Se
integra en los RF de esta spec al reevaluarla.

- La longitud y la anchura de berma dadas limitan el tamaño del bloque plano; si ya es menor, no lo
  cambian. Validación: el bloque del proyecto por defecto, 555,5 m³ y altura 5,93 m, limitado por la
  berma de 7,5 m (ya en la tabla de validación).
- La grieta: plano sin resistencia que solo recorta y puede recibir agua; nunca junta; con área menor
  que la mínima (casilla marcada) se calcula sin ella; si no recorta de forma admitida, «No se forma
  ningún bloque: la grieta no corta el bloque». La 002 guarda una sola «distancia a la cresta»: cómo
  se mide en la plana es la duda abierta de esta spec.
- Las hojas de cálculo de verificación de rotura plana de la referencia (FS frente a altura y
  resistencia).

## Dudas abiertas

- [NECESITA ACLARACIÓN: cómo se limitan lateralmente el bloque plano 3D cuando la dirección del plano difiere de la de la cara (planos de despegue verticales perpendiculares a la cresta, o paralelos a la dirección de deslizamiento). El volumen del proyecto por defecto (555,5 m³ = 22,2 m² × 25 m) es compatible con un prisma a lo largo de la cresta.]
- [NECESITA ACLARACIÓN: ¿el buzamiento aparente se aplica también a la cuña y al vuelco o solo a la plana? La ayuda lo describe en general («convierte el bloque 3D en un 2D equivalente»).]
- [NECESITA ACLARACIÓN: la posición de la grieta (distancia a la cresta o profundidad), como en la spec 002.]
- [NECESITA ACLARACIÓN: los valores del manual de verificación de rotura plana (casos n.º 2 a 4) se leen de tablas y figuras; ¿se aceptan como referencia con la tolerancia de lectura gráfica (±0,02)?]
