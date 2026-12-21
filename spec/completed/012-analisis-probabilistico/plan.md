# Plan 012 — Análisis probabilístico

Sin código. Cada apartado dice qué RF cubre. Paso 0 (regla 10) hecho el 2026-12-11: las dependencias duras (C-010,
C-016c, S-002 a S-010) están hechas con la `v0.1.2` de OGR-CoreBlock fijada. La spec se reevaluó ese día (decisiones
1–17 de la spec).

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un valor `Distribution` del núcleo de este programa** (`core/probabilistic/distribution.py`): tipo (las claves de `DISTRIBUTIONS` de OGR-CoreBlock 010: `normal`, `lognormal`…), desviación y relativos; la media es el valor del dato. Se lee y se escribe con su ruta; `problem(mean)` pregunta a `check_distribution` del núcleo si se define. | Guardar `DistributionValue` del editor común: vive en la capa `ui` de OGR-CoreBlock, que el núcleo de este programa no importa. | RF-2–RF-4, RF-22 |
| **Cada dato lleva su distribución en su sección** (decisión 6): `Slope`, `Water` y `Loads` con `distributions`, pares (clave del dato, distribución) ordenados (hashables: la geometría del talud se guarda en caché por su valor); la carga puntual con la de su magnitud; la propiedad de junta con las de sus parámetros y ondulación, `correlate` y `correlation`; la orientación con `dip_stats`, `dip_direction_stats` y `fisher`; la familia con `statistics` (`dip_dip_direction` o `fisher`) y `fisher_option` (`std` o `k`). | Una sección `statistics` aparte con claves: las filas de orientaciones y de cargas puntuales se renumeran al borrar o importar y la distribución quedaría en otra fila. | RF-2–RF-4, RF-20, RF-22 |
| **La huella del modelo no cambia en determinista**: cada sección deja fuera sus distribuciones y los ajustes de estadística, y `model_fingerprint` añade una entrada `probabilistic` (todas las distribuciones, método, muestras y semilla constante) solo cuando el análisis es probabilístico. | Meter las distribuciones en la huella de su sección: los resultados deterministas de los ficheros 1–11 quedarían desfasados al abrirlos, y cambiar una distribución en determinista desfasaría resultados que no dependen de ella. | RF-6, RF-22 |
| **Ajustes**: `Settings` con `probabilistic`, `sampling` (`latin_hypercube`, `monte_carlo`), `samples` (1–1 000 000), `constant_seed` y `seed` (10116, `DEFAULT_SEED` del núcleo). | Un ajuste aparte del proyecto: el RF-1 los pone en «Ajustes del proyecto», con los demás. | RF-1, RF-9 |
| **El catálogo de variables** (`core/probabilistic/variables.py`): de un proyecto, las variables que se muestrean, con clave estable (`slope.face.dip`, `water.groundwater.hu`, `loads.application.sliding`, `loads.point_loads.0.magnitude`, `property.p1.friction_angle`, `property.p1.waviness`, `orientation.f1.1`, `orientation.basal.0`), nombre (mensaje del núcleo), magnitud y la variable de OGR-CoreBlock (`RandomVariable`, `FisherVariable`, `PlaneVariable`) con la `Correlation` de cada propiedad de Mohr-Coulomb. Solo las que se usan (familia incluida, grieta existente, método de agua, longitud dada) y con distribución que varía. | Muestrear todo dato con distribución: la tabla mostraría columnas que no mueven nada (RF-6, casos límite). | RF-2–RF-4, RF-6, RF-7 |
| **El plan de muestreo del núcleo**: `Sampling(variables, método, semilla, correlaciones).draw(N)`; una secuencia por variable, derivada de la semilla y de la clave (OGR-CoreBlock 010, RF-11). El modelo de una muestra es el proyecto con los valores puestos (`sample_project`), sin optimización del sostenimiento (decisión 10). | Muestrear aquí: el núcleo ya lo hace y lo valida. | RF-7, RF-9 |
| **El anfitrión del cálculo elige el camino**: en probabilístico, `compute()` llama a `probabilistic.run(project, rotura)` en lugar del `compute` de la rotura; con semilla variable, la elige una vez (reloj) antes de las roturas (decisión 9). Cada muestra se calcula con el mismo `compute` de su rotura sobre su modelo: identidad con el determinista. | Que cada análisis compruebe el tipo: tres sitios que cambiar y la semilla variable sería distinta en cada rotura. | RF-7, RF-9, RF-10 |
| **Procesos en paralelo** (decisión 2, `core/probabilistic/pool.py`): un `ProcessPoolExecutor` perezoso y persistente (núcleos − 1, como mucho 16), tareas de 25 muestras con el modelo escrito como el fichero (JSON) y leído y guardado en caché en cada proceso; el progreso y Cancelar se leen entre tareas; al cancelar se cancelan las pendientes. En serie si hay menos de 200 muestras o un proceso. Los resultados se ordenan por muestra: el mismo resultado bit a bit en serie y en paralelo. Los procesos se crean con un hilo de BLAS en el entorno (decisión 18 de la spec, 2026-12-21). | Hilos: el cálculo es NumPy de lotes pequeños y retiene el GIL (medido: no escala). Vectorizar los análisis sobre muestras: reescribirlos (fuera, como en la spec 011). | RF-8, NFR |
| **Resultado JSON** de cada rotura: la forma del determinista (las filas en `wedges`, `blocks` u `orientations`, `critical`, `min_fs`, `reason`, los resúmenes de agua, cargas y sostenimiento) con una fila por bloque muestreado (decisión 11: su fila determinista, `id` 1…M, `sample`, `sampled` y `context`), y `probabilistic`: método, muestras, semilla, variables (clave, nombre, magnitud), valores N × C, generados, el resultado completo del bloque medio y el resumen. La fila del vuelco sin `blocks`. | Un resultado de otra forma: las vistas, la tabla, el filtro y la estereográfica de la spec 010 tendrían que aprender otra. | RF-10, RF-11, RF-16, RF-22 |
| **El resumen** (`core/probabilistic/summary.py`): los FS de los bloques generados (NaN el que no se forma; ∞ el infinitamente estable y el vuelco en su tope, decisión de la spec 011) a `fs_statistics` de OGR-CoreBlock 010; los índices de RF-17 con `reliability_index(μ/FS_d, σ/FS_d)`; con tope (RF-14), los FS recortados a `value_statistics` y el índice del mismo modo. | Escribir aquí la cuenta: el núcleo la tiene validada (Hoek 2007). | RF-11, RF-13, RF-14, RF-17 |
| **Formato 12**: las secciones `slope`, `water`, `loads`, `joints`, `settings` y `views` con sus campos nuevos; la conversión 11 → 12 los añade vacíos y en determinista; `tests/data/format_v12.ogrsb`. | Campos opcionales sin versión: el lector de cada sección exige sus claves exactas (spec 001, decisión 26). | RF-22 |
| **API**: `settings_get`/`settings_set` con la estadística; `slope_geometry_set`, `slope_properties_set`, `point_loads_set` y `force_application_set` con `distributions`; las propiedades y familias se escriben como el fichero (con su estadística); `random_variables` (las variables y si se usan), `probabilistic_summary` (por rotura, con `cap`) y `probabilistic_sample` (el modelo de una muestra). | Una operación de distribución por dato: el diálogo cambia varias a la vez y cada cambio es un paso (RF-20 de la spec 001). | RF-21 |
| **La ventana**: página «Estadística» de los ajustes; un botón de distribución reutilizable (`gui/probabilistic/distribution.py`) junto a cada dato, visible solo en probabilístico, que abre `DistributionDialog` del núcleo; la tabla común de orientaciones con `set_statistics` y el editor común de propiedades con `probabilistic=True`; el diálogo «Estadística de juntas». | Un diálogo único de variables: el RF-2 y la referencia ponen la distribución junto a su dato. | RF-1–RF-5, RF-20 |
| **Vistas** (spec 010): el título con la probabilidad y su criterio (`fs_title`), por ciento según la opción nueva `results.probability_percent` de las opciones de presentación; la tabla con «Sample» y una columna por variable (dinámicas, no se guardan en las columnas elegidas); el bloque muestreado se dibuja con el modelo de su muestra (`sample_project`, en caché) y el vuelco rehace su fila al verla; «Ver el de FS medio» / «Ver el de FS mínimo» cambian de bloque. | Dibujar la muestra con el modelo medio: la cara y las juntas no serían las de ese bloque. | RF-15, RF-16 |
| **Resumen probabilístico**: ventana no modal (`gui/probabilistic/summary.py`) con una columna por rotura, la casilla del tope y copiar; en «Resultados» y el buscador de órdenes. | Ponerlo en la tabla de resultados: no cabe y la 014 lo pondrá al pie de sus gráficas. | RF-19 |
| **Progreso por rotura**: `install_progress(phase=…, phase_texts=…)` de `ogr_ui.background` con la rotura en curso («Wedge: sample»); el cálculo largo en probabilístico va siempre en segundo plano (`run_task`). | Un diálogo propio: `run_task` ya para de verdad y no deja publicar nada al cancelar. | RF-8 |
| **Grises**: el análisis de sensibilidad y la casilla de optimización dicen «Solo en análisis determinista»; `sensitivity_run` lo rechaza con un mensaje. | Ocultarlos: B6 pide decir por qué. | RF-18 |
| **Importación de planos medios con su K**: con «means», la familia importada toma Fisher con K y cada orientación la K de `set_statistics`. | Dejarlo para la 013: es lo recibido de la spec 003. | RF-20 |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}` (el núcleo no importa Qt):

- `core/probabilistic/__init__.py`
- `core/probabilistic/distribution.py` — `Distribution`, `KINDS`, `read_distribution`, `write_distribution`,
  `read_distributions`, `write_distributions`, `problem`. RF-2, RF-22.
- `core/slope/model.py`, `core/slope/section.py` — `distributions` y `DISTRIBUTED`; `core/water/…`, `core/loads/…`,
  `core/joints/…` igual; `core/project/sections.py` — los ajustes de estadística; `core/views/model.py` — la opción
  `results.probability_percent`; `core/project/fileformat.py` — formato 12. RF-1–RF-4, RF-15, RF-22.
- `core/probabilistic/variables.py` — `Variable`, `random_variables(project)`, `sampling(project, seed)`,
  `draw(project, seed)`, `sample_project(project, names, values)`, `fingerprint_data(project)`. RF-3, RF-4, RF-6, RF-7.
- `core/probabilistic/pool.py` — `workers()`, `evaluate(model, analysis, names, values, cancelled, progress)`. RF-8.
- `core/probabilistic/run.py` — `run(project, analysis, cancelled, progress)`, `chosen_seed(project)`,
  `full_row(project, data, analysis, row)`, `current_phase()`. RF-7–RF-12, RF-16.
- `core/probabilistic/summary.py` — `summary(data, cap=None)`. RF-11, RF-13, RF-14, RF-17.
- `core/project/compute.py` — el camino probabilístico y la semilla; `core/project/fingerprint.py` — la entrada
  `probabilistic`. RF-7, RF-9.
- `core/views/columns.py` — la columna «Sample», las columnas de variables y el contexto de la fila. RF-16.
- `core/joints/importing.py` — Fisher con K al importar medias. RF-20.
- `core/messages.py` — mensajes `probabilistic.*`.
- `api/ops/probabilistic.py` — `random_variables`, `probabilistic_summary`, `probabilistic_sample`; `api/ops/settings.py`,
  `api/ops/slope.py`, `api/ops/loads.py`, `api/ops/results.py`, `api/ops/sensitivity.py` cambiados. RF-18, RF-21.
- `gui/project_settings.py` — `StatisticsPage`. RF-1.
- `gui/probabilistic/distribution.py` — `DistributionButton`. RF-2.
- `gui/slope_dialogs.py`, `gui/water_dialogs.py`, `gui/load_dialogs.py`, `gui/joint_dialogs.py`, `gui/support_dialogs.py`
  — los botones, la estadística de orientaciones y propiedades y el gris de la optimización. RF-2–RF-4, RF-18, RF-20.
- `gui/probabilistic/joint_statistics.py` — `JointStatisticsEditor`. RF-5.
- `gui/probabilistic/summary.py` — `SummaryWindow`. RF-14, RF-17, RF-19.
- `gui/views/common.py`, `gui/views/controller.py`, `gui/views/display_dialog.py`, `gui/main_window.py`,
  `gui/actions.py`, `gui/inventory.py`, `gui/app.py` — título, tabla, muestra vista, medio/mínimo, órdenes, grises,
  progreso. RF-8, RF-15, RF-16, RF-18, RF-19.
- `i18n/es_probabilistic.py` — textos nuevos.

## Modelo de datos

Formato 12. Unidades internas. Una distribución: `{"kind": "normal", "std": 3.0, "relative_minimum": 9.0,
"relative_maximum": 9.0}` (`kind` una de `none`, `normal`, `uniform`, `triangular`, `beta`, `exponential`,
`lognormal`, `gamma`; números finitos ≥ 0).

```json
"settings": {…, "statistics": {"probabilistic": false, "sampling": "latin_hypercube", "samples": 1000,
                               "constant_seed": true, "seed": 10116}},
