# Plan 013 — Persistencia y diseño de banco

Sin código. Cada apartado dice qué RF cubre. Paso 0 (regla 10) hecho el 2026-12-11: las dependencias duras (S-012 y
S-002 a S-006) están hechas con la `v0.1.2` de OGR-CoreBlock fijada; S-015 (blanda) no. La spec se reevaluó ese día
(decisiones 1–20 de la spec).

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Una sección `bench`** (`core/bench/model.py`, `core/bench/section.py`): `Bench(persistence, design)`; `Persistence(active, length, spacing, joint_1, joint_2)` con `JointLength(active, mean, distribution)`; `Design(active, option, bench_width, inter_ramp, cells, minimum, maximum, interval, threshold, swelling, repose)`. Formato 13. Su huella de sección está vacía; entra en la entrada `probabilistic` de la huella del modelo solo en probabilístico y solo lo que esté activo. | Meterla en `settings`: la sección de ajustes ya mezcla mucho y su lectura exige claves exactas; una sección propia se convierte sola (11 → 12 → 13). Meterla en la huella siempre: los resultados deterministas quedarían desfasados al cambiarla sin depender de ella. | RF-1–RF-3, RF-9, RF-21 |
| **Las persistencias y la posición son variables del catálogo** de la spec 012: `persistence.joint_1`, `persistence.joint_2` (si la junta está marcada y su distribución varía) y `persistence.position` (uniforme de 0 a 1, solo con espaciado grande: la fracción de la altura del talud desde la cresta hasta el punto de corte). Se muestrean con el plan del núcleo (una secuencia por clave: añadirlas no cambia las demás) y `sample_project` las escribe en la sección. | Muestrearlas aparte en cada análisis: no saldrían en la tabla de muestras ni en el modelo de una muestra, y el bloque visto no sería el calculado. | RF-3, RF-4 |
| **La persistencia se aplica en la geometría** (`core/bench/persistence.py` con lo común; `tetrahedra` de la cuña y `planar_blocks` de la plana reciben un `JointLimit`: espaciado, definición, posición, P₁, P₂). Cuña: con los vértices del bloque máximo (P en el origen), la homotecia respecto del punto de la cresta; pequeño: la razón de los límites por min(1, P₁/J₁, P₂/J₂); grande: la razón u, «excede la geometría» si u pasa la razón de la berma o de la longitud, «junta corta» si Jᵢ·u > Pᵢ. Plana: la misma regla en la sección moviendo la junta paralela (el mecanismo de la berma de la spec 005 con la retroexcavación objetivo b·razón), J = área de su cara / longitud. | Escalar después de medir el bloque: el agua, las cargas y el sostenimiento se calculan sobre la forma, y la forma reducida es la que se mide. | RF-2, RF-4, RF-5 |
| **Las opciones del análisis llevan la persistencia** (`WedgeOptions.persistence`, `PlanarOptions.persistence`), que `compute` pone solo en probabilístico y con la persistencia activa; la clave de la caché de formas de la cuña la incluye. Con grieta o junta basal, el cálculo de esa rotura falla diciéndolo (RF-6). | Que cada análisis lea la sección: la sensibilidad (spec 011) y el sostenimiento llaman a los análisis con sus opciones. | RF-1, RF-6 |
| **El diseño de banco va dentro del probabilístico de cada rotura** (`core/bench/design.py`): con el banco activo, `probabilistic.run` añade al resultado `bench` con la serie de ángulos (más 90° si falta), y para cada ángulo el modelo con ese buzamiento y la anchura de la opción; el primer análisis con la persistencia dada y, en cuña y plana, el segundo con espaciado grande y juntas infinitas. Las mismas muestras (misma semilla, sin el buzamiento de la cara entre las variables). Se guardan los recuentos agregados por ángulo y celda, no las filas. | Una ventana aparte que calcula como la sensibilidad (spec 011): el banco es un análisis probabilístico más (la referencia lo calcula al calcular) y sus resultados se guardan y se desfasan como los demás. | RF-10, RF-11, RF-14, RF-15, RF-18 |
| **La agregación** (`core/bench/aggregate.py`): de las filas de un ángulo, generados, válidos, que fallan (FS < FS de diseño), volumen medio de los que fallan, retroexcavaciones y derrames de los que fallan, sus cuantiles (CDF inversa) y la anchura mínima; por celda (`min(celdas − 1, ⌊b / (B/celdas)⌋)`) los válidos y los que fallan; la frecuencia normalizada con los que fallan a 90°; los ángulos recomendados (RF-13). Funciones puras sobre listas de filas: se prueban sin calcular. | Calcularlo en la ventana: la API (spec 017) y el informe (spec 016) lo necesitan igual. | RF-11–RF-14, RF-16 |
| **El derrame** (`core/bench/spill.py`): `wedge_spill(V, L, α, K, φ)` = min(cono, pirámide) de Gibson et al. (2006); `planar_spill(A, θ, K, φ)` el triángulo 2D; α ≤ φ da 0. La longitud de la cuña a lo largo de la cresta se añade a su fila (`crest_length`). | Pedir la longitud a la vista 3D: el núcleo no importa Qt ni VTK. | RF-12 |
| **El buzamiento de la cara no se muestrea con el banco activo** (`_used_slope`), y la huella lo refleja. | Borrar su distribución (la referencia): se pierde un dato. | RF-17 |
| **Progreso por rotura y ángulo**: `current_phase()` dice la rotura y el ángulo («Wedge 60°: sample»); el banco cuenta como (ángulos × análisis) fases del progreso. | Un solo progreso por rotura: con 11 ángulos parecería parado. | RF-18 |
| **API** (`api/ops/bench.py`): `bench_get`, `bench_set` (todo o parte, como el fichero; rechaza activar con grieta o basal, o en determinista el banco y la persistencia se guardan igual), `bench_table` (por ángulo y por celda del ángulo pedido, en las unidades del proyecto, con textos). | Una operación por campo: el diálogo cambia varios a la vez y cada cambio es un paso. | RF-20 |
| **La ventana**: `gui/bench/dialog.py` (dos pestañas, «Persistencia» y «Diseño de banco», como el diálogo de la referencia; botones de distribución de la spec 012; grises con su motivo), `gui/bench/results.py` (ventana no modal con la rotura, la tabla por ángulo, el ángulo elegido y su tabla por celda; copiar). Órdenes en «Análisis» y «Resultados» y en el buscador. | Un diálogo por orden: la referencia y la teoría los tratan juntos (la persistencia del banco es la del diálogo). | RF-1, RF-8, RF-9, RF-19 |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}` (el núcleo no importa Qt):

- `core/bench/__init__.py`
- `core/bench/model.py` — `Bench`, `Persistence`, `JointLength`, `Design`, constantes, `check_bench`, `blocked(project)`
  (lo que impide la persistencia: grieta, junta basal), `angles(design)`, `bench_width(design, height, angle)`. RF-2,
  RF-3, RF-6, RF-9, RF-10.
- `core/bench/section.py` — lectura, escritura, huella vacía, registro (since 13). RF-21.
- `core/bench/persistence.py` — `JointLimit`, `limit_of(project)`, la longitud de junta de los vértices de una cara.
  RF-2, RF-4, RF-5.
- `core/wedge/geometry.py`, `core/wedge/analysis.py` — la persistencia en `_limited`, `crest_length` en la fila, la
  opción y la caché. RF-4–RF-6, RF-12.
- `core/planar/geometry.py`, `core/planar/analysis.py` — la persistencia en `planar_blocks`, la opción. RF-4–RF-6.
- `core/probabilistic/variables.py` — las variables `persistence.*`, el buzamiento de la cara sin muestrear con el
  banco, `sample_project` y la huella. RF-3, RF-4, RF-17.
- `core/probabilistic/run.py` — el banco tras las muestras, la fase con el ángulo. RF-10, RF-18.
- `core/bench/spill.py` — los derrames. RF-12.
- `core/bench/aggregate.py` — por ángulo, por celda, recomendados. RF-11–RF-16.
- `core/bench/design.py` — `run_bench(project, analysis, cancelled, progress)`. RF-10, RF-14, RF-15.
- `core/project/fileformat.py` — formato 13; `tests/data/format_v13.ogrsb`. RF-21.
- `core/messages.py` — mensajes `bench.*`.
- `api/ops/bench.py` (+ registro en `api/ops/__init__.py`). RF-20.
- `gui/bench/dialog.py`, `gui/bench/results.py`, `gui/actions.py`, `gui/main_window.py`, `gui/inventory.py`,
  `gui/slope_dialogs.py` (el aviso del buzamiento). RF-1, RF-8, RF-17, RF-19.
- `i18n/es_bench.py` — textos nuevos.

## Modelo de datos

Formato 13. Unidades internas (m, grados, %).

```json
"bench": {
  "persistence": {"active": false, "length": "persistence", "spacing": "large",
                  "joint_1": {"active": false, "mean": 25.0, "distribution": null},
                  "joint_2": {"active": false, "mean": 25.0, "distribution": null},
                  "position": 0.5},
  "design": {"active": false, "option": "bench_width", "bench_width": 7.0, "inter_ramp": 65.0, "cells": 20,
             "minimum": 45.0, "maximum": 90.0, "interval": 5.0, "threshold": 80.0, "swelling": 1.5, "repose": 38.0}
}
```

- `length`: `persistence` o `trace_length`; `spacing`: `large` o `small`; `option`: `bench_width` o `inter_ramp`.
- `position`: la fracción de la altura del punto de corte (0 en la cresta, 1 en el pie); la media 0,5 es la del
  bloque medio (RF-10 de la spec 012); se muestrea uniforme de 0 a 1 y no se edita (el fichero la guarda para que el
  modelo de una muestra sea un proyecto completo).
- Comprobaciones: medias > 0; celdas 1–200; 0 < mínimo ≤ máximo ≤ 90; intervalo > 0; umbral en (0, 100];
  esponjamiento ≥ 1; reposo en (0, 90); IRA en (0, 90); anchura > 0.
- Conversión 12 → 13: la sección por defecto (todo inactivo).

Resultado del banco de una rotura (dentro de su resultado probabilístico; no cambia el formato):

```json
"bench": {"option": "bench_width", "threshold": 80.0, "cells": 20, "swelling": 1.5, "repose": 38.0,
          "persistence": {"active": true, "length": "persistence", "spacing": "small", "joint_1": 25.0, "joint_2": null},
          "angles": [{"angle": 45.0, "bench_width": 7.0, "in_series": true, "skipped": null,
                      "generated": 3000, "valid": 560, "failed": 170, "probability_of_failure": 0.0567,
                      "probability_of_sliding": 0.3036, "normalized": 0.14, "mean_volume": 12.3,
                      "backbreak": 1.2, "spill": 2.1, "minimum_width": 3.3, "no_failures": false,
                      "cells": {"valid": [..], "failed": [..], "second_valid": [..], "second_failed": [..]}}],
          "reference_failed": 1180, "steepest": 60.0, "normalized_angle": 55.3}
