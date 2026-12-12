# Tareas 013 — Persistencia y diseño de banco

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la suite en verde.
La propietaria pidió hacerlas todas en una vez (2026-12-11).

Suite con la `v0.1.2` de OGR-CoreBlock instalada desde su etiqueta:
`$env:QT_QPA_PLATFORM='offscreen'; .venv\Scripts\python tests\_runner.py`.

## Modelo (sin Qt)

- [x] **T1** La sección `bench` y el formato 13 — RF-2, RF-3, RF-6, RF-9, RF-10, RF-21
  - Hace: `core/bench/model.py` (`Bench`, `Persistence`, `JointLength`, `Design`, `check_bench`, `blocked`, `angles`, `bench_width`), `core/bench/section.py`; `CURRENT_VERSION = 13` y la conversión 12 → 13; `tests/data/format_v13.ogrsb`; mensajes `bench.*`.
  - Tests primero (`test_bench_model.py`): valores por defecto; ida y vuelta; errores por su ruta; la serie de ángulos con el máximo incluido; la anchura por IRA y los ángulos que salta; `blocked` con grieta y con junta basal; los ficheros 1–12 abren sin banco; la huella del modelo no cambia en determinista.
  - Hecho cuando: esos tests y la suite están en verde.

## Persistencia (sin Qt)

- [x] **T2** La persistencia de la cuña — RF-2, RF-4, RF-5
  - Hace: `core/bench/persistence.py` (`JointLimit`, longitudes de junta de los vértices); `tetrahedra`/`_limited` con el límite; `crest_length` en la fila de la cuña.
  - Tests primero (`test_bench_persistence.py`): con espaciado pequeño la razón es min(1, P₁/J₁, P₂/J₂) y el volumen su cubo; traza frente a persistencia; con espaciado grande la razón es la posición, «excede la geometría» con la berma y «junta corta»; sin límite, la cuña de la spec 004.
  - Hecho cuando: esa parte de `test_bench_persistence` está en verde.

- [x] **T3** La persistencia de la plana — RF-2, RF-4, RF-5
  - Hace: `planar_blocks` con el límite (el desplazamiento de la junta de la berma con retroexcavación objetivo); la junta 2 no cuenta.
  - Tests primero: con buzamiento aparente la longitud del plano en la sección se reduce a P y el área a su cuadrado; grande: la altura es la posición, excede la berma, junta corta; la junta 2 no cambia nada.
  - Hecho cuando: esa parte de `test_bench_persistence` está en verde.

- [x] **T4** Las opciones y el cálculo — RF-1, RF-6, RF-7
  - Hace: `WedgeOptions.persistence`, `PlanarOptions.persistence`, `limit_of(project)` en `compute` (solo probabilístico y activa), la clave de la caché, el error con grieta o basal; el vuelco no la usa.
  - Tests primero: en determinista no actúa; en probabilístico sí; con grieta el cálculo de cuña y plana falla diciéndolo; la caché distingue la persistencia.
  - Hecho cuando: esa parte de `test_bench_persistence` y la suite están en verde.

- [x] **T5** Las variables — RF-3, RF-4, RF-17
  - Hace: `persistence.joint_1`, `persistence.joint_2`, `persistence.position` en el catálogo; `sample_project` las escribe; el buzamiento de la cara sin muestrear con el banco activo; la huella con el banco.
  - Tests primero: salen solo cuando cuentan (activa, marcada, con distribución; posición con espaciado grande); cada valor llega a su dato; el buzamiento de la cara no se muestrea con el banco; la huella cambia con la persistencia en probabilístico y no en determinista.
  - Hecho cuando: `test_bench_persistence` está en verde.

## Diseño de banco (sin Qt)

- [x] **T6** El derrame — RF-12
  - Hace: `core/bench/spill.py` (`wedge_spill`, `planar_spill`, `planar_theta`).
  - Tests primero (`test_bench_spill.py`): cono, pirámide y el menor a mano; el triángulo 2D a mano; θ según la mitad; α ≤ φ da 0; a 90° el límite.
  - Hecho cuando: `test_bench_spill` está en verde.

- [x] **T7** La agregación — RF-11–RF-14, RF-16
  - Hace: `core/bench/aggregate.py` (`angle_summary`, `cells_of`, `quantile`, `finish`).
  - Tests primero (`test_bench_aggregate.py`): recuentos y probabilidades; cuantil inverso y 100 %; celdas y su borde; poco fiable con < 30; frecuencia normalizada y «no aplicable»; los dos ángulos recomendados; sin roturas; K y reposo mueven la anchura mínima.
  - Hecho cuando: `test_bench_aggregate` está en verde.

- [x] **T8** El cálculo del banco — RF-10, RF-14, RF-15, RF-18
  - Hace: `core/bench/design.py` (`run_bench`); `probabilistic.run` añade `bench`; la fase con el ángulo.
  - Tests primero (`test_bench_design.py`): la serie y 90° añadido; IRA salta ángulos; un ángulo igual al probabilístico; el segundo análisis con juntas infinitas; el vuelco solo barrido; cancelar; en serie igual que en paralelo.
  - Hecho cuando: `test_bench_design` y la suite están en verde.

- [x] **T9** La validación — NFR (a)–(f)
  - Hace: `test_bench_validation.py` con los casos de la tabla del plan.
  - Hecho cuando: los casos están dentro de su tolerancia.

## API

- [x] **T10** Las operaciones — RF-20
  - Hace: `api/ops/bench.py` (`bench_get`, `bench_set`, `bench_table`), registradas.
  - Tests primero (`test_bench_api.py`): leer y cambiar, un paso del historial, rechazar activar con grieta, la tabla por ángulo y por celda en unidades, sin resultados un error que lo dice.
  - Hecho cuando: `test_bench_api` está en verde.

## Ventana

- [x] **T11** El diálogo — RF-1, RF-3, RF-6, RF-7, RF-8, RF-9
  - Hace: `gui/bench/dialog.py` (dos pestañas), las órdenes «Análisis de persistencia…» y «Diseño de banco…» con sus grises, `i18n/es_bench.py`.
  - Tests primero (`test_bench_window.py`): las órdenes están en el menú y en el buscador, grises en determinista con motivo; cada pestaña cambia el modelo en un paso; la persistencia bloqueada por la grieta lo dice; textos en español.
  - Hecho cuando: esa parte de `test_bench_window` está en verde.

- [x] **T12** La ventana de resultados — RF-15, RF-16, RF-19
  - Hace: `gui/bench/results.py`, la orden «Resultados del diseño de banco…» con su gris; el aviso del buzamiento en el diálogo del talud (RF-17).
  - Tests primero: gris sin resultados; la tabla por ángulo y por celda; copiar; el aviso de independencia; el aviso del buzamiento.
  - Hecho cuando: `test_bench_window` y la suite están en verde.

- [x] **T13** Rendimiento y cierre — NFR
  - Hace: `test_bench_timing.py` (`TIMED`); el roadmap con la 013 en curso; la regla 9 y el idioma sobre lo nuevo.
  - Hecho cuando: la suite entera está en verde con `Failed: 0`.
