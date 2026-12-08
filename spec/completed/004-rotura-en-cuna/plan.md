# Plan 004 — Rotura en cuña

Sin código. Cada apartado dice qué RF cubre. Spec aprobada y reevaluada el 2026-12-08.

**Paso 0, dependencias (regla 10).** Comprobadas el 2026-12-08 con la `v0.1.1` de OGR-CoreBlock
fijada e instalada desde su etiqueta: C-004, C-005, C-006, S-002 y S-003 hechas; las blandas C-009,
C-013 y C-016c están en la misma etiqueta y se usan desde el principio; C-007 y C-008 las conectan las
specs 007 y 009 (sección «Dependencias» de la spec).

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Paquete `core/wedge/`**: `geometry.py` (cuña tetraédrica: máxima, límites, grieta), `basal.py` (cuña con junta basal), `analysis.py` (medidas, equilibrio, resultado, registro del análisis «wedge»). Funciones puras de (talud, juntas, ajustes) a datos JSON. | Todo en `compute.py` del proyecto: mezclaría el anfitrión del cálculo con una rotura; la 005 y la 006 traerán sus paquetes igual. | RF-2–RF-15 |
| **Cuña máxima en coordenadas locales**: el vértice más bajo P en el origen, el punto C de la junta 1 en la cresta a H sobre P por su traza en la cara (la de la junta 2 si la de la junta 1 no sube), las juntas por P, la cara superior por C. Se prueban los cuatro códigos de las dos juntas en un lote de `block` (OGR-CoreBlock 004) y se queda el acotado y no vacío; después `removability` con las caras libres. | Construir el tetraedro por sus vértices (ORWA, Hoek y Bray): habría que repetir los casos especiales que el núcleo ya resuelve, y no serviría para la junta basal. | RF-2, RF-3, RF-4 |
| **Límites por homotecia con fórmula**: retroexcavación (máximo de back · (v − C)) y extensión a lo largo de la cresta de los vértices de la cuña máxima; el factor es el menor de B / retroexcavación y L / extensión (y 1), y la cuña escalada se rehace con H · s (homotecia respecto a C). | `scale_block` de OGR-CoreBlock 013: no tiene la retroexcavación como medida (su «extent» es máximo − mínimo, y el pie queda delante de la cresta); su fórmula de la homotecia es la misma. | RF-2b |
| **Grieta después de los límites**, como semiespacio `CLIP`: su punto a la distancia dada sobre la traza de la junta 1 en la cara superior, su normal hacia el vértice trasero; aceptada si el vértice trasero queda detrás y los otros tres no; área con `block`; ignorada bajo el área mínima. | Cortar antes de escalar: la ayuda dice que la berma no puede dejar la cuña más corta que la grieta, así que la grieta se mide en la cuña ya limitada (ORWA hace lo mismo). | RF-8 |
| **Junta basal por búsqueda en una variable**: las tres juntas se cortan en un vértice A; desplazar A a lo largo de la cresta no cambia la cuña y alejarlo de un punto O de la cresta la escala por homotecia, así que la cuña depende solo del ángulo θ de A en el plano perpendicular a la cresta. Para cada código de las tres juntas finito y removible (`removability`, que no depende de A) y cada θ de una malla de 72, la cuña de A a distancia 1 se escala al mayor tamaño que cabe (altura bajo la cresta ≤ H, retroexcavación ≤ B, extensión ≤ L: tres cocientes); se toma el mayor volumen y se afina θ con cinco mallas de 37 ángulos, cada una 18 veces más fina, alrededor del mejor (cada malla, un lote de `block`). Sin las cuñas de encaje, solo cuentan los θ cuya cuña tiene arista de cresta. | Optimizar las tres coordenadas de A con `scipy.optimize`: no aprovecha la homotecia y es frágil con los cambios de forma; `scale_to_line` de OGR-CoreBlock 013 para las cuñas de encaje: necesita un centro que ninguna fuente fija (decisión 6 de la spec). | RF-6, RF-7 |
| **Medidas y equilibrio en lote**: las cuñas se agrupan por número de semiespacios y se miden con un `block` por grupo (volumen, áreas, aristas, persistencia, vértices) y `face_angle`; el equilibrio con un `block_equilibrium` por grupo (caras: las juntas de la cuña), con `design_joint` y `design_weight` de OGR-CoreBlock 009 antes. | Una llamada por cuña: 190 llamadas no caben en 200 ms. | RF-9, RF-10, RF-17, RNF |
| **Presión necesaria del talud**: max(0, (FS_d · D − R) / A_cara) con D y R del equilibrio (de cálculo, con norma), 0 para las estables sin límite. Se avisa a OGR-CoreBlock (prompt en `../../Promps/`). | `block_equilibrium(exposed=…)`: es el criterio de túneles y no da los 0,44 kPa ni las presiones del tutorial 1 (decisión 2 de la spec). | RF-12 |
| **Resultado JSON** (`Result.data` de la spec 001): la lista de cuñas con sus campos en unidades internas y claves inglesas, la lista de pares sin cuña con su motivo (`Said.as_dict()`), la crítica, el FS mínimo, la forma, el FS de diseño y si es sobredimensionamiento. Los FS infinitos los escribe el fichero como `"inf"` (spec 001). | Guardar objetos de Python: el fichero y la API necesitan JSON; recalcular al abrir: la spec 001 guarda los resultados. | RF-10, RF-11, RF-13–RF-15 |
| **Ajustes en la sección `settings`**: `design` (FS de diseño, la norma elegida con su nombre, si es predefinida y sus quince coeficientes, y las normas de usuario) y `wedge` (forma, cuñas de encaje). La norma se lee con `DesignStandard` de OGR-CoreBlock 009, que comprueba los coeficientes. La huella deja fuera los nombres y las normas no elegidas. | Una sección nueva por spec: son de «Ajustes del proyecto», que ya es la sección `settings` (spec 001), y «Hacer de estos ajustes los de por defecto» los guarda juntos. | RF-1, RF-16, RF-17 |
| **Familia basal como campo `basal` de `Joints`** (una `Family` con clave `basal`, color y orientaciones), no dentro de `families`: así no entra en la numeración ni en los pares de la spec 003. Sus propiedades cuentan como usadas. | Una familia más con una marca: habría que excluirla en cada recorrido de la 003 (numeración, pares, plana, vuelco). | RF-18 |
| **Formato 4** con la conversión 3 → 4: `settings` recibe `analyses.wedge = true`, `design` y `wedge` por defecto; `joints` recibe la familia basal por defecto. `tests/data/format_v4.ogrsb`; los ejemplos 1–3 abren convertidos. | Leer los campos que faltan como opcionales: la spec 001 fijó que cada cambio sube la versión (decisión 33). | RF-19 |
| **API**: `settings_get` y `settings_set` con `design_fs`, `design_standard`, `user_standards`, `wedge_shape` y `socket_wedges`; `joint_orientations_set` con `basal`; `joints_get` con la familia basal; el resultado de la cuña en `project_summary` (como todo resultado). | Una operación `wedge_settings_set`: el diálogo de ajustes es uno y hace un paso «Project settings». | RF-1, RF-15–RF-18 |
| **Ventana**: en «Ajustes del proyecto», el FS de diseño en la página «Análisis» (una caja numérica que valida en línea), la página «Cuña» (desplegable y casilla con su porqué) y la página «Norma de diseño» con `DesignStandardEditor` de OGR-CoreBlock 016c; la familia basal en el diálogo de orientaciones mientras la forma sea «junta basal»; en la barra de estado, un hueco «wedge» con el FS mínimo («FS cuña: 0,989», «estable sin límite», «no se forma ninguna cuña») y, con norma, «(factor de sobredimensionamiento)»; su consejo da el motivo. | Una tabla provisional de cuñas: es la spec 010. | RF-1, RF-5, RF-11, RF-13, RF-16–RF-18 |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}`. `core` no importa Qt, `ogr_ui` ni `ogr_coreblock.ui`; sí
`ogr_coreblock.geometry`, `mechanics`, `strength`, `design` y `orientation`.

- `ogr_suprablock/core/wedge/geometry.py`: cuña tetraédrica. RF-2, RF-2b, RF-3, RF-4, RF-8.
- `ogr_suprablock/core/wedge/basal.py`: cuña con junta basal. RF-6, RF-7.
- `ogr_suprablock/core/wedge/analysis.py`: medidas, equilibrio, resultado y registro. RF-9–RF-15.
- `ogr_suprablock/core/project/sections.py`: `Settings` con `design` y `wedge`; importa el análisis para
  registrarlo. RF-1, RF-16, RF-17.
- `ogr_suprablock/core/joints/model.py`, `section.py`: la familia basal. RF-18.
- `ogr_suprablock/core/project/fileformat.py`: formato 4. RF-19.
- `ogr_suprablock/core/messages.py`: `wedge.*`, `settings.design_fs`, `basal.*`.
- `ogr_suprablock/api/ops/settings.py`, `joints.py`. RF-1, RF-15–RF-18.
- `ogr_suprablock/gui/project_settings.py`, `joint_dialogs.py`, `main_window.py`. RF-1, RF-5, RF-11,
  RF-16–RF-18.
- `ogr_suprablock/i18n/es_wedge.py` (nuevo) y `es_messages.py`.
- `tests/`: `test_wedge_geometry.py`, `test_wedge_basal.py`, `test_wedge_analysis.py`,
  `test_wedge_validation.py`, `test_wedge_settings.py`, `test_wedge_window.py`, `test_wedge_timing.py`,
  `data/format_v4.ogrsb`; se adaptan los de las specs 001–003 que fijaban el formato 3, los análisis
  registrados y los menús.

## Modelo de datos

Fichero, versión 4 (en unidades internas):

```
"settings": {
  "analyses": {"wedge": true},
  "design": {"factor_of_safety": 1.0,
             "standard": {"name": "none", "predefined": true, "factors": [1.0, …15]},
             "user_standards": [{"name": "Mine", "factors": [ …15 ]}]},
  "wedge": {"block_shape": "wedge", "socket_wedges": false}
},
"joints": {"properties": […], "families": […],
           "basal": {"colour": "#999999", "orientations": [{"dip": 40.0, "dip_direction": 180.0, "property": "p1"}]}}
