# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-31, T7 (RF-4, RF-6): the distribution of the spacing beside it in «Joint Sets», and «Support > Bolt
Statistics…», a table as «Joint Statistics…»; both only in a probabilistic analysis."""

from __future__ import annotations

from dataclasses import replace

from _gui import program
from PySide6.QtGui import QGuiApplication

from ogr_coreblock.statistics import Distribution as Kind
from ogr_coreblock.ui.editors.model import DistributionValue
from ogr_ui.i18n import set_language
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.support.model import BoltProperty, SpotBolt, Support, default_parameters


def _settings(window, **values):
    document = window.document
    project = document.project
    document.edit("Settings", project.with_section("settings", replace(project.section("settings"), **values)))
    window.changed()


def _support(window, support):
    document = window.document
    document.edit("Support", document.project.with_section("support", support))
    window.changed()


def _bolts() -> Support:
    """b1 mechanically anchored (used by a spot bolt), b2 user-defined (used), b3 simple (not used)."""

    parameters = default_parameters()
    return Support((BoltProperty("b1", "Mechanical", "#0072b2", "mechanically_anchored", parameters,
                                 distributions={"bond_strength": Distribution("normal", 5.0, 15.0, 15.0)}),
                    BoltProperty("b2", "Own", "#e69f00", "user_defined", parameters, table=((0.0, 10.0), (5.0, 20.0))),
                    BoltProperty("b3", "Simple", "#009e73", "simple_bolt_force", parameters)),
                   spot_bolts=(SpotBolt("b1", vertical=5.0), SpotBolt("b2", vertical=6.0)))


def test_the_spacing_has_its_distribution_only_in_probabilistic_and_it_reaches_the_model():
    with program() as app:
        window = app.new_project()
        app.set_auto_compute(False)
        window.do_joint_orientations()
        assert window.joint_dialog.editor.spacing_button is None
        window.joint_dialog.reject()
        _settings(window, probabilistic=True)
        window.do_joint_orientations()
        editor = window.joint_dialog.editor
        button = editor.spacing_button
        assert button.text() == "—" and button.isEnabled()
        dialog = button.open_dialog()
        assert dialog.editor.mean.internal_value() == 2.4  # the spacing of the set, its mean
        dialog.editor.set_value(DistributionValue(Kind.NORMAL, 2.4, 0.2, 0.6, 0.6))
        dialog.apply()
        assert button.text() == "Normal, σ = 0.2"
        window.joint_dialog.apply()
        family = window.document.project.section("joints").families[0]
        assert family.spacing_stats == Distribution("normal", 0.2, 0.6, 0.6)
        assert window.document.history.steps()[-1] == "Joint orientations"
        window.joint_dialog.reject()
        window.do_joint_orientations()
        assert window.joint_dialog.editor.spacing_button.text() == "Normal, σ = 0.2"  # it opens with it
        window.joint_dialog.reject()


def test_the_basal_joint_set_has_no_spacing_to_vary():
    with program() as app:
        window = app.new_project()
        app.set_auto_compute(False)
        _settings(window, probabilistic=True, block_shape="basal_joint")
        window.do_joint_orientations()
        editor = window.joint_dialog.editor
        editor._select(len(editor.families))  # the basal joint set, shown last
        assert editor.on_basal() and not editor.spacing_button.isEnabled()
        assert editor.spacing_button.text() == "—"
        window.joint_dialog.reject()


def test_the_bolt_statistics_in_one_table_with_three_sigma_and_its_values():
    from ogr_suprablock.gui.probabilistic.bolt_statistics import BoltStatisticsEditor
    from ogr_suprablock.gui.probabilistic.joint_statistics import KIND, MAXIMUM, MEAN, MINIMUM, PARAMETER, STD

    with program() as app:
        window = app.new_project()
        app.set_auto_compute(False)
        action = window.actions_by_key["bolt_statistics"]
        assert not action.isEnabled() and "probabilistic" in action.statusTip()
        _support(window, _bolts())
        _settings(window, probabilistic=True)
        window.refresh_actions()
        assert action.isEnabled()
        window.do_bolt_statistics()
        editor: BoltStatisticsEditor = window.support_dialog.editor
        # the three capacities of b1; nothing of b2 (user-defined) nor of b3 (no bolt uses it)
        assert editor.table.rowCount() == 3
        assert [editor.table.item(r, PARAMETER).text() for r in range(3)] == [
            "Tensile capacity", "Plate capacity", "Anchor capacity"]
        assert editor.table.item(0, MEAN).text() == "100"
        editor.table.cellWidget(1, KIND).setCurrentIndex(editor.table.cellWidget(1, KIND).findData("normal"))
        editor.table.item(1, STD).setText("10")
        editor.table.selectRow(1)
        editor.three_sigma()
        assert editor.table.item(1, MINIMUM).text() == "30" and editor.table.item(1, MAXIMUM).text() == "30"
        assert editor.invalid_reason() == ""
        window.support_dialog.apply()
        prop = window.document.project.section("support").bolt_properties[0]
        # the one shown, set; the one of another type (the bond strength), kept
        assert dict(prop.distributions) == {"plate_capacity": Distribution("normal", 10.0, 30.0, 30.0),
                                            "bond_strength": Distribution("normal", 5.0, 15.0, 15.0)}
        assert window.document.history.steps()[-1] == "Bolt properties"
        editor.table.item(1, MAXIMUM).setText("x")
        assert editor.invalid_reason() == "Mechanical · Plate capacity: write numbers in the deviation and the limits"
        QGuiApplication.clipboard().clear()
        window.support_dialog.reject()


def test_the_table_says_when_there_is_nothing_to_vary_and_the_common_editor_keeps_them():
    from ogr_suprablock.gui.probabilistic.bolt_statistics import BoltStatisticsEditor

    with program() as app:
        window = app.new_project()
        app.set_auto_compute(False)
        _settings(window, probabilistic=True)
        window.do_bolt_statistics()
        editor: BoltStatisticsEditor = window.support_dialog.editor
        assert editor.table.rowCount() == 0 and "No bolt property in use" in editor.reason.text()
        window.support_dialog.reject()
        _support(window, _bolts())
        window.do_bolt_properties()  # the common editor of OGR-CoreBlock 016b: no statistics of its own
        window.support_dialog.apply()
        prop = window.document.project.section("support").bolt_properties[0]
        assert dict(prop.distributions) == {"bond_strength": Distribution("normal", 5.0, 15.0, 15.0)}
        window.support_dialog.reject()


def test_the_window_reads_in_spanish():
    with program() as app:
        window = app.new_project()
        app.set_auto_compute(False)
        _support(window, _bolts())
        _settings(window, probabilistic=True)
        set_language("es")
        app.rebuild_windows()
        window = app.windows()[0]
        assert window.actions_by_key["bolt_statistics"].text() == "Estadística de bulones…"
        window.do_bolt_statistics()
        editor = window.support_dialog.editor
        assert editor.table.horizontalHeaderItem(0).text() == "Propiedad del bulón"
        assert editor.table.item(0, 3).toolTip() == "Se da en «Sostenimiento > Propiedades de bulón…»"
        window.support_dialog.reject()
        window.do_joint_orientations()
        assert window.joint_dialog.editor.spacing_button.toolTip() == "Distribución estadística"
        window.joint_dialog.reject()
