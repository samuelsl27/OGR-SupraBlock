# OGR SupraBlock

Programa de escritorio de la suite [OpenGeoRock](https://opengeorock.org) para
el análisis de estabilidad de **taludes rocosos** frente a rotura **plana**, en **cuña** y por **vuelco**, calculadas a la vez sobre un único modelo de talud y familias de juntas, con agua, cargas, sismo, sostenimiento, análisis de sensibilidad, probabilístico, persistencia y diseño de banco.

Se apoya en **OGR CoreBlock** (núcleo compartido de bloques de roca) y en
**OGR GUI** (interfaz común de la suite).

> **Estado:** en desarrollo. La spec 001 (ventana, fichero de proyecto y
> esqueleto) está implementada; las roturas llegan con las specs 004–006. El
> trabajo está definido en `spec/` y se hace spec a spec, con cada una aprobada.

Para abrirlo: `python -m ogr_suprablock [proyecto.ogrsb …]`. Hasta que OGR
CoreBlock publique la v0.1.0, contra el árbol del núcleo: los comandos están en
[`AGENTS.md`](AGENTS.md).

Sin ventana (spec 017): todo lo que hace la ventana es una operación de la API, en unidades internas (kN, kPa, m,
kN/m³, grados), desde Python (`from ogr_suprablock.api.client import Api`), desde un agente de IA por el servidor
MCP (`ogr-suprablock-mcp --workdir carpeta`, con el extra `[mcp]`: lee de cualquier carpeta y solo escribe dentro
de esa; con el programa abierto, sus llamadas actúan sobre sus ventanas, se deshacen con Ctrl+Z y esperan a que
acabe el cálculo del usuario, que el agente no puede cancelar) y en lote sobre proyectos guardados, que no se cambian
(`ogr-suprablock-batch proyecto.ogrsb carpeta/ --output resultados --format xlsx`, o *Archivo > Cálculo por
lotes…*).

El contrato de trabajo está en [`AGENTS.md`](AGENTS.md) y la constitución en
[`spec/constitution/`](spec/constitution/).

Licencia AGPL-3.0-or-later. © 2026 Samuel Sáez López (UPCT).
