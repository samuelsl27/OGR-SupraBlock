# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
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
from ogr_suprablock.core.views import columns as view_columns
from ogr_suprablock.core.views.filters import QuickFilter
from ogr_suprablock.api.ops import results as result_ops
from ogr_suprablock.api.ops import sensitivity as sensitivity_ops
from ogr_suprablock.core.sensitivity.variables import TERMS as SENSITIVITY_TERMS
from ogr_suprablock.gui.views import display_dialog as display_names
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
SECTION_2D = GUI.parent / "core" / "views" / "section2d.py"

#: the texts of the report of the self-test of an executable, a JSON file for the build (spec 021)
_SELF_TEST = "the report of the self-test, a JSON file for the build, not the interface (spec 021)"

#: texts of the census that are not interface, each with its reason
EXCEPTIONS = {("main_window.py", "do_{}"): "the name of the method of an action, not a text",
              ("main_window.py", "{}_icon"): "the key of a place of the status bar (spec 010)",
              ("main_window.py", "data_tips_{}"): "the key of an action (spec 010)",
              ("views/filters_dialog.py", "filters[{}]"): "the path of a field in a message (spec 010)",
              ("views/scene.py", "{}:water"): "the key of a piece of the 3D view (spec 010)",
              ("views/scene.py", "toppling:{}:{}"): "the key of a piece of the 3D view (spec 010)",
              ("views/scene.py", "{}:bolts"): "the key of a piece of the 3D view (spec 010)",
              ("views/scene.py", "{}:loads"): "the key of a piece of the 3D view (spec 010)",
              ("views/scene.py", "{}:plates"): "the key of a piece of the 3D view (review R01-17)",
              ("views/scene.py", "{}:bonded"): "the key of a piece of the 3D view (R02-11)",
              ("views/scene.py", "{}:diagrams"): "the key of a piece of the 3D view (R02-11)",
              ("views/scene.py", "{}:shotcrete"): "the key of a piece of the 3D view (review R01-17)",
              ("load_dialogs.py", "point_loads.{}.magnitude"): "the key of the datum of a button (spec 012)",
              ("bench/dialog.py", "persistence.{}.mean"): "the key of a box of the dialog (spec 013)",
              ("bench/dialog.py", "persistence.{}"): "the key of the datum of a button (spec 013)",
              ("bench/dialog.py", "design.{}"): "the key of a box of the dialog (spec 013)",
              ("load_dialogs.py", "application.{}"): "the key of the datum of a button (spec 018)",
              ("slope_dialogs.py", "material.{}"): "the key of the datum of a button (spec 018)",
              ("app_icon.py", "ogr-suprablock-{}.png"): "the name of a file of the icon (spec 020)",
              ("selftest.py", "P{}"): "the name of a joint property of the case of the self-test (spec 021)",
              ("selftest.py", "p{}"): "the id of a joint property of the case of the self-test (spec 021)",
              ("selftest.py", "{} = {} (Hoek and Bray {} ± {})"): _SELF_TEST,
              ("selftest.py", "mode {} (sliding on both joints)"): _SELF_TEST,
              ("selftest.py", "V = {} m³, FS = {}, {}"): _SELF_TEST,
              ("selftest.py", "{} samples in {} processes, the same as in one"): _SELF_TEST,
              ("selftest.py", "{}, {} bytes"): _SELF_TEST,
              ("selftest.py", "{} files"): _SELF_TEST,
              ("selftest.py", "{} examples, FS = {}"): _SELF_TEST,
              ("selftest.py", "{}, 3D view {}x{}"): _SELF_TEST,
              ("selftest.py", "{} pages, {} bytes"): _SELF_TEST,
              ("selftest.py", "{}, 3D view loaded, not drawn: no OpenGL 3.2 here ({})"): _SELF_TEST}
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
    "No": "the same word in both languages (spec 010)",
    "Individual": "the same word in both languages (spec 010)",
    "General": "the same word in both languages (spec 010)",
    "Normal": "the same word in both languages (spec 010)",
    "CSV": "the name of a file format, a word the command search finds an order by (R01-19, RF-5)",
    "FS {fs}": "a symbol and a number (spec 010)",
    "V {volume}": "a symbol and a number (spec 010)",
    "x = {x}, z = {z}": "the names of two coordinates (spec 010)",
    "{variable} = {value} · FS {fs}": "a name, a number and a symbol (spec 011)",
    "3σ": "three times a symbol (spec 012, as the common editor of OGR-CoreBlock 016)",
    "{distribution}, σ = {deviation}": "a name, a symbol and a number (spec 012)",
    "Beta": "the name of a distribution, the same in both languages (spec 014)",
    "Gamma": "the name of a distribution, the same in both languages (spec 014)",
    "Triangular": "the name of a distribution, the same in both languages (spec 014)",
    "Lognormal": "the name of a distribution, the same in both languages (spec 014)",
    "<": "a symbol of a comparison (spec 014)",
    ">": "a symbol of a comparison (spec 014)",
    "≤": "a symbol of a comparison (spec 014)",
    "≥": "a symbol of a comparison (spec 014)",
    "{angle}°": "a number and its unit (spec 014)",
    "ID {id}": "an abbreviation and a number, the same in both languages (spec 014)",
    "{x} = {xv} · {y} = {yv}": "two names and two numbers (spec 014)",
    "{variable}: {low} – {high} · {axis}: {value}": "names and numbers (spec 014)",
    "OGR SupraBlock {program} · OGR-CoreBlock {core}": "the names of the programs and their versions (spec 016)",
    "Mohr-Coulomb": "the name of a strength model, the same in both languages (spec 016)",
    "Barton-Bandis": "the name of a strength model, the same in both languages (spec 016)",
    "Split set": "the name of a type of bolt, the same in both languages (spec 016)",
    "Swellex": "the name of a type of bolt, the same in both languages (spec 016)",
    "A4": "the name of a size of paper (spec 016)",
    "N/A": "«not applicable», the same in both languages (spec 017)",
    "{analysis}, {joint}": "punctuation between two translated texts (R02-21)",
    "{name}: {poles}, {sets}, {user}": "punctuation between a name and three translated counts (review R01-23)",
}


