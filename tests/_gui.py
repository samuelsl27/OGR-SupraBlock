# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the tests of the window share (spec 001).

A program with its preferences emptied before and after (the runner already points them at a folder
of the process: ``OGR_SETTINGS_DIR``; rule 5), the questions of ``gui.questions`` answered by the
test and given back after, and the language, the theme and its colour scheme (review R01-23) put back as they were
found.
"""

from __future__ import annotations

import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path

from PySide6.QtWidgets import QApplication

from ogr_suprablock.gui import questions


def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


def delete_windows() -> None:
    """Delete the windows left (those without a parent), each with all it owns, and only them.

    The runner's cleanup between tests (OGR-CoreBlock, ``testing._suite.cleanup_windows``) deletes every top-level
    widget, in the order of a set of pointers, and that includes the popups Qt owns inside a window: the menu of
    the overflow button of a toolbar (``qt_toolbar_ext_button``) is one. Qt keeps a bare pointer to it, so when that
    menu goes before its window, deleting the window touches freed memory: an access violation, now and then (the
    chart tabs have a toolbar that overflows: ``test_charts_window.py``). Deleted here with their window, nothing of
    them is left for that cleanup."""

    from PySide6.QtCore import QCoreApplication, QEvent

    application = QApplication.instance()
    if application is None:
        return
    for widget in [w for w in QApplication.topLevelWidgets() if w.parent() is None]:
        widget.hide()
        widget.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    application.processEvents()


@contextmanager
def theme_put_back():
    """The theme changed inside, put back as it was found (rule 5): the light palette, and the style sheet the
    application had, which is none in a test that has opened no program. Going back to «light» alone left the sheet
    of the light theme on the application, and the windows of later tests measured with it (771 px wide where a test
    makes them 770: the failures of order reported by OGR-CoreBlock with its v0.1.14)."""

    from ogr_ui import themes

    application = qapp()
    sheet = application.styleSheet()
    try:
        yield
    finally:
        themes.apply_theme(application, "light")
        application.setStyleSheet(sheet)
        themes.forget_color_scheme(application)  # review R01-23, RF-2: the colour scheme back to the system's


@contextmanager
def program():
    """A controller with empty preferences; every window closed after, without questions."""

    from ogr_ui import qt_catalog, themes
    from ogr_ui.i18n import current_language, set_language
    from ogr_ui.themes import suite_style

    from ogr_suprablock.gui.app import SupraBlockApp, preferences
    from ogr_suprablock.gui.views import controller as views_controller
    from ogr_suprablock.i18n import install

    application = qapp()
    install()
    language, sheet = current_language(), application.styleSheet()
    styled = suite_style.installed(application)
    prefs = preferences()
    prefs.settings().clear()
    controller = SupraBlockApp(application, prefs)
    # spec 010: no VTK loaded in the background under a test (a test that needs the 3D views loads it), and VTK does
    # not paint off screen (the views keep their data; the captures of the validation paint)
    background, views_controller.BACKGROUND = views_controller.BACKGROUND, False
    try:
        yield controller
    finally:
        views_controller.BACKGROUND = background
        for window in controller.windows():
            window.closing_quietly = True
            window.close()
        application.processEvents()
        delete_windows()
        prefs.settings().clear()
        prefs.settings().sync()
        set_language(language)
        qt_catalog.reset_qt_translator(application)
        if application.styleSheet() != sheet:
            themes.apply_theme(application, "light")  # the light palette back
            application.setStyleSheet(sheet)
        if suite_style.installed(application) and not styled:  # ``apply_saved_look`` puts it on
            themes.remove_style(application)
        themes.forget_color_scheme(application)  # review R01-23, RF-2: the colour scheme back to the system's


@contextmanager
def one_clock():
    """Every project made meanwhile created at the same second. ``summary.created`` is the second a new project is
    made (spec 016, RF-1), and the window starts about a second after the API makes its project: across the turn of a
    second the two projects differed only in it. A test that compares them is about the edit, not the clock."""

    from ogr_suprablock.core.summary import model

    keep = model.now_text
    stamp = keep()
    model.now_text = lambda: stamp
    try:
        yield
    finally:
        model.now_text = keep


@contextmanager
def answers(**replacements):
    """The functions of ``gui.questions`` the test answers, put back after."""

    before = {name: getattr(questions, name) for name in replacements}
    for name, value in replacements.items():
        setattr(questions, name, value)
    try:
        yield
    finally:
        for name, value in before.items():
            setattr(questions, name, value)


@contextmanager
def folder():
    path = Path(tempfile.mkdtemp(prefix="ogr-suprablock-gui-"))
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def recorder():
    """A stand-in for ``questions.tell_error`` that keeps what it was told."""

    told = []

    def tell(parent, title, text):
        told.append(text)

    tell.told = told
    return tell
