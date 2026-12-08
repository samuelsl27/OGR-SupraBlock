# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, RF-6, RF-9, RF-23, RF-24: the ``settings`` section and the catalogue of messages."""

from __future__ import annotations

from _fakes import PLANAR, WEDGE, analyses

from ogr_suprablock.core.messages import MESSAGES, FieldError, Said, Term, say
from ogr_suprablock.core.project.model import default_project, user_defaults_of
from ogr_suprablock.core.project.sections import SECTIONS, SETTINGS, Settings, check_settings


def _error(fn, *args) -> FieldError:
    try:
        fn(*args)
    except FieldError as error:
        return error
    raise AssertionError("no error")


def test_settings_is_the_first_section_and_defaults_to_every_analysis_active():
    assert list(SECTIONS)[0] == "settings"
    with analyses(WEDGE, PLANAR):
        assert dict(SETTINGS.default().analyses) == {"wedge": True, "planar": True}
    with analyses():
        assert dict(SETTINGS.default().analyses) == {}


def test_settings_read_back_what_they_write():
    with analyses(WEDGE, PLANAR):
        value = Settings({"wedge": False, "planar": True})
        assert SETTINGS.read(SETTINGS.write(value), "model.settings") == value


def _written(analyses):
    """Settings as the file writes them (spec 004 added ``design`` and ``wedge``), with ``analyses``."""

    return {**SETTINGS.write(SETTINGS.default()), "analyses": analyses}


def test_an_unknown_missing_or_wrong_field_is_named_by_its_path():
    with analyses(WEDGE, PLANAR):
        unknown = _error(SETTINGS.read, _written({"wedge": True, "planar": True, "toppling": True}), "model.settings")
        assert unknown.path == "model.settings.analyses.toppling" and unknown.said.code == "field.unknown"
        missing = _error(SETTINGS.read, _written({"wedge": True}), "model.settings")
        assert missing.path == "model.settings.analyses.planar" and missing.said.code == "field.missing"
        wrong = _error(SETTINGS.read, _written({"wedge": "yes", "planar": True}), "model.settings")
        assert wrong.path == "model.settings.analyses.wedge" and wrong.said.code == "field.type"
        assert "expected true or false, found a text" in wrong.said.english


def test_all_analyses_unticked_is_refused():
    with analyses(WEDGE, PLANAR):
        error = _error(SETTINGS.read, _written({"wedge": False, "planar": False}), "model.settings")
        assert error.said.code == "settings.no_analysis" and error.path == "model.settings.analyses"
    with analyses():
        check_settings(Settings({}))  # with no analysis registered there is nothing to tick


def test_the_default_project_takes_the_users_settings_and_ignores_invalid_ones():
    with analyses(WEDGE, PLANAR):
        project = default_project("metric_kpa")
        assert project.units == "metric_kpa" and list(project.sections) == list(SECTIONS)
        mine = user_defaults_of(project.with_units("imperial_psf").with_section(
            "settings", Settings({"wedge": True, "planar": False})))
        again = default_project("metric_kpa", mine)
        assert again.units == "imperial_psf" and dict(again.section("settings").analyses) == {"wedge": True,
                                                                                            "planar": False}
        broken = default_project("metric_kpa", {"settings": {"analyses": {"wedge": False, "planar": False}}})
        assert dict(broken.section("settings").analyses) == {"wedge": True, "planar": True}


def test_messages_are_english_templates_and_terms_are_translated():
    said = say("compute.failed", analysis=Term("Wedge"), reason="empty")
    assert said.english == "Wedge: the calculation failed: empty"
    spanish = {MESSAGES["compute.failed"]: "{analysis}: el cálculo ha fallado: {reason}", "Wedge": "Cuña"}
    assert said.render(lambda text: spanish.get(text, text)) == "Cuña: el cálculo ha fallado: empty"
    assert isinstance(said, Said)
    try:
        say("no.such.code")
    except KeyError:
        pass
    else:
        raise AssertionError("an unknown code must fail")
