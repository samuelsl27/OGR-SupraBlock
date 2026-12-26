# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""What the calculation layer says, as English templates with fields (spec 001, plan «El núcleo no
escribe textos»).

The core knows no language (principle 5 of Block). A message is a code, its English template and
its fields. The API returns it in English; the window translates the template with ``tr()`` (the
template is the key) and the fields of type :class:`Term`. The test of texts reads this catalogue,
so every template has its Spanish (rule 2).

Spec 019 (OGR-CoreBlock C-017, E2): the machinery of the messages — :class:`Term`, :class:`Said`, the errors and
``said_of`` — is that of OGR-CoreBlock's automation; the catalogue (:data:`MESSAGES`) stays here, and
:data:`CATALOGUE` is the core's view of it (the same dictionary, so there is one source of templates).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

from ogr_coreblock.automation.messages import FieldError as _FieldError
from ogr_coreblock.automation.messages import Messages
from ogr_coreblock.automation.messages import ProjectError
from ogr_coreblock.automation.messages import Said as _Said
from ogr_coreblock.automation.messages import Term
from ogr_coreblock.automation.messages import said_of as _said_of

__all__ = ["CATALOGUE", "MESSAGES", "TYPE_NAMES", "FieldError", "ProjectError", "Said", "Term", "said_of", "say"]


