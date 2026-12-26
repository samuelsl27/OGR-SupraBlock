# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The views of one window and what keeps them together (spec 010; plan, «Estado de la vista por ventana»).

The centre of the window: the tabs (``ViewArea``) with «All Analyses», a tab per active failure and the stereonet, and
under them the table of the failure active and the legend. The state of the views (the failure active, the block in
view of each one) belongs to the window, not to the model: it is copied when the window is rebuilt in another language.
Choosing a row draws its block in the views of its failure, its section, its details and the stereonet, and the status
bar says it (RF-11). After every calculation each failure shows the block of least factor of safety among those that
pass the filter, unless the user chose one in the table and it is still there (decision 13; R01-08, RF-2: the block
the program chose is not kept, or the view stays on the critical block of the calculation before).

VTK is imported in a thread once the window is shown (decision 9): until then the views say they are being prepared,
and the table, the sections and the stereonet already work.
"""

from __future__ import annotations

import json
import sys
import threading
from dataclasses import dataclass, field

from PySide6.QtCore import QObject, QPoint, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtWidgets import QScrollArea, QSplitter, QToolButton, QVBoxLayout, QWidget

from ogr_ui.i18n import tr

from ogr_suprablock.api import units as unit_systems
from ogr_suprablock.api.ops import call
from ogr_suprablock.core.messages import ProjectError, Said
from ogr_suprablock.core.project.document import State
from ogr_suprablock.core.support.diagram import BoltDrawing
from ogr_suprablock.core.views import filters as view_filters
from ogr_suprablock.core.views.columns import context, rows, toppling_row_name
from ogr_suprablock.gui.charts.tab import CHART_TAB
from ogr_suprablock.gui.views.analysis_tab import AllAnalyses, AnalysisTab
from ogr_suprablock.gui.views.common import (ALL_EXCLUDED, ANALYSES, BOLT_COLOURS, SENSITIVITY_TAB, analysis_name, fs_title,
                                            is_dry, tab_title)
from ogr_suprablock.gui.views.details import LegendPanel
from ogr_suprablock.gui.views.table import ResultsTable, TopplingDetails, table_menu
from ogr_suprablock.gui.views.workspace import ViewArea

LAYOUT_KEY = "view_layout"
#: load VTK in the background once a window is shown (decision 9); the tests of the window turn it off and load it
#: when they need it (``ensure_loaded``), so that no import runs under the cleaning of the runner (rule 5)
BACKGROUND = True
_VIEW3D = "ogr_coreblock.ui.view3d"


@dataclass
class ViewState:
    """What the views show, kept by the window (RF-3, RF-11)."""

    active: str = "wedge"
    viewed: dict = field(default_factory=dict)  # failure → id of the row in view
    sections: dict = field(default_factory=dict)  # failure → the 2D section shown
    signatures: dict = field(default_factory=dict)  # failure → (id, joints) of the row in view
    chosen: set = field(default_factory=set)  # the failures whose block in view the user chose in the table (R01-08)
    stereonet: bool = False
    charts: dict = field(default_factory=dict)  # failure → the result of its sensitivity analysis shown (spec 011)
    plots: dict = field(default_factory=dict)  # key of a chart tab → what it asks and its options (spec 014)
    sensitivity_options: dict = field(default_factory=dict)  # failure → the options of its sensitivity chart (014)
    chart_panel: bool = True  # the panel of the options of the charts shown (spec 014, RF-2)


class ViewsController(QObject):
    def __init__(self, window) -> None:
        super().__init__(window)
        self.window = window
        self.state = ViewState()
        self.loaded = False
        self._loader: threading.Thread | None = None
        self._poll = QTimer(self)
        self._poll.setInterval(50)
        self._poll.timeout.connect(self._check_loaded)
        self.area = ViewArea()
        self.all = AllAnalyses()
        self.tabs: dict[str, AnalysisTab] = {}
        self.stereonet = None
        #: failure → the tab of the chart of its sensitivity analysis (spec 011)
        self.charts: dict = {}
        #: key → the tab of a chart of the results (spec 014)
        self.plots: dict = {}
        self.toppling_dialog: TopplingDetails | None = None
        self.table = ResultsTable()
        self.legend = LegendPanel()
        self.legend_toggle = QToolButton()
        self.legend_toggle.setCheckable(True)
        self.legend_toggle.setObjectName("legend_toggle")
        self.legend_toggle.toggled.connect(self._toggle_legend)
        self.legend.hide()
        legend_box = QWidget()
        side = QVBoxLayout(legend_box)
        side.setContentsMargins(0, 0, 0, 0)
        side.addWidget(self.legend_toggle, 0, Qt.AlignmentFlag.AlignTop)
        self.legend_scroll = QScrollArea()
        self.legend_scroll.setWidgetResizable(True)
        self.legend_scroll.setMinimumWidth(240)
        self.legend_scroll.setWidget(self.legend)
        self.legend_scroll.hide()
        side.addWidget(self.legend_scroll, 1)
        self.bottom = QSplitter(Qt.Orientation.Horizontal)
        self.bottom.addWidget(self.table)
        self.bottom.addWidget(legend_box)
        self.bottom.setStretchFactor(0, 4)
        self.central = QSplitter(Qt.Orientation.Vertical)
        self.central.setObjectName("views_centre")
        self.central.addWidget(self.area)
        self.central.addWidget(self.bottom)
        self.central.setStretchFactor(0, 3)
        self.central.setStretchFactor(1, 2)
        self.area.add("all", self.all, tab_title("all"))
        self.area.activated.connect(self._tab_activated)
        self.area.closed.connect(self._tab_closed)
        self.table.chosen.connect(lambda block_id: self.choose(self.state.active, block_id))
        self.table.excluded_toggled.connect(self._show_excluded)
        self.table.context_requested.connect(self._table_menu)
        self.table.filters.applied.connect(self._quick_filter)
        self.table.filters.cleared.connect(lambda: self.window.do_clear_filter())
        self._data: dict = {}
        self._kept: dict = {}
        #: failure → its probabilistic result, while it shows the block of the means (spec 012, RF-16)
        self.mean_mode: set = set()
        self._probabilistic: dict = {}
        self._stale_tabs: set = set()
        self._hover = ""
        self.retranslate()

    # ------------------------------------------------------------ VTK in the background (decision 9)

    def schedule_loading(self, delay_ms: int) -> None:
        """Load VTK ``delay_ms`` after now (the window is shown), unless the background loading is off."""

        if BACKGROUND:
            QTimer.singleShot(delay_ms, self, self.start_loading)

    def start_loading(self) -> None:
        if self.loaded or self._loader is not None or not BACKGROUND or not self.alive():
            return
        if _VIEW3D in sys.modules:
            self._attach()
            return

        def load():
            try:
                __import__(_VIEW3D)
            except Exception:  # noqa: BLE001 (the view says it cannot draw; the rest goes on)
                pass

        # a daemon: closing the program at once does not wait for VTK (the tests do not load it in the background)
        self._loader = threading.Thread(target=load, name="load-vtk", daemon=True)
        self._loader.start()
        self._poll.start()

    def _check_loaded(self) -> None:
        if self._loader is not None and not self._loader.is_alive():
            self._poll.stop()
            if self.alive():
                self._attach()

    def ensure_loaded(self) -> None:
        """Load VTK now and put the 3D views in place (a test, or a copy to the clipboard)."""

        if self.loaded:
            return
        if self._loader is not None:
            self._loader.join()
            self._poll.stop()
        self._attach()

    def _attach(self) -> None:
        if not self.alive():
            return
        try:
            __import__(_VIEW3D)
        except Exception:  # noqa: BLE001
            return
        self.loaded = True
        for pane in self.panes():
            self._attach_pane(pane)
        self.refresh()

    def _attach_pane(self, pane) -> None:
        pane.attach_view()  # a click on its canvas makes it active through the pane (RF-3)

    def panes(self) -> list:
        return list(self.all.panes.values()) + [t.pane for t in self.tabs.values()]

    # ------------------------------------------------------------ what there is

    def document(self):
        return self.window.document

    def views(self):
        return self.document().project.section("views")

    def analyses(self) -> list[str]:
        """The failures of the views that are registered and active (RF-1)."""

        states = self.document().states()
        return [a for a in ANALYSES if a in states and states[a] is not State.DISABLED]

    def current(self, analysis: str):
        document = self.document()
        if document.state_of(analysis) is not State.CURRENT:
            return None
        result = document.results.get(analysis)
        return result.data if result is not None else None

    def write(self, value, quantity: str) -> str:
        project = self.document().project
        from ogr_coreblock.units.display import Decimals

        decimals = Decimals(**dict(self.views().display["decimals"]))
        return unit_systems.write(value, quantity, project.units, decimals)

    def kept_rows(self, analysis: str) -> list:
        """The rows of ``analysis`` that pass the filter applied (RF-14)."""

        return self._kept.get(analysis, [])

    def viewed_row(self, analysis: str):
        block_id = self.state.viewed.get(analysis)
        return next((r for r in self.kept_rows(analysis) if r.get("id") == block_id), None)

    # ------------------------------------------------------------ refreshing

    def alive(self) -> bool:
        """The window still shows an open project (a timer or a calculation may finish after it is closed)."""

        from shiboken6 import isValid

        return isValid(self.area) and isValid(self.window) and \
            self.window.project_id in self.window.app.workspace.documents

    def refresh(self) -> None:
        """Everything again: the tabs, the block in view of each failure, the table, the legend, the stereonet."""

        if not self.alive():
            return
        document = self.document()
        project = document.project
        views = self.views()
        active = self.analyses()
        shown = self.area.active_key()
        self._building = True
        for pane in self.all.set_analyses(active):
            self._connect_pane(pane)
            if self.loaded:
                self._attach_pane(pane)
        for analysis in list(self.tabs):
            if analysis not in active:
                if self.tabs[analysis].section.drawing is not None:
                    self.tabs[analysis].section.stop_drawing(quiet=True)  # review R01-18, RF-2
                self.area.remove(analysis)
                self.tabs.pop(analysis)
        for analysis in active:
            if analysis not in self.tabs:
                tab = AnalysisTab(analysis)
                self._connect_pane(tab.pane)
                tab.section.status.connect(self._section_status)
                tab.section.surface_drawn.connect(self.window.surface_drawn)
                tab.section.table_requested.connect(self.window.open_surface_table)
                tab.section.drawing_finished.connect(self.window.refresh_actions)
                tab.details.bolts_menu_requested.connect(self._bolts_menu)  # R02-12
                tab.show_section(self.state.sections.get(analysis, True))
                self.tabs[analysis] = tab
                self.area.add(analysis, tab, tab_title(analysis))
                if self.loaded:
                    self._attach_pane(tab.pane)
        self._building = False
        if shown is None or shown not in self.area.windows:
            shown = "all"
        if self.area.active_key() != shown:
            self.area.show_key(shown)
        if self.state.active not in active and active:
            self.state.active = active[0]
        ctx = context(project) if "slope" in project.sections else {}
        selected = view_filters_active(views)
        self._data, self._kept, self._probabilistic = {}, {}, {}
        for analysis in active:
            data = self.current(analysis)
            if data is not None and "probabilistic" in data:  # spec 012, RF-16
                self._probabilistic[analysis] = data
                if analysis in self.mean_mode:
                    data = data["probabilistic"]["mean"]
            else:
                self.mean_mode.discard(analysis)
            self._data[analysis] = data
            self._kept[analysis] = view_filters.passing(selected, analysis, data, ctx) if data else []
            kept = self._kept[analysis]
            # R01-08, RF-2: only a block chosen in the table stays while it exists; else the critical one is seen
            if analysis not in self.state.chosen or \
                    not any(signature(r) == self.state.signatures.get(analysis) for r in kept):
                self.state.chosen.discard(analysis)
                lowest = least(kept)
                self.state.viewed[analysis] = lowest["id"] if lowest is not None else None
                self.state.signatures[analysis] = signature(lowest)
        for analysis in active:
            self._show(analysis)
        for analysis, pane in self.all.panes.items():
            pane.set_active(analysis == self.state.active)
        self._show_table()
        self._show_stereonet()
        self._show_charts()
        self._show_plots()
        self._show_status()
        self.retranslate()

    def _connect_pane(self, pane) -> None:
        pane.activated.connect(self.activate)
        pane.opened.connect(self.open_or_back)
        pane.bolt_opened.connect(self.window.edit_bolt)  # R02-17, RF-3
        pane.status.connect(self._view_status)
        pane.look_chosen.connect(self._view3d_look)

    def _view3d_look(self, chosen: dict) -> None:
        """R02-28, RF-3: what the menu of a 3D view changes is kept in the project, and the other views follow it."""

        self.window.run_views("display_options_set", display={"view3d": chosen})

    def _message(self, analysis: str) -> str:
        """Why a failure draws no block (RF-8, RF-15)."""

        document = self.document()
        state = document.state_of(analysis)
        if state is State.FAILED:
            return document.results[analysis].error.render(tr)
        if state in (State.STALE, State.MISSING):
            return tr("Results not computed")
        data = self._data.get(analysis)
        if data is None:
            return ""
        if not rows(analysis, data):
            reason = data.get("reason")
            if reason and reason.get("code") in ALL_EXCLUDED:  # spec 015, RF-5 (R01-12): not «no block is formed»
                return Said(reason["code"], reason.get("fields", {})).render(tr)
            text = tr("No block is formed")
            return f"{text}: {Said(reason['code'], reason.get('fields', {})).render(tr)}" if reason else text
        if not self.kept_rows(analysis):
            return tr("All blocks are filtered out")
        return ""

    def _title(self, analysis: str) -> str:
        """The title of the views of ``analysis``: its least factor, and that of the block drawn when it is another
        (R01-08, RF-1)."""

        data = self._data.get(analysis)
        display = self.views().display
        decimals = int(display["decimals"]["safety_factor"])
        row = self.viewed_row(analysis)
        if analysis in self.mean_mode and data:  # spec 012, RF-16: the block of the means
            return tr("{title} (mean block)").format(title=fs_title(analysis, data, decimals=decimals, row=row))
        percent = bool(display.get("results", {}).get("probability_percent", False))
        return fs_title(analysis, data, decimals=decimals, percent=percent, row=row) if data else \
            analysis_name(analysis)

    def project_for(self, analysis: str, row):
        """The model a row is drawn with: that of its sample in a probabilistic result (spec 012, RF-16), else the
        project."""

        project = self.document().project
        data = self._probabilistic.get(analysis)
        if row is None or data is None or analysis in self.mean_mode or "sample" not in row:
            return project
        from ogr_suprablock.core.probabilistic.run import sample_model

        return sample_model(project, data, row["sample"])

    def whole_row(self, analysis: str, row):
        """``row`` with what it does not keep: the blocks of a sampled toppling joint (spec 012, decision 1)."""

        data = self._probabilistic.get(analysis)
        if row is None or data is None or analysis in self.mean_mode:
            return row
        from ogr_suprablock.core.probabilistic.run import full_row

        return full_row(self.document().project, data, analysis, row)

    def _footer(self, analysis: str, row) -> str:
        if row is None:
            return ""
        if analysis == "toppling":  # review R01-27, RF-1: the joint by its number, not by its row
            return toppling_row_name(row, context(self.document().project)).shown(tr)
        return tr("Block {id}").format(id=row["id"])

    def _tip(self, analysis: str, row) -> str:
        if row is None:
            return ""
        mode = self.views().display["data_tips"]
        if analysis == "toppling":  # review R01-27, RF-1: a row of the toppling is a joint
            where = context(self.document().project)
            if where["several_sets"]:  # review R02-21, RF-1: by its set and its number in it
                name = tr("{analysis}, {joint}").format(analysis=analysis_name(analysis),
                                                        joint=toppling_row_name(row, where).shown(tr))
            else:
                name = tr("{analysis} joint {joint} (ID {id})").format(analysis=analysis_name(analysis),
                                                                        joint=row["joint"], id=row["id"])
        else:
            name = tr("{analysis} block {id}").format(analysis=analysis_name(analysis), id=row["id"])
        if mode != "max":
            return name
        parts = [name, tr("FS {fs}").format(fs=self.write(row["fs"], "safety_factor"))
                 if row.get("fs") is not None else ""]
        if row.get("volume") is not None:
            parts.append(tr("V {volume}").format(volume=self.write(row["volume"], "volume")))
        if row.get("weight") is not None:
            parts.append(tr("W {weight}").format(weight=self.write(row["weight"], "weight")))
        return " · ".join(p for p in parts if p)

    def tab(self, analysis: str) -> AnalysisTab:
        """The tab of ``analysis`` with its section and its details up to date, shown or not."""

        if analysis in self._stale_tabs:
            self._show(analysis, force=True)
        return self.tabs[analysis]

    def _show(self, analysis: str, force: bool = False) -> None:
        """The views, the section and the details of one failure (those of a tab not shown, when it is shown)."""

        views = self.views()
        row = self.whole_row(analysis, self.viewed_row(analysis))
        project = self.project_for(analysis, row)
        title = self._title(analysis)
        message = self._message(analysis)
        footer = self._footer(analysis, row)
        data3d = None
        solid = None
        tab = self.tabs.get(analysis)
        update_tab = tab is not None and (force or self.area.active_key() == analysis)
        if row is not None and analysis in ("wedge", "planar") and (self.loaded or update_tab):
            from ogr_suprablock.core.views import geometry

            try:
                solid = geometry.wedge_polyhedron(project, row) if analysis == "wedge" else \
                    geometry.planar_polyhedron(project, row)
            except Exception:  # noqa: BLE001 (a fake analysis of a test)
                solid = None
        if self.loaded:
            from ogr_suprablock.gui.views import scene

            try:
                data3d = scene.build(project, analysis, row, views, title, self._tip(analysis, row), solid)
            except Exception:  # noqa: BLE001 (a fake analysis of a test, a slope that makes none)
                data3d = scene.build(project, analysis, None, views, title)
        targets = [p for p in (self.all.panes.get(analysis), self.tabs[analysis].pane if analysis in self.tabs
                               else None) if p is not None]
        for pane in targets:
            pane.set_data(data3d, title, footer, message)
            pane.set_look(views.display["view3d"])
        if tab is None:
            return
        if not update_tab:
            self._stale_tabs.add(analysis)  # its section and its details when it is shown (spec 001, «Rendimiento»)
            return
        self._stale_tabs.discard(analysis)
        tab.section.set_section(self.section_of(analysis, row, solid, project), views.display, self.write,
                                BoltDrawing(project))
        details = None
        if row is not None and analysis not in self.mean_mode:
            try:
                details = call(self.window.app.workspace, "result_details", project_id=self.window.project_id,
                               analysis=analysis, block_id=row["id"], translate=tr)
            except ProjectError:
                details = None
        tab.details.set_details(details, title + (f" — {footer}" if footer else ""))
        tab.details.set_bolts(self.bolts_table(analysis, row, details))

    def bolts_table(self, analysis: str, row, details=None):
        """The bolts of the block in view of a wedge or a planar failure (R02-12, RF-1), None when its result was
        computed without bolts (its details have no number of bolts) or the failure is the toppling."""

        if row is None or analysis not in ("wedge", "planar") or details is None or \
                not any(i["key"] == "bolt_count" for i in details["items"]):
            return None
        try:
            return call(self.window.app.workspace, "block_bolts", project_id=self.window.project_id,
                        analysis=analysis, block_id=row["id"], translate=tr)
        except ProjectError:
            return None

    def section_of(self, analysis: str, row, solid=None, project=None):
        from ogr_suprablock.core.views import section2d

        project = project if project is not None else self.document().project
        try:
            if row is None:
                return section2d.slope_section(project)
            if analysis == "toppling":
                return section2d.toppling_section(project, row)
            return section2d.block_section(project, analysis, row, solid)
        except Exception:  # noqa: BLE001 (a fake analysis of a test)
            return section2d.slope_section(project)

    def _show_table(self) -> None:
        analysis = self.state.active
        views = self.views()
        selection = views.display["colours"]["selection"]
        table = None
        message = ""
        if analysis in self._data and self._data[analysis] is not None:
            try:
                table = call(self.window.app.workspace, "results_table", project_id=self.window.project_id,
                             analysis=analysis, translate=tr, excluded=self.table.show_excluded.isChecked())
            except ProjectError as error:
                message = error.said.render(tr)
        elif analysis in self._data:
            message = self._message(analysis)
        viewed = None if analysis in self.mean_mode else self.state.viewed.get(analysis)
        self.table.set_table(table, viewed, selection, message)
        if table is None:
            self.table.title.setText(tr("{analysis}: no table").format(analysis=analysis_name(analysis))
                                     if analysis in ANALYSES else "")
        units = self.document().project.units
        from ogr_coreblock.units import Quantity

        system = unit_systems.system(units)
        self.table.filters.set_units("", system.symbol(Quantity.VOLUME), system.symbol(Quantity.WEIGHT),
                                     toppling=analysis == "toppling")
        quick = views.quick
        if quick is not None:
            from ogr_coreblock.units.convert import from_internal

            def shown(pair, q):
                return tuple(None if v is None else float(from_internal(v, q, system)) for v in pair)

            self.table.filters.show_values({"fs": quick.fs, "volume": shown(quick.volume, Quantity.VOLUME),
                                            "weight": shown(quick.weight, Quantity.WEIGHT)})
        self._show_legend()

    def _show_excluded(self, _shown: bool) -> None:
        """«Show the blocks excluded by the mode filter» (spec 015, RF-4): the table again."""

        self._show_table()

    def _show_legend(self) -> None:
        views = self.views()
        project = self.document().project
        viewed = self.viewed_row("toppling")
        toppling = bool(viewed)
        flexure = bool(viewed) and viewed.get("model") == "block_flexure"  # spec 018, RF-12
        row = self.viewed_row(self.state.active) if self.state.active in ANALYSES else None
        drawing = BoltDrawing(project)
        bolts = [(drawing.colour(key, BOLT_COLOURS[""]), name)
                 for key, name in self._bolt_properties(project, self.whole_row(self.state.active, row))]
        water = None
        pane = self.tabs.get(self.state.active).pane if self.state.active in self.tabs else None
        data = pane.data() if pane is not None else None
        if data is not None and getattr(data, "fields", ()):
            item = data.fields[0]
            water = (item.settings, item.title)
        self.legend.set_legend(views.display, toppling, bolts, water, is_dry(project), flexure)

    def _bolt_properties(self, project, row) -> list[tuple[str, str]]:
        """The properties of the bolts drawn with ``row``, by their key and name, in the order of the project (R02-11,
        RF-2b)."""

        if row is None:
            return []
        used = {b.get("property") for b in (row.get("support") or {}).get("bolts") or ()}
        sources = {b.get("source") for block in row.get("blocks") or () for b in block.get("bolt_forces", ())}
        support = project.section("support")
        for source in sources:
            kind, _, number = str(source).partition(":")
            items = support.patterns if kind == "pattern" else support.spot_bolts
            if number.isdigit() and 0 < int(number) <= len(items):
                used.add(items[int(number) - 1].property)
        return [(p.key, p.name) for p in support.bolt_properties if p.key in used]

    def refresh_stereonet(self) -> None:
        """The stereonet given again (review R01-24, RF-3: its colours depend on the theme, which may have changed)."""

        self._show_stereonet()

    def _show_stereonet(self) -> None:
        if self.stereonet is None:
            return
        from ogr_suprablock.core.views.stereo import stereo_data

        project = self.document().project
        viewed = {a: self.viewed_row(a) for a in self._data if self.viewed_row(a) is not None}
        found = stereo_data(project, {a: d for a, d in self._data.items()}, view_filters_active(self.views()),
                            viewed, context(project))
        self.stereonet.set_stereo(found, self.views().display)

    def _show_status(self) -> None:
        window = self.window
        analysis = self.state.active
        block_id = self.state.viewed.get(analysis)
        viewing = window.status_slot("viewing")
        row = self.viewed_row(analysis) if analysis == "toppling" else None
        if analysis in ANALYSES and block_id is not None and (analysis != "toppling" or row is not None):
            name = analysis_name(analysis).lower()
            if row is not None:  # review R01-27, RF-1: the joint by its number, with the ID of its row
                where = context(self.document().project)
                if where["several_sets"]:  # review R02-21, RF-1
                    text = tr("Viewing: {analysis}, {joint}").format(analysis=name,
                                                                     joint=toppling_row_name(row, where).shown(tr))
                else:
                    text = tr("Viewing: {analysis} joint {joint} (ID {id})").format(analysis=name,
                                                                                   joint=row["joint"], id=block_id)
            else:
                text = tr("Viewing: {analysis} block {id}").format(analysis=name, id=block_id)
            viewing.setText(text)
            viewing.setVisible(True)
        else:
            viewing.setVisible(False)
        slot = window.status_slot("filter")
        selected = view_filters_active(self.views())
        if selected is not None:
            name = tr(selected.name) if isinstance(selected, view_filters.QuickFilter) else selected.name
            slot.setText(tr("Filter applied: {name}").format(name=name))
            slot.setVisible(True)
        else:
            slot.setVisible(False)
        hover = window.status_slot("hover")
        hover.setVisible(self._hover_shown())

    # ------------------------------------------------------------ the user

    def activate(self, analysis: str) -> None:
        """A click on a view: its failure is the active one; the table shows it (RF-3)."""

        if analysis not in ANALYSES:
            return
        self.state.active = analysis
        for key, pane in self.all.panes.items():
            pane.set_active(key == analysis)
        self._show_table()
        self._show_status()
        self.window.refresh_actions()

    def open_or_back(self, analysis: str) -> None:
        """A double click: from «All Analyses» to the tab of the failure; in that tab, back (RF-3)."""

        if self.area.active_key() == analysis:
            self.area.show_key("all")
        else:
            self.activate(analysis)
            self.area.show_key(analysis)

    def choose(self, analysis: str, block_id, on_purpose: bool = True) -> None:
        """A row chosen: its block in the views of its failure, its section, its details, the stereonet (RF-11).
        ``on_purpose``: chosen by the user in the table, it stays after a calculation while it exists (R01-08, RF-2);
        else the view follows the critical block."""

        if analysis in self.mean_mode and block_id is not None:  # spec 012: a sampled row leaves the mean block
            self.mean_mode.discard(analysis)
            self.state.viewed[analysis] = None
            self.refresh()
        if block_id is None or not any(r.get("id") == block_id for r in self.kept_rows(analysis)):
            return
        if on_purpose:
            self.state.chosen.add(analysis)
        else:
            self.state.chosen.discard(analysis)
        if self.state.viewed.get(analysis) == block_id:
            return
        self.state.viewed[analysis] = block_id
        self.state.signatures[analysis] = signature(next(r for r in self.kept_rows(analysis) if r.get("id") == block_id))
        self._show(analysis)
        self.table.set_viewed(block_id)
        self._show_stereonet()
        self._show_status()
        self._show_legend()

    def show_mean(self) -> None:
        """«Show Mean FS Block» (spec 012, RF-16): the block of least FS of the deterministic model of the means."""

        analysis = self.state.active
        if analysis not in self._probabilistic:
            return
        self.mean_mode.add(analysis)
        self.state.viewed[analysis] = None
        self.state.signatures[analysis] = None
        self.state.chosen.discard(analysis)  # R01-08, RF-2: the program chooses again
        self.refresh()

    def show_minimum(self) -> None:
        """«Show Minimum FS Block» (RF-12): the least FS of the rows that pass the filter (and, in a probabilistic
        analysis, of the samples again after the mean block, spec 012)."""

        if self.state.active in self.mean_mode:
            self.mean_mode.discard(self.state.active)
            self.state.viewed[self.state.active] = None
            self.state.signatures[self.state.active] = None
            self.refresh()
        lowest = least(self.kept_rows(self.state.active))
        if lowest is not None:
            self.choose(self.state.active, lowest["id"], on_purpose=False)  # R01-08, RF-2: it follows the critical

    def _tab_activated(self, key: str) -> None:
        if getattr(self, "_building", False) or self.window.closing_quietly or \
                self.window.project_id not in self.window.app.workspace.documents:
            return
        if key in ANALYSES:
            if key in self._stale_tabs:
                self._show(key)
            self.activate(key)
        self.window.refresh_actions()

    def _tab_closed(self, key: str) -> None:
        if key == "stereonet":
            self.stereonet = None
            self.state.stereonet = False
        if key.startswith(SENSITIVITY_TAB):
            analysis = key[len(SENSITIVITY_TAB):]
            self.charts.pop(analysis, None)
            self.state.charts.pop(analysis, None)
        if key.startswith(CHART_TAB):
            self.plots.pop(key, None)
            self.state.plots.pop(key, None)
        self.window.refresh_actions()

    def active_tab(self):
        key = self.area.active_key()
        return self.tabs.get(key) if key in ANALYSES else None

    def toggle_section(self, shown: bool) -> None:
        tab = self.active_tab()
        if tab is not None:
            tab.show_section(shown)
            self.state.sections[tab.analysis] = shown

    def reset_translation(self, every: bool) -> None:
        """RF-7: the block back in place in the active view, or in every view."""

        if every:
            for pane in self.panes():
                pane.reset_translation()
            return
        key = self.area.active_key()
        if key == "all":
            pane = self.all.panes.get(self.state.active)
            if pane is not None:
                pane.reset_translation()
        elif key in self.tabs:
            self.tabs[key].pane.reset_translation()

    def open_stereonet(self) -> None:
        """RF-19: the stereonet as a closable tab."""

        if self.stereonet is None:
            from ogr_suprablock.gui.views.stereonet_tab import StereonetTab

            self.stereonet = StereonetTab()
            self.stereonet.widget.status_text.connect(self._view_status)
            self.stereonet.widget.options_changed.connect(self._stereonet_options)
            self.area.add("stereonet", self.stereonet, tab_title("stereonet"), closable=True)
            self.state.stereonet = True
            self._show_stereonet()
        self.area.show_key("stereonet")

    def _stereonet_options(self, options) -> None:
        self.window.run_views("display_options_set",
                              display={"stereonet": {**dict(self.views().display["stereonet"]),
                                                     "options": options.to_dict()}})

    def open_tab(self, key: str) -> None:
        if key == "stereonet":
            self.open_stereonet()

    # ------------------------------------------------------------ the charts of the sensitivity analyses (spec 011)

    def open_sensitivity(self, result: dict) -> None:
        """RF-8: the chart of ``result`` (what ``sensitivity_run`` gave) in the closable tab of its failure; a new one of
        the same failure takes its place."""

        from ogr_suprablock.gui.sensitivity.chart import SensitivityTab

        analysis = result["analysis"]
        key = SENSITIVITY_TAB + analysis
        tab = self.charts.get(analysis)
        if tab is None:
            tab = SensitivityTab(analysis, self.window.chart_actions())
            tab.chart.status.connect(self._view_status)
            if analysis in self.state.sensitivity_options:  # spec 014, RF-17: its options, after a new language
                tab.set_options(self.state.sensitivity_options[analysis])
            tab.panel.changed.connect(lambda found, analysis=analysis: self.state.sensitivity_options.__setitem__(
                analysis, found))
            tab.show_panel(self.state.chart_panel)
            self.charts[analysis] = tab
            self.area.add(key, tab, tab_title(key), closable=True)
        self.state.charts[analysis] = result
        self._show_chart(analysis)
        self.area.show_key(key)

    def chart_data(self, result: dict):
        """What the chart of ``result`` draws, in the units of the project and the language of the window (RF-8 to
        RF-11): the values converted, the names written again, out of date if the model has changed."""

        from ogr_suprablock.api.ops.sensitivity import block_title, shown, titles, unit_symbol
        from ogr_suprablock.core.messages import Term
        from ogr_suprablock.core.project.fingerprint import model_fingerprint
        from ogr_suprablock.gui.sensitivity.chart import ChartData, Curve

        project = self.document().project
        units = project.units
        curves = []
        for found in result["curves"]:
            quantity, power = found["quantity"], found.get("power", 1.0)

            def convert(value, quantity=quantity, power=power):
                return shown(value, quantity, units, power)

            name = found["name"]
            fields = {k: Term(v) if k in name.get("terms", ()) else v for k, v in name["fields"].items()}
            label = Said(name["code"], fields).render(tr)
            lowest = found.get("minimum")  # review R01-35, RF-3 (a sweep of before has none)
            curves.append(Curve(label, unit_symbol(units, quantity, power), [convert(v) for v in found["values"]],
                                list(found["fs"]), list(found["states"]),
                                [convert(low) for low, high in found["stretches"] if low == high],
                                convert(found["from"]), convert(found["to"]),
                                None if lowest is None else (convert(lowest["value"]), float(lowest["fs"])),
                                # R02-24, RF-3: along the design factor of safety, from the lowest value to the highest
                                [tuple(sorted((convert(low), convert(high)))) for low, high in found["stretches"]
                                 if low != high]))
        analysis = result["analysis"]
        name = analysis_name(analysis)
        title, swapped = titles(curves[0].label if len(curves) == 1 else None, name, tr)
        subtitle = block_title(analysis, {"id": result["block_id"], **result["block"]}, tr)
        return ChartData(title, subtitle, curves, float(result["design_fs"]),
                         int(self.views().display["decimals"]["chart"]),
                         result["model_fingerprint"] != model_fingerprint(project), swapped)

    def _show_chart(self, analysis: str) -> None:
        tab = self.charts.get(analysis)
        result = self.state.charts.get(analysis)
        if tab is not None and result is not None:
            tab.set_result(result, self.chart_data(result))

    def _show_charts(self) -> None:
        for analysis in list(self.charts):
            self._show_chart(analysis)

    def active_chart(self):
        """The tab of the chart in view (of a sensitivity analysis or of the results), or None."""

        key = self.area.active_key() or ""
        if key.startswith(SENSITIVITY_TAB):
            return self.charts.get(key[len(SENSITIVITY_TAB):])
        return self.plots.get(key) if key.startswith(CHART_TAB) else None

    def close_chart(self) -> None:
        tab = self.active_chart()
        if tab is not None:
            key = tab.key if hasattr(tab, "key") else SENSITIVITY_TAB + tab.analysis
            self.area.windows[key].close()

    # ------------------------------------------------------------ the charts of the results (spec 014)

    def compute_plot(self, kind: str, request: dict) -> dict:
        """What the API gives for the chart ``kind`` asked by ``request`` (raises ``ProjectError`` when it cannot)."""

        from ogr_suprablock.gui.charts.tab import OPERATIONS

        return call(self.window.app.workspace, OPERATIONS[kind], project_id=self.window.project_id, **request,
                    translate=tr)

    def open_plot(self, kind: str, request: dict, options=None) -> None:
        """RF-1: the chart ``kind`` of ``request`` in the closable tab of its kind and failure; a new one of the same
        kind and failure takes its place (decision 10). Raises ``ProjectError`` when the API refuses it, and then
        nothing opens."""

        from ogr_suprablock.gui.charts.tab import ChartTab, chart_key

        result = self.compute_plot(kind, request)
        analysis = request["analysis"]
        key = chart_key(kind, analysis)
        tab = self.plots.get(key)
        if tab is None:
            kept = self.state.plots.get(key, {}).get("options") if options is None else options
            tab = ChartTab(kind, analysis, self.window.chart_actions(), kept)
            self._add_plot(tab)
        tab.set_result(result["request"], result)
        self.state.plots[key] = {"kind": kind, "request": result["request"], "options": tab.options}
        self.area.show_key(key)

    def _add_plot(self, tab) -> None:
        """A new tab of a chart in the area, connected."""

        tab.chart.status.connect(self._view_status)
        tab.chart.picked.connect(lambda block_id, tab=tab: self._pick(tab, block_id))
        tab.panel.changed.connect(lambda found, key=tab.key: self._plot_options(key, found))
        tab.show_panel(self.state.chart_panel)
        self.plots[tab.key] = tab
        self.area.add(tab.key, tab, tab_title(tab.key), closable=True)

    def _pick(self, tab, block_id) -> None:
        """R02-20: a double click on a chart shows its block as its row of the table does (RF-3), in the tab of its
        failure, where its section and its details are. A chart out of date may name other blocks: none (RF-5)."""

        if tab.stale:
            self.window.statusBar().showMessage(tr("The chart is out of date ({reason}): it cannot show a block").format(
                reason=tab.reason), 8000)
            return
        if block_id is None:
            self.window.statusBar().showMessage(tr("No block of the chart is in view"), 8000)
            return
        self.activate(tab.analysis)
        self.choose(tab.analysis, block_id)
        self.area.show_key(tab.analysis)
        self.tabs[tab.analysis].show_details(True)

    def _plot_options(self, key: str, options) -> None:
        if key in self.state.plots:
            self.state.plots[key]["options"] = options

    def _show_plots(self) -> None:
        """Each chart open asked again with the results of the model; one that cannot be keeps the last one and says
        why (casos límite)."""

        for key, tab in list(self.plots.items()):
            try:
                result = self.compute_plot(tab.kind, tab.request)
            except ProjectError as error:
                tab.set_stale(error.said.render(tr))
                continue
            tab.set_result(result["request"], result)

    def show_chart_panels(self, shown: bool) -> None:
        """RF-2: «Chart Options» shows or hides the panel of every chart."""

        self.state.chart_panel = bool(shown)
        for tab in list(self.plots.values()) + list(self.charts.values()):
            tab.show_panel(shown)

    def start_phreatic(self) -> bool:
        """RF-26: draw the phreatic surface on the section of the tab in view; from «All Analyses», the tab of the
        active failure is opened first (B6)."""

        tab = self.active_tab()
        if tab is None:
            analysis = self.state.active if self.state.active in self.tabs else next(iter(self.tabs), None)
            if analysis is None:
                return False
            self.area.show_key(analysis)
            tab = self.tabs[analysis]
        tab.show_section(True)
        self.state.sections[tab.analysis] = True
        tab.section.start_drawing()
        return True

    def drawing(self) -> bool:
        return any(t.section.drawing is not None for t in self.tabs.values())

    # ------------------------------------------------------------ status bar (RF-22)

    def _view_status(self, text: str) -> None:
        mode = self.views().display["data_tips"]
        if mode == "none":
            text = ""
        elif mode == "min":
            text = text.split(" · ")[0].split("\n")[0]
        self._hover = text
        slot = self.window.status_slot("hover")
        slot.setText(text)
        slot.setVisible(bool(text))

    def _section_status(self, text: str) -> None:
        self._hover = text
        slot = self.window.status_slot("hover")
        slot.setText(text)
        slot.setVisible(self._hover_shown())

    def _hover_shown(self) -> bool:
        """What is under the pointer is shown unless the data tips are off; while the phreatic surface is drawn, always:
        it says how to finish (review R01-18, RF-2)."""

        return bool(self._hover) and (self.views().display["data_tips"] != "none" or self.drawing())

    # ------------------------------------------------------------ table

    def _table_menu(self, where: QPoint) -> None:
        actions = self.window.actions_by_key
        menu = table_menu(self.table, [actions["show_min_fs"], None, actions["table_columns"],
                                       actions["result_filters"], actions["clear_filter"], None,
                                       actions["export_table"], actions["export_all"],
                                       actions["export_all_columns"]])
        menu.popup(where)

    def _bolts_menu(self, where: QPoint) -> None:
        """R02-12, RF-4: the context menu of the table of the bolts of a block, with the order of the menu."""

        menu = table_menu(self.area, [self.window.actions_by_key["export_block_bolts"]])
        menu.popup(where)

    def _quick_filter(self, values: dict) -> None:
        from ogr_coreblock.units import Quantity
        from ogr_coreblock.units.convert import to_internal

        system = unit_systems.system(self.document().project.units)

        def internal(pair, q):
            return [None if v is None else float(to_internal(v, q, system)) for v in pair]

        self.window.run_views("quick_filter_apply", fs=list(values["fs"]),
                              volume=internal(values["volume"], Quantity.VOLUME),
                              weight=internal(values["weight"], Quantity.WEIGHT))

    def _toggle_legend(self, shown: bool) -> None:
        self.legend.setVisible(shown)
        self.legend_scroll.setVisible(shown)
        self.retranslate()

    # ------------------------------------------------------------ the details of the toppling blocks (RF-25)

    def toppling_table(self):
        block_id = self.state.viewed.get("toppling")
        return call(self.window.app.workspace, "toppling_blocks", project_id=self.window.project_id,
                    orientation_id=block_id, translate=tr)

    # ------------------------------------------------------------ copy, layout, language

    def image(self) -> QImage:
        """The active tab as a picture (RF-24): the views of «All Analyses» side by side, the 3D view and the section
        of a failure, the stereonet."""

        key = self.area.active_key()
        if key == "stereonet" and self.stereonet is not None:
            return self.stereonet.widget.render_image(800, 800)
        if self.active_chart() is not None:  # spec 011, RF-14
            return self.active_chart().chart.image()
        if key in self.tabs:
            tab = self.tabs[key]
            parts = [tab.pane.grab_image()]
            if tab.section_shown():
                parts.append(tab.section.render_image(max(tab.section.width(), 400), max(tab.section.height(), 300)))
        else:
            parts = [pane.grab_image() for pane in self.all.panes.values()]
        width = sum(p.width() for p in parts) or 1
        height = max((p.height() for p in parts), default=1)
        out = QImage(width, height, QImage.Format.Format_ARGB32)
        out.fill(Qt.GlobalColor.white)
        painter = QPainter(out)
        x = 0
        for part in parts:
            painter.drawImage(x, 0, part)
            x += part.width()
        painter.end()
        return out

    def copy(self) -> QImage:
        image = self.image()
        QGuiApplication.clipboard().setImage(image)
        return image

    def save_layout(self) -> None:
        self.window.app._set(LAYOUT_KEY, json.dumps(self.area.layout_state()))

    def has_layout(self) -> bool:
        return bool(self.window.app._get(LAYOUT_KEY))

    def load_layout(self) -> None:
        text = self.window.app._get(LAYOUT_KEY)
        try:
            state = json.loads(text) if text else None
        except (TypeError, ValueError):
            state = None
        if isinstance(state, dict):
            self.area.restore_layout(state, self.open_tab)

    def adopt(self, old: "ViewsController") -> None:
        """The state of the views of the window this one replaces (a change of language, spec 001)."""

        self.state = ViewState(active=old.state.active, viewed=dict(old.state.viewed),
                               sections=dict(old.state.sections), signatures=dict(old.state.signatures),
                               chosen=set(old.state.chosen), stereonet=old.state.stereonet, chart_panel=old.state.chart_panel,
                               sensitivity_options=dict(old.state.sensitivity_options))
        if self.state.stereonet:
            self.open_stereonet()
        for result in old.state.charts.values():  # spec 011: the charts open, in the new language
            self.open_sensitivity(result)
        for key, kept in old.state.plots.items():  # spec 014: with what they ask and their options
            try:
                self.open_plot(kept["kind"], kept["request"], kept["options"])
            except ProjectError:
                old_tab = old.plots.get(key)
                if old_tab is not None and old_tab.result is not None:
                    self._reopen_stale(kept, old_tab)

    def _reopen_stale(self, kept: dict, old_tab) -> None:
        """A chart that cannot be computed again in the new window: the last one, out of date (casos límite)."""

        from ogr_suprablock.gui.charts.tab import ChartTab

        tab = ChartTab(kept["kind"], kept["request"]["analysis"], self.window.chart_actions(), kept["options"])
        self._add_plot(tab)
        tab.set_result(kept["request"], old_tab.result)
        tab.set_stale(old_tab.reason)
        self.state.plots[tab.key] = dict(kept)

    def retranslate(self) -> None:
        self.legend_toggle.setText(tr("Legend") + (" <<" if self.legend.isVisible() else " >>"))
        for key in self.area.windows:
            self.area.set_title(key, tab_title(key))


def signature(row):
    """What says that a row is still the same block after a calculation: its id, its joints (plan) and, with a basal
    joint, its block codes (R03-03)."""

    if row is None:
        return None
    return row.get("id"), tuple(row.get("joints") or ()), row.get("basal"), row.get("joint"), \
        tuple(map(tuple, row.get("block_codes") or ()))


def least(found):
    """The row of least factor of safety, the first one of a tie, as the analyses choose their critical one (specs
    004–006: two factors within 1e-9 relative are equal)."""

    numbered = [r for r in found if r.get("fs") is not None]
    if not numbered:
        return None
    lowest = min(r["fs"] for r in numbered)
    return next(r for r in numbered if r["fs"] <= lowest + 1e-9 * abs(lowest))


def view_filters_active(views):
    return views.active_filter()
