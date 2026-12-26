# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The columns of the table of results, declared once (spec 010, RF-10, RF-13, RF-16, RF-17, RF-25; plan, «Catálogo de
columnas declarado una vez»).

Each failure has its rows (a wedge per pair of joints, a planar block per joint, a toppling joint per joint: specs
004–006) and its columns, in the order of the batch output of the program of reference with the data of specs 004–006
it lacks (decision 6). The table, the details of a block, the filter, the export and their units come from here. A
value is read from the row of the result and, what the result does not keep (the height and angle of the slope, the
unit weight), from the project (:func:`context`). A number is internal (m, m², m³, kN, kPa, kN/m³, degrees); a text
is a :class:`Text`, an English key of the interface and its fields, which the window translates; ``None`` is a value
the row does not have (a sliding direction of a wedge that falls).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping

#: the failures, in the order of the work flow (spec 001)
ANALYSES = ("wedge", "planar", "toppling")
#: the rows of each failure in its result (specs 004–006)
ROWS_KEY = {"wedge": "wedges", "planar": "blocks", "toppling": "orientations"}
#: the quantities of a column: those of OGR-CoreBlock 012 by their key, plus «id» and «text» (no unit)
QUANTITIES = ("id", "text", "length", "area", "volume", "force", "weight", "force_per_length", "stress",
              "unit_weight", "angle", "safety_factor", "scale", "dimensionless", "coordinate")
#: the columns whose values are whole numbers, written without decimals (spec 016, decision 14: «9.00 blocks»; the
#: number of bolts of a block, R02-12)
WHOLE = frozenset({"block_count", "bolt_count"})
#: a value smaller than this, in internal units, is the rest of a sum that is zero (4.3e-14 kN/m was written
#: «0.00000000» because the display never writes a false zero: spec 016, decision 14)
ROUNDING = 1e-9


@dataclass(frozen=True)
class Text:
    """A text of a cell: an English key of ``tr()`` and its fields («Joint {n}», n=3)."""

    key: str
    fields: Mapping[str, Any] = field(default_factory=dict)

    def english(self) -> str:
        return self.key.format(**self.fields)

    def render(self, translate: Callable[[str], str]) -> str:
        return translate(self.key).format(**self.fields)

    def shown(self, translate: Callable[[str], str]) -> str:
        """How the screen and the report write it: as it is exported and filtered, but for a :class:`JointText`."""

        return self.render(translate)


@dataclass(frozen=True)
class JointText(Text):
    """A joint of a block (review R02-21, RF-1): its value, which the filters and the exports read, is its number in the
    project («Joint 83»); with several joint sets it is shown by its set and its number in it («Set 4: Joint 44»)."""

    set_key: str = ""
    set_fields: Mapping[str, Any] = field(default_factory=dict)

    def shown(self, translate: Callable[[str], str]) -> str:
        return translate(self.set_key).format(**self.set_fields) if self.set_key else self.render(translate)


@dataclass(frozen=True)
class Texts(Text):
    """Several texts in one cell, one after the other with «; » (the bolts of a toppling block, R02-03, RF-2)."""

    parts: tuple[Text, ...] = ()

    def english(self) -> str:
        return "; ".join(part.english() for part in self.parts)

    def render(self, translate: Callable[[str], str]) -> str:
        return "; ".join(part.render(translate) for part in self.parts)


@dataclass(frozen=True)
class Literal(Text):
    """A text of the user (the name of a bolt property), written as it is in every language (R02-12, RF-1)."""

    def english(self) -> str:
        return self.key

    def render(self, translate: Callable[[str], str]) -> str:
        return self.key


@dataclass(frozen=True)
class Column:
    """``key`` (stable: files, filters and the API name it), ``title`` (English, a key of ``tr()``; the unit is added
    by whoever shows it), ``quantity`` (one of :data:`QUANTITIES`), whether it is shown ``default``, ``read``
    (row, context) → value, and ``note``: what the value includes when its title does not say it (English, a key of
    ``tr()``; review R01-27, RF-3), empty for most."""

    key: str
    title: str
    quantity: str
    read: Callable[[Mapping, Mapping], Any]
    default: bool = False
    note: str = ""

    @property
    def numeric(self) -> bool:
        return self.quantity not in ("text",)


class HeldInfinity(float):
    """The infinite factor of safety of a block held by its active bolts (review R01-05, RF-1): ∞ in every comparison,
    sort and filter, as a stable block, but written «∞ (stable by support)»."""

    def __new__(cls):
        return super().__new__(cls, math.inf)


#: the value of the factor of safety of every held block
HELD = HeldInfinity()
#: how a cell writes it (a key of ``tr()``), where a stable block is «∞ (stable)»
HELD_TEXT = "∞ (stable by support)"


def _fs(row, _context):
    """The factor of safety of a row; that of a block held by its bolts, :data:`HELD` (review R01-05, RF-1)."""

    return HELD if row.get("held_by_support") else row.get("fs")


def _get(*path: str) -> Callable[[Mapping, Mapping], Any]:
    def read(row, _context):
        value: Any = row
        for key in path:
            if value is None:
                return None
            value = value.get(key)
        return value
    return read


def _context(key: str) -> Callable[[Mapping, Mapping], Any]:
    """A datum the columns read from the project; a block of a probabilistic sample brings that of its sample (spec
    012, decision 11)."""

    return lambda row, context: (row.get("context") or context).get(key)


def _face(role: str, key: str) -> Callable[[Mapping, Mapping], Any]:
    """A datum of the joint face of a wedge with ``role``; 0 when the wedge has no such face (a tetrahedral wedge has no
    basal joint: the batch output of the reference writes 0)."""

    def read(row, _context):
        for face in row.get("faces", ()):
            if face.get("role") == role:
                return face.get(key)
        return 0.0
    return read