```

- `block_shape`: `"wedge"` o `"basal_joint"`. FS de diseño finito > 0. La norma: 15 coeficientes que
  `DesignStandard` acepta; una predefinida debe coincidir con la de OGR-CoreBlock de su nombre.
- Conversión 3 → 4: los valores por defecto de arriba (familia basal con la primera propiedad).

Resultado de la cuña (`results.wedge.data`):

```
{"block_shape": "wedge", "design_fs": 1.0, "over_design": false,
 "wedges": [{"id": 1, "joints": [1, 2], "basal": null, "code": 0, "fs": 0.98859, "mode": "sliding_two",
             "sliding_on": ["joint_1", "joint_2"], "volume": 245.604, "weight": 6385.71, "height": 14.81,
             "areas": {"joint_1": …, "joint_2": …, "face": …, "upper_face": …, "tension_crack": 0.0},
             "faces": [{"joint": 1, "role": "joint_1", "area", "normal_force", "normal_stress", "shear_strength",
                        "trace_length", "persistence"}, …],
             "driving_force": …, "resisting_force": …, "required_pressure": 0.4435,
             "sliding": {"trend", "plunge"}, "intersection": {"trend", "plunge", "length"},
             "angles": {"face_j1_j2", "face_j1_crest", "face_j2_crest", "upper_j1_j2", "upper_j1_crest",
                        "upper_j2_crest"},
             "bench_width": 7.5, "backbreak": 7.5, "scale": 0.98723, "scaled_by": "bench_width",
             "socket": false, "tension_crack": false, "favourable": []}],
 "skipped": [{"joints": [1, 3], "basal": null, "reason": {"code", "message", "fields"}}],
 "critical": 1, "min_fs": 0.98859, "problems": [ … ]}
