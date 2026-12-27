# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""What a language model needs to know to use OGR SupraBlock (spec 017, RF-7; non-functional requirement
«Documentation»).

English on purpose: the reader is a model (as the guides of OGR Slip2D, OGR Data and OGR InfraBlock).
``INSTRUCTIONS`` travels with every connection; ``GUIDE`` is the whole text, served as the resource
``ogr-suprablock://guide``. Every rule that changes a number is in the short one. ``DESCRIPTION`` is what OGR-CoreBlock's
MCP server takes of this program (spec 019); this module does not import the SDK of MCP, so that the command can say
how to install it.
"""

from __future__ import annotations

from ogr_coreblock.automation.mcp.description import ServerDescription

SOURCE_URL = "https://github.com/samuelsl27/OGR-SupraBlock"

INSTRUCTIONS = """\
OGR SupraBlock: rock slope stability against planar, wedge and toppling failure, computed together on
one slope and one set of joints, with water, loads, seismic force, support, sensitivity, probabilistic,
persistence and bench design analyses, a report and a batch calculation.
Units in and out: kN, kPa, m, kN/m3, degrees (whatever units the project shows); units_convert gives
them in the units of a project. A factor of safety of an unconditionally stable block is "inf"; a value
that does not exist is null.
Workflow: project_new (a default slope and four joints) or project_open -> slope_geometry_set /
slope_properties_set -> joint_orientations_set / joint_properties_set -> (water, loads, support) ->
results_table(analysis='wedge'|'planar'|'toppling') -> project_save.
Pass the project_id you get back; it may be left out while only one project is open.
Rules that change the number:
- Every pair of joints is tried as a wedge, every joint as a planar block and as a toppling joint;
  the joints are numbered from 1 across the joint sets (joints_get, «combinations»).
- settings_set analyses={'wedge':..,'planar':..,'toppling':..} chooses the failures computed.
- The groundwater acts only with its method (slope_properties_set water.groundwater.method: dry,
  elevation, water_surface, custom_pressure, percent_filled); water_surface needs the phreatic surface
  (phreatic_surface_set); percent_filled takes groundwater.percent (0-100) and groundwater.peak
  (mid_height, toe, crack_base), follows each wedge and planar block and leaves the toppling dry.
  A joint property's water acts only with its «apply».
- The seismic load is a fraction of g (seismic_load_set horizontal=0.1: horizontal, towards the slope).
- A bolt pattern with optimize=true is computed with the spacing the search finds, not with the one written in
  it: report support_get «applied_spacings», and read its «optimization» (found or not).
- The required support pressure brings the block to the design factor of safety (settings_set design_fs).
- Every edit is computed at once by this server (compute=false to leave it; compute to compute).
- compute, sensitivity_run, critical_crack and batch_run may answer a job: poll job_get, stop with
  job_cancel (it stops only what you started, never a calculation of the user).
Every edit is one undo step (undo, redo, history). If the OGR SupraBlock window is open, the calls act
on ITS projects: the user sees each change and can undo it; server_info says where calls go.
Files are read from any folder and written only inside the working folder (server_info «workdir»).
Full guide: resource ogr-suprablock://guide.
"""

GUIDE = """\
# OGR SupraBlock — guide for agents

## Where the calls go
* `server_info` says it: to the window of the program when it is open (its projects, its history: the user sees
  every change and undoes it with Ctrl+Z), else to the server's own projects.
* While the user computes in the window, your calls wait until the calculation ends.
* Files: relative paths are taken from the working folder (`--workdir`, by default the folder the server started
  in). A file is read from any folder; it is written only inside the working folder, and a path to write outside it
  is refused (`mcp.outside_workdir`), saving a project opened from outside it included.

## Units
Every value you send or receive is in internal units: lengths m, forces kN, stresses and pressures kPa, unit weights
kN/m3, angles degrees, areas m2, volumes m3. The unit system of a project (settings_set units) changes only what the
window shows and what the tables of results and the files of the user are written in. `units_convert(values,
quantity, units|project_id, to='units'|'internal')` converts when you need it.

## The model
* Slope (`slope_geometry_set`): the slope face (dip, dip_direction, height, length), the upper face (dip,
  dip_direction, bench width), the overall base inclination (toppling), the tension crack (its orientation may vary
  with a Fisher distribution in a probabilistic analysis: `crack_statistics`). `slope_properties_set`:
  the unit weight of the rock, the strength of the intact rock (block flexure toppling) and the water (ponded,
  groundwater method and its elevation or percent filled, the water of the crack). `water.ponded.enters_joints` lets the
  ponded water into the joints of the wedge and the planar failure (pervious faces); off, it only pushes on the faces.
* Joints (`joint_orientations_set`, `joint_properties_set`, `joint_orientation_set` for one joint, `joints_import` from
  a CSV table, a stereonet project or its results file): joint sets, each with its orientations (dip, dip_direction, property), its
  planar and toppling settings (lateral limits, spacing, base property); the joint properties (strength model and parameters, waviness, water);
  the basal joint set. In a probabilistic analysis the spacing of a set takes a distribution
  (`toppling.spacing_distribution`), sampled once per sample for all its joints. A joint property draws its parameters
  (`statistics.distributions`) or, with `statistics.random` = "strength", its shear strength: one factor of mean 1 per
  sample (column `property.<key>.strength`) with `statistics.strength` = `{"distribution": "lognormal"|"gamma",
  "cv": 0.25}`; it multiplies the strength of the model with its mean parameters, not the waviness nor the tensile
  strength.