#: a joint by its set and its number in it, with several sets (review R02-21, RF-1; keys of ``tr()``)
JOINT_OF_SET = "{set}: Joint {number}"
TOPPLING_ROW_OF_SET = "{set}: Joint {joint} (ID {id})"
#: the number in the project of a joint shown with its set, for the tip of its cell and of its detail
JOINT_NUMBER_NOTE = "{joint} in the list of joints of the project"


def _joint_number(row: Mapping, role: str):
    """The number in the project of the joint of a row with ``role`` («joint» in the planar and the toppling)."""

    if role == "joint":
        return row.get("joint")
    joints = row.get("joints", ())
    index = 0 if role == "joint_1" else 1
    return joints[index] if len(joints) > index else None


def _set_of(context: Mapping | None, number) -> tuple[str, int] | None:
    """(name of the set, number in it) of a joint; from the project, never from the row: a set may be renamed without
    computing again."""

    return ((context or {}).get("joint_sets") or {}).get(number)


def joint_text(number, context: Mapping | None = None) -> JointText:
    """The joint ``number`` of the project: with its set when ``context`` (:func:`context`) has several."""

    found = _set_of(context, number) if (context or {}).get("several_sets") else None
    if found is None:
        return JointText("Joint {number}", {"number": number})
    return JointText("Joint {number}", {"number": number}, JOINT_OF_SET, {"set": found[0], "number": found[1]})


def _joint_text(row, context, role: str):
    if role == "basal":
        return None if row.get("basal") is None else Text("Basal joint {number}", {"number": row["basal"]})
    number = _joint_number(row, role)
    return None if number is None else joint_text(number, context)


#: the shapes of a wedge with a basal joint (R03-03, RF-2), by the ``form`` of its row
FORM_NAMES = {"joints": "Joints 1 and 2 only", "meet": "Joints 1 and 2 meet", "apart": "Joints 1 and 2 do not meet",
              "socket": "Socket wedge", "one_joint": "One joint and the basal joint"}
BLOCK_CODE_NOTE = ("The side of joint 1, joint 2 and the basal joint on which the block is: 0 above, 1 below. Several codes "
                   "give the same wedge when a joint is no face of it")
#: the columns that say which of the wedges of a pair a row is, shown by themselves with a basal joint
BASAL_KEYS = ("basal_joint", "block_code", "block_shape")


def _block_code(row, _context):
    """The codes of a wedge with a basal joint, a digit per joint (0 above it, 1 below: Goodman and Shi 1985)."""

    found = sorted({code for _basal, code in row.get("block_codes") or ()})
    return Literal(" / ".join(f"{code:03b}" for code in found)) if found else None


def _block_shape(row, _context):
    return Text(FORM_NAMES[row["form"]]) if row.get("block_codes") and row.get("form") else None


def _joint_set(role: str) -> Callable[[Mapping, Mapping], Any]:
    """The name of the set of a joint (review R02-21, RF-1b), a text of the user."""

    def read(row, context):
        found = _set_of(context, _joint_number(row, role))
        return None if found is None else Literal(found[0])
    return read


def _joint_in_set(role: str) -> Callable[[Mapping, Mapping], Any]:
    """The number of a joint in its set, from 1 (review R02-21, RF-1b)."""

    def read(row, context):
        found = _set_of(context, _joint_number(row, role))
        return None if found is None else found[1]
    return read


#: the columns with the set of a joint and its number in it, after those of the joint they are of: an export of the
#: columns in view adds them with several sets, and the details do not repeat them (review R02-21, RF-1b)
SET_COLUMNS = {"joint_1": ("joint_1_set", "joint_1_in_set"), "joint_2": ("joint_2_set", "joint_2_in_set"),
               "joint": ("joint_set", "joint_in_set")}


#: review R01-27, RF-3: the shear strength of a face is that of the strength model of its joint plus the waviness term
#: σn·tan i (Miller 1988; OGR-CoreBlock 005 adds it to any model), divided by the factors of the standard (OGR-CoreBlock
#: 009): the one that enters the equilibrium. The reference programs write it without the waviness
STRENGTH_NOTE = ("The shear strength of the joint model plus the waviness term σn·tan i, with the design values of the "
                 "standard, if any")


def _single_joint(row, context):
    return joint_text(row["joint"], context)


#: review R01-27, RF-1: a row of the toppling is a joint, named by its number in the table of joints with the ID of its
#: row beside it (in a probabilistic result several rows are the same joint in different samples); a key of ``tr()``
TOPPLING_ROW = "Joint {joint} (ID {id})"


def toppling_row_name(row: Mapping, context: Mapping | None = None) -> JointText:
    """The name of a row of the toppling, «Joint 17 (ID 3)» (review R01-27, RF-1); with several sets in ``context``, it
    is shown «Set 2: Joint 5 (ID 3)» (review R02-21, RF-1)."""

    fields = {"joint": row["joint"], "id": row["id"]}
    found = _set_of(context, row["joint"]) if (context or {}).get("several_sets") else None
    if found is None:
        return JointText(TOPPLING_ROW, fields)
    return JointText(TOPPLING_ROW, fields, TOPPLING_ROW_OF_SET, {"set": found[0], "joint": found[1], "id": row["id"]})


