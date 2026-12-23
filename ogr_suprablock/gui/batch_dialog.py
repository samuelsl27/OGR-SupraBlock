# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«File > Batch Compute…» (spec 017, RF-12, RF-16, RF-17; decision 25).

The queue of projects and folders, the format of the results (Excel or CSV), the folder where they go (proposed next
to the first project, in view before «Compute»: nothing is written next to the projects without asking), «Compute»
in the background with its progress by file and Cancel (B2), the projects completed with their state and the
warnings. Not modal; what is grey says why (B6). As the reference program's dialog («File Queue», «Output File
Format», «Completed Files», «Warnings»), with the folder of output chosen.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
)

from ogr_ui.background import TaskCancelled, run_task
from ogr_ui.dialog_size import open_at_content_size
from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color

from ogr_suprablock.api.ops import call
from ogr_suprablock.core.messages import ProjectError, say
from ogr_suprablock.gui import questions
from ogr_suprablock.gui.main_window import text_of

PATH_ROLE = Qt.ItemDataRole.UserRole
#: the formats of the results: value and text (texts of the interface)
FORMATS = (("xlsx", "Excel workbook (.xlsx)"), ("csv", "CSV text (.csv)"))
#: the folder proposed for the results, next to the first project (a text of the interface)
DEFAULT_FOLDER = "Batch Results"
#: texts of the interface of the dialog
TEXTS = ("Batch Compute", "Each project of the queue is computed apart and is not changed: its results, a sheet or a "
         "section per failure with a row per block, go to the folder of the results, with a summary of every project.",
         "Queue:", "Add Projects…", "Add Folder…", "Remove", "Clear", "Results format:", "Results folder:", "Browse…",
         "Compute", "Open Results Folder", "Close", "Completed:", "Warnings:", "{folder} (its projects)",
         "Add projects or a folder to the queue", "Choose the folder of the results",
         "Choose the projects to take out of the queue", "The queue is empty", "Compute first",
         "Add Projects", "Add Folder", "Results Folder", "Summary: {path}", "Computing", *[t for _k, t in FORMATS],
         DEFAULT_FOLDER)


def run_batch(window, **arguments) -> dict:
    """``batch_run`` with the dialog of progress of ``window`` (by file): its Cancel stops the batch between projects
    (and within the calculation of one), which writes what it did and says it was cancelled."""

    def task(progress):
        worker = getattr(window, "task_worker", None)

        def gentle(done: int, total: int) -> None:
            if progress is None:
                return
            try:
                progress(done, total)
            except TaskCancelled:
                pass  # the batch sees the stop by «cancelled» and writes what it did

        cancelled = (lambda: worker.stop.is_set()) if worker is not None else (lambda: False)
        return call(window.app.workspace, "batch_run", cancelled=cancelled, progress=gentle, **arguments)

    return run_task(window, task, tr("Computing"))


class _PathEdit(QLineEdit):
    """A line whose Enter adds its path and goes no further: the default button of the dialog computes."""

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().keyPressEvent(event)
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            event.accept()