* Water (`phreatic_surface_set`, `water_pressure`), loads (`pressure_loads_set`, `seismic_load_set`, `point_loads_set`,
  `force_application_set`), support (`bolt_properties_set`, `bolt_patterns_set` with its optimization,
  `spot_bolts_set`, `shotcrete_set`). With `optimize` on, a pattern is computed with the spacing the search finds: its
  `horizontal_spacing` and `vertical_spacing` in `support_get` stay as they were written and are not used. The spacing
  applied is in `applied_spacings` of `support_get` (null until there is a result of the model), one per pattern, and in
  the summary of `batch_run`; `optimization` says whether it meets the design factor of safety (`found`) and, if none
  does, the block that prevents it (`governing`). A bolt property in use takes distributions of the parameters of its type
  (`statistics.distributions`: `tensile_capacity`, `plate_capacity`, `anchor_capacity`, `bond_strength`,
  `bonded_length`, `shear_capacity`), which reach all its bolts; they are also variables of `sensitivity_run`
  (`bolt.<key>.<parameter>`). The bonded length of a grouted dowel is in m, or with `bonded_percent` (over 0, up to
  100) that percentage of the length of each bolt; it is then no variable. The pressures and the seismic coefficients take `distributions` in their operation
  (`slope_face.pressure`, `upper_face.pressure`; `seismic.horizontal`, `seismic.vertical`, `seismic.coefficient`), and
  the magnitude of a point load its `distribution`. The pressures, the point loads, the shotcrete and the length and
  spacings of each bolt pattern are variables of `sensitivity_run` too (`sensitivity_variables` gives the keys). A set
  or a property given without its distributions keeps the ones it had.
* Analyses: `settings_set` (failures, design factor of safety and standard, wedge shape, planar orientation
  definition, toppling block generation and model, probabilistic analysis and its samples), `mode_filter_set`
  (with `minimum`: a minimum volume in m3 and weight in kN, `{"weight": {"active": true, "value": 1}}`; the wedges and
  planar blocks under it are left out and count as valid blocks that do not fail), `scale_set`, `bench_set`
  (persistence and bench design), `sensitivity_run`, `critical_crack` (the distance of the tension crack that gives
  the lowest factor of safety of a planar block, with its dip as it is; `set_distance` puts it in the model).

## Results
* `results_table(analysis)`: the rows (one per block) with their columns and units, the critical block and the least
  factor of safety (`min_fs`); `columns='all'` for every column. `result_details` (one block), `toppling_blocks`
  (the blocks of a toppling joint, with the forces of the water and of the bolts on each), `block_bolts` (the bolts that
  act on a wedge or a planar block, with their sums), `block_view` (the geometry of a block), `probabilistic_summary`, `bench_table`,
  `chart_*` (the data of the charts), `sensitivity_table`.
* Exports: `results_export`, `toppling_blocks_export`, `block_bolts_export`, `chart_export`, `sensitivity_export` (CSV, or
  Excel with the chart drawn beside its table), `report_save` (HTML; its sections, colour and font with
  `report_options_set`, a picture of a file with `report_image_add`), `geometry_export` (DXF or OBJ).

## Long calculations
compute, sensitivity_run, critical_crack and batch_run answer their result when they end within 2 s; otherwise
`{job_id, state: 'running'}`. `job_get(job_id)` gives the state (running, done, failed, cancelled), the progress and,
at the end, the result or the error; `job_cancel` stops it (the results stay as they were). It stops only what the
agent started: a calculation the user started in the window goes on.

## Batch
`batch_run(paths, output_folder, kind='xlsx'|'csv')`: every .ogrsb of the paths (files or folders) computed apart; a
file of results per project in the folder of output (a sheet or section per active failure, a row per block, every
column with its unit, «N/A» where a value does not exist) and a summary with a row per project, with the spacing of its
bolt patterns applied in the calculation. No project changes.
For a parametric study (a table of dips, say), edit a project with the operations above and read results_table after
each change, or save each case and batch them.

## Errors
An error says its code, its message, the field it refers to (`joints.families[0].orientations[0].dip`) and the value
refused, when there are. A value refused leaves the project as it was.
"""


#: RF-4 of spec 017: the line every description of a tool ends with
UNITS_LINE = "Values in internal units: kN, kPa, m, kN/m3, degrees."


def _workspace():
    """The server's own projects, computed after each change (spec 017, decision 14)."""

    from ogr_suprablock.api.workspace import Workspace

    return Workspace(auto_compute=True)


#: spec 019: what OGR SupraBlock says of its MCP server to OGR-CoreBlock's
DESCRIPTION = ServerDescription(
    text="Rock slope stability against planar, wedge and toppling failure: water, loads, seismic force, support, "
         "sensitivity, probabilistic, persistence and bench design analyses, report and batch calculation.",
    instructions=INSTRUCTIONS, guide=GUIDE, source_url=SOURCE_URL, units_line=UNITS_LINE,
    units="kN, kPa, m, kN/m3, degrees", workspace=_workspace,
)