#: the parameter of the scaling of the user that governs a block (spec 015, RF-15), by its key: the text of the column
#: «Scaled By» (keys of ``tr()``)
SCALING_NAMES = {
    "trace_length.joint_1": "Trace length (joint 1)", "trace_length.joint_2": "Trace length (joint 2)",
    "trace_length.tension_crack": "Trace length (tension crack)", "trace_length.basal": "Trace length (basal joint)",
    "persistence.joint_1": "Maximum persistence (joint 1)", "persistence.joint_2": "Maximum persistence (joint 2)",
    "persistence.tension_crack": "Maximum persistence (tension crack)",
    "persistence.basal": "Maximum persistence (basal joint)", "persistence.joint": "Maximum persistence (failure plane)",
    "volume": "Volume", "weight": "Weight",
}


def _scaling_by(row, _context):
    key = row.get("scaling_by")
    return Text(SCALING_NAMES[key]) if key in SCALING_NAMES else None


#: R02-12, RF-2: what the trace and the weight of the shotcrete are (keys of ``tr()``)
SHOTCRETE_TRACE_NOTE = "The traces of the joints of the block on the slope face (only the sliding plane in a planar block)"
SHOTCRETE_WEIGHT_NOTE = "Added to the weight of the block in the equilibrium; not in «Weight», which is the rock's"
#: R02-12: the keys of the columns of the bolts and of the shotcrete of a wedge or a planar block
BOLT_KEYS = ("bolt_count", "bolt_force_active", "bolt_force_passive")
SHOTCRETE_KEYS = ("face_trace_joint_1", "face_trace_joint_2", "shotcrete_traces", "shotcrete_force",
                  "shotcrete_weight")


def _bolt_count(row, _context):
    """How many bolts act on a block (R02-12, RF-1): those of its list, or the count kept when its list was not
    (more than 5000 bolts in the blocks of a failure, spec 009)."""

    support = row.get("support")
    if support is None:
        return None
    return support.get("bolt_count", len(support.get("bolts") or ()))


def _norm(*path: str) -> Callable[[Mapping, Mapping], Any]:
    """The modulus of a vector of the row (kN), None if the row has not got it."""

    found = _get(*path)

    def read(row, context):
        vector = found(row, context)
        return None if vector is None else math.sqrt(sum(float(v) ** 2 for v in vector))
    return read


def _face_trace(role: str) -> Callable[[Mapping, Mapping], Any]:
    """The trace on the slope face of the joint face of a wedge with ``role`` (R02-12, RF-2); None in a result of
    before R02-12, 0 without that face."""

    def read(row, _context):
        for face in row.get("faces", ()):
            if face.get("role") == role:
                return face.get("face_trace")
        return 0.0
    return read


def _support_columns(analysis: str) -> tuple[Column, ...]:
    """The support of a wedge or a planar block (R02-12, RF-1, RF-2; what spec 009 keeps in its result); the wedge
    gives the trace of each joint on the slope face, as the help of the program of reference names them."""

    c = Column
    traces = (c("face_trace_joint_1", "Trace on the Slope Face (Joint 1)", "length", _face_trace("joint_1")),
              c("face_trace_joint_2", "Trace on the Slope Face (Joint 2)", "length", _face_trace("joint_2"))) \
        if analysis == "wedge" else ()
    return (
        c("bolt_count", "Number of Bolts", "dimensionless", _bolt_count),
        c("bolt_force_active", "Active Bolt Force", "force", _norm("support", "active")),
        c("bolt_force_passive", "Passive Bolt Force", "force", _norm("support", "passive")),
    ) + traces + (
        c("shotcrete_traces", "Shotcrete Trace Length", "length", _get("support", "shotcrete", "traces"),
          note=SHOTCRETE_TRACE_NOTE),
        c("shotcrete_force", "Shotcrete Force", "force", _norm("support", "shotcrete", "force")),
        c("shotcrete_weight", "Shotcrete Weight", "weight", _get("support", "shotcrete", "weight"),
          note=SHOTCRETE_WEIGHT_NOTE),
    )


