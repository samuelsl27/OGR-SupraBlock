# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 018, RF-1 to RF-4, RF-15, RF-16: the toppling model, the strength of the intact rock and the ratios of the
point of application of shearing and flexural blocks, as data of the project, of its file and of the API; and what
the sensitivity, probabilistic analyses and the report take of them."""

from __future__ import annotations

from dataclasses import replace

from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.project.sections import SETTINGS


def _error(function, *args, **kwargs) -> FieldError:
    try:
        function(*args, **kwargs)
    except FieldError as error:
        return error
    raise AssertionError("accepted")


def _workspace():
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace

    workspace = Workspace()
    return workspace, call(workspace, "project_new")["project_id"]


def flexure(project):
    """``project`` with the block flexure toppling."""

    return project.with_section("settings", replace(project.section("settings"), toppling_model="block_flexure"))


# ------------------------------------------------------------ the model (RF-1)


def test_the_model_is_a_toppling_setting_that_reads_back_and_refuses_another_by_its_path():
    settings = SETTINGS.default()
    assert settings.toppling_model == "block"
    written = SETTINGS.write(replace(settings, toppling_model="block_flexure"))
    assert written["toppling"] == {"block_generation": "equal_area", "toppling_model": "block_flexure",
                                   "bolt_force_couple": False, "bolt_tension_only": False}
    assert SETTINGS.read(written, "model.settings").toppling_model == "block_flexure"
    written["toppling"]["toppling_model"] = "flexural"
    error = _error(SETTINGS.read, written, "model.settings")
    assert error.path == "model.settings.toppling.toppling_model" and error.said.code == "field.choice"


def test_the_block_toppling_keeps_the_fingerprint_of_format_15_and_the_flexure_changes_it():
    """Plan, «Formato 16»: the block toppling leaves the model out of the fingerprint, so that a file of format 15 keeps
    its results current; the block flexure puts it in."""

    project = default_project("metric_kpa")
    assert "toppling_model" not in SETTINGS.fingerprint_data(project.section("settings"))["toppling"]
    assert model_fingerprint(flexure(project)) != model_fingerprint(project)


def test_the_model_is_a_toppling_setting_of_the_api():
    from ogr_suprablock.api.ops import call

    workspace, pid = _workspace()
    assert call(workspace, "settings_get", project_id=pid)["toppling_model"] == "block"
    call(workspace, "settings_set", project_id=pid, toppling_model="block_flexure", compute=False)
    document = workspace.get(pid)
    assert document.history.steps() == ["Project settings"]
    assert document.project.section("settings").toppling_model == "block_flexure"
    assert "toppling" in document.out_of_date()
    error = _error(call, workspace, "settings_set", project_id=pid, toppling_model="other")
    assert error.path == "settings.toppling.toppling_model" and error.said.code == "field.choice"
    assert workspace.get(pid).history.steps() == ["Project settings"]
    call(workspace, "undo", project_id=pid)
    assert workspace.get(pid).project.section("settings").toppling_model == "block"


# ------------------------------------------------------------ the intact rock and the ratios (RF-3, RF-4)


def test_the_intact_rock_is_part_of_the_material_with_the_defaults_and_ranges_of_the_reference():
    from ogr_suprablock.core.slope.model import DISTRIBUTED, Material
    from ogr_suprablock.core.slope.section import SLOPE

    material = Material()
    assert (material.rock_friction_angle, material.rock_cohesion, material.rock_tensile_strength) == (38.0, 0.0, 0.0)
    assert {"material.rock_friction_angle", "material.rock_cohesion", "material.rock_tensile_strength"} <= \
        set(DISTRIBUTED)
    slope = SLOPE.default()
    for name, bad, code in (("rock_friction_angle", 90.0, "field.from_below"),
                            ("rock_cohesion", -1.0, "field.not_negative"),
                            ("rock_tensile_strength", -0.5, "field.not_negative")):
        error = _error(SLOPE.merged, slope, {"material": {name: bad}})
        assert error.path == f"slope.material.{name}" and error.said.code == code, name


def test_the_ratios_of_shearing_and_flexural_blocks_go_with_that_of_the_sliding_block():
    from ogr_suprablock.core.loads.model import DISTRIBUTED, Application
    from ogr_suprablock.core.loads.section import LOADS

    assert Application() == Application(0.75, 0.75, 0.9)
    assert {"application.shearing", "application.flexural"} <= set(DISTRIBUTED)
    for name in ("shearing", "flexural"):
        for bad in (0.49, 1.01):
            error = _error(LOADS.merged, LOADS.default(), {"application": {name: bad}})
            assert error.path == f"loads.application.{name}" and error.said.code == "field.between", (name, bad)


def test_the_api_changes_the_rock_and_the_ratios_in_one_step_each():
    from ogr_suprablock.api.ops import call

    workspace, pid = _workspace()
    call(workspace, "slope_properties_set", project_id=pid, compute=False,
         material={"rock_friction_angle": 45.0, "rock_cohesion": 800.0, "rock_tensile_strength": 50.0})
    call(workspace, "force_application_set", project_id=pid, compute=False, shearing=0.6, flexural=1.0)
    project = workspace.get(pid).project
    material, application = project.section("slope").material, project.section("loads").application
    assert (material.rock_friction_angle, material.rock_cohesion, material.rock_tensile_strength) == (45.0, 800.0, 50.0)
    assert material.unit_weight == 26.0
    assert (application.sliding, application.shearing, application.flexural) == (0.75, 0.6, 1.0)
    assert workspace.get(pid).history.steps() == ["Slope properties", "Point of force application"]
    got = call(workspace, "slope_get", project_id=pid)["slope"]["material"]
    assert got["rock_friction_angle"] == 45.0 and got["rock_cohesion"] == 800.0
    assert call(workspace, "loads_get", project_id=pid)["loads"]["application"]["flexural"] == 1.0
    error = _error(call, workspace, "force_application_set", project_id=pid, flexural=2.0)
    assert error.path == "loads.application.flexural"


def test_the_rock_and_the_ratios_move_the_fingerprint_only_with_the_flexure():
    """Plan, «Formato 16»: with the block toppling the data only the flexure uses do not make the results old."""

    from ogr_suprablock.core.slope.section import with_group

    project = default_project("metric_kpa")
    rock = project.with_section("slope", with_group(project.section("slope"), "material", rock_cohesion=500.0))
    ratio = project.with_section("loads", replace(project.section("loads"),
                                                  application=replace(project.section("loads").application,
                                                                      flexural=0.8)))
    assert model_fingerprint(rock) == model_fingerprint(project) == model_fingerprint(ratio)
    assert len({model_fingerprint(flexure(p)) for p in (project, rock, ratio)}) == 3


# ------------------------------------------------------------ format 16 (RF-2)


def test_a_version_15_file_opens_as_block_toppling_and_says_so():
    from pathlib import Path

    from _fakes import UNIT_KEYS, analyses

    from ogr_suprablock.core.project import fileformat
    from ogr_suprablock.core.views.model import COLOURS

    data = Path(__file__).resolve().parent / "data"
    assert fileformat.CURRENT_VERSION == 26
    with analyses():
        for version in range(1, 16):
            loaded = fileformat.from_bytes((data / f"format_v{version}.ogrsb").read_bytes(), UNIT_KEYS)
            project = loaded.project
            assert loaded.converted_from == version, version
            assert project.section("settings").toppling_model == "block", version
            material = project.section("slope").material
            assert (material.rock_friction_angle, material.rock_cohesion, material.rock_tensile_strength) == \
                (38.0, 0.0, 0.0), version
            application = project.section("loads").application
            assert (application.shearing, application.flexural) == (0.75, 0.9), version
            colours = project.section("views").display["colours"]
            assert colours["toppling_flexural"] == COLOURS["toppling_flexural"] == "#a9a9a9", version
            assert colours["toppling_shearing"] == "#606060", version
        fifteen = fileformat.from_bytes((data / "format_v15.ogrsb").read_bytes(), UNIT_KEYS)
        current = (data / "format_v26.ogrsb").read_bytes()
        assert fileformat.from_bytes(current, UNIT_KEYS).converted_from is None
        assert fileformat.to_bytes(fifteen.project, fifteen.results, "0.0.0", "0.0.0") == current
        # its unit weight and its ratio of the sliding block are kept
        assert fifteen.project.section("slope").material.unit_weight == 25.5


def test_a_result_of_a_file_of_version_15_stays_current():
    """The block toppling leaves the new data out of the fingerprint, so a result written by version 15 is current."""

    from _fakes import UNIT_KEYS

    from ogr_suprablock.core.project import fileformat
    from ogr_suprablock.core.project.compute import compute

    project = default_project("metric_kpa")
    results = compute(project, keys=("toppling",))
    import json

    document = json.loads(fileformat.to_bytes(project, results, "0.0.0", "0.0.0"))
    document["format_version"] = 15
    model = document["model"]
    del model["settings"]["toppling"]["toppling_model"]
    model["slope"]["material"] = {"unit_weight": model["slope"]["material"]["unit_weight"]}
    model["loads"]["application"] = {"sliding": model["loads"]["application"]["sliding"]}
    for key in ("toppling_flexural", "toppling_shearing"):
        del model["views"]["display"]["colours"][key]
    loaded = fileformat.from_document(document, UNIT_KEYS)
    assert loaded.converted_from == 15 and loaded.project == project
    assert loaded.results["toppling"].is_current(loaded.project)


def test_display_options_made_the_default_before_spec_018_keep_the_rest():
    """The defaults of the user merge at any depth: stored display options without the two new colours keep theirs."""

    from ogr_suprablock.core.views.model import default_display

    stored = default_display()
    del stored["colours"]["toppling_flexural"], stored["colours"]["toppling_shearing"]
    stored["colours"]["slope"] = "#123456"
    project = default_project("metric_kpa", {"views": {"display": stored}})
    colours = project.section("views").display["colours"]
    assert colours["slope"] == "#123456" and colours["toppling_shearing"] == "#606060"


# ------------------------------------------------------------ the other analyses and the report (RF-15, RF-16)


def test_the_rock_and_the_ratios_are_variables_with_the_flexure():
    """Spec 011 (RF-5) and spec 012 (RF-2): only with the block flexure, which is the only one they move (rule 7); the
    ratio of a sliding block too (R01-41, RF-5)."""

    from ogr_suprablock.core.probabilistic.distribution import Distribution
    from ogr_suprablock.core.probabilistic.variables import random_variables
    from ogr_suprablock.core.sensitivity.variables import Block, variables

    new = {"slope.material.rock_friction_angle", "slope.material.rock_cohesion", "slope.material.rock_tensile_strength",
           "loads.application.sliding", "loads.application.shearing", "loads.application.flexural"}
    project = default_project("metric_kpa")
    block = Block("toppling", joint=4)
    assert not new & {v.key for v in variables(project, block)}
    found = {v.key: v for v in variables(flexure(project), block)}
    assert new <= set(found)
    assert found["slope.material.rock_friction_angle"].name.english == "Friction angle of the intact rock"
    assert found["loads.application.flexural"].current == 0.9 and found["slope.material.rock_cohesion"].quantity == \
        "stress"
    assert not new & {v.key for v in variables(flexure(project), Block("planar", joint=1))}
    # the probabilistic analysis samples their distributions only with the flexure
    normal = Distribution("normal", 3.0, 9.0, 9.0)
    slope, loads = project.section("slope"), project.section("loads")
    project = project.with_section("settings", replace(project.section("settings"), probabilistic=True))
    project = project.with_section("slope", replace(slope, distributions={"material.rock_cohesion": normal}))
    ratio = Distribution("uniform", 0.0, 0.1, 0.05)
    project = project.with_section("loads", replace(loads, distributions={"application.flexural": ratio,
                                                                         "application.sliding": ratio}))
    keys = [v.key for v in random_variables(project)[0]]
    assert "slope.material.rock_cohesion" not in keys and "loads.application.flexural" not in keys
    assert "loads.application.sliding" not in keys
    keys = [v.key for v in random_variables(flexure(project))[0]]
    assert "slope.material.rock_cohesion" in keys and "loads.application.flexural" in keys
    assert "loads.application.sliding" in keys


def test_the_report_says_the_model_the_rock_and_the_ratios():
    import html
    import re

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Document, Workspace

    def text(workspace, pid):
        body = call(workspace, "report_html", project_id=pid)["html"].split("<body>", 1)[1]
        return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)))

    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(default_project("metric_kpa")))
    found = text(workspace, pid)
    assert "Toppling model Block toppling" in found and "intact rock" not in found
    call(workspace, "settings_set", project_id=pid, toppling_model="block_flexure", compute=False)
    found = text(workspace, pid)
    assert "Toppling model Block flexure toppling" in found
    assert "Point of force application (toppling): sliding, shearing and flexural blocks 0.75 · 0.75 · 0.90" in found
    assert "Friction angle of the intact rock 38.00°" in found and "Tensile strength of the intact rock 0.00 kPa" \
        in found


def test_the_report_says_the_moment_is_calibrated_and_how_the_cohesion_acts():
    """R01-01, RF-3 and RF-4: with the block flexure toppling the report says that the moment the columns resist is
    calibrated and that the cohesion of the joints acts without a push, unlike in the block toppling; in Spanish too."""

    import html
    import re

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Document, Workspace

    from ogr_suprablock.i18n import spanish

    words = spanish()

    def text(workspace, pid, language="en"):
        translate = (lambda key: words.get(key, key)) if language == "es" else None
        found = call(workspace, "report_html", project_id=pid, language=language, translate=translate)
        body = found["html"].split("<body>", 1)[1]
        return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)))

    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(default_project("metric_kpa")))
    assert "calibrated" not in text(workspace, pid)
    call(workspace, "settings_set", project_id=pid, toppling_model="block_flexure", compute=False)
    found = text(workspace, pid)
    assert ("Bending moment the columns resist M = 2/3·Δx²·(σt/F + N/Δx), calibrated against finite element results: "
            "four times that of beam theory") in found
    assert "Cohesion of the toppling joints Acts even where the block above does not push" in found
    assert "only where it is pushed" in found
    found = text(workspace, pid, "es")
    assert "Momento que resisten las columnas M = 2/3·Δx²·(σt/F + N/Δx), calibrado con resultados de elementos" in found
    assert "Cohesión de las juntas de vuelco Actúa aunque el bloque de arriba no empuje" in found
