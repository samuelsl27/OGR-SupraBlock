# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The geometry the data of the slope make, and whether they make a slope (spec 002, RF-3, RF-5 to
RF-8, RF-12, RF-17, RF-17b; plan, «Geometría del talud», «Sentidos», «Validez del talud»).

Global axes x East, y North, z up, in metres and degrees (OGR-CoreBlock 002). The rock is the
intersection of the half-spaces n · x ≤ d of the slope face and the upper face, both through the
origin (the mid-point of the crest), with n the **outward** normal: the upward normal of the plane
(OGR-CoreBlock 002, RF-4), turned round for the slope face when it overhangs (RF-7), as the factor
η = −1 of the comprehensive wedge solution of Hoek and Bray (1981, appendix 2).

Senses (plan, «Sentidos»):

- the **crest** is the line of intersection of the two faces (Hoek and Bray 1981, appendix 2; through
  ``intersection_line`` of OGR-CoreBlock), as a direction to the right of whoever looks at the face
  from outside;
- the slope **faces** the horizontal direction perpendicular to the crest in plan, on the side of the
  outward normal of the face; **back** is its opposite;
- the **base** is horizontal, the height H under the reference point of the crest (the origin here;
  each failure may take its own, RF-3);
- the **angles in section** are measured in the vertical plane of the facing direction, from the
  apparent dip tan ψ = tan δ cos(α − β) (Hoek and Bray 1981, ch. 3): the face angle is ψ, or
  180° + ψ when it overhangs; the upper angle is the apparent dip of the upper face, positive when it
  dips towards where the slope faces (so it rises behind the crest);
- the **bench width** B is horizontal and perpendicular to the crest in plan (RF-5): its limit is the
  vertical plane back · x ≤ back · O + B, and the bench point is the point of the upper face B behind
  the origin, B tan(upper angle) above it;
- the **length** L is measured along the crest, centred on the origin (RF-6).

The faces make a slope when they are not parallel and the slope face goes **down** from the crest:
the direction of the face perpendicular to the crest, on the side of the rock under the upper face,
points downwards (RF-17). Turning the face round (overhang) never changes this, only where the slope
faces (spec 002, decision 18).

Units: lengths and coordinates in m, angles in degrees; normals and directions without unit.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping

import numpy as np
from ogr_coreblock.orientation import apparent_dip, intersection_line, plane_normal

from ogr_suprablock.core.messages import Said, say
from ogr_suprablock.core.slope.model import Slope

Vector = tuple[float, float, float]
HalfSpace = tuple[Vector, float]

#: under this, a vertical component is no slope (the face does not go down from the crest)
_DOWN_TOL = 1e-9
#: under this, the crest has no direction in plan (vertical crest)
_PLAN_TOL = 1e-9
_UP = np.array([0.0, 0.0, 1.0])


def _vector(v) -> Vector:
    return (float(v[0]), float(v[1]), float(v[2]))


def _azimuth(v: np.ndarray) -> float:
    """The azimuth of a horizontal vector, in [0°, 360°)."""

    return math.degrees(math.atan2(v[0], v[1])) % 360.0


@dataclass(frozen=True)
class SlopeGeometry:
    """What the data of the slope make. With a problem (RF-17) only the normals and ``problems``
    are given; the rest is None.

    ``face_normal``, ``upper_normal``: outward unit normals. ``crest``: unit direction of the crest,
    to the right of whoever looks at the face; ``crest_trend``, ``crest_plunge``: the crest as a line
    (down, or in [0°, 180°) when horizontal). ``facing``: azimuth the slope looks to; ``facing_vector``
    and ``back_vector``: horizontal unit vectors. ``face_angle`` in (0°, 180°) and ``upper_angle``:
    angles in section. ``base_elevation``: z of the base. ``toe``: the toe under the origin.
    ``bench_point`` and ``bench_plane`` (normal, d): with a given bench width. ``crest_ends``: with a
    given length. ``length_limit``, ``bench_limit``: the limits given to the failures (RF-8), None
    when automatic. ``half_spaces``: name → (outward normal, d) of the rock: ``face``,
    ``upper_face``, ``base`` and, with a given bench width, ``bench``."""

    face_normal: Vector
    upper_normal: Vector
    problems: tuple[Said, ...] = ()
    crest: Vector | None = None
    crest_trend: float | None = None
    crest_plunge: float | None = None
    facing: float | None = None
    facing_vector: Vector | None = None
    back_vector: Vector | None = None
    face_angle: float | None = None
    upper_angle: float | None = None
    base_elevation: float | None = None
    toe: Vector | None = None
    bench_point: Vector | None = None
    bench_plane: HalfSpace | None = None
    crest_ends: tuple[Vector, Vector] | None = None
    length_limit: float | None = None
    bench_limit: float | None = None
    half_spaces: Mapping[str, HalfSpace] | None = None

    def as_dict(self) -> dict:
        """JSON-able, for the API (English messages, internal units)."""

        out = {}
        for name in self.__dataclass_fields__:
            value = getattr(self, name)
            if name == "problems":
                value = [p.as_dict() for p in value]
            elif name == "half_spaces" and value is not None:
                value = {k: {"normal": list(n), "d": d} for k, (n, d) in value.items()}
            elif name == "bench_plane" and value is not None:
                value = {"normal": list(value[0]), "d": value[1]}
            elif name == "crest_ends" and value is not None:
                value = [list(value[0]), list(value[1])]
            elif isinstance(value, tuple):
                value = list(value)
            out[name] = value
        return out


