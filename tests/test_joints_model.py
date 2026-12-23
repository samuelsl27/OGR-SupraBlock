# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 003, RF-1 to RF-3, RF-5, RF-5b, RF-8, RF-9, RF-21: the joint sets and the joint properties,
their defaults and checks, and the ``joints`` section of the project file."""

from __future__ import annotations

from dataclasses import replace

from ogr_suprablock.core.joints.model import (
    PALETTE,
    Family,
    JointProperty,
    Joints,
    Orientation,
    check_joints,
    default_joints,
    new_family,
)
from ogr_suprablock.core.messages import FieldError


def _error(fn, *args) -> FieldError:
    try:
        fn(*args)
    except FieldError as error:
        return error
    raise AssertionError("no error")


def _family(joints: Joints, index: int = 0, **values) -> Joints:
    families = list(joints.families)
    families[index] = replace(families[index], **values)
    return replace(joints, families=tuple(families))


def _property(joints: Joints, index: int = 0, **values) -> Joints:
    properties = list(joints.properties)
    properties[index] = replace(properties[index], **values)
    return replace(joints, properties=tuple(properties))


# ------------------------------------------------------------ T1: data, defaults and checks


def test_the_defaults_are_those_of_the_default_project_of_spec_001():
    joints = default_joints()
    [prop] = joints.properties
    assert (prop.key, prop.name, prop.model, prop.waviness) == ("p1", "Joint property 1", "mohr_coulomb", 0.0)
    assert prop.parameters == {"mohr_coulomb": (0.0, 35.0, 0.0), "barton_bandis": (10.0, 30000.0, 30.0),
                               "power_curve": (0.7, 1.0, 3.0, 0.0)}
    assert prop.values() == (0.0, 35.0, 0.0)
    [family] = joints.families
    assert (family.key, family.name, family.included) == ("f1", "Joint set 1", True)
    assert (family.planar_lateral_limits, family.toppling_spacing, family.toppling_lateral_limits) == (20.0, 2.4, 30.0)
    assert family.base_property == "p1"
    assert [(o.dip, o.dip_direction, o.property) for o in family.orientations] == [
        (45.0, 125.0, "p1"), (70.0, 225.0, "p1"), (30.0, 185.0, "p1"), (60.0, 5.0, "p1")]
    assert family.colour in PALETTE and prop.colour in PALETTE
    # the palette is the core's (OGR-CoreBlock v0.1.11, ogr_coreblock.colours), not a copy of it
    from ogr_coreblock.colours import BLOCK_PALETTE

    assert PALETTE is BLOCK_PALETTE
    check_joints(joints)


def test_the_default_names_follow_the_language_asked():
    joints = default_joints(joint_set="Familia 1", joint_property="Propiedad de junta 1")
    assert joints.families[0].name == "Familia 1" and joints.properties[0].name == "Propiedad de junta 1"


def test_a_new_family_takes_a_free_name_and_colour_one_orientation_and_the_defaults():
    joints = default_joints()
    family = new_family(joints, "Joint set {n}")
    assert family.key == "f2" and family.name == "Joint set 2" and family.colour != joints.families[0].colour
    assert [(o.dip, o.dip_direction, o.property) for o in family.orientations] == [(40.0, 180.0, "p1")]
    assert (family.included, family.planar_lateral_limits, family.toppling_spacing,
            family.toppling_lateral_limits, family.base_property) == (True, 20.0, 2.4, 30.0, "p1")
    # a name taken is skipped, as a colour in use
    taken = _family(joints, name="Joint set 2")
    assert new_family(taken, "Joint set {n}").name == "Joint set 3"


def test_each_value_out_of_range_is_refused_by_its_path_and_reason():
    base = default_joints()
    orientation = base.families[0].orientations[0]
    cases = [
        (_family(base, planar_lateral_limits=90.5), "model.joints.families[0].planar.lateral_limits",
         "from 0 to 90"),
        (_family(base, toppling_lateral_limits=-1.0), "model.joints.families[0].toppling.lateral_limits",
         "from 0 to 90"),
        (_family(base, toppling_spacing=0.0), "model.joints.families[0].toppling.spacing", "greater than 0"),
        (_family(base, orientations=(replace(orientation, dip=91.0),) + base.families[0].orientations[1:]),
         "model.joints.families[0].orientations[0].dip", "from 0 to 90"),
        (_family(base, orientations=(replace(orientation, dip_direction=361.0),) + base.families[0].orientations[1:]),
         "model.joints.families[0].orientations[0].dip_direction", "from 0 to 360"),
        (_property(base, parameters={**base.properties[0].parameters, "mohr_coulomb": (-1.0, 35.0, 0.0)}),
         "model.joints.properties[0].parameters.mohr_coulomb[0]", "0 or greater"),
        (_property(base, parameters={**base.properties[0].parameters, "mohr_coulomb": (0.0, 90.0, 0.0)}),
         "model.joints.properties[0].parameters.mohr_coulomb[1]", "from 0 and less than 90"),
        (_property(base, parameters={**base.properties[0].parameters, "barton_bandis": (10.0, 0.0, 30.0)}),
         "model.joints.properties[0].parameters.barton_bandis[1]", "greater than 0"),
        (_property(base, waviness=90.0), "model.joints.properties[0].waviness", "from 0 and less than 90"),
        (_property(base, colour="red"), "model.joints.properties[0].colour", "#rrggbb"),
        (_family(base, colour="#12345"), "model.joints.families[0].colour", "#rrggbb"),
    ]
    for joints, path, words in cases:
        error = _error(check_joints, joints)
        assert error.path == path, (path, error.path)
        assert words in error.said.english, (words, error.said.english)


def test_a_reference_to_a_property_that_is_not_there_is_refused():
    base = default_joints()
    orientation = base.families[0].orientations[1]
    bad = _family(base, orientations=base.families[0].orientations[:1] + (replace(orientation, property="p9"),)
                  + base.families[0].orientations[2:])
    error = _error(check_joints, bad)
    assert error.path == "model.joints.families[0].orientations[1].property" and "p9" in error.said.english
    error = _error(check_joints, _family(base, base_property="p9"))
    assert error.path == "model.joints.families[0].toppling.base_property"


def test_keys_are_unique_and_there_is_at_least_one_property_and_one_family():
    base = default_joints()
    two = replace(base, families=base.families + (replace(base.families[0], name="Other"),))
    error = _error(check_joints, two)
    assert error.path == "model.joints.families[1].key" and "f1" in error.said.english
    assert _error(check_joints, replace(base, properties=())).path == "model.joints.properties"
    assert _error(check_joints, replace(base, families=())).path == "model.joints.families"
    assert _error(check_joints, _property(base, key="")).path == "model.joints.properties[0].key"


def test_at_least_one_family_is_in_the_analysis_rf_5():
    error = _error(check_joints, _family(default_joints(), included=False))
    assert error.path == "model.joints.families" and "at least one joint set" in error.said.english


def test_an_included_family_has_orientations_and_an_excluded_one_may_have_none_rf_5b():
    base = default_joints()
    error = _error(check_joints, _family(base, orientations=()))
    assert error.path == "model.joints.families[0].orientations" and "Joint set 1" in error.said.english
    other = new_family(base, "Joint set {n}")
    two = replace(base, families=base.families + (replace(other, included=False, orientations=()),))
    check_joints(two)  # an excluded set may be empty


def test_the_users_of_a_property_are_named():
    base = default_joints()
    second = JointProperty("p2", "Joint property 2", PALETTE[1])
    joints = replace(base, properties=base.properties + (second,))
    joints = _family(joints, orientations=(replace(base.families[0].orientations[0], property="p2"),)
                     + base.families[0].orientations[1:])
    assert joints.users("p2") == ((1,), ())
    assert joints.users("p1") == ((2, 3, 4, "B1"), ("f1",))  # B1: the basal joint set of spec 004
    assert joints.used_properties() == {"p1", "p2"}
    excluded = replace(joints, families=joints.families + (replace(
        new_family(joints, "Joint set {n}"), included=False, base_property="p2",
        orientations=(Orientation(10.0, 10.0, "p2"),)),))
    # the users count every set (a property is not deleted from under an excluded one); the used ones
    # for the results only the included sets
    assert excluded.users("p2") == ((1, 5), ("f2",))
    assert excluded.used_properties() == {"p1", "p2"}
    assert isinstance(excluded.families[1], Family)


# ------------------------------------------------------------ T2: the section, its fingerprint and format 3


def _project():
    from ogr_suprablock.core.project.model import default_project

    return default_project("metric_kpa")


def test_the_section_is_registered_after_the_slope_and_goes_and_comes_back():
    from ogr_suprablock.core.joints.section import JOINTS
    from ogr_suprablock.core.project.sections import SECTIONS

    assert list(SECTIONS)[:3] == ["settings", "slope", "joints"] and JOINTS.since == 3
    joints = default_joints()
    written = JOINTS.write(joints)
    assert written["families"][0]["planar"] == {"lateral_limits": 20.0}
    assert written["families"][0]["toppling"] == {"spacing": 2.4, "lateral_limits": 30.0, "base_property": "p1",
                                                  "spacing_distribution": None}  # review R01-31
    assert written["properties"][0]["parameters"]["power_curve"] == [0.7, 1.0, 3.0, 0.0]
    assert JOINTS.read(written, "model.joints") == joints
    assert _project().section("joints") == joints


def test_a_field_unknown_or_missing_is_named_by_its_path():
    from ogr_suprablock.core.joints.section import JOINTS

    written = JOINTS.write(default_joints())
    written["families"][0]["toppling"]["angle"] = 3.0
    assert _error(JOINTS.read, written, "model.joints").path == "model.joints.families[0].toppling.angle"
    written = JOINTS.write(default_joints())
    del written["properties"][0]["waviness"]
    assert _error(JOINTS.read, written, "model.joints").path == "model.joints.properties[0].waviness"
    written = JOINTS.write(default_joints())
    written["families"][0]["orientations"][2]["dip"] = "30"
    assert _error(JOINTS.read, written, "model.joints").path == "model.joints.families[0].orientations[2].dip"
    written = JOINTS.write(default_joints())
    written["families"] = {}
    assert _error(JOINTS.read, written, "model.joints").path == "model.joints.families"


def test_the_model_fingerprint_leaves_out_names_colours_excluded_sets_and_unused_properties():
    from ogr_suprablock.core.project.fingerprint import document_fingerprint, model_fingerprint

    project = _project()
    base = project.section("joints")

    def both(joints):
        changed = project.with_section("joints", joints)
        return (model_fingerprint(changed) != model_fingerprint(project),
                document_fingerprint(changed) != document_fingerprint(project))

    assert both(_family(base, name="Bedding", colour="#000000")) == (False, True)
    assert both(_property(base, name="Rough", colour="#000000")) == (False, True)
    unused = JointProperty("p2", "Joint property 2", PALETTE[1])
    with_unused = replace(base, properties=base.properties + (unused,))
    assert both(with_unused) == (False, True)
    reordered = replace(with_unused, properties=tuple(reversed(with_unused.properties)))
    assert model_fingerprint(project.with_section("joints", reordered)) == model_fingerprint(
        project.with_section("joints", with_unused))
    assert both(_property(base, waviness=5.0)) == (True, True)
    assert both(_family(base, planar_lateral_limits=25.0)) == (True, True)
    # an excluded set counts only by how many orientations it has (the numbers of the others)
    other = replace(new_family(base, "Joint set {n}"), included=False)
    two = project.with_section("joints", replace(base, families=base.families + (other,)))
    moved = project.with_section("joints", replace(base, families=base.families + (replace(
        other, orientations=(Orientation(80.0, 80.0, "p1"),), planar_lateral_limits=5.0),)))
    assert model_fingerprint(two) == model_fingerprint(moved)
    longer = project.with_section("joints", replace(base, families=base.families + (replace(
        other, orientations=other.orientations * 2),)))
    assert model_fingerprint(longer) != model_fingerprint(two)
    assert model_fingerprint(project.with_section("joints", replace(base, families=base.families + (replace(
        other, included=True),)))) != model_fingerprint(two)


def test_a_file_of_format_1_or_2_opens_with_the_default_joints_and_the_sample_of_format_3_keeps_its_own():
    from pathlib import Path

    from _fakes import UNIT_KEYS, analyses

    from ogr_suprablock.core.project import fileformat

    data_folder = Path(__file__).resolve().parent / "data"
    # 004 added the basal joint set, 005 the planar, 006 the toppling settings, 007 the water, 008 the loads, 009 the
    # support, 010 the views, 011 the sensitivity analyses
    assert fileformat.CURRENT_VERSION == 25
    with analyses():
        for version in (1, 2):
            loaded = fileformat.from_bytes((data_folder / f"format_v{version}.ogrsb").read_bytes(), UNIT_KEYS)
            assert loaded.converted_from == version and loaded.project.section("joints") == default_joints()
        data = (data_folder / "format_v3.ogrsb").read_bytes()
        loaded = fileformat.from_bytes(data, UNIT_KEYS)
        assert loaded.converted_from == 3
        joints = loaded.project.section("joints")
        assert [f.name for f in joints.families] == ["Bedding", "Cross joints"]
        assert joints.families[1].included is False and joints.properties[1].model == "barton_bandis"
        current = (data_folder / "format_v25.ogrsb").read_bytes()
        assert fileformat.to_bytes(loaded.project, loaded.results, "0.0.0", "0.0.0") == current
