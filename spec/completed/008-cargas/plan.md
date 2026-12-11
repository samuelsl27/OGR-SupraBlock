# Plan 008 — Cargas

Sin código. Cada apartado dice qué RF cubre. Spec reevaluada el 2026-12-11 (la propietaria pidió reevaluarla,
planificarla y hacer todas sus tareas en una vez; decisiones 1 y 2 suyas).

**Paso 0, dependencias (regla 10).** Comprobadas el 2026-12-11 con la `v0.1.2` de OGR-CoreBlock fijada e instalada
desde su etiqueta: C-006 en la etiqueta; S-004–S-007 hechas; la blanda C-009 en la etiqueta, usada desde el
principio (`design_load`, `design_seismic`).

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Paquete `core/loads/`**: `model.py` (los datos, sus valores por defecto, sus rangos y la tabla `FIELDS` que leen el fichero, la API y los diálogos, como `core/water/model.py`), `section.py` (la sección `loads`), `blocks.py` (las fuerzas de las cargas sobre los bloques de la cuña y la plana), `toppling.py` (las fuerzas del vuelco en la sección). | Meter las cargas en cada rotura: las tres comparten el modelo, las direcciones y los coeficientes de la norma. | RF-1–RF-15 |
| **Una sección `loads` nueva** con `pressure {slope_face, upper_face}` (cada una `apply, trend, plunge, pressure, model, action, effect`), `seismic {direction, horizontal, vertical, coefficient, trend, plunge, vector}`, `point_loads [ {trend, plunge, magnitude, face, height_below_crest, distance_from_crest, action, effect} ]` y `application {sliding}`. La huella deja fuera lo que no mueve un resultado (una presión sin marcar, los datos de las otras formas del sismo, la acción y el efecto sin norma no: la norma está en `settings`, se dejan). | Repartirla por `settings` y `slope`: los cuatro diálogos y la 017 las nombran juntas, y la relación del punto de aplicación la guarda la referencia con las cargas. | RF-1, RF-3, RF-16 |
| **Fuerzas de la cuña y la plana** (`loads_on_blocks`): para un lote de bloques (sus papeles, el `block` de OGR-CoreBlock 004 y sus pesos de diseño), por bloque la fuerza activa y la pasiva de las presiones (p · A de la cara del talud o la superior), la de las cargas puntuales (a todo bloque con esa cara de área > 0) y la del sismo (k · W de diseño en la dirección de RF-8/RF-9), cada una por su coeficiente de la norma; `active` y `passive` van a `block_equilibrium`. | El argumento `seismic` de `block_equilibrium`: no admite coeficientes negativos ni la suma de horizontal y vertical; como fuerza activa da lo mismo (OGR-CoreBlock 006, A = W + activa + k W d̂). | RF-5, RF-8–RF-10, RF-12, RF-15 |
| **Fuerzas del vuelco** (`toppling_loads`): por bloque, con su punto en la sección (x hacia el macizo desde el pie, z arriba) y la dirección proyectada (x = d · atrás, z = d_z): la presión en lo alto (el ancho que corresponde a cada cara; el de la cresta, por la mitad; decisión 5), cada carga puntual dividida por la longitud del talud en lo alto del bloque bajo su punto, y el sismo en el centro de gravedad. Entran por `TopplingOptions.active` (la entrada de la spec 006) sumadas a lo que dé quien llame. | Polígonos 3D: el vuelco es una sección por metro. | RF-6, RF-10, RF-13, RF-14 |
| **El punto de una carga puntual en el vuelco**: en la cara, la cota H − h desde el pie; en la cara superior, la x de la cresta más la distancia; las dos son lineales en u a lo largo de la superficie (u = z / (sen α + tan(θ − α) cos α) en la cara; u = u_c + d / (cos α − tan(θu − α) sen α) detrás), el bloque i = ⌊u / Δx⌋ y el punto (u, alto del bloque i). Fuera de la cara o más allá del último bloque, ignorada y apuntada. | Buscar la raíz numéricamente: la superficie es recta a trozos. | RF-13, RF-14 |
| **Vuelco talud arriba** (`_Blocks.upslope`): para cada grupo que llega al último bloque, con la resistencia de diseño a F = 1, de pie a cabeza: P = [L·R − S_j(R)·Δx − ½W(y sen α + Δx cos α) − T·2Δx/3 + M_ext] / M, con R el empuje del de abajo (en lo alto de su contacto L), S_j el corte de esa junta, M_ext el momento de las fuerzas externas respecto a la esquina superior de la base (positivo talud arriba) y M lo alto del contacto con el de arriba; pasa max(P, 0). El último bloque divide por su altura (como el pie de la 006): si P > 0, aviso `toppling.upslope`. | Solo el bloque de arriba: da estable el problema 12 (la carga está en los bloques de la cara; decisión 1). | RF-17 |
| **Escalón nulo** (RF-18): `toppling_section` rechaza solo α > β (antes α ≥ β); el mensaje dice «más inclinada»; el resto de la generación ya admite b = 0. | — | RF-18 |
| **Clase de una carga** (`action`, `effect`): `"permanent"`/`"variable"` y `"unfavourable"`/`"favourable"`/`"neutral"`, por defecto variable y neutra (decisión 2); a `design_load` con `LoadAction`/`LoadEffect`. El sismo, por `design_seismic(1)` (el coeficiente puede ser negativo). | Clasificar sola la carga por su efecto: la ayuda pide la clase al usuario y OGR-CoreBlock 009 no decide. | RF-15 |
| **Resultados**: el resumen de cada rotura da `loads` (como el fichero, con sus problemas); la cuña y la plana, por bloque `loads: {pressure, passive, point_loads, seismic}` (vectores kN de diseño); el vuelco, por bloque `load_forces` ([{kind, force [fx, fz], point [x, z]}]) y por junta `ignored_point_loads` (filas desde 1) y `warnings` (mensajes: `loads.point_off_blocks`, `toppling.upslope`); `favourable` lleva `"pressure"`, `"point_loads"` o `"seismic"` cuando empujan en contra del movimiento. | Solo el FS: la 010 dibuja las flechas y la 016 informa. | RF-19, RF-20 |
| **Formato 8** con la conversión 7 → 8 (la sección por defecto); `tests/data/format_v8.ogrsb`. | Leerla como opcional: la spec 001 fijó que cada cambio sube la versión. | RF-3 |
| **API** (`api/ops/loads.py`): `loads_get`, `pressure_loads_set(slope_face, upper_face)` («Pressure loads»), `seismic_load_set(...)` («Seismic load»), `point_loads_set(loads)` («Point loads»), `force_application_set(sliding)` («Point of force application»); cada una lee otra vez el conjunto (comprobado por su ruta) y no hace paso si nada cambia. | Una operación por campo: cada diálogo hace un paso. | RF-21, RF-23 |
| **Ventana**: el menú «Loading» / «Cargas» con sus cuatro acciones (`gui/load_dialogs.py`: `PressureEditor`, `SeismicEditor`, `PointLoadsEditor`, `ForceApplicationEditor` en el `EditorDialog` de OGR-CoreBlock 016); los campos de dirección del sismo que la forma no usa, grises con su porqué; acción y efecto grises sin norma; la tabla de cargas puntuales con sus botones y la nota de cada fila; el aviso de vuelco talud arriba en las notas de la barra de estado. | Un solo diálogo de cargas: la referencia tiene cuatro y el usuario los busca por su nombre. | RF-14–RF-16, RF-22 |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}`. `core` no importa Qt ni las unidades; sí `ogr_coreblock.design`.

- `ogr_suprablock/core/loads/__init__.py`, `model.py`, `section.py`, `blocks.py`, `toppling.py`. RF-1–RF-15.
- `ogr_suprablock/core/project/sections.py` (registro), `fileformat.py` (formato 8). RF-3.
- `ogr_suprablock/core/wedge/analysis.py`, `core/planar/analysis.py`, `core/toppling/analysis.py`,
  `core/toppling/geometry.py`: las cargas en el equilibrio, el aviso, el escalón nulo y el resultado. RF-5–RF-20.
- `ogr_suprablock/core/messages.py`: `loads.*`, `toppling.upslope`.
- `ogr_suprablock/api/ops/loads.py` (nuevo), `__init__.py`. RF-21, RF-23.
- `ogr_suprablock/gui/load_dialogs.py` (nuevo), `actions.py`, `inventory.py`, `main_window.py`. RF-22.
- `ogr_suprablock/i18n/es_loads.py` (nuevo), `__init__.py`, `es_messages.py`.
- `tests/`: `test_loads_model.py`, `test_loads_forces.py`, `test_loads_toppling.py`, `test_loads_validation.py`,
  `test_loads_api.py`, `test_loads_dialogs.py`, `test_loads_timing.py`, `data/format_v8.ogrsb`; se adaptan los que
  fijaban el formato 7 y el límite α ≥ β.

## Modelo de datos

Fichero, versión 8 (unidades internas: grados, kPa, kN, m):

```
"loads": {
  "pressure": {
    "slope_face": {"apply": false, "trend": 0.0, "plunge": 0.0, "pressure": 0.0, "model": "active",
                   "action": "variable", "effect": "neutral"},
    "upper_face": {… lo mismo …}},
  "seismic": {"direction": "slope", "horizontal": 0.0, "vertical": 0.0, "coefficient": 0.0,
              "trend": 0.0, "plunge": 0.0, "vector": [0.0, 0.0, 0.0]},
  "point_loads": [{"trend": 0.0, "plunge": 0.0, "magnitude": 0.0, "face": "slope_face",
                   "height_below_crest": 0.0, "distance_from_crest": 0.0,
                   "action": "variable", "effect": "neutral"}],
  "application": {"sliding": 0.75}
}
```

`direction`: `"slope"`, `"trend_plunge"` o `"vector"`; `model`: `"active"`, `"passive"`; `face`: `"slope_face"`,
`"upper_face"`. La conversión 7 → 8 añade la sección por defecto y dice «Convertido del formato 7 al 8».

## Validación numérica

Las de la tabla de la spec, con sus tolerancias, en `test_loads_validation.py`, por el modelo de cargas (no por la
entrada `active`); las geometrías y las cargas de los modelos de la referencia escritas en números (regla 9). Los
prototipos del 2026-12-11 dieron: tutorial 4 con sismo, cuñas y plana a 1e-15 y vuelco 0,7014777907 (2e-11);
presión 2,1462, 1,0643, 1,2638; carga puntual 2,14618; T27–T31 1,00006, 0,99998, 1,00007, 0,99996; Dinar 0,98719;
Mayuyama 1,07840, 0,96781, 1,06592; Lakhwar a 4,7e-6; Kliche 1,2223251; vuelco 7b 1,0384, 8a 1,0409, 8b 1,0412, 8c
1,0120, 8d 1,0126, 10 0,64289; problema 12 con aviso (P = 2431 kN/m) y sin él sin la presión.

## Estrategia de tests

- Núcleo (sin Qt): modelo y rangos (RF-1, RF-2), sección, huella y formato 8 (RF-3); fuerzas de bloque con
  soluciones cerradas (presión = p · A, carga puntual a todo bloque, sismo k · W con cada forma, signos, vector nulo,
  pasiva distinta de activa; RF-5, RF-8–RF-12); el vuelco por bloque (puntos a mano, el bloque de la cresta, cargas
  ignoradas; RF-6, RF-13, RF-14); normas (acción, efecto, coeficiente sísmico; RF-15); vuelco talud arriba y escalón
  nulo (RF-17, RF-18); resultados y lo favorable (RF-19, RF-20); regla 7: cada dato mueve el FS (incluida la
  relación del punto de aplicación en el problema 9d).
- API: get y los cuatro set, pasos con nombre, deshacer, rechazo por su ruta (RF-21, RF-23).
- Ventana (offscreen): los cuatro diálogos, sus grises con porqué, la tabla con añadir varias, copiar y pegar, las
  acciones del menú «Cargas» y el aviso en la barra de estado (RF-14–RF-16, RF-22).
- Idioma y tema: `test_i18n` y capturas offscreen en los dos idiomas y temas.
- Tiempos (`TIMED`): 20 cargas puntuales en los proyectos de los tutoriales < 400 ms.

## Riesgos

- El vuelco talud arriba no tiene un número publicado (es un aviso): si la referencia publica su equilibrio, se
  reabre con un cambio de spec.
- El reparto del bloque de la cresta (decisión 5) sale de un solo número publicado (1,264): se apunta.
- La spec 009 sumará sus bulones por las mismas entradas `active`/`passive`: las cargas van por `loads`, aparte.