def slope_geometry(slope: Slope) -> SlopeGeometry:
    """The geometry of ``slope`` (whose values are in range: ``check_slope``)."""

    face, upper = slope.face, slope.upper_face
    origin = np.array(slope.origin, dtype=float)
    plane_face = plane_normal(face.dip, face.dip_direction).vector[0]
    outward_face = -plane_face if face.overhanging else plane_face
    outward_upper = plane_normal(upper.dip, upper.dip_direction).vector[0]
    normals = {"face_normal": _vector(outward_face), "upper_normal": _vector(outward_upper)}

    line = intersection_line(outward_face, outward_upper)
    if not line.valid[0]:
        return SlopeGeometry(**normals, problems=(say("slope.no_crest"),))
    crest = line.vector[0].copy()

    # the face goes down from the crest, on the side of the rock under the upper face (RF-17)
    down_face = np.cross(plane_face, crest)
    down_face /= np.linalg.norm(down_face)
    if outward_upper @ down_face > 0.0:
        down_face = -down_face
    plan = np.array([crest[0], crest[1], 0.0])
    if down_face[2] >= -_DOWN_TOL or np.linalg.norm(plan) <= _PLAN_TOL:
        return SlopeGeometry(**normals, problems=(say("slope.not_a_slope"),))

    # where the slope faces: perpendicular to the crest in plan, on the side of the outward normal
    plan /= np.linalg.norm(plan)
    facing = np.cross(_UP, plan)
    if outward_face @ facing < 0.0:
        facing = -facing
    back = -facing
    # the crest to the right of whoever looks at the face from outside (looking towards ``back``)
    right = np.cross(_UP, facing)
    if crest @ right < 0.0:
        crest = -crest
    facing_azimuth = _azimuth(facing)

    psi_face = float(apparent_dip(face.dip, face.dip_direction, facing_azimuth).angle[0])
    face_angle = 180.0 + psi_face if face.overhanging else psi_face
    upper_angle = float(apparent_dip(upper.dip, upper.dip_direction, facing_azimuth).angle[0])

    height = face.height
    base = origin[2] - height
    radians = math.radians(face_angle)
    toe = origin + height * math.cos(radians) / math.sin(radians) * facing - height * _UP

    half_spaces = {
        "face": (_vector(outward_face), float(outward_face @ origin)),
        "upper_face": (_vector(outward_upper), float(outward_upper @ origin)),
        "base": (_vector(-_UP), float(-base)),
    }
    bench_point = bench_plane = bench_limit = None
    if not upper.use_default_bench_width:
        width = upper.bench_width
        bench_limit = width
        point = origin + width * back + width * math.tan(math.radians(upper_angle)) * _UP
        bench_point = _vector(point)
        bench_plane = (_vector(back), float(back @ origin + width))
        half_spaces["bench"] = bench_plane
    crest_ends = length_limit = None
    if not face.use_default_length:
        length_limit = face.length
        crest_ends = (_vector(origin - face.length / 2.0 * crest), _vector(origin + face.length / 2.0 * crest))

    return SlopeGeometry(
        **normals, crest=_vector(crest), crest_trend=float(line.trend[0]), crest_plunge=float(line.plunge[0]),
        facing=facing_azimuth, facing_vector=_vector(facing), back_vector=_vector(back), face_angle=face_angle,
        upper_angle=upper_angle, base_elevation=float(base), toe=_vector(toe), bench_point=bench_point,
        bench_plane=bench_plane, crest_ends=crest_ends, length_limit=length_limit, bench_limit=bench_limit,
        half_spaces=half_spaces)


def inward_normal(geometry: SlopeGeometry, face: str) -> np.ndarray:
    """The unit normal of the slope face (``face`` «slope_face») or of the upper face (any other), towards the rock: the
    direction of a bolt (spec 009, RF-5) and of a pressure or a point load (review R01-25, RF-1) «normal to the face»."""

    normal = np.asarray(geometry.face_normal if face == "slope_face" else geometry.upper_normal, dtype=float)
    return -normal / np.linalg.norm(normal)


def normal_directions(slope: Slope) -> dict[str, list[float]] | None:
    """The trend and plunge (degrees, the plunge down positive) of the normal of each face towards the rock, by
    «slope_face» and «upper_face»: what a bolt, a pressure or a point load «normal to the face» uses (review R01-25,
    RF-4); None when the slope is not one (its problems)."""

    geometry = slope_geometry(slope)
    if geometry.problems:
        return None
    out = {}
    for face in ("slope_face", "upper_face"):
        east, north, up = (float(v) for v in inward_normal(geometry, face))
        trend = math.degrees(math.atan2(east, north)) % 360.0
        plunge = math.degrees(math.asin(max(-1.0, min(1.0, -up))))
        out[face] = [0.0 if abs(trend - 360.0) < 1e-9 else trend, plunge]
    return out
