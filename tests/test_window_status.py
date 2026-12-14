# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-36, RF-1 to RF-3: no text of the status bar widens the window; the warnings of the toppling said once,
counted when they do not fit, and all of them in a list from the menu or a click.

Found by hand: a probabilistic analysis of 10 000 samples put one warning of upslope toppling per sample in the status
bar, the window asked for 2 247 240 px and Qt ended the program. With five joints the window was already wider than a
screen of 1 366 px.
"""

from __future__ import annotations

from dataclasses import replace

from _gui import program, qapp
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from ogr_ui.i18n import set_language
from ogr_suprablock.core.loads.model import FacePressure, Loads

#: the width of the smallest screen the window has to fit (the validation of R01-36)
SCREEN = 1366


def _upslope_window(app):
    """A window whose toppling warns of upslope toppling in joint 1 (spec 008, RF-17), with the wedge and the planar
    failure off: three warnings."""

    from test_loads_toppling import JOINTS_12, SLOPE_12

    window = app.new_project()
    document = window.document
    project = document.project.with_section("slope", SLOPE_12).with_section("joints", JOINTS_12)
    project = project.with_section("loads", Loads(slope_face=FacePressure(True, 180.0, -13.0, 500.0)))
    settings = project.section("settings")
    project = project.with_section("settings", replace(settings, analyses={**dict(settings.analyses), "wedge": False,
                                                                          "planar": False}))
    document.edit("Test", project)
    window.recompute()
    qapp().processEvents()
    return window


def _as_samples(window, count: int) -> None:
    """The toppling result of ``window`` made as a probabilistic one would be: its joint once per sample."""

    document = window.document
    result = document.results["toppling"]
    row = result.data["orientations"][0]
    rows = [{**row, "id": s, "sample": s} for s in range(1, count + 1)]
    document.store({"toppling": replace(result, data={**result.data, "orientations": rows})})
    window.refresh()
    qapp().processEvents()


def test_one_and_a_thousand_warnings_leave_the_window_as_narrow_as_a_small_screen():
    """RF-1, RF-2: the same least width of the window with one sample and with 1000, and less than 1 366 px; the
    warning once."""

    with program() as app:
        window = _upslope_window(app)
        notes = window.notes_label.notes
        assert notes == ["Wedge: analysis disabled in the project settings",
                         "Planar: analysis disabled in the project settings",
                         "The blocks of joint 1 may topple upslope"]
        one = window.minimumSizeHint().width()
        _as_samples(window, 1000)
        assert window.notes_label.notes == notes  # said once (no «probabilistic» here: no count of samples)
        assert window.minimumSizeHint().width() == one < SCREEN


def test_no_text_of_the_status_bar_widens_the_window():
    """RF-1: every permanent label of the bar, with a text of 5000 characters, leaves the least width of the window
    as it was; the label cuts it with «…» and gives it whole in its tip."""

    with program() as app:
        window = app.new_project()
        labels = [window.calc_label, window.notes_label] + [s for k, s in window.status_slots.items()
                                                            if not k.endswith("_icon")]
        assert len(labels) >= 8
        for label in labels:
            label.setText("x")
            label.setVisible(True)
        qapp().processEvents()
        short = window.minimumSizeHint().width()
        for label in labels:
            label.setText("A long text of the status bar " * 170)
        qapp().processEvents()
        assert window.minimumSizeHint().width() == short < SCREEN
        slot = window.status_slot("hover")
        slot.setToolTip("its own tip")
        assert slot.is_cut() and slot.shown_text().endswith("…")
        assert slot.tip_text() == slot.text() + "\nits own tip"
        slot.setText("A first line of a data tip " * 100 + "\nFS 1.2")  # the data tips in «Maximum» take two lines
        first, second = slot.shown_text().split("\n")
        assert first.endswith("…") and second == "FS 1.2"
        slot.setText("FS 1.2")
        qapp().processEvents()
        assert not slot.is_cut() and slot.tip_text() == "its own tip"


def test_warnings_that_do_not_fit_say_how_many_and_a_click_shows_them_all():
    """RF-3: «3 warnings» when they do not fit; the click on them and «Analysis > Calculation Warnings…» open the
    list, which follows the results."""

    with program() as app:
        window = _upslope_window(app)
        label = window.notes_label
        assert window.actions_by_key["calculation_warnings"].isEnabled()
        window.resize(window.minimumSizeHint().width(), window.height())
        qapp().processEvents()
        assert label.is_cut() and label.shown_text(2000) == label.text()
        assert label.shown_text(label.fontMetrics().horizontalAdvance("3 warnings") + 1) == "3 warnings"
        assert label.tip_text() == "\n".join(label.notes) + "\nClick to see every warning of the calculation"
        QTest.mouseClick(label, Qt.MouseButton.LeftButton)
        dialog = window.warnings_dialog
        assert dialog.isVisible() and not dialog.isModal() and dialog.notes() == label.notes
        dialog.close()
        qapp().processEvents()
        window.actions_by_key["calculation_warnings"].trigger()
        dialog = window.warnings_dialog
        assert dialog.isVisible() and dialog.notes() == label.notes
        # it follows the results: the pressure off, no upslope toppling
        window.run("pressure_loads_set", slope_face={"apply": False}, compute=False)
        window.changed()
        assert dialog.notes() == label.notes == label.notes[:2]
        dialog.close()


def test_without_warnings_the_order_is_disabled_and_says_why():
    """RF-3, rule 3: the order is in the menu «Analysis», disabled with its reason when there is no warning."""

    with program() as app:
        window = app.new_project()
        action = window.actions_by_key["calculation_warnings"]
        assert action in window.menus["analysis"].actions()
        assert not window.notes_label.notes and window.notes_label.isHidden()
        assert not action.isEnabled() and action.statusTip() == "The calculation has given no warning"
        window.do_calculation_warnings()  # nothing to show: nothing opens
        assert getattr(window, "warnings_dialog", None) is None


def test_the_count_of_the_warnings_reads_in_spanish():
    with program() as app:
        set_language("es")
        window = _upslope_window(app)
        label = window.notes_label
        assert label.notes[2] == "Los bloques de la junta 1 pueden volcar talud arriba"
        assert label.shown_text(label.fontMetrics().horizontalAdvance("3 avisos") + 1) == "3 avisos"
