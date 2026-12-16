# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R01-14 in the window, off screen with the fonts of Windows: no table of the program cuts a header, a cell, a list or
a number, in English and Spanish and in the light and the dark theme (RF-1 to RF-3); the windows whose table is the
point open as wide as it (RF-4); the list of design standards gives each name whole (RF-5); and every table of the
interface is fitted."""

from __future__ import annotations

import re
from contextlib import contextmanager
from pathlib import Path

from _gui import answers, program, qapp
from _probabilistic import tutorial_5
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractSpinBox

from ogr_ui import themes
from ogr_ui.i18n import set_language
from ogr_ui.testing.columns import cuts, interface_fonts

from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

COHESION = {"variable": "joint.4.cohesion", "from": 0.0, "to": 10.0}
COMBINATIONS = (("en", "light"), ("es", "dark"), ("es", "light"), ("en", "dark"))


@contextmanager
def _looking(language: str, theme: str):
    """The program with the fonts of Windows, in ``language`` and ``theme``; both put back after (rule 5)."""

    with interface_fonts(), program() as app:
        set_language(language)
        themes.apply_theme(qapp(), theme)
        try:
            yield app
        finally:
            themes.apply_theme(qapp(), "light")


def _tutorial_1(app):
    window = app.new_project()
    window.show()
    document = window.document
    document.edit("Tutorial 1", document.project.with_section("slope", TUTORIAL_1).with_section("joints",
                                                                                              TUTORIAL_1_JOINTS))
    window.changed()
    window.resize(1366, 740)
    QTest.qWait(20)
    return window


def _settle():
    """The fitting is done when control returns to the event loop, and a scroll bar that comes or goes asks for it
    again: a few turns."""

    for _turn in range(5):
        QTest.qWait(10)


def _type(box, text):
    """Write ``text`` in the number box ``box`` as a user: all of it selected, then each key."""

    box.setFocus()
    box.lineEdit().selectAll()
    QTest.keyClicks(box.lineEdit(), text)


def _whole(view, what):
    _settle()
    found = cuts(view)
    assert found == [], (what, found[:6])


# ------------------------------------------------------------ T4 to T6: each table of the spec


def test_the_tables_of_a_model_read_whole_in_both_languages_and_themes():
    for language, theme in COMBINATIONS:
        with _looking(language, theme) as app:
            window = _tutorial_1(app)
            _whole(window.joint_panel.table, (language, theme, "joints"))
            window.views.open_tab("wedge")
            window.views.choose("wedge", 3)
            details = window.views.tab("wedge").details
            details.show()
            assert details.table.rowCount() > 40
            _whole(details.table, (language, theme, "details"))
            window.do_toppling_details()
            _whole(window.views.toppling_dialog.view, (language, theme, "toppling details"))
            window.views.choose("wedge", 3)
            dialog = window.open_sensitivity_dialog("wedge")
            dialog.show()
            dialog.editor.add_row(COHESION["variable"], COHESION["from"], COHESION["to"])
            _whole(dialog.editor.table, (language, theme, "sensitivity"))
            dialog.close()


def test_the_probabilistic_tables_read_whole_in_both_languages_and_themes():
    for language, theme in COMBINATIONS[:2]:
        with _looking(language, theme) as app, answers(ask_many_samples=lambda *_a: True):
            window = app.new_project()
            window.show()
            window.document.edit("Tutorial 5", tutorial_5(samples=80))
            window.changed()
            window.resize(1366, 740)
            table = window.views.table
            assert table.model.rowCount() > 200  # the table measured nothing beyond 200 rows
            _whole(table.view, (language, theme, "probabilistic results"))
            window.do_probabilistic_summary()
            summary = window.summary_window
            _whole(summary.table, (language, theme, "summary"))
            dialog = window.open_chart_dialog("histogram")
            dialog.show()
            editor = dialog.editor
            editor.highlight.setChecked(True)
            row = editor.add_rule("fs", "range", 0.5, 1.0)
            _whole(editor.table, (language, theme, "highlight"))
            # the dialog opened with no rule is wide enough for the rule added (no scroll bar)
            # (or the screen is narrower than the table: off screen it is 800 px wide)
            header = editor.table.horizontalHeader()
            assert editor.table.horizontalScrollBar().maximum() == 0 or \
                dialog.width() >= dialog.screen().availableGeometry().width(), (
                    [header.sectionSize(c) for c in range(4)], editor.table.viewport().width(), dialog.width())
            _type(editor.table.cellWidget(row, 2), "-1234.5678")
            _whole(editor.table, (language, theme, "highlight, a long value"))
            dialog.close()


def test_the_header_of_a_long_column_goes_on_two_lines_and_the_model_keeps_it_whole():
    with _looking("en", "light") as app:
        window = _tutorial_1(app)
        window.do_toppling_details()
        view = window.views.toppling_dialog.view
        QTest.qWait(20)
        header = view.horizontalHeader()
        model = view.model()
        labels = [model.headerData(c, Qt.Orientation.Horizontal) for c in range(model.columnCount())]
        assert "Force to Prevent Toppling (kN/m)" in labels
        column = labels.index("Force to Prevent Toppling (kN/m)")
        assert "\n" in header.shown_text(column) and "\n" not in labels[column]
        assert header.sectionSize(column) < header.need(column, labels[column]).width()


def test_the_sensitivity_dialog_reopened_and_in_other_units_keeps_its_columns_whole():
    with _looking("en", "light") as app:
        window = _tutorial_1(app)
        window.apply_settings({"units": "metric_mpa"})
        window.views.choose("wedge", 3)
        assert window.run_sensitivity({"analysis": "wedge", "block_id": 3, "intervals": 4,
                                       "rows": [COHESION, {"variable": "slope.face.dip", "from": 65.0, "to": 75.0}]})
        for _time in range(2):  # opened again: the variable as wide as its list (R01-14, «al reabrir»)
            dialog = window.open_sensitivity_dialog("wedge")
            dialog.show()
            table = dialog.editor.table
            assert table.rowCount() == 2
            _whole(table, "sensitivity reopened")
            combo = table.cellWidget(0, 0)
            combo.setCurrentIndex(combo.findData("slope.face.dip"))
            combo.setCurrentIndex(combo.findData("joint.4.cohesion"))
            _type(table.cellWidget(0, 2), "123.456")
            _whole(table, "sensitivity, another variable and value")
            assert table.horizontalScrollBar().maximum() == 0 or \
                dialog.width() >= dialog.screen().availableGeometry().width()
            dialog.close()


def test_the_windows_of_a_table_open_as_wide_as_it_within_the_screen():
    with _looking("en", "light") as app:
        window = _tutorial_1(app)
        window.do_toppling_details()
        dialog = window.views.toppling_dialog
        QTest.qWait(20)
        screen = dialog.screen().availableGeometry()
        from ogr_ui.columns import fitter_of

        content = fitter_of(dialog.view).content_width()
        assert dialog.width() <= screen.width()
        # it opened at 900 × 360 and the forces were out of sight: now as wide as its columns, or as the screen
        assert dialog.view.viewport().width() >= min(content, screen.width() - 80), (dialog.width(), content)


def test_the_summary_leaves_no_half_of_its_window_empty():
    with _looking("en", "light") as app, answers(ask_many_samples=lambda *_a: True):
        window = app.new_project()
        window.show()
        window.document.edit("Tutorial 5", tutorial_5(samples=12))
        window.changed()
        window.do_probabilistic_summary()
        summary = window.summary_window
        _settle()
        header = summary.table.horizontalHeader()
        used = sum(header.sectionSize(c) for c in range(header.count()))
        # the room is shared: as wide as the view, or as the content if the screen is narrower (off screen, 800 px)
        from ogr_ui.columns import fitter_of

        room = summary.table.viewport().width()
        assert used == max(room, fitter_of(summary.table).content_width()), (used, room, summary.width())
        assert cuts(summary.table) == []
        summary.close()


def test_a_number_edited_in_the_joint_panel_reads_whole():
    with _looking("es", "light") as app:
        window = _tutorial_1(app)
        table = window.joint_panel.table
        for column in (2, 3):
            index = table.model().index(0, column)
            table.setCurrentIndex(index)
            table.edit(index)
            QTest.qWait(20)
            box = next(w for w in table.viewport().findChildren(QAbstractSpinBox) if w.isVisible())
            line = box.lineEdit()
            from ogr_ui.testing.columns import line_room

            assert line_room(line) >= line.fontMetrics().horizontalAdvance(line.text()) + 1, (line.text(), line.width())
            QTest.keyClick(box, Qt.Key.Key_Escape)  # nothing changed
            QTest.qWait(20)


# ------------------------------------------------------------ T7: the standards, and every table


def test_the_list_of_design_standards_gives_each_name_whole():
    from ogr_suprablock.gui.project_settings import DesignStandardPage

    for language in ("en", "es"):
        with _looking(language, "light") as app:
            window = app.new_project()
            window.do_project_settings()
            dialog = window.settings_dialog
            page = next(p for p in dialog.pages if isinstance(p, DesignStandardPage))
            dialog.show()
            dialog.tree.setCurrentItem(dialog.tree.topLevelItem(dialog.pages.index(page)))
            QTest.qWait(20)
            listing = page.editor.list
            names = [listing.item(r).text() for r in range(listing.count())]
            assert sum("combina" in n.lower() for n in names) == 2, names  # combination 1 and 2, told apart
            room = listing.viewport().width()
            for row, name in enumerate(names):
                assert listing.fontMetrics().horizontalAdvance(name) + 8 <= room, (language, name, room)
                assert listing.item(row).toolTip() == name
            assert dialog.width() <= 1366, dialog.width()  # still on a screen of 1366 × 768
            dialog.reject()


def test_every_table_of_the_interface_fits_its_columns():
    """The census: a file of ``gui/`` that makes a table fits its columns, as many times as it makes one."""

    folder = Path(__file__).resolve().parent.parent / "ogr_suprablock" / "gui"
    made = re.compile(r"\bQTable(?:Widget|View)\(")
    fitted = re.compile(r"\bfit_columns\(")
    found = {}
    for path in folder.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        tables = len(made.findall(text))
        if tables:
            found[path.relative_to(folder).as_posix()] = (tables, len(fitted.findall(text)))
    assert len(found) >= 11, found
    short = {name: counts for name, counts in found.items() if counts[1] < counts[0]}
    assert not short, short
