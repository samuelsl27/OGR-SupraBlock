# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The persistence of the joints of a block (spec 013, RF-2, RF-4, RF-5; plan, «La persistencia se aplica en la
geometría»).

What the geometry of the wedge (spec 004) and of the planar block (spec 005) need to apply the persistence analysis:
the limit of a model (:class:`JointLimit`, from its ``bench`` section and only in a probabilistic analysis) and the
lengths of a joint measured on the vertices of a block.

- **Persistence** of a joint: «the maximum joint length as measured in any direction on a wedge sliding plane» (the
  theory of the program of reference): the largest distance between two vertices of the face of the block on it.
- **Trace length**: «the exposed trace length of a joint as measured on either the slope face or the upper slope»: the
  longest of its two traces (the edges of its face with the slope face and with the upper face).

The wedge with its joints meeting higher on the face is the maximum wedge reduced about its point of the crest (decision
8), so both lengths are linear in the ratio of the reduction: the reduction that makes a wedge fit the joints sampled
is exact, min(1, P₁/J₁, P₂/J₂).

Units: m.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ogr_suprablock.core.bench.model import LARGE, PERSISTENCE, SMALL, persistence_on

__all__ = ["JointLimit", "LARGE", "SMALL", "limit_of", "face_points", "persistence", "trace_length", "polygon_area"]


@dataclass(frozen=True)
class JointLimit:
    """The persistence analysis as the geometry applies it (RF-2 to RF-5): the ``spacing`` (``"large"`` or
    ``"small"``), the definition of the ``length`` (``"persistence"`` or ``"trace_length"``), the ``position`` of the
    point where the joints meet (the fraction of the slope height from the crest, large spacing) and the length of
    joint 1 and of joint 2 (m; None for an infinite joint)."""

    spacing: str
    length: str
    position: float
    joints: tuple[float | None, float | None]

    def by_persistence(self) -> bool:
        return self.length == PERSISTENCE


def limit_of(project) -> JointLimit | None:
    """The limit of ``project``, or None when the persistence does not act (deterministic, or off: RF-1)."""

    if not persistence_on(project):
        return None
    found = project.section("bench").persistence
    return JointLimit(found.spacing, found.length, float(found.position),
                      tuple(float(j.mean) if j.active else None for j in (found.joint_1, found.joint_2)))


def face_points(points: np.ndarray, normal: np.ndarray, d: float, tolerance: float) -> np.ndarray:
    """The vertices of ``points`` (k, 3) on the plane n · x = d."""

    return points[np.abs(points @ normal - d) <= tolerance]


def persistence(points: np.ndarray) -> float:
    """The largest distance between two of ``points`` (k, 3): the persistence of the face they bound."""

    if len(points) < 2:
        return 0.0
    gaps = points[:, None, :] - points[None, :, :]
    return float(np.sqrt((gaps ** 2).sum(axis=2)).max())


def trace_length(points: np.ndarray, normal: np.ndarray, d: float, planes, tolerance: float) -> float:
    """The longest trace of the face of ``points`` on the plane n · x = d with each of ``planes`` ((n, d) pairs): the
    distance between its two vertices on both."""

    face = face_points(points, normal, d, tolerance)
    longest = 0.0
    for other, other_d in planes:
        on = face[np.abs(face @ np.asarray(other, dtype=float) - other_d) <= tolerance]
        longest = max(longest, persistence(on))
    return longest


def polygon_area(points: np.ndarray, normal: np.ndarray) -> float:
    """The area of the convex polygon of ``points`` (k, 3) on a plane of unit ``normal``."""

    if len(points) < 3:
        return 0.0
    normal = np.asarray(normal, dtype=float)
    normal = normal / np.linalg.norm(normal)
    centre = points.mean(axis=0)
    axis = points[np.argmax(np.linalg.norm(points - centre, axis=1))] - centre
    axis = axis / np.linalg.norm(axis)
    other = np.cross(normal, axis)
    local = np.column_stack([(points - centre) @ axis, (points - centre) @ other])
    order = np.argsort(np.arctan2(local[:, 1], local[:, 0]))
    x, y = local[order, 0], local[order, 1]
    return float(0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))
