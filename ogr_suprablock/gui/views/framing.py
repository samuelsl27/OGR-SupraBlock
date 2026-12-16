# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What a 3D view frames, the whole slope or the block, and its cameras kept framed when the view changes size (R01-09,
RF-2 to RF-4).

The 3D view of OGR-CoreBlock 015 frames the visible blocks (``frame_points``), the slope only when there is no block,
and frames once, with the size the view has then: the slope came out cut, and more so when the window was resized. Until
OGR-CoreBlock frames on a resize and has an order that frames the surroundings too (asked in
``Promps/2026_12_16_suprablock_pide_coreblock_encuadre.md``), the program does it with the public pieces of its canvas
(``frame_points``, ``panels``, ``camera``, ``set_camera``, ``data``, ``options``) and its ``camera.fit``. Only numbers
here; the view that uses them is :class:`ogr_suprablock.gui.views.pane.AnalysisPane`.
"""

from __future__ import annotations

import math

import numpy as np

#: the whole slope: the visible blocks and the surroundings drawn (the solid of the slope, the phreatic surface and
#: the ponded water)
SLOPE = "slope"
#: the visible blocks (what «Zoom to fit» of OGR-CoreBlock frames)
BLOCK = "block"
TARGETS = (SLOPE, BLOCK)
#: the panels of the canvas of OGR-CoreBlock 015: one, or the four views
KEYS = ("single", "plan", "perspective", "front", "side")


def target_points(canvas, target: str) -> np.ndarray:
    """The points (n, 3) that frame ``target`` in ``canvas``: the visible blocks for :data:`BLOCK` (or the
    surroundings when there is no block, as OGR-CoreBlock frames); for :data:`SLOPE`, those and the vertices of the
    surroundings when they are shown (R01-09, Reevaluación 4)."""

    points = np.asarray(canvas.frame_points(), dtype=float).reshape(-1, 3)
    if target != SLOPE or not canvas.options().show_context:
        return points
    context = [np.asarray(s.vertices, dtype=float).reshape(-1, 3) for s in canvas.data().surfaces]
    context = [c for c in context if len(c)]
    return np.vstack([points, *context]) if context else points


def panel_sizes(canvas, width: float, height: float) -> dict:
    """The size (width, height) of each panel of ``canvas`` when it is ``width`` × ``height``: those it shows as it
    lays them out, the others as they would be (the whole view for one panel, a quarter for each of the four)."""

    w, h = max(float(width), 1.0), max(float(height), 1.0)
    sizes = {key: (max(rect.width(), 1.0), max(rect.height(), 1.0)) for key, _view, rect in canvas.panels(w, h)}
    sizes.setdefault("single", (w, h))
    for key in KEYS[1:]:
        sizes.setdefault(key, (max(w / 2.0, 1.0), max(h / 2.0, 1.0)))
    return sizes


def _short_side(camera, aspect: float) -> float:
    """What of the scene fits across the short side of a panel of ``aspect`` (width / height): half its height or
    width in metres in parallel projection; in perspective, the sine of the smaller half view angle (the rule with
    which ``camera.fit`` of OGR-CoreBlock 015 puts a sphere in the smaller of the two angles)."""

    if camera.parallel:
        return camera.scale * min(1.0, aspect)
    half_v = math.radians(camera.angle) / 2.0
    half_h = math.atan(math.tan(half_v) * aspect)
    return math.sin(min(half_v, half_h))


def kept(camera, old: tuple, new: tuple):
    """``camera`` for a panel that goes from ``old`` to ``new`` (width, height): the same centre, direction and up, and
    the same part of the scene across the short side of the panel (R01-09, RF-2, plan decision 3). In parallel
    projection the half height becomes s₀·min(1, a₀) / min(1, a₁); in perspective the distance becomes
    d₀·sin(min(θv, θh₀)) / sin(min(θv, θh₁)), θh = atan(tan θv · a), a = width / height."""

    a0 = max(float(old[0]), 1.0) / max(float(old[1]), 1.0)
    a1 = max(float(new[0]), 1.0) / max(float(new[1]), 1.0)
    out = camera.copy()
    if camera.parallel:
        out.scale = _short_side(camera, a0) / min(1.0, a1)
    else:
        out.distance = camera.distance * _short_side(camera, a0) / _short_side(camera, a1)
    return out
