# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Columns that read whole (R01-14).

Qt's own fitting of a column to its content (``ResizeToContents``, ``resizeColumnsToContents``) measures a box in a
cell by what the box asks for, not by the text it shows, and does not measure again when that text changes; a column
«stretched» takes what is left over even when that is less than its content; and a header on one line sets the width
of a column of short numbers. The tables cut their numbers and headers with room to spare (R01-14, «Reevaluación»).

``fit_columns(view)`` gives each column the width of its content and of its header (RF-1): every row up to
:data:`SAMPLE`, beyond that as many spread over the table, and the rows the model names (``widest_rows``); in a box
of a cell, the text it shows (RF-3). The room left over is shared among the «elastic» columns; when there is none
the table scrolls and keeps every width. A header wider than its content goes on two lines, and when it still does
not fit (a column narrowed by hand) its tooltip gives it whole (RF-2). A column the user resizes keeps its width
until the columns of the table change.

Local copy, asked of OGR-GUI (``Promps/2026_12_16_suprablock_pide_ogr_gui_columnas_que_caben.md``): it goes when
the common one comes.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QRect, QSize, Qt, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView,
    QAbstractScrollArea,
    QAbstractSpinBox,
    QComboBox,
    QHeaderView,
    QLabel,
    QStyle,
    QStyleOptionComboBox,
    QStyleOptionFrame,
    QStyleOptionHeaderV2,
    QStyleOptionSpinBox,
    QStyleOptionViewItem,
    QToolTip,
)

#: the rows measured: all of them up to this many; beyond, this many spread over the table (spec, «Casos límite»)
SAMPLE = 500


