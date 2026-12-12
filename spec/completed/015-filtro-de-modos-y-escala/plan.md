# Plan 015 — Filtro de modos y escala de bloques

Sin código. Cada apartado dice qué RF cubre. Paso 0 (regla 10) hecho el 2026-12-12: las dependencias duras (C-006,
C-013, S-004, S-005, S-010, S-012, S-013) están hechas con la `v0.1.5` de OGR-CoreBlock fijada; S-016 (blanda) no. La
spec se reevaluó ese día (decisiones 1–14 de la spec).

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Dos secciones nuevas, formato 14**: `mode_filter` (`ModeFilter(applied, both, joint_1, joint_2, basal, joint_1_basal, joint_2_basal, stable, upslope, lose_contact)`) y `scale` (`Scale(wedge, planar)`, cada parámetro un `Limit(active, value)`). Su huella solo tiene lo que mueve un resultado: el filtro si está aplicado con alguna casilla desmarcada; los límites marcados. | Campos nuevos en `settings`: su lectura exige claves exactas y ya mezcla mucho; una sección propia se convierte sola (13 → 14). La huella con todo: marcar «Aplicar» sin desmarcar nada desfasaría los resultados sin cambiarlos. | RF-1, RF-7–RF-9, RF-16 |
| **El filtro se aplica en el resultado de cada rotura** (`core/modes/filtering.py`): tras medir y numerar los bloques, cada fila recibe su categoría (decisión 5) y la decisión de admitirla la da `mode_allowed` de OGR-CoreBlock 006 con los modos y las caras de la fila (más la de talud arriba, que el núcleo no tiene). Las admitidas siguen en `wedges`/`blocks`; las excluidas pasan a `excluded` con `excluded_by`. El crítico y el FS mínimo salen de las admitidas; sin ninguna, la razón «filter.all_excluded». | Marcar las filas y dejarlas en la lista: cada lector (tabla, vistas, gráficas, probabilidad, banco, exportación) tendría que saltarlas, y bastaría olvidar uno. Pasarlas a `skipped`: los recuentos saldrían solos, pero se perdería la fila que el RF-4 enseña. | RF-2, RF-4, RF-5 |
| **Los excluidos cuentan como generados e inválidos** en el probabilístico: `evaluate_samples` da las filas admitidas, las excluidas (con su muestra) y el número de combinaciones con ellas; `assemble` y el diseño de banco suman las excluidas a los intentos; el resultado guarda `excluded` numeradas tras las admitidas. | Contar aparte: el resumen de la spec 012 ya cuenta inválidos como generados − válidos; basta que «generados» las incluya. | RF-2, RF-12 de la 012 |
| **El escalado se aplica en la geometría** (`core/scale/geometry.py`), después de la berma, la longitud, la persistencia (excluida, RF-14) y la grieta, y antes de centrar la cuña en la cresta: `scale_block` de OGR-CoreBlock 013 con el centro de la decisión 8 y los semiespacios que se mueven (cuña: todos menos la cara del talud y la superior; plana con longitud dada: también los laterales; por metro: la junta y la grieta). Un lote por tipo de bloque (sus papeles). | Escalar después de medir: el agua, las cargas y el sostenimiento se calculan sobre la forma; la forma escalada es la que se mide (como la persistencia de la 013). Escribir la homotecia aquí: es del núcleo (regla de OGR-CoreBlock). | RF-8–RF-12 |
| **Los límites son de la rotura, no de la combinación**: `trace_limit` y `persistence_limit` por papel (junta 1, junta 2, grieta, basal; plano y grieta en la plana), volumen y peso por bloque; el peso con el peso específico de la roca de cada muestra. La caché de formas de la cuña incluye los límites y, con límite de peso, el peso específico. | Un límite por pareja: la referencia guarda uno por parámetro y lo aplica a todos los bloques (decisión 1). | RF-10–RF-12 |
| **Las opciones vienen del proyecto** en un solo punto (`extra_options(project)`): `WedgeOptions` y `PlanarOptions` ganan `mode_filter` y `scale`, que ponen el `compute` de cada rotura, la sensibilidad (`sweep._options`) y el sostenimiento optimizado (`optimize._least_fs`). | Que cada análisis lea las secciones: la sensibilidad y la optimización construyen sus opciones a mano y no las verían. | RF-2, RF-12 |
| **La persistencia y el escalado se excluyen** (spec 013, RF-6): `bench.model.blocked` añade «con escalado activo»; `scale_blocked(project)` dice «con la persistencia o el diseño de banco activos»; las dos API rechazan activar uno con el otro activo; el cálculo falla si coinciden. | Dejar que coexistan: la referencia no lo permite y la reducción de la persistencia y la del escalado se pisarían. | RF-14 |
| **Columnas nuevas** del catálogo de la spec 010: `scaling_factor` («Factor de escalado», escala) y `scaling_by` («Escalado por», texto), en cuña y plana; la fila de la cuña lleva además la traza y la persistencia de la grieta (`crack_trace`, `crack_persistence`) para el valor actual, con sus columnas y las de la junta basal. El detalle, la tabla, el filtro de la 010 y las gráficas de la 014 las leen solas. | Reutilizar «Factor de escala» de la spec 004: cambiaría lo que ya significa (decisión 10). | RF-8, RF-15 |
| **El resultado guarda lo usado**: `mode_filter` (aplicado y qué excluye) y `scale` (los límites marcados) en el resumen de cada rotura, para la barra de estado y el informe de la 016. | Que el informe lea el modelo: el resultado puede estar desfasado y diría otro filtro. | RF-3, RF-15 |
| **La tabla enseña los excluidos si se pide**: `results_table(…, excluded=True)` añade las filas excluidas al final con la columna «Excluido por» y `excluded: true`; la ventana tiene la casilla «Mostrar los bloques excluidos por el filtro de modos» (visible cuando hay alguno), las pinta en cursiva y gris y no las elige para las vistas. | Mezclarlas en el orden: con el orden por FS se confundirían con las admitidas; B5 pide distinguirlas sin color (la columna con el modo y la cursiva). | RF-4, RF-5 |
| **API** (`api/ops/scale.py`): `mode_filter_get`, `mode_filter_set` (un paso «Mode filter»), `scale_get(analysis, block_id)` (los límites escritos y una fila por parámetro con su valor actual del bloque en vista, si aplica y por qué no, en unidades internas), `scale_set(analysis, limits, maximize)` (un paso «Scale block»; `maximize` desmarca todos). | Una operación por casilla: cada clic sería un paso del historial y el diálogo aplica varias a la vez. | RF-13, RF-17 |
| **La ventana**: `gui/scale/filter_dialog.py` (`ModeFilterEditor` en el `EditorDialog` de OGR-CoreBlock 016: dos grupos, «Seleccionar todo», las de la basal grises fuera de la forma «junta basal», la nota del vuelco y la de B11) y `gui/scale/scale_dialog.py` (`ScaleEditor`: la tabla Tipo · Valor actual · Valor de escala con casillas y cajas de valor de OGR-CoreBlock, grupos, filas grises con su motivo, «Bloque máximo»). Órdenes «Escalar bloque…» y «Filtro de modos de rotura…» en «Análisis» (tras la sensibilidad, como la referencia), en el buscador; la barra de estado con el filtro. | Un diálogo para los dos: la referencia los separa, y el escalado depende de la vista activa y el filtro no. | RF-1, RF-3, RF-6, RF-7, RF-13, RF-14 |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}` (el núcleo no importa Qt):

- `core/modes/__init__.py`, `core/modes/model.py` — `ModeFilter`, `OPTIONS` (las claves en el orden del diálogo),
  `effective(filter)` (aplicado y con algo desmarcado), `excludes(filter)`. RF-1, RF-2.
- `core/modes/section.py` — lectura, escritura, huella, registro (since 14). RF-16.
- `core/modes/filtering.py` — `categories(analysis, row)`, `admitted(...)` (con `mode_allowed`), `split(analysis,
  rows, filter)`, `summary(filter)`. RF-2, RF-4, RF-5.
- `core/scale/__init__.py`, `core/scale/model.py` — `Limit`, `WedgeScale`, `PlanarScale`, `Scale`, `PARAMETERS`
  (clave, papel, magnitud), `active(scale, analysis)`, `scaling_on(project)`, `scale_blocked(project)`,
  `extra_options(project)`, `check_scale`. RF-7–RF-9, RF-12, RF-14.
- `core/scale/section.py` — lectura, escritura, huella, registro (since 14). RF-16.
- `core/scale/geometry.py` — `wedge_centre(...)` y `scale_batch(...)` sobre un lote de bloques del mismo tipo: los
  límites a `scale_block`, los semiespacios escalados, su factor y su parámetro. RF-10–RF-12.
- `core/wedge/geometry.py` — `WedgeShape.scaling`, `scaling_by`, `scaled_wedges`; `core/wedge/analysis.py` — opciones, escalado de las
  formas en `_shapes`, la caché, la grieta en la fila, el filtro y el resumen en `wedge_results`. RF-2, RF-8, RF-10.
- `core/planar/geometry.py` — `PlanarShape.scaling`, `scaling_by`, `scaled_planar`; `core/planar/analysis.py` — lo mismo para la plana.
  RF-2, RF-9, RF-10.
- `core/probabilistic/run.py`, `core/bench/design.py` — las excluidas en los intentos y en el resultado. RF-2.
- `core/bench/model.py` — `blocked` con el escalado. RF-14.
- `core/sensitivity/sweep.py`, `core/support/optimize.py` — `extra_options`. RF-2, RF-12.
- `core/views/columns.py` — `scaling_factor`, `scaling_by`, `SCALING_NAMES`. RF-15.
- `core/project/fileformat.py` — formato 14; `tests/data/format_v14.ogrsb`. RF-16.
- `core/messages.py` — mensajes `filter.*`, `scale.*`, `bench.blocked_scale`.
- `api/ops/scale.py` (+ registro en `api/ops/__init__.py`); `api/ops/results.py` — `excluded` en `results_table`.
  RF-4, RF-13, RF-17.
- `gui/scale/filter_dialog.py`, `gui/scale/scale_dialog.py`, `gui/actions.py`, `gui/inventory.py`,
  `gui/main_window.py` (órdenes, grises, barra de estado), `gui/views/table.py` y `gui/views/controller.py` (la casilla
  de los excluidos, el mensaje del RF-5). RF-1, RF-3–RF-7, RF-13, RF-14.
- `i18n/es_scale.py` — textos nuevos.

## Modelo de datos

Formato 14. Unidades internas (m, m³, kN).

```json
"mode_filter": {"applied": false, "both": true, "joint_1": true, "joint_2": true, "basal": true,
                "joint_1_basal": true, "joint_2_basal": true, "stable": true, "upslope": true, "lose_contact": true},
