# Spec 009 — Sostenimiento del talud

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
| C-008 Sostenimiento: bulones, gunita y presión | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.2.0` o posterior |
| C-016b Editores comunes (parte b: bulones y gunita) | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (su parte b: bulones y gunita) (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.2.0` o posterior |
| S-004 Rotura en cuña | este repositorio | **dura** | `004-rotura-en-cuna` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-005 Rotura plana | este repositorio | **dura** | `005-rotura-plana` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-006 Rotura por vuelco | este repositorio | **dura** | `006-rotura-por-vuelco` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-009 Normas de diseño y coeficientes parciales | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.3.0` o posterior |

La necesitan (dependencia dura): ninguna todavía.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Un talud inestable se sostiene con bulones (en malla o sueltos) y gunita. Las **propiedades** de los
bulones (siete tipos, capacidades, eficiencia por orientación, corte, coeficientes de la norma), la
fuerza que da cada bulón en el punto en que lo corta una junta (diagrama de fuerza) y su entrada como
fuerza activa o pasiva son comunes con el programa de túneles: están en OGR-CoreBlock 008 y su editor
en OGR-CoreBlock 016. Esta spec define lo propio del talud: dónde se colocan los bulones (malla sobre
la cara del talud o la superior, bulones sueltos sobre un bloque), la gunita sobre la cara del talud,
la **optimización** de la malla para alcanzar el FS de diseño, el tratamiento en el vuelco y los
diagramas de fuerza en las vistas.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 090–107;
`03_dialogos_de_entrada.md`, «Support») y su ayuda descargada (temas «Support Overview», «Add Bolt
Pattern», «Edit Bolt Pattern», «Add Spot Bolts», «Shotcrete Properties», «Bolt Implementation»,
«Force Diagrams Overview»); modos de deformación del bulón: Windsor (1996).

Depende de: specs 001–006 y 008; OGR-CoreBlock 006, 008, 009 y 016.

## Usuarios / actores

- Geotécnico que diseña el sostenimiento de un talud o comprueba uno existente.
- Las specs 004–006 (fuerza de sostenimiento en el equilibrio) y 010 (dibujo).

## Historias de usuario

- H1: Como geotécnico quiero colocar una malla de bulones sobre la cara del talud con su espaciado, longitud y orientación, y ver el FS de las tres roturas con ella.
- H2: Como geotécnico quiero poner un bulón suelto sobre un bloque concreto con un clic.
- H3: Como geotécnico quiero aplicar gunita y ver cuánto sube el FS.
- H4: Como geotécnico quiero que el programa me proponga el espaciado máximo que cumple el FS de diseño en todos los bloques.
- H5: Como geotécnico quiero ver a qué fuerza trabaja cada bulón y por qué modo falla.

## Requisitos funcionales (EARS)

Mallas de bulones:

- **RF-1** (ubicuo): EL SISTEMA permitirá añadir mallas de bulones con propiedad de bulón (OGR-CoreBlock 008), longitud (por defecto 15 m), orientación normal a la cara elegida o por dirección e inmersión (por defecto 5/25), cara de instalación (talud o superior), espaciado horizontal y vertical (0,5 m) y desfase horizontal y vertical (0 m).
- **RF-2** (evento): CUANDO el usuario elija «Select location» / «Elegir posición», EL SISTEMA le dejará fijar el desfase con un clic sobre la cara en la vista 3D y lo volcará al diálogo.
- **RF-3** (ubicuo): EL SISTEMA permitirá varias mallas con propiedades, longitudes, espaciados y orientaciones distintos, cada una editable y borrable por separado (clic sobre ella o tecla para recorrerlas), con deshacer.
- **RF-4** (ubicuo): EL SISTEMA colocará los bulones de cada malla sobre la cara del bloque de cada rotura y contará solo los que entran por la cara libre y cruzan una junta del bloque; un bulón con longitud anclada nula no aporta fuerza (OGR-CoreBlock 008).

Bulones sueltos:

- **RF-5** (evento): CUANDO el usuario elija «Add spot bolt» / «Añadir bulón suelto» y haga clic sobre un bloque en la vista 3D, EL SISTEMA pedirá orientación, longitud y propiedad y añadirá el bulón en ese punto; Cancelar lo descarta.
- **RF-6** (estado): MIENTRAS la vista activa sea la sección 2D, EL SISTEMA dejará gris añadir bulones sueltos diciendo «Los bulones sueltos se colocan en la vista 3D».

Gunita:

- **RF-7** (opcional): DONDE la gunita esté aplicada (solo a la cara del talud, solo en cuña y plana), EL SISTEMA usará su espesor (0,1 m), resistencia a corte (1000 kPa) y peso específico (26 kN/m³).
- **RF-8** (ubicuo): EL SISTEMA calculará la fuerza máxima de la gunita como la suma de las longitudes de traza de las juntas del bloque en la cara del talud por el espesor y la resistencia a corte, normal a la cara y hacia dentro, por el centro de gravedad y como fuerza pasiva, y sumará al peso del bloque el de la gunita sobre su cara.
- **RF-9** (estado): MIENTRAS haya gunita, EL SISTEMA la dibujará en gris sobre la cara y dirá en la vista de vuelco «La gunita no se aplica al vuelco».

Vuelco:

- **RF-10** (ubicuo): EL SISTEMA aplicará al vuelco solo los bulones que cruzan la base de los bloques y se anclan en la roca de debajo, como fuerza en los dos extremos (siempre activa); con «Los bulones internos actúan como par» (spec 006), también los anclados dentro de los bloques.

Optimización:

- **RF-11** (opcional): DONDE se marque «Use intelligent support optimization» / «Optimizar el sostenimiento», EL SISTEMA buscará el mayor espaciado con el que todos los bloques analizados de las tres roturas alcanzan el FS de diseño, con patrón cuadrado o rectangular, intervalo de espaciado horizontal (por defecto 0,5 m) y relación horizontal/vertical (por defecto 1).
- **RF-12** (estado): MIENTRAS haya una malla optimizada, EL SISTEMA mostrará en la barra de estado su espaciado («Sx × Sy») y lo recalculará con cada cambio del modelo.
- **RF-13** (no deseado): SI ningún espaciado del intervalo alcanza el FS de diseño, ENTONCES EL SISTEMA lo dirá con el FS que se alcanza y aplicará el espaciado mínimo.
- **RF-14** (no deseado): SI el análisis es probabilístico o hay más de una malla, ENTONCES EL SISTEMA dejará gris la optimización diciendo por qué.

Diagramas y resultados:

- **RF-15** (evento): CUANDO el usuario active «Force diagrams» / «Diagramas de fuerza», EL SISTEMA dibujará en cada bulón su diagrama de fuerza disponible a lo largo de su longitud (OGR-CoreBlock 008), coloreado por modo (arrancamiento, tracción, compresión, despegue, corte, fuerza simple, definido por el usuario), con su leyenda y la transparencia de las opciones de visualización (50 %).
- **RF-16** (ubicuo): EL SISTEMA dará en el detalle de cada bloque la fuerza de cada bulón y de la gunita, su modo y si es activa o pasiva, y señalará el sostenimiento pasivo como fuerza solo favorable (B11).
- **RF-17** (estado): MIENTRAS haya una norma de diseño, EL SISTEMA aplicará a cada propiedad de bulón sus coeficientes (OGR-CoreBlock 009).

## Requisitos no funcionales

Validación numérica (tolerancias: ±0,001 en FS y espaciado igual frente al programa de referencia
con los mismos datos; ±0,005 frente a lo publicado):

| Caso | Fuente | Qué se compara |
|---|---|---|
| Tutorial 4, malla 2 × 2 m de 20 m con fuerza simple | Programa de referencia | FS mínimo 2,079 / 1,015 / 2,093 |
| Tutorial 4, malla 1,5 × 1,5 m | Programa de referencia | FS mínimo de la cuña 3,781 |
| Tutorial 4, gunita | Programa de referencia | FS mínimo 2,15 (cuña) y 0,837 (plana) |
| Tutorial 4, bulón suelto = presión = carga puntual | Programa de referencia | FS 2,146 en los tres (spec 008) |
| Tutorial 9, optimización cuadrada, intervalo 0,5 m | Programa de referencia | 3 × 3 m; FS 1,047 / 1,063 / 1,275 |
| Tutorial 9, bulón de menor capacidad | Programa de referencia | 2,5 × 2,5 m; FS 1,129 / 1,134 / 1,333 |
| Tutorial 9, rectangular con relación 1,5 | Programa de referencia | 3 × 2 m; FS 1,111 / 1,134 / 1,302 |
| Tutorial 9, FS de diseño 1,5 | Programa de referencia | 2 × 1,33 m; FS 1,809 / 1,928 / 1,603 |
| Bulones en cuña y plana | Verificaciones del modelo de bulones de los programas de referencia de cuña y de rotura plana (`../Referencias/Ejemplos/`) | FS 0,4903 sin sostenimiento y los de cada caso |
| Plano reforzado | Kliche (1999) | Capacidad del bulón para FS 1,5 (problema plano n.º 7) |
| Vuelco con bulones | Casos de vuelco n.º 7 y de flexión n.º 5 | FS de cada tabla |

- Rendimiento: una malla de 0,5 m sobre una cara de 25 × 15 m (unos 1500 bulones) recalcula en < 400 ms;
  la optimización corre en segundo plano con progreso y Cancelar.

## UX

Reglas: B2, B4 (el color de cada propiedad de bulón se repite en la malla, la leyenda y el informe),
B6 (RF-6, RF-9, RF-14), B9, B10, B11.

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

Lista de OGR-GUI que aplica: Diálogo, Acción y entrada de menú, Barra de estado, leyenda, gráfico,
Proceso largo (optimización), Texto.

## Casos límite

- Bulón más corto que el bloque: no cruza la junta; no aporta.
- Malla con espaciado mayor que el bloque: ningún bulón cae sobre él; se dice en el detalle.
- Bulón paralelo a la junta: eficiencia nula según el criterio de OGR-CoreBlock 008.
- Gunita con bloque sin traza en la cara del talud (cuña de encaje): fuerza nula.
- Optimización con el FS de diseño ya alcanzado sin bulones: espaciado máximo del intervalo y aviso.
- Bloques que cambian al editar la geometría: los bulones sueltos se reubican por coordenadas; si quedan fuera, se marcan.

## Fuera de alcance

- Propiedades y fuerza de cada tipo de bulón (OGR-CoreBlock 008).
- Mallas de cable, redes y pantallas.
- Optimización con varias mallas o en probabilístico.

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Todos los casos de la tabla de validación dentro de su tolerancia.
- [ ] Demostración manual de mallas, bulones sueltos, gunita, optimización y diagramas en los dos idiomas y los dos temas.
- [ ] Lista UX marcada.

## Recibido de la spec 005 (2026-12-08)

Al reevaluar la 005 (su decisión 6) los casos de rotura plana con sostenimiento pasaron aquí:

- Kliche (1999), manual de verificación de rotura plana del programa de referencia (problema 7): el
  refuerzo del bloque con la grieta al 51 % (con el agua de la spec 007).
- Tutorial 4 del programa de referencia (resultados por lotes del tutorial 7): el bloque plano de la junta 4
  con sostenimiento, FS 0,57368983740148, N 67 760,13 kN, D 82 703,49 kN, R 47 446,15 kN y presión
  necesaria 43,5073 kPa.

## Recibido de la spec 006 (2026-12-09)

Al reevaluar la 006 (su decisión 8) pasaron aquí:

- La casilla «Internal bolts act as a force couple» / «Los bulones internos actúan como par» (antes RF-1 y
  RF-15 de la 006): sin bulones no hace nada (regla 7); va en «Ajustes del proyecto > Vuelco» con esta spec.
- Los bulones entran en el vuelco por la entrada de fuerzas externas por bloque de la 006
  (`TopplingOptions.active`): la fuerza de cada bulón que cruza la base y se ancla debajo, en sus dos
  extremos, por metro (capacidad / espaciado). Caso: problema de vuelco n.º 7 (bulones de 60 t/m, FS 1,04,
  igual que con las cargas puntuales equivalentes de la spec 008) y el tutorial 4 del programa de
  referencia (resultados por lotes del tutorial 7: junta 2, FS 0,701477790693149).

## Dudas abiertas

- [NECESITA ACLARACIÓN: el criterio de búsqueda de la optimización (empezar por el espaciado mayor e ir bajando por el intervalo, o búsqueda binaria) cambia el resultado si el FS no es monótono con el espaciado; la referencia no lo documenta.]
- [NECESITA ACLARACIÓN: ¿qué bloques cuentan para «todos los bloques analizados»: todas las combinaciones o solo las críticas de cada rotura?]
- [NECESITA ACLARACIÓN: la gunita con la fórmula de las trazas solo tiene sentido en la cuña; ¿en el bloque plano usa la longitud de su traza en la cara (dos lados) o la longitud del talud?]
- [NECESITA ACLARACIÓN: ¿la estimación de la resistencia a corte de la gunita desde la compresión (0,2·√f'c, norma canadiense) se ofrece como ayuda en el diálogo? Habría que citar la norma.]
