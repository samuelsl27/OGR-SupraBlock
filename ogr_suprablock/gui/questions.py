# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The few questions the window asks and waits for (spec 001, RF-10, RF-11, RF-15, RF-16).

They are modal: a test cannot answer them (AGENTS.md, no modal dialogs in tested code; the suite's
runner makes them fail). So the window asks through these functions only, and a test puts its
answer in their place and gives the originals back after (rule 5). B9: only what cannot be undone
is asked — losing unsaved changes, overwriting a file changed by someone else.
"""

from __future__ import annotations

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QMessageBox, QWidget

from ogr_ui import file_folders
from ogr_ui.i18n import tr

SAVE, DISCARD, CANCEL, OVERWRITE, SAVE_AS = "save", "discard", "cancel", "overwrite", "save_as"


def _filters() -> str:
    return tr("OGR SupraBlock projects (*.ogrsb)")


def owner_of(widget):
    """The project window a dialog belongs to, whose folders a file dialog starts in (review R01-15, RF-2): the
    dialogs of the joints, the filters, the phreatic surface and the report window have none of their own, and
    their file dialogs went to Documents. ``widget`` itself when it belongs to none."""

    from ogr_suprablock.gui.main_window import MainWindow

    found = widget
    while found is not None and not isinstance(found, MainWindow):
        found = found.parentWidget()
    return found if found is not None else widget


def _open_name(window, title: str, filters: str):
    owner = owner_of(window)
    return file_folders.get_open_file_name(owner, title, filters, parent=None if owner is window else window)


def _save_name(window, title: str, filters: str, name: str = ""):
    owner = owner_of(window)
    return file_folders.get_save_file_name(owner, title, filters, name, parent=None if owner is window else window)


def ask_unsaved(parent: QWidget, name: str) -> str:
    """RF-15: SAVE, DISCARD or CANCEL for a project with unsaved changes."""

    box = QMessageBox(QMessageBox.Icon.Warning, tr("Unsaved changes"),
                      tr("«{name}» has changes that are not saved.").format(name=name),
                      QMessageBox.StandardButton.NoButton, parent)
    save = box.addButton(tr("Save"), QMessageBox.ButtonRole.AcceptRole)
    discard = box.addButton(tr("Don't Save"), QMessageBox.ButtonRole.DestructiveRole)
    box.addButton(tr("Cancel"), QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(save)
    box.exec()
    clicked = box.clickedButton()
    return SAVE if clicked is save else DISCARD if clicked is discard else CANCEL


def ask_changed_on_disk(parent: QWidget, name: str) -> str:
    """RF-11: OVERWRITE, SAVE_AS or CANCEL when the file changed on disk since it was read."""

    box = QMessageBox(QMessageBox.Icon.Warning, tr("File changed on disk"),
                      tr("«{name}» has changed on disk since it was opened or saved. Saving now would "
                         "replace those changes.").format(name=name),
                      QMessageBox.StandardButton.NoButton, parent)
    save_as = box.addButton(tr("Save As…"), QMessageBox.ButtonRole.AcceptRole)
    overwrite = box.addButton(tr("Overwrite"), QMessageBox.ButtonRole.DestructiveRole)
    box.addButton(tr("Cancel"), QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(save_as)
    box.exec()
    clicked = box.clickedButton()
    return OVERWRITE if clicked is overwrite else SAVE_AS if clicked is save_as else CANCEL


def tell_error(parent: QWidget, title: str, text: str) -> None:
    """A file that cannot be read or written: what and why (RF-9, RF-10)."""

    QMessageBox.warning(parent, title, text)


def open_path(window) -> str:
    """The file chosen to open, or ''."""

    path, _ = _open_name(window, tr("Open Project"), _filters())
    return path


def save_path(window, name: str) -> str:
    """The file chosen to save in, or ''; with the extension when the user left it out."""

    path, _ = _save_name(window, tr("Save Project As"), _filters(), name)
    if path and not path.lower().endswith(".ogrsb"):
        path += ".ogrsb"
    return path


def joint_file(window) -> str:
    """The file of joints chosen to import (spec 003, RF-18), or ''. The filters name no extension of
    the reference programs (rule 9; spec 001, decision 37): OGR-CoreBlock reads a file by its content.
    So the first filter, the one chosen, shows every file and says in words what is read (review R01-19,
    RF-1): with «CSV tables» first, the stereonet project was not seen. Qt takes the patterns from the
    last parenthesis, so the words go before it."""

    path, _ = _open_name(window, tr("Import Joints"),
                         tr("Joint files: CSV tables and stereonet projects and results (*)") + ";;" + tr("CSV tables (*.csv)"))
    return path


def points_file(window) -> str:
    """The text or CSV file of the points of the phreatic surface to import (spec 007, RF-19), or ''."""

    path, _ = _open_name(window, tr("Import Phreatic Surface"),
                                              tr("Text and CSV files (*.txt *.csv)") + ";;" + tr("All files (*)"))
    return path


def reveal(folder) -> None:
    """«Open File Location»: the folder in the system's file explorer (RF-17)."""

    QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))


def table_file(window, name: str) -> str:
    """Where to export a table (spec 010, RF-16, RF-25), or ''; CSV or Excel by the filter chosen or the extension."""

    csv_filter, excel_filter = tr("CSV tables (*.csv)"), tr("Excel workbooks (*.xlsx)")
    path, chosen = _save_name(window, tr("Export Table"), csv_filter + ";;" + excel_filter, name)
    if path and not path.lower().endswith((".csv", ".xlsx")):
        path += ".xlsx" if chosen == excel_filter else ".csv"
    return path


