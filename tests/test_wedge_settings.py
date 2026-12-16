# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 004, RF-1, RF-16 to RF-19: the settings of the wedge analysis (design factor of safety, design
standard, shape of the block), the basal joint set and version 4 of the file.

The design standard against EN 1997-1:2004 (Frank et al. 2004, annex A), in closed form (rule 1): with
c = 0 and Mohr-Coulomb joints the factor of safety is proportional to tan φ, so DA1-C2 (γφ′ = 1.25 on
tan φ) divides it by 1.25 and DA2 (γRe = 1.1 on the strength; the weight ×1.35 drives and resists alike)
by 1.1.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from _fakes import UNIT_KEYS, analyses
from ogr_coreblock.design import NONE, STANDARDS

from ogr_suprablock.core.joints.model import Orientation, default_joints
from ogr_suprablock.core.joints.section import JOINTS
from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.compute import ANALYSES, compute
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.project.sections import SETTINGS

DATA = Path(__file__).resolve().parent / "data"


def _error(function, *args) -> FieldError:
    try:
        function(*args)
    except FieldError as error:
        return error
    raise AssertionError("accepted")


def _settings(**changes):
    return replace(SETTINGS.default(), **changes)


def test_the_wedge_analysis_is_registered_and_its_settings_default():
    assert "wedge" in ANALYSES and ANALYSES["wedge"].name == "Wedge"
    settings = SETTINGS.default()
    assert dict(settings.analyses) == {"wedge": True, "planar": True, "toppling": True}  # 005, 006
    assert settings.design_fs == 1.0
    assert settings.design_standard == NONE and settings.user_standards == ()
    assert settings.block_shape == "wedge" and settings.socket_wedges is False


def test_the_settings_read_back_what_they_write():
    mine = STANDARDS["eurocode_7_da2"].derive("Mine", earth_resistance=1.2)
    value = _settings(design_fs=1.3, design_standard=mine, user_standards=(mine,), block_shape="basal_joint",
                      socket_wedges=True)
    assert SETTINGS.read(SETTINGS.write(value), "model.settings") == value
    written = SETTINGS.write(_settings(design_standard=STANDARDS["eurocode_7_da1_c2"]))
    assert written["design"]["standard"] == {"name": "eurocode_7_da1_c2", "predefined": True,
                                             "factors": list(STANDARDS["eurocode_7_da1_c2"].factors)}
    assert written["wedge"] == {"block_shape": "wedge", "socket_wedges": False}


def test_a_design_factor_of_safety_that_is_not_positive_is_refused_by_its_path():
    for value in (0.0, -1.0):
        written = SETTINGS.write(SETTINGS.default())
        written["design"]["factor_of_safety"] = value
        error = _error(SETTINGS.read, written, "model.settings")
        assert error.path == "model.settings.design.factor_of_safety" and error.said.code == "field.positive"


def test_a_standard_that_is_not_valid_is_refused_by_its_path():
    written = SETTINGS.write(_settings(design_standard=STANDARDS["eurocode_7_da2"]))
    written["design"]["standard"]["factors"][0] = 1.5
    error = _error(SETTINGS.read, written, "model.settings")
    assert error.said.code == "settings.standard_changed" and error.path == "model.settings.design.standard.factors"
    mine = STANDARDS["eurocode_7_da2"].derive("Mine")
    written = SETTINGS.write(_settings(design_standard=mine))
    written["design"]["standard"]["factors"][4] = -1.0
    error = _error(SETTINGS.read, written, "model.settings")
    assert error.said.code == "settings.factor_invalid" and error.path == "model.settings.design.standard.factors[4]"
    written["design"]["standard"]["factors"] = [1.0] * 14
    assert _error(SETTINGS.read, written, "model.settings").said.code == "field.count"
    written = SETTINGS.write(_settings(user_standards=(mine, mine)))
    assert _error(SETTINGS.read, written, "model.settings").said.code == "settings.standard_repeated"
    written = SETTINGS.write(SETTINGS.default())
    written["wedge"]["block_shape"] = "prism"
    assert _error(SETTINGS.read, written, "model.settings").path == "model.settings.wedge.block_shape"


def test_the_fingerprint_moves_with_what_moves_a_result_only():
    project = default_project("metric_kpa")
    base = model_fingerprint(project)
    settings = project.section("settings")
    mine = STANDARDS["eurocode_7_da2"].derive("Mine")
    renamed = replace(mine, name="Other name")
    with_mine = model_fingerprint(project.with_section("settings", replace(settings, design_standard=mine)))
    assert with_mine != base
    assert model_fingerprint(project.with_section("settings", replace(settings, design_standard=renamed))) == with_mine
    assert model_fingerprint(project.with_section("settings", replace(settings, user_standards=(mine,)))) == base
    for change in ({"design_fs": 1.5}, {"block_shape": "basal_joint"}, {"socket_wedges": True}):
        assert model_fingerprint(project.with_section("settings", replace(settings, **change))) != base, change


