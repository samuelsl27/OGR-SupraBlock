# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 013, RF-12, NFR (f): the spill width of a failed block against the hand calculation with the equations of
Gibson, de Bruyn and Walker (2006) (equations 1 and 2 of Langford, Corkum and Curran 2014) and with the triangle of the
planar block (decision 12). Not to be changed to make a change pass (AGENTS.md, «No hagas»)."""

from __future__ import annotations

import math

from ogr_suprablock.core.bench.spill import cone, planar_spill, planar_theta, pyramid, wedge_spill


def _close(value, expected, tolerance=1e-12):
    assert abs(value - expected) <= tolerance * max(1.0, abs(expected)), (value, expected)


def test_the_cone_and_the_pyramid_by_hand():
    """V = 100 m³, K = 1.5, α = 60°, φ = 38°: (tan α − tan φ)/(tan φ tan α) = (1.7320508 − 0.7812856)/(0.7812856 ·
    1.7320508) = cot 38° − cot 60° = 0.7025923; cone ∛(900/π · 0.7025923) = 5.8605; pyramid with L = 10 m:
    √(90 · 0.7025923) = 7.9519."""

    t_a, t_f = math.tan(math.radians(60.0)), math.tan(math.radians(38.0))
    spread = (t_a - t_f) / (t_f * t_a)
    _close(cone(100.0, 60.0, 1.5, 38.0), (6 * 1.5 * 100.0 / math.pi * spread) ** (1 / 3))
    _close(pyramid(100.0, 10.0, 60.0, 1.5, 38.0), math.sqrt(6 * 1.5 * 100.0 / 10.0 * spread))
    assert abs(cone(100.0, 60.0, 1.5, 38.0) - 5.8605) < 5e-4 and abs(pyramid(100.0, 10.0, 60.0, 1.5, 38.0) - 7.9519) < 5e-4
    # the lesser is the most realistic (Gibson et al. 2006)
    _close(wedge_spill(100.0, 10.0, 60.0), cone(100.0, 60.0, 1.5, 38.0))
    _close(wedge_spill(100.0, 100.0, 60.0), pyramid(100.0, 100.0, 60.0, 1.5, 38.0))  # a long wedge: the pyramid


def test_a_vertical_face_and_a_face_under_the_repose():
    _close(cone(100.0, 90.0, 1.5, 38.0), (6 * 1.5 * 100.0 / math.pi / math.tan(math.radians(38.0))) ** (1 / 3), 1e-9)
    assert cone(100.0, 38.0, 1.5, 38.0) == 0.0 and wedge_spill(100.0, 5.0, 30.0) == 0.0


def test_the_triangle_of_the_planar_block_by_hand():
    """A = 20 m² per metre, K = 1.5, θ = 60°, φ = 38°: W = √(2 · 30 · sin 22° / (sin 38° sin 60°)) = 6.4927, and the
    triangle of base W with the angles 38° and 120° has the area K·A."""

    w = planar_spill(20.0, 60.0, 1.5, 38.0)
    _close(w, math.sqrt(60.0 * math.sin(math.radians(22.0)) / (math.sin(math.radians(38.0)) * math.sin(math.radians(60.0)))))
    assert abs(w - 6.4927) < 5e-4
    height = w * math.sin(math.radians(38.0)) * math.sin(math.radians(60.0)) / math.sin(math.radians(22.0))
    _close(0.5 * w * height, 30.0, 1e-12)
    assert planar_spill(20.0, 35.0) == 0.0


def test_theta_follows_the_half_of_the_face():
    assert planar_theta(4.0, 15.0, 60.0, 45.0) == 60.0  # it daylights in the upper half: on the face
    assert planar_theta(10.0, 15.0, 60.0, 45.0) == 45.0  # it reaches the lower half: on the sliding plane


def test_the_swelling_and_the_repose_move_the_number():
    """Rule 7: both data change the spill width."""

    base = wedge_spill(100.0, 10.0, 70.0)
    assert wedge_spill(100.0, 10.0, 70.0, swelling=1.3) < base < wedge_spill(100.0, 10.0, 70.0, repose=33.0)
    flat = planar_spill(20.0, 70.0)
    assert planar_spill(20.0, 70.0, swelling=1.2) < flat < planar_spill(20.0, 70.0, repose=30.0)
