# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«File > Report Generator…»: the report in a window of its own (spec 016, RF-3, RF-4, RF-8 to RF-10, RF-15, RF-16,
RF-18; plan, «La ventana del informe»).

As the report generator of the program of reference (captures 130–133): a tool bar (Refresh, Export PDF…, Save HTML…,
Print…, zoom), the navigation on the left (the table of contents, a click goes to the page of the section; the search,
the pages where a text is), the preview of the pages in the centre (``QPrintPreviewWidget`` painted by
:class:`~ogr_suprablock.gui.report.pages.ReportPages`) and, on the right, the boxes of the sections and the options
(each change one step «Report options» of the project, RF-18), the figures (the tabs open, ticked to go in the report)
and the comments. It is not modal: the model can be looked at while it is open. The report is made in the background
with its progress and Cancel (RF-16); a file that cannot be written is said in its status bar and the preview stays
(RF-15). The window is shown before the report is made, and says it is preparing it (review R01-10, RF-5): the
pictures of the views and the pages are made on the thread of the window and take seconds.
"""

from __future__ import annotations

from PySide6.QtCore import QBuffer, QByteArray, QEventLoop, QIODevice, QSize, Qt
from PySide6.QtGui import QAction, QFontDatabase, QImage
from PySide6.QtPrintSupport import QPrinter, QPrintPreviewWidget
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDockWidget,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ogr_ui.background import TaskCancelled, run_task
from ogr_ui.i18n import tr
from ogr_suprablock.api.report.texts import SECTION_TITLES
from ogr_suprablock.core.messages import ProjectError, Said
from ogr_suprablock.api.report.html import ACCENT
from ogr_suprablock.core.report.model import MOST_TABLE_ROWS, SECTIONS, font_taken
from ogr_suprablock.gui import questions
from ogr_suprablock.gui.report.pages import ReportPages, page_layout
from ogr_suprablock.gui.report.translate import report_language, report_translator
from ogr_suprablock.gui.views.display_dialog import ColourButton
from ogr_suprablock.gui.window_places import REPORT_KEY

#: the names of the choices of the options (texts of the interface)
STYLE_NAMES = {"sans": "Sans serif", "serif": "Serif"}
PAGE_NAMES = {"a4": "A4", "letter": "Letter"}
LANGUAGE_NAMES = {"": "Language of the program", "en": "English", "es": "Spanish"}
#: the orders of the tool bar: text and what it does (texts of the interface)
TOOL_TEXTS = {"refresh": ("Refresh", "Make the report again with the model as it is now"),
              "pdf": ("Export PDF…", "Write the report to a PDF file"),
              "html": ("Save HTML…", "Write the report to an HTML file with its pictures inside"),
              "print": ("Print…", "Print the report"),
              "zoom_in": ("Zoom In", "Make the pages bigger"), "zoom_out": ("Zoom Out", "Make the pages smaller"),
              "fit": ("Fit Width", "The width of the page in the window")}

#: the caption of a figure by the key of its tab, in the language of the report (the names of ``tab_title``)
FIGURE_NAMES = {"all": "All Analyses", "wedge": "Wedge", "planar": "Planar", "toppling": "Toppling",
                "stereonet": "Stereonet"}
FIGURE_TEMPLATES = {"sensitivity": "Sensitivity ({analysis})", "histogram": "Histogram ({analysis})",
                    "scatter": "Scatter ({analysis})", "cumulative": "Cumulative ({analysis})",
                    "bench": "Bench ({analysis})"}


def figure_caption(key: str, translate) -> str:
    """The caption of the picture of the tab ``key`` in the language of ``translate`` (the window may be in another)."""

    parts = key.split(":")
    if parts[0] in ("sensitivity", "chart"):
        kind, failure = (parts[0], parts[1]) if parts[0] == "sensitivity" else (parts[1], parts[2])
        return translate(FIGURE_TEMPLATES[kind]).format(analysis=translate(FIGURE_NAMES[failure]).lower())
    return translate(FIGURE_NAMES.get(key, key))


def png_of(image: QImage) -> bytes:
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(data)


class ReportWindow(QMainWindow):
    """The report of the project of the main window ``main``."""

    def __init__(self, main) -> None:
        super().__init__(main, Qt.WindowType.Window)
        self.main = main
        self.setObjectName("report_window")
        self.setWindowTitle(tr("Report Generator — {name}").format(name=main.project_name()))
        self.found: dict | None = None
        self.pages: ReportPages | None = None
        self._filling = False
        self._generating = False
        self._build_toolbar()
        self.printer = QPrinter(QPrinter.PrinterMode.ScreenResolution)
        self.preview = QPrintPreviewWidget(self.printer, self)
        self.preview.setObjectName("report_preview")
        self.preview.paintRequested.connect(self._paint)
        self.setCentralWidget(self.preview)
        self._build_navigation()
        self._build_options()
        self.statusBar().showMessage("")
        # R01-10, RF-5: what says the report is being made; a permanent widget, which the status tips of the orders
        # under the pointer do not cover
        self.busy_label = QLabel(tr("Preparing the report…"))
        self.busy_label.setObjectName("report_busy")
        self.statusBar().addPermanentWidget(self.busy_label)
        self.busy_label.hide()
        # R01-15, RF-1: the size and the state it was closed with last
        main.app.restore_window(self, REPORT_KEY, QSize(1200, 800))
        # the report is made by ``fill()`` once the window is shown (``do_report_generator``; R01-10, RF-5)

    def hideEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if not event.spontaneous():  # closed, not minimized with its project window (R01-15, RF-1)
            self.main.app.keep_window(self, REPORT_KEY)
        super().hideEvent(event)

    # ------------------------------------------------------------ building

    def _action(self, key: str, slot) -> QAction:
        text, tip = TOOL_TEXTS[key]
        action = QAction(tr(text), self)
        action.setStatusTip(tr(tip))
        action.triggered.connect(slot)
        self.toolbar.addAction(action)
        return action

    def _build_toolbar(self) -> None:
        self.toolbar = self.addToolBar(tr("Report"))
        self.toolbar.setObjectName("report_toolbar")
        self.toolbar.setMovable(False)
        self.refresh_action = self._action("refresh", lambda: self.generate())
        self.pdf_action = self._action("pdf", lambda: self.export_pdf())
        self.html_action = self._action("html", lambda: self.save_html())
        self.print_action = self._action("print", lambda: self.print_report())
        self.toolbar.addSeparator()
        self._action("zoom_in", lambda: self.preview.zoomIn())
        self._action("zoom_out", lambda: self.preview.zoomOut())
        self._action("fit", lambda: self.preview.fitToWidth())

    def _build_navigation(self) -> None:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        self.search = QLineEdit()
        self.search.setObjectName("report_search")
        self.search.setPlaceholderText(tr("Find text in the report"))
        self.search.setClearButtonEnabled(True)
        self.search.returnPressed.connect(lambda: self.find(self.search.text()))
        self.search_result = QLabel()
        self.search_result.setWordWrap(True)
        self.contents = QListWidget()
        self.contents.setObjectName("report_contents")
        self.contents.itemActivated.connect(self._contents_clicked)
        self.contents.itemClicked.connect(self._contents_clicked)
        layout.addWidget(QLabel(tr("Search")))
        layout.addWidget(self.search)
        layout.addWidget(self.search_result)
        layout.addWidget(QLabel(tr("Table of Contents")))
        layout.addWidget(self.contents, 1)
        dock = QDockWidget(tr("Navigation"), self)
        dock.setObjectName("report_navigation")
        dock.setWidget(panel)
        dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, dock)

    def _build_options(self) -> None:
        inner = QWidget()
        layout = QVBoxLayout(inner)
        sections = QGroupBox(tr("Section Visibility"))
        grid = QVBoxLayout(sections)
        self.section_boxes: dict[str, QCheckBox] = {}
        for key in SECTIONS:
            box = QCheckBox(tr(SECTION_TITLES[key]))
            box.setObjectName(f"section_{key}")
            box.toggled.connect(lambda on, k=key: self._set_option(sections={k: on}))
            grid.addWidget(box)
            self.section_boxes[key] = box
        layout.addWidget(sections)
        design = QGroupBox(tr("Design"))
        form = QFormLayout(design)
        self.style_box = self._combo(STYLE_NAMES, "style")
        form.addRow(tr("Style:"), self.style_box)
        # review R02-25, RF-3c: the font and the colour of the user
        self.font_box = QComboBox()
        self.font_box.setObjectName("report_font")
        self.font_box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.font_box.setMinimumContentsLength(16)
        self.font_box.addItem(tr("That of the style"), "")
        for name in QFontDatabase.families():
            if font_taken(name) and not QFontDatabase.isPrivateFamily(name):
                self.font_box.addItem(name, name)
        self.font_box.currentIndexChanged.connect(lambda _i: self._set_option(font=self.font_box.currentData()))
        form.addRow(tr("Font:"), self.font_box)
        self.accent = ColourButton(ACCENT)
        self.accent.setObjectName("report_accent")
        self.accent.setFixedWidth(84)
        self.accent.setToolTip(tr("The colour of the titles, the headers of the tables and the rules"))
        self.accent.colour_changed.connect(lambda colour: self._set_option(accent=colour))
        self.accent_reset = QPushButton(tr("Default"))
        self.accent_reset.setObjectName("report_accent_reset")
        self.accent_reset.clicked.connect(lambda: self._set_option(accent=""))
        colour_row = QHBoxLayout()
        colour_row.addWidget(self.accent)
        colour_row.addWidget(self.accent_reset)
        colour_row.addStretch(1)
        form.addRow(tr("Colour:"), colour_row)
        self.page_box = self._combo(PAGE_NAMES, "page_size")
        form.addRow(tr("Page size:"), self.page_box)
        self.language_box = self._combo(LANGUAGE_NAMES, "language")
        form.addRow(tr("Language:"), self.language_box)
        self.cover_image = QCheckBox(tr("Picture of «All Analyses» on the cover"))
        self.cover_image.toggled.connect(lambda on: self._set_option(cover_image=on))
        form.addRow(self.cover_image)
        self.header = QLineEdit()
        self.header.setPlaceholderText(tr("The project title"))
        self.header.editingFinished.connect(lambda: self._set_option(header=self.header.text()))
        form.addRow(tr("Header:"), self.header)
        self.footer = QCheckBox(tr("Footer with the project summary and the page"))
        self.footer.toggled.connect(lambda on: self._set_option(footer=on))
        form.addRow(self.footer)
        self.watermark = QLineEdit()
        self.watermark.setPlaceholderText(tr("None"))
        self.watermark.editingFinished.connect(lambda: self._set_option(watermark=self.watermark.text()))
        form.addRow(tr("Watermark:"), self.watermark)
        self.page_breaks = QCheckBox(tr("Each section on a new page"))
        self.page_breaks.toggled.connect(lambda on: self._set_option(page_breaks=on))
        form.addRow(self.page_breaks)
        self.table_rows = QSpinBox()
        self.table_rows.setRange(1, MOST_TABLE_ROWS)
        self.table_rows.editingFinished.connect(lambda: self._set_option(table_rows=self.table_rows.value()))
        form.addRow(tr("Rows of the table of blocks:"), self.table_rows)
        layout.addWidget(design)
        figures = QGroupBox(tr("Figures"))
        inner_figures = QVBoxLayout(figures)
        inner_figures.addWidget(QLabel(tr("The views and charts open, ticked to go in the report:")))
        self.figure_list = QListWidget()
        self.figure_list.setObjectName("report_figures")
        self.figure_list.itemChanged.connect(lambda _item: None if self._filling else self.generate())
        inner_figures.addWidget(self.figure_list)
        layout.addWidget(figures)
        # review R02-25, RF-3: the pictures of the user
        pictures = QGroupBox(tr("Pictures"))
        inner_pictures = QVBoxLayout(pictures)
        self.picture_list = QListWidget()
        self.picture_list.setObjectName("report_pictures")
        self.picture_list.setMaximumHeight(90)
        self.picture_list.currentRowChanged.connect(lambda _row: self._picture_chosen())
        inner_pictures.addWidget(self.picture_list)
        self.picture_after = QComboBox()
        self.picture_after.setObjectName("report_picture_after")
        for key in SECTIONS:
            self.picture_after.addItem(tr(SECTION_TITLES[key]), key)
        self.picture_caption = QLineEdit()
        self.picture_caption.setPlaceholderText(tr("None"))
        place = QFormLayout()
        place.addRow(tr("After:"), self.picture_after)
        place.addRow(tr("Caption:"), self.picture_caption)
        inner_pictures.addLayout(place)
        self.picture_add, self.picture_delete = QPushButton(tr("Add Picture…")), QPushButton(tr("Delete"))
        self.picture_add.setToolTip(tr("A PNG or JPEG picture of up to 10 MB, which is kept in the project"))
        self.picture_add.clicked.connect(lambda: self.add_picture())
        self.picture_delete.clicked.connect(lambda: self.remove_picture(self.picture_list.currentRow()))
        picture_buttons = QHBoxLayout()
        picture_buttons.addWidget(self.picture_add)
        picture_buttons.addWidget(self.picture_delete)
        picture_buttons.addStretch(1)
        inner_pictures.addLayout(picture_buttons)
        layout.addWidget(pictures)
        comments = QGroupBox(tr("Comments"))
        inner_comments = QVBoxLayout(comments)
        self.comment_list = QListWidget()
        self.comment_list.setObjectName("report_comments")
        inner_comments.addWidget(self.comment_list)
        self.comment_after = QComboBox()
        for key in SECTIONS:
            self.comment_after.addItem(tr(SECTION_TITLES[key]), key)
        self.comment_text = QLineEdit()
        self.comment_text.setPlaceholderText(tr("A comment to put in the report"))
        add, remove = QPushButton(tr("Add")), QPushButton(tr("Delete"))
        add.clicked.connect(lambda: self.add_comment(self.comment_after.currentData(), self.comment_text.text()))
        remove.clicked.connect(lambda: self.remove_comment(self.comment_list.currentRow()))
        after = QFormLayout()
        after.addRow(tr("After:"), self.comment_after)
        after.addRow(tr("Text:"), self.comment_text)
        inner_comments.addLayout(after)
        buttons = QHBoxLayout()
        buttons.addWidget(add)
        buttons.addWidget(remove)
        buttons.addStretch(1)
        inner_comments.addLayout(buttons)
        layout.addWidget(comments)
        layout.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(inner)
        dock = QDockWidget(tr("Report Options"), self)
        dock.setObjectName("report_options")
        dock.setWidget(scroll)
        dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)

    def _combo(self, names: dict, field: str) -> QComboBox:
        box = QComboBox()
        box.setObjectName(field)
        for key, name in names.items():
            box.addItem(tr(name), key)
        box.currentIndexChanged.connect(lambda _i: self._set_option(**{field: box.currentData()}))
        return box

    # ------------------------------------------------------------ the options (RF-18)

    def options(self):
        return self.main.document.project.section("report")

    def fill(self) -> None:
        """The controls with the options of the project, and the report made again."""

        options = self.options()
        self._filling = True
        try:
            for key, box in self.section_boxes.items():
                box.setChecked(options.shown(key))
            for box, value in ((self.style_box, options.style), (self.page_box, options.page_size),
                               (self.language_box, options.language)):
                box.setCurrentIndex(max(0, box.findData(value)))
            if options.font and self.font_box.findData(options.font) < 0:  # of the computer it was chosen in
                self.font_box.addItem(tr("{font} (not in this computer)").format(font=options.font), options.font)
            self.font_box.setCurrentIndex(self.font_box.findData(options.font))
            self.accent.set_colour(options.accent or ACCENT)
            reason = "" if options.accent else tr("It is the colour of the program already")
            self.accent_reset.setEnabled(not reason)
            self.accent_reset.setToolTip(reason)
            self.accent_reset.setProperty("disabled_reason", reason)
            self.picture_list.clear()
            for image in options.images:
                text = f"{tr(SECTION_TITLES[image.after])}: {image.name}"
                self.picture_list.addItem(f"{text} — {image.caption}" if image.caption else text)
            self._picture_chosen()
            self.cover_image.setChecked(options.cover_image)
            self.header.setText(options.header)
            self.footer.setChecked(options.footer)
            self.watermark.setText(options.watermark)
            self.page_breaks.setChecked(options.page_breaks)
            self.table_rows.setValue(options.table_rows)
            self.comment_list.clear()
            for comment in options.comments:
                self.comment_list.addItem(f"{tr(SECTION_TITLES[comment.after])}: {comment.text}")
            self._fill_figures()
        finally:
            self._filling = False
        self.generate()

    def _fill_figures(self) -> None:
        chosen = self.chosen_figures()
        area = self.main.views.area
        self.figure_list.clear()
        for key in area.keys():
            item = QListWidgetItem(area.windows[key].windowTitle())
            item.setData(Qt.ItemDataRole.UserRole, key)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if key in chosen else Qt.CheckState.Unchecked)
            self.figure_list.addItem(item)

    def chosen_figures(self) -> list[str]:
        out = []
        for row in range(self.figure_list.count()):
            item = self.figure_list.item(row)
            if item.checkState() == Qt.CheckState.Checked:
                out.append(item.data(Qt.ItemDataRole.UserRole))
        return out

    def _set_option(self, **fields) -> None:
        if self._filling:
            return
        if self.main.run("report_options_set", **fields) is not None:
            self.main.refresh()
            self.fill()

    # ---- the pictures of the user (review R02-25, RF-3)
    def _picture_chosen(self) -> None:
        reason = "" if self.picture_list.currentRow() >= 0 else tr("Choose a picture of the list")
        self.picture_delete.setEnabled(not reason)
        self.picture_delete.setToolTip(reason)
        self.picture_delete.setProperty("disabled_reason", reason)

    def _picture_step(self, operation: str, **arguments) -> bool:
        """An operation of the pictures; why not, in the status bar of this window (RF-3b)."""

        try:
            self.main.run_raw(operation, **arguments)
        except ProjectError as error:
            self.statusBar().showMessage(error.said.render(tr), 15000)
            return False
        self.main.refresh()
        self.fill()
        return True

    def add_picture(self, path: str | None = None) -> bool:
        path = path or questions.image_file(self)
        if not path:
            return False
        done = self._picture_step("report_image_add", path=path, after=self.picture_after.currentData(),
                                  caption=self.picture_caption.text().strip())
        if done:
            self.picture_caption.clear()
        return done

    def remove_picture(self, row: int) -> bool:
        return row >= 0 and self._picture_step("report_image_delete", image=row + 1)

    def add_comment(self, after: str, text: str) -> None:
        if not text.strip():
            self.statusBar().showMessage(tr("Write the comment first"), 5000)
            return
        written = [{"after": c.after, "text": c.text} for c in self.options().comments]
        self.comment_text.clear()
        self._set_option(comments=written + [{"after": after, "text": text}])

    def remove_comment(self, row: int) -> None:
        written = [{"after": c.after, "text": c.text} for c in self.options().comments]
        if 0 <= row < len(written):
            del written[row]
            self._set_option(comments=written)

    # ------------------------------------------------------------ making the report (RF-8, RF-10, RF-16)

    def capture(self, keys: list[str], language: str | None = None) -> dict[str, QImage]:
        """The pictures of the tabs ``keys``, on a light background whatever the theme (decision 10) and with their texts
        in ``language``, the language of the report (decision 15: the views draw their titles and labels with ``tr`` when
        they are drawn, so the language is set for the moment of the capture and put back)."""

        from ogr_ui import themes
        from ogr_ui.i18n import current_language, set_language

        if not keys:
            return {}
        views = self.main.views
        views.ensure_loaded()
        app = QApplication.instance()
        dark = themes.current_theme(app) == "dark"
        window_language = current_language()
        other = language is not None and language != window_language
        before = views.area.active_key()
        out: dict[str, QImage] = {}
        try:
            if other:
                set_language(language)
            if dark:
                themes.apply_theme(app, "light")
            if dark or other:
                views.refresh()
            for key in keys:
                if key not in views.area.windows:
                    continue
                views.area.show_key(key)
                app.processEvents()
                out[key] = views.image()
        finally:
            if other:
                set_language(window_language)
            if before:
                views.area.show_key(before)
            if dark:
                themes.apply_theme(app, "dark")
            if dark or other:
                views.refresh()
        return out

    def language(self) -> str:
        return report_language(self.options().language)

    def generate(self) -> bool:
        """Make the report again; False when it was cancelled (the preview before stays). While it is made the status
        bar says so and the pointer waits (R01-10, RF-5)."""

        if self._generating:  # a call from the events let through below: the one running does it
            return False
        self._generating = True
        self.statusBar().clearMessage()
        self.busy_label.show()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            # the window is painted with the message before the pictures and the pages; no input of the user is
            # taken meanwhile
            QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
            return self._generate()
        finally:
            QApplication.restoreOverrideCursor()
            self.busy_label.hide()
            self._generating = False

    def _generate(self) -> bool:
        options = self.options()
        language = self.language()
        translate = report_translator(language)
        keys = self.chosen_figures()
        wanted = keys + (["all"] if options.cover_image and options.shown("cover") and "all" not in keys else [])
        images = self.capture(wanted, language)
        figures = [(figure_caption(k, translate), png_of(images[k])) for k in keys if k in images]
        cover = png_of(images["all"]) if "all" in images else None
        viewed = dict(getattr(self.main.views.state, "viewed", {}) or {})
        arguments = {"translate": translate, "language": language, "figures": figures, "cover_png": cover,
                     "viewed": viewed}
        try:
            found = run_task(self.main, lambda progress: self.main.run_raw("report_html", progress=progress,
                                                                           **arguments), tr("Report"))
        except TaskCancelled:
            self.statusBar().showMessage(tr("The report was not made again: cancelled"), 8000)
            return False
        except ProjectError as error:
            self.statusBar().showMessage(error.said.render(tr), 10000)
            return False
        pages = ReportPages(found, options, translate)
        found = self.main.run_raw("report_html", pages=pages.section_pages(), **arguments)  # the pages in the index
        self.found, self.pages = found, ReportPages(found, options, translate)
        self.printer.setPageLayout(page_layout(options.page_size))
        self.preview.updatePreview()
        self._fill_contents()
        pages = self.pages.page_count()  # review R01-23, RF-3: «1 page»
        self.statusBar().showMessage(tr("1 page") if pages == 1 else tr("{pages} pages").format(pages=pages), 5000)
        return True

    def _paint(self, printer) -> None:
        if self.pages is not None:
            self.pages.render(printer)

    def _fill_contents(self) -> None:
        self.contents.clear()
        pages = self.pages.section_pages()
        for section in self.found["sections"]:
            item = QListWidgetItem(tr("{title} — page {page}").format(title=section["title"],
                                                                      page=pages.get(section["key"], 1)))
            item.setData(Qt.ItemDataRole.UserRole, section["key"])
            self.contents.addItem(item)

    def go_to_section(self, key: str) -> int:
        page = self.pages.section_pages().get(key, 1) if self.pages is not None else 1
        self.preview.setCurrentPage(page)
        return page

    def _contents_clicked(self, item) -> None:
        self.go_to_section(item.data(Qt.ItemDataRole.UserRole))

    def find(self, text: str) -> list[int]:
        """RF-3: the pages where ``text`` is; the preview goes to the first."""

        pages = self.pages.find(text) if self.pages is not None else []
        if pages:
            self.preview.setCurrentPage(pages[0])
            self.search_result.setText(tr("On the pages {pages}").format(pages=", ".join(map(str, pages))))
        else:
            self.search_result.setText(tr("Not found") if text.strip() else "")
        return pages

    # ------------------------------------------------------------ writing it (RF-9, RF-15)

    def _said(self, said: Said | None, path: str) -> bool:
        if said is not None:
            self.statusBar().showMessage(said.render(tr), 15000)
            return False
        self.statusBar().showMessage(tr("Report written to {path}").format(path=path), 8000)
        return True

    def export_pdf(self, path: str | None = None) -> bool:
        path = path or questions.report_file(self, "pdf", self.found["title"] if self.found else "")
        if not path or self.pages is None:
            return False
        return self._said(self.pages.write_pdf(path), path)

    def save_html(self, path: str | None = None) -> bool:
        from ogr_suprablock.api.ops.report import write_text

        path = path or questions.report_file(self, "html", self.found["title"] if self.found else "")
        if not path or self.found is None:
            return False
        try:
            write_text(path, self.found["html"])
        except ProjectError as error:
            return self._said(error.said, path)
        return self._said(None, path)

    def print_report(self) -> bool:
        if self.pages is None:
            return False
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setPageLayout(page_layout(self.options().page_size))
        if not questions.print_dialog(self, printer):
            return False
        self.pages.print_to(printer)
        return True
