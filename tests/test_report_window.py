# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 016 in the window, off screen: the pages of the report (RF-2, RF-3, RF-8, RF-9, «Validación» c), the orders and
their grey (RF-1, RF-3, RF-12, RF-13), the dialog of the summary and its defaults (RF-1), the report window (RF-3, RF-4,
RF-8, RF-9, RF-15, RF-16, RF-18), the printing of a view (RF-2, RF-13), the export of the geometry (RF-12) and the copy
of a view (RF-14), in English and Spanish.

Off screen without a folder of fonts Qt draws no text in a PDF: the PDF is read back for its pages (an independent
reader, ``QPdfDocument``); the text is the HTML's (``test_report_api``)."""

from __future__ import annotations

from pathlib import Path

from _gui import answers, folder, program, qapp

from ogr_ui.i18n import set_language
from ogr_ui.testing import menus

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.model import default_project

ORDERS = ("project_summary", "report_generator", "export_geometry", "print_view")


def _pages(**options):
    from dataclasses import replace

    from ogr_suprablock.gui.report.pages import ReportPages

    qapp()
    workspace = Workspace(auto_compute=True)
    pid = workspace.add(Document(default_project("metric_kpa")))
    call(workspace, "compute", project_id=pid)
    if options:
        call(workspace, "report_options_set", project_id=pid, **options)
    found = call(workspace, "report_html", project_id=pid)
    return ReportPages(found, replace(workspace.get(pid).project.section("report"))), workspace, pid


def _pdf_pages(path: Path) -> int:
    from PySide6.QtPdf import QPdfDocument

    document = QPdfDocument()
    document.load(str(path))
    return document.pageCount()


# ------------------------------------------------------------ the pages (T10)


def test_the_pdf_is_read_back_with_the_pages_of_the_document():
    pages, _workspace, _pid = _pages()
    count = pages.page_count()
    assert count >= 3
    sections = pages.section_pages()
    assert sections["toc"] >= 1 and sections["block_table"] >= sections["results_summary"] >= sections["slope"]
    with folder() as where:
        path = where / "Informe ñ.pdf"
        assert pages.write_pdf(path) is None
        assert path.read_bytes().startswith(b"%PDF") and _pdf_pages(path) == count
        said = pages.write_pdf(where)  # a folder is no file (RF-15)
        assert said is not None and said.code == "report.not_written"


def test_the_size_of_the_page_and_the_breaks_change_the_pages():
    """Rule 7: the letter page is shorter than A4; a break before each section adds pages."""

    a4, _w, _p = _pages()
    letter, _w, _p = _pages(page_size="letter")
    breaks, _w, _p = _pages(page_breaks=True)
    assert letter.height < a4.height and letter.page_count() >= a4.page_count()
    assert breaks.page_count() > a4.page_count()
    assert breaks.page_count() >= len(breaks.found["sections"]) + 1


def test_the_search_gives_the_page_of_the_text():
    pages, _w, _p = _pages()
    sections = pages.section_pages()
    assert pages.find("Overall base inclination")[0] == sections["slope"]  # then in the data of the toppling block
    assert pages.find("Toppling Analysis Minimum FS") == [sections["results_summary"]]
    assert pages.find("no such text anywhere") == [] and pages.find("  ") == []


# ------------------------------------------------------------ the orders and the summary (T11)


def test_the_orders_are_in_the_file_menu_and_say_why_they_are_grey():
    with program() as app:
        app.set_auto_compute(False)
        window = app.new_project()
        texts = menus.menu_texts(window)
        assert {"Project Summary…", "Report Generator…", "Export 3D Geometry…", "Print…"} <= texts
        assert window.actions_by_key["project_summary"].isEnabled()
        assert window.actions_by_key["report_generator"].isEnabled()
        export = window.actions_by_key["export_geometry"]
        assert not export.isEnabled() and "compute" in export.statusTip().lower()
        window.recompute()
        assert export.isEnabled()
        assert menus.silent_disabled(window, window.actions_by_key) == []


