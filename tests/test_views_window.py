# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 010 in the window, off screen: the tabs and the 3D views, the table and its filters, the details, the legend,
the stereonet, the layout, the copy and the status bar (RF-1 to RF-25)."""

from __future__ import annotations

import csv
import io
from contextlib import contextmanager

from _gui import answers, folder, program, qapp
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest

from ogr_ui.i18n import set_language
from ogr_ui.testing import commands, menus

from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS


@contextmanager
def three_d(window):
    """The 3D views loaded, VTK not painting (rule 5: put back after)."""

    from ogr_coreblock.ui.view3d import set_rendering_allowed

    before = set_rendering_allowed(False)
    try:
        window.views.ensure_loaded()
        yield window.views
    finally:
        set_rendering_allowed(before)


def _tutorial_1(window):
    document = window.document
    project = document.project.with_section("slope", TUTORIAL_1).with_section("joints", TUTORIAL_1_JOINTS)
    document.edit("Tutorial 1", project)
    window.changed()


def _visible(window, key) -> str:
    slot = window.status_slots.get(key)
    return slot.text() if slot is not None and not slot.isHidden() else ""


# ------------------------------------------------------------ T10: the orders (B7, B6)


def test_every_order_of_the_views_is_in_a_menu_says_why_when_off_and_the_search_finds_it():
    with program() as app:
        window = app.new_project()
        assert menus.unreachable(window, window.actions_by_key) == []
        assert menus.silent_disabled(window, window.actions_by_key) == []
        results = [a.data() for a in window.menus["results"].actions() if a.data()]
        assert results == ["show_min_fs",
                           # spec 012: the block of the means and the summary of a probabilistic analysis
                           "show_mean_fs", "probabilistic_summary",
                           # spec 013: the tables of the bench design
                           "bench_results",
                           "table_columns", "result_filters", "clear_filter", "export_table",
                           "export_all",
                           "export_all_columns",  # R02-24
                           "toppling_details",
                           # R02-12: the bolts of the block in view
                           "export_block_bolts",
                           # R02-11: the force diagram of each bolt
                           "force_diagrams", "stereonet", "kinematic_limits",
                           # spec 014: the charts of the results and the panel of their options
                           "histogram", "scatter_plot", "cumulative_plot", "bench_chart", "chart_options",
                           # spec 011: the orders of the chart of a sensitivity analysis
                           "change_chart_data", "copy_chart_data", "copy_chart_image", "export_chart_data",
                           "zoom_chart", "close_chart"]
        assert "Stereonet" in commands.names(commands.find(window, "stereo"))
        assert "Result Filters…" in commands.names(commands.find(window, "filter"))
        # off with their reason: the 2D section outside the tab of an analysis, the contours of a dry model
        assert not window.actions_by_key["show_section_2d"].isEnabled()
        assert "tab of an analysis" in window.actions_by_key["show_section_2d"].statusTip()
        assert "dry" in window.actions_by_key["water_contours"].statusTip()


# ------------------------------------------------------------ T12, T15: the tabs and the views (RF-1 to RF-4, RF-8)


def test_the_tabs_are_all_analyses_and_one_per_active_analysis():
    with program() as app:
        window = app.new_project()
        views = window.views
        assert views.area.keys() == ["all", "wedge", "planar", "toppling"] and views.area.active_key() == "all"
        assert list(views.all.panes) == ["wedge", "planar", "toppling"]
        window.apply_settings({"analyses": {"wedge": True, "planar": False, "toppling": True}})
        assert views.area.keys() == ["all", "wedge", "toppling"] and list(views.all.panes) == ["wedge", "toppling"]


def test_each_view_has_its_title_its_block_and_the_active_one_its_frame():
    with program() as app:
        window = app.new_project()
        with three_d(window) as views:
            pane = views.all.panes["wedge"]
            assert pane.title().startswith("Wedge FS: ") and pane.footer.text() == "Block 1"
            assert pane.data().blocks and pane.view is not None
            assert pane.property("active") and not views.all.panes["planar"].property("active")
            toppling = views.all.panes["toppling"]
            # review R01-27, RF-1: the row 1 of the toppling is joint 4 (60/005), named by its number and its ID
            assert toppling.footer.text() == "Joint 4 (ID 1)" and len(toppling.data().blocks) > 1


def test_a_click_makes_a_view_active_and_a_double_click_opens_its_tab():
    with program() as app:
        window = app.new_project()
        views = window.views
        pane = views.all.panes["planar"]
        QTest.mouseClick(pane.placeholder, Qt.MouseButton.LeftButton)
        assert views.state.active == "planar" and views.table.title.text() == "Planar Results"
        assert pane.property("active")
        QTest.mouseDClick(pane.placeholder, Qt.MouseButton.LeftButton)
        assert views.area.active_key() == "planar"
        assert window.actions_by_key["show_section_2d"].isEnabled()
        tab = views.tab("planar")
        window.actions_by_key["show_section_2d"].trigger()
        assert not tab.section_shown()
        window.actions_by_key["show_section_2d"].trigger()
        assert tab.section_shown()
        QTest.mouseDClick(tab.pane.placeholder, Qt.MouseButton.LeftButton)  # in its tab: back to all (the reference)
        assert views.area.active_key() == "all"


def test_no_block_formed_says_so_and_all_filtered_out_is_another_thing():
    with program() as app:
        window = app.new_project()
        views = window.views
        window.run("result_filters_set", filters=[{"name": "none", "root": {"mode": "and", "items": [
            {"field": "volume", "operator": ">", "value": 1e12}]}}], applied="none")
        window.refresh()
        assert views.all.panes["wedge"].message.text() == "All blocks are filtered out"
        assert views.table.message.text() == "All blocks are filtered out"
        assert _visible(window, "filter") == "Filter applied: none"
        assert _visible(window, "wedge").startswith("Wedge FS")  # the minimum FS of the analysis stays (decision 13)
        document = window.document
        joints = document.project.section("joints")
        from dataclasses import replace

        one = replace(joints, families=(replace(joints.families[0], orientations=joints.families[0].orientations[:1]),))
        document.edit("One joint", document.project.with_section("joints", one))
        window.do_clear_filter()
        window.changed()
        assert views.all.panes["wedge"].message.text().startswith("No block is formed")


# ------------------------------------------------------------ T16: the table (RF-10 to RF-16)


def test_a_row_chosen_is_drawn_and_said_and_the_critical_one_is_marked():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        views = window.views
        model = views.table.model
        assert model.rowCount() == 3 and model.headerData(2, Qt.Orientation.Horizontal) == "Wedge Volume (m³)"
        critical = model.row_of(model.critical)
        assert model.data(model.index(critical, 0)).startswith("▼ ")
        assert views.state.viewed["wedge"] == model.critical
        other = next(r for r in range(3) if r != critical)
        views.table.view.selectRow(other)
        chosen = model.row_id(other)
        assert views.state.viewed["wedge"] == chosen
        assert _visible(window, "viewing") == f"Viewing: wedge block {chosen}"
        assert views.all.panes["wedge"].footer.text() == f"Block {chosen}"
        assert views.tab("wedge").details.heading.text().endswith(f"Block {chosen}")
        window.do_show_min_fs()
        assert views.state.viewed["wedge"] == model.critical


# ------------------------------------------------------------ R01-08: the block in view and its title (RF-1, RF-2)


def _water(window, water):
    document = window.document
    document.edit("Water", document.project.with_section("water", water))
    window.changed()


def test_after_a_calculation_the_view_shows_the_new_critical_block_and_its_title_says_its_factor():
    """R01-08, RF-1, RF-2: tutorial 3 of the reference (the slope and joints of its tutorial 1). Dry, the critical
    wedge is wedge 2 (0.700); with the water by elevation at −5 m it is wedge 1, 0.237 (the help of the tutorial); with
    its whole water (ponded and phreatic surface), wedge 1, 0.401 (the batch results of the reference, spec 007). The
    view used to stay on wedge 2 (0.608) under the title of wedge 1."""

    from ogr_suprablock.core.water.model import ELEVATION, Groundwater, Water
    from test_water_validation import TUTORIAL_3_WATER

    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        views = window.views
        pane = views.all.panes["wedge"]
        assert views.state.viewed["wedge"] == 2 and pane.title() == "Wedge FS: 0.700"
        _water(window, Water(groundwater=Groundwater(ELEVATION, -5.0)))
        assert views.state.viewed["wedge"] == 1 and pane.footer.text() == "Block 1"
        assert pane.title() == "Wedge FS: 0.237"
        assert views.table.model.row_id(views.table.view.currentIndex().row()) == 1
        assert _visible(window, "viewing") == "Viewing: wedge block 1"
        _water(window, TUTORIAL_3_WATER)
        assert views.state.viewed["wedge"] == 1 and pane.title() == "Wedge FS: 0.401"


def test_a_block_chosen_in_the_table_stays_after_a_calculation_and_the_title_gives_its_factor_and_the_least():
    """R01-08, RF-1, RF-2 (the open question, answered): a wedge chosen in the table stays in view while it exists,
    with its factor and the least one in the title; «Show Minimum FS Block» gives the view back to the critical one,
    which the next calculation follows."""

    from ogr_suprablock.core.water.model import ELEVATION, Groundwater, Water

    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        views = window.views
        pane = views.all.panes["wedge"]
        model = views.table.model
        views.table.view.selectRow(next(r for r in range(model.rowCount()) if model.row_id(r) == 3))
        assert views.state.viewed["wedge"] == 3
        assert pane.title() == "Wedge FS: 0.700"  # wedges 2 and 3 tie at 0.700: no «minimum» twice
        views.table.view.selectRow(next(r for r in range(model.rowCount()) if model.row_id(r) == 1))
        assert pane.title() == "Wedge FS: 1.096 (minimum 0.700)"
        _water(window, Water(groundwater=Groundwater(ELEVATION, -5.0)))
        assert views.state.viewed["wedge"] == 1 and pane.title() == "Wedge FS: 0.237"  # it is the critical one now
        views.table.view.selectRow(next(r for r in range(model.rowCount()) if model.row_id(r) == 2))
        assert pane.title() == "Wedge FS: 0.608 (minimum 0.237)"
        assert views.tab("wedge").details.heading.text().startswith("Wedge FS: 0.608 (minimum 0.237)")
        _water(window, Water(groundwater=Groundwater(ELEVATION, -4.0)))  # it still exists: it stays
        assert views.state.viewed["wedge"] == 2 and pane.title().startswith("Wedge FS: 0.")
        assert "(minimum " in pane.title()
        window.do_show_min_fs()
        assert views.state.viewed["wedge"] == 1 and "(minimum" not in pane.title()
        _water(window, Water())  # dry: wedge 2 is the critical one again and the view follows it
        assert views.state.viewed["wedge"] == 2 and pane.title() == "Wedge FS: 0.700"


def test_a_filter_that_leaves_out_the_critical_block_gives_both_factors():
    """R01-08, RF-1: the least factor of the title is that of the whole analysis, as in the status bar (spec 010,
    decision 13); the block drawn is the least of those that pass the filter."""

    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        views = window.views
        window.run("result_filters_set", filters=[{"name": "dry wedge 1", "root": {"mode": "and", "items": [
            {"field": "fs", "operator": ">", "value": 1.0}]}}], applied="dry wedge 1")
        window.refresh()
        assert views.state.viewed["wedge"] == 1
        assert views.all.panes["wedge"].title() == "Wedge FS: 1.096 (minimum 0.700)"


def test_the_title_of_a_block_drawn_with_its_factor_and_the_least():
    """R01-08, RF-1 and its limit cases: the critical block, another one, a tie (1e-9 relative, as the analyses choose
    their critical block), a block stable without limit, a row without factor and the limits of the toppling."""

    from ogr_suprablock.gui.views.common import fs_title

    data = {"min_fs": 0.2368, "limited": None}
    assert fs_title("wedge", data) == "Wedge FS: 0.237"
    assert fs_title("wedge", data, row={"fs": 0.2368}) == "Wedge FS: 0.237"
    assert fs_title("wedge", data, row={"fs": 0.2368 * (1 + 1e-12)}) == "Wedge FS: 0.237"  # a tie
    assert fs_title("wedge", data, row={"fs": 0.6082}) == "Wedge FS: 0.608 (minimum 0.237)"
    assert fs_title("wedge", data, row={"fs": float("inf")}) == "Wedge FS: ∞ (minimum 0.237)"
    assert fs_title("wedge", data, row={"fs": None}) == "Wedge FS: 0.237"
    assert fs_title("wedge", data, decimals=2, row={"fs": 0.6082}) == "Wedge FS: 0.61 (minimum 0.24)"
    over = {"min_fs": 0.2368, "over_design": True}
    assert fs_title("planar", over, row={"fs": 0.6082}) == "Planar FS: 0.608 (minimum 0.237) (over-design factor)"
    toppling = {"min_fs": 0.5, "limited": "lower"}
    assert fs_title("toppling", toppling, row={"fs": 10.0, "limited": "upper"}) == \
        "Toppling FS: ≥ 10.000 (minimum ≤ 0.500)"
    assert fs_title("wedge", {"min_fs": float("inf")}, row={"fs": float("inf")}) == "Wedge: stable without limit"


def test_a_new_language_keeps_the_block_chosen_as_chosen():
    """R01-08, RF-2: the window rebuilt in Spanish still keeps the block chosen in the table after a calculation."""

    from ogr_suprablock.core.water.model import ELEVATION, Groundwater, Water

    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        model = window.views.table.model
        window.views.table.view.selectRow(next(r for r in range(model.rowCount()) if model.row_id(r) == 1))
        app.change_language("es")
        qapp().processEvents()
        [new] = app.windows()
        try:
            _water(new, Water(groundwater=Groundwater(ELEVATION, -4.0)))
            assert new.views.state.viewed["wedge"] == 1
            _water(new, Water())
            assert new.views.state.viewed["wedge"] == 1
            assert new.views.all.panes["wedge"].title() == "FS de Cuña: 1.096 (mínimo 0.700)"
        finally:
            set_language("en")


def test_sorting_keeps_the_rows_and_infinity_last():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        table = window.views.table
        table.view.sortByColumn(1, Qt.SortOrder.DescendingOrder)
        fs = [table.model.rows[i]["cells"][1] for i in range(table.model.rowCount())]
        assert fs == sorted(fs, reverse=True)


def test_the_quick_filter_and_clearing_it():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        views = window.views
        low, high = views.table.filters.boxes["fs"]
        high.setText("0.9")
        views.table.filters.apply()
        assert views.table.model.rowCount() == 2 and _visible(window, "filter") == "Filter applied: Quick filter"
        assert window.document.history.undo_name() == "Result filters"
        high.setText("one")
        views.table.filters.apply()
        assert "«one» is not a number" in views.table.filters.error.text()
        views.table.filters.clear_button.click()
        assert views.table.model.rowCount() == 3 and not _visible(window, "filter")


def test_export_the_rows_shown_or_all_to_csv():
    with program() as app, folder() as where:
        window = app.new_project()
        _tutorial_1(window)
        window.views.table.filters.boxes["fs"][1].setText("0.9")
        window.views.table.filters.apply()
        with answers(table_file=lambda w, name: str(where / "shown.csv")):
            window.do_export_table()
        with answers(table_file=lambda w, name: str(where / "all.csv")):
            window.do_export_all()
        shown = list(csv.reader(io.StringIO((where / "shown.csv").read_text(encoding="utf-8-sig"))))
        every = list(csv.reader(io.StringIO((where / "all.csv").read_text(encoding="utf-8-sig"))))
        assert len(shown) == 3 and len(every) == 4 and shown[0][2] == "Wedge Volume (m³)"


def test_the_columns_dialog_chooses_orders_and_is_one_step():
    with program() as app:
        window = app.new_project()
        window.do_table_columns()
        dialog = window.views_dialog
        editor = dialog.editor
        editor.set_checked("height", True)
        editor.set_checked("weight", False)
        assert dialog.apply()
        columns = window.document.project.section("views").columns["wedge"]
        assert "height" in columns and "weight" not in columns
        assert window.document.history.undo_name() == "Table columns"
        assert window.views.table.model.headerData(len(columns) - 1, Qt.Orientation.Horizontal) == "Wedge Height (m)"
        for key in columns:
            editor.set_checked(key, False)
        assert "at least one column" in editor.invalid_reason()
        dialog.reject()


def test_the_editor_of_filters_counts_and_applies():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        window.do_result_filters()
        dialog = window.views_dialog
        editor = dialog.editor
        editor.add_filter()
        assert "Matching blocks: Wedge 2 of 3" in editor.counts.text()
        editor.applied.setCurrentIndex(editor.applied.findData(editor.filters[0]["name"]))
        assert dialog.apply()
        assert window.views.table.model.rowCount() == 2
        assert window.document.project.section("views").applied == editor.filters[0]["name"]
        editor.filters[0]["name"] = ""
        assert "needs a name" in editor.invalid_reason()
        dialog.reject()


# ------------------------------------------------------------ T14: details and legend (RF-17, RF-18)


def test_the_details_filter_by_text_and_the_legend_has_its_parts():
    with program() as app:
        window = app.new_project()
        with three_d(window) as views:
            details = views.tab("wedge").details
            assert details.table.rowCount() > 40
            details.search.setText("area")
            names = details.visible_names()
            assert names and all("area" in n.lower() for n in names)
            legend = views.legend
            legend.selector.setCurrentIndex(legend.selector.findData("toppling"))
            assert not legend.toppling.isHidden() and legend.bolts.isHidden()
            assert [row[1] for row in legend.toppling.rows] == ["St", "To", "Sl"]
            assert "No bolt" in legend.properties.note  # R02-11: the bolts by their property


# ------------------------------------------------------------ T18: the stereonet (RF-19 to RF-21)


def test_the_stereonet_tab_labels_follows_the_row_and_shows_the_limits_when_asked():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        window.do_stereonet()
        views = window.views
        assert views.area.active_key() == "stereonet" and views.area.windows["stereonet"].closable
        data = views.stereonet.widget.data()
        names = {p.key: p.name for p in data.planes}
        assert names["joint_4"] == "Joint 4 - Wedge, Planar" and names["face"] == "Slope Face"
        assert data.plane("joint_1").failed and data.failures_computed
        assert not data.cones
        window.actions_by_key["kinematic_limits"].trigger()
        data = views.stereonet.widget.data()
        assert data.cones and any(line.trace == "radius" for line in data.lines)
        views.area.windows["stereonet"].close()
        qapp().processEvents()
        assert "stereonet" not in views.area.keys() and views.stereonet is None


# ------------------------------------------------------------ T15: layout, copy (RF-9, RF-24)


def test_tile_cascade_reset_save_and_load_the_layout():
    with program() as app:
        window = app.new_project()
        area = window.views.area
        assert not window.actions_by_key["load_layout"].isEnabled()
        window.do_tile_vertically()
        assert area.mode == "vertical"
        geometries = [area.windows[k].geometry() for k in area.keys()]
        assert len({g.x() for g in geometries}) == len(geometries)  # side by side
        window.do_tile_horizontally()
        assert len({area.windows[k].geometry().y() for k in area.keys()}) == len(area.keys())
        window.do_save_layout()
        window.do_cascade()
        assert area.mode == "cascade"
        window.do_load_layout()
        assert area.mode == "horizontal"
        window.do_reset_layout()
        assert area.mode == "tabs"


def test_copy_puts_the_active_view_in_the_clipboard():
    with program() as app:
        window = app.new_project()
        with three_d(window):
            window.views.area.show_key("wedge")
            window.do_copy_view()
            image = QGuiApplication.clipboard().image()
            assert not image.isNull() and image.width() > 300


# ------------------------------------------------------------ T16: the details of the toppling blocks (RF-25)


def test_the_details_of_the_toppling_blocks_open_without_blocking_and_export():
    with program() as app, folder() as where:
        window = app.new_project()
        window.do_toppling_details()
        dialog = window.views.toppling_dialog
        assert dialog.isVisible() and not dialog.isModal() and dialog.model.rowCount() > 1
        assert dialog.model.headerData(0, Qt.Orientation.Horizontal) == "Block"
        with answers(table_file=lambda w, name: str(where / "t.xlsx")):
            dialog.export.click()
        assert (where / "t.xlsx").exists()
        dialog.close()


# ------------------------------------------------------------ T20: the status bar and the language (RF-22)


def test_the_status_bar_has_the_icons_and_the_data_tips_say_more_or_less():
    with program() as app:
        window = app.new_project()
        assert not window.status_slots["wedge_icon"].isHidden() and window.status_slots["wedge_icon"].pixmap() \
            is not None
        views = window.views
        views._view_status("Wedge block 1 · FS 0.989 · V 245.60 m³")
        assert _visible(window, "hover") == "Wedge block 1 · FS 0.989 · V 245.60 m³"
        window.do_data_tips_min()
        views._view_status("Wedge block 1 · FS 0.989 · V 245.60 m³")
        assert _visible(window, "hover") == "Wedge block 1"
        assert window.actions_by_key["data_tips_min"].isChecked()
        window.do_data_tips_none()
        views._view_status("Wedge block 1 · FS 0.989")
        assert not _visible(window, "hover")


def test_a_new_language_keeps_the_block_in_view_and_reads_in_spanish():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        views = window.views
        model = views.table.model
        other = next(r for r in range(model.rowCount()) if model.row_id(r) != model.critical)
        views.table.view.selectRow(other)
        chosen = model.row_id(other)
        app.change_language("es")
        qapp().processEvents()
        [new] = app.windows()
        assert new.views.state.viewed["wedge"] == chosen
        assert new.views.table.title.text() == "Resultados de la cuña"
        assert new.views.area.windows["all"].windowTitle() == "Todos los análisis"
        assert _visible(new, "viewing") == f"Viendo: cuña, bloque {chosen}"
        set_language("en")
