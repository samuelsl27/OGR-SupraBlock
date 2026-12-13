# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The translation of the language of the report, without changing the language of the window (spec 016, RF-10;
plan, «Traductor por idioma sin cambiar el activo»).

The active language is ``tr`` itself; another one reads the dictionary that ``ogr_ui.i18n`` holds for it (OGR-GUI's,
OGR-CoreBlock's and this program's Spanish, installed at start) through its public way back, ``english_keys``; English
is the identity (its texts are their keys).
"""

from __future__ import annotations

from typing import Callable

from ogr_ui.i18n import available_languages, current_language, english_keys, tr


def report_language(chosen: str) -> str:
    """The language of the report: the one chosen in its options («» the window's)."""

    return chosen if chosen in available_languages() else current_language()


def report_translator(language: str) -> Callable[[str], str]:
    if language == current_language():
        return tr
    if language == "en":
        return lambda text: text
    from ogr_suprablock.i18n import install

    install()  # the program's Spanish, if the window has not given it yet (a test)
    table = {key: text for text, keys in english_keys(language).items() for key in keys}
    return lambda text: table.get(text, text)
