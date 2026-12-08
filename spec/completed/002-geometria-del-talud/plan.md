# Plan 002 — Geometría del talud

Sin código. Cada apartado dice qué RF cubre. Spec aprobada y reevaluada el 2026-12-08.

**Paso 0, dependencias (regla 10).** Comprobadas el 2026-12-08 con la `v0.1.1` de OGR-CoreBlock
fijada e instalada desde su etiqueta: C-002, C-012 y S-001 hechas. La blanda C-016a está en esa
misma etiqueta (sección «Dependencias» de la spec), así que se usa desde el principio: no hay nada que
conectar después.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Una sección `slope` del modelo** con seis grupos: `origin`, `face`, `upper_face`, `base`, `tension_crack` y `material`. Es un valor inmutable (dataclasses congeladas), como la sección `settings` de la 001. Se lee campo a campo con su ruta y su motivo. | Dos secciones (geometría y propiedades): las dos las usan las mismas roturas y el agua de la 007 va en su propia sección; partir el talud en dos no aporta nada y alarga la conversión de formato. | RF-1, RF-2, RF-4, RF-9–RF-11, RF-21 |
| **Las casillas guardan su dato al lado**: `use_default_length` con `length`, `use_default_bench_width` con `bench_width`, `exists` con los datos de la grieta y `use_minimum_area` con `minimum_area`, como los ficheros de la referencia. Al volver a marcar, el dato reaparece. | Un valor nulo para «automática»: se perdería el último dato y el diálogo no podría devolverlo. | RF-2, RF-4, RF-10 |
| **La huella del modelo deja fuera lo inactivo**: la longitud con «automática», la berma con «automática», la grieta desmarcada y el área mínima desmarcada. Cambiar un dato oculto marca el proyecto como cambiado, pero no deja ningún resultado desfasado. | Meterlo todo: un dato que no usa ningún cálculo dejaría resultados desfasados sin motivo (spec 001, «Dos huellas»). | RF-8, RF-10 |
| **Geometría del talud en `core/slope/geometry.py`**: una función pura, del dato a un valor inmutable con las normales exteriores de las dos caras, la cresta, la dirección hacia la que mira el talud, los ángulos en sección, la base, el pie, la berma, los extremos y los semiespacios (normal, d) que usarán las 004–006. Se apoya en las funciones validadas de OGR-CoreBlock 002 (`plane_normal`, `intersection_line`, `apparent_dip`, `line_from_vector`). | Que cada rotura deduzca la cresta y la berma por su cuenta: tres maneras de medir lo mismo (RF-3, RF-5, RF-6). Escribir las fórmulas otra vez aquí: lo común se pide, no se escribe (principio 1). | RF-3, RF-5–RF-8, RF-12 |
| **Voladizo = la normal exterior de la cara cambia de signo.** La roca está en n·x ≤ d con n la normal exterior. Sin voladizo, n es la normal hacia arriba del plano (OGR-CoreBlock 002, RF-4); con voladizo, su opuesta. | Pedir un buzamiento mayor de 90°: OGR-CoreBlock 002 lo rechaza (`DIP_OUT_OF_RANGE`) y la referencia usa la casilla. | RF-7 |
| **Sentidos.** La cresta apunta a la derecha de quien mira la cara desde fuera. «Mira hacia» es la horizontal perpendicular a la cresta en planta, hacia el lado de la normal exterior de la cara. «Detrás» es su opuesta. La base es horizontal, H por debajo del punto de referencia de la cresta (el origen aquí). El pie bajo el origen está en la sección vertical que pasa por el origen en la dirección hacia la que mira el talud. El ángulo de cada cara en esa sección sale del buzamiento aparente (Hoek y Bray 1981, cap. 3). | Medir en el plano perpendicular a la cresta en 3D: con la cresta inclinada no es vertical, y la ayuda de la referencia mide la berma y la altura en horizontal y en vertical. | RF-3, RF-5, RF-12 |
| **Validez del talud**: (1) las caras no son paralelas (`intersection_line` válido); (2) la cara baja desde la cresta: la dirección de la cara perpendicular a la cresta, hacia el lado de la roca bajo la cara superior, tiene componente z < 0. El voladizo no cambia (2) (decisión 18 de la spec): el diálogo muestra hacia dónde mira el talud y el ángulo de la cara en sección. | Comparar los buzamientos de las dos caras: solo vale si tienen la misma dirección. El criterio vectorial vale para cualquier par. | RF-17, RF-17b |
| **Mensajes del núcleo** en `core/messages.py` (plantillas inglesas): rangos de campo (`field.positive`, `field.not_negative`, `field.between`) y del talud (`slope.no_crest`, `slope.not_a_slope`). La ventana los traduce. | Textos en el diálogo: la API daría otra cosa que la ventana. | RF-16, RF-17, RF-22 |
| **Formato 2** con la sección `slope` y la conversión 1 → 2: la sección que falta toma sus valores por defecto. Lleva `tests/data/format_v2.ogrsb`; el ejemplo del formato 1 se queda y abre convertido. | Dejar el formato 1 y aceptar la sección como opcional: la 001 fijó que cada sección nueva sube la versión (decisión 33). | RF-21 |
| **Registro de la sección**: `core/project/sections.py` importa al final `core/slope/section.py`, que registra `slope` después de `settings`. Las secciones salen así en el orden del flujo. | Registrarla desde `api` o `gui`: el núcleo sin la API no conocería el talud y un fichero leído en `core` lo rechazaría. | RF-21 |
| **API**: `slope_get` (el dato escrito, su geometría y sus problemas), `slope_geometry_set` y `slope_properties_set`. Los dos últimos reciben grupos parciales que se mezclan con el dato actual, se validan enteros y hacen un paso de deshacer con nombre («Slope geometry», «Slope properties»). Los usan la ventana y, en la 017, el MCP. | Una sola `slope_set`: el nombre del paso dependería de qué grupo cambió, y la ventana tiene dos diálogos. | RF-18, RF-22 |
| **Diálogos con las piezas de OGR-CoreBlock 016**: `EditorDialog` (Aplicar, Aceptar, Cancelar; en gris con el motivo; Intro y Escape) y `ValueBox` (la unidad del usuario, valida mientras se escribe, selecciona al entrar, punto decimal en todos los idiomas —decisión 19 de la spec—, Escape solo en el campo). Se abren con `open()`, modales a su ventana, como «Ajustes del proyecto». | Escribir cajas y diálogo propios: copiaría lo que ya hay en el núcleo (principio 1). No modales, como los deja la pieza: habría que recargar el diálogo cuando se deshace o cambian las unidades desde la ventana. RF-19 pide justo que no se pueda. | RF-13, RF-15, RF-16, RF-19, RF-20 |
| **Figura explicativa dibujada con `QPainter`**: un esquema oblicuo fijo del talud (cara, cara superior, base), con las cotas y los ángulos rotulados con `tr()` y los colores del tema. La cota del campo activo se dibuja más gruesa y con el color de acento. Refleja el voladizo y la grieta si están marcados. No es a escala. | Una imagen: tendría texto dentro (prohibido por la spec) y no podría resaltar. Una vista VTK: la 3D es de la 010 y un diálogo no necesita la escala real. | RF-13, RF-14 |
| **Resaltado al pasar o al entrar**: un filtro de eventos en cada campo (entrada del puntero y foco) avisa a la figura con la clave del campo. Al salir el puntero vuelve al campo con foco. | Solo el foco: la spec pide también pasar por el campo. | RF-14 |
| **Menú «Talud»** con «Geometría…» y «Propiedades…», en la tabla de acciones, con su consejo, el inventario de la API y el buscador. La barra de herramientas no cambia. | Añadir un botón a la barra: cambia la RF-30 de la 001, que fija sus botones. | RF-13, RF-15 |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}`. `core` no importa Qt, `ogr_ui`, `ogr_coreblock.ui` ni
`ogr_coreblock.units`; sí `ogr_coreblock.orientation` (numpy).

- `ogr_suprablock/core/slope/__init__.py`: el paquete.
- `ogr_suprablock/core/slope/model.py`: los grupos y el talud (dataclasses congeladas), los valores
  por defecto y las comprobaciones de rango por campo. RF-1, RF-2, RF-4, RF-9–RF-11, RF-16.
- `ogr_suprablock/core/slope/section.py`: la sección `slope` (leer, escribir, huella, conversión
  1 → 2) y su registro. RF-8, RF-21.
- `ogr_suprablock/core/slope/geometry.py`: la geometría y los problemas del talud. RF-3, RF-5–RF-8,
  RF-12, RF-17.
- `ogr_suprablock/core/messages.py`: los mensajes nuevos. RF-16, RF-17.
- `ogr_suprablock/core/project/sections.py` (importa la sección al final) y `fileformat.py` (formato
  2 y conversión). RF-21.
- `ogr_suprablock/api/ops/slope.py`: `slope_get`, `slope_geometry_set`, `slope_properties_set`, en
  `OPERATIONS`. RF-18, RF-22.
- `ogr_suprablock/gui/slope_dialogs.py`: los dos editores, la figura y su resaltado. RF-13–RF-17,
  RF-20.
- `ogr_suprablock/gui/actions.py`, `inventory.py` y `main_window.py`: el menú, las acciones, abrir
  los diálogos, aplicar por la API y `busy()` con ellos abiertos. RF-13, RF-15, RF-18, RF-19.
- `ogr_suprablock/i18n/es_slope.py`: el español del talud; `i18n/__init__.py` lo junta.
- `ogr_suprablock/mcp_server/`: nada (spec 017).
- `tests/`: `test_slope_model.py`, `test_slope_geometry.py`, `test_slope_api.py`,
  `test_slope_dialogs.py`, `data/format_v2.ogrsb`; se adaptan los tests de la 001 que fijaban el
  formato 1 y los menús sin «Talud».

## Modelo de datos

Fichero, versión 2 (en unidades internas; la sección `settings` como en la 001):

```
"model": {
  "settings": {...},
  "slope": {
    "origin": [0.0, 0.0, 0.0],
    "face": {"dip": 65.0, "dip_direction": 185.0, "height": 15.0, "overhanging": false,
             "use_default_length": false, "length": 25.0},
    "upper_face": {"dip": 0.0, "dip_direction": 185.0, "use_default_bench_width": false,
                   "bench_width": 7.5},
    "base": {"inclination": 36.0},
    "tension_crack": {"exists": false, "dip": 70.0, "dip_direction": 165.0, "distance": 0.0,
                      "use_minimum_area": false, "minimum_area": 0.01},
    "material": {"unit_weight": 26.0}
  }
}
```

- Rangos: buzamientos de las caras y de la grieta en [0, 90]; inclinación de la base en (0, 90);
  direcciones en [0, 360]; altura, longitud, berma, peso específico y área mínima > 0; distancia de
  grieta ≥ 0; origen, tres números finitos. Se comprueban aunque la casilla esté desmarcada: un
  dato guardado vale siempre.
- La forma del talud (RF-17) no se comprueba al leer un fichero, sino al aplicar: un fichero con
  caras paralelas abre, y el problema se ve en `slope_get` y en el diálogo. Así no se pierde un
  proyecto por un dato que el usuario puede corregir.
- Conversión 1 → 2: añade `model.slope` con los valores por defecto. Un fichero de la versión 1
  abre, lo dice y se guarda en la 2.
- Valores por defecto del usuario (RF-26 de la 001): el talud es dato del modelo, no ajuste; no se
  guarda como valor por defecto.

## Validación numérica

Contra cálculo a mano con fórmulas publicadas (regla 1), tolerancia 1e-6 relativa (1e-9 absoluta en
lo que vale cero):

| Caso | Fórmula y fuente | Valor |
|---|---|---|
| (a) Proyecto por defecto | Rumbo de un plano: dirección de buzamiento − 90° (Hoek y Bray 1981, cap. 3); pie: H / tan ψ_f | Cresta 95°/0°; mira a 185°; pie a 6,994 6 m hacia 185°, z = −15; berma a 7,5 m hacia 5°, z = 0; extremos a ±12,5 m hacia 95° |
| (b) Cara superior 15/185 | Buzamiento aparente tan ψ = tan δ cos(α − β) (Hoek y Bray 1981, cap. 3) | Berma a 7,5 m en horizontal, z = 7,5 tan 15° = 2,009 6 m; sobre la cara, 7,764 6 m |
| (c) Cara superior 10/215 | Línea de intersección de dos planos (Hoek y Bray 1981, apéndice 2, ecuaciones de la dirección y la inmersión, sin producto vectorial) | La cresta coincide en dirección e inmersión; la berma, perpendicular a la cresta en planta |
| (d) Voladizo 70/5 | Pie: H / tan 70° | Mira a 185°; pie a 5,459 6 m hacia 5°; ángulo de la cara en sección 110° |
| Talud vertical 90/185 | — | Pie bajo la cresta (desplazamiento 0) |

Lo que usa de OGR-CoreBlock (normales, intersección, buzamiento aparente) está validado allí
(C-002, contra Wyllie y Mah 2004 y Hoek y Bray 1981). El caso (c) lo comprueba con una fórmula
distinta de la que usa el núcleo.

## Estrategia de tests

- **Núcleo, sin Qt** (`test_slope_model.py`, `test_slope_geometry.py`):
  - valores por defecto de la tabla del proyecto por defecto (spec 001);
  - ida y vuelta de la sección;
  - cada rango rechazado con su ruta y su motivo (un caso por campo);
  - la huella del modelo no cambia con los datos inactivos y sí con los activos;
  - la conversión de un fichero del formato 1 al 2;
  - los casos de «Validación numérica»;
  - los problemas de RF-17: caras paralelas y cara superior más inclinada, con y sin voladizo;
    hacia dónde mira el talud con y sin voladizo (RF-17b).
- **API** (`test_slope_api.py`):
  - `slope_get` da el dato, la geometría y los problemas;
  - cada `set` hace un paso con su nombre y otro igual no hace ninguno;
  - un rango o un problema se rechaza sin tocar el modelo;
  - el formato 2 va y vuelve por la API;
  - deshacer devuelve el talud anterior.
- **Ventana, offscreen** (`test_slope_dialogs.py`):
  - las dos órdenes en el menú «Talud» y en el buscador;
  - el diálogo abre con los valores del proyecto en su unidad (métrico y un imperial);
  - Aplicar deja el diálogo abierto y hace un paso; Aceptar cierra; Cancelar y Escape no cambian nada;
  - un rango pone Aplicar y Aceptar en gris con el motivo;
  - las caras que no forman talud dicen por qué; marcar el voladizo cambia «mira hacia» y el ángulo
    en sección mostrados (RF-17b);
  - los campos de la longitud y la berma se deshabilitan con su motivo al marcar «automática»;
    los de la grieta, sin la casilla;
  - pasar por un campo o darle el foco resalta su cota en la figura;
  - mientras el diálogo está abierto la ventana está ocupada (`busy()`) y modal;
  - lo mismo que la API (inventario).
- **Idioma y tema**: el test de textos de la 001 recoge las claves nuevas (`tr()` del diálogo y de la
  figura, mensajes, pasos); un test abre el diálogo en español (con punto decimal, decisión 19) y en tema oscuro, y
  saca capturas a 1366×768 para la lista UX.
- **Rendimiento**: aplicar un cambio por la ventana y refrescarla, < 400 ms (test de tiempos).
- **Regla 7**: cada casilla mueve un número de la geometría o de los límites (voladizo: lado de la
  roca y pie; longitud y berma automáticas: límite nulo; grieta y área mínima: huella del modelo);
  el origen mueve el pie y la berma.

**UX (RF y guía):**
- B2: Aplicar recalcula y refresca la ventana.
- B6: Aplicar y Aceptar en gris con el motivo; los campos deshabilitados dicen por qué.
- B8: `ValueBox`.
- B9: un paso por cambio.
- B12: la unidad del proyecto en cada caja.
- 1366×768: el diálogo cabe (prueba de tamaño en los dos idiomas).

Textos nuevos en `i18n/es_slope.py`: menú y acciones, títulos, grupos, campos, rótulos de la figura,
motivos de deshabilitado, pasos del historial y mensajes del núcleo del talud (los mensajes van en
`es_messages.py`, con los demás del núcleo).

## Riesgos

- **Sentido de la cresta y del voladizo.** La referencia no los escribe. Se fijan aquí con la
  geometría y los prueban los casos (a) y (d). Si la 004 encuentra que la referencia mide distinto,
  se cambia esta spec antes que el código.
- **Cresta muy inclinada con longitud dada.** Un extremo de la cresta puede quedar por debajo de la
  base. No es un error del dato: lo resuelve la rotura que forma el bloque (004, 005), y la figura
  es un esquema.
- **`EditorDialog` no modal por diseño.** Se abre con `open()`, que lo hace modal a su ventana sin
  esperar. Si un test lo abre con `exec()`, el runner común lo bloquea (bien).
- **Texto de la figura en español**: los rótulos son más largos. La figura los coloca con
  `QFontMetrics` y se comprueba en la captura a 1366×768.

## Cambios durante la implementación (2026-12-08)

- **Importación diferida de los editores (T10).** `ogr_coreblock.ui.editors.fields` arrastra la
  estadística y las gráficas del núcleo (scipy.stats y matplotlib, ≈ 2,5 s): importado con la
  ventana, el arranque pasaba de los 3 s de la 001. La ventana lo importa al abrir el primer diálogo
  del talud. Ese primer diálogo tarda ≈ 2,2 s en abrirse; los siguientes, ≈ 30 ms. Se pide a
  OGR-CoreBlock que la caja y el diálogo comunes no carguen la estadística (petición en
  `../../Promps/`). Descartado: precargar en otro hilo (Qt y la importación de scipy fuera del hilo
  principal, sin ganancia segura).
- **Coma decimal.** La caja común solo admite punto (decisión 19 de la spec).
- **Figura.** La sección visible es la del extremo derecho (la vista oblicua deja ver el frente, la
  cara superior y el lado derecho). Ahí se dibujan el ángulo de la cara y la inclinación general de
  la base.