def filter_file(window, save: bool, name: str = "") -> str:
    """A file of a filter of results to export or import (spec 010, RF-13), or ''."""

    filters = tr("Filters of results (*.ogrsbfilter)")
    if save:
        path, _ = _save_name(window, tr("Export Filter"), filters, name)
        if path and not path.lower().endswith(".ogrsbfilter"):
            path += ".ogrsbfilter"
        return path
    path, _ = _open_name(window, tr("Import Filter"), filters + ";;" + tr("All files (*)"))
    return path


def colour(window, initial: str) -> str:
    """A colour chosen from ``initial`` (spec 010, RF-23), ``#rrggbb``, or '' when cancelled."""

    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QColorDialog

    chosen = QColorDialog.getColor(QColor(initial), window, tr("Choose a Colour"))
    return chosen.name() if chosen.isValid() else ""


def many_samples_text(samples: int, minutes: float) -> str:
    """The question of :func:`ask_many_samples`: the minutes rounded, never fewer than one, and «1 minute» in the
    singular (review R01-23, RF-3)."""

    shown = f"{max(minutes, 1.0):.0f}"
    if shown == "1":
        return tr("{samples} samples may take about 1 minute for each failure. Compute them?").format(samples=samples)
    return tr("{samples} samples may take about {minutes} minutes for each failure. Compute them?").format(
        samples=samples, minutes=shown)


def ask_many_samples(window, samples: int, minutes: float) -> bool:
    """Spec 012 (casos límite): whether to compute more than 100 000 samples, said by the time it may take."""

    box = QMessageBox(QMessageBox.Icon.Question, tr("Many samples"), many_samples_text(samples, minutes),
                      QMessageBox.StandardButton.NoButton, window)
    compute = box.addButton(tr("Compute"), QMessageBox.ButtonRole.AcceptRole)
    box.addButton(tr("Cancel"), QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(compute)
    box.exec()
    return box.clickedButton() is compute


def image_file(window) -> str:
    """The picture to put in the report (review R02-25, RF-3), or ''."""

    path, _ = _open_name(window, tr("Add Picture"), tr("PNG and JPEG pictures (*.png *.jpg *.jpeg)"))
    return path


def report_file(window, kind: str, name: str = "") -> str:
    """Where to write the report (spec 016, RF-9): «pdf» or «html»; '' when cancelled."""

    filters = {"pdf": tr("PDF documents (*.pdf)"), "html": tr("HTML pages (*.html)")}
    path, _ = _save_name(window, tr("Export Report"), filters[kind], name)
    if path and not path.lower().endswith(f".{kind}"):
        path += f".{kind}"
    return path


def geometry_file(window, name: str = "") -> tuple[str, str, bool]:
    """Where to write the 3D geometry, which blocks and how (spec 016, RF-12, decision 13): (path, «viewed» or
    «table», whether each failure goes apart with its own slope), ('', '', False) when cancelled; DXF or OBJ by the
    filter chosen or the extension."""

    from PySide6.QtWidgets import QInputDialog

    dxf, obj = tr("DXF drawings (*.dxf)"), tr("OBJ models (*.obj)")
    path, chosen = _save_name(window, tr("Export 3D Geometry"), dxf + ";;" + obj, name)
    if not path:
        return "", "", False
    if not path.lower().endswith((".dxf", ".obj")):
        path += ".obj" if chosen == obj else ".dxf"
    options = [("viewed", True, tr("The block in view of each failure, the failures side by side")),
               ("viewed", False, tr("The block in view of each failure, all in their place in the slope")),
               ("table", True, tr("Every block of the table (with the filter applied), the failures side by side")),
               ("table", False, tr("Every block of the table (with the filter applied), all in their place"))]
    picked, ok = QInputDialog.getItem(window, tr("Export 3D Geometry"), tr("Blocks:"), [o[2] for o in options], 0,
                                      False)
    if not ok:
        return "", "", False
    blocks, separate, _text = next(o for o in options if o[2] == picked)
    return path, blocks, separate


def print_dialog(window, printer) -> bool:
    """The printer dialog of the system (spec 016, RF-9); whether to print."""

    from PySide6.QtPrintSupport import QPrintDialog

    return QPrintDialog(printer, window).exec() == QPrintDialog.DialogCode.Accepted


def print_preview(window, paint) -> bool:
    """The preview of the printing of a view, with its printer dialog (spec 016, RF-13); ``paint(printer)`` draws it."""

    from PySide6.QtPrintSupport import QPrinter, QPrintPreviewDialog

    from ogr_suprablock.gui.report.printing import landscape_layout

    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setPageLayout(landscape_layout())
    dialog = QPrintPreviewDialog(printer, window)
    dialog.paintRequested.connect(paint)
    return dialog.exec() == QPrintPreviewDialog.DialogCode.Accepted


def project_paths(window, parent=None) -> list[str]:
    """The projects chosen to add to the queue of the batch (spec 017, RF-12), or []."""

    from PySide6.QtWidgets import QFileDialog

    window = owner_of(window)  # R01-15, RF-2
    paths, _ = QFileDialog.getOpenFileNames(parent or window, tr("Add Projects"), file_folders.start_folder(window),
                                            _filters())
    if paths:
        file_folders.remember_folder(window, paths[0])
    return list(paths)


def folder_path(window, title: str, parent=None) -> str:
    """A folder chosen (the projects of a folder, or where the results of the batch go: spec 017, RF-12), or ''."""

    from PySide6.QtWidgets import QFileDialog

    window = owner_of(window)  # R01-15, RF-2
    path = QFileDialog.getExistingDirectory(parent or window, title, file_folders.start_folder(window))
    if path:
        window._last_folder = path
    return path
