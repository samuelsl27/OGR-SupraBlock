# Tareas 004 — Rotura en cuña

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca
`[x]` al terminarla con la suite en verde. Una tarea cada vez.

Suite con la `v0.1.1` de OGR-CoreBlock instalada desde su etiqueta:
`$env:QT_QPA_PLATFORM='offscreen'; .venv\Scripts\python tests\_runner.py`.

## Núcleo (sin Qt)

- [x] **T1** Cuña tetraédrica máxima — RF-2, RF-3, RF-4
  - Hace: `core/wedge/geometry.py` (`WedgeShape`, `tetrahedral`: altura en la junta 1 o la 2, los cuatro códigos, removibilidad, centrado) y los mensajes `wedge.no_height`, `wedge.no_daylight`, `wedge.not_removable`.
  - Tests primero (`test_wedge_geometry.py`): proyecto por defecto sin límites 255,256 m³; tutorial 1 sin longitud; el par 3-4 bajo la junta 3; cada motivo; centrado en el origen; voladizo.
  - Hecho cuando: `test_wedge_geometry` (máxima) está en verde.

- [x] **T2** Límites y grieta — RF-2b, RF-8
  - Hace: la homotecia por berma y longitud con su límite; la grieta (punto, aceptación, área mínima, después de los límites) y `wedge.crack_not_cutting`.
  - Tests primero: proyecto por defecto 245,604 m³ por la berma; tutorial 1 por la longitud; una cuña menor no cambia; grieta con volumen restado en forma cerrada; área mínima; berma más corta que la grieta sin bloque.
  - Hecho cuando: `test_wedge_geometry` está en verde.

- [x] **T3** Medidas, equilibrio y resultado — RF-9–RF-15
  - Hace: `core/wedge/analysis.py`: medidas en lote (áreas, altura, traza, persistencia, ángulos, intersección, retroexcavación), equilibrio con `design_joint` y `design_weight`, presión necesaria del talud, modo, estable sin límite, cohesión, crítica (a igualdad a 1e-9, la primera) y motivo más frecuente; las opciones (`WedgeOptions`) con la entrada de fuerzas activas de las specs 007 y 008. El registro del análisis «wedge» va en T5, con el formato 4 (cambia la sección `settings`).
  - Tests primero (`test_wedge_analysis.py`): los campos de RF-10 del proyecto por defecto; modos; estable sin límite; crítica y empate; ningún par; talud que no es talud; cohesión.
  - Hecho cuando: `test_wedge_analysis` está en verde.

- [x] **T4** Validación numérica de la cuña tetraédrica — RNF
  - Hace: `test_wedge_validation.py` con la tabla de la spec (proyecto por defecto, tutorial 1, ORWA, cuña por defecto del programa de cuñas, Priest, Kovari y Fritz, Kumsar et al.).
  - Hecho cuando: `test_wedge_validation` está en verde.

- [x] **T5** Ajustes: FS de diseño, norma y forma, y formato 4 — RF-1, RF-16, RF-17, RF-19
  - Hace: `Settings` con `design` y `wedge`, lectura y escritura, huella; formato 4 y conversión 3 → 4 (también de la familia basal, que trae T6); `tests/data/format_v4.ogrsb`; adaptar los tests de las specs 001–003 que fijaban el formato 3 y el registro vacío; la norma y el FS de diseño en el análisis.
  - Tests primero (`test_wedge_settings.py`): ida y vuelta; FS de diseño ≤ 0 o no finito; norma con un coeficiente inválido o predefinida cambiada; huella sin nombres; ejemplos 1–3 convertidos; el 4 guarda los mismos bytes; DA1-C2 y DA2 dividen el FS (regla 7); el FS de diseño mueve la presión.
  - Hecho cuando: `test_wedge_settings`, `test_project_file` y la suite están en verde.

- [x] **T6** Familia basal en las juntas — RF-18, RF-19
  - Hace: `Joints.basal`, su comprobación, escritura, lectura y huella; sus propiedades cuentan como usadas (no se borra una propiedad que usa); por defecto 40/180 con la primera propiedad.
  - Tests primero: valor por defecto; rangos y propiedad desconocida con su ruta; una propiedad usada solo por la basal no se borra sin sustituta.
  - Hecho cuando: `test_wedge_settings` (basal) y `test_joints_model` están en verde.

