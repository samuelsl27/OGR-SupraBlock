# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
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
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping

#: the failures, in the order of the work flow (spec 001)
ANALYSES = ("wedge", "planar", "toppling")
#: the rows of each failure in its result (specs 004–006)
ROWS_KEY = {"wedge": "wedges", "planar": "blocks", "toppling": "orientations"}
#: the quantities of a column: those of OGR-CoreBlock 012 by their key, plus «id» and «text» (no unit)
QUANTITIES = ("id", "text", "length", "area", "volume", "force", "weight", "force_per_length", "stress",
              "unit_weight", "angle", "safety_factor", "scale", "dimensionless", "coordinate")
#: the columns whose values are whole numbers, written without decimals (spec 016, decision 14: «9.00 blocks»)
WHOLE = frozenset({"block_count"})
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


@dataclass(frozen=True)
class Texts(Text):
    """Several texts in one cell, one after the other with «; » (the bolts of a toppling block, R02-03, RF-2)."""

    parts: tuple[Text, ...] = ()

    def english(self) -> str:
        return "; ".join(part.english() for part in self.parts)

    def render(self, translate: Callable[[str], str]) -> str:
        return "; ".join(part.render(translate) for part in self.parts)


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


def _joint_text(row, _context, role: str):
    if role == "basal":
        return None if row.get("basal") is None else Text("Basal joint {number}", {"number": row["basal"]})
    joints = row.get("joints", ())
    index = 0 if role == "joint_1" else 1
    return Text("Joint {number}", {"number": joints[index]}) if len(joints) > index else None


#: review R01-27, RF-3: the shear strength of a face is that of the strength model of its joint plus the waviness term
#: σn·tan i (Miller 1988; OGR-CoreBlock 005 adds it to any model), divided by the factors of the standard (OGR-CoreBlock
#: 009): the one that enters the equilibrium. The reference programs write it without the waviness
STRENGTH_NOTE = ("The shear strength of the joint model plus the waviness term σn·tan i, with the design values of the "
                 "standard, if any")


def _single_joint(row, _context):
    return Text("Joint {number}", {"number": row["joint"]})


#: review R01-27, RF-1: a row of the toppling is a joint, named by its number in the table of joints with the ID of its
#: row beside it (in a probabilistic result several rows are the same joint in different samples); a key of ``tr()``
TOPPLING_ROW = "Joint {joint} (ID {id})"


def toppling_row_name(row: Mapping) -> Text:
    """The name of a row of the toppling, «Joint 17 (ID 3)» (review R01-27, RF-1)."""

    return Text(TOPPLING_ROW, {"joint": row["joint"], "id": row["id"]})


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
        c("scale", "Scale Factor", "scale", _get("scale")),
        # spec 015, RF-8, RF-15: the scaling of the user and the trace and persistence of the crack
        c("scaling_factor", "Block Scaling Factor", "scale", _get("scaling")),
        c("scaling_by", "Scaled By", "text", _scaling_by),
        c("trace_basal", "Trace Length (Basal Joint)", "length", _face("basal", "trace_length")),
        c("persistence_basal", "Persistence (Basal Joint)", "length", _face("basal", "persistence")),
        c("trace_tension_crack", "Trace Length (Tension Crack)", "length", _get("crack_trace")),
        c("persistence_tension_crack", "Persistence (Tension Crack)", "length", _get("crack_persistence")),
    ]
    return tuple(columns)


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
        c("scale", "Scale Factor", "scale", _get("scale")),
        # spec 015, RF-15: the scaling of the user
        c("scaling_factor", "Block Scaling Factor", "scale", _get("scaling")),
        c("scaling_by", "Scaled By", "text", _scaling_by),
    )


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
        c("normal_force", "Transmitted Force", "force_per_length", _get("normal_force"), True),
        c("thrust_height", "Height of the Thrust", "length", _get("thrust_height"), True),
        c("thrust_ratio", "Relative Height of the Thrust", "dimensionless", _get("thrust_ratio"), True),
        c("joint_shear", "Shear on the Joint", "force_per_length", _get("joint_shear"), True),
        c("base_normal", "Normal Force on the Base", "force_per_length", _get("base_normal"), True),
        c("base_shear", "Shear Force on the Base", "force_per_length", _get("base_shear"), True),
        c("base_tension", "Tension at the Base", "text",
          lambda r, _x: Text("Yes" if r.get("base_tension") else "No"), True),
        # R02-03, RF-2: the force of the bolts on the block and the rows and spot bolts it comes from
        c("bolt_force", "Bolt Force", "force_per_length", _bolt_force, True),
        c("bolts", "Bolts", "text", _bolts, True),
    )


#: failure → its columns, in their order (RF-10); «toppling_blocks»: the details of the toppling blocks (RF-25)
COLUMNS: dict[str, tuple[Column, ...]] = {"wedge": _wedge_columns(), "planar": _planar_columns(),
                                          "toppling": _toppling_columns(),
                                          "toppling_blocks": _toppling_block_columns()}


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
TEXTS = ("Joint {number}", "Basal joint {number}", TOPPLING_ROW, "Yes", "No", *_TYPES.values(), *_MODES.values(),
         *SCALING_NAMES.values(), *_KINDS.values(), HELD_TEXT, *BOLT_TEXTS.values(), "Pattern {number}")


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
    """What the columns read from the project, not from the result (decision 12): the height and angle of the slope
    face in section and the unit weight of the rock."""

    from ogr_suprablock.core.views.geometry import slope_geometry

    slope = project.section("slope")
    return {"slope_height": slope.face.height, "slope_angle": slope_geometry(slope).face_angle,
            "unit_weight": slope.material.unit_weight}


def value(col: Column, row: Mapping, ctx: Mapping | None = None) -> Any:
    """The value of ``col`` in ``row``: a number, a :class:`Text` or None."""

    return col.read(row, ctx or {})


def sort_key(found: Any, descending: bool = False) -> tuple:
    """A key that sorts numbers, then texts, and keeps ∞ and the values a row lacks at the end whatever the sense
    (spec 010, «Casos límite»): sort with ``reverse=descending`` and this key."""

    last = 1 if not descending else 0
    first = 0 if not descending else 1
    if found is None:
        return (last, 1, 0.0, "")
    if isinstance(found, Text):
        return (first, 0, 0.0, found.english())
    number = float(found)
    if math.isinf(number) and number > 0 or math.isnan(number):
        return (last, 0, 0.0, "")
    return (first, 0, number, "")
