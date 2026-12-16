# Roadmap

> Borrador (2026-12-06). Las specs están en «borrador»: cada una necesita la
> aprobación de la propietaria antes de su plan.

> El orden por fases de los tres repositorios, y qué necesita cada spec de los
> otros, está en el roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
> repositorio; no se versiona). Este es el mismo orden visto desde aquí.

Las fases y las versiones de OGR-CoreBlock: fase 2 → `v0.1.0`; fase 3 →
`v0.2.0`; fase 6 → `v0.3.0`. La columna «OGR-CoreBlock» da solo lo que la spec
necesita para construirse (dependencia dura).

| Spec | Qué | OGR-CoreBlock | Fase | Estado |
|---|---|---|---|---|
| 018 | Vuelco con flexión (sale de la 006, decisión de la propietaria del 2026-12-09) | C-005 | 4 | **abierta** (2026-12-13): implementada y validada con la parte disponible de Aydan et al. (1989) (formato 16); queda abierta, por decisión de la propietaria, hasta tener el artículo completo. Cambiada por R01-01 (2026-12-15): el pie de tipo 1, el momento calibrado y la búsqueda con paso; reproduce los casos de verificación de la referencia |

## Hecho

| Spec | Qué | OGR-CoreBlock | Fase | Estado |
|---|---|---|---|---|
| 001 | Ventana, proyecto `.ogrsb` y esqueleto | C-001, C-012; `ogr_coreblock.testing` | 1 | **Hecho** (2026-12-08), con OGR-CoreBlock `v0.1.1` fijada; en [`spec/completed/001-ventana-proyecto-y-esqueleto/`](../completed/001-ventana-proyecto-y-esqueleto/) |
| 002 | Geometría del talud | C-002, C-012 | 2 | **Hecho** (2026-12-08), con OGR-CoreBlock `v0.1.1` fijada; en [`spec/completed/002-geometria-del-talud/`](../completed/002-geometria-del-talud/) |
| 003 | Familias de juntas | C-002, C-005, C-016a | 3 | **Hecho** (2026-12-08), con OGR-CoreBlock `v0.1.1` fijada; en [`spec/completed/003-familias-de-juntas/`](../completed/003-familias-de-juntas/) |
| 004 | Rotura en cuña | C-004, C-005, C-006 | 3 | **Hecho** (2026-12-08), con OGR-CoreBlock `v0.1.1` fijada; en [`spec/completed/004-rotura-en-cuna/`](../completed/004-rotura-en-cuna/) |
| 005 | Rotura plana | C-004, C-005, C-006 | 3 | **Hecho** (2026-12-08), con OGR-CoreBlock `v0.1.2` fijada; en [`spec/completed/005-rotura-plana/`](../completed/005-rotura-plana/) |
| 006 | Rotura por vuelco (de bloques, Goodman y Bray) | C-005 | 4 | **Hecho** (2026-12-10), con OGR-CoreBlock `v0.1.2` fijada; en [`spec/completed/006-rotura-por-vuelco/`](../completed/006-rotura-por-vuelco/) |
| 007 | Agua | C-005, C-006, C-007 | 4 | **Hecho** (2026-12-11), con OGR-CoreBlock `v0.1.2` fijada; en [`spec/completed/007-agua/`](../completed/007-agua/); las vistas y los contornos pasan a la 010. Cambiada por R01-30 (2026-12-16): el método «Por llenado» para la cuña y la plana (formato 18) |
| 008 | Cargas | C-006 | 4 | **Hecho** (2026-12-11), con OGR-CoreBlock `v0.1.2` fijada; en [`spec/completed/008-cargas/`](../completed/008-cargas/); el vuelco talud arriba y el escalón nulo, aquí (cambia el RF-5 de la 006); las flechas pasan a la 010 |
| 009 | Sostenimiento del talud | C-006, C-008, C-016b | 4 | **Hecho** (2026-12-11), con OGR-CoreBlock `v0.1.2` fijada; en [`spec/completed/009-sostenimiento-del-talud/`](../completed/009-sostenimiento-del-talud/); el dibujo de mallas, gunita y diagramas pasa a la 010; el tutorial 9 queda fuera por una anomalía de las specs 003, 005 y 006 con muchas familias (su decisión 11) |
| 010 | Vistas y resultados | C-003, C-012, C-014, C-015 | 3 | **Hecho** (2026-12-11), con OGR-CoreBlock `v0.1.2` fijada; en [`spec/completed/010-vistas-y-resultados/`](../completed/010-vistas-y-resultados/); formato 10 (`views`); la probabilidad en el título, «Ver el de FS medio», el filtro en gráficas e informe y las columnas de flexión se conectan con las specs 012, 014, 016 y 018. Cambiada por R01-09 (2026-12-16): la cámara de frente a la cara del talud (OGR-CoreBlock `v0.1.11`), el talud entero encuadrado tras cada cálculo y al cambiar de tamaño, y «Encuadrar el talud» y «Encuadrar el bloque» (RF-32 a RF-34); desde OGR-CoreBlock `v0.1.12` el encuadre lo hace su vista (`frame="all"`, «Encuadrar todo» y el encuadre al cambiar de tamaño) |
| 011 | Análisis de sensibilidad | — | 5 | **Hecho** (2026-12-11), con OGR-CoreBlock `v0.1.2` fijada; en [`spec/completed/011-analisis-de-sensibilidad/`](../completed/011-analisis-de-sensibilidad/); formato 11 (`sensitivity`); el gris en probabilístico, el panel de opciones de la gráfica y la resistencia de la roca intacta se conectan con las specs 012, 014 y 018 |
| 012 | Análisis probabilístico | C-010, C-016c | 6 | **Hecho** (2026-12-11), con OGR-CoreBlock `v0.1.2` fijada; en [`spec/completed/012-analisis-probabilistico/`](../completed/012-analisis-probabilistico/); formato 12 (estadística de los ajustes y distribuciones de cada dato); procesos en paralelo; la persistencia, el banco, las gráficas y el filtro de modos se conectan con las specs 013, 014 y 015 |
| 013 | Persistencia y diseño de banco | — | 6 | **Hecho** (2026-12-12), con OGR-CoreBlock `v0.1.2` fijada; en [`spec/completed/013-persistencia-y-diseno-de-banco/`](../completed/013-persistencia-y-diseno-de-banco/); formato 13 (`bench`); las gráficas del banco y el escalado de la persistencia se conectan con las specs 014 y 015. Cambiada por R01-11 (2026-12-16): con la longitud del talud dada, la persistencia de la plana es la mayor dimensión de su plano y el espaciado pequeño reduce su sección en la razón, sin cambiar el largo; el diálogo y el informe lo dicen (RF-22 y RF-23) |
| 014 | Gráficas | C-010 | 6 | **Hecho** (2026-12-12), con OGR-CoreBlock `v0.1.2` fijada; en [`spec/completed/014-graficas/`](../completed/014-graficas/); el formato no cambia (las gráficas viven en la ventana); el histograma de valores casi iguales se avisa a OGR-CoreBlock, que lo arregla en la `v0.1.5` (fijada el 2026-12-12, sin la salvaguarda local); las columnas de las specs 015 y 018 entran solas en las variables |
| 015 | Filtro de modos y escala | C-006, C-013 | 4 | **Hecho** (2026-12-12), con OGR-CoreBlock `v0.1.5` fijada; en [`spec/completed/015-filtro-de-modos-y-escala/`](../completed/015-filtro-de-modos-y-escala/); formato 14 (`mode_filter`, `scale`); el filtro y los límites usados quedan en el resultado para el informe de la 016 |
| 016 | Informe y exportación | — | 5 | **Hecho** (2026-12-13), con OGR-CoreBlock `v0.1.5` fijada; en [`spec/completed/016-informe-y-exportacion/`](../completed/016-informe-y-exportacion/); formato 15 (`summary`, `report`); PDF, HTML e impresión; geometría 3D a DXF y OBJ; ezdxf como extra de test; la exposición por MCP se conecta con la spec 017. Cambiada por R01-10 (2026-12-16): las variables aleatorias y sus correlaciones en el informe, las tablas anchas partidas por columnas, sin códigos internos ni títulos solos al pie, y la ventana que dice que prepara el informe (RF-19 a RF-23) |
| 017 | API, MCP y lotes | — | 7 | **Hecho** (2026-12-13), con OGR-CoreBlock `v0.1.5` fijada; en [`spec/completed/017-api-mcp-y-lotes/`](../completed/017-api-mcp-y-lotes/); sin cambio de formato (sigue en 16); `ogr-suprablock-mcp` y `ogr-suprablock-batch`; la infraestructura común con OGR InfraBlock (canal, trabajos, herramientas MCP) se pide a OGR-CoreBlock |
| 019 | Adopción de la automatización común de OGR-CoreBlock (cambio de la 017) | C-017 | 7 | **Hecho** (2026-12-14), con OGR-CoreBlock `v0.1.7` fijada; en [`spec/completed/019-automatizacion-comun/`](../completed/019-automatizacion-comun/); sin cambio de formato (sigue en 16); el canal, los trabajos y el servidor MCP son los del núcleo; se lee de cualquier carpeta y se escribe solo en la de trabajo; el cancelar del agente no para el cálculo del usuario |
