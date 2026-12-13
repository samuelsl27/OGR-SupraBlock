# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The project summary (spec 016, RF-1, RF-2; plan, «Dos secciones nuevas»).

What the help of the program of reference calls «Project Summary»: the project title, the analysis, the author, the
company, the date the project was created and five lines of comments. The report puts it on its cover and the printed
pages at their foot. The date is ISO 8601 to the second, local time of the machine, given by «New» (the API); the
default is empty, so that the model stays a deterministic value (files of earlier versions have no date).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from ogr_suprablock.core.messages import FieldError

#: the lines of comments (the dialog of the reference has five)
COMMENT_LINES = 5
#: the text fields, in the order of the dialog
TEXT_FIELDS = ("title", "analysis", "author", "company")


@dataclass(frozen=True)
class Summary:
    title: str = ""
    analysis: str = ""
    author: str = ""
    company: str = ""
    created: str = ""
    comments: tuple[str, ...] = field(default_factory=lambda: ("",) * COMMENT_LINES)

    def __post_init__(self) -> None:
        object.__setattr__(self, "comments", tuple(self.comments))


def now_text() -> str:
    """The date and time of now as the file writes them («2026-12-12T10:30:00»)."""

    return datetime.now().replace(microsecond=0).isoformat()


def created_date(text: str) -> datetime | None:
    """The date of ``created``, None when it is empty."""

    return datetime.fromisoformat(text) if text else None


def check_summary(summary: Summary, path: str = "model.summary") -> None:
    """Five lines of comments; a date that is empty or ISO 8601."""

    if len(summary.comments) != COMMENT_LINES:
        raise FieldError("field.count", f"{path}.comments", count=COMMENT_LINES, found=len(summary.comments))
    if summary.created:
        try:
            datetime.fromisoformat(summary.created)
        except ValueError:
            raise FieldError("summary.date", f"{path}.created", found=summary.created) from None
