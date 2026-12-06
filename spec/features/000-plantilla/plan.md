# Plan NNN — <Nombre de la funcionalidad>

Sin código. Cada apartado dice qué RF cubre.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| … | … | RF-1 |

## Capas y archivos

Respetando `core → api → {gui, mcp_server}` (el núcleo no importa Qt):

- `ogr_suprablock/core/…` — …
- `ogr_suprablock/api/ops/…` — operación nueva o cambiada (si aplica)
- `ogr_suprablock/gui/…` — …
- `ogr_suprablock/i18n/es_….py` — textos nuevos

## Modelo de datos

Cambios en el formato de proyecto, en el intercambio con otros programas o
en las tablas de `ogr_suprablock/data/`, con ejemplo y compatibilidad con ficheros antiguos.

## Validación numérica

Contra qué referencia externa se comprueba cada fórmula (publicación,
solución cerrada, caso de verificación, el programa de referencia) y con qué tolerancia.

## Estrategia de tests

- Núcleo/API (sin Qt): …
- Ventana (offscreen): …
- Idioma y tema: …

## Riesgos

- …
