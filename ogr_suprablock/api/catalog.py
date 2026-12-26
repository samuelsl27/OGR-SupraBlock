# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""What each operation of the API is and an example of each (spec 017, RF-2, RF-4, RF-5, RF-7; decisions 5, 12, 13,
16; the catalogue of OGR InfraBlock's spec 015, adapted).

``KINDS`` says what an operation does to a project: ``read`` changes nothing; ``edit`` changes it in one step of the
history (RF-5); ``history`` moves within the history; ``compute`` keeps results and adds no step; ``file`` writes a
file and changes nothing; ``project`` creates, opens, saves or closes a project. The MCP server takes from it the
hints of its tools (read only, destructive).

``EXAMPLES`` is a walk through every operation, in order, on the default project: each step is an operation and the
arguments of a real call (without ``project_id`` when it acts on that project). Strings may hold ``{folder}`` (a
folder of the walk) and ``{other}`` (the project the first ``project_new`` of the walk creates); the value
``"{previous}"`` is the whole result of the step before (a chart, for its table). The test of the catalogue runs it,
so every example works; the MCP server writes the first example of each operation in its description. ``FILES`` are
the files the walk reads that no step writes.

``PARAMETERS`` describes the parameters many operations share; the docstring of an operation names the others.
``READ_PATHS`` and ``WRITE_PATHS`` are, by operation, the parameters that are paths of files or folders it reads or
writes: the MCP server takes relative ones from its working folder, reads from any folder and writes only inside it
(spec 019, RF-4; OGR-CoreBlock C-017, E5). ``HIDDEN`` are the parameters a call from outside cannot give (functions,
pictures). ``OPEN_ENDED`` names the one parameter of the operations that take open-ended fields.

