# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-15, RF-1 to RF-5: the windows open as the one used last, the file dialogs start in the folder in use,
the window in front stays in front through a new language or theme, «Slope Properties» does not grow, and the tool
bar has the suite's icons.

Found by hand: every project opened at 1280 × 800 (a third of a 4K screen) even from a maximized one; «Open» started
in Documents with the project in another folder; a new language or theme left another window in front; and «Slope
Properties» grew 54 px when the method of the water made its note appear, so the next click fell on another field.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from _gui import folder, program, qapp
from PySide6.QtCore import QByteArray, QPoint, QRect, QSize, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialogButtonBox, QWidget

from ogr_ui import file_folders
from ogr_ui.i18n import set_language
from ogr_suprablock.api.ops import call
from ogr_suprablock.gui import questions, window_places
from ogr_suprablock.gui.actions import ICONS, TOOLBAR
from ogr_suprablock.gui.app import SETTLE_MS, SupraBlockApp


def _settle() -> None:
    """Long enough for the controller to put the window in front again (``SETTLE_MS``)."""

    QTest.qWait(SETTLE_MS + 200)
    qapp().processEvents()


def _place(window, x: int, y: int, width: int, height: int) -> None:
    window.showNormal()
    window.setGeometry(x, y, width, height)
    qapp().processEvents()


def _available() -> QRect:
    return qapp().primaryScreen().availableGeometry()


def _saved_project(app, path: Path) -> Path:
    """A project saved at ``path`` (through the API), in a window that is closed again."""

    window = app.new_project()
    call(app.workspace, "project_save", project_id=window.project_id, path=str(path))
    window.closing_quietly = True
    window.close()
    qapp().processEvents()
    return path


# ------------------------------------------------------------ RF-1: the size and the state of the window used last


def test_from_a_maximized_window_new_and_opened_projects_open_maximized():
    """RF-1 (the validation of the spec): three projects in a row from a maximized one, by New and by Open, all
    maximized; before R01-15 each came out at 1280 × 800."""

    with program() as app, folder() as where:
        first = app.new_project()
        first.showMaximized()
        app.activate(first)
        qapp().processEvents()
        path = _saved_project(app, where / "a.ogrsb")
        app.activate(first)
        qapp().processEvents()
        second = app.new_project()
        qapp().processEvents()
        assert second.isMaximized()
        app.activate(second)
        qapp().processEvents()
        third = app.open_paths([path])[0]
        qapp().processEvents()
        assert third.isMaximized()
        app.activate(third)
        qapp().processEvents()
        fourth = app.new_project()
        qapp().processEvents()
        assert fourth.isMaximized()


def test_from_a_normal_window_the_new_one_takes_its_size_inside_the_screen():
    """RF-1: the size of the window in front, not maximized, its frame inside the screen. (The screen of the tests,
    800 px wide, has no room for a cascade of a window at least 764 px wide: the cascade itself is the next test.)"""

    with program() as app:
        first = app.new_project()
        _place(first, 0, 0, 770, 460)
        app.activate(first)
        qapp().processEvents()
        second = app.new_project()
        qapp().processEvents()
        assert not second.isMaximized()
        assert second.size() == QSize(770, 460)
        assert _available().contains(second.frameGeometry())


def test_the_cascade_moves_down_and_right_and_never_leaves_the_screen():
    """RF-1: ``CASCADE`` down and right of the window followed; back to the corner of the available area when the
    window would come out of it («Casos límite»: a screen that is no longer there leaves no window outside)."""

    available = QRect(0, 0, 2560, 1392)
    step = window_places.CASCADE
    assert window_places.cascaded(QRect(100, 80, 1280, 800), available) == QPoint(100 + step, 80 + step)
    assert window_places.cascaded(QRect(1270, 80, 1280, 800), available) == available.topLeft()
    assert window_places.cascaded(QRect(100, 580, 1280, 800), available) == available.topLeft()
    left = QRect(-2560, 0, 2560, 1392)  # a second screen at the left
    assert window_places.cascaded(QRect(-2400, 50, 1280, 800), left) == QPoint(-2400 + step, 50 + step)


def test_the_window_used_last_is_the_one_followed_not_the_last_one_opened():
    """RF-1: with two windows, the one used last gives the size, whatever the order they were opened in."""

    with program() as app:
        first = app.new_project()
        _place(first, 0, 0, 770, 460)
        second = app.new_project()
        _place(second, 0, 0, 790, 520)
        app.activate(first)
        qapp().processEvents()
        assert app.used_window() is first
        third = app.new_project()
        qapp().processEvents()
        assert third.size() == QSize(770, 460)


