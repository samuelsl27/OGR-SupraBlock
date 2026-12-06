# Spec 013 — Persistencia y diseño de banco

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

Fase 6 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| S-012 Análisis probabilístico | este repositorio | **dura** | `012-analisis-probabilistico` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): S-014.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Por defecto cada bloque se construye con juntas infinitas y tamaño máximo, lo que exagera la
probabilidad de rotura: en un talud real las juntas tienen longitud finita y los bloques que más
ocurren son pequeños. El **análisis de persistencia** da a cada junta una longitud aleatoria
(persistencia o longitud de traza) y decide, muestra a muestra, si el bloque puede formarse o hasta
qué tamaño. El **diseño de banco** repite el probabilístico para una serie de ángulos de cara de
banco y da, para cada ángulo, la probabilidad de rotura, la frecuencia de bloques que fallan, su
volumen, la anchura mínima de berma que retiene el material caído y la probabilidad por celda de
retroexcavación, para elegir el ángulo más empinado que deja bermas suficientes (enfoque «gestionado»)
o para un análisis cuantitativo del riesgo.

Fuentes científicas: el análisis de frecuencia acumulada para bancos de Carvalho (2002) [NECESITA
ACLARACIÓN: año], la anchura de derrame de Gibson, de Bruyn y Walker (2006), la selección del ángulo
óptimo con cuñas distribuidas uniformemente de Langford, Corkum y Curran (2014), y Miller (1983) y
Miller, Girard y McHugh (2000) para la estabilidad de bancos y bermas de retención. Teoría: los
manuales «persistencia y diseño de banco» de los programas de referencia de cuña y de rotura plana y
los artículos descargados (`../Referencias/Bibliografia/`). Interfaz: análisis del programa de
referencia (`../Referencias/`, capturas 152, 155, 163, 164) y su ayuda (temas «Persistence Analysis»,
«Bench Design», «Bench Design Results» y tutorial 6).

Depende de: specs 002–006, 012 y 015 (el escalado no se combina con la persistencia); la spec 014
dibuja sus gráficas.

## Usuarios / actores

- Ingeniero de minas que diseña bancos de una corta.
- Geotécnico que quiere una probabilidad de rotura realista con juntas de longitud finita.

## Historias de usuario

- H1: Como ingeniero de minas quiero dar la persistencia media de cada junta con su distribución y obtener una probabilidad de rotura con bloques de tamaño realista.
- H2: Como ingeniero de minas quiero barrer el ángulo de cara de banco de 45° a 90° y ver la probabilidad de rotura y la anchura mínima de berma de cada ángulo.
- H3: Como ingeniero de minas quiero la probabilidad de que falle un bloque de cada retroexcavación, para un análisis cuantitativo del riesgo.

## Requisitos funcionales (EARS)

Persistencia:

- **RF-1** (estado): MIENTRAS el análisis sea probabilístico, EL SISTEMA ofrecerá «Persistence analysis» / «Análisis de persistencia»; en determinista la dejará gris diciendo «Solo en análisis probabilístico».
- **RF-2** (ubicuo): EL SISTEMA definirá la longitud de junta como persistencia (la mayor dimensión del bloque medida sobre el plano de deslizamiento) o como longitud de traza (la expuesta en la cara del talud o en la superior), y el espaciado como grande o pequeño (ubicuo).
- **RF-3** (ubicuo): EL SISTEMA permitirá dar a la junta 1 y a la junta 2 de cada bloque su persistencia o traza con distribución (por defecto media 25 m); una junta sin marcar es infinita.
- **RF-4** (opcional): DONDE el espaciado sea grande, EL SISTEMA situará al azar, con distribución uniforme entre el pie y la cresta, el punto donde las dos juntas se cortan en la cara, construirá el bloque desde ese punto y lo dará por no formado si sus dimensiones superan la persistencia muestreada (cota inferior de la probabilidad de rotura).
- **RF-5** (opcional): DONDE el espaciado sea pequeño, EL SISTEMA reducirá el bloque hasta que cumpla la persistencia muestreada, de modo que casi siempre se forma (cota superior).
- **RF-6** (no deseado): SI hay grieta de tracción, junta basal o escalado de bloques activos, ENTONCES EL SISTEMA no permitirá la persistencia y dirá cuál de ellos lo impide.

Diseño de banco:

- **RF-7** (estado): MIENTRAS el análisis sea probabilístico, EL SISTEMA ofrecerá «Bench design» / «Diseño de banco» para las roturas activas, con la persistencia de RF-2 a RF-5 en el mismo diálogo.
- **RF-8** (ubicuo): EL SISTEMA pedirá anchura de berma fija (por defecto 7 m) o ángulo entre rampas fijo (65°), número de celdas de retroexcavación (20), ángulos de cara de banco mínimo, máximo e intervalo (45°, 90°, 5°) y umbral de diseño (80 %).
- **RF-9** (ubicuo): EL SISTEMA repetirá el probabilístico para cada ángulo de cara (con ese ángulo fijo, sin distribución en el buzamiento de la cara) y asignará cada bloque válido a una celda según su retroexcavación.
- **RF-10** (ubicuo): EL SISTEMA calculará para cada ángulo: probabilidad total de rotura (bloques válidos con FS < 1 / muestras), probabilidad total de deslizamiento, frecuencia normalizada de bloques que fallan (respecto al número a 90°), volumen medio y volumen medio acumulado de los que fallan, y anchura mínima de berma.
- **RF-11** (ubicuo): EL SISTEMA calculará la anchura mínima de berma de cada ángulo con la retroexcavación y la anchura de derrame de cada bloque que falla (Gibson et al. 2006, con coeficiente de esponjamiento 1,5 y ángulo de reposo 38° por defecto), tomando de cada distribución acumulada el valor del umbral de diseño.
- **RF-12** (ubicuo): EL SISTEMA calculará para cada celda y ángulo la probabilidad de ocurrencia (bloques válidos en la celda / muestras) y su acumulada; y con un segundo análisis separado, de espaciado grande y juntas infinitas, la probabilidad de deslizamiento de la celda (que fallan / válidos en la celda) y la de rotura de la celda (ocurrencia × deslizamiento).
- **RF-13** (ubicuo): EL SISTEMA dirá en los resultados que el segundo análisis es independiente del primero y con qué juntas se hizo.
- **RF-14** (no deseado): SI una celda tiene menos bloques válidos que un mínimo, ENTONCES EL SISTEMA marcará su probabilidad de deslizamiento como poco fiable en vez de darla sin aviso [NECESITA ACLARACIÓN: mínimo].
- **RF-15** (estado): MIENTRAS el diseño de banco esté activo, EL SISTEMA quitará la distribución del buzamiento de la cara, avisando, y permitirá deshacerlo.
- **RF-16** (estado): MIENTRAS calcule, EL SISTEMA lo hará en segundo plano con progreso por ángulo y Cancelar.

## Requisitos no funcionales

- Validación numérica: (a) tutorial 6 del programa de referencia (en `../Referencias/Ejemplos/`;
  500 muestras de Montecarlo; persistencia exponencial de media 40 m entre 20 y 80 m): probabilidad
  total de rotura de la cuña frente al ángulo 45° → 0,06, 60° → 0,32, 90° → 0,39 (captura 164), con
  tolerancia estadística de ±3 errores estándar binomiales; retroexcavación más probable de la cuña:
  0 m hasta 55°, 1,8 m a 60°, 4,4 m a 65°, 6,6 m a 70° y 7,0 m de 75° a 90°; (b) identidades: con
  persistencia infinita y espaciado grande, la probabilidad coincide con la del probabilístico sin
  persistencia; con un solo ángulo, el diseño de banco coincide con el probabilístico de ese ángulo;
  (c) anchura de derrame de un bloque contra el cálculo a mano con las ecuaciones de Gibson et al.
  (2006); (d) curvas de Langford, Corkum y Curran (2014) para su caso de cuñas uniformes, lectura
  gráfica ±0,03.
- Rendimiento: 10 ángulos × 500 muestras × 3 roturas en < 60 s [NECESITA ACLARACIÓN: objetivo].

## UX

Reglas: B2 (segundo plano con Cancelar), B5, B6 (RF-1, RF-6), B11 (se dice que el espaciado grande es
cota inferior y el pequeño cota superior), B12.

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

Lista de OGR-GUI que aplica: Diálogo, Acción y entrada de menú, Proceso largo, Texto.

## Casos límite

- Persistencia media mayor que cualquier bloque posible: equivale a juntas infinitas.
- Ángulo de cara menor que el buzamiento de todas las juntas: ningún bloque plano aflora; probabilidad 0 en ese ángulo.
- Intervalo que no divide el rango: se incluye el máximo.
- Umbral de diseño 100 %: la anchura mínima es la del bloque más desfavorable.
- Ángulo entre rampas fijo incompatible con la altura de banco y la berma: se dice y no se calcula ese ángulo.
- Vuelco en el diseño de banco: su probabilidad apenas cambia con el ángulo (tutorial 6); se calcula igual.

## Fuera de alcance

- Persistencia en determinista (el escalado de la spec 015 es la herramienta determinista).
- Redes de fracturas discretas (DFN) y análisis de la corta entera.
- Diseño económico (coste de limpieza frente a ángulo).

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Los casos (a)–(d) de la validación dentro de su tolerancia.
- [ ] Demostración manual de persistencia y diseño de banco con sus gráficas en los dos idiomas y los dos temas.
- [ ] Lista UX marcada.

## Dudas abiertas

- [NECESITA ACLARACIÓN: año del artículo de Carvalho («Slope stability analysis for open pits»): la teoría descargada lo cita como 2012 y su dirección es de 2002.]
- [NECESITA ACLARACIÓN: en la rotura plana, la anchura de derrame se estima en 2D con una aproximación propia del manual de la referencia de rotura plana; ¿se adopta, citando a Gibson et al. (2006), o se usa la 3D también en la plana?]
- [NECESITA ACLARACIÓN: ¿qué es «junta 1» y «junta 2» en la plana (plano y despegue lateral) y en el vuelco a efectos de persistencia?]
- [NECESITA ACLARACIÓN: ¿se exponen el coeficiente de esponjamiento y el ángulo de reposo como datos (la referencia los fija en 1,5 y 38°)? Por la regla 7, si se exponen deben mover el número.]
- [NECESITA ACLARACIÓN: mínimo de bloques por celda para dar fiable la probabilidad de deslizamiento.]