#: code → English template. Fields are written ``{name}``.
MESSAGES: dict[str, str] = {
    # reading a project file (RF-8, RF-9)
    "file.not_json": "The file is not valid JSON: {detail}",
    "file.not_text": "The file is not UTF-8 text",
    "file.not_project": "The file is not an OGR SupraBlock project",
    "file.newer": "The file is of format version {found}, later than this program's {current}: open it "
                  "with a later OGR SupraBlock",
    "file.no_conversion": "There is no conversion from format version {found}",
    "file.converted": "Converted from format {old} to {new}; it will be saved in {new}",
    # review R01-25, RF-5 (review R02-04, RF-2: the length in the units of the project)
    "file.automatic_length": "The slope length is automatic: the planar failure and the toppling are now computed with "
                             "{length} of slope, no longer per metre; the results saved are computed again",
    # review R02-04, RF-4
    "file.automatic_length_units": "The slope length is automatic: the planar failure and the toppling are now "
                                   "computed with {length} of slope, 25 in the unit of length of the project, no "
                                   "longer with {old}; the results saved are computed again",
    # reviews R03-02 and R03-03
    "file.basal_wedges": "The wedges with a basal joint of this file were computed with an earlier version, which gave only "
                         "the largest of each pair of joints and sometimes missed it: every one of them is now given, and "
                         "the factor of safety may be lower",
    "example.unknown": "There is no example «{key}»; there are: {keys}",  # R02-22, RF-5
    "file.cannot_read": "{name} cannot be opened: {reason}",
    "file.cannot_write": "{name} cannot be saved: {reason}",
    "file.changed_on_disk": "{name} has changed on disk since it was opened or saved",
    "field.unknown": "{path}: this version does not know this field (a later version of the format, or a "
                     "mistake)",
    "field.missing": "{path}: the field is missing",
    "field.type": "{path}: expected {expected}, found {found}",
    "field.not_finite": "{path}: the value must be a finite number, not {found}",
    "field.choice": "{path}: «{found}» is not one of: {allowed}",
    "field.version": "{path}: the format version must be a whole number from 1, not {found}",
    # ranges of the data (spec 002, RF-16)
    "field.between": "{path}: the value must be from {low} to {high}, not {found}",
    "field.between_open": "{path}: the value must be greater than {low} and less than {high}, not {found}",
    "field.positive": "{path}: the value must be greater than 0, not {found}",
    "field.not_negative": "{path}: the value must be 0 or greater, not {found}",
    # review R01-29, RF-1b: how an upper face that goes down away from the crest is written
    "field.upper_dip_negative": "{path}: the value must be from 0 to 90, not {found}; an upper face that goes down "
                                "away from the crest is written with a positive dip and the dip direction turned "
                                "180°: {dip}° towards {direction}°",
    "field.count": "{path}: expected {count} numbers, found {found}",
    "field.from_below": "{path}: the value must be from {low} and less than {high}, not {found}",
    "field.colour": "{path}: «{found}» is not a colour written #rrggbb",
    # the joint sets and the joint properties (spec 003, RF-2, RF-5, RF-5b, RF-11, RF-21)
    "joints.no_property": "{path}: at least one joint property is needed",
    "joints.no_set": "{path}: at least one joint set is needed",
    "joints.none_included": "{path}: at least one joint set must be in the analysis",
    "joints.empty_set": "{path}: the joint set «{name}» is in the analysis and has no orientation",
    "joints.unknown_property": "{path}: there is no joint property «{key}»",
    "joints.repeated_key": "{path}: the key «{key}» is used twice",
    "joints.empty_key": "{path}: a key cannot be empty",
    "joints.property_in_use": "The joint property «{name}» is used by the joints {joints} and by the base of "
                              "toppling of the sets {sets}: give the one that replaces it",
    "joints.no_joint": "There is no joint {number}",
    "joints.empty_basal": "{path}: the basal joint set needs at least one orientation",
    # the combinations each failure tries (spec 003, RF-17)
    "combination.parallel": "Joints {first} and {second} are parallel: they make no wedge",
    "combination.outside_limits": "Joint {joint}: its dip direction is {angle}° from {reference}°, beyond the "
                                  "lateral limits of ±{limits}° of its set",
    # the wedges (spec 004, RF-4, RF-5, RF-8)
    "wedge.no_height": "Joints {first} and {second}: neither of their traces on the slope face climbs to the "
                       "crest, so the slope height cannot be measured on them",
    "wedge.no_daylight": "Joints {first} and {second} form no wedge: their line of intersection does not daylight "
                         "on the slope face",
    "wedge.not_removable": "Joints {first} and {second}: the wedge they form is not removable",
    # what the crack does to a wedge it does not truncate at its rear (review R01-34, RF-3, RF-4; the crack behind the
    # wedge leaves it whole, RF-1)
    "wedge.crack_not_cutting": "Joints {first} and {second}: no block is formed: the tension crack does not truncate "
                               "the rear of the wedge",
    "wedge.crack_cuts_face": "Joints {first} and {second}: no block is formed: the tension crack crosses the slope "
                             "face of the wedge; it must cut only its rear vertex",
    "wedge.crack_no_front": "Joints {first} and {second}: no block is formed: the tension crack leaves the slope face "
                            "of the wedge behind it, with no rock in front",
    "wedge.basal_needs_limits": "With a basal joint the slope length and the bench width must be given: "
                                "without them the wedges grow without limit",
    # review R01-21: no longer said (the crack is taken with a basal joint); kept for the results saved with it
    "wedge.basal_with_crack": "With a basal joint the tension crack is not considered yet: take it away or "
                              "compute the tetrahedral wedge",
    "wedge.basal_crack_no_point": "Joints {first} and {second} with the basal joint B{basal}: the tension crack cannot "
                                  "be placed, because joint 1 and the basal joint do not meet on the slope face",
    "wedge.basal_no_wedge": "Joints {first} and {second} with the basal joint B{basal} form no removable wedge",
    # the planar blocks (spec 005, RF-2, RF-4, RF-14)
    "planar.no_daylight": "Joint {joint} forms no planar block: it does not daylight on the slope face (it dips "
                          "{plane}° in section, the face {face}°)",
    "planar.no_upper_face": "Joint {joint} forms no planar block: it does not meet the upper face behind the crest "
                            "(it dips {plane}° in section, the upper face {upper}°)",
    "planar.no_block": "Joint {joint} forms no planar block with the slope",
    # review R01-12, RF-4: a plane as steep as the face (true dip)
    "planar.steeper_than_face": "Joint {joint} forms no planar block: it dips {dip}°, not less than the slope face "
                                "({face}°), so it does not daylight",
    # review R01-34, RF-3, RF-4 (the crack behind the block leaves it whole, RF-1)
    "planar.crack_not_cutting": "Joint {joint}: no block is formed: the tension crack does not truncate the rear of "
                                "the block",
    "planar.crack_cuts_face": "Joint {joint}: no block is formed: the tension crack crosses the slope face of the "
                              "block; it must cut only its rear",
    "planar.crack_no_front": "Joint {joint}: no block is formed: the tension crack leaves the slope face of the block "
                             "behind it, with no rock in front",
    # the toppling blocks (spec 006, RF-5)
    "toppling.face_not_above_base": "Joint {joint} forms no toppling blocks: the slope face ({face}° in section) "
                                    "is not steeper than the overall base inclination ({base}°)",
    "toppling.blocks_not_below_base": "Joint {joint} forms no toppling blocks: the base of its blocks ({block_base}°, "
                                      "perpendicular to the joint) is more inclined than the overall base "
                                      "({base}°)",
    "toppling.upper_not_below_base": "Joint {joint} forms no toppling blocks: the upper face ({upper}° in section) "
                                     "is not less inclined than the overall base ({base}°), so it never meets it",
    "toppling.upper_steeper_than_joint": "Joint {joint} forms no toppling blocks: the upper face dips into the slope "
                                         "({upper}° in section) as much as the joint or more ({dip}°)",
    "toppling.face_beyond_joint_normal": "Joint {joint} forms no toppling blocks: the overhanging face ({face}° in "
                                         "section) leans past the normal to the joint ({limit}°)",
    "toppling.no_block": "Joint {joint} forms no toppling block with the slope",
    # the loads (spec 008, RF-14, RF-17)
    "toppling.upslope": "The blocks of joint {joint} may topple upslope",
    # the block flexure toppling (spec 018, RF-5)
    "toppling.flexure_base": "Joint {joint}: the block flexure toppling takes a straight base perpendicular to the "
                             "joint ({base}°), not the overall base inclination of the slope ({given}°)",
    # review R01-25, RF-3: a load the design standard makes nil
    "loads.cancelled_slope_face": "The design standard «{standard}» cancels the pressure on the "
                                  "slope face: its partial factor is 0",
    "loads.cancelled_upper_face": "The design standard «{standard}» cancels the pressure on the "
                                  "upper face: its partial factor is 0",
    "loads.cancelled_point_load": "The design standard «{standard}» cancels the point load {number}: "
                                  "its partial factor is 0",
    "loads.cancelled_seismic": "The design standard «{standard}» cancels the seismic load: its "
                               "partial factor is 0",
    "loads.point_off_blocks": "Joint {joint}: the point loads {rows} fall on no toppling block and are left out of its "
                              "toppling",
    # R02-01, RF-4
    # R02-15, RF-5
    "support.tension_only": "Joint {joint}: its bolts act with their whole tensile capacity, more than their pullout, "
                            "plate or anchor allow, as the project settings say: its factor of safety may be too high",
    "support.tension_only.joints": "Joints {joints}: their bolts act with their whole tensile capacity, more than their "
                                   "pullout, plate or anchor allow, as the project settings say: their factors of "
                                   "safety may be too high",
    # R02-16, RF-4, RF-5
    "support.bolt_couple":
        "Joint {joint}: bolts that end inside its blocks act as a force couple, as the project settings say: its "
        "factor of safety may be too high",
    "support.bolt_couple.joints":
        "Joints {joints}: bolts that end inside their blocks act as a force couple, as the project settings say: "
        "their factors of safety may be too high",
    "support.spot_bolt_short":
        "Joint {joint}: spot bolts that end before the rock under its toppling blocks and hold none of them: {bolts}",
    "support.spot_bolt_short.joints":
        "Joints {joints}: spot bolts that end before the rock under their toppling blocks and hold none of them: "
        "{bolts}",
    "support.spot_bolt_off_blocks": "Joint {joint}: the spot bolts {bolts} enter no toppling block along their length "
                                    "and are left out of its toppling",
    # R02-08, RF-1: the same in the wedge and the planar failure, once for the failure
    "support.spot_bolt_off_wedges": "Spot bolts that go through no wedge, from a free face to beyond a joint, and hold "
                                    "none: {bolts}",
    "support.spot_bolt_off_planar": "Spot bolts that go through no planar block, from a free face to beyond its joint, "
                                    "and hold none: {bolts}",
    # the same warnings of the toppling said once for several joints or samples (review R01-36, RF-2)
    "toppling.upslope.joints": "The blocks of joints {joints} may topple upslope",
    "loads.point_off_blocks.joints": "Joints {joints}: the point loads {rows} fall on no toppling block and are left "
                                     "out of their toppling",
    "support.spot_bolt_off_blocks.joints": "Joints {joints}: the spot bolts {bolts} enter no toppling block along "
                                           "their length and are left out of their toppling",
    "toppling.flexure_base.joints": "Joints {joints}: the block flexure toppling takes a straight base perpendicular "
                                    "to each joint, not the overall base inclination of the slope ({given}°)",
    "toppling.flexure_base.samples": "Joint {joint}: the block flexure toppling takes a straight base perpendicular "
                                     "to the joint of each sample, not the overall base inclination of the slope "
                                     "({given}°)",
    "toppling.in_samples": "{message} (in {count} of {total} samples)",
    "toppling.in_samples_one": "{message} (in {count} of 1 sample)",  # review R01-23, RF-3
    # the blocks the tension crack does not reach, computed without it (review R01-34, RF-2)
    "crack.outside.wedges": "The tension crack does not reach the wedges of the pairs of joints {pairs}: they are "
                           "computed without it",
    "crack.outside.planar": "The tension crack does not reach the planar blocks of the joints {joints}: they are "
                           "computed without it",
    # the critical tension crack of a planar block (review R01-35, RF-1, RF-4)
    "crack.critical_no_crack": "The slope has no tension crack: tick «Tension crack exists» in «Slope > Geometry…» to "
                               "search the distance that gives the lowest factor of safety",
    "crack.critical_none": "No distance of the tension crack forms the planar block of joint {joint} with the crack "
                           "through it: there is no critical crack to search",
    "crack.critical_flat": "The factor of safety of the planar block of joint {joint} does not depend on the distance "
                           "of the tension crack (FS {fs}): no distance gives a lower one",
    # the support (spec 009, RF-2, RF-12, RF-17, RF-18)
    "support.no_property": "{path}: at least one bolt property is needed",
    "support.unknown_property": "{path}: there is no bolt property «{key}»",
    "support.bad_table": "{path}: the table of a user-defined bolt needs two points or more, with growing distances "
                         "and no negative value",
    "support.property_in_use": "The bolt property «{name}» is used by the bolt patterns {patterns} and the spot bolts "
                               "{spots}: give them another one first",
    "support.shotcrete_toppling": "Shotcrete is not applied to the toppling",
    "support.optimize_many": "Only one bolt pattern can be optimized",
    "support.not_found": "No spacing of the bolt pattern reaches the design factor of safety {design}: the least, "
                         "{horizontal} × {vertical} m, is applied, with a factor of safety of {fs}{block}",
    # review R01-05, RF-4: the block that prevents it
    "support.blocking_block": "; it is prevented by block {block} of the analysis {analysis}, of {volume} m³",
    "support.blocking_joint": "; it is prevented by the toppling of joint {joint}",
    "support.without_bolts": "The design factor of safety {design} is reached without bolts: the largest spacing "
                             "searched, {horizontal} × {vertical} m, is applied",
    # the views and the results (spec 010, RF-8, RF-13, RF-15, RF-30)
    "views.unknown_field": "{path}: there is no column «{found}» to filter by",
    "views.text_operator": "{path}: a text can only be compared with = or ≠, not {found}",
    "views.filter_name": "{path}: a filter needs a name",
    "views.filter_repeated": "{path}: there is already a filter called «{name}»",
    "views.no_filter": "There is no filter called «{name}»",
    "views.unknown_column": "{path}: the failure «{analysis}» has no column «{found}»",
    "views.no_columns": "{path}: at least one column must be shown",
    "views.not_a_filter": "{name} is not a file of a filter of results of OGR SupraBlock",
    "views.no_result": "{analysis}: there is no result that belongs to the model",
    "views.no_block": "{analysis}: there is no block {block}",
    "views.all_filtered": "All blocks are filtered out",
    "views.no_toppling": "There is no toppling joint to detail",
    # R02-12: the bolts of a toppling block are in the table of its blocks
    "views.toppling_bolts": "Toppling: the bolts of each block are in the details of its blocks (Bolt Force, Bolts)",
    # the sensitivity analysis (spec 011): the names of its variables (RF-4, RF-5) and what is wrong in a run
    "sensitivity.slope_face_dip": "Slope face dip",
    "sensitivity.slope_face_dip_direction": "Slope face dip direction",
    "sensitivity.slope_height": "Slope height",
    "sensitivity.slope_length": "Slope length",
    "sensitivity.upper_face_dip": "Upper face dip",
    "sensitivity.upper_face_dip_direction": "Upper face dip direction",
    "sensitivity.bench_width": "Bench width",
    "sensitivity.base_inclination": "Overall base inclination",
    "sensitivity.crack_distance": "Tension crack distance",
    "sensitivity.crack_dip": "Tension crack dip",
    "sensitivity.crack_dip_direction": "Tension crack dip direction",
    "sensitivity.unit_weight": "Rock unit weight",
    "sensitivity.ponded_elevation": "Ponded water elevation",
    "sensitivity.groundwater_elevation": "Groundwater elevation",
    "sensitivity.hu": "Groundwater Hu",
    "sensitivity.percent_filled": "Groundwater percent filled",
    "sensitivity.crack_water_pressure": "Tension crack water pressure",
    "sensitivity.seismic_horizontal": "Horizontal seismic coefficient",
    "sensitivity.seismic_vertical": "Vertical seismic coefficient",
    "sensitivity.seismic_coefficient": "Seismic coefficient",
    # R02-13, RF-1 to RF-1c: the loads, the shotcrete and the bolt patterns
    "sensitivity.slope_pressure": "Pressure on the slope face",
    "sensitivity.upper_pressure": "Pressure on the upper face",
    "sensitivity.shotcrete_thickness": "Shotcrete thickness",
    "sensitivity.shotcrete_strength": "Shotcrete shear strength",
    "sensitivity.pattern": "Bolt pattern {number} · {what}",
    "sensitivity.application": "Point of application of a sliding block",
    # spec 018, RF-15: the block flexure toppling
    "sensitivity.application_shearing": "Point of application of a shearing block",
    "sensitivity.application_flexural": "Point of application of a flexural block",
    "sensitivity.rock_friction_angle": "Friction angle of the intact rock",
    "sensitivity.rock_cohesion": "Cohesion of the intact rock",
    "sensitivity.rock_tensile_strength": "Tensile strength of the intact rock",
    "sensitivity.joint": "Joint {number} ({orientation}) · {what}",
    "sensitivity.basal": "Basal joint B{row} ({orientation}) · {what}",
    "sensitivity.base": "Base of joint {number} · {what}",
    "sensitivity.bolt": "Bolt property «{name}» · {what}",  # review R01-31, RF-2
    "sensitivity.no_variable": "{path}: the block has no variable «{found}»",
    "sensitivity.same_ends": "{path}: «from» and «to» must be different",
    "sensitivity.intervals": "{path}: the number of intervals must be a whole number from 1 to 1000, not {found}",
    "sensitivity.no_rows": "{path}: at least one variable is needed",
    # the slope (spec 002, RF-17)
    "slope.no_crest": "The slope face and the upper face are parallel: they have no crest and do not form a slope",
    "slope.not_a_slope": "The slope face rises from the crest: the upper face dips more than the slope face in "
                         "its direction, and the two faces do not form a slope",
    # review R02-04, RF-1
    "slope.automatic_length_given": "{path}: the automatic length follows the unit system of the project (25 of its "
                                    "unit of length); it is not given",
    # the water (spec 007, RF-3, RF-13)
    "water.surface_points": "{path}: a phreatic surface needs two points or more, not {found}",
    "water.surface_order": "{path}: the x of each point of the phreatic surface must be greater than that of the "
                           "point before ({previous}), not {found}",
    "water.no_surface": "Missing phreatic surface: the joints are computed dry",
    # the ponded water that enters the joints (review R02-10, RF-4, RF-5)
    "water.no_surface_ponded": "Missing phreatic surface: the joints take only the ponded water",
    "water.enters_percent": "With the ponded water in the joints, the water reaches the percent filled of each block and "
                            "its pressure is that of the depth under its surface; the place of the peak is not used, "
                            "and the toppling is computed without the groundwater",
    "water.enters_toppling": "«The ponded water enters the joints» acts on the wedge and the planar failure: in the "
                             "toppling, the ponded water fills only the joints it covers",
    # a phreatic surface the method does not use (review R01-18, RF-4)
    "water.surface_unused": "The phreatic surface is not used: only the groundwater method «Water surface» "
                            "uses it",
    # «percent filled» (review R01-30, RF-3)
    "water.percent_no_crack": "The peak pressure at the base of the tension crack needs a tension crack: the joints "
                              "are computed dry",
    "water.percent_toppling": "«Percent filled» acts on the wedge and the planar failure: the toppling is computed dry",
    "water.nothing_to_delete": "There is no phreatic surface to delete",
    # importing joints (spec 003, RF-18; the reasons of OGR-CoreBlock 011)
    "import.not_a_joint_file": "{name} is not a file of joints this program reads {found}",
    "import.version_unknown": "{name}: this program does not read the version {found} of the file",
    "import.version_missing": "{name}: the file does not say its version, so it is not read",
    "import.orientation_format_unknown": "{name}: the orientation format «{found}» is unknown",
    "import.archive_unsafe": "{name}: the archive has a member that is not safe to open ({found})",
    "import.archive_too_large": "{name}: the archive is too large to be opened",
    "import.archive_damaged": "{name}: the file is damaged or incomplete ({found})",
    "import.no_data": "{name}: the archive has no joint data",
    "import.csv_columns_unknown": "{name}: the columns are not those of an orientation (dip and dip direction, "
                                  "strike and dip, or trend and plunge of the pole): {found}",
    "import.cannot_read": "{name} cannot be read: {reason}",
    "import.no_sets": "The file has no joint sets: there is no mean plane to import",
    "import.no_user_planes": "The file has no user planes",
    "import.nothing": "Nothing would be imported with these options",
    # settings (RF-23, RF-24)
    "settings.no_analysis": "{path}: at least one analysis must be active",
    # review R02-04, RF-3
    "settings.automatic_length": "The slope length is automatic: the planar failure and the toppling are now computed "
                                 "with {length} of slope, 25 in the new unit of length, no longer with {old}",
    # the design standard (spec 004, RF-17)
    "settings.standard_changed": "{path}: the factors of the predefined standard «{name}» cannot be changed",
    "settings.factor_invalid": "{path}: a partial factor must be a finite positive number, not {found}",
    "settings.standard_name": "{path}: a design standard needs a name",
    "settings.standard_repeated": "{path}: there is already a design standard called «{name}»",
    # the calculation (RF-12, RF-19 to RF-22, RF-27)
    "compute.failed": "{analysis}: the calculation failed: {reason}",
    "compute.cancelled": "The calculation was cancelled: the results shown are out of date",
    "compute.disabled": "{analysis}: analysis disabled in the project settings",
    # the probabilistic analysis (spec 012)
    "probabilistic.unknown_key": "{path}: «{found}» does not take a distribution",
    "probabilistic.undefined": "the distribution is not defined with this mean ({name})",
    "probabilistic.mean_not_positive": "this distribution needs a mean greater than 0",
    "probabilistic.std_invalid": "the standard deviation must be greater than 0",
    "probabilistic.triangular_mode": "with this mean the mode of the triangular falls outside its limits",
    "probabilistic.beta_moments": "the mean and the deviation define no beta between its limits",
    "probabilistic.truncation_empty": "there is no probability between its limits",
    "probabilistic.relative_negative": "a relative limit cannot be negative",
    "probabilistic.not_finite": "its parameters must be finite numbers",
    "probabilistic.bad_variable": "The distribution of {variable} is not valid: {reason}",
    "probabilistic.samples": "{path}: the number of samples must be a whole number from 1 to {most}, not {found}",
    "probabilistic.seed": "{path}: the seed must be a whole number from 0, not {found}",
    "probabilistic.no_variables": "No datum has a distribution that varies: every sample is the deterministic model",
    "probabilistic.none_formed": "No sample forms a block: {reason}",
    "probabilistic.only_deterministic": "Only in a deterministic analysis",
    "probabilistic.not_probabilistic": "The analysis is not probabilistic",
    "probabilistic.no_result": "{analysis}: there is no probabilistic result of the model",
    # review R01-26, RF-1, RF-2: the samples the processes did not give back, computed in this process
    "processes.unguarded": "The processes of the calculation run again the script that started it ({script}), which "
                           "does not keep its code under «if __name__ == \"__main__\":»: the samples were computed in "
                           "this process, one after another",
    "processes.stopped": "A process of the calculation stopped ({reason}): its samples were computed in this process",
    "probabilistic.cap_and_uncapped": "Give a cap of the factor of safety or ask for none (uncapped), not both",
    "probabilistic.no_sample": "There is no sample {sample}: the samples go from 1 to {samples}",
    "probabilistic.property": "Joint property «{name}» · {what}",
    "probabilistic.point_load": "Point load {number} · magnitude",
    "probabilistic.joint": "Joint {number} · {what}",
    "probabilistic.basal": "Basal joint B{row} · {what}",
    # review R01-31, RF-1, RF-3
    "probabilistic.spacing": "Joint set «{name}» · spacing",
    "probabilistic.bolt": "Bolt property «{name}» · {what}",
    # the persistence analysis and the bench design (spec 013)
    "bench.positive": "{path}: it must be a number greater than 0, not {found}",
    "bench.angle": "{path}: the angle must be greater than 0° and at most {top}°, not {found}",
    "bench.position": "{path}: the position must be from 0 (crest) to 1 (toe), not {found}",
    "bench.cells": "{path}: the number of backbreak cells must be a whole number from 1 to {most}, not {found}",
    "bench.range": "{path}: the maximum angle ({found}°) cannot be less than the minimum ({minimum}°)",
    "bench.threshold": "{path}: the design threshold must be greater than 0 % and at most 100 %, not {found}",
    "bench.swelling": "{path}: the swelling factor must be at least 1, not {found}",
    "bench.blocked_crack": "Not with a tension crack: remove it to use the persistence or the bench design",
    "bench.blocked_basal": "Not with a basal joint: use the wedge shape «wedge» to use the persistence or the bench "
                           "design",
    "bench.only_probabilistic": "Only in a probabilistic analysis",
    "bench.exceeds": "Joints {first} and {second}: the wedge from the sampled point passes the bench width or the "
                     "slope length",
    "bench.short": "Joints {first} and {second}: the wedge needs a longer joint than the one sampled",
    "bench.planar_exceeds": "Joint {joint}: the block from the sampled point passes the bench width",
    "bench.planar_short": "Joint {joint}: the block needs a longer joint than the one sampled",
    "bench.joint_1": "Persistence of joint 1",
    "bench.joint_2": "Persistence of joint 2",
    "bench.trace_1": "Trace length of joint 1",
    "bench.trace_2": "Trace length of joint 2",
    "bench.position_name": "Position of the intersection on the face",
    "bench.no_bench": "{angle}°: the face is not steeper than the inter-ramp angle ({ira}°): no bench",
    "bench.no_result": "{analysis}: there is no bench design in the result of the model",
    "bench.no_angle": "There is no bench face angle {angle}° in the bench design",
    "bench.blocked_scale": "Not with scaled blocks: press «Maximize» in «Analysis > Scale Block…» to use the "
                           "persistence or the bench design",
    # the mode filter and the scaling of the blocks (spec 015)
    "filter.all_excluded": "The mode filter excludes every block",
    # review R01-12, RF-2: the minimum size of the blocks
    "size.all_excluded": "Every block is smaller than the minimum size",
    "filter_size.all_excluded": "The mode filter and the minimum size exclude every block",
    "scale.blocked_persistence": "Not with the persistence analysis or the bench design: turn them off in «Analysis > "
                                 "Persistence Analysis…» to scale the blocks",
    "scale.unknown_failure": "{path}: only the wedge and the planar failure are scaled, not «{found}»",
    "scale.unknown_limit": "{path}: there is no scaling parameter «{found}»",
    # the charts (spec 014)
    "charts.unknown_variable": "{path}: the failure «{analysis}» has no variable «{found}» to plot",
    "charts.range": "{path}: the upper value ({found}) cannot be less than the lower one ({low})",
    "charts.bins": "{path}: the number of intervals must be a whole number from 1 to {most}, not {found}",
    "charts.no_values": "{variable}: no block has a value to plot",
    "charts.only_probabilistic": "{analysis}: the cumulative plot needs a probabilistic result",
    "charts.no_distribution": "{variable} is not a datum sampled with a distribution",
    "charts.not_toppling": "Not in the toppling: its blocks have no backbreak, volume or cells",
    "charts.no_zero_cell": "Only in the charts of occurrence and of cumulative occurrence of the backbreak cells",
    "charts.no_bench_angle": "The bench design has no bench face angle computed",
    # the project summary, the report and the 3D geometry (spec 016, RF-1, RF-12, RF-15)
    "summary.date": "{path}: «{found}» is not a date written 2026-12-31T23:59:00",
    "report.not_written": "{name} cannot be written: {reason}",
    # review R02-25, RF-3: the pictures, the colour and the font of the user
    "report.not_read": "{name} cannot be read: {reason}",
    "report.image_unknown": "{path}: «{name}» is not a PNG or JPEG picture, or it is damaged",
    "report.image_too_big": "{path}: «{name}» is over {most} MB: use a smaller picture",
    "report.no_image": "There is no picture {index} in the report",
    "report.images_apart": "The pictures of the report are added with report_image_add and taken away with "
                           "report_image_delete",
    "report.colour": "{path}: «{found}» is not a colour written #rrggbb",
    "report.font": "{path}: «{found}» is not a name of font",
    "geometry.nothing": "There is no block whose results belong to the model: compute first",
    "geometry.unknown_format": "{path}: the 3D geometry is written as DXF or OBJ, not «{found}»",
    "geometry.unknown_blocks": "{path}: the blocks are «viewed» or «table», not «{found}»",
    # the API (RF-35)
    "api.no_project": "There is no open project «{project_id}»",
    "api.unsaved": "The project has unsaved changes",
    "api.no_path": "The project has never been saved: give a path",
    "api.nothing_to_undo": "There is nothing to undo",
    "api.nothing_to_redo": "There is nothing to redo",
    "api.no_step": "There is no step {index} in the history",
    "api.unknown_operation": "There is no operation «{name}»",
    # the API, the MCP server and the batch calculation (spec 017)
    "api.argument_unknown": "{operation} takes no argument «{argument}»; it takes: {arguments}",
    "api.argument_missing": "{operation} needs the argument «{argument}»",
    "api.internal": "{operation} failed unexpectedly ({kind}): {detail}",
    "api.project_needed": "Say which project: there are {count} open (give project_id)",
    "units.unknown_quantity": "{path}: «{found}» is not a quantity; the quantities are: {allowed}",
    "units.direction": "{path}: «{found}» is not «units» or «internal»",
    "batch.empty": "The queue has no project",
    "batch.no_output": "Give the folder where the results go",
    "batch.output_not_writable": "The results cannot be written in {folder}: {reason}",
    "batch.duplicate": "{name} is already in the queue: it is computed once",
    "batch.not_a_project": "{name} is not a project file (.ogrsb) nor a folder",
    "job.unknown": "There is no job «{job_id}»",
    # spec 019 (C-017, E5): files are read from any folder and written only inside the working folder
    "mcp.outside_workdir": "{path} is outside the working folder {workdir}: files are written only inside it",
}

