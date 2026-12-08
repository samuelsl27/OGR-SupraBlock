# Plan 005 — Rotura plana

Sin código. Cada apartado dice qué RF cubre. Spec aprobada y reevaluada el 2026-12-08.

**Paso 0, dependencias (regla 10).** Comprobadas el 2026-12-08 con la `v0.1.2` de OGR-CoreBlock
fijada e instalada desde su etiqueta: C-004, C-005, C-006, S-002 y S-003 hechas; las blandas S-004,
C-009 y C-012 están hechas y se usan desde el principio; C-007 la conecta la spec 007 (sección
«Dependencias» de la spec, con el aviso de C-004, que faltaba en la tabla).

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Paquete `core/planar/`**: `geometry.py` (el bloque: proyección aparente, bloque máximo, berma, grieta) y `analysis.py` (medidas, equilibrio, resultado, registro del análisis «planar»). Funciones puras de (talud, juntas, ajustes) a datos JSON, como `core/wedge/`. | Generalizar `core/wedge/` para que construya también la plana: su cuña máxima, su homotecia y sus pares no sirven al prisma; mezclaría dos roturas con reglas distintas (decisión 2 de la spec). | RF-1–RF-16 |
| **Bloque máximo por semiespacios** de OGR-CoreBlock 004: cara del talud y cara superior por el origen (spec 002), la junta con su normal hacia abajo (el bloque encima) y dos planos laterales `FREE` de normal ±cresta a L/2 del origen (L = 1 con la longitud automática). La junta pasa por el pie del extremo en que queda más baja: de los dos puntos del pie (en cada extremo, H por debajo de la cresta, sobre la cara y perpendicular a la cresta), el de mayor n·x con n la normal hacia arriba de la junta. Todas las juntas en un lote de `block`. | Construir el prisma por sus vértices (fórmulas en sección de Hoek y Bray): no sirve para la traza inclinada del buzamiento real (tutorial 1) ni para el voladizo, que el núcleo ya resuelve. | RF-3, RF-5 |
| **Motivos de RF-2 por los ángulos en sección** antes de construir: el buzamiento aparente de la junta en la dirección de la cara (`apparent_dip` de OGR-CoreBlock 002) frente al ángulo de la cara y al de la cara superior de la spec 002; un bloque construido vacío o no acotado da el motivo genérico. | Deducir el motivo del bloque vacío: no distingue «no aflora» de «no corta la cara superior». | RF-2 |
| **Berma por desplazamiento de la junta**: la retroexcavación (máximo de back · (v − O) de los vértices) es lineal en el término d de la junta mientras el bloque no cambia de forma; el paso es Δd = (B − b) / (back · M⁻¹e₁), con M las normales de la junta, la cara superior y un plano lateral (el vértice trasero), y se repite con los vértices reales hasta 1e-9 m (dos pasadas bastan; en lote). | Bisección en d: 40 llamadas a `block` por junta; homotecia de la cuña (`scale_block` de OGR-CoreBlock 013): escalaría también la longitud, y el proyecto por defecto conserva sus 25 m (decisión 2). | RF-3b |
| **Grieta después de la berma**, como semiespacio `CLIP`: su punto en la cara superior a la distancia T en horizontal y perpendicular a la cresta, en el origen (q = O + T · back + t · ẑ sobre la cara superior); su normal exterior hacia los vértices traseros; aceptada si los vértices de la junta con la cara superior quedan detrás y los demás no (1e-9 m); su área con `block`; ignorada bajo el área mínima. | Medir T a lo largo de la cara superior: los pesos de Sharma et al. con berma inclinada no salen (decisión 4). | RF-4 |
| **Buzamiento aparente como proyección de los datos**: la junta, la cara superior y la grieta se sustituyen por planos de buzamiento \|ψ\| y dirección α (α + 180° si ψ < 0), con ψ su buzamiento aparente en la dirección de buzamiento α de la cara; la cara queda como está; después, el mismo constructor. Los límites laterales de la spec 003 se aplican antes, con las orientaciones reales. | Un constructor en sección aparte: dos caminos que deberían dar lo mismo cuando la junta es paralela a la cara; así el 2D equivalente es el mismo prisma y el tutorial 1 aparente se compara con la sección cerrada. | RF-6 |
| **Medidas y equilibrio en lote**: un `block` por clase de bloque (con grieta o sin ella), `block_equilibrium` con la junta como única cara, `design_joint` y `design_weight` de OGR-CoreBlock 009 antes, la entrada `active` de las specs 007 y 008 como en la cuña. La resistencia al corte de la junta, τ(σn) en kPa con los valores de cálculo (la misma función que la cuña, decisión 12 de la spec 004). | Una llamada por junta: 20 llamadas siguen cabiendo, pero el lote es lo que ya hace la cuña. | RF-7–RF-13 |
| **Lo común con la cuña se comparte, no se copia**: las propiedades de las juntas para el núcleo (modelo, parámetros, ondulación y si tiene cohesión o tracción), los modos y la presión necesaria del talud pasan de `core/wedge/analysis.py` a funciones públicas que importan las dos roturas. | Copiarlas: una regla en dos sitios se queda obsoleta en uno (`AGENTS.md`). | RF-7, RF-12, RF-13 |
| **Resultado JSON** (`Result.data`): la lista de bloques con sus campos en unidades internas y claves inglesas, la lista de juntas sin bloque con su motivo (`Said.as_dict()`), el crítico, el FS mínimo, el motivo más frecuente, la definición de orientación, si es por metro, el FS de diseño y si es sobredimensionamiento. | Guardar objetos de Python: el fichero y la API necesitan JSON. | RF-9–RF-16 |
| **Ajuste en `settings.planar.orientation_definition`** (`"true_dip"` o `"apparent_dip"`), en la huella del modelo; `Settings.orientation_definition`. | En `settings.analysis`: no existe esa sección, y la clave dice de qué rotura es (decisión 5 de la spec). | RF-17 |
| **Formato 5** con la conversión 4 → 5: `settings.analyses.planar = true` y `settings.planar` por defecto; `tests/data/format_v5.ogrsb`; los ficheros de los formatos 1–4 abren convertidos. | Leer el campo como opcional: la spec 001 fijó que cada cambio sube la versión (decisión 33). | RF-18 |
| **API**: `settings_get` y `settings_set` con `orientation_definition`; el resultado plano en `project_summary` (como todo resultado). | Una operación aparte: el diálogo de ajustes es uno y hace un paso «Project settings». | RF-16, RF-17 |
| **Ventana**: en «Análisis», el desplegable «Definición de orientación» (texto traducido, valor en `itemData`), en gris con su porqué mientras «Plana» no esté marcada; en la barra de estado, un hueco «planar» con el FS mínimo («FS plana: 1,213», «estable sin límite», «no se forma ningún bloque plano»), «(factor de sobredimensionamiento)» y «(2D equivalente)»; su consejo da la junta crítica o el motivo. El hueco de la cuña y el de la plana los hace la misma función. | Una tabla provisional de bloques: es la spec 010. | RF-14, RF-15, RF-17 |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}`. `core` no importa Qt, `ogr_ui` ni `ogr_coreblock.ui`; sí
`ogr_coreblock.geometry`, `mechanics`, `strength`, `design` y `orientation`.

- `ogr_suprablock/core/planar/__init__.py`, `geometry.py`: el bloque. RF-2–RF-6.
- `ogr_suprablock/core/planar/analysis.py`: medidas, equilibrio, resultado y registro. RF-1, RF-7–RF-16.
- `ogr_suprablock/core/wedge/analysis.py`: lo común, público (propiedades, modos, presión).
- `ogr_suprablock/core/project/sections.py`: `Settings.orientation_definition`, lectura, escritura y
  huella. RF-17.
- `ogr_suprablock/core/project/compute.py`: importa el análisis plano para registrarlo.
- `ogr_suprablock/core/project/fileformat.py`: formato 5. RF-18.
- `ogr_suprablock/core/messages.py`: `planar.*`.
- `ogr_suprablock/api/ops/settings.py`. RF-16, RF-17.
- `ogr_suprablock/gui/project_settings.py`, `main_window.py`. RF-14, RF-15, RF-17.
- `ogr_suprablock/i18n/es_planar.py` (nuevo), `__init__.py` y `es_messages.py`.
- `tests/`: `test_planar_geometry.py`, `test_planar_analysis.py`, `test_planar_validation.py`,
  `test_planar_settings.py`, `test_planar_window.py`, `test_planar_timing.py`, `data/format_v5.ogrsb`; se
  adaptan los de las specs 001–004 que fijaban el formato 4 y los análisis registrados.

## Modelo de datos

Fichero, versión 5 (en unidades internas):

```
"settings": {
  "analyses": {"wedge": true, "planar": true},
  "design": { … spec 004 … },
  "wedge": { … spec 004 … },
  "planar": {"orientation_definition": "true_dip"}
}
```

- `orientation_definition`: `"true_dip"` o `"apparent_dip"`.
- Conversión 4 → 5: `analyses.planar = true` y `planar` por defecto.

Resultado de la plana (`results.planar.data`):

```
{"orientation_definition": "true_dip", "per_metre": false, "design_fs": 1.0, "over_design": false,
 "blocks": [{"id": 1, "joint": 3, "fs": 1.2128, "mode": "sliding_one",
             "volume": 555.5, "weight": 14443.1, "unit_weight": 26.0, "height": 5.93, "slope_height": 15.0,
             "slope_length": 25.0, "bench_width": 7.5, "backbreak": 7.5,
             "areas": {"joint": …, "face": …, "upper_face": …, "tension_crack": 0.0},
             "angles": {"face": 65.0, "plane": 30.0, "upper_face": 0.0, "tension_crack": 0.0},
             "sliding": {"trend": 185.0, "plunge": 30.0}, "waviness": 0.0,
             "plane_length": 27.67, "crack_length": 0.0,
             "normal_force": …, "normal_stress": …, "shear_strength": …,
             "driving_force": 7221.55, "resisting_force": 8758.26, "required_pressure": 0.0,
             "scale": 0.395, "scaled_by": "bench_width", "tension_crack": false, "favourable": []}],
 "skipped": [{"joint": 1, "reason": {"code", "message", "fields"}}],
 "critical": 1, "min_fs": 1.2128, "reason": null, "problems": []}
