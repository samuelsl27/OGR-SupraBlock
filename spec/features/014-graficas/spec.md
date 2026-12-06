# Spec 014 — Gráficas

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
| C-010 Distribuciones, muestreo y resultados probabilísticos | OGR-CoreBlock | **dura** | hecha en OGR-CoreBlock (roadmap «Hecho») **y** la etiqueta de OGR-CoreBlock que fija este repositorio es `v0.3.0` o posterior |
| S-011 Análisis de sensibilidad | este repositorio | **dura** | `011-analisis-de-sensibilidad` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-012 Análisis probabilístico | este repositorio | **dura** | `012-analisis-probabilistico` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| S-013 Persistencia y diseño de banco | este repositorio | **dura** | `013-persistencia-y-diseno-de-banco` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): ninguna todavía.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Los resultados de muchas combinaciones o de miles de muestras se entienden con gráficas: el
histograma del FS con la probabilidad de rotura, la dispersión del FS frente a un dato muestreado,
la distribución acumulada y las gráficas del diseño de banco frente al ángulo de cara. Esta spec
define las gráficas, cómo se abren (pestañas cerrables junto a las vistas), sus opciones, el
resaltado de datos por reglas, el ajuste de distribución y las salidas (copiar datos, copiar imagen,
exportar). También aloja la gráfica de sensibilidad de la spec 011. El ajuste de distribuciones es
de OGR-CoreBlock 010; las gráficas usan la pieza de gráficas de la suite.

Referencias: análisis de interfaz del programa de referencia (`../Referencias/`, capturas 156–164;
`04_resultados_y_salidas.md`, «Gráficas») y su ayuda descargada (temas «Histogram», «Scatter Plot»,
«Cumulative Plot», «Bench Design Results»).

Depende de: specs 010, 011, 012 y 013; OGR-CoreBlock 010.

## Usuarios / actores

- Geotécnico que interpreta un probabilístico o un barrido y prepara figuras para un informe.

## Historias de usuario

- H1: Como geotécnico quiero el histograma del FS de la cuña con la probabilidad de rotura y la distribución que mejor se ajusta.
- H2: Como geotécnico quiero ver el FS frente a la fricción muestreada y resaltar los bloques con FS < 1.
- H3: Como ingeniero de minas quiero las gráficas de banco frente al ángulo de cara para elegir el diseño.
- H4: Como usuario quiero copiar los datos y la imagen de cualquier gráfica.

## Requisitos funcionales (EARS)

Comunes:

- **RF-1** (ubicuo): EL SISTEMA abrirá cada gráfica en una pestaña cerrable con la rotura en el título («Histograma (cuña)»), no modal, junto a las vistas.
- **RF-2** (ubicuo): EL SISTEMA dará a cada gráfica un panel de opciones con leyenda, etiquetas, marcadores y su tamaño, rejilla, datos al pasar el ratón y paleta, y ejes con mínimo y máximo, escala logarítmica, inversión e intercambio.
- **RF-3** (ubicuo): EL SISTEMA ofrecerá en cada gráfica cambiar los datos (reabre su diálogo), copiar los datos como tabla, copiar la imagen, exportar datos a CSV y a Excel (fichero, sin abrir otra aplicación), encuadrar todo y cerrar.
- **RF-4** (ubicuo): EL SISTEMA ofrecerá en el histograma y en la dispersión el resaltado de datos con reglas (variable, operador <, ≤, >, ≥ o rango, valor), con los datos resaltados en otro color, su leyenda y la regla escrita en la gráfica.
- **RF-5** (ubicuo): EL SISTEMA tomará los datos de las muestras del conjunto de resultados con el filtro de resultados aplicado (spec 010) y lo dirá en una nota al pie de la gráfica.
- **RF-6** (ubicuo): EL SISTEMA no dibujará los bloques infinitamente estables como un FS numérico: el histograma y la acumulada dirán en la nota al pie cuántos son y su proporción, y las estadísticas serán las de los FS finitos (spec 012).

Histograma, dispersión y acumulada:

- **RF-7** (ubicuo): EL SISTEMA tendrá el histograma con la rotura, la variable (FS y cualquier dato o resultado de bloque de las specs 004–006 y de las variables muestreadas), el número de intervalos (por defecto 30), la frecuencia relativa y el ajuste de la mejor distribución con un filtro de distribuciones candidatas.
- **RF-8** (ubicuo): EL SISTEMA escribirá al pie del histograma las estadísticas de la muestra (media, desviación, mínimo, máximo), las del ajuste si se dibuja (distribución y parámetros), y, si la variable es el FS, la probabilidad de rotura, la de deslizamiento y el índice de fiabilidad.
- **RF-9** (opcional): DONDE la variable sea un dato con distribución, EL SISTEMA permitirá superponer su distribución de entrada al histograma.
- **RF-10** (ubicuo): EL SISTEMA tendrá la dispersión con la rotura, la variable horizontal y la vertical, la recta de regresión opcional y el coeficiente de correlación y los parámetros de la recta (ordenada y pendiente) escritos en la gráfica.
- **RF-11** (estado): MIENTRAS el análisis sea probabilístico, EL SISTEMA ofrecerá la acumulada con la rotura, la variable y el número de intervalos, con las estadísticas al pie; en determinista la dejará gris con su motivo.
- **RF-12** (ubicuo): EL SISTEMA permitirá histogramas y dispersión también en determinista, sobre las combinaciones.

