# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, RF-3 (rule 2) and RF-33: every visible text goes through ``tr()`` and has its Spanish,
no key is left over, and the language and the theme change without restarting."""

from __future__ import annotations

from pathlib import Path

from _gui import program, qapp

from ogr_ui import themes
from ogr_ui.i18n import current_language, package_translations, set_language, tr
from ogr_ui.testing import texts
from ogr_suprablock.api import units
from ogr_suprablock.api.ops.settings import STEP
from ogr_suprablock.api.ops.joints import IMPORT_STEP, ORIENTATION_STEP, ORIENTATIONS_STEP
from ogr_suprablock.api.ops.joints import PROPERTIES_STEP as JOINT_PROPERTIES_STEP
from ogr_suprablock.api.ops.slope import GEOMETRY_STEP, PROPERTIES_STEP
from ogr_suprablock.api.ops.water import DELETE_SURFACE_STEP, SURFACE_STEP
from ogr_suprablock.api.ops.loads import APPLICATION_STEP, POINT_LOADS_STEP, PRESSURE_STEP, SEISMIC_STEP
from ogr_suprablock.api.ops.support import PATTERNS_STEP, PROPERTIES_STEP as BOLT_PROPERTIES_STEP
from ogr_suprablock.api.ops.support import SHOTCRETE_STEP, SPOT_BOLTS_STEP
from ogr_suprablock.gui.support_dialogs import CHOICE_NAMES as SUPPORT_CHOICES
from ogr_suprablock.core.messages import MESSAGES, TYPE_NAMES, FieldError
from ogr_suprablock.gui.actions import ACTIONS, MENUS
from ogr_suprablock.gui.app import apply_saved_look
from ogr_suprablock.gui.project_settings import PAGES
from ogr_suprablock.gui.load_dialogs import CHOICE_NAMES, FACE_NAMES
from ogr_suprablock.gui.water_dialogs import METHOD_NAMES
from ogr_suprablock.i18n import (
    es_joints,
    es_messages,
    es_project,
    es_slope,
    es_water,
    es_wedge,
    es_window,
    install,
    spanish,
)

GUI = Path(__file__).resolve().parent.parent / "ogr_suprablock" / "gui"

#: texts of the census that are not interface, each with its reason
EXCEPTIONS = {("main_window.py", "do_{}"): "the name of the method of an action, not a text"}
#: entries that are the same in both languages, each a decision
SAME = {
    "{name}[*] — OGR SupraBlock": "the name of the project and of the program",
    "{quantity}: {unit}": "punctuation between two translated texts",
    "{field}: {reason}": "punctuation between two translated texts (spec 002)",
    "Hu": "the factor of the water pressure, a symbol (spec 007)",
    "x ({unit})": "the name of a coordinate and its unit (spec 007)",
    "z ({unit})": "the name of a coordinate and its unit (spec 007)",
    "Variable": "the same word in both languages (spec 008)",
    "Vector": "the same word in both languages (spec 008)",
}


def used_keys() -> set[str]:
    """Every English text the program hands to ``tr()``: written in the window, and carried in a
    table (actions, menus, messages of the core, unit systems, steps of the history)."""

    keys = set(texts.wrapped_keys(GUI))
    keys |= {a.text for a in ACTIONS} | {a.tip for a in ACTIONS} | {title for _, title in MENUS}
    keys |= set(MESSAGES.values()) | set(TYPE_NAMES.values())
    keys |= {units.label(key) for key in units.UNIT_KEYS} | set(units.LISTED.values()) | {STEP}
    keys |= {GEOMETRY_STEP, PROPERTIES_STEP}  # spec 002
    keys |= {ORIENTATIONS_STEP, JOINT_PROPERTIES_STEP, ORIENTATION_STEP, IMPORT_STEP}  # spec 003
    keys |= {page.title for page in PAGES}  # the titles of the pages of «Project Settings» (spec 004)
    keys |= set(METHOD_NAMES.values()) | {SURFACE_STEP, DELETE_SURFACE_STEP}  # spec 007
    keys |= set(CHOICE_NAMES.values()) | set(FACE_NAMES.values())  # spec 008
    keys |= {PRESSURE_STEP, SEISMIC_STEP, POINT_LOADS_STEP, APPLICATION_STEP}
    keys |= set(SUPPORT_CHOICES.values()) | {BOLT_PROPERTIES_STEP, PATTERNS_STEP, SPOT_BOLTS_STEP, SHOTCRETE_STEP}  # 009
    return keys


def test_no_visible_text_is_outside_tr():
    assert texts.counted(GUI, EXCEPTIONS) == []
    assert texts.ghost_exceptions(GUI, EXCEPTIONS) == []
    assert texts.field_census(GUI) == {}


def test_every_text_has_its_spanish_and_no_key_is_left_over():
    table = {**package_translations("es"), **spanish()}
    assert texts.missing_translations(used_keys(), table) == []
    assert sorted(set(spanish()) - used_keys()) == []
    assert texts.identical_translations(spanish(), SAME) == []
    assert install() == []  # OGR-GUI's Spanish is left as it is


def test_no_key_is_in_two_dictionaries():
    parts = [es_messages.ES, es_window.ES, es_project.ES, es_slope.ES, es_joints.ES, es_wedge.ES, es_water.ES]
    for i, one in enumerate(parts):
        for other in parts[i + 1:]:
            assert not set(one) & set(other), set(one) & set(other)


def test_a_message_of_the_core_reads_in_spanish():
    install()
    before = current_language()
    try:
        set_language("es")
        error = FieldError("field.type", "model.settings.analyses.wedge", expected=_term("true or false"),
                           found=_term("a text"))
        assert error.said.render(tr) == "model.settings.analyses.wedge: se esperaba verdadero o falso y hay un texto"
    finally:
        set_language(before)


def _term(text):
    from ogr_suprablock.core.messages import Term

    return Term(text)


def test_the_language_changes_at_once_with_the_same_projects_and_histories():
    with program() as app:
        old = app.new_project()
        old.apply_settings({"units": "metric_mpa"})
        old.resize(900, 640)
        qapp().processEvents()
        size = old.size()
        app.change_language("es")
        qapp().processEvents()
        [new] = app.windows()
        assert new is not old and new.project_id == old.project_id
        assert new.document.history.steps() == ["Project settings"]
        assert [a.text() for a in new.menuBar().actions()] == ["Archivo", "Editar", "Ver", "Análisis", "Talud",
                                                              "Juntas", "Cargas", "Sostenimiento", "Ventana",
                                                              "Ayuda"]
        assert new.actions_by_key["undo"].text() == "Deshacer: Ajustes del proyecto"
        assert new.calc_label.text() == "Listo"
        assert new.size() == size, (new.size(), size)
        assert app.prefs.saved_language() == "es"
        assert len(app.workspace.documents) == 1  # the rebuilt window closed no project


def test_the_theme_changes_at_once_and_both_are_remembered():
    with program() as app:
        window = app.new_project()
        app.change_theme("dark")
        assert themes.current_theme(qapp()) == "dark" and app.windows() == [window]
        app.change_language("es")
        set_language("en")
        themes.apply_theme(qapp(), "light")
        apply_saved_look(qapp(), app.prefs)  # what the next session does before its first window
        assert current_language() == "es" and themes.current_theme(qapp()) == "dark"
