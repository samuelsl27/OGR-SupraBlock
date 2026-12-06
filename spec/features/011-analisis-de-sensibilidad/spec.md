# Spec 011 — Análisis de sensibilidad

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
| S-004 Rotura en cuña | este repositorio | **dura** | `004-rotura-en-cuna` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-005 Rotura plana | este repositorio | **dura** | `005-rotura-plana` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-006 Rotura por vuelco | este repositorio | **dura** | `006-rotura-por-vuelco` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-010 Vistas y resultados | este repositorio | **dura** | `010-vistas-y-resultados` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): S-014.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Antes de un probabilístico conviene saber qué datos mueven el FS. El análisis de sensibilidad varía
un dato cada vez entre dos valores, con los demás fijos en su valor, y dibuja el FS del bloque elegido
frente a ese dato; con varias variables, en la misma gráfica frente al porcentaje del rango. Una
curva empinada señala un dato crítico; una plana, uno que no importa. También sirve para leer el
valor de un dato que da FS = 1 (análisis inverso sencillo). Es un barrido determinista sobre el
mismo cálculo de las specs 004–006: el núcleo calcula por lotes (principio 6), así que un barrido es
una llamada, no un bucle de la interfaz.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 120 y 121;
`03_dialogos_de_entrada.md`, «Análisis complementarios») y su ayuda descargada (tema «Sensitivity
Analysis» y tutorial 5).

Depende de: specs 001–010 y 014 (la gráfica vive en una pestaña de gráficas).

## Usuarios / actores

- Geotécnico que decide qué datos medir mejor o qué variables hacer aleatorias.
- Docente que enseña el efecto de cada dato en cada rotura.

## Historias de usuario

- H1: Como geotécnico quiero ver cómo cambia el FS de la cuña que miro al variar la cohesión de una junta entre 0 y 10 kPa.
- H2: Como geotécnico quiero comparar en una gráfica el efecto de varios datos a la vez.
- H3: Como geotécnico quiero leer el valor de un dato con el que el FS vale 1.

## Requisitos funcionales (EARS)

- **RF-1** (estado): MIENTRAS el análisis sea determinista, EL SISTEMA ofrecerá «Sensitivity analysis» / «Análisis de sensibilidad» para la rotura de la vista activa; en probabilístico la dejará gris diciendo «Solo en análisis determinista».
- **RF-2** (ubicuo): EL SISTEMA analizará el bloque visto en la vista activa (la combinación de juntas elegida en la tabla; por defecto, la crítica) y lo dirá en el título de la gráfica.
- **RF-3** (ubicuo): EL SISTEMA tendrá un diálogo con la rotura, el número de intervalos (por defecto 100) y una tabla de variables con tipo, desde, hasta y el valor actual, con añadir y borrar filas.
- **RF-4** (ubicuo): EL SISTEMA ofrecerá como variables de la cuña y la plana: buzamiento, dirección, altura y longitud de la cara del talud; buzamiento, dirección y berma de la cara superior; buzamiento, dirección y ondulación de cada junta del bloque y los parámetros de su modelo de resistencia; distancia, buzamiento y dirección de la grieta si existe; cota de agua y Hu si hay agua; coeficientes sísmicos si hay sismo; y peso específico de la roca.
- **RF-5** (ubicuo): EL SISTEMA ofrecerá en el vuelco además el espaciado, la inclinación general de la base, las relaciones del punto de aplicación y, con flexión, la resistencia de la roca intacta.
- **RF-6** (evento): CUANDO el usuario elija una variable, EL SISTEMA propondrá «desde» y «hasta» alrededor del valor actual dentro de su rango válido [NECESITA ACLARACIÓN: regla de propuesta].
- **RF-7** (ubicuo): EL SISTEMA dividirá el rango de cada variable en el número de intervalos y calculará el FS del bloque en cada valor (intervalos + 1 puntos), variando solo esa variable.
- **RF-8** (evento): CUANDO termine el barrido, EL SISTEMA abrirá la gráfica de sensibilidad en una pestaña: con una variable, el eje horizontal en su unidad; con varias, en porcentaje del rango (0 % = desde, 100 % = hasta), con una curva por variable y una línea en el FS de diseño.
- **RF-9** (ubicuo): EL SISTEMA mostrará al pasar el ratón el valor de la variable y el FS de cada punto, y señalará los valores en que la curva cruza el FS de diseño.
- **RF-10** (no deseado): SI en un punto el bloque no se forma (por ejemplo, al girar una junta fuera de los límites), ENTONCES EL SISTEMA dejará ese punto sin valor, cortará la curva y lo dirá en la leyenda, sin unir los tramos.
- **RF-11** (no deseado): SI en un punto el bloque es infinitamente estable, ENTONCES EL SISTEMA lo marcará fuera de escala con un símbolo y no lo dibujará como un número grande.
- **RF-12** (estado): MIENTRAS el barrido dure más de 1 s, EL SISTEMA lo hará en segundo plano con progreso y Cancelar, y al cancelar no abrirá ninguna gráfica.
- **RF-13** (ubicuo): EL SISTEMA no cambiará el modelo con el barrido: al terminar, el proyecto y sus resultados son los de antes.
- **RF-14** (ubicuo): EL SISTEMA ofrecerá en la gráfica las acciones comunes de la spec 014 (cambiar los datos, copiar datos e imagen, exportar a Excel o CSV, opciones de la gráfica, cerrar).
- **RF-15** (ubicuo): EL SISTEMA guardará en el proyecto las variables y rangos del último análisis de sensibilidad de cada rotura para repetirlo.

