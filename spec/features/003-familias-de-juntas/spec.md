# Spec 003 — Familias de juntas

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
| C-002 Orientaciones y planos | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| C-005 Resistencia de juntas | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.1.0` o posterior |
| C-016a Editores comunes (parte a: orientaciones y propiedades de junta) | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (su parte a: orientaciones y propiedades de junta) (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.2.0` o posterior |
| S-001 Ventana, proyecto y esqueleto | este repositorio | **dura** | `001-ventana-proyecto-y-esqueleto` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-011 Importación de juntas | OGR-CoreBlock | blanda | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.3.0` o posterior |

La necesitan (dependencia dura): S-004, S-005, S-006.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Las juntas se dan una sola vez y cada rotura toma de ellas lo que necesita: la cuña, pares de
orientaciones; la plana y el vuelco, cada orientación por separado dentro de sus límites laterales.
Las juntas se agrupan en **familias**, cada una con varias orientaciones discretas y sus ajustes para
la plana y el vuelco; cada orientación lleva una **propiedad de junta** (resistencia y agua). El
programa analiza todas las combinaciones que forman bloque (un «análisis de combinaciones» dentro del
determinista y de cada muestra del probabilístico). Esta spec define las familias, las orientaciones,
la asignación de propiedades, la importación de juntas y qué combinaciones genera cada rotura.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 050–056 y
170–176; `03_dialogos_de_entrada.md`, «Define Joint Orientation» y «Define Joint Properties») y su
ayuda descargada (temas «Joint Orientations Overview», «Planar Analysis Settings», «Toppling
Analysis Settings», «Basal Joint Set», importación de juntas, «Joint Properties»). Los límites
laterales de 20° a 30° son empíricos (Goodman 1980; Hudson y Harrison 1997).

Depende de: spec 001 y 002; OGR-CoreBlock 002 (orientaciones), 005 (resistencia de juntas: modelos
y ondulación), 011 (importación de juntas) y 016 (editores comunes de juntas).

## Usuarios / actores

- Geotécnico con orientaciones medidas en campo o con los planos medios de sus familias.
- Las specs 004, 005 y 006, que reciben las combinaciones.

## Historias de usuario

- H1: Como geotécnico quiero dar varias familias, cada una con varias orientaciones, y que el programa pruebe todas las combinaciones que forman bloque.
- H2: Como geotécnico quiero asignar a cada orientación una propiedad de junta distinta.
- H3: Como geotécnico quiero excluir una familia del análisis sin borrarla, para comparar.
- H4: Como geotécnico quiero importar las orientaciones o los planos medios de un fichero de un programa de redes estereográficas.
- H5: Como geotécnico quiero saber cuántas combinaciones prueba cada rotura y por qué una orientación no da bloque.

## Requisitos funcionales (EARS)

Familias y orientaciones:

- **RF-1** (ubicuo): EL SISTEMA tendrá una lista de familias de juntas, cada una con nombre, color, la casilla «Include joint set in analysis» / «Incluir la familia en el análisis» y una tabla de orientaciones con buzamiento, dirección de buzamiento y propiedad de junta.
- **RF-2** (ubicuo): EL SISTEMA dará a cada familia los ajustes de plana —límites laterales de deslizamiento (por defecto 20°)— y de vuelco —espaciado (por defecto 2,4 m), límites laterales de vuelco (por defecto 30°) y propiedad de la base (por defecto la primera propiedad)—.
- **RF-3** (evento): CUANDO el usuario añada una familia, EL SISTEMA la creará con una orientación 40/180, la propiedad 1 y los ajustes por defecto, y con un color que no use otra familia.
- **RF-4** (ubicuo): EL SISTEMA ofrecerá en la tabla de orientaciones copiar, pegar (también desde una hoja de cálculo), añadir una fila, añadir varias filas, borrar las seleccionadas y asignar una propiedad a todas las seleccionadas.
- **RF-5** (no deseado): SI el usuario intenta excluir o borrar la última familia incluida, ENTONCES EL SISTEMA no lo hará y dirá que al menos una familia debe estar en el análisis.
- **RF-6** (estado): MIENTRAS la forma de cuña sea «junta basal» (spec 004), EL SISTEMA mostrará una familia «Junta basal» que no se puede borrar, excluir ni renombrar, con una orientación por defecto [NECESITA ACLARACIÓN: valor por defecto].
- **RF-7** (ubicuo): EL SISTEMA numerará las orientaciones de forma única en el proyecto («Junta 1», «Junta 2»…) y usará ese número en tablas, vistas, estereográfica e informe.

Propiedades de junta:

- **RF-8** (ubicuo): EL SISTEMA tendrá una lista de propiedades de junta con nombre y color, con añadir, borrar, copiar los valores a otra, mostrar solo las usadas y reordenar.
- **RF-9** (ubicuo): EL SISTEMA definirá la resistencia de cada propiedad con los modelos de OGR-CoreBlock 005 y sus valores por defecto: Mohr-Coulomb (c = 0 kPa, φ = 35°, resistencia a tracción 0 kPa), Barton-Bandis (JRC 10, JCS 30 000 kPa, φr 30°) y curva potencial (a 0,7, b 1, c 3 kPa, d 0 kPa), con ángulo de ondulación (por defecto 0°) y la fórmula del modelo visible junto al selector.
- **RF-10** (ubicuo): EL SISTEMA dará a cada propiedad la casilla «Apply groundwater» / «Aplicar agua subterránea» (marcada por defecto) y, con presión definida por junta, su presión (spec 007).
- **RF-11** (no deseado): SI el usuario borra una propiedad que usa alguna orientación o familia, ENTONCES EL SISTEMA dirá cuáles y pedirá la propiedad que la sustituye antes de borrarla.

Combinaciones de cada rotura:

- **RF-12** (estado): MIENTRAS haya una sola familia incluida, EL SISTEMA formará las cuñas con cada par de orientaciones distintas de esa familia (n·(n−1)/2 pares).
- **RF-13** (estado): MIENTRAS haya varias familias incluidas, EL SISTEMA formará las cuñas con cada par de orientaciones de familias distintas [NECESITA ACLARACIÓN: si también con los pares de una misma familia].
- **RF-14** (estado): MIENTRAS la forma de cuña sea «junta basal», EL SISTEMA añadirá a cada par cada orientación de la familia «Junta basal» como tercer plano.
- **RF-15** (ubicuo): EL SISTEMA probará como bloque plano cada orientación de una familia incluida cuya dirección de buzamiento esté a no más de los límites laterales de deslizamiento de su familia de la dirección de buzamiento de la cara del talud.
- **RF-16** (ubicuo): EL SISTEMA probará como juntas de vuelco cada orientación de una familia incluida cuya dirección de buzamiento esté a no más de los límites laterales de vuelco de su familia de la dirección opuesta a la de la cara del talud, con el espaciado y la propiedad de base de su familia.
- **RF-17** (ubicuo): EL SISTEMA dirá, para cada rotura, cuántas combinaciones probó, cuántas formaron bloque y, para cada orientación o par que no formó bloque, el motivo (fuera de los límites laterales, no aflora en la cara, no es removible según la teoría de bloques de Goodman y Shi 1985, recortado por la grieta…).

Importación:

- **RF-18** (evento): CUANDO el usuario importe un fichero de orientaciones con OGR-CoreBlock 011, EL SISTEMA permitirá elegir qué planos importar, conservar las familias del fichero como familias o volcarlo todo en una familia elegida, reemplazar o añadir a lo existente, importar los planos sin familia en una familia aparte y, con planos medios, la ponderación de Terzaghi (1965).
- **RF-19** (estado): MIENTRAS el análisis sea probabilístico, EL SISTEMA mostrará en la tabla las columnas de estadística de orientación de la spec 012 (buzamiento y dirección con distribución, o Fisher con desviación o K) y permitirá importar el plano medio y la K de Fisher.
- **RF-20** (ubicuo): EL SISTEMA guardará cada cambio de los diálogos de juntas como una sola entrada de deshacer, con nombre.

## Requisitos no funcionales

- Validación numérica: (a) número de bloques: el proyecto por defecto (una familia de 4 orientaciones)
  prueba 6 pares y forma una cuña (juntas 1 y 2), un plano (junta 3) y un vuelco (junta 4), captura
  001; (b) el tutorial 8 del programa de referencia (varias familias, en `../Referencias/Ejemplos/`)
  forma 6 cuñas con FS mínimo 0,7, 2 bloques planos con FS 0,7 y 2 de vuelco con FS 0,748; al excluir
  familias da 0,342 / 0,342 / 0,814 y 0,357 / 0,342 / 0,880 (los dos estados del tutorial); (c) el
  tutorial 2 (orientaciones importadas) da 0,408 / 0,421 / 0,838; (d) el tutorial 3 da tres cuñas,
  una por par (1-4, 1-3, 3-4). Tolerancia: mismo número de bloques y FS a ±0,001.
- Rendimiento: 20 orientaciones en una familia (190 pares) recalculan y redibujan en < 400 ms (B2).
- Idiomas: EN/ES; los modelos de resistencia con su nombre en los dos idiomas.

## UX

Reglas: B3 (orientaciones editables con flechas de paso, en un panel o tabla siempre a mano), B4
(el color de la familia se repite en la vista 3D, la estereográfica, la tabla y el informe), B6, B8
(desplegables de la rejilla que se abren con un clic; Escape no cierra el diálogo entero), B9.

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

- Dos orientaciones idénticas en un par: no forman cuña; se dice «juntas paralelas».
- Orientación con buzamiento 0° o 90°: válida; la plana con buzamiento ≥ el de la cara no aflora.
- Orientación justo en el límite lateral (20,0°): se incluye (límite cerrado) [NECESITA ACLARACIÓN].
- Familia vacía: no se permite dejar una familia sin orientaciones incluida en el análisis.
- Pegar desde una hoja de cálculo con comas decimales o columnas de más: se aceptan las dos primeras columnas numéricas y se dice lo descartado.
- 100 orientaciones en una familia (4950 pares): el cálculo pasa a segundo plano con progreso (B2).

## Fuera de alcance

- El análisis estadístico de familias (agrupar polos, conteos): es del programa de redes estereográficas; aquí se importan resultados.
- Persistencia y espaciado para formar cuñas de tamaño real (spec 013) y escalado (spec 015).
- Cómo se calcula el bloque de cada rotura (specs 004–006).

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Los recuentos y FS de los tutoriales 2, 3 y 8 y del proyecto por defecto dentro de tolerancia.
- [ ] Demostración manual de familias, propiedades e importación en los dos idiomas y los dos temas.
- [ ] Lista UX marcada.

## Dudas abiertas

- [NECESITA ACLARACIÓN: con varias familias, ¿la cuña combina también dos orientaciones de la misma familia? La ayuda de la referencia dice «una junta de cada familia con una de las otras»; el tutorial 8 permite comprobarlo.]
- [NECESITA ACLARACIÓN: ¿el límite lateral se compara con la dirección de buzamiento o con el polo (como dice la ayuda: «polos o vectores de buzamiento»)? Para el vuelco, ¿respecto a la dirección opuesta a la del talud?]
- [NECESITA ACLARACIÓN: orientación por defecto de la junta basal y propiedad que se le asigna.]
- [NECESITA ACLARACIÓN: ¿se admite también dar orientaciones por rumbo y buzamiento (regla de la mano derecha) además de buzamiento y dirección? OGR-CoreBlock 002 tendría el convenio.]
- [NECESITA ACLARACIÓN: qué formatos de importación entran en OGR-CoreBlock 011 (texto, CSV, los del programa de redes estereográficas de referencia sin nombrarlos).]
