# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-14: the optimization of a bolt pattern with many wedges (its time, and that no number moves) and the spacing the
dialog keeps when it is unticked.

The search tried each spacing with the whole result of every wedge and the geometry of the slope computed again for each
one; now the tries take of each wedge what the search reads and the heads are placed for all the wedges at once."""

from __future__ import annotations

import math
import time
from dataclasses import replace

import numpy as np

from ogr_suprablock.core.joints.model import Orientation
from ogr_suprablock.core.modes.model import ModeFilter
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.support import blocks, layout
from ogr_suprablock.core.support.model import UPPER_FACE, BoltPattern, SpotBolt, Support
from ogr_suprablock.core.support.optimize import resolved_support
from ogr_suprablock.core.wedge import analysis as wedge

from test_support_forces import simple
from test_support_optimize import PATTERN, _project

TIMED = ("test_a_search_with_hundreds_of_wedges_takes_seconds",)


def _many(joints: int, support: Support | None = None):
    """The project of the optimization tests with ``joints`` joints of both sides of its slope, every pair a wedge or
    the reason it is none (a fixed set: no random numbers)."""

    project = _project(1.0)
    section = project.section("joints")
    family = section.families[0]
    given = [replace(family.orientations[0], dip=35.0 + (7 * k) % 35, dip_direction=(130.0 + (11 * k) % 110) % 360.0)
             for k in range(joints)]
    assert isinstance(given[0], Orientation)
    project = project.with_section("joints", replace(section, families=(replace(family, orientations=tuple(given)),)))
    return project if support is None else project.with_section("support", support)


def _wedges(project, **options) -> dict:
    return wedge.wedge_results(project.section("slope"), project.section("joints"),
                               replace(wedge.options_of(project.section("settings")),
                                       support=project.section("support"), **options))


# ------------------------------------------------------------ T2: the wedge (RF-1, RF-1b, RF-1c)


def test_a_brief_result_is_the_whole_one_with_less_of_each_wedge():
    """RF-1b: the same wedges, numbers, factors, modes, critical one and excluded ones; also with the mode filter and
    the minimum size, which leave out the same."""

    project = _many(16)
    whole = _wedges(project)
    volumes = sorted(w["volume"] for w in whole["wedges"])
    assert len(volumes) > 20
    middle = volumes[len(volumes) // 2]
    left_out = 0
    for extra in ({}, {"minimum": {"volume": middle}}, {"mode_filter": ModeFilter(applied=True, both=False)},
                  {"mode_filter": ModeFilter(applied=True, joint_1=False, stable=False), "minimum": {"volume": volumes[3]}}):
        whole, brief = _wedges(project, **extra), _wedges(project, brief=True, **extra)
        for key in ("critical", "min_fs", "skipped", "reason"):
            assert whole[key] == brief[key], (extra, key)
        for rows in ("wedges", "excluded"):
            assert len(whole[rows]) == len(brief[rows])
            for a, b in zip(whole[rows], brief[rows]):
                assert {key: a[key] for key in b} == b
        left_out += len(brief["excluded"])
        assert not whole["wedges"] or "areas" in whole["wedges"][0] and "areas" not in brief["wedges"][0]
    assert left_out > 0


def test_the_geometry_of_the_slope_is_not_computed_for_each_wedge():
    """RF-1c: as many times with many wedges as with few (it was once more for each one, 3/4 of the calculation)."""

    counted = []
    original = wedge.slope_geometry

    def counting(slope):
        counted.append(1)
        return original(slope)

    wedge.slope_geometry = counting
    try:
        times = []
        for joints in (4, 14):
            counted.clear()
            found = _wedges(_many(joints))
            times.append((len(counted), len(found["wedges"])))
    finally:
        wedge.slope_geometry = original
    (few, few_wedges), (many, many_wedges) = times
    assert many_wedges > few_wedges and few == many == 1, times


# ------------------------------------------------------------ T3: the heads of all the wedges at once (RF-1b)


def test_each_wedge_takes_the_same_bolts_alone_and_with_the_others():
    """RF-1b: two patterns, one on each face, and two spot bolts: the bolts of each wedge, one by one and in order, are
    those of the wedge computed alone."""

    support = Support((simple(100.0),), (replace(PATTERN, optimize=False, horizontal_spacing=2.0, vertical_spacing=1.5,
                                                 horizontal_offset=0.3),
                                         BoltPattern("b1", 15.0, face=UPPER_FACE, horizontal_spacing=2.5,
                                                     vertical_spacing=2.0)),
                      (SpotBolt("b1", 20.0, horizontal=0.0, vertical=2.0), SpotBolt("b1", 20.0, horizontal=1.0,
                                                                                    vertical=4.0)))
    project = _many(12, support)
    together = _wedges(project)["wedges"]
    assert len({len(w["support"]["bolts"]) for w in together}) > 3
    sources = set()
    for w in together:
        [alone] = _wedges(project, only=(tuple(w["joints"]),))["wedges"]
        assert alone["support"] == w["support"], w["joints"]
        assert math.isclose(alone["fs"], w["fs"], rel_tol=1e-12)
        sources |= {b["source"] for b in w["support"]["bolts"]}
    assert {"pattern:1", "pattern:2"} <= sources and any(s.startswith("spot_bolt") for s in sources), sources


def test_the_heads_on_a_polygon_are_those_counted_one_by_one():
    """RF-1b: the heads i·Sh + dh, j·Sv + dv with j ≥ 0 in a triangle and in a quadrilateral, against each point of the
    grid tried with the sides of the polygon written here; the same when they are placed a few at a time."""

    project = _project(1.0)
    slope = project.section("slope")
    from ogr_suprablock.core.slope.geometry import slope_geometry

    geometry = slope_geometry(slope)
    pattern = replace(PATTERN, optimize=False, horizontal_spacing=0.7, vertical_spacing=0.9, horizontal_offset=0.2,
                      vertical_offset=0.1)
    [source] = layout.sources(Support((simple(100.0),), (pattern,)), geometry)
    frame = layout.frame(geometry, slope.origin, "slope_face")
    corners = [[(-4.0, 0.0), (5.0, 0.0), (1.0, 11.0), (-4.0, 0.0)], [(-2.0, -1.0), (6.0, 0.5), (7.0, 6.0), (-3.0, 5.0)]]
    given = np.array(corners)
    polygons = blocks._Polygons(np.array([3, 8]), given[..., 0], given[..., 1], np.array([11.0, 10.0]))
    expected = []
    for row, points in zip((3, 8), corners):
        for i in range(-30, 31):
            for j in range(0, 31):
                u, w = 0.7 * i + 0.2, 0.9 * j + 0.1
                sides = [(b[0] - a[0]) * (w - a[1]) - (b[1] - a[1]) * (u - a[0])
                         for a, b in zip(points, points[1:] + points[:1])]
                if min(sides) >= 0.0:
                    expected.append((row, round(u, 6), round(w, 6)))
    most = blocks._HEADS
    try:
        for size in (most, 7):
            blocks._HEADS = size
            rows, heads = blocks._heads_on(source, frame, polygons)
            u, w = frame.coordinates(heads)
            assert [(r, round(a, 6), round(b, 6)) for r, a, b in zip(rows.tolist(), u.tolist(), w.tolist())] == \
                expected
    finally:
        blocks._HEADS = most
    assert len(expected) > 100


def test_a_search_with_hundreds_of_wedges_takes_seconds():
    """RF-1: the search over some hundreds of wedges."""

    project = _many(60)
    began = time.perf_counter()
    _support, said = resolved_support(project)
    taken = time.perf_counter() - began
    assert said["horizontal_spacing"] is not None and len(_wedges(project, brief=True)["wedges"]) > 200
    assert taken < 10.0, taken


# ------------------------------------------------------------ T4: the spacing when it is unticked (RF-2)


def _spacing(editor) -> tuple[float, float]:
    return tuple(editor.boxes[name].internal_value() for name in ("horizontal_spacing", "vertical_spacing"))


def _untick(editor) -> None:
    from _gui import qapp

    editor.optimize.setChecked(False)
    qapp().processEvents()


def test_unticking_the_optimization_keeps_the_spacing_it_applied():
    """RF-2: the boxes and what is applied take the spacing found, whole (4/3 m, not what the box shows), and with it
    fixed the factors of safety are those of the optimization; also when the results are no longer of the model."""

    from _gui import program
    from PySide6.QtWidgets import QDialogButtonBox

    with program() as app:
        app.set_auto_compute(False)
        window = app.new_project()
        window.document.edit("R02-14", _project(1.0, replace(PATTERN, layout="rectangle", ratio=1.5)))
        window.run("compute")
        found = window.document.results["wedge"].data["optimization"]
        spacing = (found["horizontal_spacing"], found["vertical_spacing"])
        assert spacing != (0.5, 0.5)
        least = {key: result.data["min_fs"] for key, result in window.document.results.items()}
        window.do_bolt_patterns()
        editor = window.support_dialog.editor
        assert _spacing(editor) == (PATTERN.horizontal_spacing, PATTERN.vertical_spacing)
        _untick(editor)
        assert _spacing(editor) == spacing and editor.boxes["horizontal_spacing"].isEnabled()
        window.support_dialog.buttons.button(QDialogButtonBox.Ok).click()
        [pattern] = window.document.project.section("support").patterns
        assert not pattern.optimize and (pattern.horizontal_spacing, pattern.vertical_spacing) == spacing
        fixed = compute(window.document.project)
        assert {key: result.data["min_fs"] for key, result in fixed.items()} == least
        # the results are stale (another design factor), and the last spacing is still the one kept
        window.document.edit("R02-14", _project(1.2, replace(PATTERN, layout="rectangle", ratio=1.5)))
        window.do_bolt_patterns()
        editor = window.support_dialog.editor
        assert editor.applied_note.text().endswith("not computed yet")
        _untick(editor)
        assert _spacing(editor) == spacing
        window.support_dialog.reject()


def test_unticking_without_a_spacing_found_leaves_the_boxes_as_they_were():
    """RF-2b."""

    from _gui import program

    with program() as app:
        app.set_auto_compute(False)
        window = app.new_project()
        window.document.edit("R02-14", _project(1.0, replace(PATTERN, horizontal_spacing=2.0, vertical_spacing=1.75)))
        window.do_bolt_patterns()
        editor = window.support_dialog.editor
        _untick(editor)
        assert _spacing(editor) == (2.0, 1.75)
        window.support_dialog.reject()


def test_apply_gives_the_dialog_the_spacing_just_found():
    """RF-2c: ticked, applied and unticked without closing the dialog."""

    from _gui import program, qapp
    from PySide6.QtWidgets import QDialogButtonBox

    with program() as app:
        app.set_auto_compute(True)
        window = app.new_project()
        window.document.edit("R02-14", _project(1.0, replace(PATTERN, optimize=False)))
        window.do_bolt_patterns()
        editor = window.support_dialog.editor
        editor.optimize.setChecked(True)
        window.support_dialog.buttons.button(QDialogButtonBox.Apply).click()
        qapp().processEvents()
        assert "2 × 2 m" in editor.applied_note.text(), editor.applied_note.text()
        _untick(editor)
        assert _spacing(editor) == (2.0, 2.0)
        window.support_dialog.reject()


# ------------------------------------------------------------ T5: one search at a time (RF-3)


def test_nothing_can_be_edited_while_the_spacing_is_searched():
    """RF-3: the search runs in the background behind a dialog modal to the whole program, so no edit can start another;
    the window says it is busy, which is what an agent is answered."""

    from _gui import program, qapp
    from PySide6.QtCore import Qt, QTimer

    with program() as app:
        app.set_auto_compute(False)
        window = app.new_project()
        window.document.edit("R02-14", _project(1.0, force=103.0))  # a model not searched yet
        window._tasks_threaded = True  # as with a display: off screen it would compute inline
        seen = []

        def look() -> None:
            dialog = qapp().activeModalWidget()
            if window.task_worker is not None and dialog is not None:
                seen.append((dialog.windowModality(), window.busy()))

        timer = QTimer()
        timer.timeout.connect(look)
        timer.start(5)
        try:
            window.recompute()
        finally:
            timer.stop()
            window._tasks_threaded = False
        assert seen and all(modality == Qt.WindowModality.ApplicationModal and busy for modality, busy in seen)
        found = window.document.results["wedge"].data["optimization"]
        assert math.isfinite(found["horizontal_spacing"]) and window.task_worker is None