def _wedge_columns() -> tuple[Column, ...]:
    c = Column
    columns = [
        c("id", "ID", "id", _get("id"), True),
        c("fs", "Factor of Safety", "safety_factor", _fs, True),
        c("volume", "Wedge Volume", "volume", _get("volume"), True),
        c("weight", "Wedge Weight", "weight", _get("weight"), True),
        c("height", "Wedge Height", "length", _get("height")),
        c("area_joint_1", "Area (Joint 1)", "area", _face("joint_1", "area")),
        c("area_joint_2", "Area (Joint 2)", "area", _face("joint_2", "area")),
        c("area_basal", "Area (Basal Joint)", "area", _face("basal", "area")),
        c("area_face", "Area (Slope Face)", "area", _get("areas", "face")),
        c("area_upper_face", "Area (Upper Face)", "area", _get("areas", "upper_face")),
        c("area_tension_crack", "Area (Tension Crack)", "area", _get("areas", "tension_crack")),
        c("slope_height", "Slope Height", "length", _context("slope_height")),
        c("slope_angle", "Slope Angle", "angle", _context("slope_angle")),
        c("unit_weight", "Unit Weight", "unit_weight", _context("unit_weight")),
        c("bench_width", "Bench Width", "length", _get("bench_width")),
        c("backbreak", "Backbreak Distance", "length", _get("backbreak")),
        c("force_joint_1", "Normal Force (Joint 1)", "force", _face("joint_1", "normal_force")),
        c("force_joint_2", "Normal Force (Joint 2)", "force", _face("joint_2", "normal_force")),
        c("force_basal", "Normal Force (Basal Joint)", "force", _face("basal", "normal_force")),
        c("stress_joint_1", "Normal Stress (Joint 1)", "stress", _face("joint_1", "normal_stress")),
        c("stress_joint_2", "Normal Stress (Joint 2)", "stress", _face("joint_2", "normal_stress")),
        c("stress_basal", "Normal Stress (Basal Joint)", "stress", _face("basal", "normal_stress")),
        c("strength_joint_1", "Shear Strength (Joint 1)", "stress", _face("joint_1", "shear_strength"),
          note=STRENGTH_NOTE),
        c("strength_joint_2", "Shear Strength (Joint 2)", "stress", _face("joint_2", "shear_strength"),
          note=STRENGTH_NOTE),
        c("strength_basal", "Shear Strength (Basal Joint)", "stress", _face("basal", "shear_strength"),
          note=STRENGTH_NOTE),
        c("driving_force", "Driving Force", "force", _get("driving_force"), True),
        c("resisting_force", "Resisting Force", "force", _get("resisting_force"), True),
        c("required_pressure", "Required Support Pressure", "stress", _get("required_pressure"), True),
        c("sliding_plunge", "Sliding Direction (Plunge)", "angle", _get("sliding", "plunge")),
        c("sliding_trend", "Sliding Direction (Trend)", "angle", _get("sliding", "trend")),
        c("intersection_plunge", "Line of Intersection (Plunge)", "angle", _get("intersection", "plunge")),
        c("intersection_trend", "Line of Intersection (Trend)", "angle", _get("intersection", "trend")),
        c("intersection_length", "Line of Intersection (Length)", "length", _get("intersection", "length")),
        c("trace_joint_1", "Trace Length (Joint 1)", "length", _face("joint_1", "trace_length")),
        c("trace_joint_2", "Trace Length (Joint 2)", "length", _face("joint_2", "trace_length")),
        c("persistence_joint_1", "Persistence (Joint 1)", "length", _face("joint_1", "persistence")),
        c("persistence_joint_2", "Persistence (Joint 2)", "length", _face("joint_2", "persistence")),
        c("angle_face_j1_j2", "Intersection Angle Slope Face (J1/J2)", "angle", _get("angles", "face_j1_j2")),
        c("angle_upper_j1_j2", "Intersection Angle Upper Face (J1/J2)", "angle", _get("angles", "upper_j1_j2")),
        c("angle_face_j1_crest", "Intersection Angle Slope Face (J1/Crest)", "angle", _get("angles", "face_j1_crest")),
        c("angle_upper_j1_crest", "Intersection Angle Upper Face (J1/Crest)", "angle",
          _get("angles", "upper_j1_crest")),
        c("angle_face_j2_crest", "Intersection Angle Slope Face (J2/Crest)", "angle", _get("angles", "face_j2_crest")),
        c("angle_upper_j2_crest", "Intersection Angle Upper Face (J2/Crest)", "angle",
          _get("angles", "upper_j2_crest")),
        c("joint_1", "Joint 1", "text", lambda r, x: _joint_text(r, x, "joint_1"), True),
        c("joint_2", "Joint 2", "text", lambda r, x: _joint_text(r, x, "joint_2"), True),
        c("basal_joint", "Basal Joint", "text", lambda r, x: _joint_text(r, x, "basal")),
        c("block_code", "Block Code", "text", _block_code, note=BLOCK_CODE_NOTE),  # R03-03, RF-2
        c("block_shape", "Block Shape", "text", _block_shape),
        c("joint_1_set", "Joint 1 Set", "text", _joint_set("joint_1")),  # review R02-21, RF-1b
        c("joint_1_in_set", "Joint 1 Number in Set", "id", _joint_in_set("joint_1")),
        c("joint_2_set", "Joint 2 Set", "text", _joint_set("joint_2")),
        c("joint_2_in_set", "Joint 2 Number in Set", "id", _joint_in_set("joint_2")),
        c("scale", "Scale Factor", "scale", _get("scale")),
        # spec 015, RF-8, RF-15: the scaling of the user and the trace and persistence of the crack
        c("scaling_factor", "Block Scaling Factor", "scale", _get("scaling")),
        c("scaling_by", "Scaled By", "text", _scaling_by),
        c("trace_basal", "Trace Length (Basal Joint)", "length", _face("basal", "trace_length")),
        c("persistence_basal", "Persistence (Basal Joint)", "length", _face("basal", "persistence")),
        c("trace_tension_crack", "Trace Length (Tension Crack)", "length", _get("crack_trace")),
        c("persistence_tension_crack", "Persistence (Tension Crack)", "length", _get("crack_persistence")),
    ]
    return tuple(columns) + _support_columns("wedge")  # R02-12


