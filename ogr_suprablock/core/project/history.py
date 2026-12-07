# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Undo and redo by snapshots of the immutable model (spec 001, RF-18; plan, «Deshacer por
instantáneas»).

The history keeps (name, project) pairs: the first is the project as it was opened or created, with
no name; each edit adds one with its name («Project settings»: English, a text of the interface).
Up to :data:`LIMIT` steps, as ``CommandStack`` of OGR-Core and OGR FEM2D (decision 29): the step
past it drops the oldest. Nothing here is saved in the file.
"""

from __future__ import annotations

from typing import Any

LIMIT = 200


class History:
    def __init__(self, initial: Any, limit: int = LIMIT) -> None:
        self._states: list[tuple[str | None, Any]] = [(None, initial)]
        self._index = 0
        self.limit = limit

    @property
    def current(self) -> Any:
        return self._states[self._index][1]

    @property
    def index(self) -> int:
        """Where the history stands: 0 before any step, n after the n-th."""

        return self._index

    def push(self, name: str, state: Any) -> None:
        """A new step after the current one; the steps that could be redone are gone."""

        del self._states[self._index + 1:]
        self._states.append((name, state))
        if len(self._states) > self.limit + 1:
            del self._states[0]
            self._states[0] = (None, self._states[0][1])
        self._index = len(self._states) - 1

    def can_undo(self) -> bool:
        return self._index > 0

    def can_redo(self) -> bool:
        return self._index < len(self._states) - 1

    def undo_name(self) -> str | None:
        return self._states[self._index][0] if self.can_undo() else None

    def redo_name(self) -> str | None:
        return self._states[self._index + 1][0] if self.can_redo() else None

    def undo(self) -> Any:
        if not self.can_undo():
            raise IndexError("nothing to undo")
        self._index -= 1
        return self.current

    def redo(self) -> Any:
        if not self.can_redo():
            raise IndexError("nothing to redo")
        self._index += 1
        return self.current

    def go_to(self, index: int) -> Any:
        """Back or forward to the state after step ``index`` (0: before any step)."""

        if not 0 <= index < len(self._states):
            raise IndexError(f"no step {index}")
        self._index = index
        return self.current

    def steps(self) -> list[str]:
        """The names of the steps, oldest first: step n is ``steps()[n - 1]``."""

        return [name for name, _ in self._states[1:]]
