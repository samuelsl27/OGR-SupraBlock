# Plan 006 — Rotura por vuelco

Sin código. Cada apartado dice qué RF cubre. Spec aprobada y reevaluada el 2026-12-09.

**Paso 0, dependencias (regla 10).** Comprobadas el 2026-12-09 con la `v0.1.2` de OGR-CoreBlock
fijada e instalada desde su etiqueta: C-005, S-002 y S-003 hechas; las blandas S-004 y C-009 están
hechas y se usan desde el principio; C-008 la conecta la spec 009.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Paquete `core/toppling/`**: `geometry.py` (la sección: ángulos, condiciones, generación, berma, tipos de bloque, esquinas en la sección) y `analysis.py` (equilibrio, búsqueda del FS, resultado, registro del análisis «toppling»). Funciones puras de (talud, juntas, ajustes) a datos JSON, como `core/planar/`. | Usar los poliedros de OGR-CoreBlock 004 para los bloques: el vuelco es una sección 2D por metro (decisión 2 de la spec); un rectángulo se mide en dos líneas y el poliedro no aporta nada. | RF-3–RF-21 |
| **La sección en el marco de la base de los bloques**: u a lo largo de la base (hacia el macizo, inclinada α = 90° − buzamiento real), v a lo largo de la junta; el pie en el origen. La superficie es v = u · tan(θ − α) hasta la cresta (u_c, v_c) y v_c + (u − u_c) · tan(θu − α) detrás; la base general, v = u · tan(β − α). Bloque i: u ∈ [i·dx, (i+1)·dx], v desde i·b hasta su cara superior. Las esquinas se dan en la sección x (horizontal hacia el macizo desde el pie), z (cota sobre el pie). | Trabajar en x, z: las alturas de Goodman y Bray (a₁, a₂, b) son medidas en el marco de la base; en él la generación son tres líneas. | RF-4, RF-6–RF-8, RF-17 |
| **Generación**: área igual, la superficie en la mitad de cada bloque; Goodman y Bray, la recurrencia del artículo con el bloque de la cresta el que la contiene (u_c entre sus juntas). Se genera mientras la altura sea positiva; la berma corta tras el primer bloque cuya junta trasera corta la superficie a la anchura dada de la cresta o más. | La recurrencia del manual de teoría para el área igual (no da el área del tutorial 1) y su regla de la cresta para Goodman y Bray (no da los 14 bloques del ejemplo 2): decisión 3 de la spec. | RF-6–RF-9 |
| **Tipos**: dos bloques vecinos se tocan si la cara superior del de abajo pasa del escalón (Y > b); las cadenas de bloques en contacto son grupos con su pie (el más bajo); un bloque sin contactos es individual. Puede haber varios grupos. | Un único grupo como dice la ayuda: un bloque bajo en medio partiría el talud en dos y uno de ellos se perdería. | RF-10 |
| **Equilibrio de un grupo a un F dado** (Goodman y Bray 1976; manual de teoría de la referencia), de arriba abajo, por metro: el momento respecto a la esquina inferior del lado de la cara (peso, fuerza del bloque de arriba en su punto, corte de esa junta, tracción de la base en triángulo a 2/3 del ancho, fuerzas externas) da la fuerza de vuelco P_t sobre la altura del contacto con el de abajo; el equilibrio de fuerzas a lo largo y a través de la base, con los cortes de las dos juntas y de la base movilizados y divididos por F, da la de deslizamiento P_s (raíz de una función de P, con `brentq`, para cualquier modelo). El pie no tiene bloque debajo: su P_s es la de una fuerza de apoyo sin corte, y su P_t, el momento sobre su altura (solo informa: el FS usa su signo). | Las fórmulas cerradas de Goodman y Bray: solo valen con Mohr-Coulomb sin cohesión e iguales en juntas y base; el tutorial 1 tiene base cohesiva con ondulación y el problema 6, Barton-Bandis. | RF-11, RF-12, RF-13, RF-15 |
| **Resistencias de OGR-CoreBlock**: los parámetros de cálculo de la norma (`design_joint`, OGR-CoreBlock 009) y el corte S(N, A) y la tracción de `shear_force` (OGR-CoreBlock 005) divididos por su factor de resistencia; con Mohr-Coulomb, c y tan φ + tan i se leen una vez de `instantaneous` y el corte se evalúa en Python (la misma recta, sin llamar al núcleo en cada paso), siguiendo la recta bajo tracción hasta 0 (la restricción S ≥ 0 de la referencia, decisión 5 de la spec); con Mohr-Coulomb en juntas y base, la raíz del deslizamiento es cerrada (una recta por partes). El peso, `design_weight`. | Llamar a `shear_force` en cada evaluación con Mohr-Coulomb: unas 10⁵ llamadas por búsqueda; copiar las fórmulas de los modelos: son del núcleo (`AGENTS.md`). | RF-13 |
| **Búsqueda del FS**: el pie falla a F si su P > 0. Con una junta sin cohesión ni tracción la función es continua y creciente: rejilla geométrica de 0,1 a 25 y bisección hasta 1e-13 relativo. Con cohesión, el patrón de contactos cargados marca los saltos: en cada intervalo en que cambia se biseca hasta el salto y se comprueba el pie justo antes, para dar el **primer** F en que falla. Bloque individual: F de vuelco y de deslizamiento cerrados. Fuera de [0,1; 25], el límite y la marca. | Una raíz cualquiera (`brentq` en el primer cambio de signo de la rejilla): da 0,627 en el problema 9d, donde la referencia da 0,618 (decisión 5). | RF-14 |
| **Estado límite**: el detalle de todos los bloques se calcula al FS de la orientación; el pie de un grupo en el límite toma el modo de su mayor P. | Calcular el detalle a F = 1: no es el estado que la referencia tabula (el bloque del pie del tutorial 1 desliza en el límite). | RF-16, RF-17 |
| **Fuerzas externas** (`TopplingOptions.active`): una función de (junta, sección) que da por bloque una lista de (fx, fz, x, z) en la sección, kN/m; se proyectan en la base y suman su momento respecto al pivote de cada bloque. El peso es, con esa misma cuenta, una fuerza más (comprobación en los tests). | Un vector por bloque por el centro de gravedad, como en la cuña: el vuelco necesita el momento de cada fuerza. | RF-15 |
| **Resultado JSON** (`Result.data`): la lista de orientaciones con sus campos en unidades internas y claves inglesas, sus bloques con el detalle y las esquinas, la línea de empuje, la lista de juntas sin bloques con su motivo, la crítica, el FS mínimo, si quedó en un límite, el motivo más frecuente, la generación, si es por metro, el FS de diseño y si es sobredimensionamiento. | Guardar objetos de Python: el fichero y la API necesitan JSON. | RF-16–RF-20, RF-22 |
| **Ajuste en `settings.toppling.block_generation`** (`"equal_area"` o `"goodman_bray"`), en la huella; `Settings.block_generation`. La relación 0,75 del punto de aplicación queda como opción del núcleo con ese valor (la spec 008 la hará editable). | Guardar ya la relación en el fichero: sin diálogo no la cambia nadie y la 008 decide dónde vive. | RF-1, RF-12 |
| **Formato 6** con la conversión 5 → 6: `settings.analyses.toppling = true` y `settings.toppling` por defecto; `tests/data/format_v6.ogrsb`. | Leer el campo como opcional: la spec 001 fijó que cada cambio sube la versión. | RF-2 |
| **API**: `settings_get` y `settings_set` con `block_generation`; el resultado en `project_summary`. | Una operación aparte: el diálogo de ajustes es uno y hace un paso «Project settings». | RF-1, RF-22 |
| **Ventana**: la página «Vuelco» de «Ajustes del proyecto» con el desplegable (texto traducido, valor en `itemData`), en gris con su porqué mientras «Vuelco» no esté marcado en «Análisis» (las páginas se enlazan al abrir el diálogo); en la barra de estado, un hueco «toppling» con el FS mínimo («FS vuelco: 0,850», «≥ 25,000»), «no se forma ningún bloque de vuelco» con el motivo, y en su consejo la junta crítica y los bloques por modo. | Una tabla provisional de bloques: es la spec 010. | RF-1, RF-20, RF-21 |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}`. `core` no importa Qt, `ogr_ui` ni `ogr_coreblock.ui`; sí
`ogr_coreblock.strength` y `design`.

- `ogr_suprablock/core/toppling/__init__.py`, `geometry.py`: la sección. RF-4–RF-10, RF-17, RF-18.
- `ogr_suprablock/core/toppling/analysis.py`: equilibrio, FS, resultado y registro. RF-3, RF-11–RF-22.
- `ogr_suprablock/core/project/sections.py`: `Settings.block_generation`, lectura, escritura y huella. RF-1.
- `ogr_suprablock/core/project/compute.py`: importa el análisis de vuelco para registrarlo.
- `ogr_suprablock/core/project/fileformat.py`: formato 6. RF-2.
- `ogr_suprablock/core/messages.py`: `toppling.*`.
- `ogr_suprablock/api/ops/settings.py`. RF-1.
- `ogr_suprablock/gui/project_settings.py`, `main_window.py`. RF-1, RF-20, RF-21.
- `ogr_suprablock/i18n/es_toppling.py` (nuevo), `__init__.py` y `es_messages.py`.
- `tests/`: `test_toppling_geometry.py`, `test_toppling_analysis.py`, `test_toppling_validation.py`,
  `test_toppling_settings.py`, `test_toppling_window.py`, `test_toppling_timing.py`,
  `data/format_v6.ogrsb`; se adaptan los de las specs 001–005 que fijaban el formato 5 y los análisis
  registrados.

## Modelo de datos

Fichero, versión 6 (en unidades internas):

```
"settings": {
  "analyses": {"wedge": true, "planar": true, "toppling": true},
  "design": { … }, "wedge": { … }, "planar": { … },
  "toppling": {"block_generation": "equal_area"}
}
```

Resultado del vuelco (`results.toppling.data`):

```
{"generation": "equal_area", "per_metre": false, "design_fs": 1.0, "over_design": false,
 "orientations": [{"id": 1, "joint": 4, "fs": 0.8495, "limited": null, "spacing": 2.4, "joint_dip": 60.0,
                   "angles": {"base": 30.0, "face": 65.0, "upper_face": 0.0, "overall_base": 36.0},
                   "step": 0.1047, "slope_height": 15.0, "unit_weight": 26.0, "slope_length": 25.0,
                   "block_count": 9, "toe_block": 1, "crest_block": 6, "bench_truncated": true,
                   "volumes": {"sliding": …, "toppling": …, "stable": …, "failing": …, "total": …},
                   "weights": {"failing": …, "total": …},
                   "blocks": [{"index": 1, "type": "toe", "height": 0.84, "area": 2.02, "weight": 52.4,
                               "fs": 0.8495, "mode": "sliding", "toppling_force": …, "sliding_force": …,
                               "normal_force": 0.0, "thrust_height": 0.84, "thrust_ratio": 1.0,
                               "joint_shear": 0.0, "base_normal": …, "base_shear": …, "base_tension": false,
                               "corners": [[x, z], [x, z], [x, z], [x, z]]}, …],
                   "thrust_line": [[x, z], …], "favourable": []}],
 "skipped": [{"joint": 1, "reason": {"code", "message", "fields"}}],
 "critical": 1, "min_fs": 0.8495, "limited": null, "reason": null, "problems": []}
