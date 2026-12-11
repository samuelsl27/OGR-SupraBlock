# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The editor of the filters of results (spec 010, RF-13; plan, «Filtro como árbol»).

The named filters of the project in a list (add, copy, delete, import from and export to ``.ogrsbfilter``), and the
filter chosen as a tree of «and»/«or» groups and conditions field–operator–value on any column or on the failure, with
how many blocks of each failure pass. The filter applied is chosen beside them. Apply or OK is one step «Result
filters»; nothing is filtered until then.
"""

from __future__ import annotations

import copy
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ogr_ui.i18n import tr
from ogr_ui.numbers import read_number

from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.views.filters import (
    ANALYSIS_FIELD,
    OPERATORS,
    TEXT_OPERATORS,
    filter_file,
    is_text_field,
    read_filter,
    read_filter_file,
)
from ogr_suprablock.gui.views.common import ANALYSES, analysis_name
from ogr_suprablock.gui.views.table import SelectingEdit

_OPERATOR_TEXT = {"=": "=", "!=": "≠", "<": "<", "<=": "≤", ">": ">", ">=": "≥"}


class FiltersEditor(QWidget):
    changed = Signal()

    def __init__(self, filters: list, applied: str, fields: dict, counter=None, parent=None) -> None:
        super().__init__(parent)
        self.filters = copy.deepcopy(list(filters))
        self.fields = fields
        self.counter = counter
        self.current = -1
        self._loading = False
        self.names = QListWidget()
        self.names.currentRowChanged.connect(self._choose)
        self.add_button = QPushButton(tr("Add"))
        self.copy_button = QPushButton(tr("Copy"))
        self.delete_button = QPushButton(tr("Delete"))
        self.import_button = QPushButton(tr("Import…"))
        self.export_button = QPushButton(tr("Export…"))
        self.add_button.clicked.connect(self.add_filter)
        self.copy_button.clicked.connect(self.copy_filter)
        self.delete_button.clicked.connect(self.delete_filter)
        self.import_button.clicked.connect(self._import)
        self.export_button.clicked.connect(self._export)
        left_buttons = QHBoxLayout()
        for button in (self.add_button, self.copy_button, self.delete_button):
            left_buttons.addWidget(button)
        file_buttons = QHBoxLayout()
        for button in (self.import_button, self.export_button):
            file_buttons.addWidget(button)
        left = QVBoxLayout()
        left.addWidget(self.names, 1)
        left.addLayout(left_buttons)
        left.addLayout(file_buttons)
        self.name = QLineEdit()
        self.name.textEdited.connect(self._renamed)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setColumnCount(1)
        self.condition_button = QPushButton(tr("+ Condition"))
        self.group_button = QPushButton(tr("+ Group"))
        self.remove_button = QPushButton(tr("Remove"))
        self.condition_button.clicked.connect(lambda: self._add_item("condition"))
        self.group_button.clicked.connect(lambda: self._add_item("group"))
        self.remove_button.clicked.connect(self._remove_item)
        tree_buttons = QHBoxLayout()
        for button in (self.condition_button, self.group_button, self.remove_button):
            tree_buttons.addWidget(button)
        tree_buttons.addStretch(1)
        self.counts = QLabel()
        self.counts.setObjectName("filter_counts")
        self.counts.setWordWrap(True)
        self.applied = QComboBox()
        form = QFormLayout()
        form.addRow(tr("Name:"), self.name)
        right = QVBoxLayout()
        right.addLayout(form)
        right.addWidget(self.tree, 1)
        right.addLayout(tree_buttons)
        right.addWidget(self.counts)
        applied_row = QFormLayout()
        applied_row.addRow(tr("Filter applied:"), self.applied)
        right.addLayout(applied_row)
        body = QHBoxLayout(self)
        body.setContentsMargins(0, 0, 0, 0)
        body.addLayout(left, 1)
        body.addLayout(right, 2)
        self._fill_names()
        self._fill_applied(applied)
        self.names.setCurrentRow(0 if self.filters else -1)
        self._gate()

    # ------------------------------------------------------------ the list of filters

    def _fill_names(self) -> None:
        self.names.blockSignals(True)
        self.names.clear()
        for found in self.filters:
            self.names.addItem(found["name"])
        self.names.blockSignals(False)

    def _fill_applied(self, applied: str) -> None:
        self.applied.blockSignals(True)
        self.applied.clear()
        self.applied.addItem(tr("<No Filter>"), "")
        for found in self.filters:
            self.applied.addItem(found["name"], found["name"])
        self.applied.setCurrentIndex(max(0, self.applied.findData(applied)))
        self.applied.blockSignals(False)
        self.applied.currentIndexChanged.connect(lambda *_: self.changed.emit())

    def _free_name(self, base: str) -> str:
        taken = {f["name"] for f in self.filters}
        name, n = base, 2
        while name in taken:
            name, n = f"{base} ({n})", n + 1
        return name

    def add_filter(self) -> None:
        self.filters.append({"name": self._free_name(tr("Filter")), "root": {
            "mode": "and", "items": [{"field": "fs", "operator": "<", "value": 1.0}]}})
        self._after_list_change(len(self.filters) - 1)

    def copy_filter(self) -> None:
        if self.current < 0:
            return
        found = copy.deepcopy(self.filters[self.current])
        found["name"] = self._free_name(found["name"])
        self.filters.append(found)
        self._after_list_change(len(self.filters) - 1)

    def delete_filter(self) -> None:
        if self.current < 0:
            return
        del self.filters[self.current]
        self._after_list_change(min(self.current, len(self.filters) - 1))

    def _after_list_change(self, row: int) -> None:
        applied = self.applied.currentData() or ""
        self._fill_names()
        self._fill_applied(applied if any(f["name"] == applied for f in self.filters) else "")
        self.current = -1
        self.names.setCurrentRow(row)
        self._choose(row)
        self.changed.emit()

    def _renamed(self, text: str) -> None:
        if self.current < 0:
            return
        old = self.filters[self.current]["name"]
        self.filters[self.current]["name"] = text
        self.names.item(self.current).setText(text)
        index = self.applied.findData(old)
        if index > 0:
            self.applied.setItemText(index, text)
            self.applied.setItemData(index, text)
        self.changed.emit()

    def _choose(self, row: int) -> None:
        self.current = row
        self._loading = True
        self.tree.clear()
        if 0 <= row < len(self.filters):
            found = self.filters[row]
            self.name.setText(found["name"])
            self._add_tree(None, found["root"])
            self.tree.expandAll()
        else:
            self.name.clear()
        self._loading = False
        self._gate()
        self._count()

    # ------------------------------------------------------------ the tree of a filter

    def _add_tree(self, parent, data) -> QTreeWidgetItem:
        item = QTreeWidgetItem()
        if parent is None:
            self.tree.addTopLevelItem(item)
        else:
            parent.addChild(item)
        if "mode" in data:
            item.setData(0, Qt.ItemDataRole.UserRole, {"mode": data["mode"]})
            combo = QComboBox()
            combo.addItem(tr("All of these (and)"), "and")
            combo.addItem(tr("Any of these (or)"), "or")
            combo.setCurrentIndex(combo.findData(data["mode"]))
            combo.currentIndexChanged.connect(lambda *_a, i=item, c=combo: self._set(i, {"mode": c.currentData()}))
            self.tree.setItemWidget(item, 0, combo)
            for child in data["items"]:
                self._add_tree(item, child)
        else:
            item.setData(0, Qt.ItemDataRole.UserRole, dict(data))
            self.tree.setItemWidget(item, 0, self._condition_widget(item, data))
        return item

    def _condition_widget(self, item, data) -> QWidget:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        field = QComboBox()
        for key, title in self.fields.items():
            field.addItem(tr(title), key)
        field.setCurrentIndex(max(0, field.findData(data["field"])))
        operator = QComboBox()
        value_box = SelectingEdit()
        analysis = QComboBox()
        for key in ANALYSES:
            analysis.addItem(analysis_name(key), key)

        def operators_for(key):
            operator.blockSignals(True)
            current = operator.currentData() or data["operator"]
            operator.clear()
            for op in (TEXT_OPERATORS if is_text_field(key) else OPERATORS):
                operator.addItem(_OPERATOR_TEXT[op], op)
            operator.setCurrentIndex(max(0, operator.findData(current)))
            operator.blockSignals(False)
            value_box.setVisible(key != ANALYSIS_FIELD)
            analysis.setVisible(key == ANALYSIS_FIELD)

        operators_for(data["field"])
        if data["field"] == ANALYSIS_FIELD:
            analysis.setCurrentIndex(max(0, analysis.findData(data["value"])))
        else:
            value_box.setText(str(data["value"]) if not isinstance(data["value"], float) else f"{data['value']:g}")

        def changed(*_args):
            key = field.currentData()
            operators_for(key)
            if key == ANALYSIS_FIELD:
                value = analysis.currentData()
            elif is_text_field(key):
                value = value_box.text()
            else:
                try:
                    value = read_number(value_box.text())
                except ValueError:
                    value = value_box.text()  # refused by invalid_reason
            self._set(item, {"field": key, "operator": operator.currentData(), "value": value})

        field.currentIndexChanged.connect(changed)
        operator.currentIndexChanged.connect(changed)
        value_box.textEdited.connect(changed)
        analysis.currentIndexChanged.connect(changed)
        layout.addWidget(field, 2)
        layout.addWidget(operator, 0)
        layout.addWidget(value_box, 1)
        layout.addWidget(analysis, 1)
        return row

    def _set(self, item, data) -> None:
        if self._loading:
            return
        item.setData(0, Qt.ItemDataRole.UserRole, data)
        self._store()

    def _read_tree(self, item) -> dict:
        data = dict(item.data(0, Qt.ItemDataRole.UserRole))
        if "mode" in data:
            data["items"] = [self._read_tree(item.child(i)) for i in range(item.childCount())]
        return data

    def _store(self) -> None:
        if self.current < 0 or self.tree.topLevelItemCount() == 0:
            return
        self.filters[self.current]["root"] = self._read_tree(self.tree.topLevelItem(0))
        self._gate()
        self._count()
        self.changed.emit()

    def _add_item(self, kind: str) -> None:
        if self.current < 0:
            return
        selected = self.tree.currentItem() or self.tree.topLevelItem(0)
        while selected is not None and "mode" not in selected.data(0, Qt.ItemDataRole.UserRole):
            selected = selected.parent()
        if selected is None:
            return
        data = {"mode": "or", "items": [{"field": "fs", "operator": "<", "value": 1.0}]} if kind == "group" else \
            {"field": "fs", "operator": "<", "value": 1.0}
        self._loading = True
        added = self._add_tree(selected, data)
        self._loading = False
        selected.setExpanded(True)
        added.setExpanded(True)
        self._store()

    def _remove_item(self) -> None:
        item = self.tree.currentItem()
        if item is None or item.parent() is None:
            return  # the root group stays
        item.parent().removeChild(item)
        self._store()

    # ------------------------------------------------------------ files

    def _import(self) -> None:
        from ogr_suprablock.gui import questions

        path = questions.filter_file(self, save=False)
        if not path:
            return
        try:
            found = read_filter_file(Path(path).read_bytes(), Path(path).name)
        except (OSError, ProjectError) as error:
            self.counts.setText(error.said.render(tr) if isinstance(error, ProjectError) else str(error))
            return
        from ogr_suprablock.core.views.filters import write_filter

        data = write_filter(found)
        data["name"] = self._free_name(data["name"])
        self.filters.append(data)
        self._after_list_change(len(self.filters) - 1)

    def _export(self) -> None:
        from ogr_suprablock.gui import questions

        if self.current < 0 or self.invalid_reason():
            return
        path = questions.filter_file(self, save=True, name=self.filters[self.current]["name"])
        if path:
            Path(path).write_bytes(filter_file(read_filter(self.filters[self.current], "filter")))

    # ------------------------------------------------------------ checking and counting

    def _gate(self) -> None:
        has = self.current >= 0
        for button in (self.copy_button, self.delete_button, self.export_button, self.condition_button,
                       self.group_button, self.remove_button):
            button.setEnabled(has)
        self.name.setEnabled(has)

    def _count(self) -> None:
        if self.counter is None or self.current < 0:
            self.counts.setText("")
            return
        try:
            found = self.counter(self.filters[self.current])
        except ProjectError as error:
            self.counts.setText(error.said.render(tr))
            return
        parts = [tr("{analysis} {shown} of {total}").format(analysis=analysis_name(a), shown=n, total=m)
                 for a, (n, m) in found.items()]
        self.counts.setText(tr("Matching blocks: {counts}").format(counts=" · ".join(parts)) if parts else
                            tr("There are no results to count"))

    def values(self) -> dict:
        return {"filters": copy.deepcopy(self.filters), "applied": self.applied.currentData() or ""}

    def invalid_reason(self) -> str:
        names = set()
        for i, found in enumerate(self.filters):
            try:
                read_filter(found, f"filters[{i}]")
            except ProjectError as error:
                return error.said.render(tr)
            if found["name"] in names:
                return tr("There is already a filter called «{name}»").format(name=found["name"])
            names.add(found["name"])
        return ""
