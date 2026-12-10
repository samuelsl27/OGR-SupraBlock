# Spec 008 — Cargas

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
| C-006 Equilibrio de bloque rígido | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| S-004 Rotura en cuña | este repositorio | **dura** | `004-rotura-en-cuna` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-005 Rotura plana | este repositorio | **dura** | `005-rotura-plana` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-006 Rotura por vuelco | este repositorio | **dura** | `006-rotura-por-vuelco` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-009 Normas de diseño y coeficientes parciales | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.3.0` o posterior |

La necesitan (dependencia dura): ninguna todavía.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Sobre un talud actúan cargas que no son su peso ni el agua: presiones repartidas sobre la cara del
talud o la superior (una sobrecarga, una presión de sostenimiento equivalente), el sismo como fuerza
pseudoestática y cargas puntuales (la cimentación de una torre, un relleno al pie). En el vuelco,
además, hay que decir a qué altura actúa la fuerza que un bloque transmite al de abajo. Esta spec
define los datos de cada carga, cómo entra en cada rotura y cómo se combina con una norma de diseño.
Las fuerzas entran en el equilibrio de OGR-CoreBlock 006 (activas o pasivas) y los coeficientes
parciales, en OGR-CoreBlock 009. El sismo pseudoestático es el de Hoek y Bray (1981) y Wyllie y Mah
(2004): fuerza igual al coeficiente por el peso, por el centro de gravedad.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 080–085;
`03_dialogos_de_entrada.md`, «Loading») y su ayuda descargada (temas «Loading Overview», «Pressure
Loads», «Seismic Loads», «Point Loads», «Point of Force Application», «Bolt Implementation»).

Depende de: specs 001–006; OGR-CoreBlock 006 y 009.

## Usuarios / actores

- Geotécnico que comprueba un talud con sobrecargas, cimentaciones o sismo.
- Las specs 004–006 (equilibrio), 009 (equivalencia con bulones) y 012 (cargas aleatorias).

## Historias de usuario

- H1: Como geotécnico quiero una presión repartida sobre la cara superior o la del talud, con su dirección, como activa o pasiva.
- H2: Como geotécnico quiero aplicar el sismo con un coeficiente horizontal en la dirección del talud y otro vertical, o en una dirección cualquiera.
- H3: Como geotécnico quiero cargas puntuales con su dirección y su posición, que en el vuelco caigan sobre el bloque que toca.
- H4: Como geotécnico quiero fijar el punto de aplicación de las fuerzas entre bloques de vuelco.

## Requisitos funcionales (EARS)

Presiones:

- **RF-1** (ubicuo): EL SISTEMA permitirá una presión sobre la cara del talud y otra sobre la cara superior, cada una con su casilla, su dirección (dirección e inmersión), su valor (kPa) y su modelo «Active» / «Activa» o «Passive» / «Pasiva».
- **RF-2** (ubicuo): EL SISTEMA aplicará la presión sobre el área de la cara libre de cada bloque de cuña y plano que la tenga, como fuerza por su centro de gravedad, activa (reduce la fuerza motora) o pasiva (aumenta la resistente) según el modelo (OGR-CoreBlock 006).
- **RF-3** (ubicuo): EL SISTEMA aplicará en el vuelco la presión solo sobre las caras superiores expuestas de los bloques, como una fuerza en el punto medio de cada una, siempre pasiva, y lo dirá en el diálogo cuando el vuelco esté activo.

Sismo:

- **RF-4** (ubicuo): EL SISTEMA tendrá tres formas de dar la dirección del sismo: «Slope direction / vertical coefficient» / «Dirección del talud y coeficiente vertical» (por defecto), «Trend / plunge» / «Dirección e inmersión» y «Vector».
- **RF-5** (opcional): DONDE la forma sea «dirección del talud», EL SISTEMA aplicará el coeficiente horizontal en la dirección de buzamiento de la cara del talud y el vertical hacia abajo [NECESITA ACLARACIÓN: signo del vertical], ambos por defecto 0.
- **RF-6** (ubicuo): EL SISTEMA aplicará a cada bloque una fuerza sísmica igual al coeficiente por su peso, por su centro de gravedad, sin pedir g.
- **RF-7** (ubicuo): EL SISTEMA aplicará el mismo sismo a las tres roturas y lo dibujará con una flecha en las vistas.

Cargas puntuales:

- **RF-8** (ubicuo): EL SISTEMA tendrá una tabla de cargas puntuales con dirección, inmersión, magnitud (kN), cara a la que se aplican (talud o superior), altura bajo la cresta (en la cara del talud) y distancia horizontal desde la cresta (en la superior), con añadir, añadir varias, copiar, pegar y borrar.
- **RF-9** (ubicuo): EL SISTEMA aplicará cada carga puntual a los bloques de cuña y planos cuya cara la recibe como fuerza activa por su centro de gravedad, igual que un bulón activo de la misma dirección y capacidad (spec 009).
- **RF-10** (ubicuo): EL SISTEMA aplicará cada carga puntual en el vuelco sobre el bloque cuya cara superior contiene el punto dado por la altura bajo la cresta o la distancia desde la cresta.
- **RF-11** (no deseado): SI el punto de una carga no cae sobre ningún bloque de vuelco, ENTONCES EL SISTEMA la ignorará en el vuelco y lo dirá en la fila de la tabla.

Punto de aplicación en el vuelco:

- **RF-12** (ubicuo): EL SISTEMA tendrá el diálogo «Point of force application» / «Punto de aplicación de fuerzas» con las relaciones del bloque superior que desliza (0,75), que rompe por corte (0,75) y que rompe por flexión (0,9, solo con vuelco por flexión), cada una entre 0,5 y 1, multiplicadas por la altura de la junta con el bloque superior (spec 006).
- **RF-13** (estado): MIENTRAS el modelo de vuelco no sea por flexión, EL SISTEMA dejará gris la relación de flexión diciendo «Solo con vuelco por flexión».

Normas y estadística:

- **RF-14** (estado): MIENTRAS haya una norma de diseño activa (OGR-CoreBlock 009), EL SISTEMA pedirá en las presiones y cargas puntuales su acción (permanente o variable) y su efecto (favorable, desfavorable o neutro) y aplicará los coeficientes de la norma, incluido el del sismo.
- **RF-15** (estado): MIENTRAS el análisis sea probabilístico, EL SISTEMA permitirá distribución en la magnitud de las cargas puntuales y en las relaciones del punto de aplicación (spec 012).
- **RF-16** (ubicuo): EL SISTEMA guardará cada cambio de cargas como una entrada de deshacer con nombre y dirá en el informe qué cargas son favorables (B11).

## Requisitos no funcionales

Validación numérica (tolerancias: ±0,001 en FS frente al programa de referencia; ±0,005 frente a lo
publicado; ±0,01 en vuelco):

| Caso | Fuente científica | Qué se compara |
|---|---|---|
| Cuña simétrica con sismo | Kovari y Fritz (1976); Kumsar, Aydan y Ulusay (2000) | k = 0,2365 lleva el FS de 1,632 a 1 (problema de cuña n.º 2 del manual de verificación, `../Referencias/Ejemplos/`) |
| Dinar | Kumsar et al. (2000) | FS 0,987 con k = 0,3303 (problema n.º 4) |
| Mayuyama | Kumsar et al. (2000) | FS 1,078 con sismo (problema n.º 5) |
| Carga de una torre de 180 kN, 168/70 | Priest (1993) | FS 1,497 (problema n.º 6) |
| Sau Mau Ping con k = 0,08 | Hoek (2000) | FS 0,818 (spec 005) |
| Tutorial 4, sismo 0,1 | Programa de referencia | FS mínimo 0,574 / 0,574 / 0,701 |
| Tutorial 4, equivalencias | Programa de referencia | Un bulón suelto, una presión y una carga puntual de la misma dirección (225/15) y fuerza dan el mismo FS 2,146 en la cuña 3 |
| Vuelco con bulones y cargas lineales, cargas repartidas, sismo | Casos de vuelco n.º 7, 8 y 10 del manual | FS de cada tabla |
| Flexión con cargas puntuales, presión de 300 kPa y sismo 0,3 h / 0,15 v | Casos de flexión n.º 5–7 | FS de cada tabla |

- Rendimiento: dentro de los 400 ms de B2 con 20 cargas puntuales.

## UX

Reglas: B2, B6 (RF-3, RF-11, RF-13), B8, B9, B11 (cargas favorables señaladas), B12.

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

Lista de OGR-GUI que aplica: Diálogo, Acción y entrada de menú, Texto.

## Casos límite

- Presión con dirección que sale del talud: se aplica; puede separar el bloque (FS 0).
- Coeficiente sísmico negativo: se acepta (sentido contrario) y se dice en el campo.
- Vector sísmico nulo: equivale a sin sismo.
- Carga puntual con magnitud 0: se ignora sin error.
- Altura bajo la cresta mayor que la altura del talud: el punto no está en la cara; se marca en la fila.
- Las flechas de las cargas son simbólicas: no se escalan con la magnitud, y la leyenda lo dice.

## Fuera de alcance

- Sismo dinámico o con registro temporal (OGR Slip2D lo tiene para taludes de suelo).
- Cargas repartidas variables a lo largo de la cara.
- La fuerza de los bulones (spec 009).

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Todos los casos de la tabla de validación dentro de su tolerancia.
- [ ] Demostración manual de presiones, sismo, cargas puntuales y punto de aplicación en los dos idiomas y los dos temas.
- [ ] Lista UX marcada.

## Recibido de la spec 005 (2026-12-08)

Al reevaluar la 005 (su decisión 6) los casos de rotura plana con sismo pasaron aquí (del manual de
verificación de rotura plana del programa de referencia, `../Referencias/Ejemplos/`):

- Sau Mau Ping con k = 0,08 (Hoek 2007; problema 1), con el agua de la spec 007: FS 0,818425 sin grieta.
- Lakhwar (Sharma et al. 1993; problema 4) con k = 0,15 y la grieta seca: FS 4,43549, 2,44525, 1,78184,
  1,45013, 1,25111, 1,11842, 1,02365 y 0,95257 para H de 20 a 160 m (y llena al 50 % y al 100 %, con la
  spec 007).

## Recibido de la spec 006 (2026-12-09)

Al reevaluar la 006 (sus decisiones 6 y 8) pasaron aquí:

- El diálogo del punto de aplicación (RF-12 de esta spec): la 006 usa la relación 0,75 del bloque
  superior que desliza como opción del núcleo (`TopplingOptions.sliding_point`), sin fichero ni diálogo;
  esta spec la hace editable, la guarda (cambio de formato) y prueba que mueve el número (regla 7: en el
  problema 9d, con 1,0 cambia la fuerza de vuelco del bloque del pie). Las relaciones de corte y de flexión
  son de la spec 018.
- El vuelco talud arriba (antes RF-12 de la 006): con fuerzas externas, la rotación de los bloques del grupo
  respecto a la esquina superior de su base, comprobada desde el bloque de arriba; su caso es el problema
  de vuelco n.º 12 (presión de 500 kPa en la cara, FS > 25 talud abajo e inestable talud arriba).
- Las cargas entran en el vuelco por la entrada de fuerzas externas por bloque de la 006
  (`TopplingOptions.active`: fuerza en la sección y punto, kN/m), las repartidas por el punto medio de la
  cara superior de cada bloque y el sismo por su centro de gravedad. Casos: problemas de vuelco n.º 7
  (cargas puntuales equivalentes a bulones, FS 1,04), 8a–8d (presiones de 11 y 90 kPa y sus cargas
  equivalentes, FS 1,04 y 1,01) y 10 (sismo horizontal 0,4, FS 0,643). Los ejemplos 1b y 1d de Goodman y
  Bray ya se validan en la 006 con la fuerza en el pie por esa entrada.

## Dudas abiertas

- [NECESITA ACLARACIÓN: sentido positivo del coeficiente vertical (hacia abajo o hacia arriba) y si la forma «dirección del talud» aplica el horizontal en la dirección de buzamiento de la cara o en la de deslizamiento de cada bloque (la más desfavorable, como asume Kumsar et al. 2000).]
- [NECESITA ACLARACIÓN: con «Vector», ¿la magnitud del vector es el coeficiente o se dan coeficiente y vector unitario?]
- [NECESITA ACLARACIÓN: en la cuña, ¿una carga puntual se aplica solo si su cara pertenece al bloque, o a todo bloque? La referencia la aplica por coordenadas baricéntricas de la cara.]
- [NECESITA ACLARACIÓN: ¿el punto de aplicación en el vuelco se queda en «Cargas» (como la referencia) o pasa a «Ajustes del proyecto > Vuelco», donde se busca más fácilmente?]