- [x] **T7** Cuña con junta basal y cuñas de encaje — RF-6, RF-7
  - Hace: `core/wedge/basal.py` (códigos finitos y removibles, búsqueda en θ con mallas cada vez más finas, escala por altura, berma y longitud, encaje), los motivos `wedge.basal_needs_limits` y `wedge.basal_with_crack`, y su paso por el análisis (pares × orientaciones basales, modos de tres caras).
  - Tests primero (`test_wedge_basal.py`): prisma en forma cerrada; sin longitud o berma, o con grieta, el motivo; encaje con y sin la casilla (regla 7); la forma mueve el resultado; altura de la cuña basal.
  - Hecho cuando: `test_wedge_basal` está en verde.

## API

- [x] **T8** Operaciones — RF-1, RF-15–RF-18
  - Hace: `settings_get`/`settings_set` con `design_fs`, `design_standard`, `user_standards`, `wedge_shape`, `socket_wedges`; `joints_get` y `joint_orientations_set` con `basal`.
  - Tests primero: cada ajuste hace un paso «Project settings» y deja el resultado desfasado; lo inválido se rechaza sin tocar el modelo; el resultado de la API es el del núcleo (RF-15); deshacer.
  - Hecho cuando: `test_wedge_settings` (API) está en verde.

## Ventana

- [x] **T9** FS de diseño y página «Cuña» — RF-1, RF-16
  - Hace: la caja del FS de diseño en «Análisis» (valida en línea, OK en gris con el motivo), la página «Cuña» (forma y casilla con su porqué), los valores de fábrica.
  - Tests primero (`test_wedge_window.py`): abren con lo del proyecto; aceptar hace un paso; FS 0 no se acepta y dice por qué; la casilla en gris dice por qué y se habilita con junta basal.
  - Hecho cuando: `test_wedge_window` (ajustes) y `test_project_settings` están en verde.

- [x] **T10** Página «Norma de diseño» — RF-17
  - Hace: la página con `DesignStandardEditor` de OGR-CoreBlock 016c; aceptar guarda la elegida y las de usuario.
  - Tests primero: abre con «Ninguna»; elegir DA2 y aceptar cambia la norma y el FS; una norma de usuario añadida se guarda y vuelve a salir; una inválida no deja aceptar.
  - Hecho cuando: `test_wedge_window` (norma) está en verde.

- [x] **T11** Familia basal en el diálogo de orientaciones — RF-18
  - Hace: con la forma «junta basal», la familia basal en la lista (sin borrar, excluir ni renombrar, con su porqué) y sus orientaciones en la tabla común; aplicar la manda a la API.
  - Tests primero: sin junta basal no sale; con ella sale, sus órdenes en gris con su porqué, cambiar su orientación hace un paso y mueve el resultado.
  - Hecho cuando: `test_wedge_window` (basal) y `test_joint_dialogs` están en verde.

- [x] **T12** Barra de estado — RF-5, RF-11, RF-13, RF-17
  - Hace: el hueco «wedge» con el FS mínimo, «estable sin límite», «no se forma ninguna cuña» con el motivo en su consejo, y «(factor de sobredimensionamiento)» con norma.
  - Tests primero: proyecto por defecto «FS cuña: 0.989»; sin cuñas, el texto y el consejo; con DA2, la marca; en español.
  - Hecho cuando: `test_wedge_window` (barra) está en verde.

- [x] **T13** Español, tema, tamaño y rendimiento — regla 2, B8, RNF
  - Hace: `i18n/es_wedge.py` y los mensajes en `es_messages.py`; claves en el test de textos; las páginas en español y tema oscuro caben a 1366×768 (capturas en el scratchpad); `test_wedge_timing.py` (190 pares < 200 ms; basal del proyecto por defecto < 400 ms).
  - Hecho cuando: `test_i18n`, `test_wedge_window` (idioma) y `test_wedge_timing` están en verde.

- [x] **T14** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde, la lista UX de la spec está marcada y la suite entera pasa. La propietaria dio por buena la demostración el 2026-12-08.

## Informe de validación (2026-12-08)