```

## Validación numérica

| Qué | Referencia | Tolerancia |
|---|---|---|
| Cuña máxima y berma | Proyecto por defecto (V 245,6, W 6385,71, D, R, FS 0,989, p 0,44) | sus cifras |
| Longitud, altura, áreas, fuerzas, presión | Tutorial 1 por lotes (15 cifras) | 1e-6 relativo |
| Sin límites | ORWA (V 8262,8; FS 1,751), cuña por defecto del programa de cuñas (W 80,258 MN; FS 0,9886) | sus cifras |
| Talud no horizontal y áreas | Priest (1993), problemas 6 y 7 (V 45,201 / 81,741; áreas a 3 decimales) | sus cifras |
| Intersección y FS estáticos | Kovari y Fritz (1976), Kumsar et al. (2000), problemas 1–4 | sus cifras |
| Norma | EN 1997-1: con c = 0, FS / γφ′ (DA1-C2) y FS / γRe (DA2) | 1e-9 relativo |
| Junta basal | Prisma de juntas verticales y basal horizontal: V = min(B, L/2)² · H (forma cerrada); toda cuña cabe en el talud y llega a un límite; cuña de encaje con y sin la casilla | 1e-6 relativo |
| Grieta | Corte de un tetraedro por un plano: volumen restado en forma cerrada (tetraedro del vértice trasero) | 1e-9 relativo |

## Estrategia de tests

- **Núcleo, sin Qt**:
  - `test_wedge_geometry.py`: cuña máxima y medida de H (junta 1 y, si no sube, junta 2); los cuatro
    códigos (el par 3-4 del tutorial 1 queda bajo la junta 3); cada motivo de RF-4; berma y longitud
    (escala, el límite que gobierna, una cuña menor no cambia); grieta (punto, aceptación, área mínima,
    berma más corta que la grieta); centrado en el origen; voladizo.
  - `test_wedge_basal.py`: prisma en forma cerrada; código finito y removible; sin longitud o berma o con
    grieta, el motivo; encaje con y sin la casilla (regla 7: la casilla mueve el volumen).
  - `test_wedge_analysis.py`: los campos de RF-10, modo, estable sin límite, crítica y empate, motivo más
    frecuente, cohesión señalada, norma (regla 7: la norma y el FS de diseño mueven el número), talud que
    no es talud, la API da lo mismo que el núcleo.
  - `test_wedge_validation.py`: la tabla de validación (los nombres de la referencia no aparecen: regla 9).
  - `test_wedge_settings.py`: sección `settings` (ida y vuelta, rangos, norma inválida, huella), formato 4
    y conversión de los ejemplos 1–3, familia basal (lectura, comprobación, propiedad en uso), API.
- **Ventana, offscreen** (`test_wedge_window.py`): las páginas «Análisis», «Cuña» y «Norma de diseño»
  (abrir con lo del proyecto, un paso al aceptar, FS de diseño inválido no acepta y dice por qué, la
  casilla en gris con su porqué), la familia basal en el diálogo de orientaciones (no se borra, no se
  excluye, no se renombra; aplica con un paso), la barra de estado (FS, sin cuña, estable sin límite,
  sobredimensionamiento).
- **Idioma, tema y tamaño**: claves nuevas en el test de textos; las páginas en español y tema oscuro
  caben a 1366×768; capturas offscreen en el scratchpad para la lista UX.
- **Rendimiento** (`test_wedge_timing.py`): 190 pares < 200 ms; basal del proyecto por defecto < 400 ms.

**UX (RF y guía):** B2 (cambiar un dato recalcula: el análisis registrado entra en el recálculo de la
spec 001), B5 (FS mínimo en la barra de estado con su criterio), B6 (casilla de encaje y motivos), B8 (la
caja del FS de diseño), B9 (un paso por diálogo), B11 (estable sin límite, cohesión, sobredimensionamiento).

Textos nuevos en `i18n/es_wedge.py`; los mensajes del núcleo en `es_messages.py`.

## Riesgos

- **La cuña máxima con junta basal es definición propia** (decisión 5): si aparece un caso de la
  referencia con números, puede no coincidir; se cambiaría primero la spec.
- **La presión necesaria es una relación inferida** (decisión 2), comprobada en siete cuñas; un caso con
  FS de diseño distinto de 1 la confirmaría.
- **Huella de las juntas**: la familia basal está en la huella también con la forma «cuña»; cambiarla
  deja el resultado desfasado sin motivo hasta recalcular (aceptado: el recálculo es inmediato).
- **Tests de la 001 que registran análisis falsos con la clave «wedge»**: siguen valiendo porque
  `analyses()` vacía y repone el registro; los ficheros de ejemplo se leen con el registro real.
