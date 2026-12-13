# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""An error of the API as field, value and reason (spec 017, RF-3; decision 6).

The operations speak English: a message is its code, its English and its fields (``Said.as_dict``). Here an error
becomes ``{code, message, field, value, reason}``, which the MCP server and the Python client give; ``translate``
writes it in another language (the window gives ``tr``), English by default.
"""

from __future__ import annotations

from typing import Callable

from ogr_suprablock.core.messages import MESSAGES, ProjectError, Said, Term

Translate = Callable[[str], str]


def _same(text: str) -> str:
    return text


def said_of(data: dict) -> Said:
    """A message as the API gives it (``Said.as_dict``) back to a :class:`Said`; the fields keep their text (a field
    that was a :class:`Term` is written as it is)."""

    code = data["code"]
    if code not in MESSAGES:
        raise KeyError(f"no message «{code}» in the catalogue")
    return Said(code, {k: Term(v) if k in data.get("terms", ()) else v for k, v in dict(data["fields"]).items()})


def error_info(error: ProjectError, translate: Translate | None = None) -> dict:
    """RF-3: ``field``, the path of the datum refused (``model.slope.face.dip``) or the argument named; ``value``, what
    was refused when the message names it; ``reason``, the message without the field in front; ``said``, the message as
    the API gives it."""

    said = error.said
    fields = said.fields
    field = getattr(error, "path", None) or fields.get("path") or fields.get("argument")
    value = fields.get("found")
    message = said.render(translate or _same)
    reason = message
    if field and reason.startswith(f"{field}: "):
        reason = reason[len(str(field)) + 2:]
    return {"code": said.code, "message": message, "field": None if field is None else str(field),
            "value": None if value is None else str(value), "reason": reason, "said": said.as_dict()}
