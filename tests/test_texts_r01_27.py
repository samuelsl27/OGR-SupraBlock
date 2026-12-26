# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Review R01-27: the texts that mislead.

No text shows an internal code (RF-2); a toppling joint is named by its number in the table of joints, with the ID of
its row beside it (RF-1); the columns of the shear strength say what they include (RF-3) and, when a face in contact has
waviness, the details and the report say so with its angle (RF-4); the window of the toppling blocks says that its
weights and forces are those of a slice of slope one unit of length wide (RF-5).

External checks (rule 1): the shear strength of a Mohr-Coulomb joint with waviness, τ = c + σn·tan φ + σn·tan i (the
waviness term of Miller 1988, as OGR-CoreBlock 005 adds it to any model), by hand from the normal stress of the row;
the values the review computed for its two models with i = 10° (a planar block, 62.65 kPa, and a wedge, 56.41 and
24.29 kPa), whose factors of safety are those of the program of reference (rule 9: not named).
"""

from __future__ import annotations

import re

from _gui import qapp

from ogr_suprablock.i18n import spanish

#: the internal codes no text may show: the rules of the interface («(B11)»), the requirements, the reviews and the
#: specs
CODES = (re.compile(r"\(B\d+[);]"), re.compile(r"\bRF-\d+"), re.compile(r"\bR\d\d-\d+"),
         re.compile(r"\bspec \d{3}\b"))


def _codes(text: str) -> list[str]:
    return [code.pattern for code in CODES if code.search(text)]


# ------------------------------------------------------------ RF-2: no internal code


def test_t1_no_text_of_either_language_shows_an_internal_code():
    from ogr_suprablock.core.messages import MESSAGES

    found = {(english, tuple(_codes(english + " " + translated))) for english, translated in spanish().items()
             if _codes(english + " " + translated)}
    found |= {(text, tuple(_codes(text))) for text in MESSAGES.values() if _codes(text)}
    assert not found, sorted(found)[:10]


def test_t1_the_details_say_what_is_favourable_without_a_code():
    from ogr_ui.i18n import current_language, set_language

    from ogr_suprablock.gui.views.details import DetailsPanel
    from ogr_suprablock.i18n import install

    qapp()
    install()
    panel = DetailsPanel()
    panel.set_details({"items": [], "favourable": ["cohesion", "passive_support"]})
    assert panel.favourable.text() == "Favourable to the block: cohesion, passive support"
    before = current_language()
    try:
        set_language("es")
        panel.set_details({"items": [], "favourable": ["cohesion"]})
        assert panel.favourable.text() == "Favorable al bloque: cohesión"
    finally:
        set_language(before)  # rule 5


def test_t1_the_description_of_the_details_tool_shows_no_code():
    from ogr_suprablock.api.ops.results import result_details

    assert not _codes(result_details.__doc__.split(":", 1)[1]), result_details.__doc__
    assert "(B11)" not in result_details.__doc__


# ------------------------------------------------------------ RF-1: the toppling joint by its number

#: the default project: of its four joints only joint 4 (60/005) topples, and its row is the first, ID 1
DEFAULT_TOPPLING = "Joint 4 (ID 1)"


def _computed(project=None):
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.project.document import Document
    from ogr_suprablock.core.project.model import default_project

    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(project or default_project("metric_kpa")))
    call(workspace, "compute", project_id=pid)
    return workspace, pid


def _report_headings(workspace, pid, language: str = "en") -> list[str]:
    from ogr_suprablock.api.ops import call

    translate = None
    if language != "en":
        from ogr_suprablock.gui.report.translate import report_translator

        translate = report_translator(language)
    text = call(workspace, "report_html", project_id=pid, language=language, translate=translate)["html"]
    return [re.sub(r"<[^>]+>", "", h).strip() for h in re.findall(r"<h[23][^>]*>(.*?)</h[23]>", text, re.S)]


def test_t2_a_row_of_the_toppling_is_named_by_its_joint_and_its_id():
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.core.views.columns import toppling_row_name

    assert toppling_row_name({"id": 3, "joint": 17}).english() == "Joint 17 (ID 3)"
    workspace, pid = _computed()
    rows = call(workspace, "results_table", project_id=pid, analysis="toppling")["rows"]
    assert [r["id"] for r in rows] == [1]
    table = call(workspace, "toppling_blocks", project_id=pid)
    assert (table["orientation"], table["joint"], table["name"]) == (1, 4, DEFAULT_TOPPLING)


def test_t2_the_report_names_the_toppling_joint_by_its_number():
    workspace, pid = _computed()
    headings = _report_headings(workspace, pid)
    assert "Toppling Analysis Current Block Data - Joint 4 (ID 1)" in headings, headings
    assert "Wedge Analysis Current Block Data - Block 1" in headings or \
        any(h.startswith("Wedge Analysis Current Block Data - Block ") for h in headings)
    spanish_headings = _report_headings(workspace, pid, "es")
    assert any(h.startswith("Datos del bloque visto del análisis de ") and h.endswith(" - junta 4 (ID 1)")
               for h in spanish_headings), spanish_headings


def _visible(window, key) -> str:
    slot = window.status_slots.get(key)
    return slot.text() if slot is not None and not slot.isHidden() else ""


def _toppling_window(app):
    window = app.new_project()
    window.changed()
    views = window.views
    views.activate("toppling")
    assert views.state.viewed["toppling"] == 1
    return window


def test_t2_the_window_names_the_toppling_joint_by_its_number_in_both_languages():
    from _gui import program
    from ogr_ui.i18n import set_language

    with program() as app:
        window = _toppling_window(app)
        views = window.views
        assert _visible(window, "viewing") == "Viewing: toppling joint 4 (ID 1)"
        assert views.all.panes["toppling"].footer.text() == DEFAULT_TOPPLING
        assert views._tip("toppling", views.viewed_row("toppling")).startswith("Toppling joint 4 (ID 1)")
        assert views._tip("wedge", views.viewed_row("wedge")).startswith("Wedge block ")  # a wedge is a block
        assert views.tab("toppling").details.heading.text().endswith(" — " + DEFAULT_TOPPLING)
        window.do_toppling_details()
        assert views.toppling_dialog.title.text() == "Joint 4 (ID 1): one row per block from the toe"
        set_language("es")
        window = _toppling_window(app)
        views = window.views
        assert _visible(window, "viewing") == "Viendo: vuelco, junta 4 (ID 1)"
        assert views.all.panes["toppling"].footer.text() == "Junta 4 (ID 1)"
        window.do_toppling_details()
        assert views.toppling_dialog.title.text() == "Junta 4 (ID 1): una fila por bloque desde el pie"


# ------------------------------------------------------------ RF-3: what the columns of the shear strength include

STRENGTH_COLUMNS = {"wedge": ("strength_joint_1", "strength_joint_2", "strength_basal"), "planar": ("shear_strength",)}
NOTE_EN = ("The shear strength of the joint model plus the waviness term σn·tan i, with the design values of the "
           "standard, if any")
NOTE_ES = ("La resistencia a corte del modelo de la junta más el término de la ondulación σn·tan i, con los valores de "
           "cálculo de la norma, si la hay")


def test_t3_the_columns_of_the_shear_strength_say_what_they_include_and_no_other_does():
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.core.views.columns import COLUMNS

    noted = {(analysis, c.key) for analysis, cs in COLUMNS.items() for c in cs if c.note}
    # R02-12: the trace and the weight of the shotcrete and the force of a bolt against the sliding say theirs too
    support = {(a, k) for a in ("wedge", "planar") for k in ("shotcrete_traces", "shotcrete_weight")} | \
        {("block_bolts", "against")}
    # R02-07: the water forces of a toppling block and the effective normal force on its base
    water = {("toppling_blocks", k) for k in ("base_normal", "water_base", "water_rear", "water_front", "water_top")}
    # R02-24: which face of a toppling block each force is of
    faces = {("toppling_blocks", k) for k in ("normal_force", "joint_shear", "above_toppling", "above_sliding",
                                              "above_flexural", "above_shearing", "above_force", "above_shear",
                                              "thrust_height")}
    codes = {("wedge", "block_code")}  # R03-03: what its digits are
    assert noted == {(a, k) for a, keys in STRENGTH_COLUMNS.items() for k in keys} | support | water | faces | codes
    workspace, pid = _computed()
    for analysis, keys in STRENGTH_COLUMNS.items():
        table = call(workspace, "results_table", project_id=pid, analysis=analysis, columns=["id", *keys, "fs"])
        notes = {c["key"]: c["note"] for c in table["columns"]}
        assert all(notes[k] == NOTE_EN for k in keys) and notes["fs"] == notes["id"] == "", notes
        details = call(workspace, "result_details", project_id=pid, analysis=analysis)
        notes = {i["key"]: i["note"] for i in details["items"]}
        assert all(notes[k] == NOTE_EN for k in keys) and notes["fs"] == "", analysis
    from ogr_suprablock.gui.report.translate import report_translator

    spanish_table = call(workspace, "results_table", project_id=pid, analysis="planar", columns=["shear_strength"],
                         translate=report_translator("es"))
    assert spanish_table["columns"][0]["note"] == NOTE_ES


def test_t3_the_header_of_the_table_and_the_name_in_the_details_show_it_as_a_tip():
    from _gui import program
    from PySide6.QtCore import Qt

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.gui.views.table import ResultsModel

    with program() as app:
        window = app.new_project()
        window.changed()
        model = ResultsModel()
        model.set_table(call(window.app.workspace, "results_table", project_id=window.project_id, analysis="wedge",
                             columns=["id", "fs", "strength_joint_1", "strength_basal"], translate=lambda t: t))
        tips = [model.headerData(i, Qt.Orientation.Horizontal, Qt.ItemDataRole.ToolTipRole) for i in range(4)]
        assert tips == [None, None, NOTE_EN, NOTE_EN]
        views = window.views
        views.activate("planar")
        details = views.tab("planar").details
        names = {details.table.item(r, 0).text(): details.table.item(r, 0).toolTip()
                 for r in range(details.table.rowCount())}
        assert names["Shear Strength"] == NOTE_EN and names["Factor of Safety"] == "", names


# ------------------------------------------------------------ RF-4: the waviness, said with its angle

#: the two models of the review with i = 10° (Mohr-Coulomb, c = 5 kPa, φ = 32°): a planar block (slope 50/180 of 20 m,
#: a given length of 1 m, the joint 35/180) and a wedge (slope 65/185 of 20 m, upper face 12/185, joints 45/125 and
#: 70/225); the values the review computed for their columns of shear strength, kPa
PLANAR_STRENGTH = 62.652624737753115
WEDGE_STRENGTHS = (56.40610716998363, 24.293437719686928)


def _waviness_project(analysis: str, waviness: float = 10.0):
    from dataclasses import replace

    from ogr_suprablock.core.joints.model import Orientation, new_project_joints, with_family
    from ogr_suprablock.core.project.model import default_project
    from ogr_suprablock.core.slope.model import Slope, SlopeFace, UpperFace

    project = default_project("metric_kpa")
    if analysis == "planar":
        slope = Slope(face=SlopeFace(50.0, 180.0, 20.0, length=1.0), upper_face=UpperFace(0.0, 180.0, True))
        orientations = (Orientation(35.0, 180.0, "p1"),)
    else:
        slope = Slope(face=SlopeFace(65.0, 185.0, 20.0, use_default_length=True), upper_face=UpperFace(12.0, 185.0, True))
        orientations = (Orientation(45.0, 125.0, "p1"), Orientation(70.0, 225.0, "p2"))
    joints = new_project_joints()
    properties = tuple(replace(p, model="mohr_coulomb", parameters={**p.parameters, "mohr_coulomb": (5.0, 32.0, 0.0)},
                               waviness=waviness) for p in joints.properties)
    joints = with_family(replace(joints, properties=properties), 0, orientations=orientations)
    return project.with_section("slope", slope).with_section("joints", joints)


def _waviness_computed(analysis: str, waviness: float = 10.0):
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.project.document import Document

    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(_waviness_project(analysis, waviness)))
    call(workspace, "settings_set", project_id=pid,
         analyses={"wedge": analysis == "wedge", "planar": analysis == "planar", "toppling": False})
    call(workspace, "compute", project_id=pid)
    return workspace, pid


def _close(value, expected, relative=1e-6):
    assert abs(value - expected) <= relative * max(abs(expected), 1.0), (value, expected)


def _hand(normal_stress: float) -> float:
    """τ = c + σn·tan φ + σn·tan i, Mohr-Coulomb with the waviness term (Miller 1988)."""

    import math

    return 5.0 + normal_stress * (math.tan(math.radians(32.0)) + math.tan(math.radians(10.0)))


def test_t4_the_planar_strength_is_that_of_the_closed_form_and_the_details_say_its_waviness():
    import math

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.ops.results import current_data

    workspace, pid = _waviness_computed("planar")
    row = current_data(workspace.get(pid), "planar")["blocks"][0]
    # the normal stress of a dry block without a crack under a horizontal upper face (Hoek and Bray 1981, ch. 7):
    # W = ½γH²(cot ψp − cot ψf) per metre on A = H / sin ψp
    weight = 0.5 * 26.0 * 20.0 ** 2 * (1.0 / math.tan(math.radians(35.0)) - 1.0 / math.tan(math.radians(50.0)))
    stress = weight * math.cos(math.radians(35.0)) * math.sin(math.radians(35.0)) / 20.0
    _close(row["normal_stress"], stress)
    _close(row["shear_strength"], _hand(stress))
    _close(row["shear_strength"], PLANAR_STRENGTH)
    details = call(workspace, "result_details", project_id=pid, analysis="planar")
    assert details["waviness_note"] == "The shear strength includes the waviness: sliding plane, i = 10.00°"
    from ogr_suprablock.gui.report.translate import report_translator

    spanish = call(workspace, "result_details", project_id=pid, analysis="planar", translate=report_translator("es"))
    assert spanish["waviness_note"] == "La resistencia a corte incluye la ondulación: plano de deslizamiento, i = 10.00°"


def test_t4_each_face_of_the_wedge_keeps_its_waviness_and_the_details_say_both():
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.ops.results import current_data

    workspace, pid = _waviness_computed("wedge")
    data = current_data(workspace.get(pid), "wedge")
    row = next(r for r in data["wedges"] if r["id"] == data["critical"])
    faces = {f["role"]: f for f in row["faces"]}
    for role, expected in zip(("joint_1", "joint_2"), WEDGE_STRENGTHS):
        assert faces[role]["waviness"] == 10.0
        _close(faces[role]["shear_strength"], _hand(faces[role]["normal_stress"]))
        _close(faces[role]["shear_strength"], expected)
    details = call(workspace, "result_details", project_id=pid, analysis="wedge", block_id=row["id"])
    assert details["waviness_note"] == ("The shear strength includes the waviness: joint 1, i = 10.00°; "
                                        "joint 2, i = 10.00°")


def test_t4_no_note_without_waviness_nor_for_a_face_out_of_contact_nor_for_an_old_result():
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.ops.results import waviness_note_of

    workspace, pid = _waviness_computed("planar", waviness=0.0)
    assert call(workspace, "result_details", project_id=pid, analysis="planar")["waviness_note"] == ""
    wedge = {"faces": [{"role": "joint_1", "normal_force": 10.0, "waviness": 5.0},
                       {"role": "joint_2", "normal_force": 0.0, "waviness": 8.0},
                       {"role": "basal", "normal_force": 3.0, "waviness": 0.0}]}
    assert waviness_note_of("wedge", wedge) == "The shear strength includes the waviness: joint 1, i = 5°"
    assert waviness_note_of("wedge", {"faces": [{"role": "joint_1", "normal_force": 10.0}]}) == ""  # before R01-27
    assert waviness_note_of("planar", {"waviness": 10.0, "normal_force": 0.0}) == ""  # the block leaves its plane
    assert waviness_note_of("toppling", {"waviness": 10.0}) == ""


def test_t4_the_details_panel_and_the_report_show_the_note():
    from _gui import program

    from ogr_suprablock.api.ops import call

    workspace, pid = _waviness_computed("planar")
    text = call(workspace, "report_html", project_id=pid)["html"]
    assert "The shear strength includes the waviness: sliding plane, i = 10.00°" in text
    with program() as app:
        window = app.new_project()
        window.document.edit("Waviness", _waviness_project("planar"))
        window.apply_settings({"analyses": {"wedge": False, "planar": True, "toppling": False}})
        window.changed()
        window.views.activate("planar")
        details = window.views.tab("planar").details
        assert not details.waviness_note.isHidden()
        assert details.waviness_note.text() == "The shear strength includes the waviness: sliding plane, i = 10.00°"


# ------------------------------------------------------------ RF-5: the blocks of the toppling, per unit length

def test_t5_the_blocks_of_the_toppling_say_they_are_a_slice_of_slope_in_each_unit_and_language():
    from _gui import program

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.gui.report.translate import report_translator

    workspace, pid = _computed()
    table = call(workspace, "toppling_blocks", project_id=pid)
    assert table["note"] == "Weights and forces of a slice of slope 1 m wide; areas in the section"
    # the columns it explains: weights and forces per unit length, areas in m²
    units = {c["key"]: c["unit"] for c in table["columns"]}
    assert units["weight"] == units["toppling_force"] == "kN/m" and units["area"] == "m²"
    spanish = call(workspace, "toppling_blocks", project_id=pid, translate=report_translator("es"))
    assert spanish["note"] == "Pesos y fuerzas de una rebanada de talud de 1 m de ancho; las áreas, en la sección"
    call(workspace, "settings_set", project_id=pid, units="imperial_psf")
    assert call(workspace, "toppling_blocks", project_id=pid)["note"] == \
        "Weights and forces of a slice of slope 1 ft wide; areas in the section"
    text = call(workspace, "report_html", project_id=pid)["html"]
    assert "Weights and forces of a slice of slope 1 ft wide; areas in the section" in text
    with program() as app:
        window = _toppling_window(app)
        window.do_toppling_details()
        dialog = window.views.toppling_dialog
        assert dialog.note.text() == "Weights and forces of a slice of slope 1 m wide; areas in the section"
        assert not dialog.note.isHidden()
