# Tareas 009 — Sostenimiento del talud

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la suite en verde.
Una tarea cada vez.

Suite con la `v0.1.2` de OGR-CoreBlock instalada desde su etiqueta:
`$env:QT_QPA_PLATFORM='offscreen'; .venv\Scripts\python tests\_runner.py`.

## Núcleo (sin Qt)

- [x] **T1** Modelo del sostenimiento — RF-1, RF-2, RF-5, RF-9, RF-10, RF-15
  - Hace: `core/support/model.py` (`BoltProperty`, `BoltPattern`, `SpotBolt`, `Shotcrete`, `Support`, sus valores por defecto, `FIELDS`, `check_support`); los mensajes `support.*`.
  - Tests primero (`test_support_model.py`): valores por defecto; cada rango rechazado por su ruta (longitud, espaciados, desfases, orientación, intervalo, relación, gunita, parámetros y tabla de una propiedad); una propiedad inexistente; claves repetidas.
  - Hecho cuando: `test_support_model` está en verde.

- [x] **T2** Sección `support`, la casilla del par y formato 9 — RF-3, RF-14
  - Hace: `core/support/section.py` (lectura, escritura con la longitud adherente `null`, huella, `merged`), su registro tras `loads`; `Settings.bolt_force_couple` y `settings.toppling.bolt_force_couple`; formato 9 con la conversión 8 → 9; `tests/data/format_v9.ogrsb`; adaptar los tests que fijaban el formato 8.
  - Tests primero: ida y vuelta; un campo desconocido o fuera de rango rechazado por su ruta; la huella no cambia con nombres, colores, la gunita sin aplicar ni los espaciados de una malla optimizada; los ejemplos 1–8 abren convertidos y sin sostenimiento; el 9 guarda los mismos bytes.
  - Hecho cuando: `test_support_model`, `test_project_file` y la suite están en verde.

- [x] **T3** Las cabezas de las mallas y los bulones sueltos — RF-5, RF-6, RF-9
  - Hace: `core/support/layout.py` (el marco de cada cara, la dirección de un bulón, las cabezas de la caja de un polígono, las filas de una malla a lo largo de la longitud).
  - Tests primero (`test_support_layout.py`): cabezas a mano en la cara del talud y en la superior, con desfases; normal y dirección e inmersión; un bulón suelto es una cabeza; las filas y n_fila en una longitud de 50 m con 2 y 1,5 m.
  - Hecho cuando: `test_support_layout` está en verde.

- [x] **T4** Centrar la traza de la cuña en la cresta — RF-6 (decisión 3)
  - Hace: `wedge/geometry.py` (`_limited`) y la cuña con junta basal centran en el origen el segmento de la cresta entre sus juntas; sin traza, la extensión; el docstring y la nota del plan de la 004.
  - Tests primero: las tres cuñas del tutorial 1 con su traza centrada; FS, volúmenes y áreas sin cambio; la suite entera.
  - Hecho cuando: `test_wedge_*` y la suite están en verde.

- [x] **T5** Bulones y gunita sobre los bloques de cuña y plana — RF-8, RF-10, RF-11, RF-21
  - Hace: `core/support/blocks.py` (`support_on_blocks`: parejas bloque–cabeza en lote, cruce, movimiento sin bulones activos, `bolt_forces` con la propiedad de diseño, sumas por bloque; la gunita con su resistencia de diseño y su peso; los detalles por bulón).
  - Tests primero (`test_support_forces.py`): un bulón activo simple igual a una carga puntual; pasivo menor; corto o fuera del bloque, nada; paralelo a la junta, eficiencia 0; gunita con y sin juntas en la cara; coeficientes del EC7.
  - Hecho cuando: `test_support_forces` está en verde.

- [x] **T6** El sostenimiento en la cuña y la plana — RF-8, RF-11, RF-19, RF-20
  - Hace: `WedgeOptions.support`, `PlanarOptions.support`; en `_measure` las fuerzas y el peso de la gunita; los resultados por bloque y el resumen; lo favorable; la memoria de la geometría de las cuñas; `compute` toma la sección.
  - Tests primero: tutorial 4 con 2 m (las tres cuñas con D y R, la plana) y 1,5 m; gunita; bulón suelto 2,146; regla 7.
  - Hecho cuando: `test_support_forces` y la parte de cuña y plana de `test_support_validation` están en verde.

- [x] **T7** Bulones en el vuelco y el par — RF-12–RF-14
  - Hace: `core/support/toppling.py` (`toppling_bolts`: filas y bulones sueltos por metro, base escalonada, par); `TopplingOptions.support` y `bolt_force_couple`; `bolt_forces` y `notes` en el resultado.
  - Tests primero (`test_support_toppling.py`): una fila a mano; n_fila / L y por metro; anclado debajo, dentro sin par (nada) y con par (+F, −F); la nota de la gunita; tutorial 4 (2,093 y 2,899); problema 7A (1,039).
  - Hecho cuando: `test_support_toppling` está en verde.