**Paso 0.** Dependencias duras hechas con la `v0.1.1` de OGR-CoreBlock fijada e instalada desde su
etiqueta (C-004, C-005, C-006, S-002 y S-003); las blandas C-009, C-013 y C-016c están en esa etiqueta.

**Suite** (sin `--dev-core`): **267 pasados, 0 fallos, 1 omitido**, en paralelo, en serie y con
`QT_QPA_FONTDIR` (fuentes reales, donde se mide el tamaño de los diálogos). El omitido es el de la 001.
Antes de la spec eran 207.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | `test_wedge_window::test_the_settings_have_the_pages_…`, `test_the_socket_box_is_off_without_a_basal_joint_and_says_why`, `test_wedge_settings::test_the_settings_read_back_…` | verde |
| RF-2 | `test_wedge_geometry::test_the_maximum_wedge_is_the_tetrahedron_of_hoek_and_bray`, `test_the_height_is_measured_on_joint_2_…`, `test_the_wedge_is_centred_…`, `test_wedge_validation` (ORWA, Priest, programa de cuñas) | verde |
| RF-2b | `test_wedge_geometry::test_the_bench_width_scales_…`, `test_the_length_scales_the_wedges_of_tutorial_1`, `test_a_wedge_already_smaller_…` | verde |
| RF-3 | `test_wedge_geometry::test_the_wedge_is_the_bounded_block_of_any_code`, `test_an_overhanging_face_forms_its_wedge` | verde |
| RF-4 | `test_wedge_geometry::test_the_pairs_that_form_no_wedge_say_why`, `test_the_height_is_measured_on_joint_2_…`, `test_wedge_analysis::test_a_slope_that_is_no_slope_forms_no_wedge`, `test_wedge_basal::test_a_basal_wedge_needs_…` | verde |
| RF-5 | `test_wedge_analysis::test_with_no_wedge_the_most_frequent_reason_is_given`, `test_wedge_window::test_with_no_wedge_the_status_bar_says_so_and_why` | verde |
| RF-6 | `test_wedge_basal` (prisma en forma cerrada, cabe y llega a un límite, cada orientación basal, longitud, berma y grieta) | verde |
| RF-7 | `test_wedge_basal::test_the_socket_wedges_are_taken_only_when_asked` | verde |
| RF-8 | `test_wedge_geometry::test_the_tension_crack_cuts_…`, `test_a_crack_that_does_not_cut_…`, `test_a_crack_of_less_area_…`, `test_a_bench_width_that_leaves_the_wedge_shorter_than_the_crack_…` | verde |
| RF-9 | `test_wedge_analysis::test_the_default_project_…`, `test_the_wedges_of_tutorial_1_…`, `test_a_wedge_that_cannot_move_…` (la entrada de fuerzas de 007 y 008), `test_wedge_validation` | verde |
| RF-10 | `test_wedge_analysis::test_the_wedges_of_tutorial_1_…`, `test_the_measures_of_a_wedge_are_given` | verde |
| RF-11 | `test_wedge_analysis::test_the_wedges_of_tutorial_1_…` (empate), `test_wedge_window::test_the_status_bar_gives_the_minimum_fs_of_the_wedges` | verde |
| RF-12 | `test_wedge_analysis::test_the_default_project_…` (0,44), `test_the_wedges_of_tutorial_1_…` (tres presiones a 1e-6), `test_the_design_factor_of_safety_moves_the_required_pressure` | verde |
| RF-13 | `test_wedge_analysis::test_a_wedge_that_cannot_move_is_stable_without_limit` | verde |
| RF-14 | `test_wedge_analysis::test_cohesion_is_said_and_raises_the_factor_of_safety`, `test_wedge_validation::test_the_classic_example_of_hoek_and_bray` | verde |
| RF-15 | `test_wedge_settings::test_the_result_of_the_api_is_that_of_the_core` | verde |
| RF-16 | `test_wedge_settings::test_a_design_factor_of_safety_that_is_not_positive_…`, `test_wedge_window::test_the_design_factor_of_safety_is_one_step_and_a_bad_one_says_why` | verde |
| RF-17 | `test_wedge_settings::test_a_standard_divides_the_factor_of_safety_as_en_1997_1_says`, `test_a_standard_that_is_not_valid_…`, `test_wedge_window::test_choosing_a_standard_…`, `test_a_standard_of_the_user_is_kept_in_the_project` | verde |
| RF-18 | `test_wedge_settings::test_the_basal_joint_set_…` (tres), `test_wedge_window::test_the_basal_joint_set_is_shown_only_with_a_basal_joint`, `test_a_change_of_the_basal_joint_set_is_one_step_…` | verde |
| RF-19 | `test_wedge_settings::test_the_files_of_earlier_versions_open_with_the_defaults_of_spec_4`, `test_project_file`, `test_joints_model::test_a_file_of_format_1_or_2_…` | verde |