Diseño de banco:

- **RF-13** (estado): MIENTRAS haya resultados de diseño de banco (spec 013), EL SISTEMA ofrecerá frente al ángulo de cara las gráficas de probabilidad total de rotura, probabilidad total de deslizamiento, frecuencia normalizada de bloques que fallan, volumen medio y volumen medio acumulado de los que fallan y anchura mínima de berma; y por celda de retroexcavación, probabilidad de ocurrencia, ocurrencia acumulada, probabilidad de deslizamiento y probabilidad de rotura, una curva por ángulo.
- **RF-14** (ubicuo): EL SISTEMA marcará en la gráfica de anchura mínima de berma la anchura de berma dada y el umbral de diseño usado.

Sensibilidad:

- **RF-15** (ubicuo): EL SISTEMA dibujará la gráfica de sensibilidad de la spec 011 con las mismas acciones y opciones que las demás.

## Requisitos no funcionales

- Validación numérica: (a) las estadísticas al pie coinciden con las calculadas directamente sobre
  los datos exportados (identidad, 1e-9); (b) el ajuste de distribución se valida en OGR-CoreBlock 010;
  (c) histograma del FS de la cuña del tutorial 6 (captura 162): con el tope de FS = 100 activado
  como opción (spec 012, RF-14), media 1,3523 ± tolerancia estadística, desviación 4,3512,
  probabilidad de deslizamiento 0,6304 y probabilidad de rotura 0,3433; sin tope, las estadísticas de
  los FS finitos y el número de infinitos; (d) gráfica de banco del tutorial 6 (captura 164) como en
  la spec 013; (e) regresión: pendiente, ordenada y coeficiente de correlación contra un cálculo de
  mínimos cuadrados a mano en un caso de 5 puntos.
- Rendimiento: histograma de 30 000 valores en < 300 ms; dispersión de 30 000 puntos en < 500 ms.
- Idiomas: títulos, ejes, notas y leyendas en EN/ES; números con el separador del idioma; la
  exportación usa punto decimal y cabeceras con unidades.

## UX

Reglas: B4 (colores de rotura y de estado iguales que en las vistas), B5 (el FS de diseño y la
probabilidad marcados), B6 (RF-11), B11 (RF-6), B12. GoodUI: acciones a mano en la barra de la
pestaña; Humane by Design: la gráfica no bloquea la ventana.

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

Lista de OGR-GUI que aplica: Diálogo (de cada gráfica), Acción y entrada de menú, Barra de estado,
leyenda, gráfico (color nunca solo, gráfico no modal), Texto.

## Casos límite

- Variable constante (sin distribución): histograma de una barra y aviso; el ajuste no se ofrece.
- Variable con valores no aplicables en algunas filas (fuerza en la junta basal sin junta basal): se excluyen y la nota dice cuántos.
- Escala logarítmica con valores ≤ 0: se desactiva para ese eje con su motivo.
- El modelo cambia con una gráfica abierta: la gráfica se recalcula con los datos nuevos o dice que está desfasada.
- Resaltado que no selecciona ningún dato: se dice en la leyenda.

## Fuera de alcance

- Gráficas 3D y de contornos de resultados.
- Editar la gráfica como dibujo (anotaciones libres).
- Abrir una hoja de cálculo externa con la gráfica copiada.

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Los casos de la validación dentro de su tolerancia.
- [ ] Demostración manual de cada tipo de gráfica, con resaltado, ajuste y copiar, en los dos idiomas y los dos temas.
- [ ] Lista UX marcada.

## Dudas abiertas

- [NECESITA ACLARACIÓN: ¿la exportación «a Excel» escribe un fichero .xlsx (requiere una dependencia con licencia compatible) o basta con CSV?]
- [NECESITA ACLARACIÓN: en el histograma de un probabilístico con infinitamente estables, ¿se añade una barra aparte «∞» a la derecha o solo la nota al pie?]
- [NECESITA ACLARACIÓN: ¿qué lista de distribuciones candidatas usa el ajuste y con qué criterio (verosimilitud, Kolmogorov-Smirnov, chi cuadrado)? Debe decidirse en OGR-CoreBlock 010.]
