# Spec 015 — Filtro de modos y escala de bloques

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
| C-013 Escalado de bloques | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.2.0` o posterior |
| S-004 Rotura en cuña | este repositorio | **dura** | `004-rotura-en-cuna` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-005 Rotura plana | este repositorio | **dura** | `005-rotura-plana` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): ninguna todavía.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Dos herramientas de análisis cambian **qué bloques cuentan** y **de qué tamaño son**:

- El **filtro de modos de rotura** excluye de los resultados los bloques de cuña y planos con un
  modo concreto (deslizar por las dos juntas, solo por una, infinitamente estables, que deslizan
  talud arriba, que pierden contacto con las juntas). Los excluidos pasan a ser «inválidos»: cambian
  la probabilidad de rotura, las gráficas y las exportaciones. Sirve, por ejemplo, para saber la
  probabilidad de deslizar solo por la junta 1. Es distinto del filtro de resultados de la spec 010,
  que solo oculta filas y no cambia la probabilidad.
- El **escalado de bloques** reduce el bloque máximo a lo observado en campo (longitud de traza,
  persistencia, longitud del plano, volumen o peso). El cálculo del escalado de un poliedro es de
  OGR-CoreBlock 013; aquí se define qué parámetros ofrece cada rotura y cómo se combinan.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 122 y 123;
`03_dialogos_de_entrada.md`, «Análisis complementarios») y su ayuda descargada (temas «Failure Mode
Filter», «Scale Block», «Program Assumptions»).

Depende de: specs 004, 005, 010 y 012; OGR-CoreBlock 006 (modos) y 013 (escalado). La spec 013
(persistencia) excluye el escalado.

## Usuarios / actores

- Geotécnico que ajusta el tamaño de los bloques a las trazas medidas o estudia un modo concreto.

## Historias de usuario

- H1: Como geotécnico quiero excluir las cuñas que se separan de las juntas o que deslizan talud arriba, porque no son físicas en mi talud.
- H2: Como geotécnico quiero la probabilidad de deslizar solo por la junta 1.
- H3: Como geotécnico quiero limitar la cuña a la traza de 10 m que veo en la cara.
- H4: Como geotécnico quiero limitar el bloque plano a un volumen máximo observado.

## Requisitos funcionales (EARS)

Filtro de modos:

- **RF-1** (ubicuo): EL SISTEMA tendrá «Failure mode filter» / «Filtro de modos de rotura», para cuña y plana, con la casilla «Aplicar el filtro» y las opciones (todas marcadas por defecto): deslizar por las dos juntas, deslizar solo por la junta 1, deslizar solo por la junta 2, admitir bloques infinitamente estables, admitir bloques que se mueven talud arriba y admitir bloques que pierden contacto con las juntas.
- **RF-2** (estado): MIENTRAS el filtro esté aplicado, EL SISTEMA marcará como inválido todo bloque cuyo modo esté desmarcado y lo tratará como no formado en la tabla, las vistas, la probabilidad de rotura (spec 012), las gráficas y las exportaciones.
- **RF-3** (ubicuo): EL SISTEMA dirá en la barra de estado y en el informe que hay un filtro de modos aplicado y qué excluye.
- **RF-4** (ubicuo): EL SISTEMA mostrará los bloques inválidos por el filtro en la tabla solo si el usuario lo pide, con el modo que los excluye.
- **RF-5** (no deseado): SI el filtro excluye todos los bloques de una rotura, ENTONCES EL SISTEMA dirá en su vista «El filtro de modos excluye todos los bloques», distinto de «No se forma ningún bloque».
- **RF-6** (ubicuo): EL SISTEMA no aplicará el filtro de modos al vuelco y lo dirá en el diálogo.

Escalado:

- **RF-7** (ubicuo): EL SISTEMA tendrá «Scale block» / «Escalar bloque» para la rotura de la vista activa (cuña o plana), con una tabla de parámetros con casilla, valor actual del bloque visto y valor de escala.
- **RF-8** (ubicuo): EL SISTEMA ofrecerá en la cuña: longitud de traza de la junta 1 y de la junta 2 (la mayor de la cara del talud y la superior), persistencia máxima de la junta 1 y de la junta 2 (la mayor distancia entre dos puntos de su cara en el bloque), persistencia de la grieta, volumen y peso.
- **RF-9** (ubicuo): EL SISTEMA ofrecerá en la plana: persistencia del plano de deslizamiento, persistencia de la grieta, volumen y peso.
- **RF-10** (ubicuo): EL SISTEMA escalará cada bloque con OGR-CoreBlock 013 hasta cumplir el parámetro marcado; con varios marcados, aplicará el que da el bloque de menor peso y lo dirá en el detalle del bloque.
- **RF-11** (ubicuo): EL SISTEMA no agrandará un bloque: si ya cumple el límite, no cambia.
- **RF-12** (ubicuo): EL SISTEMA aplicará el escalado a cada bloque de cada combinación y, en probabilístico, a cada muestra, cada uno con el parámetro que le da el menor peso.
- **RF-13** (evento): CUANDO el usuario pulse «Maximize» / «Bloque máximo», EL SISTEMA quitará el escalado y volverá al bloque máximo.
- **RF-14** (no deseado): SI el análisis de persistencia (spec 013) está activo, ENTONCES EL SISTEMA dejará gris el escalado diciendo por qué, y viceversa.
- **RF-15** (ubicuo): EL SISTEMA dirá en el detalle de cada bloque escalado el parámetro aplicado y el factor de escala, y en el informe los límites usados.

## Requisitos no funcionales

- Validación numérica: (a) escalar al valor actual no cambia el bloque (identidad); (b) un tetraedro
  escalado por volumen cumple V = V0·s³ y su FS sin cohesión ni agua no cambia (solo cambia con c y
  con fuerzas no proporcionales al volumen), comprobación con Hoek y Bray (1981); (c) Priest (1993),
  segundo ejemplo de cuña: volumen 81,74 m³ equivalente a altura de cuña 6,8471 m y FS 0,849
  (problema de cuña n.º 7 del manual de verificación, `../Referencias/Ejemplos/`); (d) el bloque plano
  del proyecto por defecto tiene persistencia máxima del plano 27,67 m, volumen 555,5 m³ y peso
  14 443,1 kN (captura 122); (e) filtro de modos: en un probabilístico, los bloques generados con
  filtro son los mismos que sin él, válidos más inválidos suman los generados, y los que fallan
  deslizando solo por la junta 1, solo por la 2 y por las dos suman los que fallan por deslizamiento
  sin filtro (identidades sobre los recuentos de la spec 012).
- Rendimiento: aplicar el filtro o el escalado en determinista cumple los 400 ms de B2.

## UX

Reglas: B5, B6 (RF-6, RF-14), B9 (filtro y escalado se deshacen), B11 (la casilla de infinitamente
estables explica qué cambia en las estadísticas).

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

- Escala de volumen 0: se rechaza.
- Escala por traza de una junta que no aflora en ninguna cara (cuña de encaje): ese parámetro no aplica al bloque y se dice.
- Peso como límite con peso específico aleatorio: el escalado se hace por muestra.
- Filtro aplicado con todas las casillas marcadas: no cambia nada y no se marca como aplicado.
- Grieta de tracción sin persistencia (no hay grieta): la fila se deja gris.

## Fuera de alcance

- Persistencia aleatoria (spec 013).
- Filtro de modos en el vuelco (la referencia no lo tiene; ver duda).
- El filtro de resultados que solo oculta filas (spec 010).

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Los casos (a)–(e) de la validación dentro de tolerancia.
- [ ] Demostración manual de filtro y escalado en los dos idiomas y los dos temas.
- [ ] Lista UX marcada.

## Dudas abiertas

- [NECESITA ACLARACIÓN: ¿se quiere un filtro de modos para el vuelco (excluir órdenes de bloques que deslizan, por ejemplo)?]
- [NECESITA ACLARACIÓN: en la referencia, el volumen y el peso de escala se piden «por unidad de peso específico»; ¿el peso se da en kN y se convierte, o se escala solo por volumen?]
- [NECESITA ACLARACIÓN: ¿los valores de escala son globales (para todos los bloques) o por combinación? La referencia los muestra con el valor actual del bloque visto pero los aplica a todos.]
- [NECESITA ACLARACIÓN: en la plana, ¿la escala por persistencia del plano reduce la longitud a lo largo del talud, la altura del bloque o las dos en proporción?]
