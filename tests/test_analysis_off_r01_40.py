# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-40, RF-1, RF-2: the data only the analyses turned off use are grey in the dialogs, saying why and where
the analysis is turned on, and keep their value; the summary of «Joints > Orientations…» does not count what they
would try. Off screen, through the window: the dialogs are opened as it opens them (``open()``, never ``exec()``).

Which datum each analysis uses is what the core reads (``core/wedge``, ``core/planar``, ``core/toppling``): the
overall base inclination only the toppling, the tension crack only the wedge and the planar failure, the settings of
a joint set each its own, the basal joint set only the wedge, the point of force application only the toppling."""

from __future__ import annotations

from itertools import product
from types import SimpleNamespace

from _gui import program, qapp

from ogr_ui.i18n import set_language

KEYS = ("wedge", "planar", "toppling")
#: the seven projects: every combination with at least one analysis on (the core refuses none)
PROJECTS = tuple(dict(zip(KEYS, on)) for on in product((True, False), repeat=3) if any(on))

TOPPLING = "Only the toppling analysis uses it: tick «Toppling» in «Project Settings > Analysis»"
PLANAR = "Only the planar analysis uses it: tick «Planar» in «Project Settings > Analysis»"
WEDGE = "Only the wedge analysis uses it: tick «Wedge» in «Project Settings > Analysis»"
CRACK = "Only the wedge and planar analyses use it: tick «Wedge» or «Planar» in «Project Settings > Analysis»"
WEDGE_PAGE = "Only the wedge analysis uses it: tick «Wedge» in «Analysis»"
FLEXURE = "Only the block flexure toppling uses it: choose it in «Project Settings > Toppling»"


def _set(window, analyses: dict, **more) -> None:
    window.apply_settings({"analyses": dict(analyses), **more})
    qapp().processEvents()
    assert dict(window.document.project.section("settings").analyses) == analyses


def _grey(widget, reason: str) -> bool:
    return not widget.isEnabled() and widget.property("disabled_reason") == reason and widget.toolTip() == reason


def _crack_on(window) -> None:
    """A slope with a tension crack, so that its fields would be on but for the analyses."""

    window.run("slope_geometry_set", compute=False, tension_crack={"exists": True})
    qapp().processEvents()


# ------------------------------------------------------------ RF-1: «Slope > Geometry…»


def test_the_slope_geometry_greys_the_base_and_the_crack_of_the_analyses_off():
    with program() as app:
        window = app.new_project()
        _crack_on(window)
        for analyses in PROJECTS:
            _set(window, analyses)
            window.do_slope_geometry()
            editor = window.slope_dialog.editor
            base = editor.boxes["base.inclination"]
            if analyses["toppling"]:
                assert base.isEnabled() and not editor.base_note.isVisibleTo(editor), analyses
            else:
                assert _grey(base, TOPPLING) and editor.base_note.isVisibleTo(editor), analyses
                assert editor.base_note.text() == TOPPLING
            crack_keys = ("tension_crack.dip", "tension_crack.dip_direction", "tension_crack.distance")
            exists = editor.checks["tension_crack.exists"]
            if analyses["wedge"] or analyses["planar"]:
                assert exists.isEnabled() and all(editor.boxes[k].isEnabled() for k in crack_keys), analyses
                assert not editor.crack_note.isVisibleTo(editor)
            else:
                assert _grey(exists, CRACK) and editor.crack_note.isVisibleTo(editor), analyses
                assert all(_grey(editor.boxes[k], CRACK) for k in crack_keys)
                assert _grey(editor.checks["tension_crack.use_minimum_area"], CRACK)
                assert _grey(editor.boxes["tension_crack.minimum_area"], CRACK)
                assert exists.isChecked()  # the crack is kept
            # the data the three use are never grey for an analysis
            for key in ("face.dip", "face.height", "upper_face.dip"):
                assert editor.boxes[key].isEnabled()
            window.slope_dialog.reject()


def test_a_probabilistic_base_inclination_greys_its_distribution_with_its_box():
    with program() as app:
        window = app.new_project()
        _set(window, {"wedge": True, "planar": True, "toppling": False}, probabilistic=True)
        window.do_slope_geometry()
        editor = window.slope_dialog.editor
        assert not editor.distributions["base.inclination"].isEnabled()
        assert editor.distributions["face.dip"].isEnabled()
        window.slope_dialog.reject()


# ------------------------------------------------------------ RF-1: «Slope > Properties…»


def test_the_water_of_the_crack_and_the_rock_say_the_analysis_off():
    with program() as app:
        window = app.new_project()
        _crack_on(window)
        for analyses in PROJECTS:
            _set(window, analyses, toppling_model="block_flexure")
            window.do_slope_properties()
            editor = window.slope_dialog.editor
            water = editor.water
            if analyses["wedge"] or analyses["planar"]:
                assert water.crack_apply.property("disabled_reason") != CRACK, analyses
            else:
                assert _grey(water.crack_apply, CRACK), analyses
                assert _grey(water.boxes["tension_crack.pressure"], CRACK)
            for box in editor.rock.values():
                if analyses["toppling"]:
                    assert box.isEnabled(), analyses
                else:
                    assert _grey(box, TOPPLING), analyses
            assert editor.rock_note.isVisibleTo(editor) == (not analyses["toppling"])
            if not analyses["toppling"]:
                assert editor.rock_note.text() == TOPPLING
            window.slope_dialog.reject()
        # with the block toppling the reason is still that of the flexure
        _set(window, {"wedge": True, "planar": True, "toppling": True}, toppling_model="block")
        window.do_slope_properties()
        editor = window.slope_dialog.editor
        assert all(_grey(box, FLEXURE) for box in editor.rock.values())
        window.slope_dialog.reject()


def test_without_a_crack_and_with_the_wedge_and_the_planar_off_the_crack_water_gives_their_reason():
    with program() as app:
        window = app.new_project()
        _set(window, {"wedge": False, "planar": False, "toppling": True})
        window.do_slope_properties()
        water = window.slope_dialog.editor.water
        assert _grey(water.crack_apply, CRACK)
        window.slope_dialog.reject()


# ------------------------------------------------------------ RF-1: «Joints > Orientations…»


def test_the_joint_orientations_grey_the_settings_of_the_analyses_off():
    with program() as app:
        window = app.new_project()
        for analyses in PROJECTS:
            _set(window, analyses)
            window.do_joint_orientations()
            editor = window.joint_dialog.editor
            for group, note, key, reason in ((editor.planar_group, editor.planar_note, "planar", PLANAR),
                                             (editor.toppling_group, editor.toppling_note, "toppling", TOPPLING)):
                if analyses[key]:
                    assert group.isEnabled() and not note.isVisibleTo(editor), analyses
                else:
                    assert _grey(group, reason) and note.isVisibleTo(editor) and note.text() == reason, analyses
            # the boxes inside, and the name and inclusion of the set, as before
            assert editor.spacing.isEnabled() == analyses["toppling"]
            assert editor.planar_limits.isEnabled() == analyses["planar"]
            assert editor.name.isEnabled()
            window.joint_dialog.reject()


def test_the_basal_joint_set_with_the_wedge_off_is_out_of_the_analysis_and_keeps_its_reason_on_the_groups():
    with program() as app:
        window = app.new_project()
        _set(window, {"wedge": False, "planar": True, "toppling": False}, wedge_shape="basal_joint")
        window.do_joint_orientations()
        editor = window.joint_dialog.editor
        item = editor.list.item(editor.list.count() - 1)
        assert item.text() == "Basal joint set (not in the analysis)" and item.font().italic()
        assert item.toolTip() == WEDGE
        editor.list.setCurrentRow(editor.list.count() - 1)
        qapp().processEvents()
        assert editor.on_basal()
        # the reason of the basal joint set is that of the set shown
        assert _grey(editor.planar_group, "The basal joint set only forms wedges")
        assert _grey(editor.toppling_group, "The basal joint set only forms wedges")
        # its orientations are still edited
        assert editor.table.isEnabled()
        editor.list.setCurrentRow(0)
        qapp().processEvents()
        assert editor.planar_group.isEnabled() and _grey(editor.toppling_group, TOPPLING)
        window.joint_dialog.reject()
        _set(window, {"wedge": True, "planar": True, "toppling": False}, wedge_shape="basal_joint")
        window.do_joint_orientations()
        editor = window.joint_dialog.editor
        assert editor.list.item(editor.list.count() - 1).text() == "Basal joint set"
        window.joint_dialog.reject()


def test_a_probabilistic_spacing_greys_its_distribution_with_the_toppling_off():
    with program() as app:
        window = app.new_project()
        _set(window, {"wedge": True, "planar": True, "toppling": False}, probabilistic=True)
        window.do_joint_orientations()
        editor = window.joint_dialog.editor
        assert not editor.spacing_button.isEnabled()
        window.joint_dialog.reject()


# ------------------------------------------------------------ RF-2: the summary of the orientations


def _counted(text: str) -> dict[str, bool]:
    return {"wedge": "Wedge: not analysed" not in text, "planar": "Planar: not analysed" not in text,
            "toppling": "Toppling: not analysed" not in text}


def test_the_summary_does_not_count_the_analyses_off():
    with program() as app:
        window = app.new_project()
        for analyses in PROJECTS:
            _set(window, analyses)
            window.do_joint_orientations()
            text = window.joint_dialog.editor.summary.text()
            assert _counted(text) == analyses, (analyses, text)
            assert ("pair" in text) == analyses["wedge"], text
            assert ("Planar: " in text and "orientation" in text.split("Planar: ")[1].split(" · ")[0]) \
                == analyses["planar"], text
            window.joint_dialog.reject()


def _result(reference):
    skipped = SimpleNamespace(joints=(1, 2), reason=SimpleNamespace(render=lambda tr: "why"))
    return SimpleNamespace(wedge=((1, 2),), planar=(1,), toppling=(), reference=reference,
                           wedge_skipped=(skipped,), planar_skipped=(skipped,), toppling_skipped=(skipped,),
                           problems=(SimpleNamespace(render=lambda tr: "a problem"),))


def test_without_the_direction_of_the_slope_the_summary_names_only_the_analyses_on():
    from ogr_suprablock.core.joints.model import Joints, new_family
    from ogr_suprablock.gui.joint_dialogs import combinations_text

    joints = Joints((), (new_family(Joints((), (), None), "J"),), None)
    both = combinations_text(_result(None), joints, {"wedge", "planar", "toppling"})
    assert both == "Wedge: 1 pair · Planar and toppling: none, the slope has no direction"
    assert combinations_text(_result(None), joints) == both  # all on by default, as before
    assert combinations_text(_result(None), joints, {"planar"}) == \
        "Wedge: not analysed · Planar: none, the slope has no direction · Toppling: not analysed"
    assert combinations_text(_result(None), joints, {"toppling"}) == \
        "Wedge: not analysed · Planar: not analysed · Toppling: none, the slope has no direction"


def test_what_is_not_tried_leaves_out_the_analyses_off():
    from ogr_suprablock.gui.joint_dialogs import not_tried

    rows = not_tried(_result(0.0), {"wedge", "planar", "toppling"})
    assert [r[0] for r in rows] == ["Wedge", "Planar", "Toppling", "Planar, Toppling"]
    assert [r[0] for r in not_tried(_result(0.0), {"wedge"})] == ["Wedge"]
    assert [r[0] for r in not_tried(_result(0.0), {"toppling"})] == ["Toppling", "Toppling"]
    assert [r[0] for r in not_tried(_result(0.0), {"planar", "wedge"})] == ["Wedge", "Planar", "Planar"]


# ------------------------------------------------------------ RF-1: «Loads > Point of Force Application…»


def test_the_point_of_force_application_is_grey_with_the_toppling_off():
    with program() as app:
        window = app.new_project()
        for analyses in PROJECTS:
            _set(window, analyses)
            window.do_force_application()
            editor = window.load_dialog.editor
            if analyses["toppling"]:
                assert not editor.toppling_note.isVisibleTo(editor)
                # R01-41, RF-5: the block toppling uses none of the ratios, the sliding one included
                assert all(_grey(editor.boxes[n], FLEXURE) for n in ("sliding", "shearing", "flexural"))
            else:
                assert all(_grey(editor.boxes[n], TOPPLING) for n in ("sliding", "shearing", "flexural")), analyses
                assert editor.toppling_note.isVisibleTo(editor) and editor.toppling_note.text() == TOPPLING
            window.load_dialog.reject()


# ------------------------------------------------------------ RF-1: «Project Settings > Wedge»


def test_the_wedge_page_follows_the_wedge_box_of_the_analysis_page():
    with program() as app:
        window = app.new_project()
        window.do_project_settings()
        dialog = window.settings_dialog
        page, box = dialog.page("Wedge"), dialog.page("Analysis").boxes["wedge"]
        assert page.shape.isEnabled()
        box.setChecked(False)
        assert _grey(page.shape, WEDGE_PAGE) and _grey(page.sockets, WEDGE_PAGE)
        box.setChecked(True)
        assert page.shape.isEnabled() and page.shape.toolTip() == ""
        # the sockets keep the reason of the tetrahedral wedge
        assert not page.sockets.isEnabled() and page.sockets.property("disabled_reason") != WEDGE_PAGE
        dialog.reject()
        _set(window, {"wedge": False, "planar": True, "toppling": True})
        window.do_project_settings()
        assert _grey(window.settings_dialog.page("Wedge").shape, WEDGE_PAGE)
        window.settings_dialog.reject()


# ------------------------------------------------------------ RF-1: the values are kept


def _data(window) -> dict:
    return {key: window.run(key) for key in ("slope_get", "joints_get", "loads_get")}


def test_turning_an_analysis_off_and_on_keeps_every_datum_of_the_dialogs():
    with program() as app:
        window = app.new_project()
        _crack_on(window)
        window.run("slope_geometry_set", compute=False, base={"inclination": 23.456789})
        window.run("force_application_set", compute=False, sliding=0.7123)
        before = _data(window)
        for analyses in PROJECTS:
            _set(window, analyses)
            for open_it, name in ((window.do_slope_geometry, "slope_dialog"), (window.do_slope_properties,
                                                                                "slope_dialog"),
                                  (window.do_joint_orientations, "joint_dialog"),
                                  (window.do_force_application, "load_dialog")):
                open_it()
                dialog = getattr(window, name)
                assert not dialog.editor.invalid_reason(), (analyses, name)
                dialog.accept()
                qapp().processEvents()
        _set(window, {"wedge": True, "planar": True, "toppling": True})
        assert _data(window) == before


# ------------------------------------------------------------ in Spanish


def test_the_reasons_and_the_summary_in_spanish():
    with program() as app:
        set_language("es")
        window = app.new_project()
        _crack_on(window)
        _set(window, {"wedge": False, "planar": True, "toppling": False})
        window.do_slope_geometry()
        editor = window.slope_dialog.editor
        assert editor.base_note.text() == ("Solo lo usa el análisis de vuelco: marca «Vuelco» en «Ajustes del proyecto "
                                           "> Análisis»")
        window.slope_dialog.reject()
        window.do_joint_orientations()
        text = window.joint_dialog.editor.summary.text()
        assert "Cuña: no se analiza" in text and "Vuelco: no se analiza" in text and "Plana: " in text
        window.joint_dialog.reject()
        _set(window, {"wedge": False, "planar": False, "toppling": True})
        window.do_slope_geometry()
        assert window.slope_dialog.editor.crack_note.text() == (
            "Solo lo usan los análisis de cuña y plano: marca «Cuña» o «Plana» en «Ajustes del proyecto > Análisis»")
        window.slope_dialog.reject()