"slope":    {…, "distributions": {"face.dip": {…}, "upper_face.dip": {…}}},
"water":    {…, "distributions": {"groundwater.hu": {…}}},
"loads":    {…, "point_loads": [{…, "distribution": null}], "distributions": {"application.sliding": {…}}},
"joints":   {"properties": [{…, "statistics": {"distributions": {"friction_angle": {…}}, "correlate": false,
                                               "correlation": -0.5}}],
             "families": [{…, "statistics": {"method": "fisher", "fisher_option": "std"},
                           "orientations": [{…, "statistics": {"dip": null, "dip_direction": null, "fisher": 7.0}}]}],
             "basal": {…, "statistics": {…}, "orientations": [{…, "statistics": {…}}]}},
"views":    {…, "display": {…, "results": {"probability_percent": false}}}
```

- Claves admitidas: talud `face.dip`, `face.dip_direction`, `face.height`, `face.length`, `upper_face.dip`,
  `upper_face.dip_direction`, `upper_face.bench_width`, `base.inclination`, `tension_crack.dip`,
  `tension_crack.dip_direction`, `tension_crack.distance`, `material.unit_weight`; agua `ponded.elevation`,
  `groundwater.elevation`, `groundwater.hu`; cargas `application.sliding`; propiedad: las claves de parámetro de los tres
  modelos y `waviness`. Una clave desconocida se rechaza por su ruta.
- `fisher`: la desviación en grados o la K, según `fisher_option` de la familia; `null` o 0, fija.
- Conversión 11 → 12: todo vacío, `null` o por defecto; determinista. Los ficheros 1–11 abren convertidos; los tests
  que fijaban el formato 11 pasan al 12.

Resultado probabilístico de una rotura (no cambia el formato: los resultados son datos JSON):

```json
{"design_fs": 1.0, "wedges": [{"id": 1, "sample": 1, "joints": [1, 3], "fs": 1.34, …,
                               "sampled": {"slope.face.dip": 73.53, …}, "context": {"slope_height": 20.0, …}}],
 "critical": 412, "min_fs": 0.61, "reason": null, "skipped": [],
 "probabilistic": {"method": "latin_hypercube", "samples": 1000, "seed": 10116, "generated": 6000,
                   "variables": [{"key": "slope.face.dip", "name": {…}, "quantity": "angle"}],
                   "values": [[73.53, …], …], "mean": {…resultado determinista del modelo…},
                   "summary": {"generated": 6000, "valid": 3260, "invalid": 2740, "failed": 2049, "stable": 1211,
                               "infinite": 1, "probability_of_failure": 0.3415, "probability_of_sliding": 0.6285,
                               "mean": 1.29, "std": 3.6, "minimum": 0.61, "maximum": 48.2,
                               "reliability_normal": 0.08, "reliability_lognormal": -0.41}}}