def test_the_files_of_earlier_versions_open_with_the_defaults_of_spec_4():
    """RF-19: versions 1 to 3 open converted: the wedge active, no standard, FS of design 1, the
    tetrahedral wedge and the default basal joint set; version 4 opens with what it says (and the planar
    analysis of spec 005, which converts it to version 5)."""

    for version in (1, 2, 3):
        loaded = fileformat.from_bytes((DATA / f"format_v{version}.ogrsb").read_bytes(), UNIT_KEYS)
        settings = loaded.project.section("settings")
        assert loaded.converted_from == version and dict(settings.analyses) == {"wedge": True, "planar": True,
                                                                                "toppling": True}
        assert settings.design_fs == 1.0 and settings.design_standard == NONE and settings.block_shape == "wedge"
        basal = loaded.project.section("joints").basal_set()
        assert [(o.dip, o.dip_direction) for o in basal.orientations] == [(40.0, 180.0)]
    with analyses():
        loaded = fileformat.from_bytes((DATA / "format_v4.ogrsb").read_bytes(), UNIT_KEYS)
        assert loaded.converted_from == 4 and loaded.project.section("joints").basal is not None


def test_a_standard_divides_the_factor_of_safety_as_en_1997_1_says():
    """Rule 7 and the closed form: DA1-C2 gives FS / 1.25, DA2 FS / 1.1 (c = 0); «none», the FS."""

    project = default_project("metric_kpa")
    settings = project.section("settings")

    def fs(standard):
        changed = project.with_section("settings", replace(settings, design_standard=standard))
        data = compute(changed)["wedge"].data
        return data["min_fs"], data["over_design"]

    plain, over = fs(NONE)
    assert abs(plain - 0.989) < 0.0005 and not over
    for key, divisor in (("eurocode_7_da1_c2", 1.25), ("eurocode_7_da2", 1.1)):
        value, over = fs(STANDARDS[key])
        assert abs(value - plain / divisor) <= 1e-9 * plain and over, key


def test_the_design_factor_of_safety_of_the_settings_moves_the_required_pressure():
    project = default_project("metric_kpa")
    settings = project.section("settings")
    one = compute(project)["wedge"].data["wedges"][0]["required_pressure"]
    more = compute(project.with_section("settings", replace(settings, design_fs=1.5)))["wedge"].data
    assert more["design_fs"] == 1.5 and more["wedges"][0]["required_pressure"] > one


# ------------------------------------------------------------ the basal joint set (RF-18)


def test_the_basal_joint_set_defaults_and_is_checked_by_its_path():
    joints = default_joints()
    basal = joints.basal_set()
    assert basal.key == "basal" and [(o.dip, o.dip_direction, o.property) for o in basal.orientations] == [
        (40.0, 180.0, "p1")]
    written = JOINTS.write(joints)
    assert written["basal"] == {"colour": "#999999", "orientations": [  # with the statistics of spec 012 (format 12)
        {"dip": 40.0, "dip_direction": 180.0, "property": "p1", "statistics": None}],
        "statistics": {"method": "dip_dip_direction", "fisher_option": "std"}}
    assert JOINTS.read(written, "model.joints") == joints
    written["basal"]["orientations"][0]["dip"] = 95.0
    assert _error(JOINTS.read, written, "model.joints").path == "model.joints.basal.orientations[0].dip"
    written["basal"]["orientations"][0] = {"dip": 40.0, "dip_direction": 180.0, "property": "p9", "statistics": None}
    error = _error(JOINTS.read, written, "model.joints")
    assert error.path == "model.joints.basal.orientations[0].property" and error.said.code == "joints.unknown_property"
    written["basal"]["orientations"] = []
    assert _error(JOINTS.read, written, "model.joints").said.code == "joints.empty_basal"


def test_the_basal_joint_set_is_in_the_fingerprint_and_uses_its_properties():
    project = default_project("metric_kpa")
    joints = project.section("joints")
    moved = replace(joints, basal=replace(joints.basal_set(), orientations=(Orientation(35.0, 180.0, "p1"),)))
    assert model_fingerprint(project.with_section("joints", moved)) != model_fingerprint(project)
    assert "p1" in joints.used_properties() and joints.users("p1")[0][-1] == "B1"