## Requisitos no funcionales

- Validación numérica: cada punto de la curva es un cálculo determinista de las specs 004–006 y debe
  coincidir con el cálculo directo con ese valor (identidad, tolerancia 1e-9). Contra referencias:
  (a) FS frente a la altura del talud con plano a 50°, JRC 7 y ondulación 11°, de Miller (1988):
  valores de la tabla del problema plano n.º 1 del manual de verificación (`../Referencias/Ejemplos/`)
  a 30, 15, 6 y 3 m, ±1,5 %; (b) sensibilidad a cohesión, fricción, ángulo del plano y porcentaje de
  grieta llena de Priest (1993), problema plano n.º 6 (curvas de su figura, lectura gráfica ±0,02);
  (c) tutorial 5: cuña de las juntas 1 y 4 con la cohesión de la junta 4 de 0 a 10 kPa, y vuelco con
  el buzamiento de la cara de 55° a 80° y la base de 30° a 50° (tendencias: el FS sube con la
  cohesión y con la base, baja con el buzamiento de la cara).
- Rendimiento: 100 intervalos × 5 variables de una cuña en < 1 s.
- Idiomas: nombres de variable en EN/ES con su unidad.

## UX

Reglas: B2 (progreso y Cancelar), B5 (FS de diseño marcado), B6 (RF-1), B11 (puntos infinitamente
estables), B12. Humane by Design: cancelar para de verdad.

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
(no modal), Proceso largo, Texto.

## Casos límite

- «Desde» igual a «hasta»: se rechaza en la fila.
- «Desde» mayor que «hasta»: se acepta y el eje va en ese sentido.
- Variable que cambia qué juntas forman el bloque (orientación de una junta): se sigue la misma combinación de juntas; si deja de formarse, RF-10.
- Rango que sale del válido (buzamiento > 90°): se recorta al válido y se dice.
- Número de intervalos 1 o 10 000: se aceptan entre 1 y 1000 [NECESITA ACLARACIÓN: máximo].

## Fuera de alcance

- Sensibilidad de dos variables a la vez (superficies) y análisis inverso automático.
- Sensibilidad en probabilístico (probabilidad de rotura frente a un dato).
- Sensibilidad del diseño de banco (spec 013 barre el ángulo de cara).

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Los casos de Miller (1988), Priest (1993) y del tutorial 5 dentro de tolerancia.
- [ ] Demostración manual de una y varias variables en los dos idiomas y los dos temas.
- [ ] Lista UX marcada.

## Dudas abiertas

- [NECESITA ACLARACIÓN: ¿se analiza solo el bloque visto, como la referencia, o se ofrece también «el mínimo de todas las combinaciones» (la combinación crítica puede cambiar a lo largo del rango)?]
- [NECESITA ACLARACIÓN: con varias juntas en el modelo, la referencia nombra las variables por número de junta («Joint 3 Dip»); ¿se nombran también con su orientación para no confundirlas?]
- [NECESITA ACLARACIÓN: ¿se admiten como variables los datos del sostenimiento (espaciado de la malla, capacidad) y de las cargas? La referencia no los ofrece.]
