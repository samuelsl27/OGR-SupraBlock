# Plan 018 — Vuelco con flexión

Sin código. Cada apartado dice qué RF cubre. Paso 0 (regla 10) hecho el 2026-12-13: S-006 y C-005 hechas con la
`v0.1.5` de OGR-CoreBlock fijada; Aydan et al. (1989) parcial, con la decisión de la propietaria de seguir con esa parte
(apuntada en «Dependencias» de la spec). La spec se reevaluó ese día (decisiones 1–10 de la spec).

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **El modelo es un ajuste del vuelco**: `Settings.toppling_model`, `"block"` (por defecto) o `"block_flexure"`, en `settings.toppling` junto a la generación; entra en la huella. La página «Vuelco» añade el desplegable con su nota, y lo apaga con el análisis de vuelco como la generación. | Un análisis registrado aparte («flexión»): duplicaría la tabla, las vistas y el probabilístico del vuelco para una sola diferencia de cálculo. | RF-1, RF-2 |
| **La roca intacta va en el material del talud**: `Material.rock_friction_angle` (38°, [0°, 90°)), `rock_cohesion` (0 kPa, ≥ 0) y `rock_tensile_strength` (0 kPa, ≥ 0), en `FIELDS` (lectura, API y diálogo con el mismo rango) y en `DISTRIBUTED`. En el cálculo es una propiedad de Mohr-Coulomb sin ondulación que pasa por `design_joint` de OGR-CoreBlock 009 (γc′ en c y σt, γφ′ en tan φ, γRe en todo), como las juntas. | Una propiedad de junta elegida en la familia: la roca no es una junta, la referencia la pide en «Propiedades del talud» y solo con Mohr-Coulomb. Sin norma de diseño para la roca: el FS de un proyecto con norma mezclaría valores característicos y de cálculo. | RF-3, RF-10 |
| **Las dos relaciones nuevas en `loads.application`**: `shearing` (0,75) y `flexural` (0,9), [0,5, 1], con distribución (spec 012). El diálogo «Punto de aplicación» de la spec 008 las añade bajo la del bloque que desliza, deshabilitadas con el vuelco de bloques. | Guardarlas en los ajustes: la del bloque que desliza ya vive en las cargas y las tres son el mismo dato de la referencia. | RF-4, RF-9 |
| **Base recta en la sección**: `toppling_section(..., linear=True)` usa como base general α = 90° − δ (escalón 0) y comprueba con ella las condiciones de la spec 006; `TopplingSection.overall_base` es α. El resultado de la orientación lleva el aviso `toppling.flexure_base` con la inclinación del talud y la usada cuando difieren. | Negarse a calcular si no coinciden: la base general es un solo dato y las juntas de vuelco pueden tener buzamientos distintos (decisión 4). | RF-5 |
| **Un solo paseo para los dos modelos**: `_Blocks.walk` sigue de arriba abajo; con la flexión, el bloque i es de tipo 2 si (n − 1 − i) es impar. El tipo 1 usa sus ecuaciones de la spec 006; el tipo 2, `flexural_need` y `sliding_need` con la roca en la base. La fila guarda las dos necesidades en `toppling`/`sliding` (en un tipo 2, flexión y corte) y el modo (`flexural` o `shearing`). La altura a la que empuja el de arriba sale del modo de ese bloque: arriba del contacto si vuelca, la relación de deslizamiento, de corte o de flexión si no. | Un paseo aparte para la flexión: la búsqueda del FS con saltos de la cohesión, el estado límite, el pie y las fuerzas externas se copiarían. | RF-6–RF-9 |
| **Funciones de necesidad puras** en `core/toppling/flexure.py`: `bending_capacity(dx, tension, normal, factor)` = Δx²/6·(σt/F + N/Δx) (Amini 9.2, teoría de vigas) y `flexural_need(...)` que resuelve P·lever + S_j(P)·Δx/2 = Pₙ·Mₙ − Qₙ·Δx/2 + ½Wy sin α + Mₑ − M_r (Amini 10, momentos respecto al centro de la base, N = W cos α + fuerzas externas), cerrada con Mohr-Coulomb y con `brentq` con los demás; `_Blocks._sliding` pasa a `sliding_need(along, across, contact, factor, joint, base)` de módulo. Los tests de las tablas de Amini llaman a estas funciones con sus brazos. | Probar las tablas solo con el paseo: los brazos de Amini (la altura del bloque de arriba, sus bases escalonadas) no son los de una base recta; las funciones con brazos explícitos se validan una a una. | RF-7, RF-8, RF-10 |
| **El momento externo respecto al centro de la base** sale del de la esquina: Mₑ,c = Mₑ + (Δx/2)·Fₑ,⊥, con Fₑ,⊥ la componente que empuja contra la base (la misma suma de `_external`). | Recalcular cada fuerza externa respecto al centro: el mismo número con otra pasada. | RF-8 |
| **El pie de tipo 2** es un apoyo en su cara sin corte (como el de la spec 006), a la relación de flexión de su altura; su corte por la roca, sin junta debajo. En el estado límite (necesidad 0) el brazo no cambia el FS. | La fricción de la junta en la cara del pie (Amini la pone): ninguna junta hay debajo del pie. | RF-8, RF-10 |
| **Volúmenes y modos nuevos** en el resultado: `volumes.flexural` y `volumes.shearing` (0 con el vuelco de bloques), en `failing`; cada orientación dice `model`; cada bloque, `column` (`"block"` o `"flexural"`, None con el vuelco de bloques) y `flexural_force` y `shearing_force` (None fuera del tipo 2), con `toppling_force` y `sliding_force` en None en el tipo 2. | Reutilizar «toppling_force» para la flexión: la tabla de detalle y el informe dirían «vuelco» de una columna que flecta. | RF-11, RF-13 |
| **Colores y letras**: `toppling_flexural` (#a9a9a9) y `toppling_shearing` (#606060) en `COLOURS` de las opciones de las vistas; `MODE_COLOURS`, `mode_letter` (Fl/F, Sh/C) y `mode_name`; la leyenda los lista con el vuelco con flexión; la barra de estado cuenta los cinco modos. | Un solo gris para los dos: la referencia los distingue, y con la letra (B4) no hace falta el color. | RF-12 |
| **Formato 16**: `settings.toppling.toppling_model`, los tres campos de la roca en `slope.material`, `loads.application.shearing` y `.flexural`, y los dos colores en `views.display.colours`. La migración 15 → 16 añade los valores por defecto a lo que falte; `tests/data/format_v16.ogrsb`. Los valores por defecto del usuario se mezclan ahora en profundidad, para que unas opciones de vista guardadas antes no pierdan todo por dos colores nuevos. | Campos opcionales en la lectura: el formato es estricto por diseño (spec 001, decisión 26). | RF-2 |
| **Sensibilidad y probabilístico**: las variables `slope.material.rock_*` y `loads.application.shearing/flexural` entran en el catálogo del vuelco (spec 011) y en los nombres del probabilístico (spec 012) solo con el vuelco con flexión (con el de bloques no moverían nada, regla 7). | Ofrecerlas siempre: un barrido plano en una gráfica sin explicación. | RF-15 |
| **Informe**: la fila del modelo en los ajustes; la roca, en el material del talud, y las dos relaciones, en las cargas, solo con el vuelco con flexión; los volúmenes y las columnas nuevas salen de la tabla. | Escribirlos siempre: datos que no usa el cálculo confunden al lector. | RF-16 |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}` (el núcleo no importa Qt):

- `core/project/sections.py` — `Settings.toppling_model`, `TOPPLING_MODELS`, lectura y escritura. RF-1, RF-2.
- `core/project/fileformat.py` — formato 16 y su migración; `tests/data/format_v16.ogrsb`. RF-2.
- `core/project/model.py` — mezcla en profundidad de los valores por defecto del usuario. RF-2.
- `core/slope/model.py` — los tres campos de la roca en `Material`, `FIELDS` y `DISTRIBUTED`. RF-3.
- `core/loads/model.py` — `Application.shearing` y `.flexural`, `FIELDS`, `DISTRIBUTED`. RF-4.
- `core/toppling/geometry.py` — base recta (`linear`). RF-5.
- `core/toppling/flexure.py` (nuevo) — `bending_capacity`, `flexural_need`, `sliding_need`. RF-8, RF-10.
- `core/toppling/analysis.py` — opciones (modelo, relaciones, roca), tipos, paseo de los dos modelos, modos y
  volúmenes nuevos, aviso de la base. RF-6–RF-11.
- `core/views/model.py`, `core/views/columns.py` — colores, columnas de volumen, columnas del detalle. RF-12, RF-13.
- `core/sensitivity/variables.py`, `core/probabilistic/variables.py` — variables nuevas. RF-15.
- `core/messages.py` — `toppling.flexure_base`, nombres de variables nuevas.
- `api/ops/settings.py` — `toppling_model`. RF-1.
- `api/report/inputs.py`, `api/report/texts.py` — modelo, roca, relaciones. RF-16.
- `gui/project_settings.py`, `gui/app.py` — desplegable del modelo, valores por defecto del usuario. RF-1.
- `gui/slope_dialogs.py`, `gui/main_window.py` — la roca en «Resistencia del material» (deshabilitada con su porqué);
  el diálogo sabe el modelo. RF-3.
- `gui/load_dialogs.py` — las dos relaciones. RF-4.
- `gui/views/common.py`, `gui/views/details.py`, `gui/views/display_dialog.py`, `gui/main_window.py` — colores,
  letras, leyenda, barra de estado. RF-12.
- `i18n/es_toppling.py` (o el diccionario del vuelco que ya existe), `es_loads.py`, `es_slope.py`, `es_views.py`,
  `es_report.py` — textos nuevos. Regla 2.

## Modelo de datos

Formato 16 (RF-2). Lo nuevo, con sus valores por defecto:

```json
"settings": {"toppling": {"block_generation": "equal_area", "toppling_model": "block", "bolt_force_couple": false}},
"slope": {"material": {"unit_weight": 26.0, "rock_friction_angle": 38.0, "rock_cohesion": 0.0,
                       "rock_tensile_strength": 0.0}},