def test_the_summary_dialog_applies_one_step_and_its_defaults_go_to_a_new_project():
    from ogr_suprablock.gui.report.summary_dialog import SummaryEditor

    with program() as app:
        window = app.new_project()
        dialog = window.do_project_summary()
        editor = dialog.findChild(SummaryEditor)
        assert editor.created.text().startswith("Created on 20")
        editor.fields["title"].setText("Corta norte")
        editor.fields["author"].setText("S. Sáez")
        editor.fields["company"].setText("UPCT")
        editor.comments[0].setText("Bench 3")
        dialog.apply()
        found = window.run("summary_get")
        assert (found["title"], found["author"], found["comments"][0]) == ("Corta norte", "S. Sáez", "Bench 3")
        assert window.document.history.steps() == ["Project summary"]
        editor.make_default_action.trigger()
        other = app.new_project()
        found = other.run("summary_get")
        assert (found["author"], found["company"], found["title"]) == ("S. Sáez", "UPCT", "")
        editor.forget_default_action.trigger()
        assert app.new_project().run("summary_get")["author"] == ""
        dialog.close()


# ------------------------------------------------------------ the report window (T12)


def _report_window(window):
    from ogr_suprablock.gui.report.window import ReportWindow

    report = window.do_report_generator()
    assert isinstance(report, ReportWindow)
    return report


def test_the_report_window_shows_the_pages_and_its_contents_go_to_them():
    with program() as app:
        window = app.new_project()
        window.recompute()
        report = _report_window(window)
        assert report.pages.page_count() >= 3 and report.preview.pageCount() == report.pages.page_count()
        keys = [report.contents.item(i).data(256) for i in range(report.contents.count())]
        assert keys == [s["key"] for s in report.found["sections"]] and "slope" in keys
        page = report.go_to_section("block_table")
        assert report.preview.currentPage() == page == report.pages.section_pages()["block_table"]
        assert report.find("Overall base inclination")[0] == report.pages.section_pages()["slope"]
        assert report.preview.currentPage() == report.pages.section_pages()["slope"]
        # the index of the report carries the pages (second pass)
        assert f">{report.pages.section_pages()['slope']}</td>" in report.found["html"]
        report.close()


def test_a_box_of_the_report_window_changes_the_project_in_one_step_and_the_report():
    with program() as app:
        window = app.new_project()
        window.recompute()
        report = _report_window(window)
        report.section_boxes["slope"].setChecked(False)
        assert not window.document.project.section("report").shown("slope")
        assert "slope" not in [s["key"] for s in report.found["sections"]]
        assert window.document.history.steps()[-1] == "Report options"
        report.watermark.setText("DRAFT")
        report.watermark.editingFinished.emit()
        assert report.pages.watermark == "DRAFT"
        report.add_comment("results_summary", "Checked on site")
        assert "Checked on site" in report.found["html"] and report.comment_list.count() == 1
        report.remove_comment(0)
        assert "Checked on site" not in report.found["html"]
        window.do_undo()
        window.do_undo()
        window.do_undo()
        window.do_undo()
        assert window.document.project.section("report").shown("slope")
        report.close()


def test_a_figure_goes_in_the_report():
    with program() as app:
        window = app.new_project()
        window.recompute()
        report = _report_window(window)
        assert report.figure_list.count() >= 1
        item = report.figure_list.item(0)
        item.setCheckState(item.checkState().__class__.Checked)
        assert "figures" in [s["key"] for s in report.found["sections"]]
        assert report.found["html"].count("data:image/png;base64") >= 2  # the figure and the cover
        report.close()


def test_the_pdf_and_the_html_are_written_and_a_bad_path_keeps_the_report():
    with program() as app:
        window = app.new_project()
        window.recompute()
        report = _report_window(window)
        with folder() as where:
            pdf, page = where / "report.pdf", where / "report.html"
            with answers(report_file=lambda _w, kind, _name: str(pdf if kind == "pdf" else page)):
                assert report.export_pdf() and report.save_html()
            assert _pdf_pages(pdf) == report.pages.page_count()
            assert page.read_text(encoding="utf-8") == report.found["html"]
            pages = report.pages
            assert not report.export_pdf(str(where)) and not report.save_html(str(where))
            assert where.name in report.statusBar().currentMessage() and report.pages is pages and report.isVisible()
        printed = []
        with answers(print_dialog=lambda _w, printer: printed.append(printer) or False):
            assert not report.print_report() and printed
        report.close()


def test_the_report_in_spanish():
    with program() as app:
        set_language("es")
        window = app.new_project()
        window.recompute()
        report = _report_window(window)
        assert "Resumen de resultados" in report.found["html"] and report.windowTitle().startswith("Generador")
        report.language_box.setCurrentIndex(report.language_box.findData("en"))
        assert "Results Summary" in report.found["html"]
        report.close()


# ------------------------------------------------------------ printing a view, the geometry, the copy (T13)