def _planar_columns() -> tuple[Column, ...]:
    c = Column
    return (
        c("id", "ID", "id", _get("id"), True),
        c("fs", "Factor of Safety", "safety_factor", _fs, True),
        c("volume", "Block Volume", "volume", _get("volume"), True),
        c("weight", "Block Weight", "weight", _get("weight")),
        c("height", "Block Height", "length", _get("height"), True),
        c("slope_height", "Slope Height", "length", _get("slope_height")),
        c("area_joint", "Area (Failure Plane)", "area", _get("areas", "joint")),
        c("area_face", "Area (Slope Face)", "area", _get("areas", "face")),
        c("area_upper_face", "Area (Upper Face)", "area", _get("areas", "upper_face")),
        c("area_tension_crack", "Area (Tension Crack)", "area", _get("areas", "tension_crack")),
        c("unit_weight", "Unit Weight", "unit_weight", _get("unit_weight")),
        c("slope_angle", "Slope Angle", "angle", _get("angles", "face")),
        c("plane_angle", "Failure Plane Angle", "angle", _get("angles", "plane")),
        c("upper_angle", "Upper Face Angle", "angle", _get("angles", "upper_face")),
        c("crack_angle", "Tension Crack Angle", "angle", _get("angles", "tension_crack")),
        c("sliding_trend", "Sliding Direction (Trend)", "angle", _get("sliding", "trend")),
        c("sliding_plunge", "Sliding Direction (Plunge)", "angle", _get("sliding", "plunge")),
        c("waviness", "Waviness", "angle", _get("waviness")),
        c("bench_width", "Bench Width", "length", _get("bench_width")),
        c("backbreak", "Backbreak Distance", "length", _get("backbreak")),
        c("plane_length", "Failure Plane Length", "length", _get("plane_length")),
        c("slope_length", "Slope Length", "length", _get("slope_length")),
        c("crack_length", "Tension Crack Length", "length", _get("crack_length")),
        c("normal_force", "Normal Force", "force", _get("normal_force")),
        c("normal_stress", "Normal Stress", "stress", _get("normal_stress")),
        c("shear_strength", "Shear Strength", "stress", _get("shear_strength"), note=STRENGTH_NOTE),
        c("driving_force", "Driving Force", "force", _get("driving_force"), True),
        c("resisting_force", "Resisting Force", "force", _get("resisting_force"), True),
        c("required_pressure", "Required Support Pressure", "stress", _get("required_pressure"), True),
        c("joint", "Joint", "text", _single_joint, True),
        c("joint_set", "Joint Set", "text", _joint_set("joint")),  # review R02-21, RF-1b
        c("joint_in_set", "Joint Number in Set", "id", _joint_in_set("joint")),
        c("scale", "Scale Factor", "scale", _get("scale")),
        # spec 015, RF-15: the scaling of the user
        c("scaling_factor", "Block Scaling Factor", "scale", _get("scaling")),
        c("scaling_by", "Scaled By", "text", _scaling_by),
    ) + _support_columns("planar")  # R02-12


def _toppling_columns() -> tuple[Column, ...]:
    c = Column
    return (
        c("id", "ID", "id", _get("id"), True),
        c("fs", "Factor of Safety", "safety_factor", _get("fs"), True),
        c("volume_sliding", "Sliding Block Volume", "volume", _get("volumes", "sliding")),
        c("volume_toppling", "Toppling Block Volume", "volume", _get("volumes", "toppling")),
        c("volume_stable", "Stable Block Volume", "volume", _get("volumes", "stable")),
        # spec 018, RF-13: the columns of the block flexure toppling
        c("volume_flexural", "Flexural Bending Block Volume", "volume", _get("volumes", "flexural")),
        c("volume_shearing", "Shearing Block Volume", "volume", _get("volumes", "shearing")),
        c("volume_failing", "Failing Block Volume", "volume", _get("volumes", "failing")),
        c("volume", "Block Volume", "volume", _get("volumes", "total")),
        c("weight_failing", "Failing Block Weight", "weight", _get("weights", "failing")),
        c("weight", "Block Weight", "weight", _get("weights", "total")),
        c("slope_height", "Slope Height", "length", _get("slope_height")),
        c("slope_angle", "Slope Angle", "angle", _get("angles", "face")),
        c("unit_weight", "Unit Weight", "unit_weight", _get("unit_weight")),
        c("overall_base", "Overall Base Inclination", "angle", _get("angles", "overall_base")),
        c("base_angle", "Block Base Angle", "angle", _get("angles", "base")),
        c("joint_dip", "Joint Dip", "angle", _get("joint_dip")),
        c("spacing", "Block Spacing", "length", _get("spacing")),
        c("block_count", "Number of Blocks", "dimensionless", _get("block_count")),
        c("joint", "Joint", "text", _single_joint, True),
        c("joint_set", "Joint Set", "text", _joint_set("joint")),  # review R02-21, RF-1b
        c("joint_in_set", "Joint Number in Set", "id", _joint_in_set("joint")),
    )


_TYPES = {"toe": "Toe", "group": "Group", "individual": "Individual"}
_MODES = {"stable": "Stable", "toppling": "Toppling", "sliding": "Sliding", "flexural": "Flexural bending",
          "shearing": "Shearing"}


def mode_name(mode: str) -> str:
    """The English name of the mode of a toppling block, as the column «Mode» writes it (a text of the interface)."""

    return _MODES.get(mode, mode)
#: the kinds of block of the block flexure toppling (spec 018, RF-11)
_KINDS = {"block": "Block", "flexural": "Flexural column"}


#: the bolts a toppling block takes (R02-03, RF-2): the rows of a pattern from the crest, a spot bolt; «end» for the
#: end of a bolt that acts as a couple (spec 009, RF-14)
BOLT_TEXTS = {("pattern", "head", 1): "Pattern {number}: row {rows}", ("pattern", "head", 2): "Pattern {number}: rows {rows}",
              ("pattern", "end", 1): "Pattern {number}: end of row {rows}",
              ("pattern", "end", 2): "Pattern {number}: ends of rows {rows}",
              ("spot_bolt", "head", 1): "Spot bolt {number}", ("spot_bolt", "end", 1): "Spot bolt {number}: end"}


def _bolt_force(row, _context):
    """The resultant of the forces of the bolts on a toppling block, kN/m (R02-03, RF-2); 0 without any."""

    fx = sum(f["force"][0] for f in row.get("bolt_forces", ()))
    fz = sum(f["force"][1] for f in row.get("bolt_forces", ()))
    return math.hypot(fx, fz)


