# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 015, RF-1, RF-7 to RF-9, RF-14, RF-16: the ``mode_filter`` and ``scale`` sections, their checks, their
fingerprints, what keeps the scaling and the persistence apart, and format version 14."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from _fakes import UNIT_KEYS, analyses

from ogr_suprablock.core.bench.model import Bench, Design, Persistence, blocked
from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.modes.model import OPTIONS, ModeFilter, effective, excludes
from ogr_suprablock.core.modes.section import MODE_FILTER
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.fingerprint import document_fingerprint, model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.scale.model import (
    PLANAR_PARAMETERS,
    WEDGE_PARAMETERS,
    Limit,
    Scale,
    extra_options,
    scale_blocked,
    scaling_on,
)
from ogr_suprablock.core.scale.section import SCALE

DATA = Path(__file__).resolve().parent / "data"


def _error(section, data, path_end):
    try:
        section.read(data, f"model.{section.key}")
    except FieldError as error:
        assert error.path.endswith(path_end), (error.path, path_end)
        return error.said.code
    raise AssertionError("no error")


def _scaled(project, analysis="wedge", **limits):
    scale = project.section("scale")
    changed = scale.of(analysis).with_limits({key.replace("__", "."): Limit(True, value)
                                              for key, value in limits.items()})
    return project.with_section("scale", replace(scale, **{analysis: changed}))


# ------------------------------------------------------------ the mode filter (RF-1)


def test_the_filter_is_off_and_admits_every_mode_by_default():
    """RF-1: the options of the dialog of the reference (and the three of the basal joint of its file), all ticked."""

    found = default_project("metric_kpa").section("mode_filter")
    assert found == ModeFilter() and not found.applied
    assert OPTIONS == ("both", "joint_1", "joint_2", "basal", "joint_1_basal", "joint_2_basal", "stable", "upslope",
                       "lose_contact")
    assert all(found.admits(option) for option in OPTIONS)
    assert excludes(found) == () and not effective(found)


def test_the_filter_reads_back_and_names_a_bad_field():
    value = ModeFilter(applied=True, joint_1=False, upslope=False)
    written = MODE_FILTER.write(value)
    assert MODE_FILTER.read(written, "model.mode_filter") == value
    assert _error(MODE_FILTER, {**written, "joint_1": "no"}, "mode_filter.joint_1") == "field.type"
    assert _error(MODE_FILTER, {**written, "extra": True}, "mode_filter.extra") == "field.unknown"
    missing = dict(written)
    missing.pop("stable")
    assert _error(MODE_FILTER, missing, "mode_filter.stable") == "field.missing"


def test_a_filter_that_excludes_nothing_is_not_applied():
    """«Casos límite»: applied with every box ticked changes nothing; cleared but not applied neither."""

    assert excludes(ModeFilter(applied=True)) == () and not effective(ModeFilter(applied=True))
    assert excludes(ModeFilter(applied=False, joint_1=False)) == ()
    assert excludes(ModeFilter(applied=True, joint_2=False, stable=False)) == ("joint_2", "stable")


def test_the_fingerprint_moves_only_when_the_filter_excludes_something():
    """Decision 12: ticking «Apply» alone, or clearing a box without applying, does not make results out of date."""

    project = default_project("metric_kpa")
    base = model_fingerprint(project)
    for idle in (ModeFilter(applied=True), ModeFilter(applied=False, both=False)):
        changed = project.with_section("mode_filter", idle)
        assert model_fingerprint(changed) == base
        assert document_fingerprint(changed) != document_fingerprint(project)
    assert model_fingerprint(project.with_section("mode_filter", ModeFilter(applied=True, both=False))) != base


# ------------------------------------------------------------ the limits (RF-7 to RF-9)


def test_the_parameters_of_each_failure_are_those_of_the_dialogs_of_the_reference():
    """RF-8, RF-9 (decision 6): trace and persistence of joint 1, joint 2, the crack and the basal joint, volume and
    weight in the wedge; persistence of the plane and of the crack, volume and weight in the planar failure; none
    ticked by default."""

    assert list(WEDGE_PARAMETERS) == [
        "trace_length.joint_1", "trace_length.joint_2", "trace_length.tension_crack", "trace_length.basal",
        "persistence.joint_1", "persistence.joint_2", "persistence.tension_crack", "persistence.basal", "volume",
        "weight"]
    assert list(PLANAR_PARAMETERS) == ["persistence.joint", "persistence.tension_crack", "volume", "weight"]
    scale = default_project("metric_kpa").section("scale")
    assert scale == Scale()
    assert scale.wedge.active() == {} and scale.planar.active() == {}
    assert [key for key, _ in scale.wedge.limits] == list(WEDGE_PARAMETERS)


