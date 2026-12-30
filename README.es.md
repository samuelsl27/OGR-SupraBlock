<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

<div align="center">

# OGR SupraBlock

### de la suite **OpenGeoRock**

**Software geotécnico de código abierto, hecho a la vista.**

Estabilidad de taludes rocosos frente a rotura **plana**, en **cuña** y por
**vuelco**, calculadas a la vez sobre un único modelo del talud y de sus
familias de juntas, con agua, cargas, sismo, sostenimiento y análisis de
sensibilidad, probabilístico, de persistencia y de diseño de banco. Escrito en
Python, legible, probado y libre.

[![estado](https://img.shields.io/badge/versi%C3%B3n-0.1.1-orange)](#dónde-es-fiable-y-dónde-todavía-no)
[![tests](https://img.shields.io/badge/tests-1897%20pasan-brightgreen)](#tests)
[![specs](https://img.shields.io/badge/specs-20%20de%2021%20hechas-blue)](#cómo-se-construye)
[![validación](https://img.shields.io/badge/FS%20publicados-164%20de%20164-brightgreen)](#validación)
[![licencia](https://img.shields.io/badge/licencia-AGPL--3.0--or--later-blue)](LICENSE)
[![python](https://img.shields.io/badge/python-3.11%2B-informational)](#desde-el-código-fuente)

[English](README.md) · **Español**

[opengeorock.org](https://opengeorock.org) ·
[Qué hace](#qué-hace-ogr-suprablock) ·
[Validación](#validación) ·
[Fiabilidad](#dónde-es-fiable-y-dónde-todavía-no) ·
[Descargar](#descarga) ·
[Desde el código](#desde-el-código-fuente) ·
[Tests](#tests) ·
[Licencia](#licencia)

<img src="docs/images/all-analyses-es.png" alt="La pestaña «Todos los análisis» de un talud de cantera: la cuña crítica (FS 1,249), el bloque plano (FS 1,117) y las columnas de vuelco (FS 0,705) del mismo talud y las mismas juntas, lado a lado en 3D, con la tabla de juntas a la derecha y los resultados de la cuña debajo" width="900">

</div>

---

## Por qué existe

Casi todos los programas de los que depende un ingeniero geotécnico son
cerrados, caros y opacos: una caja negra en el centro de decisiones sobre
canteras, cortas, desmontes y presas. Cuando una cuña sale con un factor de
seguridad de 1,3, no hay forma de leer *por qué*.

OpenGeoRock rehace esas herramientas a la vista: un núcleo de cálculo en
Python, una interfaz de escritorio y una batería de tests que cualquiera puede
revisar. Los resultados se comprueban en lugar de creerse.

**OGR SupraBlock** es el programa de taludes rocosos de la familia de bloques
de la suite. Las tres roturas cinemáticas de un talud rocoso diaclasado se
suelen calcular en tres programas distintos; aquí se calculan **a la vez sobre
el mismo modelo**: una geometría del talud, una tabla de familias de juntas,
una condición de agua, unas cargas y un sostenimiento alimentan el bloque
plano, todas las cuñas y las columnas de vuelco, y la ventana enseña los tres
factores de seguridad lado a lado. Cada cálculo se contrasta con un caso
publicado, una solución cerrada o un caso de verificación, nunca con una
instantánea de lo que imprime hoy el código.

---

## Qué hace OGR SupraBlock

### El talud

- **Cara del talud** (buzamiento, dirección de buzamiento, altura, en
  extraplomo o no, longitud dada o automática), **cara superior** (ascendente o
  cayendo hacia atrás, ancho de berma dado o automático), la **inclinación
  general de la base** de las columnas de vuelco y una **grieta de tracción**
  opcional (orientación y distancia a la cresta, o la **grieta crítica**:
  *Análisis → Grieta crítica…* busca la distancia que da el menor factor de
  seguridad).
- Peso específico de la roca y, para el vuelco por flexión, la resistencia de
  la roca intacta (rozamiento, cohesión, resistencia a tracción).
- **Unidades**: seis sistemas, métricos con kPa, MPa o toneladas e imperiales
  con tons, ksf o psf; el proyecto guarda los valores en SI y los enseña en sus
  unidades.
- **Factor de seguridad de diseño** y **normas de diseño**: Eurocódigo 7
  (DA1-C1, DA1-C2, DA2, DA3), BS 8006-1:2010 (taludes reforzados) y
  coeficientes parciales del usuario, cada uno con el texto de lo que
  multiplica.

### Juntas

- Una tabla de **familias de juntas**, cada una con sus orientaciones, su
  color y las opciones de cada rotura (límites laterales de la plana y del
  vuelco, espaciado de las columnas de vuelco y la propiedad de su base), y una
  **familia basal** opcional para las cuñas que se apoyan en un tercer plano.
- **Propiedades de junta**: Mohr-Coulomb, Barton-Bandis (con el tope de 70°) y
  curva potencial, ondulación y agua.
- Cada par de juntas se prueba como cuña y cada junta dentro de sus límites
  laterales como bloque plano y como familia de vuelco; lo que no se prueba
  dice por qué.
- Con varias familias, un resultado nombra cada junta por su familia y su número
  en ella («Set 4: Junta 44»), como el panel de juntas.
- **Modelos de ejemplo** (*Archivo → «Abrir ejemplo»*): siete casos publicados de
  las tres roturas, uno de ellos probabilístico, con su resultado publicado y su
  fuente en el resumen del proyecto.
- **Importación** de juntas de una tabla CSV (buzamiento y dirección, rumbo y
  buzamiento, o el polo) o de un programa de redes estereográficas: sus
  proyectos de las versiones 7 y 8 y el archivo de resultados de la versión 9,
  contando polos, familias y planos repetidos y diciendo qué deja fuera.

<img src="docs/images/stereonet-es.png" alt="La pestaña de la estereográfica: círculos máximos de la cara del talud, la cara superior y las cuatro juntas, las direcciones de deslizamiento de la cuña y del bloque plano, los límites laterales de la plana y del vuelco, las roturas marcadas en rojo y una leyenda con cada plano y su resultado" width="860">

### Rotura en cuña

Cuñas tetraédricas y cuñas sobre una **junta basal** (pentaédricas, con o sin
cuñas de zócalo), con o sin grieta de tracción, berma y longitud del talud.
Con junta basal, un par de juntas puede formar varias cuñas: el programa las da
todas, cada una con su código de bloque y su forma, y la crítica es la de menor
factor de seguridad.
Para cada cuña: factor de seguridad, modo de rotura (deslizamiento sobre una
junta, sobre las dos, caída), volumen, peso, áreas y fuerzas normales de cada
cara, fuerzas motora y resistente y la **presión de sostenimiento necesaria**
para el factor de seguridad de diseño.

<img src="docs/images/wedge-es.png" alt="La pestaña Cuña de un talud de 25 m con agua al 50 % y una malla de bulones: la cuña en 3D con sus bulones y la sección 2D con los bulones, la fuerza del agua, la fuerza motora, el peso y las cotas (FS 0,953 para un FS de diseño de 1,5)" width="860">

### Rotura plana

Bloques planos por metro o de longitud dada, con grieta de tracción (dada o
crítica), persistencia y la elección de buzamiento real o aparente. Los mismos
resultados que en la cuña, más la altura del bloque y el diagrama de fuerzas
en sección.

<img src="docs/images/planar-es.png" alt="La pestaña Plana: un talud de 30 m a 60° que desliza sobre un plano de estratificación a 35° con una grieta de tracción a 6 m de la cresta, agua al 60 % y un coeficiente sísmico de 0,1; la sección 2D enseña el agua, el sismo, la fuerza motora y el peso (FS 0,613)" width="860">

### Rotura por vuelco

- **Vuelco de bloques** por el método de equilibrio límite de Goodman y Bray
  (1976), con sus extensiones para cohesión y tracción en las juntas y en la
  base, resistencia no lineal (Barton-Bandis, curva potencial), agua, cargas,
  sismo y bulones; los bloques se generan por áreas iguales o como lo hacen
  Goodman y Bray.
- **Vuelco por flexión de bloques** (ver las
  [notas de fiabilidad](#dónde-es-fiable-y-dónde-todavía-no)).
- La ventana **Detalle de los bloques de vuelco** da, bloque a bloque desde el
  pie, el tipo, el modo, las fuerzas que impiden el vuelco y el deslizamiento,
  la fuerza transmitida, la altura del empuje y las fuerzas normal y cortante
  en la base, y dice qué bloque falla, en qué modo y por qué cuando el
  resultado llega al límite inferior.

<img src="docs/images/toppling-es.png" alt="La pestaña Vuelco: columnas de vuelco en 3D sobre la base general y la sección 2D con cada bloque, la altura del talud, el ancho de berma, el espaciado de los bloques y la inclinación de la base (FS 0,772)" width="860">

<img src="docs/images/toppling-blocks-es.png" alt="La ventana Detalle de los bloques de vuelco: una fila por bloque desde el pie con su altura, área, peso, factor de seguridad, modo (pie que desliza, grupo que vuelca) y las fuerzas entre bloques" width="860">

### Agua

Seco, **nivel freático por cota**, una **superficie freática** dibujada en la
sección 2D, **presión dada** por propiedad de junta, **por llenado** (cuña y
plana), agua embalsada delante de la cara y agua en la grieta de tracción, con
su peso específico y el coeficiente de presión intersticial donde se aplica. El
agua embalsada solo empuja sobre las caras o, si son permeables, **entra también
por las juntas** de la cuña y de la rotura plana; la sección 2D dibuja entonces
su superficie libre y la presión sobre el plano.
Los contornos de presión se pueden dibujar sobre las caras de los bloques.

### Cargas y sostenimiento

- **Cargas**: presión sobre la cara del talud o la cara superior, **cargas
  puntuales**, **sismo** (coeficientes horizontal y vertical, por dirección e
  inmersión o como vector) y el punto de aplicación de las fuerzas en el
  vuelco.
- **Sostenimiento**: mallas de bulones en la cara del talud o la superior
  y bulones sueltos, colocados tecleando dos distancias o con un clic en 3D
  (un doble clic en un bulón abre sus datos),
  **gunita** y **siete tipos de bulón** (fuerza simple, de anclaje mecánico,
  barra cementada, cable, split set, swellex y de usuario), activos o pasivos,
  con eficiencia de orientación por coseno, lineal o binaria y cortante
  opcional, el diagrama de capacidad a lo largo del bulón (en su propiedad y, si
  se pide, dibujado sobre cada bulón del bloque a la vista, en 3D y en sección) y
  la **optimización
  del espaciado de la malla** para el factor de seguridad de diseño. Los
  **bulones que actúan en cada cuña y cada bloque plano** (modo, capacidad,
  eficiencia, fuerza y fuerza contra el deslizamiento) con sus sumas, y las
  trazas, la fuerza y el peso de la gunita, están en los detalles del
  resultado, el informe y la exportación.

<img src="docs/images/bolt-properties-es.png" alt="El diálogo Propiedades de bulón: tipo de bulón, aplicación de la fuerza, eficiencia de orientación, capacidades a tracción, de placa y de anclaje, y el diagrama de capacidad a lo largo de un bulón de 15 m" width="760">

### Sensibilidad, probabilístico y diseño de banco

- **Sensibilidad**: un dato del talud, de las juntas, del agua, de las cargas
  (presión en cada cara, cargas puntuales, coeficientes sísmicos) o del
  sostenimiento (propiedades de bulón, gunita, longitud y espaciados de cada
  malla) barrido en un rango, para el bloque crítico o uno
  elegido; cada curva marca su punto más bajo y el valor con el que se alcanza
  el factor de seguridad de diseño.
- **Análisis probabilístico**: variables aleatorias para las orientaciones
  (Fisher o por buzamiento y dirección), la resistencia (cada parámetro, o toda
  la resistencia a corte por su coeficiente de variación), el peso específico, el
  agua, las presiones, las cargas puntuales, los coeficientes sísmicos, el
  espaciado del vuelco y las capacidades de los bulones; muestreo por
  hipercubo latino o Monte Carlo con semilla fija o aleatoria, en procesos
  paralelos; probabilidad de rotura (y de no alcanzar el FS de diseño), índice
  de fiabilidad, el bloque de FS medio y las muestras en una tabla.
- **Persistencia y diseño de banco**: persistencia y longitud de traza de las
  juntas, y el diseño de banco por ángulo de la cara del banco, con la
  probabilidad de rotura de cada celda y un aviso donde una celda tiene menos de
  30 bloques.

<img src="docs/images/histogram-es.png" alt="Un análisis probabilístico de la cuña con bulones con 2000 muestras por hipercubo latino: el histograma del factor de seguridad con la normal que mejor se ajusta, el FS de diseño de 1,5 marcado y la estadística (media 0,962, desviación típica 0,079, probabilidad de FS menor que 1,5 = 1,0, índice de fiabilidad)" width="860">

<img src="docs/images/sensitivity-es.png" alt="Un análisis de sensibilidad de la cuña de la cantera: el factor de seguridad frente al porcentaje del rango del buzamiento de la cara, su dirección y la altura del talud, cada curva con su punto más bajo en la leyenda y la línea del FS de diseño" width="860">

### Vistas, gráficas e informe

**Todos los análisis** y una pestaña por rotura, cada una con su vista 3D
(cámara, encuadre, opacidad, aristas, el bloque sacado del talud, filtros de
modos y de datos), la sección 2D con cotas y fuerzas, el detalle del
resultado y la tabla de todos los bloques con filtros, columnas a elegir y
exportación a CSV o Excel (una gráfica va a Excel con su tabla y dibujada). La **estereográfica** con los límites cinemáticos;
**histogramas**, gráficas de **dispersión** y **acumuladas** con ajuste de
distribuciones, donde un doble clic enseña el bloque más cercano; el **filtro
de modos** con un volumen o un peso mínimo, y el **escalado** de un bloque a lo
que se ve en el campo.

Un **informe** en el idioma del programa (u otro) y en las unidades del
proyecto: portada, resumen, ajustes, talud, juntas, agua, cargas,
sostenimiento, resumen de resultados, datos de cada bloque, la tabla de
bloques, figuras e imágenes propias, con el color y la fuente que se elijan; se guarda en PDF o HTML autónomo, se imprime o se copia. La
geometría 3D sale a **DXF** u **OBJ** y todo el resultado a un libro de Excel.

<img src="docs/images/report-es.png" alt="El Generador de informes: el índice de navegación, la portada del informe con las tres roturas en 3D y las opciones de visibilidad de secciones y de diseño" width="860">

### Y además

Interfaz en **español e inglés**, temas claro y oscuro, **deshacer y rehacer**
con un historial por el que saltar, un buscador de órdenes que llega a todas
las acciones, una ventana por proyecto, un fichero de proyecto `.ogrsb` en
JSON legible que guarda los resultados, y las 30 versiones del formato
abriendo todavía.

### Desde Python, desde un agente de IA, por lotes

Cada operación de la ventana es una operación de una **API de Python sin
ventana** (88 operaciones, en kN, kPa, m, kN/m³ y grados):

```python
from ogr_suprablock.api.client import Api

api = Api()
p = api.project_new()["project_id"]                  # el proyecto por defecto
api.slope_geometry_set(p, face={"dip": 70.0, "height": 20.0})
api.seismic_load_set(p, horizontal=0.1)
for analysis in ("wedge", "planar", "toppling"):
    print(analysis, round(api.results_table(p, analysis=analysis)["min_fs"], 3))
api.project_save(p, path="talud.ogrsb")
print(api.help("bolt_patterns_set"))                 # cada operación se documenta sola
```

El **servidor MCP** (el extra `[mcp]`) da a un agente de IA una herramienta
por operación. Con el programa abierto, el agente trabaja sobre *sus*
ventanas: el usuario ve cada cambio y lo deshace con Ctrl+Z. Lee de cualquier
carpeta y solo escribe dentro de la de trabajo; sus llamadas esperan mientras
el usuario calcula, y su cancelar nunca para el cálculo del usuario.

```bash
ogr-suprablock-mcp --workdir carpeta/de/proyectos
```

**Archivo → Cálculo por lotes…** (o la línea de órdenes) calcula proyectos
guardados sin cambiarlos y escribe sus resultados en Excel o CSV:

```bash
ogr-suprablock-batch talud1.ogrsb proyectos/ --output resultados --format xlsx
```

---

## Validación

### Cada cálculo contra una referencia externa

Los tests comparan números con **casos publicados, soluciones cerradas y
casos de verificación**, nunca con una instantánea de lo que da el propio
programa: una instantánea congela el error que pueda haber. La referencia de
comportamiento es un programa comercial de taludes rocosos (y los tres
programas anteriores a los que sustituyó, uno por rotura), cuyos manuales de
verificación, tutoriales y teoría se leen pero no se publican ni se nombran
(regla del proyecto); sus números se transcriben a los tests con su fuente.
Las fórmulas se citan por su fuente científica original.

| Qué | Referencia | Resultado |
|---|---|---|
| Cuñas | Hoek y Bray (1981); Priest (1993); Kovari y Fritz (1976); Kumsar, Aydan y Ulusay (2000); el manual de verificación de cuñas | lo publicado |
| Bloques planos | Hoek (2007), Priest (1993), Miller (1988), Sharma et al. (18 taludes), Froldi (84 factores), el talud de Lakhwar y el resto del manual de verificación de rotura plana | lo publicado |
| Vuelco de bloques | Goodman y Bray (1976), ejemplos 1 y 2; Alejano y Alonso; los problemas del manual de verificación de vuelco (Barton-Bandis, cohesión, taludes empinados y de bloques que deslizan) | lo publicado |
| Vuelco por flexión | 22 problemas de verificación del programa de referencia; las ecuaciones de Aydan et al. (1989); resultados de elementos finitos | 21 problemas a 1e-7, uno al 3 %; elementos finitos a menos del 4,1 % de media |
| Agua | los manuales de verificación (Sau Mau Ping, Mayuyama, Priest, Froldi, Lakhwar) y un tutorial de agua a 15 cifras | lo publicado |
| Cargas, sismo y sostenimiento | los manuales de verificación de cuñas, de rotura plana y de taludes; salidas por lotes de la referencia con 15 cifras | 1e-9 relativo |
| Sensibilidad | Miller (1988): FS frente a la altura (1,519, 1,395, 1,253, 1,158) | ±0,001 |
| Probabilístico | dos tutoriales, Monte Carlo e hipercubo latino | PF 0,345 / 0,237 / 0,242 frente a 0,344 / 0,236 / 0,244 |
| Diseño de banco | tres tutoriales, leídos en sus gráficas | dentro de la lectura; en un cuarto, la anchura de berma de la plana sale hasta 1,6 m corta ([abajo](#usar-con-cuidado)) |
| Informe y lotes | el informe del proyecto por defecto (0,989, 1,213, 0,850); cada columna de los resultados por lotes de un tutorial | iguales |
| API, ventana, MCP y lotes | el mismo proyecto calculado por los cuatro caminos | idénticos |
| Formato de proyecto | un fichero de cada una de las 30 versiones del formato | abren todos |

### Tres revisiones contra el programa de referencia

Además de los tests, el programa se ha revisado tres veces contra el programa
de referencia instalado en el PC de desarrollo, calculando los dos los mismos
modelos: la **Revisión 01** (2026-12-14), la **Revisión 02** (2026-12-19 y 20) y
la **Revisión 03** (2026-12-25). Durante una revisión no se cambia código: cada
una mide una versión y acaba en especificaciones escritas. Las correcciones de
las Revisiones 01 y 02 están en la versión 0.1.1. La Revisión 03 midió el cálculo
de la propia 0.1.1. Uno de los fallos que encontró, el del vuelco con una anchura
de berma dada, se corrigió antes de publicarla; los demás **todavía no están
corregidos** y figuran en la [siguiente sección](#dónde-es-fiable-y-dónde-todavía-no).

| Revisión 03 (versión 0.1.1) | Comparado | Resultado |
|---|---|---|
| Modelos de ejemplo calculados y exportados | 329 | ninguno falló |
| Factores de seguridad publicados en los manuales de verificación de los programas anteriores de plana y cuña | 164 | todos a menos del 0,06 % |
| Columnas de resultados de los modelos deterministas, campo a campo con la referencia | 10 694 campos | 9 946 coinciden al 0,1 %; cada diferencia tiene su causa anotada (muchas son campos que la referencia deja en 0 y convenios de signo) |
| Factor de seguridad con bulones, mallas, gunita y presión, contra un cálculo independiente | 2 129 casos | ninguna diferencia |
| Ejemplos publicados tecleados a mano en la ventana | 94 | el mismo resultado que desde Python |

| Revisión 02 (`main` 3f96ab2) | Comparado | OGR SupraBlock coincide |
|---|---|---|
| Factores de seguridad publicados en los manuales de verificación de los programas anteriores de plana y cuña | 164 | **164** (el propio programa de referencia: 122) |
| Factores de seguridad publicados en los tutoriales | 65 | 57; los otros 8 explicados (valores redondeados, el valor de otro paso, resultados de fuera del equilibrio límite) |
| Todas las columnas de resultados de 315 modelos de ejemplo, campo a campo con la referencia | 10 278 campos | 9 523; el resto son diferencias de convenio, defectos de la propia referencia o hallazgos corregidos después |
| Ejemplos tecleados a mano en los dos programas, con capturas y tablas exportadas | 65 | todos explicados, bloque a bloque en el vuelco |
| Probabilístico (500 muestras de Monte Carlo) | PF de las tres roturas | 0,345 / 0,237 / 0,242 frente a 0,344 / 0,236 / 0,244 |

Donde los dos programas no coinciden, la revisión encontró varias veces el
error en la referencia: no aplica el Eurocódigo 7 a los bulones simples, a las
cargas puntuales ni al vuelco (OGR SupraBlock da los valores publicados);
aplica bulones que no cortan el bloque; deja fuera de equilibrio el bloque del
pie de un vuelco con agua; no forma bloque cuando la grieta nace en la cresta;
y se cerró dos veces durante la revisión. OGR SupraBlock no falló en ningún
caso.

---

## Dónde es fiable, y dónde todavía no

Esta sección describe la **versión 0.1.1**, con lo que la Revisión 03 encontró en
ella. Un fallo, el del vuelco con una anchura de berma dada, se corrigió antes de
publicarla; los demás se corregirán en versiones posteriores. Recoge también lo que
encontraron las comprobaciones del 28 de diciembre de 2026; el código de este
repositorio tiene aún esos defectos, salvo el de macOS, que ya está corregido. La
[página de limitaciones conocidas](https://opengeorock.org/es/docs/suprablock/verification/known-limitations.html)
da más detalle de cada uno.

> **En macOS, la versión 0.1.1 se cierra sola** a los pocos segundos de abrirse con un
> proyecto nuevo, y en la mayoría de los sistemas Linux actuales no dibuja la vista 3D:
> ver [macOS y Linux](#macos-y-linux).

### Fiable

- **Cuñas de dos juntas y bloques planos**, en seco o con agua, cargas, sismo y
  grieta de tracción: dan los factores de seguridad publicados (164 de 164 en los
  manuales de verificación), con las fuerzas y la geometría de cada bloque.
- **Vuelco de bloques**, con la anchura de berma dada o automática, y con el agua
  dada por una superficie freática.
- **El factor de seguridad con bulones, mallas, gunita y presión**: 2129 casos
  comparados con un cálculo independiente, sin ninguna diferencia. La excepción son los
  bulones activos con una junta oblicua al talud ([dónde falla](#dónde-falla)), que aquel
  cálculo no vio porque partía del mismo supuesto. Lee también lo que hay que [usar con cuidado](#usar-con-cuidado): el factor es correcto, pero
  parte de lo que el programa dice alrededor de él puede engañar.
- Los coeficientes parciales del **Eurocódigo 7**, aplicados a cada fuerza que
  nombra la norma.
- **Análisis probabilístico y de sensibilidad**: las probabilidades de rotura
  coinciden con las publicadas dentro del error del muestreo. Con persistencia, unos
  15 000 bloques coinciden con un cálculo independiente; las excepciones están en
  [dónde falla](#dónde-falla).
- El **vuelco de bloques con flexión** reproduce los problemas de verificación del
  programa de referencia y queda a menos del 4,1 % de los elementos finitos de
  media.

### Dónde falla

Son defectos y límites conocidos de la versión 0.1.1. Todos pueden llevar a un
diseño **del lado inseguro**.

La versión 0.1.1 falla además en las **cuñas con junta basal**: solo da la mayor de
cada par de juntas y a veces se la salta, así que con esa versión no se debe dar por
estable ninguna. El código de este repositorio ya las da todas, y la próxima versión
lo llevará ([notas](docs/changelog/CHANGELOG_v0.1.2.md)).

| Situación | Qué pasa | Qué hacer |
|---|---|---|
| **Cuña con grieta de tracción y longitud del talud dada** | La longitud se mide antes de que la grieta corte la cuña. Una cuña que cabría ya cortada puede salir más pequeña y, con cohesión, con un factor de seguridad demasiado alto: 6,51 donde lo correcto es 4,14 en una muestra de un ejemplo publicado. Pasa en 41 de 1368 geometrías al azar (7,6 % de mediana, como mucho casi el doble); ninguna pasó de menos de 1 a más de 1. La 0.1.0 hace lo mismo | Calcular también con «Longitud automática» marcada, que no limita las cuñas. Si la longitud en la cresta de esa cuña cabe en tu talud, su factor de seguridad es el correcto |
| **Bulones activos con eficiencia de orientación y una junta oblicua al talud** (un bulón nuevo es activo y la lleva) | La eficiencia se mide con la dirección en que deslizaría el bloque sin los bulones, y sale demasiado alta. Con una junta desviada 7° del talud, 1,672 donde lo correcto es 1,620; con 18°, 1,593 donde lo correcto es 1,381. También en cuñas que deslizan por un plano sin los bulones y por la línea de intersección con ellos: 2,749 donde lo correcto es 2,102. La 0.1.0 hace lo mismo | Calcular también con los bulones como pasivos, que no están afectados, y no fiarse de un margen pequeño |
| **Persistencia en la rotura plana, con espaciado pequeño, longitud de traza y una junta oblicua** (buzamiento real) | El bloque se reduce de más y la probabilidad de rotura sale demasiado baja: 0,49 donde lo correcto es 0,83, con una junta desviada 20° del talud y sin bulones. Con 1° ya se nota. La 0.1.0 hace lo mismo | No combinar «Longitud de traza» con el espaciado pequeño en la rotura plana |
| **Probabilidad de rotura de cuñas sostenidas con una malla, con persistencia** | Cada cuña se centra bajo una columna de bulones, aunque en obra puede caer entre dos. En un ejemplo el programa da 0,04; la media de 16 posiciones de la malla es 0,55, y entre dos columnas es 0,83. No hay aviso | Repetir con «Desfase horizontal» a la mitad de la separación y quedarse con la probabilidad más alta |
| **El informe de una malla con «Optimizar el espaciado»** | Escribe la separación tecleada junto al factor de seguridad de la hallada: «2,00 m» con 1,816, cuando una malla de 2 × 2 m da 0,854. El código de este repositorio ya escribe la hallada, y la próxima versión lo llevará ([notas](docs/changelog/CHANGELOG_v0.1.2.md)) | Tomar la separación de la barra de estado o del diálogo de la malla, teclearla, quitar la optimización y volver a calcular antes de hacer el informe |
| **Cambiar la separación de una malla con «Optimizar el espaciado», en probabilístico o con varias mallas** | El cálculo usa la separación tecleada, pero al cambiarla los resultados de la anterior siguen como actuales, y «Calcular» no los rehace: 1,484 donde lo correcto es 0,816, de 0,5 a 5 m. El código de este repositorio ya vuelve a calcular, y la próxima versión lo llevará ([notas](docs/changelog/CHANGELOG_v0.1.2.md)) | Quitar la optimización de la malla, teclear su separación y calcular. En probabilístico la casilla está en gris: hacerlo en determinista y volver |
| **Teclear un número con coma decimal** | La coma no entra, un aviso lo dice, y la cifra siguiente sí: «12,5» queda en 125 | Teclear el punto: 12.5 |
| **«Presión de sostenimiento necesaria»** | El programa dice que esa presión lleva el bloque al factor de seguridad de diseño. No es la que hay que poner en la cara: pidiendo 1,5, da 1,43 como carga activa y 1,24 como pasiva | Poner la presión en el modelo y calcular el factor de seguridad |
| **Vuelco por flexión pura** (columnas continuas, sin juntas en la base) | No existe ese modelo. Con el de bloques con flexión, un talud publicado da 1,068 donde lo publicado es 0,76 | No usar el programa para esta rotura |

### macOS y Linux

Los paquetes de la 0.1.1 se instalaron y se abrieron en máquinas virtuales con dos
versiones de macOS y nueve sistemas Linux. Ninguno de estos fallos afecta al cálculo.

| Sistema | Qué pasa | Qué hacer |
|---|---|---|
| **macOS** | El programa se cierra solo entre 5 y 18 segundos después de arrancar con un proyecto nuevo: 8 de 8 veces en macOS 26 y, desde su código fuente, 8 de 8 en macOS 15. Un proyecto con un solo análisis sigue abierto. Ya está corregido en el código de este repositorio, y la próxima versión lo llevará ([notas](docs/changelog/CHANGELOG_v0.1.2.md)) | Usarlo en Windows. En un Mac, abrir con doble clic un proyecto con un solo análisis, con el programa cerrado, o calcular con la API de Python |
| **Ubuntu 24.04 y 26.04, Debian 13, Fedora 45, openSUSE Tumbleweed** | El programa calcula, pero no dibuja la vista 3D y culpa al controlador gráfico. La causa es una copia antigua de `libstdc++` en el paquete. En Ubuntu 22.04 y Debian 12 la vista se dibuja | `sudo mv /opt/ogr-suprablock/_internal/libstdc++.so.6{,.bak}` y volver a abrirlo. No se han probado los controladores propios de NVIDIA |
| **Ubuntu 20.04, RHEL 9 y equivalentes** | El paquete se instala y el programa no arranca: necesita glibc 2.35 o posterior | Comprobarlo con `ldd --version` antes de instalar |
| **openSUSE** | `zypper` se para porque el paquete no lleva firma | Aceptarlo cuando lo pregunte |

En un escritorio Linux, la ventana puede salir además con un icono genérico.

### Informe, impresión y ventana

Ninguno de estos fallos cambia el cálculo.

- **Imprimir el informe con «Imprimir…»**: el pie tapa el número de página y, en 10 de 19
  impresiones a 600 ppp, alguna cifra salió con los signos encimados: «18.66» se lee
  «1866». Se vio con la impresora de PDF de Windows; no se ha probado una de papel. **Hay
  que usar «Exportar PDF…» e imprimir ese archivo**, que sale bien.
- **Informe**: el índice puede dar la página anterior (76 de 186 informes), y una fila, o un
  título y su tabla, pueden quedar repartidos entre dos páginas. Cuanto mayor es la ventana,
  menor sale la letra de las figuras (3,6 puntos a 1920 × 1080): conviene hacerla más
  pequeña antes de abrir el informe. Salen todos los bulones: con 950 son 62 páginas y 30 s,
  y con 3700, 210 páginas y casi 2 minutos. Cada opción que se cambia tarda de 5 a 9 s.
- **Imprimir una vista** con el tema oscuro da un fondo negro: hay que pasar al claro. En
  blanco y negro apenas se distinguen los bloques estables de los que vuelcan, y la
  estereográfica impresa no lleva su tabla de planos.
- **Unidades**: en los proyectos en unidades imperiales, los filtros con nombre comparan en
  m³, m y kN, la separación hallada para una malla se da en metros, y algunos mensajes de
  error citan el valor en metros o kN. El rango de los contornos de agua fijado a mano no
  cambia con las unidades.
- **Mensajes**: cuando el vuelco impide que una malla optimizada llegue al factor de
  seguridad de diseño, el aviso puede nombrar otra junta; hay que buscarla en la tabla de
  resultados. Con persistencia, el resultado del vuelco lista variables que no usa.
- **Pantalla**: a 1366 × 768 algunos diálogos dejan los botones medio tapados por la barra de
  tareas («Geometría del talud», también a 1600 × 900 y a 1920 × 1080 con una escala del
  125 %), y en un modelo probabilístico la tabla de resultados suele abrirse sin ninguna fila
  completa: hay que arrastrar su borde de arriba. En la sección 2D, los bulones y las fuerzas
  externas comparten el color.

### Usar con cuidado

| Situación | Qué pasa | Qué hacer |
|---|---|---|
| **Vuelco sostenido con bulones** | Un factor alto puede esconder poco margen, porque la fuerza del bulón se toma constante. En un ejemplo publicado con 1,85, un 5 % menos de fuerza de bulón da 1,31; un sismo de 0,02 g, 0,50; y la misma malla desplazada por la cara, 0,94 | Repetir el cálculo con menos fuerza de bulón, con la malla desplazada y con algo de sismo |
| **Activo o pasivo, y la eficiencia de orientación** | Los valores de fábrica (activo, coseno) piden de 2 a 4 veces más bulones que un cálculo pasivo sin eficiencia, que es lo que usa la bibliografía de taludes para bulones sin tesar | Elegir los dos a propósito en cada propiedad de bulón |
| **Persistencia en la rotura plana, con espaciado grande** | Con «Longitud automática» el talud mide 25 m y la persistencia se compara con la mayor dimensión del plano, aunque la nota de la ventana diga otra cosa. Si no llega nunca a 25 m, no se forma ningún bloque y la probabilidad es 0 | No leer ese 0 como un talud estable: dar la longitud del talud, o elegir «Longitud de traza» |
| **Bulones que no aportan nada** | Una malla muy empinada (80° en una cuña de prueba) cuenta 55 bulones con 0 kN, y en el vuelco puede haber filas que no actúen. Para las mallas no hay aviso. Un bulón suelto puesto con un clic en el fondo puede quedar 100 m detrás de la cresta | Mirar la fuerza de cada bulón en el detalle del bloque y las coordenadas de los sueltos |
| **Mallas cuya separación no divide la longitud del talud** | Se cuentan bulones enteros: un talud de 25 m de largo con un bulón cada 6 m lleva cinco, un 20 % más de fuerza por metro | Dar una longitud de talud múltiplo de la separación |
| **Mallas de más de 600 bulones** | La ventana se para mientras enseña el resultado: unos 2 s con 600 bulones, 9 s con 1100 y de 20 a 30 s con 1600. El cálculo tarda menos de un segundo y no se ve afectado | Esperar, o calcular con la API |
| **Gunita** | Solo se comprueba a corte directo, no a adherencia ni a flexión | Comprobarlas aparte |
| **BS 8006** | Es una norma de suelos reforzados, no de bulones de roca. Los factores del material del refuerzo (fm) y de las consecuencias de la rotura (fn) se toman como 1, y el programa no lo dice | Incluir fm y fn en la capacidad del bulón, o usar el Eurocódigo 7 |
| **Dimensionar el sostenimiento** | El programa comprueba el sostenimiento que se le da. No busca la fuerza, la longitud ni la inclinación que hacen falta para un factor de seguridad; solo optimiza la separación de una malla | Probar valores o usar el análisis de sensibilidad |
| **Anchura mínima de berma en la rotura plana** | Entre 40 y 75° sale de 0,3 a 1,6 m menor que la publicada, del lado inseguro: 7,15 m donde lo publicado es 7,9 m, a 50° | Añadir ese margen |
| **«Por llenado» en el vuelco** | El vuelco se calcula en seco, y el resultado lo dice: 0,80 donde lo publicado es 0,715 | Dar el agua con una superficie freática |
| **Mallas de bulones en el vuelco** | Cada fila va al primer bloque en el que entra el bulón y cada bulón cuenta una vez. La referencia cuenta dos veces la columna que cae justo en cada extremo del talud (tutorial 9: publica 1,333; OGR SupraBlock da 1,290, del lado seguro). Con la malla de 2 × 2 m del tutorial 4, OGR SupraBlock da 1,570 donde la referencia publica 2,093: el pie falla en una ventana estrecha de F que la referencia parece saltar; falta confirmarlo a mano | Revisar la fuerza y las filas de cada bloque en el detalle del vuelco |
| **Bulones en el vuelco que no son de fuerza simple** | Dan la menor fuerza de su diagrama donde entran en la roca (tracción, arrancamiento, placa o anclaje). La referencia aplica solo la capacidad a tracción y da más FS: 0,892 donde OGR SupraBlock da 0,480 con un cable que se arranca con 501 kN | Para comparar, marcar «Bulones solo con su capacidad a tracción» en los ajustes del vuelco; no para diseñar |
| **Bulones que acaban dentro de los bloques del vuelco** | No actúan, o actúan como par con «Los bulones internos actúan como par». La referencia los trata siempre como anclados en la roca, contra su propia ayuda: 0,683 donde OGR SupraBlock da 0,671 sin la casilla (del lado seguro) y 0,821 con ella. Con la casilla, el FS puede subir a saltos con la fuerza del bulón y superar el del mismo bulón anclado en la roca. El resultado avisa en los dos casos | Alargar el bulón hasta la roca; no apoyar un diseño solo en la casilla |
| **Agua en el vuelco** | Las fuerzas del agua de cada bloque son las de Wyllie y Mah (2004) y salen en el detalle de bloques. La referencia toma más presión bajo una freática inclinada y las fuerzas de las dos caras con el signo cambiado, así que sus fuerzas por bloque difieren (hasta un 14 % en la normal) aunque el FS casi coincida (0,06 %) | Comparar las fuerzas de cada bloque, no solo el FS |
| **Un bulón suelto que no corta ningún bloque** | No se aplica, y el resultado lo avisa con su número. La referencia aplica todos los bulones sueltos del modelo a todas las cuñas y bloques planos, los corten o no, y da más FS: 1,627 donde OGR SupraBlock da 1,402 con uno de tres bulones al lado de la cuña | Si sale el aviso, comprobar el sitio y la longitud del bulón |
| **Cuñas casi sin volumen** | Se calculan como las demás, aunque tengan unos centímetros cúbicos, y pueden dar el FS mínimo o un FS de cientos (hasta 896 en el tutorial 2). Las estadísticas de la cuña y la plana cuentan como 100 los FS mayores, como la referencia, y lo dicen; la tabla da su valor | Quitarlas con el volumen o el peso mínimo |
| **Vuelco de bloques con flexión** (spec 018) | Usa el momento resistente de la referencia, calibrado y documentado como tal, y una base perpendicular a los estratos: dos taludes publicados con otra base dan 4,11 y 5,07 donde lo publicado es 2,60 y 1,38. La especificación sigue abierta hasta contrastar el artículo completo de Aydan et al. (1989) | Tomarlo como calibrado, no como independiente |

No se leen los proyectos de las versiones 5, 6 y 9 del programa de redes estereográficas. Desde la
versión 9, exporta el archivo de resultados; un proyecto más antiguo, ábrelo con la 8 y guárdalo.

**Y en general:**

- **Memoria**: cada proyecto cerrado deja ocupados de 190 a 340 MB hasta que se
  cierra el programa. Tras trabajar con muchos, ciérralo y vuelve a abrirlo.
- **Desde Python**: en un análisis probabilístico no se optimiza la separación de
  una malla, y la API no lo dice. Llamado desde un proceso de
  `multiprocessing.Pool`, un probabilístico de 200 muestras o más acaba como
  fallido, sin resultado; hay que poner `OGR_SUPRABLOCK_WORKERS=1`.
- **La versión 0.1.0** da factores de seguridad del lado inseguro que la 0.1.1
  corrige ([notas](docs/changelog/CHANGELOG_v0.1.1.md)): instala la 0.1.1 encima.
- **Fuera de alcance** en la serie 0.x: la rotura circular y general de
  taludes (es OGR Slip2D), el análisis tenso-deformacional del macizo (OGR
  FEM2D) y los desprendimientos.
- Los 27 tests de tiempos miden el tiempo real contra límites fijados en el PC
  de desarrollo; con la máquina muy cargada, los más justos pueden fallar. Van
  al final de la suite, solos.

Como dice la licencia, **no hay garantía**: contrasta los resultados con un
cálculo independiente antes de basar un diseño en ellos. Un proyecto lo firma
una persona, no un programa.

---

## Descarga

Programas listos para usar en Windows, macOS y Linux, sin instalar Python, en la
**[página de versiones](https://github.com/samuelsl27/OGR-SupraBlock/releases/latest)**:

| Sistema | Archivo | Cómo se abre |
|---|---|---|
| Windows 10/11 (x64) | `OGR-SupraBlock-<versión>-windows-x64-setup.exe` | Ejecútalo: el asistente pregunta *Instalar solo para mí* (sin permisos de administrador) o *para todos los usuarios* |
| Windows 10/11 (x64) | `OGR-SupraBlock-<versión>-windows-x64.msi` | El mismo instalador para despliegues: `msiexec /i … /qn` instala para todos (`MSIINSTALLPERUSER=1`, para el usuario actual) |
| Windows 10/11 (x64) | `OGR-SupraBlock-<versión>-windows-x64.zip` | Portátil: descomprímelo y abre `OGR SupraBlock.exe` |
| macOS 14.4+ (Apple Silicon) | `OGR-SupraBlock-<versión>-macos-arm64.pkg` | El Instalador de macOS; la aplicación queda en Aplicaciones |
| Debian, Ubuntu (x86_64) | `ogr-suprablock_<versión>_amd64.deb` | `sudo apt install ./ogr-suprablock_<versión>_amd64.deb` |
| Fedora, RHEL, openSUSE (x86_64) | `ogr-suprablock-<versión>-1.x86_64.rpm` | `sudo dnf install ./ogr-suprablock-<versión>-1.x86_64.rpm` |

**Antes de instalar en macOS o en Linux**, lee [qué falla allí](#macos-y-linux): en macOS
el programa se cierra solo, y en la mayoría de los sistemas Linux actuales la vista 3D
necesita una orden más. Los paquetes de Linux necesitan glibc 2.35 o posterior.

Una vez instalado (en Windows con el `.exe` o con el `.msi`, no con los dos), OGR
SupraBlock está en el menú del sistema con su icono y los proyectos `.ogrsb` se
abren con doble clic. El asistente del `.exe` sale en español si Windows está en
español, y el del `.msi`, si lo está el formato regional; en otro caso salen en
inglés.

Una versión nueva se instala encima de la anterior. Para desinstalar: en Windows,
*Configuración → Aplicaciones*; en Linux, `sudo apt remove ogr-suprablock` o
`sudo dnf remove ogr-suprablock`; en macOS,
`sudo "/Applications/OGR SupraBlock.app/Contents/Resources/uninstall.sh"`. Tus
proyectos y ajustes se conservan.

Los programas no están firmados: la primera vez Windows SmartScreen pide
confirmación (*Más información → Ejecutar de todas formas*) y macOS puede negarse
a abrir el paquete (*Ajustes del Sistema → Privacidad y seguridad → Abrir
igualmente*). El `README.txt` de cada uno lo explica. La API de Python, el
servidor MCP y el cálculo por lotes se instalan desde el código fuente (abajo).

Para compilarlos: `python -m pip install -e ".[build]"` y después
`python packaging/build.py` (congela el programa con PyInstaller, pasa su
autocomprobación, `--self-test`, y deja los archivos del sistema en que corre en
`build/release/`; en Windows, con [Inno Setup 6](https://jrsoftware.org/isinfo.php) y
[WiX Toolset 7.0.1](https://wixtoolset.org):
`dotnet tool install --global wix --version 7.0.1`);
`python packaging/check_installers.py` (en Windows, con `--scope user`) los
instala, los comprueba y los desinstala.

---

## Desde el código fuente

Python **3.11 o posterior** y **git**. El núcleo compartido `ogr-coreblock` se
instala desde su repositorio de GitHub en la etiqueta que fija
`pyproject.toml` (hoy `v0.1.34`), así que la instalación necesita acceso a ese
repositorio.

```bash
git clone https://github.com/samuelsl27/OGR-SupraBlock.git
cd OGR-SupraBlock
python -m venv .venv
.venv/bin/python -m pip install -e ".[mcp]"        # Windows: .venv\Scripts\python
.venv/bin/python -m ogr_suprablock                 # la ventana (opcional: proyecto.ogrsb …)
.venv/bin/ogr-suprablock-mcp --workdir proyectos   # el servidor MCP
```

Lo que trae: **OGR CoreBlock** (`ogr-coreblock`, el núcleo compartido con el
programa subterráneo: geometría de bloques, cinemática, resistencia de juntas,
factor de seguridad, bulones, estereográfica, estadística, el widget 3D de
bloques), **OGR GUI** (`ogr-gui`, la apariencia común de la suite), PySide6,
VTK (pyvista), NumPy, SciPy y matplotlib. No depende de `ogr-core`.

---

## Tests

```bash
QT_QPA_PLATFORM=offscreen python tests/_runner.py
```

En PowerShell: `$env:QT_QPA_PLATFORM='offscreen'; .venv\Scripts\python tests\_runner.py`.

- El proyecto usa **su propio runner** (el de OGR CoreBlock,
  `ogr_coreblock.testing.runner`, preparado en `tests/_runner.py`): **no hace
  falta pytest**. Los tests son `tests/test_<área>.py` con funciones `test_*`
  sin argumentos.
- `QT_QPA_PLATFORM=offscreen` hace falta porque los tests de la interfaz
  construyen ventanas Qt reales, vistas 3D incluidas, que nunca llegan a la
  pantalla.
- Corre en paralelo por defecto (la mitad de los procesadores lógicos), en
  serie cada 100 commits (`--serial`, `--parallel`, `-j N`); los tests de
  tiempos (`TIMED`) van al final, solos.
- Cada corrida empieza con `tree:` y `shared:` y **se niega** (código 2) si el
  núcleo instalado no es la versión que fija `pyproject.toml`. `--dev-core`
  con `PYTHONPATH` apuntando a un árbol de OGR-CoreBlock prueba un cambio del
  núcleo sin publicar; lo dice con `DEV CORE` y nunca vale como evidencia de
  una versión.
- Las preferencias van a una carpeta de la corrida (`OGR_SETTINGS_DIR`), y cada
  test deja como estaba lo que cambia: idioma, tema, ajustes, semillas,
  cachés.
- Los tests que leen los ficheros de ejemplo del propio programa de
  referencia se saltan, diciendo por qué, donde esos ficheros privados no
  están; los números transcritos a los tests corren en todas partes.

Además de los números, la suite hace cumplir las reglas del proyecto: todo
texto visible pasa por `tr()` con su entrada en español (y no sobra ninguna
clave), toda acción se alcanza desde un menú y desde el buscador de órdenes,
todo fichero Python lleva su cabecera SPDX de licencia, y ningún fichero
versionado nombra al programa de referencia ni a su empresa.

En este commit: **1897 tests pasan, 0 fallan**, 1 se salta a propósito (solo
corre si el núcleo instalado no es el fijado), en 223 ficheros; unas 51 000
líneas de programa y 47 000 de tests; la suite entera tarda unos 10 minutos
con 8 procesos en el PC de desarrollo.

---

## Estructura

| Ruta | Contenido |
|---|---|
| `ogr_suprablock/core/slope/` | Geometría del talud, grieta, berma (spec 002) |
| `ogr_suprablock/core/joints/` | Familias, propiedades, combinaciones, importación (spec 003) |
| `ogr_suprablock/core/wedge/` | Rotura en cuña (spec 004) |
| `ogr_suprablock/core/planar/` | Rotura plana (spec 005) |
| `ogr_suprablock/core/toppling/` | Vuelco de bloques y por flexión (specs 006, 018) |
| `ogr_suprablock/core/water/`, `loads/`, `support/` | Agua, cargas y sostenimiento (specs 007–009) |
| `ogr_suprablock/core/views/`, `charts/`, `modes/`, `scale/` | Vistas, gráficas, filtro de modos y escalado (specs 010, 014, 015) |
| `ogr_suprablock/core/sensitivity/` | Análisis de sensibilidad (spec 011) |
| `ogr_suprablock/core/probabilistic/` | Análisis probabilístico (spec 012) |
| `ogr_suprablock/core/bench/` | Persistencia y diseño de banco (spec 013) |
| `ogr_suprablock/core/report/`, `summary/` | Informe y resumen del proyecto (spec 016) |
| `ogr_suprablock/core/project/` | Modelo del proyecto, fichero `.ogrsb`, deshacer, el anfitrión de los análisis (spec 001) |
| `ogr_suprablock/api/` | Operaciones con nombre sin ventana, lotes y exportaciones (specs 016, 017) |
| `ogr_suprablock/mcp_server/` | Servidor MCP (el de OGR CoreBlock): una herramienta por operación (specs 017, 019) |
| `ogr_suprablock/gui/` | Ventana PySide6, diálogos y vistas; `actions.py` es la tabla de todas las acciones y menús; el icono y la autocomprobación (specs 020, 021) |
| `ogr_suprablock/i18n/` | Diccionarios en español y el traductor, sin Qt |
| `tests/` | Un fichero por área, ayudantes y una muestra de cada versión del formato |
| `spec/` | Constitución y especificaciones; las hechas, en `spec/completed/` |
| `docs/images/` | Las capturas de este README |
| `docs/changelog/` | Las notas de cada versión |
| `packaging/` | El ejecutable y los instaladores de Windows, macOS y Linux: `build.py`, `check_installers.py`, `windows/`, `macos/`, `linux/` (spec 021) |
| `.github/workflows/release.yml` | La publicación, con una etiqueta `vX.Y.Z` (spec 021) |

Las capas van en un solo sentido: `core → api → {gui, mcp_server}`; el núcleo
no importa Qt ni VTK. Lo que es igual en un talud y en un túnel no se escribe
aquí: es de OGR CoreBlock.

---

## Cómo se construye

Desarrollo guiado por especificaciones
([hello-sdd](https://github.com/mouredev/hello-sdd)), como el resto de la
suite: cada función es una especificación escrita con requisitos en forma
EARS, un plan, tareas pequeñas con los tests primero y un informe de
validación que lleva cada requisito a su test. Cada fase espera la aprobación
de la propietaria.

| Spec | Qué | Hecha |
|---|---|---|
| 001 | Ventana, proyecto `.ogrsb` y esqueleto | 2026-12-08 |
| 002 | Geometría del talud | 2026-12-08 |
| 003 | Familias de juntas | 2026-12-08 |
| 004 | Rotura en cuña | 2026-12-08 |
| 005 | Rotura plana | 2026-12-08 |
| 006 | Vuelco de bloques | 2026-12-10 |
| 007 | Agua | 2026-12-11 |
| 008 | Cargas | 2026-12-11 |
| 009 | Sostenimiento del talud | 2026-12-11 |
| 010 | Vistas y resultados | 2026-12-11 |
| 011 | Análisis de sensibilidad | 2026-12-11 |
| 012 | Análisis probabilístico | 2026-12-11 |
| 013 | Persistencia y diseño de banco | 2026-12-12 |
| 014 | Gráficas | 2026-12-12 |
| 015 | Filtro de modos y escala | 2026-12-12 |
| 016 | Informe y exportación | 2026-12-13 |
| 017 | API, MCP y lotes | 2026-12-13 |
| 018 | Vuelco por flexión | abierta (implementada y validada; ver arriba) |
| 019 | La automatización común con OGR CoreBlock | 2026-12-14 |
| 020 | El icono del programa | 2026-12-20 |
| 021 | Primera versión (v0.1.0) con el ejecutable y los instaladores de Windows | 2026-12-20 |

Desde entonces, los hallazgos de las Revisiones 01 y 02 han cambiado las
especificaciones que tocaban (cada cambio está escrito en su especificación y
en [`spec/constitution/roadmap.md`](spec/constitution/roadmap.md)). Las
especificaciones están en [`spec/completed/`](spec/completed/).

---

## La suite

OGR SupraBlock es de la familia **Block** de OpenGeoRock:

| Programa | Alcance |
|---|---|
| OGR CoreBlock | Núcleo compartido de los programas de bloques |
| **OGR SupraBlock** | Taludes rocosos: rotura plana, en cuña y por vuelco |
| OGR InfraBlock | Cuñas alrededor de excavaciones subterráneas |

El resto de la suite: OGR Slip2D (estabilidad de taludes 2D, filtración por
elementos finitos y análisis probabilístico), OGR Data (propiedades de
materiales), OGR FEM2D (elementos finitos elastoplásticos 2D), y OGR Slip3D y
OGR FEM3D, previstos.

---

## Contribuir

Lee [`AGENTS.md`](AGENTS.md) antes de cambiar nada: stack, órdenes, las diez
reglas, el flujo de trabajo y lo que no se hace; y la constitución en
[`spec/constitution/`](spec/constitution/). La primera regla es la que más
importa: **el trabajo numérico se valida contra algo externo**, nunca contra
una instantánea de lo que da hoy. La contribución más valiosa es un caso de
validación: un talud rocoso cuyo factor de seguridad conozcas por una
publicación, otro programa o un cálculo a mano.

El código hecho con ayuda de IA se acepta con el mismo criterio que el resto:
si no sabes explicar por qué está una línea, no la envíes.

---

## Licencia

**GNU Affero General Public License v3.0 o posterior** (AGPL-3.0-or-later). El
texto completo está en [`LICENSE`](LICENSE).

En la práctica:

- Puedes usar OGR SupraBlock libremente, **también en trabajos profesionales
  de ingeniería**, y cobrar ese trabajo sin pagar ni publicar nada.
- Si lo **modificas** y dejas que otros usen tu versión **a distancia por
  una red** (un servicio web o SaaS), tienes que ofrecerles el código de tu
  versión.
- **No hay garantía de ningún tipo.** Los resultados se contrastan con
  cálculos independientes antes de basar nada en ellos.

Todo fichero Python lleva su identificador SPDX, y un test falla si falta
alguno.

---

## Equipo

**Samuel Sáez López**: autor, titular del copyright y mantenedor. Ingeniero de
minas y doctorando en la **Universidad Politécnica de Cartagena (UPCT)**, en
el programa *Tecnología y Modelización en Ingeniería Civil, Minera y
Ambiental*.

**Prof. Emilio Trigueros Tornero**: director académico de la investigación
doctoral en la UPCT y colaborador en la dirección científica del proyecto.

Colaborador profesional: **IMGA S.L.P.**, Ingeniería Minera, Geológica y
Ambiental.

---

## Cómo citarlo

```bibtex
@software{ogr_suprablock,
  author  = {Sáez López, Samuel},
  title   = {{OGR SupraBlock}: open-source rock slope stability against
             planar, wedge and toppling failure ({OpenGeoRock} suite)},
  year    = {2026},
  url     = {https://github.com/samuelsl27/OGR-SupraBlock},
  note    = {AGPL-3.0-or-later}
}
```

---

<div align="center">

**[opengeorock.org](https://opengeorock.org)**

© 2026 Samuel Sáez López · AGPL-3.0-or-later

</div>