def _bolts(row, _context):
    """Which bolts act on a toppling block (R02-03, RF-2): the rows of each pattern, each spot bolt; None without
    any. A result of before R02-03 has no rows: its patterns are named without them."""

    found: dict[tuple[str, int, str], list[int]] = {}
    for force in row.get("bolt_forces", ()):
        kind, _, number = force["source"].partition(":")
        found.setdefault((kind, int(number), force.get("end", "head")), []).append(int(force.get("row") or 0))
    parts = []
    for (kind, number, end), rows in sorted(found.items(), key=lambda item: (item[0][0] != "pattern", item[0][1],
                                                                             item[0][2] != "head")):
        rows = sorted({r for r in rows if r > 0})
        if kind == "pattern" and not rows:
            parts.append(Text("Pattern {number}", {"number": number}))
        elif kind == "pattern":
            parts.append(Text(BOLT_TEXTS[(kind, end, min(len(rows), 2))],
                              {"number": number, "rows": ", ".join(str(r) for r in rows)}))
        else:
            parts.append(Text(BOLT_TEXTS[(kind, end, 1)], {"number": number}))
    return Texts("", parts=tuple(parts)) if parts else None


#: what the normal force on the base of a toppling block and its water forces are (R02-07, RF-2, RF-2b; keys of ``tr()``)
BASE_NORMAL_NOTE = "The effective normal force: the water force on the base is already taken off"
WATER_BASE_NOTE = "The push of the water under the block, which lifts it off its base"
WATER_REAR_NOTE = "The push of the water on the side of the block towards the rock mass, which drives it downslope"
WATER_FRONT_NOTE = "The push of the water on the side of the block towards the slope face, which holds it back"
WATER_TOP_NOTE = "The push of the ponded water on the top of the block"


def _water_force(face: str) -> Callable[[Mapping, Mapping], Any]:
    """The water force on a face of a toppling block, kN/m (R02-07, RF-2): the one of its equilibrium (spec 007, RF-25),
    which always pushes against the face; 0 when the face is dry."""

    def read(row, _context):
        return math.fsum(math.hypot(*f["force"]) for f in row.get("water_forces", ()) if f["face"] == face)
    return read


#: which face each force between the blocks is of, in the notation of Goodman and Bray (1976) (R02-24, RF-1b; keys of
#: ``tr()``)
LOWER_FORCE_NOTE = "Pn-1: the force this block passes to the one below"
LOWER_SHEAR_NOTE = "Qn-1: the shear on the joint with the block below"
UPPER_FORCE_NOTE = "Pn: the force the block above passes to this one; zero when the block above is stable or there is none"
UPPER_SHEAR_NOTE = "Qn: the shear on the joint with the block above"
UPPER_PART_NOTE = "The part of Pn of this mode: Pn is the largest of them; zero when the block above is stable"
THRUST_NOTE = "The height over the base of this block at which the force from the block above (Pn) acts"


def toppling_block_rows(blocks: list[Mapping]) -> list[Mapping]:
    """The blocks of a toppling joint, from the toe, each with the one that leans on it in ``above`` (R02-24, RF-1): the
    next one when it is of the inside of a group, None when it is the toe of another group or stands alone. It is read,
    not kept in the result."""

    out = []
    for block, following in zip(blocks, [*blocks[1:], None]):
        leans = following is not None and following["type"] == "group"
        out.append({**block, "above": following if leans else None})
    return out


def _from_above(key: str) -> Callable[[Mapping, Mapping], Any]:
    """The force ``key`` of the block above, kN/m (Goodman and Bray 1976: Pn and Qn are the Pn-1 and the Qn-1 of the next
    block). A stable block passes no force, whatever it needs. None for the needs the kind of the block above has not
    (the flexure of a block, the toppling of a column)."""

    flexure_only = key in ("flexural_force", "shearing_force")

    def read(row, _context):
        above = row.get("above")
        if above is None:
            return None if flexure_only and not row.get("column") else 0.0
        found = above.get(key)
        if found is None or key in ("normal_force", "joint_shear"):
            return found
        return found if above["normal_force"] > 0.0 else 0.0
    return read