def test_a_cascade_that_would_leave_the_screen_goes_back_to_its_corner():
    """RF-1, «Casos límite»: a new window never comes out of the available area of its screen."""

    with program() as app:
        available = _available()
        first = app.new_project()
        _place(first, 10, available.bottom() - 480, 770, 460)
        app.activate(first)
        qapp().processEvents()
        second = app.new_project()
        qapp().processEvents()
        assert second.size() == QSize(770, 460)
        assert second.pos() == available.topLeft()


def test_a_minimized_window_gives_its_normal_size():
    """RF-1, «Casos límite»: the window in front minimized gives the size it goes back to, not minimized."""

    with program() as app:
        first = app.new_project()
        _place(first, 0, 0, 780, 470)
        app.activate(first)
        qapp().processEvents()
        first.showMinimized()
        qapp().processEvents()
        second = app.new_project()
        qapp().processEvents()
        assert not second.isMinimized()
        assert second.size() == QSize(780, 470)


def test_the_next_session_opens_as_the_last_window_closed():
    """RF-1: closed with a size, another controller on the same preferences opens with it; and maximized, maximized
    (two controllers stand for two sessions)."""

    with program() as app:
        window = app.new_project()
        _place(window, 10, 12, 780, 500)
        window.closing_quietly = True
        window.close()
        qapp().processEvents()
        later = SupraBlockApp(qapp(), app.prefs)
        reopened = later.new_project()
        qapp().processEvents()
        assert reopened.size() == QSize(780, 500)
        # its place too, give or take the frame the window has before it is shown (offscreen: a few px)
        assert (reopened.geometry().topLeft() - QPoint(10, 12)).manhattanLength() <= 16
        reopened.showMaximized()
        qapp().processEvents()
        reopened.closing_quietly = True
        reopened.close()
        qapp().processEvents()
        again = SupraBlockApp(qapp(), app.prefs).new_project()
        qapp().processEvents()
        assert again.isMaximized()
        again.closing_quietly = True
        again.close()


def test_on_exit_the_window_used_last_is_the_one_kept():
    """RF-1: «Exit» closes the window used last at the end, so the next session opens as it."""

    with program() as app:
        first = app.new_project()
        _place(first, 0, 0, 770, 460)
        second = app.new_project()
        _place(second, 0, 0, 790, 520)
        app.activate(first)
        qapp().processEvents()
        assert app.exit()
        qapp().processEvents()
        reopened = SupraBlockApp(qapp(), app.prefs).new_project()
        qapp().processEvents()
        assert reopened.size() == QSize(770, 460)
        reopened.closing_quietly = True
        reopened.close()


def test_the_first_window_takes_most_of_a_large_screen_and_1280_by_800_of_a_small_one():
    """RF-1: with nothing saved, ``SCREEN_SHARE`` of a screen larger than 1280 × 800; the old size otherwise."""

    class Screen:
        def __init__(self, width, height):
            self.area = QRect(0, 0, width, height)

        def availableGeometry(self):  # noqa: N802 (Qt API)
            return self.area

    assert window_places.first_size(Screen(3840, 2088)) == QSize(3264, 1774)
    assert window_places.first_size(Screen(2194, 1186)) == QSize(1864, 1008)
    assert window_places.first_size(Screen(1366, 728)) == QSize(1280, 800)
    assert window_places.first_size(Screen(800, 600)) == QSize(1280, 800)
    assert window_places.first_size(None) == QSize(1280, 800)
    with program() as app:  # the screen of the tests is small: as before R01-15
        assert app.new_project().size() == window_places.first_size(qapp().primaryScreen())


def test_a_saved_geometry_that_does_not_read_is_ignored():
    """RF-1: a preference that is not a geometry does not stop a window from opening."""

    with program() as app:
        app._set(window_places.MAIN_KEY, QByteArray(b"not a geometry"))
        window = app.new_project()
        qapp().processEvents()
        assert window.isVisible() and not window.size().isEmpty()


def test_the_report_and_the_bench_results_open_as_they_were_closed():
    """RF-1: the report window and the bench results keep their size and their state; their old size the first
    time."""

    from ogr_suprablock.gui.bench.results import BenchResultsWindow
    from ogr_suprablock.gui.report.window import ReportWindow

    with program() as app:
        main = app.new_project()
        bench = BenchResultsWindow(main)
        assert bench.size() == QSize(1200, 720)  # nothing saved yet
        bench.show()
        bench.resize(700, 450)
        qapp().processEvents()
        bench.hide()
        assert BenchResultsWindow(main).size() == QSize(700, 450)
        bench.showMaximized()
        qapp().processEvents()
        bench.hide()
        later = BenchResultsWindow(main)
        assert later.windowState() & Qt.WindowState.WindowMaximized
        report = ReportWindow(main)
        assert report.size() == QSize(1200, 800)
        report.show()
        report.resize(760, 500)
        qapp().processEvents()
        report.close()
        qapp().processEvents()
        again = ReportWindow(main)
        assert again.size() == QSize(760, 500)
        for window in (bench, later, report, again):
            window.deleteLater()