def test_a_view_is_printed_with_the_summary_at_its_foot():
    from PySide6.QtGui import QPdfWriter

    from ogr_suprablock.gui.report.printing import landscape_layout, paint_view

    with program() as app:
        window = app.new_project()
        window.run("summary_set", title="Corta norte", author="S. Sáez")
        window.recompute()
        drawn = []
        with answers(print_preview=lambda _w, paint: drawn.append(paint) or True):
            assert window.do_print_view()
        with folder() as where:
            path = where / "view.pdf"
            writer = QPdfWriter(str(path))
            writer.setPageLayout(landscape_layout())
            drawn[0](writer)
            del writer
            assert _pdf_pages(path) == 1
        assert window.print_footer().startswith("Corta norte · S. Sáez")
        assert paint_view is not None


def test_the_geometry_is_exported_from_the_window():
    with program() as app:
        window = app.new_project()
        window.recompute()
        with folder() as where:
            path = where / "slope.dxf"
            with answers(geometry_file=lambda _w, _name: (str(path), "table", True)):
                assert window.do_export_geometry()
            text = path.read_text(encoding="utf-8")
            assert text.startswith("999\nOGR SupraBlock 3D geometry") and "SLOPE_WEDGE" in text
            with answers(geometry_file=lambda _w, _name: (str(where), "viewed", False)):
                assert not window.do_export_geometry()
            assert where.name in window.statusBar().currentMessage()


def test_the_copy_of_a_view_is_that_of_spec_010():
    """RF-14: already done by spec 010 (RF-24) and spec 014 (RF-3); the order is still there."""

    with program() as app:
        window = app.new_project()
        assert window.actions_by_key["copy_view"].text() == "Copy to Clipboard"
        assert window.actions_by_key["copy_chart_image"].text() == "Copy Chart Image"


def test_a_picture_and_its_heading_are_never_cut_at_the_foot_of_a_page():
    """A picture that would cross the foot of a page starts the next one, and so does a heading left alone at the foot
    (seen in the review of the PDFs: a slice of the picture at the foot, the heading «Figures» alone)."""

    from PySide6.QtCore import QBuffer, QByteArray, QIODevice
    from PySide6.QtGui import QColor, QImage

    from ogr_suprablock.gui.report.pages import ReportPages

    qapp()
    image = QImage(1600, 800, QImage.Format.Format_RGB32)
    image.fill(QColor("#c0d0e0"))
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    workspace = Workspace(auto_compute=True)
    pid = workspace.add(Document(default_project("metric_kpa")))
    call(workspace, "compute", project_id=pid)
    found = call(workspace, "report_html", project_id=pid, figures=[(f"Figure {i}", bytes(data)) for i in range(5)])
    pages = ReportPages(found, workspace.get(pid).project.section("report"))
    layout = pages.document.documentLayout()
    layout.documentSize()
    block, pictures = pages.document.begin(), 0
    while block.isValid():
        rect = layout.blockBoundingRect(block)
        if pages._has_image(block):
            pictures += 1
            assert int((rect.top() + 0.5) // pages.body) == int((rect.bottom() - 1.0) // pages.body), rect
        if block.blockFormat().headingLevel() > 0 and block.next().isValid():
            after = layout.blockBoundingRect(block.next())
            assert int((rect.top() + 0.5) // pages.body) == int((after.top() + 0.5) // pages.body), block.text()
        block = block.next()
    assert pictures == 5


def test_the_figures_are_taken_in_the_language_of_the_report():
    """Decision 15 (review of the PDFs): the window in English, the report in Spanish: the views are drawn with their
    Spanish titles for the capture, and the window is back in English after."""

    from PySide6.QtGui import QImage

    from ogr_ui.i18n import current_language

    with program() as app:
        window = app.new_project()
        window.recompute()
        report = _report_window(window)
        seen = []

        def image():
            seen.append((current_language(), window.views.all.panes["wedge"]._title))
            return QImage(40, 30, QImage.Format.Format_RGB32)

        window.views.image = image
        report.language_box.setCurrentIndex(report.language_box.findData("es"))
        item = report.figure_list.item(0)
        item.setCheckState(item.checkState().__class__.Checked)
        assert seen and all(language == "es" and title.startswith("FS de Cuña") for language, title in seen), seen
        assert current_language() == "en" and window.views.all.panes["wedge"]._title.startswith("Wedge")
        assert "Figura 1. Todos los análisis" in report.found["html"]
        report.close()