- [x] **T8** La optimización — RF-15–RF-18
  - Hace: `core/support/optimize.py` (`resolved_support` con su memoria por huella, progreso y Cancelar); su uso en el `compute` de las tres roturas; `optimization` en los resúmenes.
  - Tests primero (`test_support_optimize.py`): el espaciado de una pendiente pequeña buscado a mano; no encontrado (el mínimo y el FS); alcanzado sin bulones; varias mallas, sin optimizar; Cancelar; la relación mueve el espaciado (regla 7).
  - Hecho cuando: `test_support_optimize` está en verde.

- [x] **T9** Validación restante — tabla de la spec
  - Hace: `test_support_validation.py` completo: tabla 2.1.5 de cuñas (18), rotura plana (32), Kliche, tutorial 4 con sismo (N, D, R, presión), soluciones cerradas; el tutorial 9 en un test `TIMED`.
  - Hecho cuando: `test_support_validation` está en verde (o el tutorial 9 apuntado como riesgo con su evidencia).
  - Hecho: el tutorial 9 queda fuera, con su evidencia (decisión 11 de la spec); la tabla de rotura plana tiene 36 filas, no 32.

## API

- [x] **T10** Operaciones del sostenimiento — RF-22, RF-24
  - Hace: `api/ops/support.py` (`support_get`, `bolt_properties_set`, `bolt_patterns_set`, `spot_bolts_set`, `shotcrete_set`) y su registro; `settings_set(bolt_force_couple)`.
  - Tests primero (`test_support_api.py`): cada operación hace un paso con su nombre y se deshace; un dato malo se rechaza por su ruta y deja el modelo; sin cambio no hay paso; una propiedad en uso no se borra; el resultado cambia.
  - Hecho cuando: `test_support_api` está en verde.

## Ventana

- [x] **T11** Propiedades de bulón y gunita — RF-4, RF-10, RF-12, RF-23
  - Hace: `gui/support_dialogs.py` (`BoltPropertiesPage` sobre el editor común con quién usa cada una; `ShotcretePage`: casilla, editor común y la nota del vuelco); el menú «Support»; `es_support.py`.
  - Tests primero (`test_support_dialogs.py`): abrir, editar y aplicar por la API; una propiedad en uso no se borra y dice quién la usa; la gunita gris sin la casilla, con su porqué.
  - Hecho cuando: `test_support_dialogs` (esas partes) y `test_i18n` están en verde.

- [x] **T12** Mallas y bulones sueltos — RF-5, RF-7, RF-9, RF-15, RF-18, RF-23
  - Hace: `BoltPatternsEditor` (lista y detalle; dirección e inmersión grises con la normal; espaciados grises al optimizar; la optimización gris con varias mallas; la relación gris con el cuadrado) y `SpotBoltsEditor` (tabla con añadir y borrar).
  - Tests primero: añadir, editar, borrar y aplicar; cada gris con su porqué; un dato malo deja Aceptar gris con su motivo.
  - Hecho cuando: `test_support_dialogs` está en verde.

- [x] **T13** La casilla del par, la barra de estado y el recálculo largo — RF-14, RF-16, RF-17
  - Hace: la casilla en «Ajustes del proyecto > Vuelco» (gris sin bulones); el espaciado optimizado y sus avisos en la barra de estado; con una malla optimizada el recálculo va en segundo plano; el inventario de la API.
  - Tests primero: la casilla gris sin bulones y aplicada con ellos; la barra de estado con el espaciado; el inventario cubre las acciones nuevas.
  - Hecho cuando: `test_support_dialogs`, `test_inventory`, `test_command_search` y la suite están en verde.

## Cierre

- [x] **T14** Tiempos, capturas y la spec — RNF, criterios de finalización
  - Hace: `test_support_timing.py` (malla de 0,5 m en el proyecto por defecto < 400 ms); capturas offscreen de los diálogos en los dos idiomas y temas; la lista UX; el roadmap («en curso»).
  - Hecho: 24 capturas (ventana con la malla optimizada y la gunita, los cuatro diálogos y «Ajustes > Vuelco», en inglés y español, claro y oscuro) para la propietaria; la suite, 557 en verde y solo el fallo de tiempos de la 006 que ya fallaba antes de esta spec.
  - Hecho cuando: la suite entera está en verde (salvo la anomalía de tiempos de la 006, apuntada) y las capturas están listas para la propietaria.
