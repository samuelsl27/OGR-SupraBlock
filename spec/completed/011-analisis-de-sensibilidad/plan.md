# Plan 011 — Análisis de sensibilidad

Sin código. Cada apartado dice qué RF cubre. Paso 0 (regla 10) hecho el 2026-12-11: las dependencias duras (S-004 a
S-010) están hechas con la `v0.1.2` de OGR-CoreBlock fijada; ninguna es de OGR-CoreBlock. La spec se reevaluó ese
día (decisiones 1–8 de la spec).

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un paquete `core/sensitivity/` sin Qt**: el catálogo de variables de un bloque, la aplicación de un valor al modelo, el barrido, la propuesta de rango y la sección del fichero. La API lo expone y la ventana solo lo dibuja. | Construir el barrido en la ventana: la API y el MCP de la 017 no lo tendrían y nada se probaría sin Qt. | RF-4–RF-7, RF-15, RF-16 |
| **Cada punto es un modelo con el dato cambiado** (el `Project` inmutable con la sección cambiada por `dataclasses.replace`), calculado con las mismas funciones (`wedge_results`, `planar_results`, `toppling_results`) y las mismas opciones que `compute()` de cada análisis (ajustes, agua, cargas, sostenimiento). | Perturbar el dato dentro de los análisis: duplicaría su camino de opciones y el punto podría dejar de coincidir con el cálculo directo (requisito de identidad 1e-9). | RF-7, RF-13, NFR |
| **Solo la combinación del bloque**: un campo `only` en `WedgeOptions`, `PlanarOptions` y `TopplingOptions` (las parejas de juntas o las juntas que se calculan; `None`, todas) que filtra las combinaciones tras `combinations()`. Un test comprueba que el bloque sale igual con y sin filtro. La clave de la caché de formas de la cuña deja fuera lo que no cambia una forma (las propiedades de las juntas y el material): un barrido de una resistencia, del agua o del peso reutiliza las formas (≈ 20 % menos). | Calcular todos los bloques en cada punto: tres veces más lento en el tutorial 1 y mucho más con muchas juntas. Calcular muchos modelos a la vez: fuera (decisión 3). | RF-2, RF-7, NFR |
| **El bloque por su combinación** (`Block`: rotura, juntas, orientación basal o junta), tomado de la fila vista; en cada punto se busca la fila con esa combinación. | Por su identificador: los identificadores se renumeran cuando cambia qué bloques se forman. | RF-2, RF-10 |
| **El sostenimiento se resuelve una vez** (`resolved_support` con el modelo actual) y queda fijo; los bulones sin detalle (`bolt_details=False`). | Optimizar el espaciado en cada punto: la curva mezclaría el dato con otro sostenimiento en cada punto y tardaría minutos. | RF-7 |
| **Variables declaradas con clave estable** (`slope.face.dip`, `joint.4.cohesion`, `basal.1.dip`, `joint.2.spacing`, `base.2.cohesion`, `water.groundwater.hu`, `loads.seismic.horizontal`, `loads.application.sliding`…), su nombre como mensaje del núcleo (`sensitivity.*`, la ventana lo traduce con `tr()`; los nombres de parámetro como `Term`), su magnitud, la potencia de una unidad compuesta (la *a* de la curva potencial), su valor actual y su rango (`Rule` de los `FIELDS` de cada modelo y los `ParameterInfo` de OGR-CoreBlock 005). | Nombres escritos en la ventana: la API no podría nombrarlas. Rangos copiados aquí: se separarían de los del fichero y los diálogos (spec 002, RF-16). | RF-3–RF-5, RF-16 |
| **Una variable de junta cambia solo esa junta** (decisión 1): el modelo del punto da a la orientación una copia de su propiedad con el valor cambiado (clave libre); la base del vuelco, una copia de la propiedad de la base para la familia de la junta; el espaciado del vuelco es el de la familia de la junta. | Cambiar la propiedad compartida: la propietaria eligió la junta. | RF-4, RF-5, RF-7 |
| **Puntos fuera de rango sin valor**: cada valor se comprueba con la regla de su variable; uno que no cabe (el extremo abierto de la fricción) es un punto sin valor, como el que no forma bloque. El diálogo recorta el rango a los extremos y lo dice. | Lanzar un error: un extremo abierto alcanzado por el reparto del rango pararía todo el barrido. | RF-10, casos límite |
| **Resultado JSON** en unidades internas: el bloque, el título, el FS de diseño, la huella del modelo, y una curva por variable con sus valores, FS (nulo si no hay), estado (`ok`, `none`, `invalid`, `stable`), cortes con el FS de diseño (interpolación lineal entre dos puntos con valor) y cuentas. El vuelco en su tope de búsqueda (`limited == "upper"`, spec 006) cuenta como `stable`. | Devolver ∞ en el FS: no es JSON estricto (spec 001) y la ventana tendría que adivinar el motivo. | RF-9–RF-11, RF-16 |
| **Sección `sensitivity`, formato 11**: por rotura, `null` o los intervalos y las filas; huella del modelo vacía (no deja nada desfasado); la API la guarda como un paso «Sensitivity analysis» cuando el barrido termina. | Preferencias del usuario: el RF-15 dice el proyecto. No guardarlo como paso: un cambio del documento sin paso no se podría deshacer (B9). | RF-13, RF-15 |
| **Pestaña de gráfica propia con matplotlib** (`gui/sensitivity/chart.py`): marcadores, tramos cortados por `NaN`, línea del FS de diseño, triángulos en el borde superior para los puntos fuera de escala, cortes marcados, colores del tema (`theme_color`) como la gráfica de los editores de OGR-CoreBlock, números con punto decimal. Una pestaña cerrable por rotura (`sensitivity:wedge`…); un barrido nuevo de esa rotura la sustituye. | `ogr_ui.xy_chart`: abre una ventana aparte, sin datos al pasar el ratón ni cortes. La `Chart` de los editores de OGR-CoreBlock: sin marcadores, sin línea horizontal ni marcas de fuera de escala. La 014 generalizará la pieza (y si la necesita otro programa, se pide a la suite). | RF-8–RF-11, RF-14 |
| **Diálogo con `EditorDialog` de OGR-CoreBlock 016** y un editor propio: rotura, intervalos, tabla de filas (desplegable de variable con su clave en `itemData`, «desde» y «hasta» con `ValueBox` en la unidad del usuario, valor actual de solo lectura), añadir y borrar filas; motivo en línea y Aceptar gris mientras una fila no vale. | Un diálogo modal hecho a mano: los editores comunes ya cumplen B8 (seleccionar al entrar, Escape, validación en línea). | RF-3, RF-6 |
| **En segundo plano con `ogr_ui.background.run_task`**, con el progreso que el barrido da punto a punto y Cancelar que lanza `TaskCancelled` desde ese progreso; en los tests corre en línea. | Un hilo propio: `run_task` ya para de verdad y no deja publicar nada al cancelar. | RF-12 |
| **Órdenes**: «Sensitivity Analysis…» en «Análisis»; «Change Chart Data…», «Copy Chart Data», «Copy Chart Image», «Export Chart Data…», «Zoom All» y «Close Chart» en «Resultados», grises fuera de una pestaña de gráfica; la barra de la pestaña y su menú contextual usan las mismas `QAction`. «Copiar al portapapeles» del menú «Ver» copia también la gráfica activa. | Un menú «Gráfica» nuevo: cambiaría el orden de menús de la spec 001 antes de que la 014 decida cómo agrupar sus gráficas. | RF-1, RF-14 |
| **Tabla de la gráfica en la API** (`sensitivity_table`): «% del rango» y, por variable, su valor (en la unidad del proyecto) y su FS; textos con los decimales de las opciones para copiar (tabulado) y números para exportar con el CSV y el `.xlsx` de `api/export.py` (spec 010). | Escribir la tabla en la ventana: la exportación no se podría pedir por la API. | RF-14, RF-16 |
| **Gráfica desfasada y cambio de idioma**: la gráfica guarda la huella del modelo con que se calculó; si el modelo cambia, su título lo dice. El estado de la vista (`ViewState`) guarda los resultados de las gráficas abiertas y la ventana rehecha las vuelve a abrir. | Recalcular la gráfica en cada cambio: un barrido tarda segundos y el usuario no lo pidió. | Casos límite |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}` (el núcleo no importa Qt):

- `ogr_suprablock/core/sensitivity/__init__.py`
- `ogr_suprablock/core/sensitivity/variables.py` — `Block`, `block_of(analysis, row)`, `Variable`, `variables(project,
  block)`, `apply(project, block, key, value)`, `propose(variable)`, `PARAMETER_NAMES`. RF-2, RF-4–RF-7.
- `ogr_suprablock/core/sensitivity/sweep.py` — `Row`, `values(start, stop, intervals)`, `evaluate(...)`,
  `sweep(project, block, rows, intervals, cancelled, progress)`, `crossings`. RF-7, RF-9–RF-11, RF-13.
- `ogr_suprablock/core/sensitivity/section.py` — `Run`, `Sensitivity`, la sección `sensitivity` (huella vacía),
  registrada tras `views`; `core/project/fileformat.py`: formato 11 y la conversión 10 → 11;
  `core/project/sections.py`: el import que la registra. RF-15.
- `ogr_suprablock/core/wedge/analysis.py`, `core/planar/analysis.py`, `core/toppling/analysis.py` — el campo `only`.
- `ogr_suprablock/core/messages.py` — mensajes `sensitivity.*` (nombres de variable, motivos).
- `ogr_suprablock/api/ops/sensitivity.py` — `sensitivity_variables`, `sensitivity_run`, `sensitivity_table`,
  `sensitivity_export`; `api/ops/__init__.py` las registra. RF-15, RF-16.
- `ogr_suprablock/gui/sensitivity/dialog.py` — `SensitivityEditor`. RF-3, RF-6.
- `ogr_suprablock/gui/sensitivity/chart.py` — `SensitivityChart` (la figura) y `SensitivityTab` (barra y gráfica).
  RF-8–RF-11, RF-14.
- `ogr_suprablock/gui/views/controller.py` — abrir, sustituir y cerrar las pestañas de gráfica; su estado al rehacer la
  ventana; la imagen activa. `gui/main_window.py` — las órdenes y sus motivos; `gui/actions.py`, `gui/inventory.py`.
- `ogr_suprablock/i18n/es_sensitivity.py` — textos nuevos; `i18n/__init__.py` lo añade.

## Modelo de datos

Formato 11: sección `sensitivity` tras `views`.

```json
"sensitivity": {
  "wedge": {"intervals": 100, "rows": [{"variable": "joint.4.cohesion", "from": 0.0, "to": 10.0}]},
  "planar": null,
  "toppling": {"intervals": 50, "rows": [{"variable": "slope.face.dip", "from": 55.0, "to": 80.0},
                                         {"variable": "slope.base.inclination", "from": 30.0, "to": 50.0}]}
}
```

- Valores internos (kPa, m, grados); `intervals` entero de 1 a 1000; `from` ≠ `to`, finitos.
- La clave de variable es un texto: el fichero no comprueba que exista en el modelo (la junta 4 puede borrarse); el
  diálogo descarta al abrir las filas que ya no existen.
- Huella del modelo: `{}`. Huella del documento: todo.
- Conversión 10 → 11: las tres a `null`; `tests/data/format_v11.ogrsb`; los ficheros 1–10 abren convertidos y los
  tests que fijaban el formato 10 pasan al 11.

Resultado de un barrido (API, no se guarda en el fichero):

```json
{"analysis": "wedge", "block": {"joints": [3, 4], "basal": null, "joint": null}, "block_id": 3,
 "design_fs": 1.0, "intervals": 100, "model_fingerprint": "…",
 "curves": [{"variable": "joint.4.cohesion", "name": {"code": "sensitivity.joint_parameter", "fields": {…}},
             "label": "Joint 4 (45/052) · cohesion", "quantity": "stress", "power": 1.0,
             "from": 0.0, "to": 10.0, "current": 0.0,
             "values": [0.0, 0.1, …], "fs": [0.7002, …], "states": ["ok", …],
             "crossings": [4.56], "missing": 0, "stable": 0}]}
