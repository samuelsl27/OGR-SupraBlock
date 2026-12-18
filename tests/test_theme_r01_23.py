# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-23: the dark theme and the Spanish window.

The colour scheme told to Qt with the theme (RF-2), the icons of the failures in the status bar and the magnifier of
the command search in the theme active (RF-1), the red of the warning of the project settings (RF-2) and the options
panel of the charts as wide as its text (RF-5). The check box and the panel are also measured where the defect was, on
the Windows platform, in a process of their own (the ``offscreen`` platform of the suite has no colour scheme and no
Windows 11 style): see :data:`MEASURE`.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from _gui import program, qapp, theme_put_back
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QScrollArea

from ogr_ui.i18n import current_language, set_language
from ogr_ui.themes import theme_color
from ogr_suprablock.gui import theme
from ogr_suprablock.gui.app import apply_saved_look
from ogr_suprablock.gui.charts.options import LEAST_WIDTH, OptionsPanel
from ogr_suprablock.gui.views.common import analysis_icon
from ogr_suprablock.i18n import install

ROOT = Path(__file__).resolve().parent.parent


def contrast(one: QColor, other: QColor) -> float:
    """The contrast ratio of two colours (WCAG 2.1, «relative luminance» and «contrast ratio»)."""

    def channel(value: int) -> float:
        value /= 255.0
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    def luminance(c: QColor) -> float:
        return 0.2126 * channel(c.red()) + 0.7152 * channel(c.green()) + 0.0722 * channel(c.blue())

    high, low = sorted((luminance(one), luminance(other)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def best_contrast(image, background: QColor) -> float:
    """The contrast of the opaque pixel of ``image`` that stands out most on ``background``: a mark can be seen if
    its strokes can."""

    best = 1.0
    for x in range(image.width()):
        for y in range(image.height()):
            colour = image.pixelColor(x, y)
            if colour.alpha() > 200:
                best = max(best, contrast(colour, background))
    return best


class _Told:
    """A stand-in for ``theme.tell_scheme`` that keeps the themes it was told."""

    def __init__(self):
        self.themes = []
        self.real = theme.tell_scheme

    def __call__(self, qapp_, name):
        self.themes.append(name)
        self.real(qapp_, name)

    def __enter__(self):
        theme.tell_scheme = self
        return self

    def __exit__(self, *_exc):
        theme.tell_scheme = self.real


# ------------------------------------------------------------------------------------- RF-2: the colour scheme


def test_the_colour_scheme_goes_with_the_theme_when_it_changes_and_when_the_program_starts():
    from PySide6.QtCore import Qt

    assert theme.SCHEMES == {"light": Qt.ColorScheme.Light, "dark": Qt.ColorScheme.Dark}
    with program() as app, _Told() as told:
        app.new_project()
        app.change_theme("dark")
        app.change_theme("light")
        app.change_theme("dark")
        apply_saved_look(qapp(), app.prefs)  # what the next session does before its first window
        assert told.themes == ["dark", "light", "dark", "dark"]


#: the measure on the Windows platform, in a process of its own: a check box unticked in each theme (the box against
#: the background of the control), through the program and through OGR-GUI alone (the defect), and the options panel
#: in Spanish
MEASURE = r"""
import json, sys
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QCheckBox, QScrollArea, QVBoxLayout, QWidget
sys.path.insert(0, sys.argv[1])
from test_theme_r01_23 import contrast
app = QApplication([])
from ogr_ui import themes
from ogr_ui.i18n import set_language
from ogr_suprablock.gui import theme
from ogr_suprablock.gui.charts.options import OptionsPanel
from ogr_suprablock.i18n import install

def box_contrast():
    holder = QWidget()
    holder.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    box = QCheckBox("Show grid")
    QVBoxLayout(holder).addWidget(box)
    holder.show()
    app.processEvents()
    image = box.grab().toImage()
    background = image.pixelColor(image.width() - 1, image.height() // 2)
    best = max(contrast(image.pixelColor(x, y), background) for x in range(20) for y in range(image.height()))
    holder.close()
    return best

out = {"style": app.style().name()}
for name in ("dark", "light", "dark"):
    theme.apply_theme(app, name)
    out.setdefault("program", []).append(box_contrast())
theme.forget_scheme(app)
themes.apply_theme(app, "light")
themes.apply_theme(app, "dark")  # OGR-GUI alone: the scheme of the system
out["ogr_gui_dark"] = box_contrast()
install()
set_language("es")
panel = OptionsPanel()
panel.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
panel.resize(panel.width(), 600)
panel.show()
app.processEvents()
scroll = panel.findChild(QScrollArea)
out["panel"] = {"width": scroll.viewport().width(), "content": scroll.widget().sizeHint().width(),
                "bar": scroll.horizontalScrollBar().isVisible()}
print(json.dumps(out))
"""


def test_on_windows_a_check_box_reads_in_both_themes_and_the_spanish_panel_fits():
    """RF-2 and RF-5 where the defect was. On another system the Windows 11 style is not there: nothing to measure."""

    if sys.platform != "win32":
        return
    env = dict(os.environ, QT_QPA_PLATFORM="windows", OGR_SETTINGS_DIR=tempfile.mkdtemp(prefix="r01-23-"))
    done = subprocess.run([sys.executable, "-c", MEASURE, str(Path(__file__).resolve().parent)], env=env,
                          capture_output=True, text=True, cwd=str(ROOT), timeout=120)
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout.strip().splitlines()[-1])
    if out["style"] != "windows11":  # an older Windows: the style draws by the palette
        return
    dark, light, dark_again = out["program"]
    assert dark >= 3.0 and light >= 3.0 and dark_again >= 3.0, out  # WCAG 2.1, 1.4.11
    assert out["ogr_gui_dark"] < 3.0, out  # the defect, while OGR-GUI does not tell the scheme (then: drop this line)
    panel = out["panel"]
    assert not panel["bar"] and panel["width"] >= panel["content"], out


def test_the_red_of_the_warning_of_the_project_settings_is_the_theme_s():
    with program() as app:
        window = app.new_project()
        app.change_theme("dark")
        window.do_project_settings()
        dialog = window.settings_dialog
        page = dialog.page("Analysis")
        assert theme_color("accent") in page.warning.styleSheet() and "#c0392b" not in page.warning.styleSheet()
        dialog.reject()


# ------------------------------------------------------------------------------------- RF-1: the icons


def test_the_icons_of_the_failures_in_the_status_bar_follow_the_theme():
    with program() as app:
        window = app.new_project()
        for name in ("dark", "light"):
            app.change_theme(name)
            bar = QColor(qapp().palette().color(qapp().palette().ColorRole.Window))
            for key in ("wedge", "planar", "toppling"):
                image = window.status_slots[f"{key}_icon"].pixmap().toImage()
                strokes = {image.pixelColor(x, y).name() for x in range(image.width()) for y in range(image.height())
                           if image.pixelColor(x, y).alpha() > 200}
                assert best_contrast(image, bar) >= 3.0, (name, key)
                if key == "planar":  # its plane is a bare line of the ink of the theme (it was #505050: 1.41 in dark)
                    assert contrast(QColor(theme_color("ink")), bar) >= 3.0
                    assert any(contrast(QColor(c), QColor(theme_color("ink"))) < 1.5 for c in strokes), name
        with theme_put_back():
            from ogr_ui import themes

            themes.apply_theme(qapp(), "dark")
            dark = analysis_icon("planar").toImage()
            themes.apply_theme(qapp(), "light")
            light = analysis_icon("planar").toImage()
            assert dark != light


def test_the_magnifier_of_the_command_search_is_light_in_the_dark_theme():
    with program() as app:
        window = app.new_project()
        app.change_theme("dark")
        qapp().processEvents()  # the search makes its icon again once the theme is in (OGR-GUI 0.2.4)
        bar = QColor(theme_color("canvas_bg_gray"))
        for key in ("find_command", "compute", "save"):
            image = window.actions_by_key[key].icon().pixmap(24, 24).toImage()
            assert best_contrast(image, bar) >= 3.0, key


# ------------------------------------------------------------------------------------- RF-5: the options panel


def test_the_options_panel_is_as_wide_as_its_text_in_each_language_with_no_horizontal_bar():
    qapp()
    install()
    before = current_language()
    widths = {}
    try:
        for code in ("en", "es"):
            set_language(code)
            panel = OptionsPanel()
            scroll = panel.findChild(QScrollArea)
            assert scroll.horizontalScrollBarPolicy().name == "ScrollBarAlwaysOff"
            content = scroll.widget().sizeHint().width()
            room = scroll.verticalScrollBar().sizeHint().width() + 2 * scroll.frameWidth()
            assert panel.width() == max(LEAST_WIDTH, content + room) and panel.maximumWidth() == panel.width()
            widths[code] = panel.width()
            panel.deleteLater()
        # the same panel retranslated takes the width of the new language
        set_language("en")
        panel = OptionsPanel()
        set_language("es")
        panel.retranslate()
        assert panel.width() == widths["es"]
        panel.deleteLater()
    finally:
        set_language(before)