class BatchDialog(QDialog):
    def __init__(self, window) -> None:
        super().__init__(window)
        self.window_of = window
        self.result: dict | None = None
        self.setWindowTitle(tr("Batch Compute"))
        layout = QVBoxLayout(self)
        intro = QLabel(tr(TEXTS[1]))
        intro.setWordWrap(True)
        layout.addWidget(intro)
        layout.addWidget(QLabel(tr("Queue:")))
        row = QHBoxLayout()
        self.queue = QListWidget()
        self.queue.setObjectName("batch_queue")
        self.queue.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.queue.itemSelectionChanged.connect(self._check)
        row.addWidget(self.queue, 1)
        side = QVBoxLayout()
        self.add_files_button = QPushButton(tr("Add Projects…"))
        self.add_files_button.clicked.connect(lambda: self.add_files())
        self.add_folder_button = QPushButton(tr("Add Folder…"))
        self.add_folder_button.clicked.connect(lambda: self.add_folder())
        self.remove_button = QPushButton(tr("Remove"))
        self.remove_button.clicked.connect(self.remove)
        self.clear_button = QPushButton(tr("Clear"))
        self.clear_button.clicked.connect(self.clear)
        for button in (self.add_files_button, self.add_folder_button, self.remove_button, self.clear_button):
            side.addWidget(button)
        side.addStretch(1)
        row.addLayout(side)
        layout.addLayout(row, 1)
        # review R02-23, RF-10: the picker of folders is that of the system; here a path is written or pasted
        typed = QHBoxLayout()
        typed.addWidget(QLabel(tr("Path:")))
        self.path = _PathEdit()
        self.path.setObjectName("batch_path")
        self.path.setPlaceholderText(tr("Write or paste the path of a folder or a project"))
        self.path.textChanged.connect(lambda *_: self.path_reason.setText(""))
        self.path.returnPressed.connect(self.add_path)
        typed.addWidget(self.path, 1)
        self.add_path_button = QPushButton(tr("Add"))
        self.add_path_button.setAutoDefault(False)
        self.add_path_button.clicked.connect(lambda: self.add_path())
        typed.addWidget(self.add_path_button)
        layout.addLayout(typed)
        self.path_reason = QLabel()
        self.path_reason.setObjectName("batch_path_reason")
        self.path_reason.setStyleSheet(f"color: {theme_color('error')};")
        layout.addWidget(self.path_reason)
        grid = QGridLayout()
        grid.addWidget(QLabel(tr("Results format:")), 0, 0)
        self.kind = QComboBox()
        self.kind.setObjectName("batch_format")
        for value, text in FORMATS:
            self.kind.addItem(tr(text), value)
        grid.addWidget(self.kind, 0, 1, 1, 2)
        grid.addWidget(QLabel(tr("Results folder:")), 1, 0)
        self.folder = QLineEdit()
        self.folder.setObjectName("batch_folder")
        self.folder.textChanged.connect(self._check)
        grid.addWidget(self.folder, 1, 1)
        browse = QPushButton(tr("Browse…"))
        browse.clicked.connect(self._browse)
        grid.addWidget(browse, 1, 2)
        grid.setColumnStretch(1, 1)
        layout.addLayout(grid)
        buttons = QHBoxLayout()
        self.compute_button = QPushButton(tr("Compute"))
        self.compute_button.setObjectName("batch_compute")
        self.compute_button.setDefault(True)
        self.compute_button.clicked.connect(lambda: self.compute())
        self.open_button = QPushButton(tr("Open Results Folder"))
        self.open_button.clicked.connect(self.open_folder)
        close = QPushButton(tr("Close"))
        close.clicked.connect(self.close)
        buttons.addWidget(self.compute_button)
        buttons.addWidget(self.open_button)
        buttons.addStretch(1)
        buttons.addWidget(close)
        layout.addLayout(buttons)
        lists = QHBoxLayout()
        done = QVBoxLayout()
        done.addWidget(QLabel(tr("Completed:")))
        self.completed = QListWidget()
        self.completed.setObjectName("batch_completed")
        done.addWidget(self.completed)
        lists.addLayout(done, 1)
        told = QVBoxLayout()
        told.addWidget(QLabel(tr("Warnings:")))
        self.warnings = QListWidget()
        self.warnings.setObjectName("batch_warnings")
        self.warnings.setWordWrap(True)
        told.addWidget(self.warnings)
        lists.addLayout(told, 2)
        layout.addLayout(lists, 1)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self._check()
        open_at_content_size(self, QSize(760, 560))

    # -------------------------------------------------------- the queue (RF-12)

    def paths(self) -> list[str]:
        return [self.queue.item(i).data(PATH_ROLE) for i in range(self.queue.count())]

    def _add(self, path: str, text: str) -> None:
        if path in self.paths():
            return
        item = QListWidgetItem(text)
        item.setData(PATH_ROLE, path)
        item.setToolTip(path)
        self.queue.addItem(item)
        if not self.folder.text().strip():  # decision 18: proposed next to the first project, in view
            base = Path(path) if Path(path).is_dir() else Path(path).parent
            self.folder.setText(str(base / tr(DEFAULT_FOLDER)))

    def add_files(self, paths=None) -> None:
        for path in paths if paths is not None else questions.project_paths(self.window_of, self):
            self._add(str(Path(path)), Path(path).name)
        self._check()

    def add_folder(self, folder=None) -> None:
        folder = folder if folder is not None else questions.folder_path(self.window_of, tr("Add Folder"), self)
        if folder:
            self._add(str(Path(folder)), tr("{folder} (its projects)").format(folder=Path(folder).name))
        self._check()

    def add_path(self) -> bool:
        """Review R02-23, RF-10: the folder or the project of the path written, as «Add Folder…» and «Add Projects…» add
        them; one that is neither stays written, with its reason. Whether it was added."""

        text = self.path.text().strip().strip('"').strip()  # Explorer copies a path between quotes
        if not text:
            return False
        path = Path(text).expanduser()
        try:
            folder, project = path.is_dir(), path.is_file() and path.suffix.lower() == ".ogrsb"
        except (OSError, ValueError):  # a text that is no path
            folder = project = False
        if not folder and not project:
            self.path_reason.setText(tr("It is not a folder nor a project (.ogrsb)"))
            return False
        path = path.resolve()
        self.add_folder(str(path)) if folder else self.add_files([str(path)])
        self.path.clear()
        return True

    def remove(self) -> None:
        for item in self.queue.selectedItems():
            self.queue.takeItem(self.queue.row(item))
        self._check()

    def clear(self) -> None:
        self.queue.clear()
        self._check()

    def _browse(self) -> None:
        path = questions.folder_path(self.window_of, tr("Results Folder"), self)
        if path:
            self.folder.setText(path)

    def _check(self) -> None:
        """B6: what is grey says why."""

        some = self.queue.count() > 0
        folder = bool(self.folder.text().strip())
        self.compute_button.setEnabled(some and folder)
        self.compute_button.setToolTip("" if some and folder else tr("Add projects or a folder to the queue")
                                       if not some else tr("Choose the folder of the results"))
        chosen = bool(self.queue.selectedItems())
        self.remove_button.setEnabled(chosen)
        self.remove_button.setToolTip("" if chosen else tr("Choose the projects to take out of the queue"))
        self.clear_button.setEnabled(some)
        self.clear_button.setToolTip("" if some else tr("The queue is empty"))
        done = self.result is not None
        self.open_button.setEnabled(done)
        self.open_button.setToolTip("" if done else tr("Compute first"))

    # -------------------------------------------------------- the run (RF-13 to RF-17)

    def compute(self) -> dict | None:
        self.completed.clear()
        self.warnings.clear()
        try:
            result = run_batch(self.window_of, paths=self.paths(), output_folder=self.folder.text().strip(),
                               kind=self.kind.currentData(), translate=tr)
        except TaskCancelled:
            self.warnings.addItem(text_of(say("compute.cancelled")))
            return None
        except ProjectError as error:
            self.warnings.addItem(text_of(error.said))
            return None
        self.result = result
        for entry in result["projects"]:
            self.completed.addItem(f"{entry['name']}: {entry['state_text']}")
            for why in ([entry["reason"]] if entry.get("reason") else []) + list(entry.get("warnings") or []):
                self.warnings.addItem(f"{entry['name']}: {why}")
        if result["cancelled"]:
            self.warnings.addItem(text_of(say("compute.cancelled")))
        self.completed.addItem(tr("Summary: {path}").format(path=Path(result["summary"]).name))
        self._check()
        return result

    def open_folder(self) -> None:
        if self.result is not None:
            questions.reveal(Path(self.result["output_folder"]))
