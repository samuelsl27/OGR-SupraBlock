# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 012 in the window, off screen: the page «Statistics» (RF-1), the buttons of the distributions (RF-2), the
statistics of the joints (RF-3 to RF-5, RF-20), the title, the table and the block in view (RF-15, RF-16), the
summary (RF-14, RF-17, RF-19) and what is grey in a probabilistic analysis (RF-18)."""

from __future__ import annotations

from dataclasses import replace

from _gui import answers, program, qapp
from _probabilistic import tutorial_5
from PySide6.QtGui import QGuiApplication

from ogr_coreblock.statistics import Distribution as Kind
from ogr_coreblock.ui.editors.model import DistributionValue
from ogr_ui.i18n import set_language
from ogr_ui.testing import menus

from ogr_suprablock.core.probabilistic.distribution import Distribution


def _probabilistic(window, project=None, samples=6):
    document = window.document
    project = project or tutorial_5(samples=samples)
    document.edit("Tutorial 5", project)
    window.changed()


def _settings(window, **values):
    document = window.document
    project = document.project
    document.edit("Settings", project.with_section("settings", replace(project.section("settings"), **values)))
    window.changed()


# ------------------------------------------------------------ T17: the page «Statistics» (RF-1)


def test_the_page_of_the_statistics_changes_the_model_in_one_step():
    with program() as app:
        window = app.new_project()
        window.do_project_settings()
        dialog = window.settings_dialog
        page = dialog.page("Statistics")
        assert page.values() == {"probabilistic": False, "sampling": "latin_hypercube", "samples": 1000,
                                 "constant_seed": True, "seed": 10116}
        assert not page.sampling.isEnabled() and "probabilistic" in page.sampling.property("disabled_reason")
        page.kind.setCurrentIndex(1)
        page.samples.setValue(8)
        page.variable.setChecked(True)
        assert page.sampling.isEnabled() and not page.seed.isEnabled() and page.seed.property("disabled_reason")
        dialog.accept()
        settings = window.document.project.section("settings")
        assert settings.probabilistic and settings.samples == 8 and not settings.constant_seed
        assert window.document.history.steps() == ["Project settings"]
        assert "probabilistic" in window.document.results["wedge"].data  # computed in the background


def test_more_than_100000_samples_ask_first():
    asked = []
    with program() as app:
        window = app.new_project()
        app.set_auto_compute(False)
        with answers(ask_many_samples=lambda _w, samples, minutes: asked.append((samples, minutes)) or False):
            window.apply_settings({"probabilistic": True, "samples": 200_000})
        assert asked and asked[0][0] == 200_000 and not window.document.project.section("settings").probabilistic
        with answers(ask_many_samples=lambda *_a: True):
            window.apply_settings({"probabilistic": True, "samples": 200_000})
        assert window.document.project.section("settings").samples == 200_000


# ------------------------------------------------------------ T18, T19: the buttons of the distributions (RF-2)


def test_the_buttons_of_the_distributions_only_in_probabilistic_and_their_value_reaches_the_model():
    from ogr_suprablock.gui.slope_dialogs import SlopeGeometryEditor

    with program() as app:
        window = app.new_project()
        app.set_auto_compute(False)
        window.do_slope_geometry()
        assert window.slope_dialog.editor.distributions == {}
        window.slope_dialog.reject()
        _settings(window, probabilistic=True)
        window.do_slope_geometry()
        editor: SlopeGeometryEditor = window.slope_dialog.editor
        assert set(editor.distributions) == {"face.dip", "face.dip_direction", "face.height", "face.length",
                                             "upper_face.dip", "upper_face.dip_direction", "upper_face.bench_width",
                                             "base.inclination", "tension_crack.dip", "tension_crack.dip_direction",
                                             "tension_crack.distance"}
        button = editor.distributions["face.dip"]
        assert button.text() == "—" and not editor.distributions["tension_crack.dip"].isEnabled()
        assert "crack" in editor.distributions["tension_crack.dip"].toolTip()
        dialog = button.open_dialog()
        assert dialog.editor.mean.internal_value() == 65.0  # the value of the datum, its mean
        dialog.editor.set_value(DistributionValue(Kind.NORMAL, 65.0, 3.0, 9.0, 9.0))
        dialog.apply()
        assert button.text() == "Normal, σ = 3"
        window.slope_dialog.apply()
        assert dict(window.document.project.section("slope").distributions) == {
            "face.dip": Distribution("normal", 3.0, 9.0, 9.0)}
        window.slope_dialog.reject()
        window.do_slope_properties()
        editor = window.slope_dialog.editor
        assert set(editor.distributions) == {"material.unit_weight"}
        assert set(editor.water.distributions) == {"ponded.elevation", "groundwater.elevation", "groundwater.hu",
                                                   "groundwater.percent"}  # R01-30, RF-6
        window.slope_dialog.reject()
        window.do_force_application()
        # R01-41, RF-5: the block toppling uses none of the ratios, so none has a distribution here
        assert set(window.load_dialog.editor.distributions) == set()
        window.load_dialog.reject()
        window.do_point_loads()
        loads = window.load_dialog.editor
        loads.add_rows(1)
        # the button after the note, which the orientation of review R01-25 moved one column
        loads.table.cellWidget(0, 10)._applied(DistributionValue(Kind.UNIFORM, 0.0, 0.0, 5.0, 5.0))
        window.load_dialog.apply()
        assert window.document.project.section("loads").point_loads[0].distribution.kind == "uniform"


# ------------------------------------------------------------ T20: the statistics of the joints (RF-3, RF-4, RF-20)


def test_the_statistics_of_the_orientations_and_the_properties_in_their_dialogs():
    import math

    with program() as app:
        window = app.new_project()
        app.set_auto_compute(False)
        window.do_joint_orientations()
        assert window.joint_dialog.editor.table.statistics()[0] == "none"
        window.joint_dialog.reject()
        _settings(window, probabilistic=True)
        window.do_joint_orientations()
        editor = window.joint_dialog.editor
        assert editor.table.statistics() == ("dip_dip_direction", "std")
        editor.table.set_statistics("fisher", "std")
        rows = list(editor.table.rows())
        rows[1] = rows[1].replace(dispersion=7.0)
        editor.table.set_rows(rows)
        window.joint_dialog.apply()
        family = window.document.project.section("joints").families[0]
        assert family.statistics == "fisher" and family.orientations[1].fisher == 7.0
        assert family.orientations[0].fisher is None and math.isnan(rows[0].dispersion)
        window.joint_dialog.reject()
        window.do_joint_properties()
        page = window.joint_dialog.editor
        item = page.editor.items()[0]
        changed = item.replace(distributions={"friction_angle": DistributionValue(Kind.NORMAL, 35.0, 2.0, 6.0, 6.0)},
                               correlate=True, correlation=-0.6)
        written = page.values()["properties"][0]
        assert written["statistics"]["distributions"] == {}
        from ogr_suprablock.gui.joint_dialogs import _from_editor

        found = _from_editor(changed)
        assert found["statistics"] == {"distributions": {"friction_angle": {
            "kind": "normal", "std": 2.0, "relative_minimum": 6.0, "relative_maximum": 6.0}}, "correlate": True,
            "correlation": -0.6, "random": "parameters",  # review R02-19: a new property draws its parameters
            "strength": {"distribution": "lognormal", "cv": 0.25}}
        window.joint_dialog.reject()


# ------------------------------------------------------------ T21: «Joint Statistics» (RF-5)


def test_the_joint_statistics_in_one_table_with_copy_paste_and_three_sigma():
    from ogr_suprablock.gui.probabilistic.joint_statistics import KIND, MAXIMUM, MINIMUM, STD, JointStatisticsEditor

    with program() as app:
        window = app.new_project()
        app.set_auto_compute(False)
        assert not window.actions_by_key["joint_statistics"].isEnabled()
        assert "probabilistic" in window.actions_by_key["joint_statistics"].statusTip()
        _probabilistic(window, tutorial_5(samples=4))
        window.refresh_actions()
        assert window.actions_by_key["joint_statistics"].isEnabled()
        window.do_joint_statistics()
        editor: JointStatisticsEditor = window.joint_statistics_dialog.editor
        assert editor.table.rowCount() == 8  # two properties of Mohr-Coulomb: 3 parameters and the waviness each
        assert editor.table.cellWidget(1, KIND).currentData() == "lognormal"  # the friction of property 1
        editor.table.cellWidget(4, KIND).setCurrentIndex(editor.table.cellWidget(4, KIND).findData("normal"))
        editor.table.item(4, STD).setText("1")
        editor.table.selectRow(4)
        editor.three_sigma()
        assert editor.table.item(4, MINIMUM).text() == "3" and editor.table.item(4, MAXIMUM).text() == "3"
        text = editor.text_of_rows()
        assert text.split("\t")[2] == "normal"
        editor.table.selectRow(6)
        editor.take_text(text)
        assert editor.table.cellWidget(6, KIND).currentData() == "normal"
        assert editor.invalid_reason() == ""
        window.joint_statistics_dialog.apply()
        joints = window.document.project.section("joints")
        assert dict(joints.properties[1].distributions)["cohesion"] == Distribution("normal", 1.0, 3.0, 3.0)
        assert window.document.history.steps()[-1] == "Joint properties"
        editor.table.cellWidget(0, KIND).setCurrentIndex(editor.table.cellWidget(0, KIND).findData("lognormal"))
        editor.table.item(0, STD).setText("1")
        editor.table.item(0, MAXIMUM).setText("1")
        assert "greater than 0" in editor.invalid_reason()  # a lognormal of a cohesion 0
        QGuiApplication.clipboard().clear()


# ------------------------------------------------------------ T22, T23: the title, the table and the block (RF-15, RF-16)


def test_the_title_the_table_and_the_block_of_a_sample():
    with program() as app:
        window = app.new_project()
        _probabilistic(window)
        views = window.views
        pane = views.all.panes["wedge"]
        data = window.document.results["wedge"].data
        summary = data["probabilistic"]["summary"]
        probability, formed = summary["probability_of_failure"], summary["probability_of_sliding"]
        assert summary["invalid"]  # R01-08, RF-3: the six pairs of joints do not all form a wedge
        assert pane.title() == f"Wedge PF (FS < 1): {probability:.3f}; of the blocks formed: {formed:.3f}"
        project = window.document.project
        window.run("display_options_set", display={**{k: v for k, v in project.section("views").display.items()},
                                                   "results": {"probability_percent": True}})
        window.refresh()
        assert pane.title().endswith(" %")
        views.activate("planar")
        assert views.table.model.columnCount() > 3
        row = data["wedges"][0]
        views.choose("wedge", row["id"])
        drawn = views.project_for("wedge", views.viewed_row("wedge"))
        assert drawn.section("slope").face.dip == views.viewed_row("wedge")["sampled"]["slope.face.dip"]
        assert window.status_slots["wedge"].text().startswith("Wedge FS: ")
        views.activate("toppling")
        whole = views.whole_row("toppling", views.viewed_row("toppling"))
        assert whole["blocks"]
        window.do_show_mean_fs()
        views.activate("wedge")
        window.do_show_mean_fs()
        assert pane.title().endswith("(mean block)") and pane.title().startswith("Wedge FS: 0.839")
        window.do_show_min_fs()
        assert pane.title().startswith("Wedge PF")


def test_the_title_gives_the_probability_of_the_blocks_formed_when_some_combinations_form_none():
    """R01-08, RF-3: the joints of tutorial 5 in the planar analysis, where only joint 4 forms a plane (as in the
    probabilistic tutorial of planar sliding of the reference, with its four joints: 0.042 and 0.166 by hand). Each
    sample tries the four joints: generated 4 N, valid N; the probability of failure is failed / generated and that of
    the blocks formed failed / valid. With joint 4 alone every combination forms a plane: the title of always."""

    with program() as app:
        window = app.new_project()
        _probabilistic(window, samples=8)
        pane = window.views.all.panes["planar"]
        summary = window.document.results["planar"].data["probabilistic"]["summary"]
        assert summary["generated"] == 4 * 8 and summary["valid"] == 8 and summary["failed"]
        failed = summary["failed"]
        assert pane.title() == f"Planar PF (FS < 1): {failed / 32:.3f}; of the blocks formed: {failed / 8:.3f}"
        project = window.document.project
        window.run("display_options_set", display={**project.section("views").display,
                                                   "results": {"probability_percent": True}})
        window.refresh()
        assert pane.title().endswith(f"; of the blocks formed: {100 * failed / 8:.1f} %")
        joints = project.section("joints")
        family = joints.families[0]
        alone = replace(joints, families=(replace(family, orientations=(replace(family.orientations[3], fisher=None),)),))
        window.document.edit("Joint 4", window.document.project.with_section("joints", alone))
        window.changed()
        summary = window.document.results["planar"].data["probabilistic"]["summary"]
        assert summary["generated"] == summary["valid"] == 8 and summary["invalid"] == 0
        assert "formed" not in pane.title() and pane.title().startswith("Planar PF (FS < 1): ")
        set_language("es")
        try:
            window.document.edit("Joints", window.document.project.with_section("joints", joints))
            window.changed()
            app.rebuild_windows()
            window = app.windows()[0]
            title = window.views.all.panes["planar"].title()
            assert title.startswith("Plana PR (FS < 1): ") and "; de los bloques formados: " in title, title
        finally:
            set_language("en")


# ------------------------------------------------------------ T24: the summary (RF-14, RF-17, RF-19)


def test_the_summary_of_each_failure_with_its_cap():
    with program() as app:
        window = app.new_project()
        assert not window.actions_by_key["probabilistic_summary"].isEnabled()
        _probabilistic(window)
        window.refresh_actions()
        assert window.actions_by_key["probabilistic_summary"].isEnabled()
        window.do_probabilistic_summary()
        summary = window.summary_window
        assert [summary.table.horizontalHeaderItem(c).text() for c in range(3)] == ["Wedge", "Planar", "Toppling"]
        names = [summary.table.verticalHeaderItem(r).text() for r in range(summary.table.rowCount())]
        assert names[:2] == ["Probability of failure (FS < 1, failed / generated)",  # R01-08, RF-4
                            "Probability of sliding (failed / valid)"] and "Mean FS" in names
        assert "Seed used" in names and summary.table.item(names.index("Seed used"), 0).text() == "10116"
        # R02-09: the cap of 100 at first, of the wedge and the planar failure, said for each one
        row = names.index("Cap of the FS in the statistics")
        assert summary.cap_box.isChecked() and summary.cap.isEnabled()
        assert [summary.table.item(row, c).text() for c in range(3)] == ["100", "100", "none"]
        summary.cap_box.setChecked(False)
        assert [summary.table.item(row, c).text() for c in range(3)] == ["none"] * 3 and not summary.cap.isEnabled()
        assert summary.text().startswith("\tWedge\tPlanar\tToppling")
        summary.close()


# ------------------------------------------------------------ T25: grey in probabilistic (RF-18)


def test_the_sensitivity_and_the_optimization_are_grey_in_probabilistic():
    from ogr_suprablock.gui.support_dialogs import BoltPatternsEditor

    with program() as app:
        window = app.new_project()
        _probabilistic(window)
        window.refresh_actions()
        action = window.actions_by_key["sensitivity"]
        assert not action.isEnabled() and action.statusTip() == "Only in a deterministic analysis"
        assert menus.silent_disabled(window, window.actions_by_key) == []
        from ogr_suprablock.core.support.model import BoltPattern, Support
        from ogr_suprablock.core.support.section import SUPPORT
        from ogr_suprablock.gui.slope_dialogs import units_of

        got = window.run("support_get")
        first = got["support"]["bolt_properties"][0]["key"]
        patterns = SUPPORT.write(Support(patterns=(replace(BoltPattern(first), optimize=True),)))["patterns"]
        got = {**got, "support": {**got["support"], "patterns": patterns}}
        editor = BoltPatternsEditor(got, units_of(got["units"]), probabilistic=True)
        assert not editor.optimize.isEnabled()
        assert editor.optimize.property("disabled_reason") == "Only in a deterministic analysis"
        assert editor.boxes["horizontal_spacing"].isEnabled()  # the spacing given is the one used (decision 10)
        deterministic = BoltPatternsEditor(got, units_of(got["units"]))
        assert deterministic.optimize.isEnabled() and not deterministic.boxes["horizontal_spacing"].isEnabled()


def test_the_window_reads_in_spanish():
    with program() as app:
        window = app.new_project()
        _probabilistic(window)
        set_language("es")
        app.rebuild_windows()
        window = app.windows()[0]
        pane = window.views.all.panes["wedge"]
        assert pane.title().startswith("Cuña PR (FS < 1): ")
        window.do_probabilistic_summary()
        names = [window.summary_window.table.verticalHeaderItem(r).text()
                 for r in range(window.summary_window.table.rowCount())]
        assert names[:2] == ["Probabilidad de rotura (FS < 1, fallan / generados)",  # R01-08, RF-4
                            "Probabilidad de deslizamiento (fallan / válidos)"] and "Semilla usada" in names
        window.summary_window.close()
        qapp().processEvents()
