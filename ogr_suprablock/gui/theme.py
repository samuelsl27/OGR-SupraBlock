# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The one place the program puts a theme on (review R01-23, RF-2; plan, decisions 1 and 2).

The Windows 11 style of Qt draws the box of a check box and of a radio button by the colour scheme of the **system**
(``QStyleHints.colorScheme``), not by the palette: with Windows light and the dark theme of the program it drew the box
of a light theme (an almost black border, a clear fill) on the dark window, a contrast of 1.33 with its background.
Telling Qt the scheme of the theme draws it as the theme (6.09 in dark, 5.84 in light) and leaves the palette of the
theme as it is; Windows dark with the light theme is the same in the other direction.

The scheme is told **before** ``ogr_ui.themes.apply_theme``: that function keeps the palette of the platform the first
time it runs as the palette of the light theme, and with the scheme told it is the light one even on a dark Windows.

A local copy: when ``ogr_ui.themes.apply_theme`` tells the scheme itself (asked of OGR-GUI,
``Promps/2026_12_18_suprablock_pide_ogr_gui_esquema_de_color_del_tema.md``), this module goes and the program calls it.
"""

from __future__ import annotations

from ogr_ui import themes
from PySide6.QtCore import Qt

#: the colour scheme Qt is told for each theme of the suite
SCHEMES = {"light": Qt.ColorScheme.Light, "dark": Qt.ColorScheme.Dark}


def apply_theme(qapp, name: str) -> None:
    """Put the theme ``name`` on ``qapp``: the colour scheme of the controls, then the palette and the sheet of
    OGR-GUI. A platform without colour schemes (``offscreen``) ignores the first part."""

    tell_scheme(qapp, name)
    themes.apply_theme(qapp, name)


def tell_scheme(qapp, name: str) -> None:
    """Tell Qt the colour scheme of the theme ``name`` (an unknown theme is the light one, as in OGR-GUI)."""

    qapp.styleHints().setColorScheme(SCHEMES.get(name, Qt.ColorScheme.Light))


def forget_scheme(qapp) -> None:
    """Give the colour scheme back to the system (the tests put back what they found, rule 5)."""

    qapp.styleHints().unsetColorScheme()