def test_the_limits_read_back_and_a_value_of_zero_is_refused():
    """RF-16 and «Casos límite»: a scaling value of 0 is refused by its path."""

    project = _scaled(default_project("metric_kpa"), trace_length__joint_1=10.0, volume=50.0)
    value = project.section("scale")
    written = SCALE.write(value)
    assert written["wedge"]["trace_length"]["joint_1"] == {"active": True, "value": 10.0}
    assert written["planar"]["persistence"]["tension_crack"] == {"active": False, "value": 10.0}
    assert SCALE.read(written, "model.scale") == value
    bad = {**written, "wedge": {**written["wedge"], "volume": {"active": False, "value": 0.0}}}
    assert _error(SCALE, bad, "scale.wedge.volume.value") == "field.positive"
    extra = {**written, "planar": {**written["planar"], "trace_length": {}}}
    assert _error(SCALE, extra, "scale.planar.trace_length") == "field.unknown"
    other = {**written, "toppling": {}}
    assert _error(SCALE, other, "scale.toppling") == "field.unknown"


def test_maximize_clears_every_limit_and_keeps_the_values():
    """RF-13 (decision 13)."""

    project = _scaled(default_project("metric_kpa"), trace_length__joint_1=10.0, weight=500.0)
    wedge = project.section("scale").wedge
    cleared = wedge.cleared()
    assert cleared.active() == {} and cleared.limit("trace_length.joint_1") == Limit(False, 10.0)
    assert cleared.limit("weight") == Limit(False, 500.0)


def test_the_fingerprint_has_only_the_limits_ticked():
    project = default_project("metric_kpa")
    base = model_fingerprint(project)
    scale = project.section("scale")
    untouched = scale.wedge.with_limits({"volume": Limit(False, 1.0)})
    assert model_fingerprint(project.with_section("scale", replace(scale, wedge=untouched))) == base
    assert model_fingerprint(_scaled(project, volume=1.0)) != base
    assert model_fingerprint(_scaled(project, "planar", volume=1.0)) != model_fingerprint(_scaled(project, volume=1.0))


def test_the_options_of_an_analysis_come_from_the_project():
    """Plan, «Las opciones vienen del proyecto»: the filter only when it excludes something; the limits ticked of that
    failure; the minimum size of the blocks only when one is ticked (review R01-12)."""

    project = default_project("metric_kpa")
    assert extra_options(project, "wedge") == {"mode_filter": None, "minimum": None, "scale": None}
    flt = ModeFilter(applied=True, both=False)
    project = _scaled(project.with_section("mode_filter", flt), volume=5.0)
    assert extra_options(project, "wedge") == {"mode_filter": flt, "minimum": None, "scale": {"volume": 5.0}}
    assert extra_options(project, "planar") == {"mode_filter": flt, "minimum": None, "scale": None}


# ------------------------------------------------------------ the persistence and the scaling (RF-14)


def test_the_scaling_and_the_persistence_keep_each_other_off():
    """RF-14 (spec 013, RF-6): with a limit ticked the persistence is blocked, saying why; with the persistence or the
    bench design acting (probabilistic) the scaling is."""

    project = default_project("metric_kpa")
    assert not scaling_on(project) and blocked(project) is None and scale_blocked(project) is None
    scaled = _scaled(project, "planar", volume=5.0)
    assert scaling_on(scaled) and blocked(scaled).code == "bench.blocked_scale"
    probabilistic = project.with_section("settings", replace(project.section("settings"), probabilistic=True))
    for bench in (Bench(Persistence(active=True)), Bench(Persistence(), Design(active=True))):
        acting = probabilistic.with_section("bench", bench)
        assert scale_blocked(acting).code == "scale.blocked_persistence"
        # deterministic, the persistence does not act and does not block
        assert scale_blocked(project.with_section("bench", bench)) is None


# ------------------------------------------------------------ format 14 (RF-16)


def test_the_files_of_earlier_versions_open_without_filter_nor_scaling():
    assert fileformat.CURRENT_VERSION == 28
    with analyses():  # the samples were written with no analysis registered
        for version in range(1, 14):
            loaded = fileformat.from_bytes((DATA / f"format_v{version}.ogrsb").read_bytes(), UNIT_KEYS)
            assert loaded.converted_from == version, version
            assert loaded.project.section("mode_filter") == ModeFilter(), version
            assert loaded.project.section("scale") == Scale(), version
        current = (DATA / "format_v28.ogrsb").read_bytes()
        assert fileformat.from_bytes(current, UNIT_KEYS).converted_from is None
        thirteen = fileformat.from_bytes((DATA / "format_v13.ogrsb").read_bytes(), UNIT_KEYS)
        assert fileformat.to_bytes(thirteen.project, thirteen.results, "0.0.0", "0.0.0") == current


def test_the_sections_are_registered_last():
    from ogr_suprablock.core.project.sections import SECTIONS

    # spec 016 registers the summary and the report after them
    assert list(SECTIONS)[-4:-2] == ["mode_filter", "scale"] and MODE_FILTER.since == SCALE.since == 14