def test_a_property_used_only_by_the_basal_joint_set_is_not_deleted_without_another():
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import ApiError, Workspace

    workspace = Workspace(auto_compute=False)
    pid = call(workspace, "project_new")["project_id"]
    got = call(workspace, "joints_get", project_id=pid)["joints"]
    second = {**got["properties"][0], "key": "new-1", "name": "Second"}
    call(workspace, "joint_properties_set", project_id=pid, properties=got["properties"] + [second])
    joints = workspace.get(pid).project.section("joints")
    basal = JOINTS.write_basal(joints.basal_set())
    basal["orientations"][0]["property"] = "p2"
    families = JOINTS.write(joints)["families"]
    call(workspace, "joint_orientations_set", project_id=pid, families=families, basal=basal)
    assert workspace.get(pid).project.section("joints").basal_set().orientations[0].property == "p2"
    only_first = [call(workspace, "joints_get", project_id=pid)["joints"]["properties"][0]]
    try:
        call(workspace, "joint_properties_set", project_id=pid, properties=only_first)
    except ApiError as error:
        assert error.said.code == "joints.property_in_use" and "B1" in error.said.english
    else:
        raise AssertionError("a property in use was deleted")
    call(workspace, "joint_properties_set", project_id=pid, properties=only_first, replacements={"p2": "p1"})
    assert workspace.get(pid).project.section("joints").basal_set().orientations[0].property == "p1"


# ------------------------------------------------------------ the API (RF-1, RF-15 to RF-17)


def _workspace():
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace

    workspace = Workspace()
    return workspace, call(workspace, "project_new")["project_id"]


def test_the_api_reads_and_changes_the_settings_of_the_wedge_in_one_step():
    from ogr_suprablock.api.ops import call

    workspace, pid = _workspace()
    got = call(workspace, "settings_get", project_id=pid)
    assert got["design_fs"] == 1.0 and got["design_standard"]["name"] == "none" and got["wedge_shape"] == "wedge"
    assert got["socket_wedges"] is False and got["user_standards"] == []
    da2 = {"name": "eurocode_7_da2", "predefined": True, "factors": list(STANDARDS["eurocode_7_da2"].factors)}
    summary = call(workspace, "settings_set", project_id=pid, design_fs=1.5, design_standard=da2,
                   wedge_shape="basal_joint", socket_wedges=True)
    assert workspace.get(pid).history.steps() == ["Project settings"]
    settings = workspace.get(pid).project.section("settings")
    assert settings.design_fs == 1.5 and settings.design_standard == STANDARDS["eurocode_7_da2"]
    assert settings.block_shape == "basal_joint" and settings.socket_wedges
    data = summary["results"]["wedge"]["data"]  # computed again at once (auto compute)
    assert data["over_design"] and data["block_shape"] == "basal_joint" and data["design_fs"] == 1.5
    call(workspace, "undo", project_id=pid)
    assert workspace.get(pid).project.section("settings").design_fs == 1.0


def test_the_api_refuses_what_is_not_valid_and_leaves_the_model():
    from ogr_suprablock.api.ops import call

    workspace, pid = _workspace()
    changed = list(STANDARDS["eurocode_7_da2"].factors)
    changed[0] = 2.0
    for arguments, path in (({"design_fs": 0.0}, "settings.design.factor_of_safety"),
                            ({"wedge_shape": "cube"}, "settings.wedge.block_shape"),
                            ({"design_standard": {"name": "Mine", "predefined": False, "factors": [-1.0] + [1.0] * 14}},
                             "settings.design.standard.factors[0]"),
                            ({"design_standard": {"name": "eurocode_7_da2", "predefined": True, "factors": changed}},
                             "settings.design.standard.factors")):
        try:
            call(workspace, "settings_set", project_id=pid, **arguments)
        except FieldError as error:
            assert error.path == path, (error.path, path)
        else:
            raise AssertionError(f"{arguments} accepted")
    assert workspace.get(pid).history.steps() == []
    mine = {"name": "Mine", "predefined": False, "factors": [1.0] * 15}
    call(workspace, "settings_set", project_id=pid, design_standard=mine, user_standards=[
        {"name": "Mine", "factors": [1.0] * 15}])
    settings = workspace.get(pid).project.section("settings")
    assert settings.design_standard.name == "Mine" and settings.design_standard.over_design
    assert [s.name for s in settings.user_standards] == ["Mine"]


def test_the_result_of_the_api_is_that_of_the_core():
    """RF-15: what the API gives is the analysis of the core on the same data."""

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.core.wedge.analysis import options_of, wedge_results

    workspace, pid = _workspace()
    project = workspace.get(pid).project
    data = call(workspace, "project_summary", project_id=pid)["results"]["wedge"]["data"]
    assert data == wedge_results(project.section("slope"), project.section("joints"),
                                 replace(options_of(project.section("settings")), loads=project.section("loads")))  # R01-25