def _toppling_block_columns() -> tuple[Column, ...]:
    c = Column
    return (
        c("index", "Block", "id", _get("index"), True),
        c("type", "Type", "text", lambda r, _x: Text(_TYPES.get(r["type"], r["type"])), True),
        c("height", "Block Height", "length", _get("height"), True),
        c("area", "Block Area", "area", _get("area"), True),
        c("weight", "Block Weight", "force_per_length", _get("weight"), True),
        c("fs", "Factor of Safety", "safety_factor", _get("fs"), True),
        c("mode", "Mode", "text", lambda r, _x: Text(_MODES.get(r["mode"], r["mode"])), True),
        c("toppling_force", "Force to Prevent Toppling", "force_per_length", _get("toppling_force"), True),
        c("sliding_force", "Force to Prevent Sliding", "force_per_length", _get("sliding_force"), True),
        # spec 018, RF-13: the kind of block and the needs of a column of the block flexure toppling
        c("column", "Kind of Block", "text", lambda r, _x: Text(_KINDS[r["column"]]) if r.get("column") else None),
        c("flexural_force", "Force to Prevent Flexure", "force_per_length", _get("flexural_force")),
        c("shearing_force", "Force to Prevent Shearing", "force_per_length", _get("shearing_force")),
        c("normal_force", "Transmitted Force", "force_per_length", _get("normal_force"), True, note=LOWER_FORCE_NOTE),
        c("joint_shear", "Shear on the Joint", "force_per_length", _get("joint_shear"), True, note=LOWER_SHEAR_NOTE),
        # R02-24, RF-1: the same on the upper face, read from the block above
        c("above_toppling", "Force from Above (Toppling)", "force_per_length", _from_above("toppling_force"), True,
          note=UPPER_PART_NOTE),
        c("above_sliding", "Force from Above (Sliding)", "force_per_length", _from_above("sliding_force"), True,
          note=UPPER_PART_NOTE),
        c("above_flexural", "Force from Above (Flexure)", "force_per_length", _from_above("flexural_force"),
          note=UPPER_PART_NOTE),
        c("above_shearing", "Force from Above (Shearing)", "force_per_length", _from_above("shearing_force"),
          note=UPPER_PART_NOTE),
        c("above_force", "Force from the Block Above", "force_per_length", _from_above("normal_force"), True,
          note=UPPER_FORCE_NOTE),
        c("above_shear", "Shear on the Joint Above", "force_per_length", _from_above("joint_shear"), True,
          note=UPPER_SHEAR_NOTE),
        c("thrust_height", "Height of the Thrust", "length", _get("thrust_height"), True, note=THRUST_NOTE),
        c("thrust_ratio", "Relative Height of the Thrust", "dimensionless", _get("thrust_ratio"), True),
        c("base_normal", "Normal Force on the Base", "force_per_length", _get("base_normal"), True,
          note=BASE_NORMAL_NOTE),
        c("base_shear", "Shear Force on the Base", "force_per_length", _get("base_shear"), True),
        c("base_tension", "Tension at the Base", "text",
          lambda r, _x: Text("Yes" if r.get("base_tension") else "No"), True),
        # R02-07, RF-2: the water forces of the equilibrium of the block, face by face
        c("water_base", "Water Force on the Base", "force_per_length", _water_force("base"), True, note=WATER_BASE_NOTE),
        c("water_rear", "Water Force on the Rear Face", "force_per_length", _water_force("rear"), True,
          note=WATER_REAR_NOTE),
        c("water_front", "Water Force on the Front Face", "force_per_length", _water_force("front"), True,
          note=WATER_FRONT_NOTE),
        c("water_top", "Water Force on the Top", "force_per_length", _water_force("top"), True, note=WATER_TOP_NOTE),
        # R02-03, RF-2: the force of the bolts on the block and the rows and spot bolts it comes from
        c("bolt_force", "Bolt Force", "force_per_length", _bolt_force, True),
        c("bolts", "Bolts", "text", _bolts, True),
    )


#: R02-12, RF-1: the names of the failure modes of a bolt (spec 009, RF-19; keys of ``tr()``, those of the legend)
BOLT_FAILURES = {"pullout": "Pull-out", "tensile": "Tensile", "compression": "Compression", "stripping": "Stripping",
                 "shear": "Shear", "simple_force": "Simple force", "user_defined": "User-defined", "": "No failure"}
#: … whether it is active (its force in the active sum) or passive, and its deformation mode (Windsor 1996)
BOLT_KINDS = {True: "Active bolt", False: "Passive bolt"}
DEFORMATION_TEXT = "Mode {mode}"
#: what the force against the sliding is (a key of ``tr()``)
AGAINST_NOTE = ("The component of the force of the bolt along the direction of sliding of the block, positive when it "
                "holds the block back; none when the block does not slide")


def sliding_vector(row: Mapping) -> tuple[float, float, float] | None:
    """The unit direction of sliding ŝ of a wedge or a planar block (x east, y north, z up) from its trend and plunge,
    None when it has none (stable, held by its bolts, falling without a direction)."""

    sliding = row.get("sliding") or {}
    trend, plunge = sliding.get("trend"), sliding.get("plunge")
    if trend is None or plunge is None or not (math.isfinite(trend) and math.isfinite(plunge)):
        return None
    t, p = math.radians(trend), math.radians(plunge)
    return (math.sin(t) * math.cos(p), math.cos(t) * math.cos(p), -math.sin(p))


def block_bolt_rows(row: Mapping) -> list[dict]:
    """The bolts that act on a wedge or a planar block (R02-12, RF-1), numbered from 1 in the order of its result."""

    return [{**bolt, "number": i} for i, bolt in enumerate((row.get("support") or {}).get("bolts") or (), start=1)]


def block_bolt_context(row: Mapping, support: Mapping | None) -> dict:
    """What the columns of the bolts of a block read from outside each bolt: the names of the bolt properties of the
    support the result was computed with (``support``, as the file writes it) and the direction of sliding of the
    block."""

    names = {p["key"]: p["name"] for p in (support or {}).get("bolt_properties", ())}
    return {"property_names": names, "sliding": sliding_vector(row)}


def _bolt_source(row, _context):
    kind, _, number = str(row.get("source", "")).partition(":")
    if not number:
        return None
    return Text("Pattern {number}" if kind == "pattern" else "Spot bolt {number}", {"number": int(number)})


def _bolt_property(row, context):
    key = row.get("property")
    return None if key is None else Literal((context.get("property_names") or {}).get(key, key))


def _efficiency(row, _context):
    found = row.get("efficiency")
    return None if found is None or not math.isfinite(found) else found


def _against(row, context):
    """−F · ŝ, kN: the force of the bolt that holds the block back along its sliding (R02-12, RF-1)."""

    s = context.get("sliding")
    force = row.get("force")
    if s is None or force is None:
        return None
    return -sum(float(f) * v for f, v in zip(force, s))


def _block_bolt_columns() -> tuple[Column, ...]:
    c = Column
    return (
        c("number", "Bolt", "id", _get("number"), True),
        c("source", "Source", "text", _bolt_source, True),
        c("property", "Bolt Property", "text", _bolt_property, True),
        c("kind", "Type", "text", lambda r, _x: Text(BOLT_KINDS[bool(r.get("active"))]), True),
        c("deformation", "Deformation Mode", "text",
          lambda r, _x: Text(DEFORMATION_TEXT, {"mode": r["deformation"]}) if r.get("deformation") else None, True),
        c("failure", "Failure Mode", "text",
          lambda r, _x: Text(BOLT_FAILURES.get(r.get("failure", ""), r.get("failure", ""))), True),
        c("inside", "Length in the Block", "length", _get("inside"), True),
        c("anchored", "Anchored Length", "length", _get("anchored"), True),
        c("capacity", "Capacity", "force", _get("capacity"), True),
        c("efficiency", "Efficiency", "dimensionless", _efficiency, True),
        c("force", "Force", "force", _get("magnitude"), True),
        c("against", "Force Against the Sliding", "force", _against, True, note=AGAINST_NOTE),
    )