```

## Validación numérica

No hay fórmulas nuevas: cada punto es el cálculo de las specs 004–009.

| Caso | Fuente | Qué se compara | Tolerancia |
|---|---|---|---|
| Identidad | Specs 004–006 | Cada punto de un barrido (geometría, resistencia, agua, sismo, una por rotura) contra `compute()` del modelo con ese valor | 1e-9 relativo |
| Sin filtro | Specs 004–006 | El bloque con `only` contra el mismo bloque sin `only`, en el tutorial 1 y el proyecto por defecto | 1e-12 |
| Miller (1988) | Manual de verificación de rotura plana, problema 5 (tabla) | Altura de 3 a 30 m en 9 intervalos, plano a 50°, Barton-Bandis JRC 7: 1,158; 1,253; 1,395; 1,519 a 30, 15, 6 y 3 m | ±0,001 (tres decimales impresos) |
| Priest (1993) | Mismo manual, problema 6, figura de la sensibilidad (lectura gráfica) | Cohesión 0 → 4 t/m²: 0,905 → 1,195; fricción 28° → 36°: 0,977 → 1,283 | ±0,02 |
| Tutorial 5, cuña | Figura del tutorial (mínimo y máximo de sus ejes) | Cuña 3–4, cohesión de la junta 4 de 0 a 10 kPa: 0,700207538209709 → 1,10646717590659, recta | 1e-9; recta a 1e-9 |
| Tutorial 5, vuelco | Figura del tutorial (mínimo y máximo de sus ejes) | Buzamiento de la cara 55° → 80°: 1,37819838153973 y 0,689643797601471; base 30° → 50° sube; las dos curvas valen 0,722227901726882 al 60 % | 1e-6 (la búsqueda del FS del vuelco, spec 006) |

## Estrategia de tests

- Núcleo (sin Qt): `test_sensitivity_variables.py` (las listas de cada rotura según el modelo: longitud y berma
  automáticas, grieta, agua por método, sismo, junta basal; nombres en inglés; la aplicación de cada clave al modelo;
  una variable de junta no toca otra junta con la misma propiedad; la propuesta de RF-6), `test_sensitivity_sweep.py`
  (número de puntos, identidad, `only` igual a todo, puntos sin bloque, fuera de rango y estables, cortes, «desde» >
  «hasta», el modelo y los resultados no cambian, cancelar), `test_sensitivity_model.py` (sección, huella, formato 11,
  ficheros 1–10), `test_sensitivity_validation.py` (Miller, Priest, tutorial 5).
- API: `test_sensitivity_api.py` (variables del bloque crítico o de un identificador; barrido; el paso del historial y
  su deshacer; los resultados siguen actuales; un barrido cancelado no guarda nada; tabla y exportación CSV y `.xlsx`
  releída; errores por su ruta).
- Ventana (offscreen): `test_sensitivity_window.py` (la orden gris con su motivo y en el buscador; el diálogo con la
  rotura, los intervalos, la propuesta, la fila mala; la pestaña con su título; una y varias curvas, eje en unidad o
  en %; huecos, marcas de fuera de escala, línea de diseño y cortes; el dato al pasar el ratón; copiar datos e imagen,
  exportar con la pregunta contestada, encuadrar, cambiar los datos, cerrar; la gráfica desfasada; el cambio de
  idioma; textos en español).
- Rendimiento: `test_sensitivity_timing.py` (`TIMED`): una variable de 100 intervalos de la cuña del tutorial 1 en
  < 2,5 s.
- Idioma y tema: el diálogo y la pestaña en español e inglés, claro y oscuro, a 1366×768 (capturas de la validación);
  `test_i18n` con `es_sensitivity` y los nombres de parámetro; la regla 9 sobre los ficheros nuevos.

## Cómo se conecta lo que falta (blandas)

- Spec 012: `refresh_actions` añade el motivo «Solo en análisis determinista» a la orden cuando el ajuste del tipo de
  análisis exista; `sensitivity_run` lo rechaza con un mensaje del núcleo.
- Spec 014: añade a la pestaña de la gráfica su panel de opciones (ejes, paleta, marcadores, leyenda) y puede llevar
  la pieza de la gráfica a un módulo común con las suyas.
- Spec 018: añade al catálogo del vuelco la resistencia de la roca intacta.

## Riesgos

- Barridos largos con muchas juntas o con el vuelco (≈ 11 ms por punto): siempre en segundo plano con Cancelar.
- La figura de Priest se lee a ojo: tolerancia 0,02, y los valores calculados a mano en el test caen a menos de 0,005.
- matplotlib en la ventana: se importa al abrir la primera gráfica, no al arrancar (spec 001: arranque < 3 s).
