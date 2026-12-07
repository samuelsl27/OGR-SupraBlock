# OGR SupraBlock

Desktop program of the [OpenGeoRock](https://opengeorock.org) suite for
rock slope stability against **planar**, **wedge** and **toppling** failure, computed together on one slope and joint-set model, with water, loads, seismic, rock support, sensitivity, probabilistic, persistence and bench-design analyses.

It builds on **OGR CoreBlock** (the shared rock-block core) and **OGR GUI**
(the suite's common interface).

> **Status:** in development. Spec 001 (window, project file and skeleton) is
> implemented; the failures arrive with specs 004–006. The work is defined in
> `spec/` and done one approved specification at a time (spec-driven
> development).

## Running it

```bash
python -m ogr_suprablock [project.ogrsb …]
```

Until OGR CoreBlock publishes v0.1.0, run it against the core's tree: see the
commands in [`AGENTS.md`](AGENTS.md).

## For contributors

Read [`AGENTS.md`](AGENTS.md) (in Spanish) before changing anything, and the
constitution in [`spec/constitution/`](spec/constitution/).

## License

AGPL-3.0-or-later. © 2026 Samuel Sáez López (UPCT).
