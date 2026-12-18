# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-12 (spec 015, RF-18 to RF-21; spec 005, RF-22): blocks of no volume that count as the others.

- A minimum volume, a minimum weight or both, next to the failure mode filter: the wedges and planar blocks smaller
  than one of them are left out of the results (the table, the critical block and the least factor, the statistics,
  the charts, the sensitivity, the optimized support and the bench design), in each sample too, and count as valid
  blocks that do not fail; the program says how many (RF-1, RF-2). No minimum by default; a file of version 18 opens
  without one (RF-3).
- A joint whose true dip is that of the slope face or steeper forms no planar block: it does not daylight (RF-4;
  Hoek and Bray 1981, ch. 7: ψp < ψf).

External criteria (rule 1): the batch results of tutorial 2 of the reference program (not named: rule 9; read by
:func:`test_probabilistic_validation.batch`, the project by its name under `../Referencias/`, skipped when it is not
there): its 35 planar blocks and their least factor; the help of tutorial 10 of its wedge program (1 kN: probability
of failure 0.2629, 7607 valid wedges of 10 000); the closed forms of a plane as steep as the face. Not to be changed
to make a change pass (AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import math
from dataclasses import replace

import test_toppling_analysis as toppling_cases
from _gui import program
from _probabilistic import tutorial_5
from test_bench_validation import _wedge_tutorial_10
from test_probabilistic_validation import REFERENCES, batch
from test_report_r01_10 import _computed, _items, _report

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.bench.model import Bench
from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.modes.model import MinimumSize, ModeFilter, SizeLimit
from ogr_suprablock.core.planar.analysis import options_of as planar_options
from ogr_suprablock.core.planar.analysis import planar_results
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.model import Slope, SlopeFace, UpperFace

#: the processes of the probabilistic runs of these tests (as test_bench_validation)
PROCESSES = 4
#: a face of 60° dipping to 195°, 20 m high and 25 m long, with a horizontal upper face (that of tutorial 2)
SLOPE = Slope(face=SlopeFace(60.0, 195.0, 20.0, False, False, 25.0), upper_face=UpperFace(0.0, 195.0, False, 10.0))
#: a plane of 45° (a large block), one of 59.9° striking 11° off the face (a sliver of about a cubic metre), one of 60°
#: (the dip of the face) and one of 61° whose dip in section is under 60° (59.9°)
PLANES = ((45.0, 195.0), (59.9, 206.0), (60.0, 206.0), (61.0, 212.0))


def _joints(planes=PLANES):
    return toppling_cases.toppling_joints(planes, 2.0, toppling_cases.prop("p1", 0.0, 35.0))


def _planar(minimum=None, mode_filter=None, slope=SLOPE, planes=PLANES, orientation="true_dip"):
    options = replace(planar_options(default_project("metric_kpa").section("settings")), minimum=minimum,
                      mode_filter=mode_filter, orientation=orientation)
    return planar_results(slope, _joints(planes), options)


def _with_minimum(project, volume=None, weight=None):
    minimum = MinimumSize(volume=SizeLimit(volume is not None, volume or 0.1),
                          weight=SizeLimit(weight is not None, weight or 1.0))
    return project.with_section("mode_filter", replace(project.section("mode_filter"), minimum=minimum))


# ------------------------------------------------------------ RF-4: a plane as steep as the face


def test_a_joint_as_steep_as_the_face_forms_no_planar_block():
    """RF-4: 60/206 on a face of 60° (its dip in section 59.5°) and 61/212 (59.9° in section) form no block, and say
    why; 59.9/206 and 45/195 do. With the apparent dip the plane is its projection: 60/206 dips 59.5° and forms one."""

    data = _planar()
    assert [b["joint"] for b in data["blocks"]] == [1, 2]
    skipped = {s["joint"]: s["reason"] for s in data["skipped"]}
    assert set(skipped) == {3, 4}
    for joint, dip in ((3, "60"), (4, "61")):
        assert skipped[joint]["code"] == "planar.steeper_than_face", skipped[joint]
        assert skipped[joint]["fields"]["dip"] == dip and skipped[joint]["fields"]["face"] == "60"
    assert "does not daylight" in skipped[3]["message"]
    projected = _planar(orientation="apparent_dip")
    assert 3 in [b["joint"] for b in projected["blocks"]]


def test_tutorial_2_forms_the_planar_blocks_of_the_reference():
    """RF-4: the 111 joints of tutorial 2 form the 35 planar blocks of the reference, its least factor 0.420727 (the
    three of 60°, joints 32, 58 and 68, gave 0.4043 and are said not to daylight)."""

    from ogr_suprablock.core.project.compute import ANALYSES

    name = "T02_Tutorial_2_-_Importing_a_Dips_File"
    reference = batch(name)["planar"]
    found = sorted(REFERENCES.rglob(f"{name}.ogrsb"))
    assert found, f"the project {name!r} is not under {REFERENCES}"
    workspace = Workspace(auto_compute=False)
    pid = call(workspace, "project_open", path=str(found[0]))["project_id"]
    project = workspace.get(pid).project
    data = ANALYSES["planar"].compute(project, lambda: False, None)
    names = {f"Joint {b['joint']}" for b in data["blocks"]}
    assert names == {r["Joint Info"] for r in reference}, sorted(names ^ {r["Joint Info"] for r in reference})
    least = min(float(r["Factor of Safety"]) for r in reference)
    assert abs(data["min_fs"] - least) <= 1e-6, (data["min_fs"], least)
    skipped = {s["joint"]: s["reason"]["code"] for s in data["skipped"]}
    assert all(skipped.get(j) == "planar.steeper_than_face" for j in (32, 58, 68)), skipped


# ------------------------------------------------------------ RF-1: the blocks left out


def test_the_minimum_volume_leaves_out_the_smaller_blocks():
    """RF-1: with 2 m³, the sliver of 59.9° (1.19 m³) is left out with its reason; the critical block and the least
    factor are those of the large one; the result keeps the minimum used."""

    whole = _planar()
    assert len(whole["blocks"]) == 2 and abs(whole["min_fs"] - 0.405896) < 1e-5
    data = _planar(minimum={"volume": 2.0})
    assert [b["joint"] for b in data["blocks"]] == [1]
    assert [(b["joint"], b["excluded_by"]) for b in data["excluded"]] == [(2, "minimum_size")]
    assert data["critical"] == 1 and abs(data["min_fs"] - whole["blocks"][0]["fs"]) < 1e-12
    assert data["minimum_size"] == {"volume": 2.0, "weight": None}
    assert _planar()["minimum_size"] == {"volume": None, "weight": None}


def test_the_minimum_weight_and_the_block_per_metre():
    """RF-1: the weight (kN) as the volume; per metre (a slope length of 1 m given since review R01-25, RF-2), the
    volume and the weight per metre (spec 015, decision 2): 1.18 m³ leaves out the sliver per metre (1.170 m³/m) and
    not the one 25 m long (1.191 m³), which an automatic length gives too."""

    data = _planar(minimum={"weight": 50.0})
    assert [b["joint"] for b in data["excluded"]] == [2] and data["minimum_size"] == {"volume": None, "weight": 50.0}
    assert [b["joint"] for b in _planar(minimum={"weight": 20.0})["blocks"]] == [1, 2]
    assert [b["joint"] for b in _planar(minimum={"volume": 1.18})["blocks"]] == [1, 2]
    per_metre = replace(SLOPE, face=replace(SLOPE.face, use_default_length=False, length=1.0))
    assert [b["joint"] for b in _planar(minimum={"volume": 1.18}, slope=per_metre)["blocks"]] == [1]
    automatic = replace(SLOPE, face=replace(SLOPE.face, use_default_length=True, length=1.0))
    assert [b["joint"] for b in _planar(minimum={"volume": 1.18}, slope=automatic)["blocks"]] == [1, 2]
    # the two: a block smaller than either is left out
    assert [b["joint"] for b in _planar(minimum={"volume": 0.5, "weight": 50.0})["blocks"]] == [1]


def test_the_size_is_looked_at_before_the_mode_and_every_reason_of_no_block():
    """RF-1, RF-2: a small block that the mode filter would exclude too is left out for its size (it counts as valid,
    the mode filter's as invalid); with every block out, the reason says which did it."""

    mode = ModeFilter(applied=True, joint_1=False)  # a planar block slides on joint 1 only: every one excluded
    data = _planar(minimum={"volume": 2.0}, mode_filter=mode)
    assert {b["joint"]: b["excluded_by"] for b in data["excluded"]} == {1: "joint_1", 2: "minimum_size"}
    assert data["reason"]["code"] == "filter_size.all_excluded"
    assert _planar(mode_filter=mode)["reason"]["code"] == "filter.all_excluded"
    only_size = _planar(minimum={"volume": 1e6})
    assert not only_size["blocks"] and only_size["reason"]["code"] == "size.all_excluded"
    assert only_size["reason"]["message"] == "Every block is smaller than the minimum size"


def test_the_wedges_of_the_project_take_the_minimum_of_its_mode_filter():
    """RF-1: the default wedge (245.6 m³, 6385.71 kN) through the project, as the host of the calculation computes
    it: kept with 6000 kN, left out with 7000 kN or 300 m³."""

    from ogr_suprablock.core.project.compute import ANALYSES

    project = default_project("metric_kpa")
    for volume, weight, kept in ((None, 6000.0, True), (None, 7000.0, False), (300.0, None, False)):
        data = ANALYSES["wedge"].compute(_with_minimum(project, volume, weight), lambda: False, None)
        assert bool(data["wedges"]) is kept, (volume, weight)
        if not kept:
            assert data["excluded"][0]["excluded_by"] == "minimum_size"
            assert data["reason"]["code"] == "size.all_excluded"


def test_the_optimization_of_the_support_sees_the_minimum():
    """RF-1 (rule 7): the least factor the search of the spacing reaches for is that of the blocks kept: the sliver
    (0.406) governs without the minimum, the large block (0.700) with it."""

    from ogr_suprablock.core.support.optimize import _least_fs

    project = default_project("metric_kpa").with_section("slope", SLOPE).with_section("joints", _joints(PLANES[:2]))
    settings = project.section("settings")
    project = project.with_section("settings", replace(settings, analyses={"wedge": False, "planar": True,
                                                                          "toppling": False}))
    support = project.section("support")
    assert abs(_least_fs(project, support)["planar"] - 0.405896) < 1e-5
    assert abs(_least_fs(_with_minimum(project, volume=2.0), support)["planar"] - 0.700208) < 1e-5


def _summary(project, analysis="wedge"):
    from ogr_suprablock.core.probabilistic.run import run

    data = run(project, analysis, count=PROCESSES)
    return data, data["probabilistic"]["summary"]


def test_the_blocks_left_out_count_as_valid_blocks_that_do_not_fail():
    """RF-1 (identities of spec 012): the same samples with a minimum and without one generate as many blocks and have
    as many valid ones; those that fail are those without it but the small ones that failed; the statistics of the
    factor leave the small ones out."""

    project = tutorial_5(300, "monte_carlo")
    _plain, without = _summary(project)
    small = sorted(r["volume"] for r in _plain["wedges"])[20]  # about twenty wedges under it
    data, found = _summary(_with_minimum(project, volume=small))
    left = [r for r in data["excluded"] if r.get("excluded_by") == "minimum_size"]
    assert len(left) == found["discarded"] == sum(1 for r in _plain["wedges"] if r["volume"] < small) > 0
    assert found["generated"] == without["generated"] and found["valid"] == without["valid"]
    assert found["invalid"] == without["invalid"]
    failing_small = sum(1 for r in left if r["fs"] is not None and r["fs"] < 1.0)
    assert found["failed"] == without["failed"] - failing_small
    assert found["stable"] == without["stable"] + failing_small
    assert abs(found["probability_of_sliding"] - found["failed"] / found["valid"]) < 1e-12
    assert found["finite"] + found["infinite"] == without["finite"] + without["infinite"] - len(left)


def test_the_wedge_tutorial_10_with_its_minimum_weight():
    """RF-1: the tutorial with 1 kN, 10 000 samples against its 10 000: the probability of failure 0.2629 within 3
    combined standard errors (0.0187) and the valid wedges 7607 within 3 combined standard errors (181); counted as
    invalid, the valid ones would fall by the hundred left out."""

    project = _wedge_tutorial_10(10000).with_section("bench", Bench())
    data, found = _summary(_with_minimum(project, weight=1.0))
    assert found["generated"] == 10000 and found["discarded"] > 50, found
    tolerance = 3.0 * math.sqrt(2.0) * math.sqrt(0.2629 * 0.7371 / 10000)
    assert abs(found["probability_of_failure"] - 0.2629) <= tolerance, found["probability_of_failure"]
    valid = 3.0 * math.sqrt(2.0) * math.sqrt(10000 * 0.7607 * 0.2393)
    assert abs(found["valid"] - 7607) <= valid, found["valid"]
    assert found["probability_of_sliding"] < 0.3456 + 0.03


def test_the_bench_design_counts_them_as_valid_blocks_that_do_not_fail():
    """RF-1: in the bench design (spec 013), at 60°, the small wedges are valid blocks of their cell that never fail."""

    from ogr_suprablock.core.bench.aggregate import angle_summary
    from ogr_suprablock.core.bench.design import _rows_and_generated, angled
    from ogr_suprablock.core.probabilistic.variables import draw

    project = _wedge_tutorial_10(400)
    design = project.section("bench").design

    def at_60(model):
        model = angled(model, 60.0, design.bench_width)
        rows, generated = _rows_and_generated(model, "wedge", draw(project), lambda: False, None, PROCESSES)
        return rows, angle_summary("wedge", 60.0, design.bench_width, design, 1.0, rows, generated)

    rows, without = at_60(project)
    small = sorted(r["weight"] for r in rows)[10]
    kept, found = at_60(_with_minimum(project, weight=small))
    failing_small = sum(1 for r in rows if r["weight"] < small and r["fs"] < 1.0)
    assert failing_small > 0
    assert (found["generated"], found["valid"]) == (without["generated"], without["valid"])
    assert found["failed"] == without["failed"] - failing_small
    assert sum(found["cells"]["valid"]) == sum(without["cells"]["valid"])


# ------------------------------------------------------------ RF-3: none by default; the file


def test_there_is_no_minimum_by_default_and_a_file_of_version_18_opens_without_one():
    from _fakes import UNIT_KEYS, analyses
    from _shared import ROOT

    from ogr_suprablock.core.project import fileformat
    from ogr_suprablock.core.project.fingerprint import model_fingerprint
    from ogr_suprablock.core.scale.model import extra_options

    project = default_project("metric_kpa")
    assert project.section("mode_filter").minimum == MinimumSize() and MinimumSize().active() == {}
    assert extra_options(project, "wedge")["minimum"] is None
    assert extra_options(_with_minimum(project, weight=2.0), "planar")["minimum"] == {"weight": 2.0}
    assert fileformat.CURRENT_VERSION == 21
    with analyses():
        old = fileformat.from_bytes((ROOT / "tests" / "data" / "format_v18.ogrsb").read_bytes(), UNIT_KEYS)
        assert old.converted_from == 18 and old.project.section("mode_filter").minimum == MinimumSize()
    # a value not ticked changes no result: the fingerprint stays (spec 015, decision 12)
    untouched = replace(MinimumSize(), volume=SizeLimit(False, 7.0))
    other = project.with_section("mode_filter", replace(project.section("mode_filter"), minimum=untouched))
    assert model_fingerprint(other) == model_fingerprint(project)
    assert model_fingerprint(_with_minimum(project, volume=7.0)) != model_fingerprint(project)


def test_a_minimum_of_zero_is_refused():
    from ogr_suprablock.core.modes.section import MODE_FILTER

    written = MODE_FILTER.write(ModeFilter())
    for value in (0.0, -1.0, math.inf):
        written["minimum"]["volume"] = {"active": True, "value": value}
        try:
            MODE_FILTER.read(written, "mode_filter")
        except FieldError as error:
            assert error.path == "mode_filter.minimum.volume.value", error.path
        else:
            raise AssertionError(value)


# ------------------------------------------------------------ RF-2: the API, the table, the window, the report


def test_the_api_reads_and_merges_the_minimum_and_the_table_says_the_reason():
    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(default_project("metric_kpa")))
    got = call(workspace, "mode_filter_get", project_id=pid)
    assert got["minimum"] == {"volume": {"active": False, "value": 0.1}, "weight": {"active": False, "value": 1.0}}
    assert got["units"] == "metric_kpa"
    got = call(workspace, "mode_filter_set", project_id=pid, minimum={"volume": {"active": True, "value": 300.0}})
    assert got["minimum"]["volume"] == {"active": True, "value": 300.0}
    assert got["minimum"]["weight"] == {"active": False, "value": 1.0}  # merged, not replaced
    assert workspace.get(pid).history.steps()[-1] == "Mode filter"
    call(workspace, "compute", project_id=pid)
    table = call(workspace, "results_table", project_id=pid, analysis="wedge", excluded=True)
    assert table["rows"][0]["excluded"] and table["rows"][0]["texts"][-1] == "Smaller than the minimum size"
    assert table["message"] == "Every block is smaller than the minimum size"