class FittedHeader(QHeaderView):
    """A horizontal header whose labels may go on two lines (RF-2).

    The model keeps giving the whole label (the export, the report and the tests read it): the break is only painted
    and measured here. A label that does not fit in its section is given whole in the tooltip, unless the model has
    a tooltip of its own.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.setSectionsClickable(True)
        self.setHighlightSections(True)
        self._broken: dict[int, tuple[str, str]] = {}  # logical index: (the label, the label on two lines)
        #: a mouse button is down on the header: a section resized now is resized by the user
        self.pressed = False

    # ---- the label
    def label(self, logical: int) -> str:
        model = self.model()
        value = model.headerData(logical, self.orientation(), Qt.ItemDataRole.DisplayRole) if model else None
        return "" if value is None else str(value)

    def shown_text(self, logical: int) -> str:
        """The label as it is painted: on two lines when it is broken."""

        label = self.label(logical)
        broken = self._broken.get(logical)
        return broken[1] if broken is not None and broken[0] == label else label

    def set_broken(self, broken: dict[int, str]) -> None:
        """The labels to paint on two lines (``logical: "first\\nsecond"``); the others on one."""

        found = {logical: (self.label(logical), text) for logical, text in broken.items()}
        if found == self._broken:
            return
        self._broken = found
        if self.count():
            # the cached size hint (and so the height of the header) is taken again; the table moves its rows down
            self.headerDataChanged(self.orientation(), 0, self.count() - 1)
            self.geometriesChanged.emit()

    def need(self, logical: int, text: str) -> QSize:
        """The size the section ``logical`` needs to show ``text`` (a line break in it, two lines), with the room of
        the sort indicator as Qt gives it."""

        option = QStyleOptionHeaderV2()
        self.initStyleOption(option)
        QHeaderView.initStyleOptionForIndex(self, option, logical)
        option.text = text
        size = self.style().sizeFromContents(QStyle.ContentsType.CT_HeaderSection, option, QSize(), self)
        if self.isSortIndicatorShown():
            # as QHeaderView::sectionSizeFromContents: the height of one line and the margin, beside the label
            option.text = text.split("\n")[0]
            one = self.style().sizeFromContents(QStyle.ContentsType.CT_HeaderSection, option, QSize(), self)
            size.setWidth(size.width() + one.height() + self.style().pixelMetric(
                QStyle.PixelMetric.PM_HeaderMargin, option, self))
        return size

    # ---- Qt
    def initStyleOptionForIndex(self, option, logical: int) -> None:  # noqa: N802 (Qt API)
        super().initStyleOptionForIndex(option, logical)
        shown = self.shown_text(logical)
        if "\n" in shown:
            # Qt elides the label as one line: each line is elided here, to the width of the section
            room = max(0, self.sectionSize(logical) - (self.need(logical, "").width()))
            metrics = option.fontMetrics
            option.text = "\n".join(metrics.elidedText(line, Qt.TextElideMode.ElideRight, room)
                                    for line in shown.split("\n"))
            option.textElideMode = Qt.TextElideMode.ElideNone

    def sectionSizeFromContents(self, logical: int) -> QSize:  # noqa: N802 (Qt API)
        shown = self.shown_text(logical)
        if "\n" not in shown:
            return super().sectionSizeFromContents(logical)
        return self.need(logical, shown)

    def mousePressEvent(self, event) -> None:  # noqa: N802 (Qt API)
        self.pressed = True
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().mouseReleaseEvent(event)
        self.pressed = False

    def viewportEvent(self, event) -> bool:  # noqa: N802 (Qt API)
        if event.type() == QEvent.Type.ToolTip:
            logical = self.logicalIndexAt(event.pos())
            model = self.model()
            own = model.headerData(logical, self.orientation(), Qt.ItemDataRole.ToolTipRole) \
                if model is not None and logical >= 0 else None
            if logical >= 0 and not own:
                label = self.label(logical)
                if label and self.sectionSize(logical) < self.sectionSizeFromContents(logical).width():
                    QToolTip.showText(event.globalPos(), label, self)  # RF-2: the label that does not fit, whole
                    return True
        return super().viewportEvent(event)


def _spin_need(box: QAbstractSpinBox) -> int:
    """The width ``box`` needs to show its text whole: the text, the margins of its line, its frame and arrows."""

    option = QStyleOptionSpinBox()
    box.initStyleOption(option)
    option.rect = QRect(0, 0, 400, max(box.sizeHint().height(), 1))
    edit = box.style().subControlRect(QStyle.ComplexControl.CC_SpinBox, option,
                                      QStyle.SubControl.SC_SpinBoxEditField, box)
    line = box.lineEdit()
    return line_need(line, line.text()) + (400 - edit.width())


def line_room(line) -> int:
    """The width ``line`` (a ``QLineEdit``) has for its text as it is now: what its style leaves for the contents
    (Windows 11 keeps 4 px each side) less the 2 px each side Qt keeps (``QLineEditPrivate::horizontalMargin``)."""

    option = QStyleOptionFrame()
    line.initStyleOption(option)
    contents = line.style().subElementRect(QStyle.SubElement.SE_LineEditContents, option, line)
    margins = line.textMargins()
    return contents.width() - margins.left() - margins.right() - 4


def line_need(line, text: str) -> int:
    """The width ``line`` needs to show ``text`` whole, with room for the cursor."""

    option = QStyleOptionFrame()
    line.initStyleOption(option)
    option.rect = QRect(0, 0, 400, max(line.height(), 1))
    contents = line.style().subElementRect(QStyle.SubElement.SE_LineEditContents, option, line)
    margins = line.textMargins()
    return line.fontMetrics().horizontalAdvance(text) + 1 + 4 + margins.left() + margins.right() + \
        (400 - contents.width())


def _combo_need(combo: QComboBox) -> int:
    """The width ``combo`` needs to show its longest entry whole (with its icon), as the style measures it."""

    option = QStyleOptionComboBox()
    combo.initStyleOption(option)
    metrics = combo.fontMetrics()
    longest = 0
    for index in range(combo.count()):
        width = metrics.horizontalAdvance(combo.itemText(index))
        if not combo.itemIcon(index).isNull():
            width += combo.iconSize().width() + 4
        longest = max(longest, width)
    size = combo.style().sizeFromContents(QStyle.ContentsType.CT_ComboBox, option, QSize(longest, metrics.height()),
                                          combo)
    return max(size.width(), combo.sizeHint().width())


def widget_need(widget) -> int:
    """The width a box in a cell needs (RF-3): a list, its longest entry (what it shows and its list too); a number
    box, the text it shows; a label, its text."""

    if isinstance(widget, QComboBox):
        return _combo_need(widget)
    if isinstance(widget, QAbstractSpinBox):
        return _spin_need(widget)
    if isinstance(widget, QLabel):
        return widget.sizeHint().width()
    return widget.sizeHint().width()


def _broken_label(header: FittedHeader, logical: int, label: str) -> tuple[str, int]:
    """The label on two lines by the space that leaves them most alike, and its width; or the label and its width
    if that is no narrower."""

    one = header.need(logical, label).width()
    words = label.split(" ")
    best, width = label, one
    for cut in range(1, len(words)):
        first, second = " ".join(words[:cut]).strip(), " ".join(words[cut:]).strip()
        if not first or not second:
            continue
        text = f"{first}\n{second}"
        need = header.need(logical, text).width()
        if need < width:
            best, width = text, need
    return best, width


class ColumnFitter(QObject):
    """The widths of the columns of ``view`` (see the module). One per view, its child (:func:`fitter_of`)."""

    #: the property of a box of a cell whose changes of text are already followed
    WATCHED = "r01_14_fitted"

    def __init__(self, view: QAbstractItemView, elastic=None, adjust: bool = False, floors=None) -> None:
        super().__init__(view)
        self.setObjectName("column_fitter")
        self.elastic = None if elastic is None else tuple(elastic)
        self.adjust = adjust
        # the width of the box of a column known before it has a row (``{column: callable}``): a dialog that opens
        # with an empty table opens wide enough for the rows the user adds
        self.floors = dict(floors or {})
        self.needs: list[int] = []
        self.user: dict[int, int] = {}  # the columns resized by hand: their width
        self._labels: tuple = ()
        self._dirty = True
        self._applying = False
        self._install_header()
        header = view.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.sectionResized.connect(self._resized)
        view.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        if adjust:  # RF-4: the table asks for the size of its content (its window opens at it)
            view.setSizeAdjustPolicy(QAbstractScrollArea.SizeAdjustPolicy.AdjustToContents)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(0)
        self._timer.timeout.connect(self.fit)
        self._model = None
        self._watch_model()
        view.installEventFilter(self)
        view.viewport().installEventFilter(self)

    @property
    def view(self) -> QAbstractItemView:
        # its parent, and no Python reference to it: a cycle between the two would leave them to the garbage
        # collector while the Qt objects live (OGR-GUI, dialog_size)
        return self.parent()

    def _install_header(self) -> None:
        view = self.view
        old = view.horizontalHeader()
        if isinstance(old, FittedHeader):
            return
        header = FittedHeader(view)
        header.setObjectName(old.objectName())
        header.setDefaultAlignment(old.defaultAlignment())
        header.setMinimumSectionSize(old.minimumSectionSize())
        header.setSortIndicatorShown(old.isSortIndicatorShown())
        header.setSortIndicator(old.sortIndicatorSection(), old.sortIndicatorOrder())
        hidden = old.isHidden()
        view.setHorizontalHeader(header)  # (it keeps the sorting of the view, and deletes the old header)
        header.setVisible(not hidden)

    def _watch_model(self) -> None:
        model = self.view.model()
        if model is None or model is self._model:
            return
        self._model = model
        for signal in (model.modelReset, model.rowsInserted, model.rowsRemoved, model.columnsInserted,
                       model.columnsRemoved, model.dataChanged, model.layoutChanged, model.headerDataChanged):
            signal.connect(self.changed)

    # ---- when
    def changed(self, *_args) -> None:
        """The content has changed: measure again, once, when control returns to the event loop."""

        self._dirty = True
        self._timer.start()

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt API)
        view = self.view
        if not isinstance(view, QAbstractItemView):  # a view being destroyed is a bare widget by now
            return False
        kind = event.type()
        if watched is view:
            if kind in (QEvent.Type.FontChange, QEvent.Type.StyleChange, QEvent.Type.LanguageChange,
                        QEvent.Type.Polish):
                self.changed()
            elif kind == QEvent.Type.Show:
                # at once and without the room of a size not yet given: a window takes the size of its table right
                # after (its children are shown before it, RF-4); the room is shared when it is resized
                self.fit(share=False)
                self._timer.start()
            elif kind == QEvent.Type.Resize:
                self._timer.start()
        elif watched is view.viewport():
            if kind == QEvent.Type.Resize:
                self._timer.start()  # a scroll bar that comes or goes changes the room
            elif kind in (QEvent.Type.ChildAdded, QEvent.Type.ChildRemoved, QEvent.Type.LayoutRequest):
                # a box put in a cell or taken away (no signal of the model says it), a label of a cell that changed
                # its text
                self.changed()
        elif kind == QEvent.Type.Paint and watched.property(self.WATCHED) is not None:
            # the line of a number box of a cell: the box writes it with its signals blocked (and the program sets
            # values with the box's own blocked), so a text other than the one measured is seen when it is painted
            text = watched.text()
            if text != watched.property(self.WATCHED):
                watched.setProperty(self.WATCHED, text)
                self.changed()
        return False

    def _resized(self, logical: int, _old: int, new: int) -> None:
        # only a drag of the user: Qt resizes sections by itself too (columns made again, a double click on a handle)
        if not self._applying and getattr(self.view.horizontalHeader(), "pressed", False):
            self.user[logical] = new

    # ---- what
    def _rows(self, model) -> list[int]:
        count = model.rowCount()
        if count <= SAMPLE:
            return list(range(count))
        step = count / SAMPLE
        rows = {int(i * step) for i in range(SAMPLE)} | {count - 1}
        widest = getattr(model, "widest_rows", None)
        if callable(widest):
            rows |= {r for r in widest() if 0 <= r < count}
        return sorted(rows)

    def _watch(self, widget) -> None:
        # marked on the widget itself: the id of a Python wrapper can come back for another widget
        if widget.property(self.WATCHED):
            return
        widget.setProperty(self.WATCHED, True)
        if isinstance(widget, QComboBox):
            # its entries (filled with its signals blocked, at times) and what it shows
            entries = widget.model()
            for signal in (entries.modelReset, entries.rowsInserted, entries.rowsRemoved, entries.dataChanged):
                signal.connect(self.changed)
            widget.currentTextChanged.connect(self.changed)
        elif isinstance(widget, QAbstractSpinBox):
            line = widget.lineEdit()
            line.setProperty(self.WATCHED, line.text())
            line.installEventFilter(self)
            line.textChanged.connect(self.changed)

    def measure(self) -> list[int]:
        """The width each column needs (0 for a hidden one), and the labels broken in two."""

        view, header = self.view, self.view.horizontalHeader()
        model = view.model()
        self._watch_model()
        columns = model.columnCount() if model is not None else 0
        labels = tuple(header.label(c) for c in range(columns))
        if labels != self._labels:  # other columns: the widths set by hand no longer apply
            self._labels = labels
            self.user.clear()
        grid = 1 if getattr(view, "showGrid", lambda: False)() else 0
        option = QStyleOptionViewItem()
        view.initViewItemOption(option)
        rows = self._rows(model) if model is not None else []
        # a box in a cell gets the rect of the text of the cell, not the cell (QStyledItemDelegate::
        # updateEditorGeometry): what the style keeps around that text is added to what the box needs
        probe = QStyleOptionViewItem(option)
        probe.rect = QRect(0, 0, 400, 30)
        probe.features |= QStyleOptionViewItem.ViewItemFeature.HasDisplay
        around = 400 - view.style().subElementRect(QStyle.SubElement.SE_ItemViewItemText, probe, view).width()
        needs, broken = [], {}
        for column in range(columns):
            if header.isSectionHidden(column):
                needs.append(0)
                continue
            floor = self.floors.get(column)
            content = floor() + around if floor is not None else 0
            for row in rows:
                index = model.index(row, column)
                widget = view.indexWidget(index)
                if widget is not None:
                    self._watch(widget)
                    content = max(content, widget_need(widget) + around)
                else:
                    content = max(content, view.itemDelegateForIndex(index).sizeHint(option, index).width())
            content += grid
            label = labels[column]
            head = header.need(column, label).width()
            if head > content and " " in label.strip():
                text, width = _broken_label(header, column, label)
                if "\n" in text:
                    broken[column], head = text, width
            needs.append(max(content, head, header.minimumSectionSize()))
        header.set_broken(broken)
        return needs

    def widths(self, share: bool = True) -> list[int]:
        """The widths to give: what each column needs (or what the user gave it), and the room left over shared among
        the elastic columns."""

        widths = [self.user.get(c, need) for c, need in enumerate(self.needs)]
        shared = [c for c, need in enumerate(self.needs) if need and c not in self.user
                  and (self.elastic is None or c in self.elastic)]
        if share:
            room = self.view.viewport().width() - sum(widths)
        elif self.adjust:
            # a window that opens at the size of its table opens a little wider than its content: a box that takes a
            # longer text later (another variable, another unit) still fits, and the window does not have to grow
            # (R01-39: a dialog does not change its size while it is used)
            room = 8 * self.view.fontMetrics().averageCharWidth()
        else:
            room = 0
        if room > 0 and shared:
            each, rest = divmod(room, len(shared))
            for position, column in enumerate(shared):
                widths[column] += each + (1 if position < rest else 0)
        return widths

    def fit(self, share: bool = True) -> None:
        """Measure again if the content changed, and give the widths (with the room left over, if ``share``)."""

        self._timer.stop()
        if self._applying or not isinstance(self.view, QAbstractItemView):
            return
        if self._dirty or len(self.needs) != (self.view.model().columnCount() if self.view.model() else 0):
            self.needs = self.measure()
            self._dirty = False
        header = self.view.horizontalHeader()
        self._applying = True
        moved = False
        try:
            for column, width in enumerate(self.widths(share)):
                if not header.isSectionHidden(column) and header.sectionSize(column) != width:
                    header.resizeSection(column, width)
                    moved = True
        finally:
            self._applying = False
        if moved:
            # the boxes of the cells follow their columns now, not at the next turn of the event loop
            self.view.updateEditorGeometries()

    def content_width(self) -> int:
        """The width of the columns as measured, without the room shared."""

        if self._dirty:
            self.fit(share=False)
        return sum(self.user.get(c, need) for c, need in enumerate(self.needs))


def fit_columns(view: QAbstractItemView, elastic=None, adjust: bool = False, floors=None) -> ColumnFitter:
    """Give the columns of ``view`` the width of their content and their header from now on (R01-14).

    ``elastic``: the columns that share the room left over (all by default). ``adjust``: the table asks for the size
    of its content, for a window that opens at the size of its table (RF-4). ``floors``: ``{column: callable}``, the
    width of the box of a column before it has a row (:func:`list_width`).
    """

    fitter = fitter_of(view)
    return fitter if fitter is not None else ColumnFitter(view, elastic, adjust, floors)


def list_width(texts) -> int:
    """The width a list (a ``QComboBox``) of ``texts`` needs to show the longest whole."""

    combo = QComboBox()
    try:
        combo.addItems(list(texts))
        return _combo_need(combo)
    finally:
        combo.deleteLater()


def fitter_of(view: QAbstractItemView) -> ColumnFitter | None:
    """The fitter of ``view``, if it has one."""

    return view.findChild(ColumnFitter, "column_fitter", Qt.FindChildOption.FindDirectChildrenOnly)


def open_at_table_size(window, at_least: QSize = QSize(480, 320)) -> None:
    """Open ``window`` at the size its content asks for (its table with ``fit_columns(..., adjust=True)``), never below
    ``at_least`` and within the screen of the window it belongs to, whole (R01-14, RF-4; OGR-GUI's
    ``place_on_screen_of``)."""

    from ogr_ui.dialog_size import open_at_content_size, place_on_screen_of

    anchor = window.parentWidget()
    if anchor is None:
        open_at_content_size(window, at_least)
        return
    place_on_screen_of(window, anchor.window(), window.sizeHint().expandedTo(at_least))


class _ListFitter(QObject):
    """The filter behind :func:`fit_list`: the list's child, measuring again when its entries change."""

    NAME = "list_fitter"

    def __init__(self, view) -> None:
        super().__init__(view)
        self.setObjectName(self.NAME)
        model = view.model()
        for signal in (model.modelReset, model.rowsInserted, model.rowsRemoved, model.dataChanged):
            signal.connect(self.fit)
        view.installEventFilter(self)
        self.fit()

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt API)
        if event.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange, QEvent.Type.Polish):
            self.fit()
        return False

    def fit(self, *_args) -> None:
        view = self.parent()
        if not isinstance(view, QAbstractItemView):  # (the list being destroyed empties its model)
            return
        model = view.model()
        for row in range(model.rowCount()):
            index = model.index(row, 0)
            text = model.data(index, Qt.ItemDataRole.DisplayRole)
            if text and model.data(index, Qt.ItemDataRole.ToolTipRole) != text:
                model.blockSignals(True)  # the tooltip is no change of the entries
                model.setData(index, text, Qt.ItemDataRole.ToolTipRole)
                model.blockSignals(False)
        bar = view.verticalScrollBar().sizeHint().width()
        width = view.sizeHintForColumn(0) + 2 * view.frameWidth() + bar + 4
        if width > view.minimumWidth():
            view.setMinimumWidth(width)


def fit_list(view) -> None:
    """A list (``QListWidget``, ``QListView``) as wide as its longest entry, and each entry whole in its tooltip
    (R01-14, RF-5)."""

    if view.findChild(_ListFitter, _ListFitter.NAME, Qt.FindChildOption.FindDirectChildrenOnly) is None:
        _ListFitter(view)
