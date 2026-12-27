# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Every text of the report (spec 016, RF-10; rule 2).

The report is written with English keys of ``tr()``; the caller gives the translation of the language of the report
(the window, ``gui.report.translate``). Data (names of sets and properties, comments, the summary) and numbers are never
translated. :func:`all_texts` gives the test of the texts every key, so each has its Spanish.
"""

from __future__ import annotations

#: the title of each section (RF-4), as the reference names them where it has them
SECTION_TITLES: dict[str, str] = {
    "cover": "Cover Page", "toc": "Table of Contents", "title": "Title", "project_summary": "Project Summary",
    "project_settings": "Project Settings", "slope": "Slope", "joint_orientations": "Joint Orientations",
    "joint_properties": "Joint Properties", "water": "Water Pressure", "loads": "Loading",
    "bolt_properties": "Bolt Properties", "bolt_patterns": "Bolt Patterns", "spot_bolts": "Spot Bolts",
    "shotcrete": "Shotcrete", "results_summary": "Results Summary", "block_data": "Block Data",
    "block_table": "Table of Blocks", "figures": "Figures",
}

#: texts of the frame of the report
FRAME: dict[str, str] = {
    "report": "OGR SupraBlock Analysis Report",
    "created_on": "Created on {date}",
    "printed_on": "Report of {date}",
    "version": "OGR SupraBlock {program} · OGR-CoreBlock {core}",
    "page": "Page {page} of {pages}",
    "untitled": "Project {number}",
    "comment": "Comment",
    "figure": "Figure {number}. {caption}",
    "no_data": "There are no data to report.",
    # R01-10, RF-2: before each part of a table split by its columns
    "table_part": "Part {part} of {parts}",
}

#: the rows of the project summary (RF-1)
SUMMARY_LABELS: dict[str, str] = {
    "title": "Project title", "analysis": "Analysis", "author": "Author", "company": "Company",
    "created": "Date created", "comments": "Comments",
}

#: the rows of the project settings (RF-5)
SETTINGS_LABELS: dict[str, str] = {
    "program": "Program", "core": "Block core", "units": "Unit system", "analyses": "Analyses computed",
    "design_fs": "Design factor of safety", "standard": "Design standard", "factors": "Partial factors",
    "group": "Group", "factor": "Factor", "symbol": "Symbol", "value": "Value", "wedge_shape": "Wedge shape",
    "socket_wedges": "Socket wedges", "orientation_definition": "Orientation definition of the planar failure",
    "block_generation": "Generation of the toppling blocks", "bolt_force_couple": "Bolts as a force couple (toppling)",
    "bolt_tension_only": "Bolts at their tensile capacity alone (toppling)",  # R02-15
    "toppling_model": "Toppling model", "barton_bandis_limit": "Barton-Bandis angle limited to 70°",
    "application_ratios": "Point of force application (toppling): sliding, shearing and flexural blocks",
    # R01-01, RF-3, RF-4: what the block flexure toppling takes that is not published or differs from the block toppling
    "flexure_moment": "Bending moment the columns resist",
    "flexure_moment_value": "M = 2/3·Δx²·(σt/F + N/Δx), calibrated against finite element results: four times that "
                            "of beam theory, with no published derivation",
    "flexure_cohesion": "Cohesion of the toppling joints",
    "flexure_cohesion_value": "Acts even where the block above does not push, as the columns stay in contact (in the "
                              "block toppling the blocks turn apart and a joint resists only where it is pushed)",
    "analysis_type": "Analysis type", "sampling": "Sampling method", "samples": "Number of samples",
    "seed": "Seed", "seed_clock": "From the clock at each calculation", "persistence": "Persistence analysis",
    # review R01-11, RF-2: what the persistence measures in the planar failure
    "planar_persistence": "Persistence in the planar failure",
    "planar_persistence_small": "The largest dimension of the sliding plane: small spacing reduces the section of the "
                                "block by the ratio of the persistence to it; its length along the crest stays",
    "planar_persistence_large": "The largest dimension of the sliding plane: a block whose plane is longer than the "
                                "persistence is not formed",
    "planar_persistence_section": "The length of the sliding plane in section",
    "bench_design": "Bench design", "mode_filter": "Failure mode filter", "scaling": "Scaling of the blocks",
    "minimum_size": "Minimum block size",  # review R01-12, RF-2
    "result_filter": "Result filter applied", "none": "None", "deterministic": "Deterministic",
    "probabilistic": "Probabilistic",
}

#: names of the choices of the model
CHOICES: dict[str, str] = {
    "wedge": "Wedge", "planar": "Planar", "toppling": "Toppling", "basal_joint": "Basal joint",
    "true_dip": "True dip", "apparent_dip": "Apparent dip", "equal_area": "Equal area",
    "goodman_bray": "Goodman and Bray", "block": "Block toppling", "block_flexure": "Block flexure toppling",
    "latin_hypercube": "Latin Hypercube", "monte_carlo": "Monte Carlo",
    "yes": "Yes", "no": "No", "applied": "Applied", "not_applied": "Not applied",
    "mohr_coulomb": "Mohr-Coulomb", "barton_bandis": "Barton-Bandis", "power_curve": "Power curve",
    "dry": "Dry", "elevation": "Elevation", "water_surface": "Water surface", "custom_pressure": "Custom pressure",
    "percent_filled": "Percent filled", "mid_height": "At mid-height", "toe": "At the toe",  # review R01-30
    "crack_base": "At the base of the tension crack",
    "active": "Active", "passive": "Passive", "permanent": "Permanent", "variable": "Variable",
    "unfavourable": "Unfavourable", "favourable": "Favourable", "neutral": "Neutral",
    "slope": "Slope direction / Vertical coefficient", "trend_plunge": "Trend / Plunge", "vector": "Vector",
    "slope_face": "Slope face", "upper_face": "Upper slope face", "normal": "Normal to selected face",
    "square": "Square", "rectangle": "Rectangle", "simple_bolt_force": "Simple bolt force",
    "mechanically_anchored": "Mechanically anchored", "grouted_dowel": "Grouted dowel", "cable_bolt": "Cable bolt",
    "split_set": "Split set", "swellex": "Swellex", "user_defined": "User-defined", "cosine": "Cosine tension/shear",
    "linear": "Linear tension/shear", "binary": "Tensile only or shear only",
}

#: the names of the predefined design standards and of the partial factors and their groups (OGR-CoreBlock 009)
from ogr_suprablock.core.project.sections import STANDARD_NAMES  # noqa: E402 (review R01-25: one table, in the core)
GROUP_NAMES: dict[str, str] = {
    "permanent_actions": "Permanent actions", "variable_actions": "Variable actions",
    "material_parameters": "Material parameters", "resistance": "Resistance", "anchorage": "Anchorage",
    "seismic": "Seismic", "water": "Water", "shotcrete": "Shotcrete",
}
FACTOR_NAMES: dict[str, str] = {
    "permanent_unfavourable": "Unfavourable", "permanent_favourable": "Favourable",
    "variable_unfavourable": "Unfavourable", "variable_favourable": "Favourable",
    "effective_cohesion": "Effective cohesion", "shearing_resistance": "Coefficient of shearing resistance",
    "weight_density": "Weight density", "shear_strength_other_models": "Shear strength (other models)",
    "earth_resistance": "Earth resistance", "anchorage_tensile_and_plate": "Tensile and plate strength",
    "anchorage_bond": "Bond strength", "anchorage_shear": "Shear strength",
    "seismic_coefficient": "Seismic coefficient", "water_pressure": "Water pressure",
    "shotcrete_shear_strength": "Shotcrete shear strength",
}

#: the groups and fields of the slope (spec 002)
SLOPE_GROUPS: dict[str, str] = {
    "face": "Slope face", "upper_face": "Upper face", "base": "Overall base", "tension_crack": "Tension crack",
    "material": "Rock",
}
SLOPE_LABELS: dict[str, str] = {
    "dip": "Dip", "dip_direction": "Dip direction", "height": "Height", "overhanging": "Overhanging",
    "length": "Slope length", "length_auto": "Automatic", "bench_width": "Bench width",
    # review R02-04, RF-2: the length in the units of the project («25 ft»)
    "length_automatic": "Automatic: {length} in the planar failure and the toppling; the wedges are not limited",
    "inclination": "Overall base inclination", "exists": "Tension crack in the model",
    "distance": "Distance from the crest", "minimum_area": "Minimum area of the wedges",
    "unit_weight": "Unit weight",
    # spec 018, RF-16: the intact rock of the block flexure toppling
    "rock_friction_angle": "Friction angle of the intact rock", "rock_cohesion": "Cohesion of the intact rock",
    "rock_tensile_strength": "Tensile strength of the intact rock",
}

#: the joints (spec 003)
JOINT_LABELS: dict[str, str] = {
    "joint": "Joint", "in_set": "No. in set", "property": "Joint property", "set_excluded": "Left out of the analysis",
    "planar_settings": "Planar analysis settings", "lateral_limits": "Sliding joint lateral limits",
    "toppling_settings": "Toppling settings", "spacing": "Joint spacing",
    "toppling_limits": "Toppling joint lateral limits", "base_property": "Base joint property",
    "basal_set": "Basal Joint Set", "basal_joint": "Basal joint B{row}", "model": "Strength model",
    "waviness": "Waviness angle", "water": "Water pressure on the joint", "water_custom": "Custom pressure",
    "parameter": "Parameter", "unit": "Unit",
}
PARAMETER_NAMES: dict[str, str] = {
    "cohesion": "Cohesion", "friction_angle": "Friction angle", "tensile_strength": "Tensile strength",
    "residual_friction_angle": "Residual friction angle",
}  # JRC, JCS, a, b and d are named by their symbol, the same in every language

#: the water (spec 007)
WATER_LABELS: dict[str, str] = {
    "ponded": "Ponded water", "enters_joints": "The ponded water enters the joints", "groundwater": "Groundwater", "method": "Method", "elevation": "Elevation",
    "unit_weight": "Unit weight of the water", "hu": "Hu", "tension_crack": "Water in the tension crack",
    "pressure": "Pressure", "phreatic_surface": "Phreatic surface", "point": "Point",
    "percent": "Percent filled (%)", "peak": "Peak pressure",  # review R01-30
}

#: the loads (spec 008)
LOAD_LABELS: dict[str, str] = {
    "slope_face": "Pressure on the slope face", "upper_face": "Pressure on the upper face", "trend": "Trend",
    "orientation": "Orientation",  # review R01-25, RF-1
    "plunge": "Plunge", "pressure": "Pressure", "model": "Model", "action": "Action", "effect": "Effect",
    "seismic": "Seismic load", "direction": "Direction", "horizontal": "Horizontal coefficient",
    "vertical": "Vertical coefficient", "coefficient": "Seismic coefficient", "vector": "Vector",
    "point_loads": "Point loads", "magnitude": "Magnitude", "face": "Face",
    "height_below_crest": "Height below the crest", "distance_from_crest": "Distance from the crest",
    "application": "Point of force application (toppling)", "sliding": "Sliding block: height ratio",
}

#: the support (spec 009)
SUPPORT_LABELS: dict[str, str] = {
    "name": "Name", "kind": "Bolt type", "active": "Active", "efficiency": "Bolt orientation efficiency",
    "bonded_percent": "{percent} % of the bolt length",
    "use_shear": "Use shear capacity", "pattern": "Pattern {number}", "spot": "Spot bolt {number}",
    "property": "Bolt property", "length": "Bolt length", "orientation": "Orientation", "trend": "Trend",
    "plunge": "Plunge", "face": "Installation face", "horizontal_spacing": "Horizontal spacing",
    "vertical_spacing": "Vertical spacing", "horizontal_offset": "Horizontal offset",
    "vertical_offset": "Vertical offset", "optimize": "Intelligent support optimization", "layout": "Pattern",
    "horizontal": "Along the crest from its mid-point", "vertical": "From the crest along the face",
    "thickness": "Thickness", "strength": "Shear strength", "unit_weight": "Unit weight",
    "passive_bolt": "Passive", "efficiency_off": "Not applied",
    # R03-04, RF-2: the data of the search of the spacing
    "search": "Search of the spacing", "interval": "Horizontal spacing interval", "ratio": "Horizontal/vertical ratio",
}
BOLT_PARAMETER_NAMES: dict[str, str] = {
    "tensile_capacity": "Tensile capacity", "plate_capacity": "Plate capacity", "anchor_capacity": "Anchor capacity",
    "bond_strength": "Bond strength", "bonded_length": "Bonded length", "shear_capacity": "Shear capacity",
}

#: the results (specs 004–006, 010, 012, 015)
RESULT_TEXTS: dict[str, str] = {
    "min_fs": "{analysis} Analysis Minimum FS",
    # R01-08, RF-4: each probability with its division
    "probability": "{analysis}: probability of failure (FS < {design}, failed / generated)",
    "sliding": "{analysis}: probability of sliding (failed / valid)",
    "critical": "Critical block",
    "no_blocks": "No block is formed",
    "not_current": "The results do not belong to the model: compute first",
    "failed": "The calculation failed: {message}",
    "disabled": "Not computed: the analysis is off in the project settings",
    "favourable": "Forces that can only raise the factor of safety: {items}",
    "favourable_none": "No force that can only raise the factor of safety acts on it",
    "infinite": "{count} blocks are stable whatever the forces (FS ∞): they are counted as stable and kept out of "
                "the statistics of the factor of safety",
    "block_data": "{analysis} Analysis Current Block Data - Block {block}",
    # review R01-27, RF-1: a row of the toppling is a joint, named by its number with the ID of its row
    "block_data_toppling": "{analysis} Analysis Current Block Data - Joint {joint} (ID {block})",
    # review R02-21, RF-1: with several joint sets, by its set and its number in it
    "block_data_toppling_set": "{analysis} Analysis Current Block Data - {joint}",
    "table_of": "{analysis}: table of blocks",
    "table_rows": "The {shown} blocks of least factor of safety of {total}; the whole table is exported to CSV or Excel",
    "table_rows_one": "The block of least factor of safety of {total}; the whole table is exported to CSV or Excel",
    "filter": "Result filter applied: {name}",
    "mode_filter": "Failure mode filter applied: it excludes {modes}",
    # review R01-12, RF-2: the blocks under the minimum size
    "minimum_size": "{count} blocks smaller than the minimum size are left out of these results: they count as valid "
                    "blocks that do not fail",
    # review R01-23, RF-3: the same two notes for one block
    "infinite_one": "1 block is stable whatever the forces (FS ∞): it is counted as stable and kept out of the "
                    "statistics of the factor of safety",
    "minimum_size_one": "1 block smaller than the minimum size is left out of these results: it counts as a valid "
                        "block that does not fail",
    "discarded": "Blocks smaller than the minimum size (valid, not failing)",
    "scaling": "Blocks scaled to: {limits}",
    "sampling": "Sampling: {method}, {samples} samples, seed {seed}",
    "sampling_one": "Sampling: {method}, 1 sample, seed {seed}",  # review R01-23, RF-3
    # R03-03, RF-6
    "by_combination": "With a basal joint, a pair of joints may form several wedges: it counts once per sample, with the "
                      "least of their factors of safety, and so fails once however many of them do.",
    "generated": "Blocks generated", "valid": "Valid blocks", "failed_blocks": "Failed blocks",
    # review R02-09, RF-1b: the statistics with the cap of the wedge and the planar failure
    "mean_fs_capped": "Mean FS (capped at {cap})", "std_fs_capped": "Standard deviation of FS (capped at {cap})",
    "infinite_capped": "{count} blocks are stable whatever the forces (FS ∞): they are counted as stable and take the "
                       "cap in the statistics of the factor of safety",
    "infinite_capped_one": "1 block is stable whatever the forces (FS ∞): it is counted as stable and takes the cap in "
                           "the statistics of the factor of safety",
    "capped": "{count} factors of safety of {cap} or more count as {cap} in the mean, the standard deviation and the "
              "reliability index; the tables give their value",
    "capped_one": "1 factor of safety of {cap} or more counts as {cap} in the mean, the standard deviation and the "
                  "reliability index; the tables give its value",
    "mean_fs": "Mean FS (finite factors)", "std_fs": "Standard deviation of FS (finite factors)",
    "reliability": "Reliability index (normal)",
}

#: the random variables of a probabilistic analysis (R01-10, RF-1), in «Project Settings»
VARIABLE_TEXTS: dict[str, str] = {
    "title": "Random Variables", "variable": "Random variable", "distribution": "Distribution", "mean": "Mean",
    "std": "Standard deviation", "relative_minimum": "Relative minimum", "relative_maximum": "Relative maximum",
    "minimum": "Minimum", "maximum": "Maximum", "correlations": "Correlations", "first": "First variable",
    "second": "Second variable", "coefficient": "Correlation coefficient",
    "none": "No datum has a distribution that varies: every sample is the model with its means",
    "fisher_joint": "Joint {number} · dip and dip direction",
    "fisher_crack": "Tension crack · dip and dip direction",
    "fisher_basal": "Basal joint B{row} · dip and dip direction",
}
#: the kinds of distribution (OGR-CoreBlock 010; their Spanish is OGR-CoreBlock's, of its editor of distributions)
DISTRIBUTION_NAMES: dict[str, str] = {
    "normal": "Normal", "uniform": "Uniform", "triangular": "Triangular", "beta": "Beta",
    "exponential": "Exponential", "lognormal": "Lognormal", "gamma": "Gamma",
}

#: the scaling parameters and the modes of the filter as the report names them (spec 015)
SCALE_NAMES: dict[str, str] = {
    "trace_length": "trace length", "persistence": "maximum persistence", "volume": "volume", "weight": "weight",
    "joint_1": "joint 1", "joint_2": "joint 2", "tension_crack": "tension crack", "basal": "basal joint",
    "joint": "failure plane",
}


def all_texts() -> set[str]:
    """Every key of the report (the test of the texts, rule 2)."""

    found: set[str] = set()
    for table in (SECTION_TITLES, FRAME, SUMMARY_LABELS, SETTINGS_LABELS, CHOICES, STANDARD_NAMES, GROUP_NAMES,
                  FACTOR_NAMES, SLOPE_GROUPS, SLOPE_LABELS, JOINT_LABELS, PARAMETER_NAMES, WATER_LABELS, LOAD_LABELS,
                  SUPPORT_LABELS, BOLT_PARAMETER_NAMES, RESULT_TEXTS, SCALE_NAMES, VARIABLE_TEXTS,
                  DISTRIBUTION_NAMES):
        found |= set(table.values())
    return found
