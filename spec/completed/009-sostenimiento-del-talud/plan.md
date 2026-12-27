# Plan 009 — Sostenimiento del talud

Sin código. Cada apartado dice qué RF cubre. Spec reevaluada el 2026-12-11 (la propietaria pidió reevaluarla,
planificarla y hacer todas sus tareas en una vez).

**Paso 0, dependencias (regla 10).** Comprobadas el 2026-12-11 con la `v0.1.2` de OGR-CoreBlock fijada e instalada
desde su etiqueta: C-006, C-008 y C-016b en la etiqueta; S-004–S-006 hechas; las blandas C-009, S-007 y S-008 hechas;
S-010 no (lo de dibujo pasa a ella, decisión 1 de la spec).

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Paquete `core/support/`**: `model.py` (los datos, sus valores por defecto, la tabla `FIELDS` de rangos que leen el fichero, la API y los diálogos), `section.py` (la sección `support`), `layout.py` (dónde están las cabezas y hacia dónde van), `blocks.py` (los bulones y la gunita sobre los bloques de la cuña y la plana), `toppling.py` (los bulones en la sección del vuelco), `optimize.py` (la búsqueda del espaciado). | Meter el sostenimiento en cada rotura: las tres comparten las mallas, los bulones sueltos y las propiedades. | RF-1–RF-18 |
| **La propiedad de bulón es del núcleo de este programa** (`BoltProperty` con la clave del tipo de OGR-CoreBlock 008, los seis parámetros de cada uno de los siete tipos, la tabla, activa, eficiencia y corte), convertida en la ventana a la del editor común. | Usar la `BoltProperty` de `ogr_coreblock.ui.editors.model`: su paquete importa Qt y el núcleo no puede (capas). Lo mismo hizo la 003 con las propiedades de junta. | RF-1, RF-4 |
| **Una sección `support` nueva** con `bolt_properties`, `patterns`, `spot_bolts` y `shotcrete`, y `settings.toppling.bolt_force_couple`. La longitud adherente infinita se escribe `null` (JSON estricto). La huella deja fuera nombres y colores, los espaciados de una malla optimizada (solo si la búsqueda se hace: R03-35, decisión 14 de la spec) y los datos de la optimización de una que no lo está, y la gunita sin aplicar. | Guardar el espaciado optimizado: es un resultado, no un dato (se recalcula con cada cambio, RF-16). | RF-1–RF-3, RF-14 |
| **Las cabezas** (`layout.py`): ĉ la cresta hacia la derecha (spec 002), ê en la cara perpendicular a la cresta alejándose de ella (en la del talud, hacia abajo; en la superior, hacia atrás); cabeza O + (i·Sh + dh)·ĉ + (j·Sv + dv)·ê; dirección −n̂ de la cara (normal) o la de su dirección e inmersión. Un bulón suelto es una malla de una cabeza (sus desfases son su posición). Para cada bloque solo se generan las cabezas de la caja de su polígono en la cara (i y j de la caja), y `bolt_crossing` decide. | Generar la malla sobre el rectángulo del talud: la referencia no la recorta (decisión 2 de la spec) y un bloque de 9000 tomaría miles de cabezas. | RF-5, RF-6, RF-9 |
| **Centrar la traza de la cuña en la cresta** (`wedge/geometry.py`, `_limited` y la cuña con junta basal): el segmento de la cresta entre las trazas de las dos juntas, centrado en el origen; sin traza en la cresta, la extensión, como antes. | Dejar la extensión centrada: cuenta mal los bulones de dos cuñas del tutorial 4 (decisión 3 de la spec; anomalía apuntada en ella). | RF-6 |
| **Bulones en la cuña y la plana** (`support_on_blocks`): por grupo de bloques, todas las parejas (bloque, cabeza) en un solo lote de `bolt_crossing`; la dirección de movimiento con `sliding_direction` (OGR-CoreBlock 006) de las fuerzas activas sin los bulones activos; `bolt_forces` por pareja con la propiedad de diseño (`design_bolts`); sumas activa y pasiva por bloque con `np.add.at`. La gunita con `shotcrete_force` sobre la cara del talud (resistencia de diseño, `design_shotcrete`); su peso al peso de diseño del bloque, también para el sismo. | `bolt_forces` con M bulones por bloque: cada bloque lleva un número distinto; la pareja como caso es el lote de M = 1. | RF-8, RF-10, RF-11, RF-21 |
| **Bulones en el vuelco** (`toppling_bolts`): cada fila j de una malla (y cada bulón suelto) es una fuerza por metro en su cabeza: en la cara del talud, a h = w·(−ê_z) bajo la cresta; en la superior, a d = w·(ê·atrás) de la cresta; el punto en lo alto del bloque bajo él con `point_u` de la 008; dirección (b̂·atrás, b̂_z); valor n_fila · T / L (n_fila, las cabezas de la fila con |i·Sh + dh| ≤ L/2; con la longitud automática, T / Sh; un bulón suelto, T / L o T); T del diagrama (`force_diagram`) donde cruza la base escalonada; si su extremo cae dentro de otro bloque, solo con el par (RF-14): +F en la cabeza y −F en el extremo, con T donde sale del bloque de la cabeza. Entran por `TopplingOptions.active` junto a las demás. | La capacidad / el espaciado: falla el tutorial 4 con 1,5 m (decisión 5 de la spec). | RF-13, RF-14 |
| **La optimización** (`optimize.py`, `resolved_support`): con una sola malla optimizada, primero sin bulones (si cumple, el mayor espaciado); luego k = 1, 2, … con Sh = k·Δ, Sv = Sh / r mientras el FS mínimo de cada rotura activa sea ≥ FS de diseño; hasta la mayor dimensión de la cara. Cada evaluación llama a las tres roturas con la malla fija; la geometría de las cuñas se guarda entre llamadas (memoria de las dos últimas pendientes y juntas). El resultado se guarda por huella del modelo: la primera rotura que lo pide lo calcula, con progreso y Cancelar del anfitrión, y las otras lo reutilizan. | Una búsqueda binaria: si el FS no es monótono da otro espaciado que la referencia (decisión 7 de la spec). Un análisis «optimización» registrado aparte: pondría una casilla en «Análisis» que no es un análisis. | RF-15–RF-17 |
| **Resultados**: el resumen de cada rotura da `support` (como el fichero) y `optimization` (`found`, `without_bolts`, `horizontal_spacing`, `vertical_spacing`, `min_fs` de cada rotura con el espaciado aplicado, `reason`); la cuña y la plana, por bloque, `support: {bolts: [{source, head, exit, inside, anchored, capacity, efficiency, deformation, failure, magnitude, force, active}], active, passive, shotcrete: {traces, force, weight}}`; el vuelco, por bloque, `bolt_forces` ([{source, force [fx, fz], point [x, z]}]) y por junta `notes` (la gunita, RF-12). `favourable` lleva `"passive_support"` y `"shotcrete"`, y `"active_bolts"` cuando empujan en contra. | Solo el FS: la 010 dibuja y la 016 informa. | RF-12, RF-19, RF-20 |
| **Formato 9** con la conversión 8 → 9 (la sección por defecto y la casilla sin marcar); `tests/data/format_v9.ogrsb`. | Leerla como opcional: cada cambio sube la versión (spec 001). | RF-3 |
| **API** (`api/ops/support.py`): `support_get`, `bolt_properties_set(properties)` («Bolt properties»), `bolt_patterns_set(patterns)` («Bolt patterns»), `spot_bolts_set(bolts)` («Spot bolts»), `shotcrete_set(...)` («Shotcrete»); `settings_set(bolt_force_couple=…)`. Cada una lee otra vez el conjunto (comprobado por su ruta) y no hace paso si nada cambia. Una propiedad en uso no se borra. | Una operación por campo: cada diálogo hace un paso. | RF-2, RF-22, RF-24 |
| **Ventana** (`gui/support_dialogs.py`): el menú «Support» con «Bolt Properties…» (el editor común de OGR-CoreBlock 016b con quién usa cada propiedad), «Bolt Patterns…» (lista y detalle; la optimización gris con su porqué con varias mallas; los espaciados grises mientras se optimizan), «Spot Bolts…» (tabla) y «Shotcrete…» (casilla y el editor común, con la nota del vuelco); la casilla del par en «Ajustes del proyecto > Vuelco», gris sin bulones; el espaciado optimizado en la barra de estado; con una malla optimizada el recálculo va en segundo plano. | Un solo diálogo de sostenimiento: la referencia tiene cuatro y el usuario los busca por su nombre. | RF-4, RF-7, RF-9, RF-14, RF-16, RF-18, RF-23 |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}`. `core` no importa Qt ni las unidades; sí `ogr_coreblock.support` y
`ogr_coreblock.design`.

- `ogr_suprablock/core/support/__init__.py`, `model.py`, `section.py`, `layout.py`, `blocks.py`, `toppling.py`,
  `optimize.py`. RF-1–RF-21.
- `ogr_suprablock/core/project/sections.py` (la casilla del par y el registro), `fileformat.py` (formato 9). RF-3,
  RF-14.
- `ogr_suprablock/core/wedge/geometry.py`, `wedge/basal.py` (centrado), `wedge/analysis.py`, `planar/analysis.py`,
  `toppling/analysis.py` (el sostenimiento en el equilibrio y en el resultado; la memoria de la geometría). RF-6,
  RF-8, RF-11–RF-13, RF-19, RF-20.
- `ogr_suprablock/core/messages.py`: `support.*`.
- `ogr_suprablock/api/ops/support.py` (nuevo), `ops/__init__.py`, `ops/settings.py`. RF-22, RF-24.
- `ogr_suprablock/gui/support_dialogs.py` (nuevo), `actions.py`, `inventory.py`, `main_window.py`,
  `project_settings.py`. RF-4, RF-7, RF-9, RF-14, RF-16, RF-18, RF-23.
- `ogr_suprablock/i18n/es_support.py` (nuevo), `__init__.py`, `es_messages.py`.
- `tests/`: `test_support_model.py`, `test_support_layout.py`, `test_support_forces.py`, `test_support_toppling.py`,
  `test_support_optimize.py`, `test_support_validation.py`, `test_support_api.py`, `test_support_dialogs.py`,
  `test_support_timing.py`, `data/format_v9.ogrsb`; se adaptan los que fijaban el formato 8.

## Modelo de datos

Fichero, versión 9 (unidades internas: grados, kN, kN/m, kPa, kN/m³, m):

```
"support": {
  "bolt_properties": [{"key": "b1", "name": "Bolt property 1", "colour": "#0072b2",
                       "kind": "mechanically_anchored",
                       "parameters": {"simple_bolt_force": [100, 0, 0, 0, null, 0], …siete tipos…},
                       "table": [[0.0, 0.0], …], "active": true, "use_efficiency": true,
                       "efficiency": "cosine", "use_shear": false}],
  "patterns": [{"property": "b1", "length": 15.0, "orientation": "normal", "trend": 5.0, "plunge": 25.0,
                "face": "slope_face", "horizontal_spacing": 0.5, "vertical_spacing": 0.5,
                "horizontal_offset": 0.0, "vertical_offset": 0.0,
                "optimize": false, "layout": "square", "interval": 0.5, "ratio": 1.0}],
  "spot_bolts": [{"property": "b1", "length": 15.0, "orientation": "normal", "trend": 5.0, "plunge": 25.0,
                  "face": "slope_face", "horizontal": 0.0, "vertical": 0.0}],
  "shotcrete": {"apply": false, "thickness": 0.1, "strength": 1000.0, "unit_weight": 26.0}
},
"settings": {… "toppling": {"block_generation": "equal_area", "bolt_force_couple": false}}
```

`kind`: las claves de `BOLT_TYPES` de OGR-CoreBlock 008; `efficiency`: `"cosine"`, `"linear"`, `"binary"`;
`orientation`: `"normal"`, `"trend_plunge"`; `face`: `"slope_face"`, `"upper_face"`; `layout`: `"square"`,
`"rectangle"`. La conversión 8 → 9 añade la sección por defecto y la casilla, y dice «Convertido del formato 8 al 9».

## Validación numérica

Las de la tabla de la spec, con sus tolerancias, en `test_support_validation.py`, por el modelo del sostenimiento
(mallas, bulones sueltos, gunita) y el cálculo de cada rotura; las geometrías, los bulones y los resultados de los
modelos y manuales de la referencia escritos en números (regla 9). Los prototipos del 2026-12-11 dieron: tutorial 4
con 2 m, 25/69/75 bulones y 215 en la plana (2,2199, 2,0789, 2,4317; 1,0155) y el vuelco 2,0931; con 1,5 m, 47 en la
cuña 1–3 (3,7805), 373 en la plana (1,3201) y el vuelco 2,8988; gunita 2,1501 y 0,8371; el manual de rotura plana, los
12 casos probados iguales a 4 decimales. El tutorial 9 (284 juntas en 8 familias, 9230 cuñas; la referencia dice
9233) **no** sirve: sin sostenimiento la plana y el vuelco ya no dan sus FS (decisión 11 de la spec, anomalía); la
optimización se prueba con su regla sobre el tutorial 4.

## Estrategia de tests

- Núcleo (sin Qt): modelo, rangos y propiedad inexistente (RF-1, RF-2); sección, huella y formato 9 (RF-3); cabezas
  a mano (cara del talud y superior, normal y dirección, desfases, bulón suelto; RF-5, RF-6, RF-9); centrado de la
  cuña; fuerzas en cuña y plana con soluciones cerradas (bulón activo simple = carga puntual; pasivo; corto, sin
  anclaje; paralelo a la junta; RF-8); gunita (trazas, peso, sin juntas en la cara; RF-11); vuelco por filas (fila a
  mano, n_fila / L, por metro, anclado debajo o dentro, par; RF-13, RF-14); normas (RF-21); optimización con una
  pendiente pequeña (k a mano, no encontrada, alcanzada sin bulones, varias mallas; RF-15–RF-18); resultados y lo
  favorable (RF-19, RF-20); regla 7: cada dato mueve el número.
- API: get y los cuatro set, pasos con nombre, deshacer, rechazo por su ruta, propiedad en uso (RF-22, RF-24).
- Ventana (offscreen): los cuatro diálogos y sus grises con porqué, la casilla del par, la barra de estado, el menú y
  el buscador (RF-4, RF-7, RF-9, RF-14, RF-16, RF-18, RF-23).
- Idioma y tema: `test_i18n` y capturas offscreen en los dos idiomas y temas.
- Tiempos (`TIMED`): la malla de 0,5 m en el proyecto por defecto < 400 ms; el tutorial 9.

## Riesgos

- El tutorial 9 queda fuera de la validación por la anomalía de la decisión 11 de la spec (proyectos con muchas
  familias: specs 003, 005 y 006); se avisa a la propietaria.
- Con muchos bulones, una búsqueda con intervalo pequeño en un proyecto de miles de cuñas tarda (el tutorial 9: ~10 s
  por prueba con 1 m); va en segundo plano con progreso y Cancelar, y sin el detalle de cada bulón.
- La regla de la decisión 2 sale de seis números de un tutorial: si la referencia publica su malla, se reabre.
- El test de tiempos del vuelco de la 006 (`test_10_orientations…`, 400 ms) ya falla en este PC antes de esta spec
  (0,45–0,49 s): anomalía apuntada, no se toca sin avisar; esta spec no debe hacerlo más lento.
