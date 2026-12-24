# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-11: the force diagram of each bolt on the model (RF-1), with the capacities of the calculation (RF-1b), the
bolts in the colour of their property and thicker along their bonded length (RF-2), their legend (RF-2b) and the option,
kept in the project (RF-3).

The numbers are external (rule 1): the equations of the help of the program of reference for a grouted bolt, F1 = B·La,
F2 = T, F3 = P + B·Lw (the bonded lengths beyond the joint and inside the block), solved by hand for the pattern of 2 m
of its tutorial 4 (bolts of 20 m) with its default capacities, T 240 kN, P 100 kN, B 340 kN/m, and 8 m of bond:
stripping until 100 + 340·(x − 12) = 240, x = 12 + 140/340; tensile until 340·(20 − x) = 240, x = 20 − 240/340;
pull-out to the end, with nothing.
"""

from __future__ import annotations

import json
from dataclasses import replace

import numpy as np
from ogr_coreblock.support import BoltType

import test_support_validation as reference
from _fakes import UNIT_KEYS, analyses
from _gui import program, qapp
from _shared import ROOT

from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.support.diagram import BoltDrawing, diagram_pieces
from ogr_suprablock.core.support.model import (
    TREND_PLUNGE,
    BoltPattern,
    BoltProperty,
    SpotBolt,
    Support,
    default_parameters,
)
from ogr_suprablock.core.views.model import default_display

LENGTH, BOND = 20.0, 8.0
STRIPPING_END, TENSILE_END = 12.0 + 140.0 / 340.0, 20.0 - 240.0 / 340.0
COLOUR = "#123456"
#: the colours of the help of the reference: stripping cyan, tensile red, pull-out green (the shades of the program)
CYAN, RED, GREEN = "#00c8c8", "#e00000", "#00a000"

_CACHE: dict = {}


def _grouted(key="b1", bond=BOND, colour=COLOUR) -> BoltProperty:
    parameters = {**default_parameters(), "grouted_dowel": (240.0, 100.0, 0.0, 340.0, bond, 20.0)}
    return BoltProperty(key, "Grouted", colour, "grouted_dowel", parameters)


def _project(support=None):
    support = support or Support((_grouted(),), (BoltPattern("b1", LENGTH, TREND_PLUNGE, 225.0, 15.0,
                                                            horizontal_spacing=2.0, vertical_spacing=2.0),))
    return default_project("metric_kpa").with_section("slope", reference.tutorial.TUTORIAL_1) \
        .with_section("joints", reference.tutorial.TUTORIAL_1_JOINTS).with_section("support", support)


def _critical() -> dict:
    if "rows" not in _CACHE:
        results = {k: r.data for k, r in compute(_project()).items()}
        _CACHE["rows"] = {
            analysis: min((r for r in results[analysis][key] if r.get("fs") is not None), key=lambda r: r["fs"])
            for analysis, key in (("wedge", "wedges"), ("planar", "blocks"), ("toppling", "orientations"))}
    return _CACHE["rows"]


def _shown(project, on: bool):
    display = default_display()
    display["results"]["force_diagrams"] = on
    return project.with_section("views", replace(project.section("views"), display=display))


def _layers(analysis: str, on: bool, project=None) -> dict:
    """The layers of segments of the 3D view of the critical block, by the end of their key (those of the toppling
    blocks together)."""

    from ogr_suprablock.gui.views.scene import build

    project = _shown(project or _project(), on)
    out: dict = {}
    for layer in build(project, analysis, _critical()[analysis], project.section("views")).segments:
        out.setdefault(layer.key.rsplit(":", 1)[1], []).append(layer)
    return out


def _pieces(kind, params, table=None, length=LENGTH):
    table = np.full((2, 2), np.nan) if table is None else np.array(table, dtype=float)
    return diagram_pieces(int(kind), np.array(params, dtype=float), table, length)


def _near(found, expected, off=1e-5):
    assert np.shape(found) == np.shape(expected) and np.allclose(found, expected, rtol=0.0, atol=off), (found, expected)


# ------------------------------------------------------------ T1: the stretches


def test_the_grouted_bolt_of_tutorial_4_has_its_three_stretches():
    pieces = _pieces(BoltType.GROUTED, (240.0, 100.0, 0.0, 340.0, BOND, 0.0))
    assert [p.failure for p in pieces] == ["stripping", "tensile", "pullout"]
    _near(pieces[0].points, ((0.0, 100.0), (12.0, 100.0), (STRIPPING_END, 240.0)))
    _near(pieces[1].points, ((STRIPPING_END, 240.0), (TENSILE_END, 240.0)))
    _near(pieces[2].points, ((TENSILE_END, 240.0), (LENGTH, 0.0)))


def test_the_other_types_have_the_stretches_of_their_equations():
    whole = np.inf
    # bonded along the whole length, B 10 kN/m: P + B·x = B·(L − x) at x = (200 − 100) / 20 = 5 m, never the bar
    cable = _pieces(BoltType.CABLE, (200.0, 100.0, 0.0, 10.0, whole, 0.0))
    assert [p.failure for p in cable] == ["stripping", "pullout"]
    _near(cable[0].points, ((0.0, 100.0), (5.0, 150.0)))
    _near(cable[1].points, ((5.0, 150.0), (LENGTH, 0.0)))
    # a tensile stretch of 0.2 mm between the two is found too: T = 150 − 0.001, x = 5 ∓ 0.0001
    thin = _pieces(BoltType.SPLIT_SET, (150.0 - 0.001, 100.0, 0.0, 10.0, whole, 0.0))
    assert [p.failure for p in thin] == ["stripping", "tensile", "pullout"]
    _near((thin[1].start, thin[1].end), (4.9999, 5.0001), 1e-7)
    # flat: the simple force, the least of the bar, the plate and the anchor
    [simple] = _pieces(BoltType.SIMPLE, (100.0, 0.0, 0.0, 0.0, whole, 0.0))
    assert simple.failure == "simple_force"
    _near(simple.points, ((0.0, 100.0), (LENGTH, 100.0)))
    [anchored] = _pieces(BoltType.MECHANICAL, (100.0, 95.0, 90.0, 0.0, whole, 0.0))
    assert anchored.failure == "pullout"
    _near(anchored.points, ((0.0, 90.0), (LENGTH, 90.0)))
    # the table of the user, nothing before it: it jumps where it starts
    [user] = _pieces(BoltType.USER_DEFINED, (0.0, 0.0, 0.0, 0.0, whole, 0.0), [(1.0, 50.0), (5.0, 80.0), (25.0, 80.0)])
    assert user.failure == "user_defined"
    _near(user.points, ((0.0, 0.0), (1.0, 0.0), (1.0, 50.0), (5.0, 80.0), (LENGTH, 80.0)))


def test_the_diagram_gives_the_capacity_of_each_bolt_where_the_joint_cuts_it():
    """RF-1b: also with a design standard, which divides the capacities."""

    from ogr_coreblock.design import STANDARDS

    base = _project()
    settings = base.section("settings")
    designed = base.with_section("settings", replace(settings, design_standard=STANDARDS["eurocode_7_da1_c2"]))
    for project in (base, designed):
        drawing = BoltDrawing(project)
        seen = set()
        for wedge in compute(project)["wedge"].data["wedges"]:
            for bolt in wedge["support"]["bolts"]:
                x = bolt["length"] - bolt["anchored"]
                piece = next(p for p in drawing.pieces("b1", bolt["length"]) if p.start <= x <= p.end)
                force = np.interp(x, *np.array(piece.points).T)
                assert abs(force - bolt["capacity"]) < 1e-4, (x, force, bolt["capacity"])
                seen.add(round(bolt["capacity"], 3))
        assert seen
    assert BoltDrawing(designed).largest([("b1", LENGTH)]) < BoltDrawing(base).largest([("b1", LENGTH)]) - 1.0


# ------------------------------------------------------------ T2: the option and the format


def test_a_file_of_version_22_opens_without_the_diagrams():
    from ogr_suprablock.core.project import fileformat
    from ogr_suprablock.core.project.fingerprint import model_fingerprint

    data = ROOT / "tests" / "data"
    assert fileformat.CURRENT_VERSION == 29
    with analyses():
        old = fileformat.from_bytes((data / "format_v22.ogrsb").read_bytes(), UNIT_KEYS)
        current = (data / "format_v29.ogrsb").read_bytes()
        assert old.converted_from == 22 and fileformat.from_bytes(current, UNIT_KEYS).converted_from is None
        assert old.project.section("views").display["results"]["force_diagrams"] is False
        assert fileformat.to_bytes(old.project, old.results, "0.0.0", "0.0.0") == current
        document = json.loads(current)
        document["model"]["views"]["display"]["results"]["force_diagrams"] = True
        kept = fileformat.from_document(document, UNIT_KEYS)
    assert kept.project.section("views").display["results"]["force_diagrams"] is True
    assert model_fingerprint(kept.project) == model_fingerprint(old.project)  # it makes no result old


# ------------------------------------------------------------ T3: the 3D view


def test_each_bolt_of_the_critical_wedge_shows_its_three_stretches():
    bolts = _critical()["wedge"]["support"]["bolts"]
    assert len(bolts) == 69
    [diagrams] = _layers("wedge", True)["diagrams"]
    assert set(diagrams.colours) == {CYAN, RED, GREEN}
    colours = np.array(diagrams.colours)
    share = len(colours) // len(bolts)
    assert share * len(bolts) == len(colours)
    ends = {CYAN: (0.0, STRIPPING_END), RED: (STRIPPING_END, TENSILE_END), GREEN: (TENSILE_END, LENGTH)}
    tops = []
    for k, bolt in enumerate(bolts):
        own = slice(k * share, (k + 1) * share)
        points = np.stack([diagrams.starts[own], diagrams.ends[own]], axis=1) - np.array(bolt["head"])
        direction = np.array(bolt["direction"])
        along = points @ direction
        above = points - along[..., None] * direction
        for colour, (start, end) in ends.items():
            mine = colours[own] == colour
            assert abs(along[mine].min() - start) < 1e-5 and abs(along[mine].max() - end) < 1e-5, colour
        assert (above[..., 2] > -1e-9).all()  # it stands over the bolt
        height = np.linalg.norm(above, axis=2)
        top = height.max()
        tops.append(top)
        # its height is the force: 100 of 240 kN at the head
        assert abs(height[np.abs(along) < 1e-6].max() / top - 100.0 / 240.0) < 1e-6
    assert max(tops) - min(tops) < 1e-9 and 0.0 < tops[0] <= 0.8 * 2.0 + 1e-9  # under the bolt above, 2 m away


def test_a_bolt_takes_the_colour_of_its_property_and_is_thicker_along_its_bond():
    for on in (True, False):
        for analysis in ("wedge", "planar", "toppling"):
            layers = _layers(analysis, on)
            assert ("diagrams" in layers) is on, analysis
            for name in ("bolts", "plates", "bonded"):
                assert {c for layer in layers[name] for c in layer.colours} == {COLOUR}, (analysis, name)
            for thin, thick in zip(layers["bolts"], layers["bonded"]):
                assert thick.block == thin.block and thick.width > thin.width and len(thick.starts) == len(thin.starts)
                assert np.allclose(np.linalg.norm(thick.ends - thick.starts, axis=1), BOND)
                assert np.allclose(thick.ends, thin.ends)
    # the toppling: a diagram with the bolts of each block, which it moves with
    layers = _layers("toppling", True)
    assert [d.block for d in layers["diagrams"]] == [b.block for b in layers["bolts"]]
    assert all(set(d.colours) == {CYAN, RED, GREEN} for d in layers["diagrams"])
    # bonded along the whole length, or not at all
    drawing = BoltDrawing(_project(Support((_grouted("a", np.inf), BoltProperty("m", "M", COLOUR),
                                            BoltProperty("c", "C", COLOUR, "cable_bolt")))))
    assert [drawing.bonded(k, LENGTH) for k in "amc"] == [LENGTH, 0.0, LENGTH]


def test_a_bolt_whose_property_is_gone_is_drawn_without_diagram():
    gone = _project(Support((_grouted("other"),)))
    layers = _layers("wedge", True, gone)
    assert set(layers) == {"bolts", "plates"} and set(layers["bolts"][0].colours) == {"#1060ff"}


def test_a_vertical_bolt_has_its_diagram_to_a_side_and_a_dense_pattern_few_lines():
    from ogr_suprablock.core.views.geometry import diagram_lines

    pieces = _pieces(BoltType.GROUTED, (240.0, 100.0, 0.0, 340.0, BOND, 0.0))
    down = np.array([0.0, 0.0, -1.0])
    lines = diagram_lines(pieces, down * LENGTH, down, LENGTH, 0.01)
    assert abs(np.linalg.norm(np.vstack([e for _s, e, _f in lines])[:, :2], axis=1).max() - 2.4) < 1e-5
    many = diagram_lines(pieces, down * LENGTH, down, LENGTH, 0.01, bolts=5000)
    assert sum(len(s) for s, _e, _f in many) <= 4 + 3 * 2 + 4 < sum(len(s) for s, _e, _f in lines)


# ------------------------------------------------------------ T4: the section


def test_the_section_draws_the_same():
    from ogr_suprablock.core.views.section2d import block_section, toppling_section
    from ogr_suprablock.gui.views.section_view import SectionView

    qapp()
    view = SectionView()
    for analysis, row in _critical().items():
        images = []
        for on in (True, False):
            project = _shown(_project(), on)
            section = toppling_section(project, row) if analysis == "toppling" else block_section(project, analysis, row)
            view.set_section(section, project.section("views").display, lambda v, q: f"{v:.2f}", BoltDrawing(project))
            images.append(view.render_image(800, 600))
            lines = {(b.head, b.end) for b in section.bolts}
            assert len(view.drawn_bolts) == len(view.drawn_bonded) == len(section.bolts) >= len(lines) > 1
            for line, bond in zip(view.drawn_bolts, view.drawn_bonded):
                assert abs(bond.length() / line.length() - BOND / LENGTH) < 1e-9
            modes = [failure for failure, _outline in view.drawn_diagrams]
            assert len(modes) % 3 == 0 and (len(modes) > 0) is on
            assert modes == ["stripping", "tensile", "pullout"] * (len(modes) // 3)
            assert len(modes) <= 3 * len(lines)  # the bolts that share a line are filled once
            for _failure, outline in view.drawn_diagrams:
                assert max(outline.boundingRect().width(), outline.boundingRect().height()) > 3.0
        assert images[0] != images[1], analysis


# ------------------------------------------------------------ T5: the window


def test_the_order_the_option_and_the_legend():
    from ogr_suprablock.gui.views.display_dialog import DisplayEditor

    with program() as app:
        window = app.new_project()
        action = window.actions_by_key["force_diagrams"]
        assert not action.isEnabled() and "no bolts" in action.statusTip()
        patterns = [{"property": "b1", "length": 12.0}]
        assert window.run("bolt_patterns_set", patterns=patterns) is not None
        window.changed()  # the change of the model computes it again
        assert action.isEnabled() and not action.isChecked()
        for analysis in ("wedge", "toppling"):
            window.views.state.active = analysis
            window.views._show_legend()
            legend = window.views.legend
            prop = window.document.project.section("support").bolt_properties[0]
            assert legend.properties.rows == [(prop.colour, "", prop.name)], analysis
            assert legend.bolts.isHidden() and not legend.properties.isHidden()
        before = window.document.results
        window.do_force_diagrams(True)
        assert window.document.results == before and not window.document.out_of_date()
        assert window.document.project.section("views").display["results"]["force_diagrams"] is True
        assert action.isChecked() and not window.views.legend.bolts.isHidden()
        names = [name for _c, _l, name in window.views.legend.bolts.rows]
        assert names == ["Pull-out", "Tensile", "Stripping", "Simple force", "User-defined"]
        editor = DisplayEditor(default_display())
        assert editor.values()["results"]["force_diagrams"] is False
        editor.diagrams.setChecked(True)
        assert editor.values()["results"]["force_diagrams"] is True
        window.run("undo")
        window.refresh()
        assert not action.isChecked() and window.views.legend.bolts.isHidden()


def test_a_spot_bolt_of_the_toppling_names_its_property_in_the_legend():
    with program() as app:
        window = app.new_project()
        support = Support((_grouted("b1"), _grouted("b2", colour="#aa5500")),
                          (BoltPattern("b1", 12.0),), (SpotBolt("b2", 12.0),))
        found = window.views._bolt_properties(
            window.document.project.with_section("support", support),
            {"blocks": [{"bolt_forces": [{"source": "spot_bolt:1"}, {"source": "pattern:9"}]}]})
        assert found == [("b2", "Grouted")]