``CATALOG`` is all of it as OGR-CoreBlock's automation takes it (spec 019, RF-2).
"""

from __future__ import annotations

import base64

from ogr_coreblock.automation.program import Catalog

KINDS: dict[str, str] = {
    "project_new": "project", "project_open": "project", "project_save": "project", "project_close": "project",
    "project_list": "read", "project_validate": "read", "project_summary": "read",
    "settings_get": "read", "settings_set": "edit",
    "slope_get": "read", "slope_geometry_set": "edit", "slope_properties_set": "edit",
    "water_get": "read", "phreatic_surface_set": "edit", "phreatic_surface_delete": "edit", "water_pressure": "read",
    "joints_get": "read", "joint_orientations_set": "edit", "joint_properties_set": "edit",
    "joint_orientation_set": "edit", "joints_import": "edit",
    "loads_get": "read", "pressure_loads_set": "edit", "seismic_load_set": "edit", "point_loads_set": "edit",
    "force_application_set": "edit",
    "support_get": "read", "bolt_properties_set": "edit", "bolt_patterns_set": "edit", "spot_bolts_set": "edit",
    "shotcrete_set": "edit",
    "compute": "compute",
    "results_table": "read", "results_export": "file", "result_details": "read", "toppling_blocks": "read",
    "toppling_blocks_export": "file", "block_view": "read", "views_get": "read", "filter_counts": "read",
    "table_columns_set": "edit", "result_filters_set": "edit", "result_filter_apply": "edit",
    "quick_filter_apply": "edit", "result_filter_export": "file", "result_filter_import": "edit",
    "display_options_set": "edit",
    "sensitivity_variables": "read", "sensitivity_run": "edit", "sensitivity_table": "read",
    "sensitivity_export": "file", "critical_crack": "edit",
    "random_variables": "read", "probabilistic_summary": "read", "probabilistic_sample": "read",
    "bench_get": "read", "bench_set": "edit", "bench_table": "read",
    "chart_variables": "read", "chart_histogram": "read", "chart_scatter": "read", "chart_cumulative": "read",
    "chart_bench": "read", "chart_table": "read", "chart_export": "file",
    "mode_filter_get": "read", "mode_filter_set": "edit", "scale_get": "read", "scale_set": "edit",
    "summary_get": "read", "summary_set": "edit",
    "report_options_get": "read", "report_options_set": "edit", "report_html": "read", "report_save": "file",
    "report_image_add": "edit", "report_image_delete": "edit",  # review R02-25
    "geometry_export": "file",
    "history": "read", "history_go_to": "history", "undo": "history", "redo": "history",
    "units_convert": "read", "batch_run": "file",
    "block_bolts": "read", "block_bolts_export": "file",  # R02-12
    "example_list": "read", "example_open": "project",  # R02-22
}

#: operations that take something away (the hint «destructive» of the MCP tools); Undo brings an edit back
DESTRUCTIVE = ("project_close", "phreatic_surface_delete", "report_image_delete")

#: decision 16: what may take long (a job of the MCP server)
LONG = ("compute", "sensitivity_run", "batch_run", "critical_crack")  # R01-35: ~90 calculations of a block

#: files the walk reads that no step writes
FILES: dict[str, str | bytes] = {
    "joints.csv": "Dip;Dip direction;Set\n45;125;A\n46;126;A\n30;185;B\n31;184;B\n",
    # review R02-25: a picture for the report, a PNG of one grey pixel
    "site.png": base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAAAAAA6fptVAAAACklEQVR4nGNoAAAAggCBd81ytgAAAABJRU5ErkJggg=="),
}

_FILTER = {"name": "FS < 1", "root": {"mode": "and", "items": [{"field": "fs", "operator": "<", "value": 1.0}]}}

_PROPERTY = {"key": "p1", "name": "Joint property 1", "colour": "#e69f00", "model": "mohr_coulomb",
             "parameters": {"mohr_coulomb": [5.0, 35.0, 0.0], "barton_bandis": [10.0, 30000.0, 30.0],
                            "power_curve": [0.7, 1.0, 3.0, 0.0]},
             "waviness": 0.0, "water": {"apply": True, "pressure": 0.0},
             "statistics": {"distributions": {}, "correlate": False, "correlation": -0.5, "random": "parameters",
                            "strength": {"distribution": "lognormal", "cv": 0.25}}}
_FAMILY = {"key": "f1", "name": "Joint set 1", "colour": "#e69f00", "included": True,
           "planar": {"lateral_limits": 20.0},
           "toppling": {"spacing": 2.4, "lateral_limits": 30.0, "base_property": "p1", "spacing_distribution": None},
           "statistics": {"method": "dip_dip_direction", "fisher_option": "std"},
           "orientations": [{"dip": d, "dip_direction": a, "property": "p1", "statistics": None}
                            for d, a in ((45.0, 125.0), (70.0, 225.0), (30.0, 185.0), (60.0, 5.0))]}
_BOLT = {"key": "b1", "name": "Bolt property 1", "colour": "#0072b2", "kind": "simple_bolt_force",
         "parameters": {"simple_bolt_force": [100.0, 0.0, 0.0, 0.0, None, 0.0],
                        "mechanically_anchored": [100.0, 100.0, 100.0, 0.0, None, 10.0],
                        "grouted_dowel": [240.0, 100.0, 0.0, 340.0, None, 20.0],
                        "cable_bolt": [200.0, 100.0, 0.0, 340.0, None, 20.0],
                        "split_set": [100.0, 50.0, 0.0, 30.0, None, 10.0],
                        "swellex": [100.0, 50.0, 0.0, 120.0, None, 10.0],
                        "user_defined": [0.0, 0.0, 0.0, 0.0, None, 0.0]},
         "table": [], "active": True, "use_efficiency": True, "efficiency": "cosine", "use_shear": False,
         # review R01-31: the force of the simple bolt, random in a probabilistic analysis
         "statistics": {"distributions": {"tensile_capacity": {"kind": "normal", "std": 20.0, "relative_minimum": 60.0,
                                                               "relative_maximum": 60.0}}}}

EXAMPLES: tuple[tuple[str, dict], ...] = (
    # spec 001: projects, settings, history, calculation
    ("project_new", {}),
    ("project_list", {}),
    ("project_summary", {}),
    ("settings_get", {}),
    ("settings_set", {"design_fs": 1.3}),
    ("history", {}),
    ("undo", {}),
    ("redo", {}),
    ("history_go_to", {"index": 1}),
    ("compute", {"everything": True}),
    ("units_convert", {"values": [15.0, 25.0], "quantity": "length", "units": "imperial_psf"}),
    # spec 002: the slope
    ("slope_get", {}),
    ("slope_geometry_set", {"face": {"dip": 60.0, "height": 15.0}}),
    ("slope_properties_set", {"material": {"unit_weight": 25.0}}),
    # spec 003: the joints
    ("joints_get", {}),
    ("joint_orientation_set", {"number": 1, "dip": 46.0}),
    ("joint_properties_set", {"properties": [_PROPERTY]}),
    ("joint_orientations_set", {"families": [_FAMILY]}),
    ("joints_import", {"project_id": "{other}", "path": "{folder}/joints.csv"}),
    # spec 007: the water
    ("water_get", {}),
    ("phreatic_surface_set", {"points": [[-20.0, -14.0], [0.0, -10.0], [30.0, -5.0]]}),
    ("water_pressure", {"points": [[0.0, 0.0, -12.0]]}),
    ("phreatic_surface_delete", {}),
    # spec 008: the loads
    ("loads_get", {}),
    ("pressure_loads_set", {"slope_face": {"apply": True, "pressure": 10.0}}),
    ("seismic_load_set", {"horizontal": 0.1}),
    ("point_loads_set", {"loads": [{"magnitude": 50.0}]}),
    ("force_application_set", {"sliding": 0.7}),
    # spec 009: the support
    ("support_get", {}),
    ("bolt_properties_set", {"properties": [_BOLT]}),
    ("bolt_patterns_set", {"patterns": [{"property": "b1", "length": 12.0}]}),
    ("spot_bolts_set", {"bolts": [{"property": "b1", "length": 8.0}]}),
    ("shotcrete_set", {"apply": True, "thickness": 0.1}),
    # review R01-05: the pattern of 0.5 m holds the wedge (its bolts would push it upslope): with 3 m the charts below
    # have factors of safety to show (a later step: the example of the tool stays the first one)
    ("bolt_patterns_set", {"patterns": [{"property": "b1", "length": 12.0, "horizontal_spacing": 3.0,
                                         "vertical_spacing": 3.0}]}),
    # spec 012: the probabilistic analysis
    ("settings_set", {"probabilistic": True, "samples": 30, "sampling": "monte_carlo", "seed": 7}),
    ("random_variables", {}),
    ("probabilistic_summary", {}),
    ("probabilistic_sample", {"sample": 1}),
    # spec 014: the charts
    ("chart_variables", {"analysis": "wedge"}),
    ("chart_histogram", {"analysis": "wedge", "bins": 6}),
    ("chart_scatter", {"analysis": "wedge", "x": "volume"}),
    ("chart_table", {"chart": "{previous}"}),
    ("chart_cumulative", {"analysis": "wedge", "bins": 6}),
    ("chart_export", {"chart": "{previous}", "path": "{folder}/chart.csv"}),
    # spec 013: the persistence and the bench design
    ("bench_get", {}),
    ("bench_set", {"design": {"active": True, "minimum": 60.0, "maximum": 70.0, "interval": 5.0}}),
    ("bench_table", {"analysis": "wedge"}),
    ("chart_bench", {"analysis": "wedge"}),
    ("settings_set", {"probabilistic": False}),
    # spec 010: the views and the results
    ("results_table", {"analysis": "wedge"}),
    ("results_export", {"analysis": "wedge", "path": "{folder}/wedges.csv"}),
    ("result_details", {"analysis": "planar"}),
    ("toppling_blocks", {}),
    ("toppling_blocks_export", {"path": "{folder}/toppling blocks.xlsx"}),
    # R02-12: the bolts of a block (none in the default project: the table says so)
    ("block_bolts", {"analysis": "wedge"}),
    ("block_bolts_export", {"analysis": "wedge", "path": "{folder}/bolts.csv"}),
    ("block_view", {"analysis": "wedge"}),
    ("views_get", {}),
    ("filter_counts", {"filter": _FILTER}),
    ("table_columns_set", {"analysis": "wedge", "columns": ["id", "fs", "volume", "joint_1", "joint_2"]}),
    ("result_filters_set", {"filters": [_FILTER]}),
    ("result_filter_apply", {"filter_name": "FS < 1"}),
    ("result_filter_export", {"filter_name": "FS < 1", "path": "{folder}/filter.json"}),
    ("quick_filter_apply", {"fs": [None, 2.0]}),
    ("result_filter_import", {"project_id": "{other}", "path": "{folder}/filter.json"}),
    ("display_options_set", {"display": {"decimals": {"safety_factor": 4}}}),
    # spec 011: the sensitivity analysis
    ("sensitivity_variables", {"analysis": "wedge"}),
    ("sensitivity_run", {"analysis": "wedge", "variables": [{"variable": "slope.face.dip", "from": 55.0, "to": 75.0}],
                         "intervals": 10}),
    ("sensitivity_table", {"chart": "{previous}"}),
    ("sensitivity_run", {"analysis": "wedge", "variables": [{"variable": "slope.face.dip", "from": 55.0, "to": 75.0}],
                         "intervals": 4}),
    ("sensitivity_export", {"chart": "{previous}", "path": "{folder}/sensitivity.csv"}),
    # review R01-35: the critical tension crack of the planar block, then the slope without crack again
    ("slope_geometry_set", {"tension_crack": {"exists": True, "dip": 90.0, "dip_direction": 185.0, "distance": 2.0}}),
    ("critical_crack", {"set_distance": True}),
    ("slope_geometry_set", {"tension_crack": {"exists": False}}),
    # spec 015: the mode filter and the scaling
    ("mode_filter_get", {}),
    ("mode_filter_set", {"applied": True, "stable": False}),
    ("scale_get", {"analysis": "wedge"}),
    ("scale_set", {"analysis": "wedge", "limits": {"volume": {"active": True, "value": 50.0}}}),
    # spec 016: the summary, the report and the 3D geometry
    ("summary_get", {}),
    ("summary_set", {"title": "Bench 3", "author": "A. Engineer"}),
    ("report_options_get", {}),
    ("report_options_set", {"watermark": "DRAFT"}),
    ("report_image_add", {"path": "{folder}/site.png", "after": "slope", "caption": "The bench from the north"}),
    ("report_html", {}),
    ("report_image_delete", {"image": 1}),
    ("report_save", {"path": "{folder}/report.html"}),
    ("geometry_export", {"path": "{folder}/slope.dxf"}),
    # files of projects, and the batch (spec 017)
    ("project_save", {"path": "{folder}/slope.ogrsb"}),
    ("project_validate", {"path": "{folder}/slope.ogrsb"}),
    ("batch_run", {"paths": ["{folder}/slope.ogrsb"], "output_folder": "{folder}/batch", "kind": "csv"}),
    ("project_open", {"path": "{folder}/slope.ogrsb"}),
    ("project_close", {"project_id": "{other}", "discard": True}),
    # R02-22: the example models
    ("example_list", {}),
    ("example_open", {"key": "wedge_priest"}),
)

#: decision 12: the parameters many operations share
PARAMETERS: dict[str, str] = {
    "project_id": "The project, as project_new or project_open gave it («p1»); may be left out while only one project "
                  "is open.",
    "compute": "Compute what is out of date after the change (true), or leave it for «compute» (false); left out: as "
               "the server or the window does (the server computes after every change).",
    "path": "Path of the file (relative ones are taken from the working folder of the server, and it must be inside "
            "it).",
    "paths": "Paths of .ogrsb projects or of folders that hold them (relative ones from the working folder).",
    "output_folder": "The folder where the results are written (created if it is not there; relative ones from the "
                     "working folder).",
    "kind": "The format: «csv» or «xlsx» (left out: by the suffix of the path).",
    "analysis": "The failure: «wedge», «planar» or «toppling».",
    "block_id": "The number (ID) of the block in the table of results of the failure; left out: the critical one.",
    "orientation_id": "The number (ID) of the toppling joint in the table of results; left out: the critical one.",
    "number": "The number of the joint, from 1, as joints_get numbers them («combinations»).",
    "dip": "Dip in degrees (0 to 90).",
    "dip_direction": "Dip direction in degrees from North (0 to 360).",
    "property": "The key of a joint property («p1») or of a bolt property («b1»).",
    "properties": "The whole list of properties, each as the matching *_get writes it; the fields left out keep their "
                  "default.",
    "families": "The whole list of joint sets, each as joints_get writes it (key, name, orientations…).",
    "basal": "The basal joint set, as joints_get writes it (orientations, statistics).",
    "replacements": "What property each removed property's users take, {removed key: kept key}.",
    "points": "Points [[x, y], …] of the phreatic surface along the section, or [[x, y, z], …] in the slope, metres.",
    "face": "The slope face (dip, dip_direction, height, overhanging, use_default_length, length), as slope_get "
            "writes it; the fields given change.",
    "upper_face": "slope_geometry_set: the upper face (dip, dip_direction, use_default_bench_width, bench_width); "
                  "pressure_loads_set: the pressure on the upper face (apply, orientation normal or trend_plunge, "
                  "trend, plunge, pressure kPa, model, action, effect).",
    "slope_face": "The pressure on the slope face (apply, orientation normal or trend_plunge, trend, plunge, pressure "
                  "kPa, model, action, effect); the fields given change; a trend or plunge without orientation is "
                  "trend_plunge.",
    "origin": "The origin of the slope [x, y, z], metres.",
    "base": "The overall base (inclination in degrees).",
    "tension_crack": "The tension crack (exists, dip, dip_direction, distance m, use_minimum_area, minimum_area m2).",
    "crack_statistics": "How the orientation of the crack varies in a probabilistic analysis: {method: "
                        "dip_dip_direction or fisher, fisher_option: std (degrees) or k, fisher: the dispersion}; "
                        "those given change.",
    "after": "The section of the report the picture goes after, as report_options_get names them («slope»).",
    "caption": "The caption of the picture (empty: none).",
    "image": "The number of the picture, from 1, in the order of report_options_get.",
    "distributions": "The distributions of the data of this dialog for the probabilistic analysis, by the path of the "
                     "datum: {kind, std, relative_minimum, relative_maximum}.",
    "material": "The rock (unit_weight kN/m3, rock_friction_angle, rock_cohesion kPa, rock_tensile_strength kPa).",
    "water": "The water of the slope (as slope_get writes it).",
    "units": "A unit system: metric_mpa, metric_kpa, metric_tonnes, imperial_tons, imperial_ksf or imperial_psf.",
    "analyses": "settings_set: which failures are computed, {wedge, planar, toppling: true/false}; compute: only "
                "these failures.",
    "everything": "Compute every active failure, also those whose results are up to date.",
    "design_fs": "The design factor of safety (the required support pressure brings the block to it).",
    "defaults": "The user's default settings (as the window keeps them); left out: those of the program.",
    "key": "The key of the example, as example_list gives it.",
    "texts": "The texts of the example in another language, {English text: text}; left out: English.",
    "names": "The names of the sets or properties made, in the caller's language.",
    "discard": "Close even with unsaved changes (they are lost).",
    "overwrite": "Overwrite a file changed on disk since it was read or written.",
    "index": "The step of the history: 0 is the project as opened or created, n the state after the n-th step.",
    "loads": "The whole list of point loads, each {magnitude kN, orientation normal or trend_plunge, trend, plunge, "
             "…}; the fields left out keep their default: normal to the face, unless a trend or plunge is given.",
    "patterns": "The whole list of bolt patterns (property, length m, orientation, trend, plunge, face, spacings, "
                "offsets, optimize…).",
    "bolts": "The whole list of spot bolts (property, length m, orientation, trend, plunge, face, horizontal, "
             "vertical).",
    "columns": "The keys of the columns (results_table: «all» for every one; left out: those of the views).",
    "filtered": "Only the rows that pass the filter applied (false: every row).",
    "filter": "A filter: {name, root: {mode «and»/«or», items: [{field, operator, value}]}}.",
    "filters": "The whole list of named filters (each as filter is).",
    "filter_name": "The name of a filter of the list (null: none applied).",
    "variables": "The variables of the sweep, [{variable (its key from sensitivity_variables), from, to}], internal "
                 "units.",
    "intervals": "The number of intervals of the sweep.",
    "save": "Keep the sweep in the project (one step of the history).",
    "set_distance": "Put the distance found in the model as that of the tension crack (one step «Slope geometry»; "
                    "the crack is the slope's, so it moves for the wedges too).",
    "chart": "A chart as the chart_* or sensitivity_run call gave it.",
    "variable": "The variable plotted (chart_variables lists them; «fs» the factor of safety).",
    "bins": "The number of intervals of the chart.",
    "cap": "The largest factor of safety the statistics take (a larger one counts as this).",
    "uncapped": "The statistics of the finite factors of safety, without the cap of 100 the wedge and the planar failure "
                "take by default.",
    "zero_cell": "Start the curves with the blocks generated without a valid block, at a backbreak of 0: only in the "
                 "charts «occurrence» and «cumulative».",
    "full_range": "Show every factor of safety: without it, the axis of the factor of safety goes at first up to the "
                  "outer fence of Tukey (Q3 + 3·IQR), never below twice the design factor, and a note says how many are "
                  "beyond it.",
    "sample": "The number of the sample, from 1.",
    "persistence": "The persistence analysis (active, length, spacing, joint_1, joint_2, position), as bench_get "
                   "writes it; the fields given change.",
    "design": "The bench design (active, option, bench_width, inter_ramp, cells, minimum, maximum, interval, "
              "threshold, swelling, repose), as bench_get writes it; the fields given change.",
    "angle": "The bench face angle, degrees (left out: the first one computed).",
    "limits": "The limits of the scaling, as scale_get writes them; those given change.",
    "maximize": "Set every limit to the largest value of the blocks in view.",
    "display": "The display options, as views_get writes them; those given change.",
    "values": "A number or a list of numbers.",
    "quantity": "The quantity: length, coordinate, area, volume, force, weight, force_per_length, stress, unit_weight, "
                "angle, safety_factor, scale or dimensionless.",
    "to": "«units»: from internal units to those of the system; «internal»: back.",
    "x": "The variable of the x axis (chart_variables lists them).",
    "y": "The variable of the y axis (by default «fs»).",
    "language": "The language of the report («en» or «es»).",
    "blocks": "Which blocks: «viewed» (those in view) or «table» (every block of the table).",
    # settings_set (specs 001, 004–006, 009, 012, 018; R01-04)
    "design_standard": "The design standard: {name, predefined, factors (the fifteen partial factors)}.",
    "user_standards": "The design standards of the user, each as design_standard.",
    "wedge_shape": "The shape of the wedge: «wedge» (tetrahedral) or «basal_joint» (with the basal joint set: every "
                   "wedge of each pair of joints, one row each).",
    "socket_wedges": "Whether the socket wedges are included.",
    "orientation_definition": "How the planar joints are oriented: «true_dip» or «apparent_dip».",
    "block_generation": "The toppling blocks: «equal_area» or «goodman_bray».",
    "toppling_model": "The toppling model: «block» or «block_flexure».",
    "bolt_force_couple": "Whether the bolts inside the toppling blocks act as a force couple.",
    "bolt_tension_only": "Whether the bolts give the toppling their tensile capacity alone, not the least of their diagram "
                         "(false by default: its factor of safety may be too high; to compare with other programs).",
    "probabilistic": "Whether the analysis is probabilistic (the data with a distribution are sampled).",
    "sampling": "The sampling: «latin_hypercube» or «monte_carlo».",
    "samples": "The number of samples of the probabilistic analysis.",
    "constant_seed": "The same seed each time (the results repeat).",
    "seed": "The seed of the random numbers.",
    "barton_bandis_limit": "Whether the angle of Barton-Bandis, φr + JRC·log10(JCS/σn), is limited to 70° (true by "
                           "default); false computes it as it is up to 90°.",
    # joints_import (spec 003)
    "planes": "Which planes of the file: «poles» (every pole), «means» (the mean plane of each set) or «user» (the user planes).",
    "keep_sets": "Keep the sets of the file as joint sets.",
    "target": "The key of the joint set the planes go to (empty: new sets).",
    "replace": "Replace the joints there are (else add to them).",
    "terzaghi": "Weight the planes with the correction of Terzaghi.",
    # seismic_load_set, force_application_set (spec 008)
    "direction": "Where the seismic force points: «slope» (horizontal towards the slope), «trend_plunge» or «vector».",
    "horizontal": "The horizontal seismic coefficient, a fraction of g.",
    "vertical": "The vertical seismic coefficient, a fraction of g.",
    "coefficient": "The seismic coefficient along trend and plunge, a fraction of g.",
    "trend": "Trend in degrees from North (0 to 360).",
    "plunge": "Plunge in degrees below the horizontal.",
    "sliding": "The height of the point of application of the forces on a sliding block, a fraction of its height; "
               "only the block flexure toppling uses it (the block toppling pushes at the step and a third of the "
               "height of the sliding block).",
    "shearing": "The height of the point of application on a shearing column (block flexure toppling), a fraction.",
    "flexural": "The height of the point of application on a flexural column (block flexure toppling), a fraction.",
    # shotcrete_set (spec 009)
    "apply": "Whether the shotcrete is applied to the slope face.",
    "thickness": "The thickness of the shotcrete, m.",
    "strength": "The shear strength of the shotcrete, kPa.",
    "unit_weight": "The unit weight of the shotcrete, kN/m3.",
    # the views and the charts (specs 010, 014)
    "applied": "The name of the filter applied after the change (null: none).",
    "fs": "The range [low, high] of the factor of safety the quick filter lets through (null: no bound).",
    "volume": "The range [low, high] of the volume, m3, the quick filter lets through (null: no bound).",
    "weight": "The range [low, high] of the weight, kN, the quick filter lets through (null: no bound).",
    "relative": "Relative frequencies instead of counts.",
    "fit": "Fit the best distribution to the values.",
    "input_distribution": "Draw the distribution of the input variable.",
    "regression_line": "Draw the line of least squares.",
    "highlight": "The values highlighted, [{field, operator, value}].",
}

#: spec 019, RF-4 (C-017, E5): by operation, its parameters that are paths it reads…
READ_PATHS: dict[str, tuple[str, ...]] = {
    "project_open": ("path",), "project_validate": ("path",), "joints_import": ("path",),
    "result_filter_import": ("path",),
    "report_image_add": ("path",),  # review R02-25
    # the projects of a batch are only read: their results go to «output_folder» (spec 017, decisions 19, 20, 22)
    "batch_run": ("paths",),
}
#: … and those it writes (only inside the working folder of the MCP server)
WRITE_PATHS: dict[str, tuple[str, ...]] = {
    "project_save": ("path",), "results_export": ("path",), "toppling_blocks_export": ("path",),
    "block_bolts_export": ("path",),
    "result_filter_export": ("path",), "sensitivity_export": ("path",), "chart_export": ("path",),
    "report_save": ("path",), "geometry_export": ("path",), "batch_run": ("output_folder",),
}
#: every parameter that is a path, read or written
PATHS = tuple(dict.fromkeys(p for paths in (*READ_PATHS.values(), *WRITE_PATHS.values()) for p in paths))

#: the open-ended operations (``**fields``): the name and the description of their one parameter in a tool
OPEN_ENDED: dict[str, tuple[str, str]] = {
    "mode_filter_set": ("fields", "The options of the failure mode filter and their values, as mode_filter_get "
                                  "writes them (applied, both, joint_1, joint_2, basal, stable…)."),
    "summary_set": ("fields", "The fields of the project summary and their values, as summary_get writes them "
                              "(title, analysis, author, company, comments…)."),
    "report_options_set": ("fields", "The options of the report and their values, as report_options_get writes them "
                                     "(sections, comments, style, accent, font, header, footer, watermark, view_page…)."),
}

#: what a call from outside cannot give: functions of the window (cancel, progress, translator) and its pictures
HIDDEN = ("cancelled", "progress", "translate", "figures", "cover_png", "viewed", "pages")


def first_example(name: str) -> dict | None:
    """The arguments of the first example of ``name`` in the walk, or None."""

    return next((dict(arguments) for operation, arguments in EXAMPLES if operation == name), None)


#: spec 019, RF-2: the catalogue as OGR-CoreBlock's automation takes it (C-017, RF-54, RF-57)
CATALOG = Catalog(
    kinds=KINDS, destructive=DESTRUCTIVE, long=LONG, parameters=PARAMETERS, hidden=HIDDEN, examples=EXAMPLES,
    read_paths=READ_PATHS, write_paths=WRITE_PATHS,
    writes_origin=("project_save",),  # without a path it writes the file the project came from
    open_ended=OPEN_ENDED,
    opens_project=("project_new", "project_open", "example_open"), closes_project=("project_close",),
)
