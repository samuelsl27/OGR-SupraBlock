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

El contrato de trabajo está en [`AGENTS.md`](AGENTS.md) y la constitución en
[`spec/constitution/`](spec/constitution/).

Licencia AGPL-3.0-or-later. © 2026 Samuel Sáez López (UPCT).