def dimension_titles() -> set[str]:
    """Review R01-23, RF-4: the titles of the dimensions of the 2D section, read from its source. They reach ``tr()``
    as a variable (``section_view``), so the census of the window does not see them: «Distance to Crest» and «Upper
    Face Height» went out in English in the Spanish window."""

    import re

    source = SECTION_2D.read_text(encoding="utf-8")
    titles = set(re.findall(r'Dimension\("\w+", "([^"]+)"', source))
    for chosen in re.findall(r'title = "([^"]+)" if .* else "([^"]+)"', source):  # chosen by the analysis
        titles |= set(chosen)
    return titles


def used_keys() -> set[str]:
    """Every English text the program hands to ``tr()``: written in the window, and carried in a
    table (actions, menus, messages of the core, unit systems, steps of the history)."""

    keys = set(texts.wrapped_keys(GUI))
    keys |= {a.text for a in ACTIONS} | {a.tip for a in ACTIONS} | {title for _, title in MENUS}
    keys |= {word for a in ACTIONS for word in a.words}  # R01-19, RF-5
    keys |= set(MESSAGES.values()) | set(TYPE_NAMES.values())
    keys |= {units.label(key) for key in units.UNIT_KEYS} | set(units.LISTED.values()) | {STEP}
    keys |= {GEOMETRY_STEP, PROPERTIES_STEP}  # spec 002
    keys |= {ORIENTATIONS_STEP, JOINT_PROPERTIES_STEP, ORIENTATION_STEP, IMPORT_STEP}  # spec 003
    keys |= {page.title for page in PAGES}  # the titles of the pages of «Project Settings» (spec 004)
    keys |= set(METHOD_NAMES.values()) | {SURFACE_STEP, DELETE_SURFACE_STEP}  # spec 007
    keys |= set(CHOICE_NAMES.values()) | set(FACE_NAMES.values())  # spec 008
    keys |= {PRESSURE_STEP, SEISMIC_STEP, POINT_LOADS_STEP, APPLICATION_STEP}
    keys |= set(SUPPORT_CHOICES.values()) | {BOLT_PROPERTIES_STEP, PATTERNS_STEP, SPOT_BOLTS_STEP, SHOTCRETE_STEP}  # 009
    # spec 010: the titles and texts of the columns, the quick filter
    keys |= {c.title for cs in view_columns.COLUMNS.values() for c in cs} | set(view_columns.TEXTS) | {QuickFilter.name}
    keys |= {c.note for cs in view_columns.COLUMNS.values() for c in cs if c.note}  # review R01-27, RF-3
    keys |= set(result_ops.TITLES.values()) | {"∞ (stable)", "(filtered)", result_ops.COLUMNS_STEP,
                                                result_ops.FILTERS_STEP, result_ops.DISPLAY_STEP}
    keys |= set(display_names.DECIMAL_NAMES.values()) | set(display_names.COLOUR_NAMES.values())
    keys |= set(display_names.OPTION_NAMES.values()) | set(display_names.DATA_TIP_NAMES.values())
    # spec 011: the fields of the names of the variables, the step, the titles and the table
    keys |= set(SENSITIVITY_TERMS) | {sensitivity_ops.STEP} | set(sensitivity_ops.TEXTS.values())
    # spec 012: what the progress says in each failure and the column of the sample
    from ogr_suprablock.gui.app import PHASE_TEXTS

    keys |= set(PHASE_TEXTS.values()) | {view_columns.SAMPLE_TITLE}
    # spec 013: the step and the texts of the tables of the bench design, the names of the choices of its dialog
    from ogr_suprablock.api.ops import bench as bench_ops
    from ogr_suprablock.gui.bench import dialog as bench_dialog

    keys |= {bench_ops.STEP} | set(bench_ops.TEXTS.values())
    keys |= set(bench_dialog.LENGTH_NAMES.values()) | set(bench_dialog.SPACING_NAMES.values())
    keys |= set(bench_dialog.OPTION_NAMES.values())
    # spec 014: the texts of the charts of the API, the names of the distributions, the charts of the bench, the
    # palettes, the titles of the dialogs and the names of the comparisons
    from ogr_suprablock.api.ops import charts as chart_ops
    from ogr_suprablock.gui.charts import dialogs as chart_dialogs
    from ogr_suprablock.gui.charts.options import PALETTES

    keys |= set(chart_ops.TEXTS.values()) | set(chart_ops.FIT_NAMES.values()) | set(chart_ops.BENCH_NAMES.values())
    keys |= {name for name, _colours in PALETTES.values()} | set(chart_dialogs.TITLES.values())
    keys |= {shown for _code, shown in chart_dialogs.OPERATORS}
    # spec 015: the steps, the names of the table of the scaling, the options of the filter and the modes they exclude,
    # the titles of the dialog of the scaling and the column of the blocks excluded
    from ogr_suprablock.api.ops import scale as scale_ops
    from ogr_suprablock.core.modes.model import EXCLUDED_NAMES, OPTION_NAMES  # EXCLUDED_NAMES: R01-12
    from ogr_suprablock.gui.scale import filter_dialog, scale_dialog

    keys |= {scale_ops.FILTER_STEP, scale_ops.SCALE_STEP, result_ops.EXCLUDED_TITLE}
    keys |= set(scale_ops.GROUPS.values()) | set(scale_ops.ROLE_NAMES.values()) | set(scale_ops.MEASURE_NAMES.values())
    keys |= set(scale_ops.REASONS.values()) | set(EXCLUDED_NAMES.values()) | set(scale_dialog.TITLES.values())
    keys |= set(filter_dialog.OPTION_TEXTS.values()) | set(filter_dialog.OPTION_TIPS.values())
    # spec 016: the steps, the texts of the report and the names of the favourable forces
    from ogr_suprablock.api.ops import report as report_ops
    from ogr_suprablock.api.ops import summary as summary_ops
    from ogr_suprablock.api.report.texts import all_texts

    keys |= {report_ops.STEP, report_ops.PAGE_STEP, summary_ops.STEP} | all_texts() | set(result_ops.FAVOURABLE_NAMES.values())
    from ogr_suprablock.gui.report import summary_dialog, window as report_window

    keys |= set(summary_dialog.LABELS.values()) | set(report_window.STYLE_NAMES.values())
    keys |= set(report_window.PAGE_NAMES.values()) | set(report_window.LANGUAGE_NAMES.values())
    keys |= {text for pair in report_window.TOOL_TEXTS.values() for text in pair}
    keys |= set(report_window.FIGURE_NAMES.values()) | set(report_window.FIGURE_TEMPLATES.values())
    # spec 018: the labels of the ratios of the point of application and of the intact rock
    from ogr_suprablock.gui import load_dialogs, slope_dialogs

    keys |= {label for _name, label in load_dialogs.RATIOS} | {label for _name, label in slope_dialogs.ROCK_FIELDS}
    # spec 017: the texts of the files of the batch and of its dialog
    from ogr_suprablock.api.ops import batch as batch_ops
    from ogr_suprablock.gui import batch_dialog

    keys |= set(batch_ops.TEXTS) | set(batch_dialog.TEXTS)
    # R01-04: the sentences that say where the angle of Barton-Bandis passes 70°, and the names of the joints
    keys |= set(result_ops.ANGLE_TEXTS.values()) | {n for names in result_ops.ANGLE_FACE_NAMES.values()
                                                     for n in names.values()}
    # R01-34: the sentence that says the tension crack does not reach a block
    keys |= set(result_ops.CRACK_TEXTS.values())
    # review R01-27, RF-4: the sentence that says the shear strength includes the waviness
    keys |= set(result_ops.WAVINESS_TEXTS.values()) | {result_ops.TOPPLING_BLOCKS_NOTE}  # and RF-5
    # review R01-28, RF-2: the sentences that say why a toppling joint is at the lower limit
    keys |= set(result_ops.LOWER_LIMIT_TEXTS.values())
    # R02-06, RF-3: the sentences that say what the mode of a toppling block is with the slope standing
    keys |= set(result_ops.MODES_TEXTS.values())
    # R02-12: the table of the bolts of a block
    keys |= set(result_ops.BLOCK_BOLT_TEXTS.values())
    # R03-04: what the search of the spacing of a bolt pattern gave
    from ogr_suprablock.api.ops.support import SEARCH_TEXTS

    keys |= set(SEARCH_TEXTS.values())
    # R02-22: the texts of the example models, those of their files
    from ogr_suprablock.core import examples

    keys |= {t for key, _ in examples.EXAMPLES for t in examples.texts(examples.load(key, units.UNIT_KEYS)) if t}
    # review R01-23, RF-4: the titles of the dimensions of the 2D section
    keys |= dimension_titles()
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


def test_every_dimension_of_the_2d_section_reads_in_spanish():
    """Review R01-23, RF-4."""

    titles = dimension_titles()
    assert {"Distance to Crest", "Upper Face Height", "Wedge Height", "Slope Angle"} <= titles, titles
    table = {**package_translations("es"), **spanish()}
    assert texts.missing_translations(titles, table) == []
    assert table["Upper Face Height"] == "Altura de la cara superior"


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
                                                              "Juntas", "Cargas", "Sostenimiento", "Resultados",
                                                              "Ventana", "Ayuda"]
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