#: failure → its columns, in their order (RF-10); «toppling_blocks»: the details of the toppling blocks (RF-25);
#: «block_bolts»: the bolts of a wedge or a planar block (R02-12, RF-1)
COLUMNS: dict[str, tuple[Column, ...]] = {"wedge": _wedge_columns(), "planar": _planar_columns(),
                                          "toppling": _toppling_columns(),
                                          "toppling_blocks": _toppling_block_columns(),
                                          "block_bolts": _block_bolt_columns()}


#: the title of the column of the number of the sample (spec 012; a key of ``tr()``)
SAMPLE_TITLE = "Sample"


def probabilistic_columns(data: Mapping | None, translate: Callable[[str], str] = lambda text: text) \
        -> tuple[Column, ...]:
    """The columns a probabilistic result adds to its table (spec 012, RF-16): the number of the sample and a column per
    variable sampled, its title the name of the variable in the language of ``translate``. None for a deterministic
    result. They are not kept with the columns chosen (spec 010): they come with the result."""

    found = (data or {}).get("probabilistic")
    if not found:
        return ()
    from ogr_suprablock.core.messages import Said, Term

    out = [Column("sample", SAMPLE_TITLE, "id", _get("sample"), True)]
    for variable in found["variables"]:
        name = variable["name"]
        fields = {k: Term(v) if k in name.get("terms", ()) else v for k, v in name["fields"].items()}
        title = Said(name["code"], fields).render(translate)
        quantity = variable["quantity"] or "dimensionless"

        def read(row, _context, key=variable["key"]):
            return (row.get("sampled") or {}).get(key)

        out.append(Column(f"sampled:{variable['key']}", title, quantity, read, True))
    return tuple(out)


#: every text a cell may hold (the keys of :class:`Text`), for the test of texts (rule 2)
TEXTS = ("Joint {number}", "Basal joint {number}", TOPPLING_ROW, JOINT_OF_SET, TOPPLING_ROW_OF_SET, JOINT_NUMBER_NOTE,
         "Yes", "No", *_TYPES.values(), *_MODES.values(),
         *SCALING_NAMES.values(), *_KINDS.values(), HELD_TEXT, *BOLT_TEXTS.values(), "Pattern {number}",
         "Spot bolt {number}", *BOLT_FAILURES.values(), *BOLT_KINDS.values(), DEFORMATION_TEXT,  # R02-12
         *FORM_NAMES.values(), BLOCK_CODE_NOTE)  # R03-03


def column(analysis: str, key: str) -> Column | None:
    return next((c for c in COLUMNS[analysis] if c.key == key), None)


def default_columns(analysis: str) -> tuple[str, ...]:
    """The keys of the columns shown by default (RF-10)."""

    return tuple(c.key for c in COLUMNS[analysis] if c.default)


def rows(analysis: str, data: Mapping | None) -> list[Mapping]:
    """The rows of a result of ``analysis`` (none without a result)."""

    if not data:
        return []
    return list(data.get(ROWS_KEY[analysis], ()))


def context(project) -> dict:
    """What the columns read from the project, not from the result: :func:`slope_context` and, of each joint by its
    number, the name of its set and its number in it (``joint_sets``), with whether there are several sets
    (``several_sets``: the excluded ones count, as they do in the numbers; review R02-21, RF-1)."""

    families = project.section("joints").families
    return {**slope_context(project), "several_sets": len(families) > 1,
            "joint_sets": {number: (families[index].name, row + 1)
                           for number, index, row in project.section("joints").numbered()}}


def slope_context(project) -> dict:
    """What the columns read from the slope (decision 12): the height and angle of the slope face in section and the
    unit weight of the rock. It is what each row of a probabilistic result keeps of its sample."""

    from ogr_suprablock.core.views.geometry import slope_geometry

    slope = project.section("slope")
    return {"slope_height": slope.face.height, "slope_angle": slope_geometry(slope).face_angle,
            "unit_weight": slope.material.unit_weight}


def value(col: Column, row: Mapping, ctx: Mapping | None = None) -> Any:
    """The value of ``col`` in ``row``: a number, a :class:`Text` or None."""

    return col.read(row, ctx or {})


def _natural(text: str) -> str:
    """``text`` with its numbers in their order: «Joint 9» before «Joint 83» (review R02-21, RF-4)."""

    return re.sub(r"\d+", lambda found: found.group().zfill(12), text)


def sort_key(found: Any, descending: bool = False) -> tuple:
    """A key that sorts numbers, then texts (those of a table already written too), and keeps ∞ and the values a row
    lacks at the end whatever the sense (spec 010, «Casos límite»): sort with ``reverse=descending`` and this key."""

    last = 1 if not descending else 0
    first = 0 if not descending else 1
    if found is None:
        return (last, 1, 0.0, "")
    if isinstance(found, Text):
        found = found.english()
    if isinstance(found, str):
        return (first, 0, 0.0, _natural(found))
    number = float(found)
    if math.isinf(number) and number > 0 or math.isnan(number):
        return (last, 0, 0.0, "")
    return (first, 0, number, "")
