# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R02-09: the cap of the factor of safety in the statistics, and the wedges of almost no volume.

The numbers are those of the program of reference (rule 1): the factors of its tutorials 5 and 6 by batch, with the
statistics of its capture 162, and three wedges of its tutorial 2. The files of third parties are read as in
``test_probabilistic_validation`` (skipped with the reason when they are not there).
"""

from __future__ import annotations

import math
from dataclasses import replace

from _gui import qapp
from test_probabilistic_validation import _data, _factors, batch

from ogr_suprablock.api.ops import call
from ogr_suprablock.core.joints.model import (
    JointProperty,
    Orientation,
    default_joints,
    default_parameters,
    with_family,
)
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.probabilistic.summary import default_cap, summary
from ogr_suprablock.core.slope.model import Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.wedge.analysis import wedge_results

COUNTS = ("generated", "valid", "invalid", "failed", "stable", "infinite", "finite", "probability_of_failure",
          "probability_of_sliding")


# ------------------------------------------------------------ RF-1, RF-3: the statistics


def test_rf1_the_cap_is_of_the_wedge_and_the_planar_failure():
    assert [default_cap(a) for a in ("wedge", "planar", "toppling")] == [100.0, 100.0, None]


def test_rf1_the_mean_of_the_wedges_of_tutorial_5_is_that_of_the_reference():
    """Its 1629 factors by batch: mean 1.3560; one of them is at the cap."""

    factors = _factors(batch("Tutorial 5 - Sensitivity&Probabilistic Analysis (final)")["wedge"])
    found = summary(_data(factors, 3000), "wedge", default_cap("wedge"))
    assert found["valid"] == 1629 and abs(found["mean"] - 1.3560) < 5e-5 and found["capped"] == 1


def test_rf1_a_factor_above_the_cap_counts_as_the_reference_counts_it():
    """Tutorial 6 by batch: with the factor the reference cuts at 100 given back its size, the default cap gives the
    mean, the deviation, the maximum and the index of its capture 162; without the cap, none of them."""

    factors = _factors(batch("Tutorial 6 - Bench and Persistence (final)")["wedge"])
    assert max(factors) == 100.0
    for large in (342.0, math.inf):
        data = _data([large if f == 100.0 else f for f in factors], 3000)
        found = summary(data, "wedge", default_cap("wedge"))
        assert abs(found["mean"] - 1.3523) < 5e-5 and abs(found["std"] - 4.3512) < 5e-5 and found["maximum"] == 100.0
        assert abs(found["reliability_lognormal"] + 0.5857) < 5e-5 and found["capped"] == 1
        plain = summary(data, "wedge")
        assert abs(plain["mean"] - 1.3523) > 0.05 and plain["cap"] is None
        assert {k: found[k] for k in COUNTS} == {k: plain[k] for k in COUNTS}  # RF-3


# ------------------------------------------------------------ RF-1, RF-1b, RF-1c: the operation and the report


def _workspace():
    from _probabilistic import tutorial_5
    from test_probabilistic_api import _workspace as computed

    workspace, pid = computed(tutorial_5(samples=8), compute=True)
    rows = workspace.get(pid).results["wedge"].data["wedges"]
    rows[0]["fs"], rows[1]["fs"] = 300.0, math.inf
    return workspace, pid, rows


def _summaries(workspace, pid, **given):
    return call(workspace, "probabilistic_summary", project_id=pid, **given)["summaries"]


def test_rf1_the_operation_caps_by_default_and_says_how_many():
    workspace, pid, rows = _workspace()
    found = _summaries(workspace, pid)
    assert [found[a]["cap"] for a in ("wedge", "planar", "toppling")] == [100.0, 100.0, None]
    assert [found[a]["capped"] for a in ("wedge", "planar", "toppling")] == [2, 0, 0]
    values = [min(r["fs"], 100.0) for r in rows]
    assert abs(found["wedge"]["mean"] - sum(values) / len(values)) < 1e-12
    assert max(r["fs"] for r in rows if math.isfinite(r["fs"])) == 300.0  # RF-3: the table keeps its value


def test_rf1c_another_cap_and_none():
    workspace, pid, rows = _workspace()
    given = _summaries(workspace, pid, cap=50)
    assert [given[a]["cap"] for a in ("wedge", "planar", "toppling")] == [50.0, 50.0, None]
    assert _summaries(workspace, pid, cap=5, analysis="toppling")["toppling"]["cap"] == 5.0  # asked for it by name
    plain = _summaries(workspace, pid, uncapped=True)
    finite = [r["fs"] for r in rows if math.isfinite(r["fs"])]
    assert plain["wedge"]["cap"] is None and plain["wedge"]["capped"] == 0
    assert abs(plain["wedge"]["mean"] - sum(finite) / len(finite)) < 1e-12
    try:
        _summaries(workspace, pid, cap=50, uncapped=True)
    except ProjectError as error:
        assert "not both" in str(error)
    else:
        raise AssertionError("a cap and none at once")


def test_rf1_the_report_gives_the_statistics_of_the_operation_and_says_the_cap():
    from test_report_api import _report, _text

    workspace, pid, _rows = _workspace()
    found = _summaries(workspace, pid)
    text = _text(_report(workspace, pid))
    assert f"Mean FS (capped at 100) {found['wedge']['mean']:.3f}" in text
    assert f"Mean FS (finite factors) {found['toppling']['mean']:.3f}" in text
    assert "2 factors of safety of 100 or more count as 100 in the mean" in text
    assert "1 block is stable whatever the forces (FS ∞): it is counted as stable and takes the cap" in text


# ------------------------------------------------------------ RF-2: the dialogs of the charts


def _editor(kind: str, initial: dict | None = None):
    from ogr_suprablock.gui.charts.dialogs import ChartEditor

    qapp()
    variables = [{"key": key, "name": key, "unit": "", "quantity": quantity, "sampled": False, "input": False}
                 for key, quantity in (("fs", "safety_factor"), ("volume", "volume"))]
    return ChartEditor(kind, {a: {"variables": variables} for a in ("wedge", "planar", "toppling")}, None,
                       initial=initial)


def _choose(box, key: str) -> None:
    box.setCurrentIndex(box.findData(key))


def test_rf2_the_histogram_and_the_cumulative_propose_the_cap():
    for kind in ("histogram", "cumulative"):
        editor = _editor(kind)
        assert editor.values()["cap"] == 100.0, kind
        _choose(editor.failure, "toppling")
        assert editor.values()["cap"] is None and editor.cap_box.isEnabled(), kind
        _choose(editor.failure, "planar")
        assert editor.values()["cap"] == 100.0, kind
    assert _editor("scatter").values()["cap"] is None


def test_rf2_the_cap_comes_back_with_the_factor_of_safety():
    editor = _editor("histogram")
    _choose(editor.variable, "volume")
    assert editor.values()["cap"] is None and not editor.cap_box.isEnabled()
    _choose(editor.variable, "fs")
    assert editor.values()["cap"] == 100.0
    editor.cap_box.setChecked(False)
    _choose(editor.variable, "volume")
    _choose(editor.failure, "planar")
    _choose(editor.variable, "fs")
    assert editor.values()["cap"] is None  # what the user took away stays away


def test_rf2_change_chart_data_keeps_what_was_asked():
    asked = {**_editor("histogram").values(), "cap": None}
    assert _editor("histogram", asked).values()["cap"] is None
    assert _editor("histogram", {**asked, "cap": 20.0}).values()["cap"] == 20.0
    again = _editor("histogram", {**asked, "variable": "volume"})  # of another datum: it said nothing of the cap
    _choose(again.variable, "fs")
    assert again.values()["cap"] == 100.0


# ------------------------------------------------------------ RF-4: the wedges of almost no volume

#: tutorial 2: two of its joints (dip, dip direction), the volume (m³) and the factor of safety of their wedge
SLIVERS = (((42.0, 178.0), (48.0, 185.0), 7.61359923398419e-05, 0.630469699251932),
           ((61.0, 206.0), (60.0, 182.0), 5.37138950433815e-05, 0.412306481773606),
           ((64.0, 202.0), (58.0, 191.0), 1.04926874472904e-04, 0.437538230602789))
SLOPE = Slope(face=SlopeFace(60.0, 195.0, 20.0, False, False, 25.0), upper_face=UpperFace(0.0, 195.0, True, 7.5),
              material=Material(unit_weight=25.0))


def test_rf4_the_wedges_of_almost_no_volume_are_those_of_the_reference():
    """The table of tutorial 2 (15 digits): volume and factor of safety to 1e-6."""

    for first, second, volume, fs in SLIVERS:
        joints = with_family(default_joints(), 0, orientations=(Orientation(*first, "p1"), Orientation(*second, "p1")))
        [wedge] = wedge_results(SLOPE, joints)["wedges"]
        assert abs(wedge["volume"] / volume - 1.0) < 1e-6, (first, second, wedge["volume"])
        assert abs(wedge["fs"] / fs - 1.0) < 1e-6, (first, second, wedge["fs"])


def test_rf4_the_whole_tutorial_2_has_the_wedges_of_the_reference():
    """Its 111 orientations, the first fifteen with c = 4 kPa, φ = 30° and a waviness of 4°: 2300 wedges, 47 of them cut
    at 100 by the reference, which here keep their value (RF-3)."""

    from test_joints_import import sample

    from ogr_suprablock.core.joints.importing import ImportOptions, imported, read_joint_file

    joints = default_joints()
    rough = JointProperty("p2", "p2", "#56b4e9", parameters={**default_parameters(), "mohr_coulomb": (4.0, 30.0, 0.0)}, waviness=4.0)
    joints = replace(joints, properties=joints.properties + (rough,))
    options = ImportOptions(planes="poles", keep_sets=False, target="f1", replace=True)
    joints = imported(joints, read_joint_file(sample("Tutorial 2", "Tutorial 2")), options).joints
    seen = joints.families[0].orientations
    assert len(seen) == 111
    joints = with_family(joints, 0, orientations=tuple(replace(o, property="p2" if i < 15 else "p1")
                                                       for i, o in enumerate(seen)))
    data = wedge_results(SLOPE, joints)
    factors = [w["fs"] for w in data["wedges"]]
    assert len(factors) == 2300 and sum(f > 100.0 for f in factors) == 47 and max(factors) > 890.0
    assert abs(data["min_fs"] - 0.40817) < 5e-6