```

## Validación numérica

| Caso | Fuente | Qué se compara | Tolerancia |
|---|---|---|---|
| (a) Banco del tutorial 6 | Gráfica de probabilidad total (captura 164, ayuda) | Cuña 45°–90°; plana 55°–90° | ±3 errores estándar binomiales combinados (1000 HL frente a 500 MC) |
| (b) Banco del tutorial 10 del programa de cuñas | Sus gráficas de probabilidad y de anchura mínima al 80 % | Probabilidad 40°–90°; anchura 60°–90° | ±3 errores estándar + 0,005; ±0,4 m |
| (c) Tutorial 6 del programa de rotura plana | Su texto (0,6004 a 60°) y su gráfica de anchura mínima | Probabilidad a 60°; anchura 75°–90° | ±3 errores estándar; ±0,4 m |
| (d) Identidades | Spec 012 | Persistencia infinita pequeña = sin persistencia; un ángulo = probabilístico de ese ángulo | exacto |
| (e) Persistencia cerrada | Geometría | Formados min(1, P/J) con grande; razón y volumen con pequeña | ±3 errores estándar; 1e-9 |
| (f) Derrame | Gibson et al. (2006); triángulo | Cálculo a mano | 1e-12 |

Los casos (b) y (c) aplican en el test el tamaño mínimo de bloque de la referencia (1 kN y 1 kN/m) contando como
inválidos los bloques de menos peso (no hay tamaño mínimo en las specs 004–005).

## Estrategia de tests

- Núcleo: `test_bench_model.py` (valores por defecto, ida y vuelta, errores por su ruta, formato 13 y ficheros 1–12,
  huella sin cambiar en determinista, ángulos y anchura por IRA, lo que bloquea), `test_bench_persistence.py` (la
  geometría: grande y pequeño en cuña y plana, traza y persistencia, excede la geometría, junta corta, la clave de la
  caché; las variables, el bloque medio y el buzamiento sin muestrear con el banco), `test_bench_spill.py` (las
  fórmulas a mano, α ≤ φ, K y el reposo mueven el número), `test_bench_aggregate.py` (recuentos, cuantiles, celdas,
  poco fiable, frecuencia normalizada, recomendados, sin roturas), `test_bench_design.py` (la serie, 90° añadido, IRA
  que salta ángulos, el segundo análisis, cancelar, en serie igual que en paralelo, el vuelco solo barrido),
  `test_bench_validation.py` (los casos de la tabla).
- API: `test_bench_api.py` (leer, cambiar, un paso, rechazos, la tabla por ángulo y por celda en las unidades).
- Ventana (offscreen): `test_bench_window.py` (las órdenes y sus grises, las dos pestañas y su efecto en el modelo, la
  persistencia bloqueada con su motivo, el aviso del buzamiento, la ventana de resultados y copiar, textos en español).
- Rendimiento: `test_bench_timing.py` (`TIMED`): 10 ángulos × 500 muestras × 3 roturas en < 60 s.
- Idioma y tema: capturas en español e inglés, claro y oscuro, a 1366×768 en la validación; `test_i18n` con
  `es_bench`; la regla 9 sobre los ficheros nuevos.

## Cómo se conecta lo que falta (blandas)

- Spec 015: su escalado de bloques entra en `blocked(project)` (RF-6) y el diálogo del escalado se deja gris con la
  persistencia activa, y al revés.
- Spec 014: dibuja las gráficas del banco con `bench_table` y el resultado `bench` (las curvas por ángulo y por celda).

## Riesgos

- Tiempo: el banco multiplica el cálculo por (ángulos + 1) × 2 en cuña y plana. Con los procesos de la spec 012 y
  500–1000 muestras, unos segundos por ángulo; el progreso dice el ángulo y Cancelar para.
- Planos oblicuos con buzamiento real: la homotecia en la sección es exacta con el buzamiento aparente y aproximada
  con un plano oblicuo (la longitud de junta no es lineal en el desplazamiento): se itera hasta 1e-9 relativo o se dice
  que el bloque no cumple.
- Las tolerancias de (a)–(c) dependen de leer gráficas: se escriben en el test con su lectura y su margen.