# ------------------------------------------------------------ RF-2: where the file dialogs start


def test_the_file_dialogs_of_a_saved_project_start_in_its_folder():
    """RF-2: before R01-15 the window gave ``ogr_ui.file_folders`` no file of its project, and «Open» started in
    Documents."""

    with program() as app, folder() as where:
        window = app.new_project()
        call(app.workspace, "project_save", project_id=window.project_id, path=str(where / "a.ogrsb"))
        assert Path(file_folders.start_folder(window)) == where


def test_a_window_without_a_file_starts_in_the_folder_used_last_in_the_program():
    """RF-2: a new project starts where the last file was opened or saved, also in another session; with none, in
    Documents."""

    with program() as app, folder() as where:
        documents = Path(file_folders.start_folder(app.new_project()))
        assert documents != where
        path = _saved_project(app, where / "a.ogrsb")
        app.add_recent(path)
        assert Path(file_folders.start_folder(app.new_project())) == where
        later = SupraBlockApp(qapp(), app.prefs)
        assert Path(file_folders.start_folder(later.new_project())) == where
        for window in later.windows():
            window.closing_quietly = True
            window.close()


def test_the_folder_used_in_a_window_comes_before_that_of_its_project():
    """RF-2: the order of ``ogr_ui.file_folders`` (the window's folder, then the project's), and the folder used is
    also the program's for the next new window."""

    with program() as app, folder() as where:
        (where / "project").mkdir()
        (where / "other").mkdir()
        window = app.new_project()
        call(app.workspace, "project_save", project_id=window.project_id, path=str(where / "project" / "a.ogrsb"))
        file_folders.remember_folder(window, str(where / "other" / "joints.csv"))
        assert Path(file_folders.start_folder(window)) == where / "other"
        assert Path(file_folders.start_folder(app.new_project())) == where / "other"


def test_a_folder_that_is_no_longer_there_is_passed_over():
    """RF-2, «Casos límite»: a folder used last that has been deleted gives way to Documents."""

    with program() as app, folder() as where:
        gone = where / "gone"
        gone.mkdir()
        app.set_last_folder(str(gone))
        assert Path(file_folders.start_folder(app.new_project())) == gone
        shutil.rmtree(gone)
        start = file_folders.start_folder(app.new_project())
        assert Path(start) != gone and os.path.isdir(start)


def test_the_file_dialogs_of_a_dialog_start_in_the_folder_of_its_project_window():
    """RF-2: the dialogs of the joints, the filters, the phreatic surface and the report window have no folder of
    their own; their file dialogs start in that of their project window, which keeps what is chosen."""

    from PySide6.QtWidgets import QFileDialog

    with program() as app, folder() as where:
        window = app.new_project()
        call(app.workspace, "project_save", project_id=window.project_id, path=str(where / "a.ogrsb"))
        child = QWidget(window, Qt.WindowType.Dialog)
        assert questions.owner_of(child) is window
        lone = QWidget()
        assert questions.owner_of(lone) is lone
        asked = []
        before = QFileDialog.getOpenFileName

        def answer(parent, title, start, filters):
            asked.append((parent, start))
            return str(where / "joints.csv"), filters

        QFileDialog.getOpenFileName = staticmethod(answer)
        try:
            assert questions.joint_file(child) == str(where / "joints.csv")
        finally:
            QFileDialog.getOpenFileName = before
        assert asked == [(child, str(where))]
        assert Path(window._last_folder) == where
        child.deleteLater()
        lone.deleteLater()


# ------------------------------------------------------------ RF-3: the window in front


def _three_windows(app):
    windows = [app.new_project() for _ in range(3)]
    qapp().processEvents()
    return windows


def test_a_new_language_leaves_in_front_the_window_that_was():
    """RF-3: three windows, the first in front; the language changed in its preferences leaves its new window in
    front (before R01-15, the second), and the order of use as it was."""

    with program() as app:
        windows = _three_windows(app)
        for window in (windows[1], windows[2], windows[0]):
            app.activate(window)
            qapp().processEvents()
        order = [w.project_id for w in app._in_order_of_use()]
        app.show_preferences(windows[0])
        qapp().processEvents()
        dialog = app._preferences_dialog
        dialog.cbo_language.setCurrentIndex(dialog.cbo_language.findData("es"))
        dialog._accept()
        _settle()
        front = qapp().activeWindow()
        assert front in app.windows() and front.project_id == windows[0].project_id
        assert app.used_window() is front
        assert [w.project_id for w in app._in_order_of_use()] == order


