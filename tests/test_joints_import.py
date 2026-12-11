# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 003, RF-18, RF-18b and «Validación numérica» (c), (d): importing joints from a file with
OGR-CoreBlock 011.

The options are proved with a CSV table written here. The two tutorials are the files of the stereonet
program that the tutorials of the reference program import, against the projects those tutorials
leave finished (their joint sets, transcribed): third-party material, never versioned (rule 9), looked
for under ``../Referencias/`` by their folder and name, and skipped with the reason when they are not
there (as OGR-CoreBlock does with its samples).
"""

from __future__ import annotations

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

from ogr_suprablock.core.joints.combinations import combinations
from ogr_suprablock.core.joints.importing import ImportNames, ImportOptions, imported, read_joint_file
from ogr_suprablock.core.joints.model import JointProperty, default_joints, with_family
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.slope.model import Slope

REFERENCES = Path(__file__).resolve().parent.parent.parent / "Referencias"

TABLE = """Dip;Dip direction;Set
45;125;A
45;125;A
70;225;A
30;185;B
60;5;
60;5;
"""


def _read(text: str = TABLE):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "joints.csv"
        path.write_text(text, encoding="utf-8")
        return read_joint_file(path)


def _planes(family):
    """The planes of a set, to 1e-9° (the core turns strikes and poles into planes with sines)."""

    return [(round(o.dip, 9), round(o.dip_direction, 9)) for o in family.orientations]


def sample(folder: str, stem: str) -> Path:
    """The archive ``stem`` in a folder whose name starts with ``folder``; the test is skipped if it is
    not there."""

    if REFERENCES.is_dir():
        for path in sorted(REFERENCES.rglob(f"{stem}.*")):
            if path.stem == stem and path.parent.name.startswith(folder) and path.read_bytes()[:4] == b"PK\x03\x04":
                return path
    raise unittest.SkipTest(f"the sample {stem!r} is not under {REFERENCES}")


# ------------------------------------------------------------ the options (RF-18, RF-18b)


def test_keeping_the_sets_makes_a_set_each_and_one_for_the_poles_without_one():
    report = imported(default_joints(), _read(), ImportOptions())
    joints = report.joints
    assert [f.name for f in joints.families] == ["A", "B", "Unassigned joints"]  # replaced
    assert [_planes(f) for f in joints.families] == [[(45.0, 125.0), (70.0, 225.0)], [(30.0, 185.0)],
                                                     [(60.0, 5.0)]]
    assert (report.families, report.orientations, report.repeated) == (3, 4, 2)  # RF-18b: per set
    assert all(f.included and f.base_property == "p1" for f in joints.families)
    assert len({f.colour for f in joints.families}) == 3 and len({f.key for f in joints.families}) == 3
    without = imported(default_joints(), _read(), ImportOptions(unassigned=False)).joints
    assert [f.name for f in without.families] == ["A", "B"]
    added = imported(default_joints(), _read(), ImportOptions(replace=False)).joints
    assert [f.name for f in added.families] == ["Joint set 1", "A", "B", "Unassigned joints"]


def test_everything_into_one_set_new_or_given_replacing_or_adding():
    data = _read()
    one = imported(default_joints(), data, ImportOptions(keep_sets=False, target="", replace=False)).joints
    assert [f.name for f in one.families] == ["Joint set 1", "Joint set 2"]
    assert _planes(one.families[1]) == [(45.0, 125.0), (70.0, 225.0), (30.0, 185.0), (60.0, 5.0)]
    given = imported(default_joints(), data, ImportOptions(keep_sets=False, target="f1", replace=True)).joints
    assert len(given.families) == 1 and _planes(given.families[0]) == _planes(one.families[1])
    # adding to a set does not repeat what it already has: the four default planes are there
    report = imported(default_joints(), data, ImportOptions(keep_sets=False, target="f1", replace=False))
    assert report.joints is None and report.orientations == 0 and report.repeated == 6
    assert report.reason.code == "import.nothing"


def test_the_mean_planes_of_the_sets_with_and_without_terzaghi():
    data = _read("Dip;Dip direction;Set\n40;100;A\n50;110;A\n60;5;B\n")
    report = imported(default_joints(), data, ImportOptions(planes="means"))
    [a, b] = report.joints.families
    stats = data.set_statistics()
    assert _planes(a) == [(round(stats.dip[0], 9), round(stats.dip_direction[0], 9))] and abs(a.orientations[0].dip - 45.0) < 0.5
    assert np.allclose(_planes(b), [(60.0, 5.0)], atol=1e-9)
    weighted = data.set_statistics(weighted=True)
    with_terzaghi = imported(default_joints(), data, ImportOptions(planes="means", terzaghi=True)).joints
    assert _planes(with_terzaghi.families[0]) == [(round(weighted.dip[0], 9),
                                                    round(weighted.dip_direction[0], 9))]
    nothing = imported(default_joints(), _read("Dip;Dip direction\n40;100\n"), ImportOptions(planes="means"))
    assert nothing.joints is None and nothing.reason.code == "import.no_sets"


def test_the_user_planes_and_the_property_of_what_is_imported():
    from ogr_coreblock.io import UserPlane

    data = replace(_read(), user_planes=(UserPlane(1, "Fault", 80.0, 200.0),))
    base = default_joints()
    second = JointProperty("p2", "Joint property 2", "#56b4e9")
    base = replace(base, properties=base.properties + (second,))
    joints = imported(base, data, ImportOptions(planes="user", keep_sets=False, target="", replace=False,
                                                property="p2")).joints
    assert _planes(joints.families[1]) == [(80.0, 200.0)]
    assert joints.families[1].orientations[0].property == "p2" and joints.families[1].base_property == "p2"
    names = ImportNames(joint_set="Familia {n}", unassigned="Sin familia", user_planes="Planos de usuario")
    kept = imported(base, data, ImportOptions(planes="user", names=names)).joints
    assert [f.name for f in kept.families] == ["Planos de usuario"]
    nothing = imported(base, _read(), ImportOptions(planes="user"))
    assert nothing.joints is None and nothing.reason.code == "import.no_user_planes"


def test_what_is_left_out_is_counted():
    report = imported(default_joints(), _read(TABLE + "x;12;A\n"), ImportOptions())
    assert [issue.line for issue in report.skipped] == [8]
    assert report.as_dict()["skipped"] == [{"line": 8, "text": "x, 12, A"}]
    nothing = imported(default_joints(), _read("Dip;Dip direction;Set\n40;100;\n"),
                       ImportOptions(unassigned=False))
    assert nothing.joints is None and nothing.reason.code == "import.nothing"


def test_a_file_that_cannot_be_read_says_why():
    try:
        _read("this; is; not; a table\n1;2;3;4\n")
    except ProjectError as error:
        assert error.said.code == "import.csv_columns_unknown" and "joints.csv" in error.said.english
    else:
        raise AssertionError("read")
    try:
        read_joint_file(Path(tempfile.gettempdir()) / "no-such-joints-file.csv")
    except ProjectError as error:
        assert error.said.code == "import.cannot_read"
    else:
        raise AssertionError("read")


# ------------------------------------------------------------ (c) and (d): the tutorials


def test_c_the_tutorial_of_several_sets_gives_the_sets_of_its_finished_project():
    data = read_joint_file(sample("Tutorial 8", "Tutorial 8"))
    report = imported(default_joints(), data, ImportOptions(planes="poles", keep_sets=True, replace=True,
                                                            unassigned=True))
    joints = report.joints
    assert [len(f.orientations) for f in joints.families] == [22, 16, 1, 45, 56, 14, 81, 48]
    assert report.orientations == 283 and report.repeated == 20 and data.summary().poles == 303
    first = [(39, 136), (69, 258), (65, 53), (67, 183), (68, 80), (64, 40), (77, 322), (68, 288)]
    for family, (dip, direction) in zip(joints.families, first):
        assert np.allclose(_planes(family)[0], (dip, direction), atol=1e-9), (family.name, _planes(family)[0])
    kept = joints
    for index in (0, 2, 4, 6, 7):
        kept = with_family(kept, index, included=False)
    assert len(combinations(Slope(), kept).wedge) + len(combinations(Slope(), kept).wedge_skipped) == 1574


def test_d_the_tutorial_of_one_list_gives_the_joints_of_its_finished_project():
    data = read_joint_file(sample("Tutorial 2", "Tutorial 2"))
    report = imported(default_joints(), data, ImportOptions(planes="poles", keep_sets=False, target="f1",
                                                            replace=True))
    [family] = report.joints.families
    assert len(family.orientations) == 111 and report.repeated == 3
    assert np.allclose(_planes(family)[:3], [(20, 258), (39, 8), (12, 145)], atol=1e-9)


def test_the_mean_planes_bring_their_fisher_k():
    """Spec 012, RF-20: a set imported by its mean plane takes Fisher with its K (OGR-CoreBlock 011, ``set_statistics``);
    one set of a single pole has no K and stays fixed; imported by poles, no statistics."""

    from ogr_suprablock.core.joints.model import FISHER, FISHER_K

    data = _read("Dip;Dip direction;Set\n40;100;A\n50;110;A\n44;104;A\n60;5;B\n")
    stats = data.set_statistics()
    [a, b] = imported(default_joints(), data, ImportOptions(planes="means")).joints.families
    assert (a.statistics, a.fisher_option) == (FISHER, FISHER_K) and abs(a.orientations[0].fisher - stats.k[0]) < 1e-9
    assert b.orientations[0].fisher is None
    poles = imported(default_joints(), data, ImportOptions()).joints
    assert all(not o.has_statistics() for f in poles.families for o in f.orientations)
