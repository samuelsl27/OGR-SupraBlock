# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 015, RF-8 to RF-12, RF-14, RF-15 (decisions 3, 7, 8 and 10): the wedges and the planar blocks scaled to the
limits of the user, in the calculation of each failure, in each sample, with the persistence kept apart, and their
columns."""

from __future__ import annotations

import math
from dataclasses import replace

from _probabilistic import tutorial_5

from ogr_suprablock.core.bench.model import Bench, Persistence
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.probabilistic.run import run
from ogr_suprablock.core.project.compute import ANALYSES
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.scale.model import Limit
from ogr_suprablock.core.slope.model import TensionCrack
from ogr_suprablock.core.views.columns import column, value
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results

PROJECT = default_project("metric_kpa")
SLOPE, JOINTS = PROJECT.section("slope"), PROJECT.section("joints")


def _wedge(scale=None, slope=SLOPE, **options):
    data = wedge_results(slope, JOINTS, WedgeOptions(scale=scale, **options))
    return data["wedges"][0]


def _planar(scale=None, slope=SLOPE):
    return planar_results(slope, JOINTS, PlanarOptions(scale=scale))["blocks"][0]


def _current(wedge, key):
    """The current value of a parameter of a wedge, as the dialog shows it."""

    measure, _, role = key.partition(".")
    if not role:
        return wedge[measure]
    if role == "tension_crack":
        return wedge["crack_trace" if measure == "trace_length" else "crack_persistence"]
    return next(f[measure] for f in wedge["faces"] if f["role"] == role)


def _scaled_project(project, analysis, **limits):
    scale = project.section("scale")
    changed = scale.of(analysis).with_limits({key.replace("__", "."): Limit(True, value)
                                              for key, value in limits.items()})
    return project.with_section("scale", replace(scale, **{analysis: changed}))


CRACKED = replace(SLOPE, tension_crack=TensionCrack(True, 70.0, 185.0, 3.0))


# ------------------------------------------------------------ T5: the wedge


def test_each_parameter_of_the_wedge_governs_when_it_is_the_most_restrictive():
    """Rule 7, RF-8, RF-10: each limit at half its current value, the others at three quarters, scales the wedge by
    one half (a homothety: every linear measure × s) and says it governs."""

    cases = [("trace_length.joint_1", SLOPE, {}), ("trace_length.joint_2", SLOPE, {}),
             ("persistence.joint_1", SLOPE, {}), ("persistence.joint_2", SLOPE, {}), ("volume", SLOPE, {}),
             ("weight", SLOPE, {}), ("trace_length.tension_crack", CRACKED, {}),
             ("persistence.tension_crack", CRACKED, {}), ("trace_length.basal", SLOPE, {"block_shape": "basal_joint"}),
             ("persistence.basal", SLOPE, {"block_shape": "basal_joint"})]
    for key, slope, options in cases:
        whole = _wedge(slope=slope, **options)
        assert _current(whole, key) > 0.0, key
        power = 3 if key in ("volume", "weight") else 1
        limits = {key: _current(whole, key) * 0.5 ** power}
        others = [k for k in ("trace_length.joint_2", "volume") if k != key]
        limits.update({k: _current(whole, k) * 0.75 ** (3 if k == "volume" else 1) for k in others})
        scaled = _wedge(limits, slope=slope, **options)
        assert scaled["scaling_by"] == key, (key, scaled["scaling_by"])
        assert abs(scaled["scaling"] - 0.5) < 1e-9, (key, scaled["scaling"])
        assert abs(_current(scaled, key) - limits[key]) < 1e-9 * max(1.0, limits[key]), key
        assert abs(scaled["volume"] - whole["volume"] * 0.125) < 1e-9 * whole["volume"], key
        assert abs(scaled["height"] - whole["height"] * 0.5) < 1e-9 * whole["height"], key


def test_a_wedge_is_never_made_larger():
    """RF-11: a limit above the current value leaves the wedge as it is, and says no parameter."""

    whole = _wedge()
    same = _wedge({"trace_length.joint_1": _current(whole, "trace_length.joint_1") * 2.0, "volume": 1e9})
    assert same["scaling"] == 1.0 and same["scaling_by"] == "" and same["volume"] == whole["volume"]


def test_the_tension_crack_is_scaled_with_the_wedge():
    """Decision 7: the crack is part of the block that is scaled: its trace and its area shrink with the wedge."""

    whole = _wedge(slope=CRACKED)
    assert whole["tension_crack"] and whole["crack_trace"] > 0.0
    scaled = _wedge({"volume": whole["volume"] / 8.0}, slope=CRACKED)
    assert scaled["tension_crack"] and abs(scaled["scaling"] - 0.5) < 1e-9
    assert abs(scaled["crack_trace"] - whole["crack_trace"] / 2.0) < 1e-9
    assert abs(scaled["areas"]["tension_crack"] - whole["areas"]["tension_crack"] / 4.0) < 1e-9


def test_the_scaled_wedge_stays_on_the_crest_centred_on_the_origin():
    """Decision 8: the slope face and the upper face do not move; the wedge is centred again along the crest (spec
    009, decision 3), so its backbreak shrinks with it and its factor of safety without cohesion does not change."""

    whole = _wedge()
    scaled = _wedge({"persistence.joint_1": _current(whole, "persistence.joint_1") / 4.0})
    assert abs(scaled["scaling"] - 0.25) < 1e-9
    assert abs(scaled["backbreak"] - whole["backbreak"] / 4.0) < 1e-9
    assert abs(scaled["areas"]["face"] - whole["areas"]["face"] / 16.0) < 1e-9
    assert abs(scaled["fs"] - whole["fs"]) < 1e-12


def test_a_socket_wedge_is_scaled_about_its_highest_vertex_on_the_face():
    """Decision 8 for the wedges that do not reach the crest (basal joint, socket wedges included)."""

    options = {"block_shape": "basal_joint", "socket_wedges": True}
    data = wedge_results(SLOPE, JOINTS, WedgeOptions(**options))
    assert any(w["socket"] for w in data["wedges"]) and not all(w["socket"] for w in data["wedges"])
    for whole in data["wedges"]:
        limits = {"volume": whole["volume"] / 27.0}
        scaled = next(w for w in wedge_results(SLOPE, JOINTS, WedgeOptions(scale=limits, **options))["wedges"]
                      if w["id"] == whole["id"])
        assert abs(scaled["scaling"] - 1.0 / 3.0) < 1e-9 and abs(scaled["volume"] - limits["volume"]) < 1e-9


def test_the_weight_follows_the_unit_weight_and_the_cache_knows_it():
    """RF-12, «Casos límite»: with the weight as the limit, a heavier rock gives a smaller wedge (the shapes are kept
    in a cache that must tell them apart)."""

    light = _wedge({"weight": 3000.0})
    heavy_slope = replace(SLOPE, material=replace(SLOPE.material, unit_weight=52.0))
    heavy = _wedge({"weight": 3000.0}, slope=heavy_slope)
    assert abs(light["weight"] - 3000.0) < 1e-6 and abs(heavy["weight"] - 3000.0) < 1e-6
    assert abs(heavy["volume"] * 2.0 - light["volume"]) < 1e-9
    # the same slope again gives the light wedge, not the last one of the cache
    assert _wedge({"weight": 3000.0})["volume"] == light["volume"]


# ------------------------------------------------------------ T6: the planar block


def test_the_whole_planar_block_is_scaled_with_a_given_length():
    """Decision 3 (the owner's) and NFR (e): the persistence of the plane 20 m gives s = 20 / 27.67, the volume × s³
    and the length × s."""

    whole = _planar()
    assert abs(whole["plane_length"] - 27.67) < 0.005 and whole["slope_length"] == 25.0
    scaled = _planar({"persistence.joint": 20.0})
    s = 20.0 / whole["plane_length"]
    assert scaled["scaling_by"] == "persistence.joint" and abs(scaled["scaling"] - s) < 1e-9
    assert abs(scaled["plane_length"] - 20.0) < 1e-9
    assert abs(scaled["volume"] - whole["volume"] * s ** 3) < 1e-9 * whole["volume"]
    assert abs(scaled["slope_length"] - 25.0 * s) < 1e-9
    assert scaled["scale"] == whole["scale"]  # the scale factor of spec 005 is that of the bench width (decision 10)
    assert abs(scaled["fs"] - whole["fs"]) < 1e-9  # c = 0 and no water: the factor does not change


def test_with_an_automatic_length_the_whole_block_is_scaled():
    """Review R01-25, RF-2 (it changes decision 3): the automatic length is 25 m, so the whole block is scaled as with a
    length given, its length too, and its volume goes with s³."""

    slope = replace(SLOPE, face=replace(SLOPE.face, use_default_length=True))
    whole = _planar(slope=slope)
    scaled = _planar({"volume": whole["volume"] / 8.0}, slope=slope)
    assert abs(scaled["scaling"] - 0.5) < 1e-6 and abs(scaled["slope_length"] - 12.5) < 1e-5
    assert abs(scaled["volume"] - whole["volume"] / 8.0) < 1e-6 * whole["volume"]
    assert abs(scaled["height"] - whole["height"] / 2.0) < 1e-6 * whole["height"]


def test_each_parameter_of_the_planar_block_governs():
    """Rule 7, RF-9: the persistence of the plane and of the crack, the volume and the weight."""

    whole = _planar(slope=CRACKED)
    current = {"persistence.joint": whole["plane_length"], "persistence.tension_crack": whole["crack_length"],
               "volume": whole["volume"], "weight": whole["weight"]}
    for key, now in current.items():
        limits = {k: v * (0.5 if k == key else 0.75) ** (3 if k in ("volume", "weight") else 1)
                  for k, v in current.items()}
        scaled = _planar(limits, slope=CRACKED)
        assert scaled["scaling_by"] == key and abs(scaled["scaling"] - 0.5) < 1e-9, key


# ------------------------------------------------------------ T7: in the calculation


def test_the_project_scales_each_block_and_each_sample():
    """RF-10, RF-12: the limits of the project in the deterministic result and in every sample, each with its own
    factor."""

    project = _scaled_project(PROJECT, "wedge", volume=100.0)
    data = ANALYSES["wedge"].compute(project, lambda: False, None)
    assert abs(data["wedges"][0]["volume"] - 100.0) < 1e-9 and data["scale"] == {"limits": {"volume": 100.0}}
    assert ANALYSES["planar"].compute(project, lambda: False, None)["scale"] == {"limits": {}}
    sampled = _scaled_project(tutorial_5(samples=6), "wedge", trace_length__joint_1=3.0)
    rows = run(sampled, "wedge", count=1)["wedges"]
    assert rows and all(r["scaling_by"] == "trace_length.joint_1" or r["scaling"] == 1.0 for r in rows)
    assert all(_current(r, "trace_length.joint_1") <= 3.0 + 1e-9 for r in rows)
    assert len({round(r["scaling"], 9) for r in rows}) > 1


def test_the_scaling_and_the_persistence_do_not_compute_together():
    """RF-14 (spec 013, RF-6): if they meet, the calculation of the wedge and of the planar failure says why."""

    project = _scaled_project(tutorial_5(samples=2), "planar", volume=10.0)
    project = project.with_section("bench", Bench(Persistence(active=True)))
    for analysis in ("wedge", "planar"):
        try:
            ANALYSES[analysis].compute(project, lambda: False, None)
        except ProjectError as error:
            assert error.said.code == "bench.blocked_scale"
        else:
            raise AssertionError(analysis)


def test_the_sensitivity_sweeps_the_scaled_block():
    """Decision 11: the sensitivity analysis computes the block scaled."""

    from ogr_suprablock.core.sensitivity.sweep import _results
    from ogr_suprablock.core.sensitivity.variables import Block

    project = _scaled_project(PROJECT, "wedge", volume=50.0)
    found = _results(project, Block("wedge", joints=(1, 2)), project.section("support"))["wedges"][0]
    assert abs(found["volume"] - 50.0) < 1e-9


# ------------------------------------------------------------ T8: the columns


def test_the_columns_say_the_factor_and_the_parameter():
    """RF-15: «Block Scaling Factor» and «Scaled By» in the table and the details; 1 and none without scaling."""

    scaled = _wedge({"trace_length.joint_2": 8.0})
    assert value(column("wedge", "scaling_factor"), scaled) == scaled["scaling"] < 1.0
    assert value(column("wedge", "scaling_by"), scaled).english() == "Trace length (joint 2)"
    whole = _wedge()
    assert value(column("wedge", "scaling_factor"), whole) == 1.0 and value(column("wedge", "scaling_by"), whole) is None
    planar = _planar({"weight": 1000.0})
    assert value(column("planar", "scaling_by"), planar).english() == "Weight"
    assert math.isclose(value(column("planar", "weight"), planar), 1000.0)
    cracked = _wedge(slope=CRACKED)
    assert value(column("wedge", "trace_tension_crack"), cracked) == cracked["crack_trace"] > 0.0
