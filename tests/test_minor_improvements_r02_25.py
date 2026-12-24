# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R02-25: the order «Dark Theme» (RF-2), the pictures, the colour and the font of the report (RF-3), the chart
a spreadsheet draws in the workbook (RF-4) and the page of the printed views (RF-5). The Fisher distribution of the
tension crack is in ``test_crack_fisher_r02_25``.

The workbook is read back with the standard library: each series is followed to the cells it names, and they are
compared with the chart of the API. The pictures are made and measured with Pillow, an independent reader."""

from __future__ import annotations

import base64
import io
import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from _gui import answers, folder, program, qapp
from PIL import Image as Picture
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QImage

from ogr_ui import themes
from ogr_ui.i18n import set_language
from ogr_ui.testing import menus

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.model import default_project

C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def _workspace():
    workspace = Workspace(auto_compute=True)
    pid = workspace.add(Document(default_project("metric_kpa")))
    call(workspace, "compute", project_id=pid)
    return workspace, pid


def _html(workspace, pid) -> str:
    """The report without the time it is made, which may turn between two of them."""

    return re.sub(r"Report of [\d-]+ [\d:]+", "", call(workspace, "report_html", project_id=pid)["html"])


def _picture(path: Path, size=(40, 20), kind="PNG", **options) -> Path:
    Picture.new("RGB", size, (200, 30, 30)).save(path, kind, **options)
    return path


def _refused(workspace, pid, name, **arguments):
    before = workspace.get(pid).history.index
    try:
        call(workspace, name, project_id=pid, **arguments)
    except ProjectError as error:
        assert workspace.get(pid).history.index == before
        return error.said
    raise AssertionError(f"{name} should have been refused")


# ------------------------------------------------------------ RF-2, the theme


def test_rf2_the_dark_theme_is_an_order_of_view_for_every_window_and_is_kept():
    with program() as app:
        first, second = app.new_project(), app.new_project()
        action = first.actions_by_key["dark_theme"]
        assert action.isCheckable() and not action.isChecked()
        assert "Dark Theme" in menus.menu_texts(first) and "Page Setup…" in menus.menu_texts(first)
        action.trigger()
        assert themes.current_theme(app.qapp) == "dark" and app.prefs.saved_theme() == "dark"
        assert all(w.actions_by_key["dark_theme"].isChecked() for w in (first, second))
        assert app.new_project().actions_by_key["dark_theme"].isChecked()
        second.actions_by_key["dark_theme"].trigger()
        assert themes.current_theme(app.qapp) == "light" and not action.isChecked()


def test_rf2_the_order_and_the_preferences_say_the_same_theme():
    with program() as app:
        window = app.new_project()
        app.change_theme("dark")  # as the preferences do
        assert window.actions_by_key["dark_theme"].isChecked()
        app.show_preferences(window)
        dialog = app._preferences_dialog
        window.actions_by_key["dark_theme"].trigger()
        assert dialog.cbo_theme.currentData() == "light"
        dialog.close()


# ------------------------------------------------------------ RF-3, the report


def test_rf3_a_picture_goes_after_its_section_at_its_size_and_in_the_file():
    workspace, pid = _workspace()
    plain = _html(workspace, pid)
    with folder() as where:
        path = _picture(where / "north.png")
        found = call(workspace, "report_image_add", project_id=pid, path=str(path), after="slope",
                     caption="The face <north>")
        data = path.read_bytes()
        path.unlink()  # the project keeps it
        assert found["images"] == [{"after": "slope", "name": "north.png", "caption": "The face <north>",
                                    "bytes": len(data)}]
        html = _html(workspace, pid)
        image = f'<img src="data:image/png;base64,{base64.b64encode(data).decode()}" width="40" height="20">'
        assert html.count(image) == 1 and image not in plain
        assert "The face &lt;north&gt;" in html
        assert html.index('name="sec-slope"') < html.index(image)
        assert html.count('name="sec-', html.index('name="sec-slope"'), html.index(image)) == 1  # before the next one
        call(workspace, "undo", project_id=pid)
        assert _html(workspace, pid) == plain  # one step of the history
        call(workspace, "redo", project_id=pid)
        # the project written and opened again has it
        call(workspace, "project_save", project_id=pid, path=str(where / "p.ogrsb"))
        other = Workspace(auto_compute=False)
        again = call(other, "project_open", path=str(where / "p.ogrsb"))["project_id"]
        assert other.get(again).project.section("report").images[0].raw() == data
    # giving back what was read changes nothing; another list is refused
    options = call(workspace, "report_options_get", project_id=pid)
    assert call(workspace, "report_options_set", project_id=pid, **options) == options
    assert _refused(workspace, pid, "report_options_set", images=[]).code == "report.images_apart"
    assert _refused(workspace, pid, "report_image_delete", image=2).code == "report.no_image"
    assert call(workspace, "report_image_delete", project_id=pid, image=1)["images"] == []


def test_rf3_a_section_that_is_off_takes_its_picture_with_it():
    workspace, pid = _workspace()
    with folder() as where:
        call(workspace, "report_image_add", project_id=pid, path=str(_picture(where / "a.png")), after="slope")
    assert "width=\"40\" height=\"20\"" in call(workspace, "report_html", project_id=pid)["html"]
    call(workspace, "report_options_set", project_id=pid, sections={"slope": False})
    assert "width=\"40\" height=\"20\"" not in call(workspace, "report_html", project_id=pid)["html"]


def test_rf3_a_big_picture_is_made_smaller_keeping_its_shape():
    from ogr_suprablock.api.report.html import IMAGE_HEIGHT, IMAGE_WIDTH, picture

    for size in ((2480, 1000), (500, 3000), (3000, 3000), (620, 780)):
        out = io.BytesIO()
        Picture.new("L", size).save(out, "PNG")
        width, height = (int(v) for v in re.search(r'width="(\d+)" height="(\d+)"', picture(out.getvalue())).groups())
        assert width <= IMAGE_WIDTH and height <= IMAGE_HEIGHT
        assert width == IMAGE_WIDTH or height == IMAGE_HEIGHT
        assert abs(width / height - size[0] / size[1]) < 0.02 * size[0] / size[1]


def test_rf3_a_photograph_lying_down_is_put_upright():
    workspace, pid = _workspace()
    with folder() as where:
        exif = Picture.Exif()
        exif[0x0112] = 6  # to turn a quarter to the right
        path = _picture(where / "photo.jpg", (60, 30), "JPEG", exif=exif)
        call(workspace, "report_image_add", project_id=pid, path=str(path), after="cover")
        kept = workspace.get(pid).project.section("report").images[0].raw()
        with Picture.open(io.BytesIO(kept)) as found:
            assert found.format == "JPEG" and found.size == (30, 60) and found.getexif().get(0x0112, 1) == 1
        straight = _picture(where / "straight.jpg", (60, 30), "JPEG")
        call(workspace, "report_image_add", project_id=pid, path=str(straight), after="cover")
        assert workspace.get(pid).project.section("report").images[1].raw() == straight.read_bytes()  # as it is


def test_rf3b_what_is_no_picture_is_refused_and_says_why():
    from ogr_suprablock.core.report.model import MOST_IMAGE_BYTES

    workspace, pid = _workspace()
    with folder() as where:
        text, cut, big = where / "a.png", where / "cut.png", where / "big.png"
        text.write_text("not a picture", encoding="utf-8")
        cut.write_bytes(_picture(where / "whole.png", (300, 300)).read_bytes()[:60])
        big.write_bytes(_picture(where / "b.png").read_bytes() + bytes(MOST_IMAGE_BYTES))
        gif = _picture(where / "a.gif", kind="GIF")
        for path, code in ((text, "report.image_unknown"), (cut, "report.image_unknown"),
                           (gif, "report.image_unknown"), (big, "report.image_too_big"),
                           (where / "none.png", "report.not_read"), (where, "report.not_read")):
            said = _refused(workspace, pid, "report_image_add", path=str(path), after="slope")
            assert said.code == code, (path.name, said.code)
        good = _picture(where / "good.png")
        assert _refused(workspace, pid, "report_image_add", path=str(good), after="nowhere")


def test_rf3c_the_colour_and_the_font_of_the_user_change_the_report_and_its_pages():
    from ogr_suprablock.api.report.html import ACCENT, RULE, SHADE, colours
    from ogr_suprablock.gui.report.pages import ReportPages

    qapp()
    workspace, pid = _workspace()
    plain = _html(workspace, pid)
    assert colours() == (ACCENT, RULE, SHADE) and ACCENT in plain
    call(workspace, "report_options_set", project_id=pid, accent="#8b0000", font="Georgia")
    found = call(workspace, "report_html", project_id=pid)
    accent, rule, shade = colours("#8b0000")
    assert accent in found["html"] and rule in found["html"] and shade in found["html"]
    assert not any(c in found["html"] for c in (ACCENT, RULE, SHADE)) and "'Georgia', " in found["html"]
    # lighter each time, of the same hue
    hues = [QColor(c) for c in (accent, rule, shade)]
    assert hues[0].lightness() < hues[1].lightness() < hues[2].lightness()
    assert len({c.hslHue() for c in hues}) == 1
    pages = ReportPages(found, workspace.get(pid).project.section("report"))
    assert pages.rule == rule and pages._font(8.0).families()[0] == "Georgia"
    assert _refused(workspace, pid, "report_options_set", accent="red").code == "report.colour"
    assert _refused(workspace, pid, "report_options_set", font="a'; }").code == "report.font"
    call(workspace, "report_options_set", project_id=pid, accent="", font="")
    assert _html(workspace, pid) == plain


def test_rf3_the_report_window_puts_and_takes_away_pictures_the_colour_and_the_font():
    with program() as app, folder() as where:
        window = app.new_project()
        window.recompute()
        report = window.do_report_generator()
        options = lambda: window.document.project.section("report")  # noqa: E731
        steps = window.document.history.index
        assert not report.picture_delete.isEnabled() and report.picture_delete.toolTip()
        report.picture_after.setCurrentIndex(report.picture_after.findData("slope"))
        report.picture_caption.setText("The north")
        with answers(image_file=lambda _w: str(_picture(where / "n.png"))):
            report.picture_add.click()
        assert [(i.after, i.name, i.caption) for i in options().images] == [("slope", "n.png", "The north")]
        assert window.document.history.index == steps + 1 and report.picture_list.count() == 1
        (where / "bad.png").write_text("no", encoding="utf-8")
        assert not report.add_picture(str(where / "bad.png")) and "bad.png" in report.statusBar().currentMessage()
        report.picture_list.setCurrentRow(0)
        report.picture_delete.click()
        assert options().images == () and report.picture_list.count() == 0
        assert not report.accent_reset.isEnabled()
        with answers(colour=lambda _w, _c: "#8b0000"):
            report.accent.click()
        assert options().accent == "#8b0000" and report.accent_reset.isEnabled()
        report.accent_reset.click()
        assert options().accent == "" and report.accent.colour == "#1f4e79"
        # a font of another computer is kept and said
        window.run("report_options_set", font="No Such Font 9")
        report.fill()
        assert report.font_box.currentData() == "No Such Font 9" and options().font == "No Such Font 9"
        report.font_box.setCurrentIndex(0)
        assert options().font == ""
        report.close()


# ------------------------------------------------------------ RF-4, the chart in the workbook


def _cells(archive) -> dict[str, object]:
    out = {}
    for c in ElementTree.fromstring(archive.read("xl/worksheets/sheet1.xml")).iter(f"{S}c"):
        value, text = c.find(f"{S}v"), c.find(f"{S}is/{S}t")
        out[c.get("r")] = float(value.text) if value is not None else text.text
    return out


def _book(workspace, pid, chart, operation="chart_export"):
    """The chart of the workbook: its parts as the relationships lead to them, and each series with the cells it
    names, equal to the values it keeps."""

    with folder() as where:
        path = where / "chart.xlsx"
        call(workspace, operation, project_id=pid, chart=chart, path=str(path))
        call(workspace, operation, project_id=pid, chart=chart, path=str(where / "chart.csv"))
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
            types = archive.read("[Content_Types].xml").decode()
            here = "xl/worksheets/sheet1.xml"
            for kind in ("drawing", "chart"):
                base, name = here.rsplit("/", 1)
                rel = ElementTree.fromstring(archive.read(f"{base}/_rels/{name}.rels"))[0]
                assert rel.get("Type").endswith("/" + kind)
                here = "xl/" + rel.get("Target").removeprefix("../")
                assert here in names and f'PartName="/{here}"' in types
            root, cells = ElementTree.fromstring(archive.read(here)), _cells(archive)
            sheet = ElementTree.fromstring(archive.read("xl/workbook.xml")).find(f"{S}sheets/{S}sheet").get("name")
    series = []
    for ser in root.iter(f"{C}ser"):
        found = {"name": ser.find(f"{C}tx/{C}v").text, "marked": len(ser.findall(f"{C}dPt")),
                 "trend": ser.find(f"{C}trendline") is not None}
        for key, tags in (("x", ("cat", "xVal")), ("y", ("val", "yVal"))):
            ref = next(ser.find(f"{C}{t}/{C}numRef") for t in tags if ser.find(f"{C}{t}") is not None)
            name, column, first, last = re.fullmatch(r"'(.+)'!\$([A-Z]+)\$(\d+):\$\2\$(\d+)",
                                                     ref.find(f"{C}f").text).groups()
            assert name == sheet
            values = [cells.get(f"{column}{r}") for r in range(int(first), int(last) + 1)]
            kept = {int(p.get("idx")): float(p.find(f"{C}v").text) for p in ref.iter(f"{C}pt")}
            assert kept == {i: v for i, v in enumerate(values) if v is not None}
            found[key] = values
        series.append(found)
    kinds = [e.tag.removeprefix(C) for e in root.find(f"{C}chart/{C}plotArea") if e.tag.endswith("Chart")]
    titles = ["".join(t.text for t in title.iter(f"{A}t")) for title in root.iter(f"{C}title")]
    return {"kinds": kinds, "series": series, "titles": titles, "root": root}


def _samples():
    from test_charts_api import _probabilistic, _workspace as charted

    return charted(_probabilistic(60))


def test_rf4_the_histogram_is_drawn_as_bars_with_its_fit():
    workspace, pid = _samples()
    chart = call(workspace, "chart_histogram", project_id=pid, analysis="wedge", bins=7, fit=True,
                 highlight=[{"variable": "fs", "operator": "<", "value": 1.0}])
    book = _book(workspace, pid, chart)
    assert book["kinds"] == ["barChart", "lineChart"]
    bars, highlighted, fit = book["series"]
    assert len(bars["y"]) == 7 and bars["y"] == [float(v) for v in chart["heights"]]
    assert highlighted["y"] == [float(v) for v in chart["highlighted"]] and fit["name"].startswith("Best fit")
    assert bars["x"] == [(a + b) / 2.0 for a, b in zip(chart["edges"], chart["edges"][1:])]
    assert book["titles"] == [chart["title"], chart["x_label"], chart["y_label"]]


def test_rf4_the_scatter_plot_is_drawn_as_points_with_its_line():
    workspace, pid = _samples()
    chart = call(workspace, "chart_scatter", project_id=pid, analysis="wedge",
                 x="sampled:property.p1.friction_angle", regression_line=True,
                 highlight=[{"variable": "fs", "operator": "<", "value": 1.0}])
    assert chart["regression"] and 0 < chart["highlight_count"] < 60
    book = _book(workspace, pid, chart)
    points, entry = book["series"]
    assert book["kinds"] == ["scatterChart"] and points["x"] == chart["x"] and points["y"] == chart["y"]
    assert points["marked"] == chart["highlight_count"] and points["trend"]
    assert entry["name"] == "Highlighted" and len(entry["x"]) == 1  # over one of those highlighted
    first = chart["highlighted"].index(True)
    assert (entry["x"][0], entry["y"][0]) == (chart["x"][first], chart["y"][first])
    assert book["titles"] == [chart["title"], chart["x_label"], chart["y_label"]]


def test_rf4_the_cumulative_and_the_bench_are_drawn_as_lines():
    from test_charts_api import _bench_workspace

    workspace, pid = _samples()
    chart = call(workspace, "chart_cumulative", project_id=pid, analysis="wedge")
    (line,) = _book(workspace, pid, chart)["series"]
    assert line["x"] == chart["edges"] and line["y"] == chart["cumulative"]
    workspace, pid = _bench_workspace()
    for name in ("occurrence", "minimum_width", "failure"):
        chart = call(workspace, "chart_bench", project_id=pid, analysis="wedge", chart=name)
        curves = chart["curves"] + ([chart["guide"]] if chart["guide"] else [])
        drawn = [c for c in curves if any(v is not None for v in c["y"])]
        found = _book(workspace, pid, chart)["series"]
        assert [s["name"] for s in found] == [c["label"] for c in drawn]
        assert [(s["x"], s["y"]) for s in found] == [(c["x"], c["y"]) for c in drawn]
    # curves with other abscissae go one under another in the table, and each keeps its own
    chart["curves"][1]["x"] = [v + 0.5 for v in chart["curves"][1]["x"]]
    chart["curves"][1]["y"] = [0.25 for _ in chart["curves"][1]["x"]]
    found = {s["name"]: s for s in _book(workspace, pid, chart)["series"]}
    assert found["70°"]["x"] == chart["curves"][1]["x"] and found["70°"]["y"] == chart["curves"][1]["y"]


def test_rf4_a_sweep_is_drawn_without_its_stable_points():
    workspace, pid = _workspace()
    rows = [{"variable": v["variable"], "from": v["proposed"][0], "to": v["proposed"][1]} for v in
            call(workspace, "sensitivity_variables", project_id=pid, analysis="wedge")["variables"][:2]]
    chart = call(workspace, "sensitivity_run", project_id=pid, analysis="wedge", intervals=6, variables=rows)
    book = _book(workspace, pid, chart, "sensitivity_export")
    assert [s["name"] for s in book["series"]] == [c["label"] for c in chart["curves"]]
    assert [s["y"] for s in book["series"]] == [c["fs"] for c in chart["curves"]]
    assert book["series"][0]["x"][-1] == 100.0 and book["titles"][2] == "Factor of Safety"
    # one variable: against its value; a stable point («∞ (stable)», a text) cuts the curve in two of one entry
    chart = call(workspace, "sensitivity_run", project_id=pid, analysis="wedge", intervals=6, variables=rows[:1])
    chart["curves"][0]["states"][3], chart["curves"][0]["fs"][3] = "stable", None
    book = _book(workspace, pid, chart, "sensitivity_export")
    assert [len(s["y"]) for s in book["series"]] == [3, 3]
    assert all(isinstance(v, float) for s in book["series"] for v in s["y"])
    # nothing to draw: the table alone, as before
    chart["curves"][0]["states"], chart["curves"][0]["fs"] = ["stable"] * 7, [None] * 7
    with folder() as where:
        call(workspace, "sensitivity_export", project_id=pid, chart=chart, path=str(where / "s.xlsx"))
        with zipfile.ZipFile(where / "s.xlsx") as archive:
            assert not [n for n in archive.namelist() if "chart" in n]


# ------------------------------------------------------------ RF-5, the page of the printed views


def _printed(footer: str, header: str = ""):
    from ogr_suprablock.gui.report.printing import paint_view

    page = QImage(1200, 850, QImage.Format.Format_RGB32)
    page.setDotsPerMeterX(5906)  # 150 dpi
    page.setDotsPerMeterY(5906)
    page.fill(QColor("white"))
    view = QImage(600, 400, QImage.Format.Format_RGB32)
    view.fill(QColor("red"))
    paint_view(page, view, footer, header)
    red = [(x, y) for y in range(0, 850, 2) for x in range(0, 1200, 4) if page.pixelColor(x, y) == QColor("red")]
    box = QRectF(min(p[0] for p in red), min(p[1] for p in red), 0, 0)
    box.setRight(max(p[0] for p in red))
    box.setBottom(max(p[1] for p in red))

    def ink(top: int, bottom: int) -> bool:
        return any(page.pixelColor(x, y) not in (QColor("red"), QColor("white"))
                   for y in range(top, bottom) for x in range(0, 1200, 4))

    return box, ink


def test_rf5_the_header_and_the_footer_take_their_room_only_when_there_are():
    bare, ink = _printed("")
    assert not ink(0, 850) and bare.height() > 795  # the whole page
    foot, ink = _printed("A foot")
    assert ink(800, 850) and not ink(0, 40) and foot.bottom() < bare.bottom()
    both, ink = _printed("A foot", "A header " * 200)  # and a long one stays in its line
    assert ink(0, 40) and ink(800, 850) and both.top() > 20 and both.height() < foot.height()


def test_rf5_the_page_setup_is_one_step_and_the_printing_follows_it():
    with program() as app:
        set_language("es")
        window = app.new_project()
        window.run("summary_set", title="Corta norte")
        window.recompute()
        assert window.print_footer().startswith("Corta norte")
        dialog = window.do_page_setup()
        editor = dialog.editor
        assert not editor.footer.isEnabled() and editor.footer.toolTip()
        editor.header.setText("Anejo 3")
        editor.summary.setChecked(False)
        assert editor.footer.isEnabled()
        steps = window.document.history.index
        dialog.applied.emit(editor.values())
        assert window.document.history.index == steps + 1
        assert window.document.history.steps()[-1] == "Page setup"
        assert window.print_footer() == ""  # an own footer, empty: none
        window.apply_page_setup({"footer": "Hoja 2"})
        assert window.print_footer() == "Hoja 2"
        assert window.document.project.section("report").view_page.header == "Anejo 3"
        assert json.dumps(call(app.workspace, "report_options_get", project_id=window.project_id)["view_page"])
        window.do_undo()
        assert window.print_footer() == ""
        dialog.close()