```

`scale`: la altura del bloque entre la del bloque máximo (el factor de la homotecia en sección cuando la
traza es paralela a la cresta); `scaled_by`: `"bench_width"` o `""`.

## Validación numérica

| Qué | Referencia | Tolerancia |
|---|---|---|
| Bloque, berma y fuerzas | Proyecto por defecto (V 555,5, altura 5,93, W, D, R, FS 1,213, p 0, longitud del plano 27,67) | sus cifras |
| Buzamiento real con traza inclinada | Tutorial 1 por lotes (15 cifras): todas las columnas | 1e-9 relativo en geometría, 1e-6 en fuerzas y FS |
| Berma con traza inclinada | Tutorial 5 por lotes, filas 1–3 (con el buzamiento de la cara deducido de la altura) | 1e-6 relativo |
| Buzamiento aparente | Tutorial 1 en sección: área cerrada · 50, FS = tan φ / tan ψp | 1e-9 relativo |
| Geometría por metro y grieta | Sau Mau Ping en seco (Hoek 2007; manual de verificación, problema 1) | sus cifras (4 decimales) |
| Berma y grieta inclinadas | Sharma et al. (1995): 18 pesos | ±0,005 t |
| Grieta hacia el macizo y cohesión | Lakhwar en seco (Sharma et al. 1993): 8 FS | ±5e-6 |
| Unidades imperiales | Cedar Bluff (Watts y West 1985): 3 FS | ±0,0005 |
| Ondulación y modelos | Miller (1988): 96 FS por el análisis plano | ±0,001 |
| Estable sin límite | Junta horizontal, cara superior que sube | modo |

## Estrategia de tests

- **Núcleo, sin Qt**:
  - `test_planar_geometry.py`: bloque máximo (proyecto por defecto sin berma: sección cerrada · 25; con
    berma, 555,5); traza inclinada (tutorial 1, el extremo del pie); cada motivo de RF-2; berma (una
    menor no cambia; desplazamiento con traza inclinada); longitud automática por metro; grieta (punto
    horizontal, aceptación, área mínima, berma más corta que la grieta, grieta que corta la cara, grieta
    hacia el macizo); buzamiento aparente (los planos proyectados; mismo bloque con la junta paralela);
    voladizo; talud que no es talud.
  - `test_planar_analysis.py`: los campos de RF-9 del proyecto por defecto y del tutorial 1; modos;
    estable sin límite; se separa (entrada de fuerzas activas); crítico y empate; ninguna junta; motivo
    más frecuente; cohesión señalada; norma y FS de diseño (regla 7: mueven el número); la definición de
    orientación mueve el número (regla 7); la API da lo mismo que el núcleo.
  - `test_planar_validation.py`: la tabla de validación (los nombres de la referencia no aparecen: regla
    9).
  - `test_planar_settings.py`: sección `settings` (ida y vuelta, valor desconocido rechazado por su ruta,
    huella), formato 5 y conversión de los ejemplos 1–4, API (un paso, desfasa el resultado, deshacer).
- **Ventana, offscreen** (`test_planar_window.py`): el desplegable de «Análisis» (abre con lo del
  proyecto, un paso al aceptar, en gris con su porqué sin «Plana»), la barra de estado (FS, sin bloque con
  el motivo, estable sin límite, sobredimensionamiento, 2D equivalente, en español).
- **Idioma, tema y tamaño**: claves nuevas en el test de textos; la página en español y tema oscuro
  cabe a 1366×768; capturas offscreen en el scratchpad para la lista UX.
- **Rendimiento** (`test_planar_timing.py`): 20 orientaciones planas < 100 ms.

**UX (RF y guía):** B2 (el análisis registrado entra en el recálculo de la spec 001), B5 (FS mínimo
en la barra de estado con su criterio), B6 (motivos; desplegable en gris con su porqué), B9 (un paso
por diálogo), B11 (estable sin límite, cohesión, sobredimensionamiento, 2D equivalente).

Textos nuevos en `i18n/es_planar.py`; los mensajes del núcleo en `es_messages.py`.

## Riesgos

- **La longitud automática por metro es decisión propia** (decisión 3 de la spec): si aparece un caso
  de la referencia con longitud automática y números, puede no coincidir en volumen (no en FS); se
  cambiaría primero la spec.
- **El punto de la grieta a mitad de la longitud** (decisión 4) solo importa con buzamiento real y la
  grieta de rumbo distinto del de la cresta; ningún caso publicado lo fija.
- **La berma desplaza la junta** (decisión 2), comprobada con traza paralela (proyecto por defecto) e
  inclinada (tres filas del tutorial 5); con una cresta inclinada no hay caso.
- **Registrar la plana** cambia el formato a 5 y los tests de las specs 001–004 que fijaban el 4 o el
  conjunto de análisis registrados; se adaptan como hizo la 004.
- **El FS mínimo de la barra de estado del proyecto por defecto** pasa a tener dos huecos (cuña y
  plana): el ancho a 1366 px se comprueba con las capturas.
