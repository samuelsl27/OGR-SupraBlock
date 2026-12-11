# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The tabs of the views (spec 010, RF-1, RF-9; decisions 1 and 8; plan, «Zona central con un QMdiArea»).

«All Analyses», one tab per active failure and the closable ones (the stereonet). In tabs by default; tiled vertically
(side by side) or horizontally (one above the other) and in cascade they become windows inside the area; «Reset
Layout» goes back to the tabs. The layout (the mode, the tabs open, the active one and the geometry of each window) is
a plain dictionary the window keeps in the preferences of the user.
"""

from __future__ import annotations

from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtWidgets import QMdiArea, QMdiSubWindow, QTabBar


class ViewWindow(QMdiSubWindow):
    closing = Signal(str)

    def __init__(self, key: str, closable: bool, parent=None) -> None:
        super().__init__(parent)
        self.key = key
        self.closable = closable
        self.setObjectName(f"view_{key}")
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, closable)
        if not closable:
            self.setWindowFlags(Qt.WindowType.SubWindow | Qt.WindowType.WindowTitleHint
                                | Qt.WindowType.WindowMinMaxButtonsHint)

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if self.closable:
            event.accept()
            self.closing.emit(self.key)
        else:
            event.ignore()  # the tabs of the analyses are always there (RF-1)


class ViewArea(QMdiArea):
    activated = Signal(str)
    closed = Signal(str)

    MODES = ("tabs", "vertical", "horizontal", "cascade")

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("view_area")
        self.mode = "tabs"
        self.windows: dict[str, ViewWindow] = {}
        self.setViewMode(QMdiArea.ViewMode.TabbedView)
        self.setTabsClosable(True)
        self.setTabsMovable(True)
        self.setDocumentMode(True)
        self.subWindowActivated.connect(self._activated)

    # ------------------------------------------------------------ the tabs

    def add(self, key: str, widget, title: str, closable: bool = False) -> ViewWindow:
        if key in self.windows:
            self.windows[key].setWindowTitle(title)
            return self.windows[key]
        window = ViewWindow(key, closable)
        window.setWidget(widget)
        window.setWindowTitle(title)
        window.closing.connect(self._forget)
        self.addSubWindow(window)
        self.windows[key] = window
        window.showMaximized() if self.mode == "tabs" else window.show()
        self._fix_close_buttons()
        return window

    def _forget(self, key: str) -> None:
        if self.windows.pop(key, None) is not None:
            self.closed.emit(key)

    def remove(self, key: str) -> None:
        window = self.windows.pop(key, None)
        if window is not None:
            window.closable = True
            self.removeSubWindow(window)
            window.deleteLater()

    def set_title(self, key: str, title: str) -> None:
        if key in self.windows:
            self.windows[key].setWindowTitle(title)

    def show_key(self, key: str) -> None:
        window = self.windows.get(key)
        if window is not None:
            self.setActiveSubWindow(window)
            if self.mode == "tabs":
                window.showMaximized()

    def active_key(self) -> str | None:
        window = self.activeSubWindow()
        return window.key if isinstance(window, ViewWindow) else None

    def keys(self) -> list[str]:
        return [w.key for w in self.subWindowList() if isinstance(w, ViewWindow) and w.key in self.windows]

    def _activated(self, window) -> None:
        if isinstance(window, ViewWindow):
            self.activated.emit(window.key)

    def _fix_close_buttons(self) -> None:
        """No close button on the tabs that cannot be closed (B6: no control that does nothing)."""

        bar = self.findChild(QTabBar)
        if bar is None:
            return
        windows = self.subWindowList()
        for index in range(min(bar.count(), len(windows))):
            window = windows[index]
            if isinstance(window, ViewWindow) and not window.closable:
                bar.setTabButton(index, QTabBar.ButtonPosition.RightSide, None)
                bar.setTabButton(index, QTabBar.ButtonPosition.LeftSide, None)

    # ------------------------------------------------------------ the layout (RF-9)

    def tile(self, vertical: bool) -> None:
        """Side by side (vertically) or one above the other (horizontally)."""

        self.setViewMode(QMdiArea.ViewMode.SubWindowView)
        self.mode = "vertical" if vertical else "horizontal"
        windows = [w for w in self.subWindowList() if isinstance(w, ViewWindow)]
        if not windows:
            return
        area = self.viewport().rect()
        n = len(windows)
        for i, window in enumerate(windows):
            window.showNormal()
            if vertical:
                width = area.width() // n
                window.setGeometry(QRect(i * width, 0, width, area.height()))
            else:
                height = area.height() // n
                window.setGeometry(QRect(0, i * height, area.width(), height))

    def cascade(self) -> None:
        self.setViewMode(QMdiArea.ViewMode.SubWindowView)
        self.mode = "cascade"
        for window in self.subWindowList():
            window.showNormal()
        self.cascadeSubWindows()

    def reset(self) -> None:
        """Back to the tabs."""

        active = self.active_key()
        self.mode = "tabs"
        self.setViewMode(QMdiArea.ViewMode.TabbedView)
        for window in self.subWindowList():
            window.showMaximized()
        self._fix_close_buttons()
        if active:
            self.show_key(active)

    def layout_state(self) -> dict:
        return {"mode": self.mode, "active": self.active_key(), "windows": [
            {"key": w.key, "geometry": [w.x(), w.y(), w.width(), w.height()]}
            for w in self.subWindowList() if isinstance(w, ViewWindow)]}

    def restore_layout(self, state: dict, open_tab) -> None:
        """The layout of ``state``; ``open_tab(key)`` opens a closable tab it names that is not open."""

        for item in state.get("windows", ()):
            if item.get("key") not in self.windows:
                open_tab(item.get("key"))
        mode = state.get("mode", "tabs")
        if mode == "tabs":
            self.reset()
        elif mode in ("vertical", "horizontal"):
            self.tile(mode == "vertical")
        else:
            self.cascade()
        if mode != "tabs":
            for item in state.get("windows", ()):
                window = self.windows.get(item.get("key"))
                geometry = item.get("geometry")
                if window is not None and isinstance(geometry, list) and len(geometry) == 4:
                    window.setGeometry(QRect(*[int(v) for v in geometry]))
        if state.get("active") in self.windows:
            self.show_key(state["active"])