def test_the_dialog_sets_the_minimum_and_the_status_bar_says_how_many():
    """RF-1, RF-2: the group of the minimum size acts without «Apply failure mode filter»; 0 is refused in line; the
    status bar says how many blocks it leaves out; the view says why there is no wedge; in Spanish too."""

    from ogr_ui.i18n import set_language
    from PySide6.QtWidgets import QLabel

    from ogr_suprablock.gui.scale.filter_dialog import ModeFilterEditor

    texts = {"en": ("Minimum block size", "Minimum volume (m³)", "Minimum size: 1 block left out",
                    "Wedge: every block is smaller than the minimum size", "toppling has no minimum size"),
             "es": ("Tamaño mínimo del bloque", "Volumen mínimo (m³)", "Tamaño mínimo: 1 bloque fuera",
                    "Cuña: todos los bloques son menores que el tamaño mínimo", "el vuelco no tiene tamaño mínimo")}
    for language, (group, volume, status, title, note) in texts.items():
        set_language(language)
        try:
            with program() as app:
                window = app.new_project()
                dialog = window.do_mode_filter()
                editor = dialog.findChild(ModeFilterEditor)
                assert not editor.applied.isChecked()
                assert editor.minimum_group.title() == group
                tick, box = editor.minimum_ticks["volume"], editor.minimum_boxes["volume"]
                assert tick.text() == volume and tick.isEnabled() and not box.isEnabled()
                assert note in " ".join(label.text() for label in editor.findChildren(QLabel))
                tick.setChecked(True)
                box.set_internal(0.0)
                assert editor.invalid_reason() != ""
                box.set_internal(300.0)  # the wedge, 245.6 m³, out; the planar block, 555.5 m³, kept
                assert editor.invalid_reason() == ""
                dialog.accept()
                assert window.document.project.section("mode_filter").minimum.active() == {"volume": 300.0}
                slot = window.status_slot("minimum_size")
                assert not slot.isHidden() and slot.text() == status, slot.text()
                assert window.status_slot("wedge").text() == title
                assert window.status_slot("mode_filter").isHidden()
        finally:
            set_language("en")