#: the English types a field.type message names
TYPE_NAMES = {dict: "an object", list: "a list", str: "a text", bool: "true or false", int: "a whole number",
              float: "a number"}


class _Catalogue(Messages):
    """The catalogue of OGR SupraBlock for the core: its messages are :class:`Said` of this module."""

    def say(self, code: str, **fields) -> "Said":
        if code not in self.templates:
            raise KeyError(f"no message «{code}» in the catalogue")
        return Said(code, dict(fields))


#: spec 019: the catalogue as OGR-CoreBlock's automation takes it, with the same dictionary as :data:`MESSAGES`
CATALOGUE = _Catalogue({})
CATALOGUE.templates = MESSAGES


@dataclass(frozen=True)
class Said(_Said):
    """A message: its code and its fields; ``english`` writes it. Of :data:`CATALOGUE` unless another is given, so
    that a message read back from a result (``Said(code, fields)``) is written with this program's templates."""

    catalogue: Messages | None = field(default=CATALOGUE, compare=False, repr=False)


def in_samples(total) -> str:
    """Review R01-23, RF-3: the code of «(in N of M samples)», in the singular for a run of one sample."""

    return "toppling.in_samples_one" if int(total) == 1 else "toppling.in_samples"


def say(code: str, **fields) -> Said:
    """The message ``code`` with its fields; a code outside the catalogue raises ``KeyError``."""

    return CATALOGUE.say(code, **fields)


def said_of(message: Mapping) -> _Said:
    """A message as the API gives it (``Said.as_dict``) back to a message of this catalogue (spec 019)."""

    return _said_of(message, CATALOGUE)


class FieldError(_FieldError):
    """A field of a project (in a file or from the API) that is not valid; ``path`` names it
    (``model.settings.analyses.wedge``)."""

    def __init__(self, code: str, path: str, **fields) -> None:
        super().__init__(say(code, path=path, **fields), path)