"scale": {
  "wedge": {"trace_length": {"joint_1": {"active": false, "value": 10.0}, "joint_2": {...}, "tension_crack": {...},
                             "basal": {...}},
            "persistence": {"joint_1": {...}, "joint_2": {...}, "tension_crack": {...}, "basal": {...}},
            "volume": {"active": false, "value": 100.0}, "weight": {"active": false, "value": 2600.0}},
  "planar": {"persistence": {"joint": {...}, "tension_crack": {...}},
             "volume": {...}, "weight": {...}}
}
```

- Comprobaciones: cada valor finito y > 0 (marcado o no; el diálogo escribe el valor actual en los no marcados).
- Conversión 13 → 14: las dos secciones por defecto (sin filtro, sin límites).
- Resultado de cuña y plana (no cambia el formato: los resultados son JSON libre): `excluded` (filas con
  `excluded_by`), `mode_filter` (`{"applied": bool, "excludes": [claves]}`), `scale` (`{"limits": {clave: valor}}`);
  cada fila `scaling` (factor, 1 sin escalar) y `scaling_by` (clave del parámetro o ""; `scaled_by` sigue siendo
  el límite de la spec 004/005); la cuña `crack_trace` y `crack_persistence`.

## Validación numérica

| Caso | Fuente | Qué se compara | Tolerancia |
|---|---|---|---|
| (a) Identidad | Definición | Límite = valor actual: volumen, FS | 1e-9 relativo |
| (b) Homotecia de la cuña | Hoek y Bray (1981): fuerzas ∝ peso ∝ s³, cohesión ∝ área ∝ s² | V = V₀s³, áreas ∝ s²; FS sin cohesión igual; FS(s) − FS_φ = (FS(1) − FS_φ)/s | 1e-9 relativo |
| (c) Priest (1993), problema 7 | Manual de verificación de cuñas en taludes | Talud de 20 m escalado a 81,741 m³: cuatro áreas de la cuña de 6,8471 m; FS 0,849 con su agua | ±0,0005 m²; ±5e-4 |
| (d) Valores actuales | Figura del diálogo de la ayuda «Scale Block» (cuña); captura 122 (plana) | 20,95/16,34/22,45/22,45 m, 245,6 m³, 6385,71 kN; 27,67 m, 555,5 m³, 14 443,1 kN | media unidad de la última cifra |
| (e) Plana entera | Decisión 3 (homotecia 3D) | P = 20 m: s = 20/27,67, V = 555,5 s³, longitud 25 s; por metro: V ∝ s², longitud 1 m | 1e-9 relativo; 1e-6 por barrido |
| (f) Filtro en probabilístico | Identidades de los recuentos de la spec 012 | Generados iguales; válidos + inválidos = generados; fallos J1 + J2 + ambas = fallos por deslizamiento sin filtro | exacto |

## Estrategia de tests

- Núcleo (sin Qt): `test_scale_model.py` (valores por defecto, ida y vuelta, errores por su ruta, formato 14 y los
  ficheros 1–13 abren sin filtro ni escalado, la huella no cambia con el filtro sin efecto ni con límites sin marcar,
  `blocked` en los dos sentidos), `test_mode_filter.py` (cada categoría, cada opción excluye lo suyo y solo lo suyo —
  regla 7 —, talud arriba, pierde contacto, la basal, la plana como junta 1, el crítico entre las admitidas, la razón
  del RF-5, el vuelco sin filtro, la sensibilidad y la optimización lo ven, el probabilístico cuenta las excluidas),
  `test_scale_geometry.py` (cada parámetro gobierna cuando es el más restrictivo — regla 7 —, no agranda, varios: el
  menor, la grieta se escala, basal y encaje, plana 3D y por metro, peso con peso específico muestreado, la caché),
  `test_scale_validation.py` (los casos de la tabla).
- API: `test_scale_api.py` (leer y cambiar, un paso que se deshace, rechazar 0, rechazar con la persistencia activa,
  `maximize`, los valores actuales del bloque en vista y las filas grises con su motivo, la tabla con los excluidos).
- Ventana (offscreen): `test_scale_window.py` (las dos órdenes en el menú y el buscador, grises con su motivo, el
  diálogo del filtro cambia el modelo en un paso y «Seleccionar todo», la nota del vuelco, el diálogo de escalado con
  sus filas y «Bloque máximo», la barra de estado, la casilla de los excluidos en la tabla y el mensaje del RF-5,
  textos en español).
- Rendimiento: `test_scale_timing.py` (`TIMED`): el proyecto por defecto con filtro y escalado en < 400 ms.
- Idioma y tema: capturas en español e inglés, claro y oscuro, a 1366×768 en la validación; `test_i18n` con
  `es_scale`; la regla 9 sobre los ficheros nuevos.

## Cómo se conecta lo que falta (blandas)

- Spec 016 (informe): escribe, de cada rotura, `mode_filter` (si está aplicado, qué excluye) y `scale` (los límites
  usados) de su resultado, y las columnas «Factor de escalado» y «Escalado por» en el detalle de los bloques.

## Riesgos

- Plana por metro: los planos laterales quietos no pasan por el centro y OGR-CoreBlock 013 resuelve por barrido y
  bisección (46 pasos): más lento que la fórmula, pero un lote por tipo de bloque.
- Cuñas de encaje y con junta basal: el centro elegido (decisión 8) es el más alto de la cara del talud; sin fuente que
  lo fije, queda dicho en la spec para la revisión de la propietaria.
- Filas excluidas en el probabilístico: guardarlas aumenta el resultado en la proporción excluida (como mucho lo mismo
  que las admitidas).