**Requisitos no funcionales.**
- Validación numérica: toda la tabla de la spec dentro de su tolerancia (`test_wedge_validation`,
  `test_wedge_analysis`, `test_wedge_geometry`, `test_wedge_basal`, `test_wedge_settings`). El tutorial 1
  sale a 1e-9 relativo en volumen y a 1e-6 en FS, fuerzas y presión.
- Rendimiento: 190 pares ≈ 30 ms (< 200 ms); junta basal en el proyecto por defecto ≈ 180 ms (< 400 ms)
  (`test_wedge_timing`); aplicar 20 orientaciones con el cálculo de cuña sigue < 400 ms
  (`test_joints_timing`); arranque < 3 s (`test_startup`: los editores comunes se importan al abrir el
  diálogo de ajustes).
- Regla 7: la norma, el FS de diseño, la forma del bloque, la casilla de encaje y la familia basal mueven el
  número (`test_wedge_settings`, `test_wedge_basal`, `test_wedge_window`).
- Regla 9 y cabecera: los archivos nuevos y cambiados pasan `ogr_coreblock.testing.rule9` y `header`.

**Lista UX** (capturas offscreen con `QT_QPA_FONTDIR=C:/Windows/Fonts`, en inglés y español y en los dos
temas: ajustes 800 × 383, orientaciones con la familia basal 913 × 533 en inglés y 1014 × 533 en español,
ventana a 1366 × 728): marcada en la spec. Observaciones:
- El diálogo de ajustes mide lo que su página más ancha, la de la norma (≈ 1280 px de pista con fuentes
  reales; se abre a 800 × 383 y la tabla de coeficientes se desplaza): cabe a 1366 × 768.
- Los botones del diálogo de orientaciones salen en inglés en las capturas porque el guion no cambia el
  traductor de Qt (lo hace `change_language` en el programa), como en la 003.

**Criterios de finalización.** Hechos todos. La demostración la dio por buena la propietaria con las capturas
de las páginas de ajustes y de la familia basal (inglés y español, tema claro y oscuro) el 2026-12-08.

**Veredicto: completa.** La spec pasa a `spec/completed/` y el roadmap la marca «Hecho» (2026-12-08).

Lo que la propietaria debe saber:

- **Presión necesaria** (decisión 2): se usa el criterio de taludes; aviso a OGR-CoreBlock en
  `../../Promps/2026_12_08_suprablock_avisa_coreblock_presion_necesaria_de_taludes.md`. La frase de la
  decisión del 2026-12-06 en `../../00_ROADMAP.md` («pasiva, normal a la cara») sigue valiendo para túneles.
- **Junta basal** (decisión 5): la cuña máxima es definición propia, sin caso publicado; la grieta con
  junta basal queda para una spec posterior.
- **Mapa de dependencias**: `../../00_ROADMAP.md` no lista C-016c para S-004 (regla 10).
- **Registro del análisis**: al registrarse la cuña, el formato sube a 4 y se adaptaron los tests de las
  specs 001–003 que fijaban el formato 3, el registro vacío y los usuarios de una propiedad (ahora también
  «B1», la familia basal).

## Cambio del 2026-12-08: resistencia al corte en kPa (decisión 12)

- [x] **C1** La resistencia al corte de cada junta como tensión — RF-10
  - Hace: `shear_strength` (kPa, τ(σn) con los valores de cálculo; 0 sin contacto) en lugar de `strength`
    (kN) en cada cara de la cuña; la rotura plana (spec 005) la calcula igual.
  - Tests primero: `test_wedge_analysis::test_the_shear_strength_of_each_joint_is_a_stress` (tutorial 1,
    las tres cuñas, tensiones y resistencias a 1e-6).
  - Hecho cuando: la suite está en verde.