```

## Validación numérica

| Caso | Fuente | Qué se compara | Tolerancia |
|---|---|---|---|
| Cuenta y tope | Resultados por lotes del tutorial 6 (1634 FS de cuña, 500 × 6 generados); captura 162 | PF 0,3433, P desl. 0,6304; con tope 100: media 1,3523, desviación 4,3512, mín. 0,5903, máx. 100, RI lognormal −0,5857 | 5e-5 (cuatro decimales) |
| Cuenta | Resultados por lotes del tutorial 5 | 1033/3000, 471/2000, 487/2000 | exacto |
| Bloque medio | Resultados por lotes del tutorial 5 (última fila de cada rotura) | Cuñas 1–3 1,31387316799146, 1–4 y 3–4 0,83909963117728; plana 0,83909963117728; vuelco 0,820387948987517 | 1e-9; vuelco 1e-6 |
| Tutorial 5 | Texto del tutorial 5 | PF 0,342 / 0,236 / 0,243 con 1000 muestras de hipercubo latino | ±3 errores estándar binomiales (n = 1000) |
| Identidad | Specs 004–006 | Desviaciones nulas: cada muestra igual al determinista; PF 0 o 1 | 1e-12 |
| Solución cerrada | Plano seco, FS = tan φ/tan ψ | P(φ < ψ) de la normal truncada con 2000 muestras de hipercubo latino | ±0,001 |
| Distribuciones | Resultados por lotes del tutorial 5 (499 muestras) | Ángulo de la cara superior, buzamiento de deslizamiento y FS de la plana, KS de dos muestras | nivel 0,01 |
| Paralelo | — | El mismo resultado en serie y en paralelo; la misma semilla, los mismos números | bit a bit |

## Estrategia de tests

- Núcleo (sin Qt): `test_probabilistic_model.py` (la distribución, las claves de cada sección, ida y vuelta, rutas de
  error, huella sin cambiar en determinista, formato 12 y ficheros 1–11), `test_probabilistic_variables.py` (el
  catálogo según el modelo, Fisher y buzamiento-dirección, correlación, el modelo de una muestra, misma semilla mismos
  números, una variable más no cambia las otras), `test_probabilistic_run.py` (las filas y su numeración, los
  recuentos, el bloque medio, la semilla variable elegida una vez, cancelar, en serie igual que en paralelo, sin
  variables, ninguna muestra forma bloque, infinitamente estables, la fila del vuelco rehecha),
  `test_probabilistic_summary.py` (los recuentos, el tope, los índices), `test_probabilistic_validation.py` (los
  casos de la tabla).
- API: `test_probabilistic_api.py` (los ajustes, las distribuciones por operación y su paso del historial, las
  variables, el resumen con y sin tope, el modelo de una muestra, la tabla con «Sample» y variables, la sensibilidad
  rechazada).
- Ventana (offscreen): `test_probabilistic_window.py` (la página de ajustes y su confirmación, los botones de
  distribución visibles solo en probabilístico y su efecto en el modelo, la estadística de orientaciones y de
  propiedades, el diálogo de estadística de juntas con copiar, pegar y 3σ, el título con la probabilidad en tanto por
  uno y por ciento, la tabla, la muestra vista y medio/mínimo, el resumen y su tope, los grises con su motivo, textos
  en español).
- Rendimiento: `test_probabilistic_timing.py` (`TIMED`): 1000 muestras × 3 roturas del tutorial 5 en < 10 s.
- Idioma y tema: capturas en español e inglés, claro y oscuro, a 1366×768 en la validación; `test_i18n` con
  `es_probabilistic`; la regla 9 sobre los ficheros nuevos.

## Cómo se conecta lo que falta (blandas)

- Spec 015: los bloques que excluya el filtro de modos se cuentan como inválidos al construir la lista de FS del
  resumen (`summary`), con el filtro en las opciones del cálculo de cada muestra.
- Spec 018: la resistencia de la roca intacta entra en `DISTRIBUTED` del talud y en el catálogo.
- Specs 013 y 014: usan `probabilistic.values` y las filas muestreadas; la 014 pone el resumen al pie de sus gráficas.

## Riesgos

- Procesos en Windows: arrancan importando el paquete (≈ 2 s la primera vez); el grupo se guarda vivo y se cierra al
  salir. El módulo principal ya protege su arranque (`if __name__ == "__main__"`).
- Tamaño de los resultados: ~2 KB por fila de cuña; el vuelco sin su lista de bloques. Con 10 000 muestras y muchas
  juntas el fichero crece a decenas de MB (se dice en el resumen cuántas filas hay).
- La comparación con el tutorial 5 depende de su generador: por eso tolerancia estadística, y la cuenta y el bloque
  medio, exactos, se comparan aparte.