def test_a_new_theme_leaves_in_front_the_window_that_was():
    """RF-3: with the second of three in front, a new theme leaves it in front (before R01-15, the third)."""

    with program() as app:
        windows = _three_windows(app)
        app.activate(windows[1])
        qapp().processEvents()
        app.change_theme("dark")
        _settle()
        assert qapp().activeWindow() is windows[1]
        app.change_theme("light")
        _settle()
        assert qapp().activeWindow() is windows[1]


def test_a_busy_window_rebuilt_later_does_not_come_to_the_front():
    """RF-3, «Casos límite»: a window that waits for its calculation to be rebuilt in the new language is rebuilt
    behind the one in front."""

    with program() as app:
        windows = _three_windows(app)
        app.activate(windows[0])
        qapp().processEvents()
        busy_id = windows[2].project_id
        windows[2].task_worker = object()  # a calculation running: it waits
        app.change_language("es")
        _settle()
        waiting = next(w for w in app.windows() if w.project_id == busy_id)
        assert waiting is windows[2]
        waiting.task_worker = None
        QTest.qWait(200)
        _settle()
        rebuilt = next(w for w in app.windows() if w.project_id == busy_id)
        assert rebuilt is not windows[2]
        front = qapp().activeWindow()
        assert front is not rebuilt and front.project_id == windows[0].project_id


# ------------------------------------------------------------ RF-4: «Slope Properties» keeps its size


def _slope_properties(window):
    window.do_slope_properties()
    dialog = window.slope_dialog
    for _ in range(3):
        qapp().processEvents()
    return dialog


def _where_ok(dialog) -> tuple:
    for _ in range(3):
        qapp().processEvents()
    ok = dialog.buttons.button(QDialogButtonBox.StandardButton.Ok)
    return dialog.geometry().getRect(), ok.mapTo(dialog, QPoint(0, 0)).toTuple()


def _every_option(dialog) -> list:
    """The place of the dialog and of its OK through every method of the water, the ponded water and the crack."""

    water = dialog.editor.water
    seen = [_where_ok(dialog)]
    dialog.editor.tabs.setCurrentWidget(water)
    seen.append(_where_ok(dialog))
    for _ in range(2):
        for index in range(water.method.count()):
            water.method.setCurrentIndex(index)
            seen.append(_where_ok(dialog))
            for peak in range(water.peak.count()):
                water.peak.setCurrentIndex(peak)
                seen.append(_where_ok(dialog))
    water.ponded.setChecked(not water.ponded.isChecked())
    seen.append(_where_ok(dialog))
    water.crack_apply.setChecked(not water.crack_apply.isChecked())
    seen.append(_where_ok(dialog))
    return seen


def test_slope_properties_keeps_its_size_and_its_buttons_through_every_option():
    """RF-4: before R01-15 the dialog grew when the note of the water appeared (54 px on the screen of the review)."""

    with program() as app:
        dialog = _slope_properties(app.new_project())
        seen = _every_option(dialog)
        assert len(set(seen)) == 1, seen
        dialog.close()


def test_slope_properties_keeps_its_size_in_spanish():
    """RF-4: the same in Spanish, whose notes are longer."""

    with program() as app:
        set_language("es")
        dialog = _slope_properties(app.new_project())
        seen = _every_option(dialog)
        assert len(set(seen)) == 1, seen
        dialog.close()


def test_the_note_of_the_water_says_what_it_said():
    """RF-4: the note goes empty instead of hidden, and says the same as before for each method."""

    with program() as app:
        dialog = _slope_properties(app.new_project())
        water = dialog.editor.water
        dialog.editor.tabs.setCurrentWidget(water)
        texts = {}
        for index in range(water.method.count()):
            water.method.setCurrentIndex(index)
            qapp().processEvents()
            assert water.surface_note.isVisible()
            texts[water.method.itemData(index)] = water.surface_note.text()
        assert texts["dry"] == texts["elevation"] == texts["custom_pressure"] == ""
        assert texts["water_surface"].startswith("Missing phreatic surface")
        assert "the toppling is computed dry" in texts["percent_filled"]
        assert water.surface_note.minimumHeight() >= water.surface_note.heightForWidth(water.surface_note.width())
        dialog.close()


# ------------------------------------------------------------ RF-5: the icons of the tool bar


def test_every_order_of_the_tool_bar_has_the_suite_icon_also_after_a_new_theme():
    """RF-5: the eight orders of the tool bar with an icon of the suite's catalogue, built again with the theme."""

    from ogr_ui.resources import icons

    assert set(ICONS) == set(TOOLBAR)
    assert all(icons.has(name) for name in ICONS.values())
    with program() as app:
        window = app.new_project()
        before = {}
        for key in TOOLBAR:
            icon = window.actions_by_key[key].icon()
            assert not icon.isNull(), key
            before[key] = icon.cacheKey()
        app.change_theme("dark")
        _settle()
        for key in TOOLBAR:
            icon = window.actions_by_key[key].icon()
            assert not icon.isNull() and icon.cacheKey() != before[key], key