"loads": {"application": {"sliding": 0.75, "shearing": 0.75, "flexural": 0.9}},
"views": {"display": {"colours": {"…": "…", "toppling_flexural": "#a9a9a9", "toppling_shearing": "#606060"}}}
```

Un fichero de la versión 15 o anterior abre con el vuelco de bloques y esos valores (la conversión se dice como en las
specs anteriores). Los resultados guardados de antes no traen `volumes.flexural`, `model` ni las fuerzas nuevas: las
columnas los leen como vacíos hasta recalcular (la huella cambia con el modelo y el material, así que salen
desfasados y se recalculan).

## Validación numérica

Regla 1, decisiones 1–3 de la spec. Las funciones de necesidad a F = 1, en MN y m como las tablas:

- **Amini et al. (2012), tabla 1 (Chalus)**: α = 43° (base perpendicular a las capas de 47°), t = 2,31 m,
  γ = 0,0265 MN/m³, φ₁ = 30°, φ₂ = 35° y c₂ = 0,10 MPa, roca c = 1,11 MPa, φ₃ = 58,3125° (= arctan(tan 45 rad)), σt =
  5,5 MPa. Vuelco (ecuación 2) y deslizamiento (5 con la cohesión) de los bloques de tipo 1 con Pₙ = 0; flexión (10)
  con Pₙ la fuerza que pasa el de arriba según la tabla, Mₙ su altura (λ = 1) y el brazo de Pₙ₋₁ la altura del
  bloque; corte (13). Las juntas con la ley de Amini, Q = P tan φ también con P < 0 (las funciones reciben la ley).
  ±0,001 MN (las alturas van al centímetro).
- **Tabla 2 (Galandrood)**: α = 51°, t = 0,30 m, γ = 0,027, φ₁ = φ₂ = 26°, c₂ = 0,01, roca c = 1,11, φ₃ = 58,3125°,
  σt = 5,0; la relación 0,5 si el de arriba desliza y 1 si vuelca. ±0,001 MN.
- **Soluciones cerradas del FS** por el paseo entero: un talud de dos bloques con el de arriba estable da el FS de
  flexión del pie σt·Δx²/6 / (½Wy sin α − WΔx cos α/6) (teoría de vigas) o el de corte (c·Δx + W cos α tan φ)/(W sin α),
  el menor, a 1e-9 relativo.
- **Aydan et al. (1989)**: con P = Q = 0, la 17 se anula en tan α = tan θ (su ecuación 6), la 18 en tan φ = tan θ (8)
  y la 19 corregida en su ecuación 7, a 1e-9; y en una rejilla de α, φ, t/h y Pₙ, las fuerzas de la 18 y la 19 que
  cumplen a_x ≥ 0 o a_θ ≥ 0 no pasan de la mayor de vuelco y deslizamiento (decisión 2). Las ecuaciones de Aydan van
  en el test (no las usa el programa).
- **Comparación sin tolerancia** (informe de validación): los FS de los casos 1a–4c de la referencia con sus modelos
  instalados y los de Amini.

## Estrategia de tests

- Núcleo/API (sin Qt): `test_flexure_forces.py` (tablas de Amini, capacidad de la sección), `test_flexure_aydan.py`
  (modos combinados), `test_flexure_analysis.py` (tipos, base recta y su aviso, paseo, modos y volúmenes, soluciones
  cerradas, regla 7 de cada dato nuevo, fuerzas externas en el tipo 2, el vuelco de bloques igual que antes),
  `test_flexure_settings.py` (ajuste, formato 16 y migración, API de ajustes, talud y cargas, rangos), sensibilidad,
  probabilístico e informe en sus ficheros con un test nuevo cada uno; `test_flexure_timing.py` (TIMED).
- Ventana (offscreen): `test_flexure_window.py`: el desplegable del modelo y su gris, los campos de la roca y las
  relaciones (grises con su porqué con el vuelco de bloques), la leyenda y la barra de estado con los modos nuevos,
  las columnas nuevas.
- Idioma y tema: el test de i18n de siempre (todo texto con su español); capturas en los dos idiomas y temas para la
  demostración.

## Cómo se conecta lo que falta

- S-017 (MCP y lotes, borrador): `toppling_model` en `settings_set` y los campos nuevos de talud y cargas salen solos
  en sus operaciones; la 017 los documenta.
- Aydan et al. (1989) completo: cuando llegue, se contrastan sus apéndices B–D con la deducción de la decisión 2; si
  cambia algo, se reevalúa la spec.

## Riesgos

- El FS no tiene un caso publicado que lo reproduzca (decisión 1): se cubre con soluciones cerradas y la validación
  de cada fuerza; los FS publicados quedan documentados como anomalías.
- Valores por defecto del usuario guardados antes de la 018: con la mezcla en profundidad no se pierden.
- Rendimiento: el tipo 2 con cohesión de junta resuelve la flexión con una recta por tramos; sin Mohr-Coulomb, un
  `brentq` más por bloque (dentro del presupuesto de 400 ms).
