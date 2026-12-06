# Spec 002 — Geometría del talud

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

Fase 2 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-002 Orientaciones y planos | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| C-012 Unidades | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| S-001 Ventana, proyecto y esqueleto | este repositorio | **dura** | `001-ventana-proyecto-y-esqueleto` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-016a Editores comunes (parte a: orientaciones y propiedades de junta) | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (su parte a: orientaciones y propiedades de junta) (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.2.0` o posterior |

La necesitan (dependencia dura): S-004, S-005, S-006.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Las tres roturas se calculan sobre un único talud: la cara del talud, la cara superior, la
inclinación general de la base (solo la usa el vuelco), la grieta de tracción opcional y el peso
específico de la roca. Esta spec define esos datos, sus valores por defecto, sus límites y su
validación, y el diálogo «Slope Geometry» / «Geometría del talud» con una figura explicativa al lado
(captura 040). La altura, la longitud y la anchura de berma no son solo dibujo: limitan el tamaño
máximo de los bloques, y eso cambia el FS. Lo propio de cada rotura (cómo corta la grieta una cuña o
un bloque plano, cómo se generan los bloques de vuelco) está en las specs 004–006; aquí se fija el
dato y su significado geométrico.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 040, 041,
042 y 177; `03_dialogos_de_entrada.md`, «Slope Geometry» y «Slope Properties») y su ayuda descargada
(temas «Slope Geometry», «Slope Height», «Slope Length», «Bench Width», «Overall Base Inclination»,
«Tension Crack», «Overhanging Slope»). Convenio de orientaciones: buzamiento y dirección de
buzamiento de OGR-CoreBlock 002.

Depende de: spec 001; OGR-CoreBlock 002 (orientaciones y planos) y 012 (unidades).

## Usuarios / actores

- Geotécnico que describe un talud o un banco medido en campo.
- Las specs 004, 005 y 006, que construyen sus bloques con estos datos.
- El análisis probabilístico (spec 012) y el de sensibilidad (spec 011), que varían estos datos.

## Historias de usuario

- H1: Como geotécnico quiero dar la orientación de la cara del talud y de la cara superior, la altura y la berma, viendo en una figura qué es cada cota, para no equivocarme de convenio.
- H2: Como geotécnico quiero limitar la longitud del talud y la anchura de berma, para que las cuñas casi paralelas al talud no salgan de tamaño irreal.
- H3: Como geotécnico quiero añadir una grieta de tracción con cualquier orientación, no solo vertical, y que se ignore si es despreciable.
- H4: Como usuario quiero saber en el momento por qué un dato no vale.

## Requisitos funcionales (EARS)

Datos y valores por defecto (los del proyecto por defecto, spec 001):

- **RF-1** (ubicuo): EL SISTEMA definirá el punto de origen del talud en el punto medio de su cresta, por defecto (0, 0, 0).
- **RF-2** (ubicuo): EL SISTEMA definirá la cara del talud por su buzamiento (por defecto 65°), su dirección de buzamiento (185°), su altura (15 m), la casilla «Overhanging» / «Talud en voladizo» (desmarcada) y su longitud, que puede ser la automática o una dada por el usuario (por defecto dada, 25 m).
- **RF-3** (ubicuo): EL SISTEMA medirá la altura del talud en vertical desde el pie hasta la cresta y, si la cresta no es horizontal, desde la intersección de la junta 1 con la cresta.
- **RF-4** (ubicuo): EL SISTEMA definirá la cara superior por su buzamiento (por defecto 0°), su dirección de buzamiento (185°), que no tiene por qué coincidir con la de la cara del talud, y su anchura de berma, automática o dada (por defecto dada, 7,5 m).
- **RF-5** (ubicuo): EL SISTEMA medirá la anchura de berma en horizontal y perpendicular a la cresta, aunque la cara superior tenga buzamiento.
- **RF-6** (ubicuo): EL SISTEMA medirá la longitud del talud a lo largo de la cresta (la intersección de las dos caras del talud).
- **RF-7** (ubicuo): EL SISTEMA usará la longitud y la anchura de berma dadas como límites del tamaño máximo de los bloques de cuña y planos: si el bloque máximo ya es menor, no lo cambian.
- **RF-8** (opcional): DONDE la longitud o la anchura de berma sean automáticas, EL SISTEMA no limitará con ellas el bloque y las dibujará con el tamaño del bloque calculado.
- **RF-9** (ubicuo): EL SISTEMA definirá la inclinación general de la base para el vuelco (por defecto 36°) como el ángulo de la recta que va del pie del talud al punto de salida en la cara superior.
- **RF-10** (opcional): DONDE la casilla «Tension crack exists» / «Hay grieta de tracción» esté marcada, EL SISTEMA definirá la grieta por su buzamiento (por defecto 70°), su dirección de buzamiento (165°) y su distancia a la cresta medida sobre la traza de la junta 1 en la cara superior (por defecto 0 m); en la cuña con junta basal la posición se define como diga la spec 004.
- **RF-11** (ubicuo): EL SISTEMA tratará la grieta de tracción como un plano sin resistencia al corte que solo recorta el bloque y que puede recibir presión de agua (spec 007); nunca la usará como junta.
- **RF-12** (opcional): DONDE el usuario marque «Define minimum area» / «Área mínima de grieta» y dé un área, EL SISTEMA ignorará la grieta en todo bloque en que su área sea menor que esa y lo calculará como si no hubiera grieta.
- **RF-13** (ubicuo): EL SISTEMA definirá las propiedades del material del talud con su peso específico (por defecto 26 kN/m³), y la resistencia interna de la roca cuando el modelo de vuelco sea por flexión (spec 006).

Diálogo y validación:

- **RF-14** (ubicuo): EL SISTEMA editará estos datos en un diálogo con rejilla de propiedades a la izquierda y una figura explicativa a la derecha que señala buzamientos, direcciones, altura, longitud, berma, inclinación general de la base y grieta, con «Apply» / «Aplicar» que recalcula sin cerrar.
- **RF-15** (evento): CUANDO el usuario pase por un campo, EL SISTEMA resaltará en la figura la cota o el ángulo que ese campo define.
- **RF-16** (no deseado): SI un dato está fuera de rango (buzamiento fuera de 0–90°, dirección fuera de 0–360°, altura, longitud o berma no positivas, peso específico no positivo), ENTONCES EL SISTEMA lo marcará en el campo con el motivo y no aplicará el diálogo.
- **RF-17** (no deseado): SI la cara superior buza más que la cara del talud sin marcar «Talud en voladizo», o la combinación de caras no define un talud (crestas paralelas al revés, caras coincidentes), ENTONCES EL SISTEMA lo dirá con el motivo y propondrá marcar el voladizo si eso lo arregla.
- **RF-18** (no deseado): SI la geometría no cumple las condiciones del vuelco (spec 006: cara superior menos inclinada que la base general, talud más inclinado que la base general, base de los bloques menos inclinada que la base general), ENTONCES EL SISTEMA aplicará el diálogo, calculará la cuña y la plana, y dirá en la vista del vuelco qué condición falla.
- **RF-19** (no deseado): SI la grieta de tracción no recorta el bloque de una rotura de la forma admitida, ENTONCES EL SISTEMA dirá en esa vista «No se forma ningún bloque: la grieta no corta el bloque» en lugar de un FS.
- **RF-20** (estado): MIENTRAS el análisis sea probabilístico, EL SISTEMA mostrará junto a cada dato que admite distribución (dirección de la cara, altura, longitud, buzamiento y dirección de la cara superior, berma, inclinación de la base, buzamiento, dirección y distancia de la grieta, peso específico) el botón del editor de distribución de OGR-CoreBlock 016 (spec 012).
- **RF-21** (ubicuo): EL SISTEMA guardará cada cambio de este diálogo como una sola entrada de deshacer, con nombre.

## Requisitos no funcionales

- Validación numérica: la geometría se valida a través de los bloques que forma (specs 004–006).
  Casos propios de esta spec: (a) con longitud dada, la longitud de la cresta del bloque no supera
  la dada y el volumen del bloque plano del proyecto por defecto es 555,5 m³ con altura de bloque
  5,93 m, limitado por la berma de 7,5 m (tabla del proyecto por defecto en
  `04_resultados_y_salidas.md`); (b) la anchura de berma se mide en horizontal con cara superior
  inclinada (caso de prueba con cara superior de 15° comparado con cálculo a mano); (c) los cálculos
  de geometría del manual de verificación (hojas de cálculo de las verificaciones de geometría de
  cuña y plana, en `../Referencias/Ejemplos/`). Tolerancia: 1e-6 relativa en longitudes y áreas
  frente al cálculo a mano.
- Rendimiento: aplicar un cambio y redibujar las tres vistas < 400 ms (B2).
- Idiomas: nombres de campo en inglés y español; la figura lleva textos traducibles, no imágenes con texto.

## UX

Reglas: B1, B2, B3 (los datos que más mueven el FS, a mano), B6, B8 (entradas tolerantes, coma o
punto, seleccionar al entrar, Escape solo cancela el editor), B9 (cada cambio se deshace), B12.
Lo propio del programa (`guia-de-interfaz.md`): «La geometría del talud se edita con una figura
explicativa al lado».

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

Lista de OGR-GUI que aplica: Diálogo (todos los puntos), Acción y entrada de menú, Texto.

## Casos límite

- Talud vertical (90°) y talud en voladizo (cara con buzamiento invertido): ambos deben formar bloques si la cinemática lo permite.
- Cara superior con dirección de buzamiento distinta de la del talud: cresta no horizontal; la altura se mide según RF-3.
- Grieta paralela a la cara del talud o a una junta: el bloque no se recorta de forma admitida (RF-19).
- Distancia de grieta 0 con área mínima > 0: la grieta se ignora en los bloques donde su área es menor.
- Berma automática con una junta casi paralela a la cara superior: bloque enorme; el sistema lo calcula y avisa en la vista de que la berma no está limitada.
- Cambio de unidades con el diálogo abierto: no se permite cambiar unidades con un diálogo de datos abierto.

## Fuera de alcance

- Taludes con varias caras o bancos múltiples en un mismo modelo (el diseño de banco es la spec 013).
- Topografía irregular o superficies no planas.
- El agua (spec 007), las cargas (spec 008) y la generación de bloques de vuelco (spec 006).

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Los casos geométricos de la validación numérica dentro de tolerancia.
- [ ] Demostración manual del diálogo con la figura en los dos idiomas y los dos temas.
- [ ] Lista UX marcada.

## Dudas abiertas

- [NECESITA ACLARACIÓN: en el programa de referencia la altura no aparece como variable aleatoria en una captura y sí en otra (177); ¿se admite distribución en la altura y en el buzamiento de la cara? (con diseño de banco el buzamiento de la cara no puede ser aleatorio, spec 013).]
- [NECESITA ACLARACIÓN: ¿la grieta de tracción del bloque plano se sitúa también por su distancia a la cresta sobre la traza de la junta, o por profundidad como en Hoek y Bray (1981)? La ayuda de la referencia solo lo describe para la cuña.]
- [NECESITA ACLARACIÓN: ¿se conserva el «origen» editable? En la referencia solo coloca el modelo en el espacio; afecta a las cotas de agua (spec 007), que se miden desde él.]
- [NECESITA ACLARACIÓN: ¿el peso específico y la resistencia interna de la roca van en este diálogo o en uno propio «Propiedades del talud» como en la referencia (captura 042), que también lleva el agua?]
