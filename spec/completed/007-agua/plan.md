# Plan 007 — Agua

Sin código. Cada apartado dice qué RF cubre. Spec reevaluada el 2026-12-11 (la propietaria pidió
reevaluarla, planificarla y hacer todas sus tareas en una vez; decisiones 1–3 suyas).

**Paso 0, dependencias (regla 10).** Comprobadas el 2026-12-11 con la `v0.1.2` de OGR-CoreBlock fijada e
instalada desde su etiqueta: C-005, C-006 y C-007 en la etiqueta; S-003–S-006 hechas; las blandas C-009,
C-012 y C-016a en la etiqueta, usadas desde el principio.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Paquete `core/water/`**: `model.py` (los datos, sus valores por defecto y sus rangos, la tabla `FIELDS` que leen el fichero, la API y el diálogo, como `core/slope/model.py`), `section.py` (la sección `water` del proyecto), `pressure.py` (la presión de cada método en cualquier punto: cotas, sección x, superficie prolongada), `blocks.py` (la fuerza de agua sobre las caras de los bloques de la cuña y la plana) y `toppling.py` (las fuerzas del vuelco en la sección). | Meter el agua en cada rotura: las tres comparten el modelo, la presión y la superficie; repetirlo en tres sitios es lo que la spec 004 evitó con `property_arrays`. | RF-1–RF-16 |
| **Una sección `water` nueva** (no dentro de `slope`): `ponded {apply, elevation, unit_weight}`, `groundwater {method, elevation, unit_weight, hu}`, `tension_crack {apply, pressure}`, `phreatic_surface [[x, z], …]`. La huella deja fuera lo que el método no usa (la cota sin «Cota», la superficie sin «Superficie freática», Hu y γw con seco o presión por junta, la presión de la grieta sin presión por junta, el agua encharcada sin marcar). | Añadir grupos a `slope`: su diálogo de geometría no los edita, su huella y su conversión se mezclarían, y la API de la 017 nombra «agua y superficie freática» aparte. | RF-1, RF-5, RF-17 |
| **El agua de la propiedad de junta** en `JointProperty.apply_water` (bool, `True`) y `water_pressure` (kPa, 0), escrita en el fichero como `"water": {"apply", "pressure"}` de cada propiedad; en la huella con los demás datos de las propiedades usadas. | Una tabla aparte de clave de propiedad → agua: la propiedad ya es la unidad que se copia, se reemplaza y se borra (spec 003). | RF-4, RF-12 |
| **Presión en los vértices, exacta**: cota y agua encharcada, `water_table_pressure` de OGR-CoreBlock 007 en los vértices de cada polígono; superficie freática, cada cara se corta (Sutherland–Hodgman, polígonos convexos) por los planos verticales x = xₖ de los puntos de la superficie que caen dentro de ella y cada trozo lleva `water_surface_pressure` en sus vértices; un polígono justo sobre un corte no se parte (se cuenta una vez). Todo se integra con `water_force` (exacto, recortado a u ≥ 0) en un lote. | Dar la superficie como función a `water_force` (subdivisión, precisión 1e-4): no daría las 15 cifras ni el 0,8184254 de Hoek; solo con los vértices de la cara, 1,419 (decisión 9). | RF-6, RF-9–RF-12 |
| **La sección x** de un punto: (p − O) · atrás (el vector horizontal hacia el macizo de la spec 002) y su cota z − z_O; la superficie se prolonga en horizontal fuera de su primer y último punto (`np.interp`). | La distancia a la cara o a lo largo de la dirección de buzamiento: no es perpendicular a la cresta cuando la cara superior no es paralela a ella. | RF-10, RF-17 |
| **Cuña y plana**: `wedge_results` y `planar_results` reciben el agua (`WedgeOptions.water`, `PlanarOptions.water`) y el factor de la norma; en cada lote de bloques, `block_water` da por bloque la fuerza total y por semiespacio la fuerza (módulo) y la presión media de las juntas y la grieta, y la fuerza encharcada; la total, por `design_water`, se suma a `active` (y a lo que dé la entrada `active` de las specs 008–009). Las caras de recorte de la plana (sus lados) no llevan agua. | Pasar el agua por la entrada genérica `active`: se perderían las fuerzas por cara que la spec pide como resultado. | RF-6, RF-7, RF-9–RF-14, RF-25 |
| **Vuelco** (decisiones 2 y 3): `toppling_water(sección, …)` en el marco de la base de los bloques: el nivel de cada junta j (entre los bloques j − 1 y j) es la cota del punto donde la junta corta el agua (cota: z_w; superficie: la raíz de zs(x(v)) − z(v) entre la base del bloque de abajo y el alto del contacto) limitada al alto del contacto; con agua encharcada sobre ese alto, el mayor de los dos. Cada segmento mojado (las dos caras de cada junta, cada base lineal entre sus esquinas, nula delante del pie salvo agua encharcada; y con agua encharcada lo alto, lo que asoma de cada lado y el frente del pie) da su fuerza y su punto en forma cerrada (trapecio recortado a u ≥ 0), por el factor de la norma, y entra en `TopplingOptions` por la lista de fuerzas externas de cada bloque. | Polígonos 3D de 1 m y `water_force`: misma cuenta con más código; el vuelco ya es una sección 2D por metro. | RF-15, RF-16, RF-25 |
| **El nivel limitado a lo alto del contacto** (el más bajo de los dos altos; el propio en la última junta; si no se tocan, el alto del de abajo). | El alto de la junta en la superficie del talud o el más alto de los dos: 0,963 y 0,956 en el problema 11 con las juntas llenas, donde la referencia da 0,972 (decisión 2). | RF-15 |
| **La superficie sin puntos** con el método «Superficie freática»: juntas secas; `water_problems(water)` da el aviso `water.no_surface`, que la API devuelve, la barra de estado pone en sus notas y el diálogo del agua muestra. | Un error que no deja calcular: la referencia calcula en seco y lo avisa. | RF-13 |
| **Resultados**: cada rotura da `water` en su resumen (método, cotas, pesos específicos, Hu, si hay encharcada, sus problemas); en la cuña, por cara `water_force` y `water_pressure`, y por cuña `water: {total, tension_crack, ponded}`; en la plana, `water: {total, joint, joint_pressure, tension_crack, tension_crack_pressure, ponded}`; en el vuelco, por bloque `water_forces` ([{face, force [fx, fz], point [x, z]}]). `favourable` lleva `"ponded_water"` cuando la fuerza encharcada empuja contra el deslizamiento (cuña y plana) o hacia el macizo a lo largo de la base (vuelco). | Solo la fuerza total: la 010 dibuja la de cada cara y la 016 la informa. | RF-8, RF-25, RF-26 |
| **Peso específico por defecto**: `project_new` pone a la sección `water` nueva los pesos específicos de `UnitSystem.water_unit_weight` del sistema del proyecto (OGR-CoreBlock 012); el núcleo no importa las unidades (spec 001, RF-4). Un cambio de sistema no los toca. | Recalcularlos al cambiar de sistema: cambiaría un dato que el usuario dio. | RF-2 |
| **Formato 7** con la conversión 6 → 7: la sección `water` por defecto (métrica, seca) y `water: {apply: true, pressure: 0}` en cada propiedad; `tests/data/format_v7.ogrsb`. | Leer los campos como opcionales: la spec 001 fijó que cada cambio sube la versión. | RF-5 |
| **API** (`api/ops/water.py`): `water_get` (el agua escrita, las unidades y los problemas), `slope_properties_set(material, water)` en un paso «Slope properties», `phreatic_surface_set(points)` (paso «Phreatic surface») y `phreatic_surface_delete()` (paso «Delete phreatic surface»), `water_pressure(points)` (por punto, la presión del agua subterránea en las juntas y la del agua encharcada, kPa, ≥ 0). `slope_get` da también el agua (el diálogo de propiedades la edita). | Una operación por campo: el diálogo hace un solo paso y la 017 expone estas. | RF-13, RF-17–RF-22, RF-24 |
| **Ventana**: la página «Parámetros de agua» del diálogo de propiedades del talud, en pestañas junto a «Resistencia del material» (la referencia, captura 043), con los campos grises y su porqué según el método; la página «Parámetros de agua» del editor común de propiedades de junta (`add_page`, OGR-CoreBlock 016a); la tabla de la superficie freática en un `EditorDialog` (Aplicar, Aceptar, Cancelar, gris con el motivo), con «Añadir fila», «Borrar fila», «Pegar» e «Importar…»; tres acciones en el menú «Talud» con su estado; la nota de la barra de estado. | Un diálogo propio del agua: la referencia lo pone en propiedades del talud y el usuario lo busca allí. | RF-13, RF-18–RF-23 |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}`. `core` no importa Qt, `ogr_ui` ni `ogr_coreblock.ui` ni las
unidades; sí `ogr_coreblock.water` y `design`.

- `ogr_suprablock/core/water/__init__.py`, `model.py`, `section.py`, `pressure.py`, `blocks.py`,
  `toppling.py`. RF-1–RF-17, RF-25, RF-26.
- `ogr_suprablock/core/joints/model.py` y `section.py`: el agua de la propiedad. RF-4.
- `ogr_suprablock/core/project/sections.py`: registra la sección `water`; `fileformat.py`: formato 7. RF-5.
- `ogr_suprablock/core/wedge/analysis.py`, `core/planar/analysis.py`, `core/toppling/analysis.py`: el agua en
  el equilibrio y en el resultado. RF-6–RF-16, RF-25, RF-26.
- `ogr_suprablock/core/messages.py`: `water.*`.
- `ogr_suprablock/api/ops/water.py` (nuevo), `slope.py`, `project.py`, `__init__.py`. RF-2, RF-13, RF-17–RF-24.
- `ogr_suprablock/gui/water_dialogs.py` (nuevo), `slope_dialogs.py`, `joint_dialogs.py`, `main_window.py`,
  `actions.py`, `inventory.py`. RF-13, RF-18–RF-23.
- `ogr_suprablock/i18n/es_water.py` (nuevo), `__init__.py`, `es_messages.py`.
- `tests/`: `test_water_model.py`, `test_water_forces.py`, `test_water_toppling.py`,
  `test_water_validation.py`, `test_water_api.py`, `test_water_dialogs.py`, `test_water_window.py`,
  `test_water_timing.py`, `data/format_v7.ogrsb`; se adaptan los que fijaban el formato 6 y la forma de las
  propiedades.

## Modelo de datos

Fichero, versión 7 (en unidades internas):

```
"water": {
  "ponded": {"apply": false, "elevation": 0.0, "unit_weight": 9.81},
  "groundwater": {"method": "dry", "elevation": 0.0, "unit_weight": 9.81, "hu": 1.0},
  "tension_crack": {"apply": true, "pressure": 0.0},
  "phreatic_surface": [[-10.0, -5.0], [15.0, -5.0]]
}
```

`method`: `"dry"`, `"elevation"`, `"water_surface"` o `"custom_pressure"`. Cada propiedad de junta añade
`"water": {"apply": true, "pressure": 0.0}`. La conversión 6 → 7 añade los dos con sus valores por defecto
(métricos) y dice «Convertido del formato 6 al 7».

## Validación numérica

Las de la tabla de la spec, con sus tolerancias, en `test_water_validation.py`; las geometrías de los
ficheros de la referencia escritas en números (regla 9). Las cargas y el sismo de Priest 6 y de Sau Mau Ping
se suman en el test a la entrada `active` (como la spec 006 sumó la fuerza del pie de Goodman y Bray). Los
prototipos del 2026-12-11 dieron: tutorial 3 (cuña y plana) a 15 cifras; Priest 0,8493 y 1,4966; Mayuyama
0,9608; Hoek 0,81842539 y 1,0654728; Priest plano 1,048976; Sharma, Froldi y Lakhwar a sus cifras; vuelco
11: 0,97230 (llenas), 0,97300 (superficie dibujada) y 0,78747 (γw 10). Soluciones cerradas: cara rectangular
sumergida, Hu y pesos específicos lineales, superficie horizontal igual a la cota.

## Estrategia de tests

- Núcleo (sin Qt): modelo y rangos (RF-1–RF-4), sección y huella, formato 7 y conversión (RF-5); presiones y
  fuerzas por cara con soluciones cerradas y la regla de los cortes (RF-6–RF-12, RF-14); el vuelco por bloque
  (RF-15, RF-16); los resultados y lo favorable (RF-25, RF-26); la regla 7: cada dato (Hu, los dos pesos
  específicos, las cotas, la casilla de la grieta y la de la propiedad, las presiones, el agua encharcada, el
  factor de la norma) mueve el FS.
- API: `water_get`, `slope_properties_set` con agua, superficie (poner, borrar, deshacer), `water_pressure`, el
  peso específico de un proyecto imperial nuevo, los problemas (RF-13, RF-17–RF-24, RF-27).
- Ventana (offscreen): las dos páginas «Parámetros de agua», sus grises con porqué, la tabla con pegar e
  importar, las acciones del menú «Talud» y su estado, la nota de la barra de estado (RF-13, RF-18–RF-23).
- Idioma y tema: `test_i18n` (todos los textos con su español) y capturas offscreen en los dos idiomas y temas.
- Tiempos (`TIMED`): superficie de 50 puntos en los proyectos de los tutoriales < 400 ms.

## Riesgos

- El vuelco del tutorial 3 no se reproduce (decisión 2): si la referencia publica su modelo, se reabre con un
  cambio de spec.
- Recortar polígonos en Python por cada cara con superficie freática: con cientos de cuñas y una superficie de
  50 puntos, el test de tiempos lo vigila; si no cabe, se pide a OGR-CoreBlock un recorte en lote.
- Las specs 008 y 009 suman sus fuerzas por la misma entrada `active`: el agua va aparte para no pisarla.