```

`limited`: `null`, `"lower"` (0,1) o `"upper"` (25). Las fuerzas del detalle, kN por metro; `weight` del
bloque, kN/m; volúmenes y `weights` de la orientación, por la longitud.

## Validación numérica

| Qué | Referencia | Tolerancia |
|---|---|---|
| Tutorial 1 (área igual, base distinta de las juntas, ondulación) | Resultados por lotes del tutorial 7 (15 cifras) | 1e-9 relativo en volúmenes y pesos, 1e-6 en FS |
| Proyecto por defecto | Tabla del análisis de interfaz | FS 0,85 (sus cifras), con la berma de 7,5 m |
| Goodman y Bray 1a–1d | Goodman y Bray (1976) | ±0,005 (la fuerza en el pie por la entrada de RF-15) |
| Goodman y Bray 2 (14 y 13 bloques) | Goodman y Bray (1976), problema n.º 2 | ±0,005 y el número de bloques |
| Alejano y Alonso; problemas 4, 5, 6a–c | Manual de verificación | ±0,005 |
| Problema 9a–e | Manual de verificación (3 decimales) | ±0,0005 |
| Peso como fuerza externa | Identidad | 1e-12 |

## Estrategia de tests

- **Núcleo, sin Qt**:
  - `test_toppling_geometry.py`: ángulos en sección (buzamiento real, cara superior negativa); cada motivo
    de RF-5; área igual (alturas del tutorial 1, área = la de la sección); Goodman y Bray (las 16 alturas
    del ejemplo 1; 14 y 13 bloques del ejemplo 2); berma (proyecto por defecto, 9 bloques); tipos
    (individual, pie, grupo; dos grupos); esquinas y línea de empuje en la sección.
  - `test_toppling_analysis.py`: los campos de RF-16 y RF-17 del tutorial 1 y del proyecto por defecto;
    modos en el límite; FS en los límites (≥ 25, ≤ 0,1); bloque individual; ninguna junta y motivo más
    frecuente; talud que no es talud; norma y FS de diseño (regla 7); la generación mueve el número (regla
    7); la relación del punto de aplicación mueve el número; tracción de la base; el peso como fuerza
    externa da lo mismo; la API da lo mismo que el núcleo.
  - `test_toppling_validation.py`: la tabla de validación (los nombres de la referencia no aparecen: regla
    9).
  - `test_toppling_settings.py`: sección `settings` (ida y vuelta, valor desconocido rechazado por su ruta,
    huella), formato 6 y conversión de los ejemplos 1–5, API (un paso, desfasa el resultado, deshacer).
- **Ventana, offscreen** (`test_toppling_window.py`): la página «Vuelco» (abre con lo del proyecto, un
  paso al aceptar, en gris con su porqué sin «Vuelco», «Restaurar» vuelve a área igual), la barra de
  estado (FS, límite, sin bloques con el motivo, sobredimensionamiento, en español).
- **Idioma, tema y tamaño**: claves nuevas en el test de textos; capturas offscreen para la lista UX.
- **Rendimiento** (`test_toppling_timing.py`): proyecto por defecto y tutorial 1 < 50 ms; 10 orientaciones
  de 40 bloques < 400 ms.

**UX (RF y guía):** B2 (el análisis registrado entra en el recálculo de la spec 001), B5, B6 (motivos;
desplegable en gris con su porqué), B9 (un paso por diálogo), B11 (FS en un límite).

Textos nuevos en `i18n/es_toppling.py`; los mensajes del núcleo en `es_messages.py`.

**Hallado al implementar (decisión 11 de la spec):** el anfitrión del cálculo guarda el orden del flujo de
trabajo de los análisis registrados (`WORK_FLOW`), y `default_project` completa cada grupo de los valores por
defecto guardados con los de fábrica.

## Riesgos

- **La búsqueda del primer fallo** supone que, entre saltos, el pie empeora al crecer F; con cohesión y
  muchos bloques puede costar decenas de evaluaciones por salto. Se mide en el test de rendimiento.
- **Barton-Bandis es lento**: cada evaluación de una junta llama al núcleo. Con 17 bloques cabe en el
  segundo; si un caso real no cabe, el análisis se marca largo (progreso y Cancelar, spec 001).
- **La berma** (decisión 4) y **la tracción de la base dividida por F** (decisión 5) no tienen caso
  publicado que las fije; se cambiaría primero la spec.
- **Registrar el vuelco** cambia el formato a 6 y los tests de las specs 001–005 que fijaban el 5 o el
  conjunto de análisis registrados; se adaptan como hizo la 005. El tiempo de aplicar 20 orientaciones
  (`test_joints_timing`) suma el del vuelco: se vigila.