def test_the_report_says_the_minimum_and_how_many_it_leaves_out():
    project = _with_minimum(default_project("metric_kpa"), volume=300.0)
    # one block left out: its note in the singular (review R01-23, RF-3; it said «1 blocks smaller…»)
    for language, row, text, note in (("en", "Minimum block size", "volume: 300",
                                       "1 block smaller than the minimum size"),
                                      ("es", "Tamaño mínimo del bloque", "volumen: 300",
                                       "1 bloque menor que el tamaño mínimo")):
        workspace, pid = _computed(project)
        html = _report(workspace, pid, language)["html"]
        rows = {}
        paragraphs = []
        for kind, value in _items(html):
            if kind == "table":
                rows.update({r[0]: r[1] for r in value if len(r) == 2})
            elif isinstance(value, str):
                paragraphs.append(value)
        assert text in rows.get(row, ""), (row, rows.get(row))
        assert any(note in p and "1" in p for p in paragraphs), [p for p in paragraphs if "minim" in p]
    workspace, pid = _computed(default_project("metric_kpa"))
    rows = {}
    for kind, value in _items(_report(workspace, pid)["html"]):
        if kind == "table":
            rows.update({r[0]: r[1] for r in value if len(r) == 2})
    assert rows.get("Minimum block size") == "None", rows.get("Minimum block size")
