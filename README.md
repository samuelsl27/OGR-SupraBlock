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

## Without the window: Python, MCP and batch (spec 017)

Everything the window does is an operation of the API, in internal units (kN, kPa, m, kN/m³, degrees):

```python
from ogr_suprablock.api.client import Api

api = Api()
p = api.project_new()["project_id"]
api.slope_geometry_set(p, face={"dip": 60.0, "height": 20.0})
api.seismic_load_set(p, horizontal=0.1)
print(api.results_table(p, analysis="wedge")["min_fs"])
print(api.help("joint_orientation_set"))
```

An AI agent reaches the same operations through the MCP server (`pip install "ogr-suprablock[mcp]"`):

```bash
ogr-suprablock-mcp --workdir path/to/projects      # stdio; reads anywhere, writes only inside --workdir
```

With the program open, the agent's calls act on its windows, and Ctrl+Z undoes them; while you compute, they wait,
and the agent's cancel never stops your calculation. A batch of saved projects
(also *File > Batch Compute…*) writes their results to Excel or CSV without changing them:

```bash
ogr-suprablock-batch slope1.ogrsb projects/ --output results --format xlsx
```

## For contributors

Read [`AGENTS.md`](AGENTS.md) (in Spanish) before changing anything, and the
constitution in [`spec/constitution/`](spec/constitution/).

## License

AGPL-3.0-or-later. © 2026 Samuel Sáez López (UPCT).
