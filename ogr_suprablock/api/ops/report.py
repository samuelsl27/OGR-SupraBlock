# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The report without a window (spec 016, RF-4, RF-8 to RF-10, RF-15, RF-17, RF-18; plan, «API»).

- :func:`report_options_get`: the ``report`` section as the file writes it;
- :func:`report_options_set`: change it, one step of the history «Report options»;
- :func:`report_image_add`, :func:`report_image_delete`: a picture of a file after a section (review R02-25, RF-3);
- :func:`report_html`: the report as HTML (``api.report.builder.build``), with the sections in it and those that hide
  themselves;
- :func:`report_save`: the report written to an HTML file; a file that cannot be written says why (RF-15).

The PDF needs the window (Qt lays the pages out): ``gui.report.pages``. Texts English unless the caller gives
``translate``. Spec 017 exposes these by MCP.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Callable, Mapping, Sequence

from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import say
from ogr_suprablock.core.report.model import MOST_IMAGE_BYTES, Image, check_report, image_size

#: the name of the step (a text of the interface)
STEP = "Report options"
#: … of a change of the header and the footer of the printed views alone (review R02-25, RF-5b)
PAGE_STEP = "Page setup"


def report_options_get(workspace: Workspace, project_id: str) -> dict:
    """RF-18: the options of the report as the file writes them, but each picture of the user with the ``bytes`` it
    takes instead of its data (review R02-25, RF-3), and ``view_page``: the header and the foot of a view printed from
    the window (RF-5)."""

    from ogr_suprablock.core.report.section import REPORT

    options = workspace.get(project_id).project.section("report")
    found = REPORT.write(options)
    found["images"] = [{"after": i.after, "name": i.name, "caption": i.caption, "bytes": len(i.raw())}
                       for i in options.images]
    return found


def report_options_set(workspace: Workspace, project_id: str, **fields) -> dict:
    """RF-18: one step «Report options» with the fields given (``sections`` and ``view_page`` may give only some; the
    others stay), read again whole and checked by their path. The pictures are added and taken away with their own
    operations: here they may only come as ``report_options_get`` gives them (review R02-25, RF-3)."""

    from ogr_suprablock.core.report.section import REPORT

    document = workspace.get(project_id)
    project = document.project
    current = REPORT.write(project.section("report"))
    if isinstance(fields.get("sections"), Mapping):
        fields = {**fields, "sections": {**current["sections"], **fields["sections"]}}
    if isinstance(fields.get("view_page"), Mapping):
        fields = {**fields, "view_page": {**current["view_page"], **fields["view_page"]}}
    if "images" in fields:
        if fields["images"] != report_options_get(workspace, project_id)["images"]:
            raise ApiError(say("report.images_apart"))
        fields = {k: v for k, v in fields.items() if k != "images"}
    found = REPORT.read({**current, **fields}, "report")
    document.edit(PAGE_STEP if set(fields) == {"view_page"} else STEP, project.with_section("report", found))
    return report_options_get(workspace, project_id)


def _upright(data: bytes, name: str) -> bytes:
    """The picture as it is seen: a photograph a camera kept lying down with a mark to turn it (Exif, orientation 2 to
    8) is turned and written again, since browsers follow the mark and Qt does not (review R02-25, RF-3). One that
    cannot be read whole is refused (RF-3b)."""

    from io import BytesIO

    from PIL import Image as Picture  # matplotlib's: nothing new to install
    from PIL import ImageOps

    unknown = ApiError(say("report.image_unknown", path="path", name=name))
    if image_size(data) is None:
        raise unknown
    try:
        with Picture.open(BytesIO(data)) as picture:
            picture.load()
            if picture.getexif().get(0x0112, 1) not in range(2, 9):
                return data
            out = BytesIO()
            ImageOps.exif_transpose(picture).save(out, picture.format, quality=95)
            return out.getvalue()
    except Exception:  # noqa: BLE001  (Pillow raises of many kinds for a damaged file)
        raise unknown from None


def report_image_add(workspace: Workspace, project_id: str, path: str, after: str, caption: str = "") -> dict:
    """Review R02-25, RF-3: the PNG or JPEG picture of the file ``path`` (up to 10 MB) after the section ``after`` of
    the report, with its ``caption``; one step «Report options». The project keeps the picture itself: the file may be
    moved or deleted."""

    import base64

    document = workspace.get(project_id)
    project = document.project
    options = project.section("report")
    source = Path(path)
    name = source.name or str(source)
    try:
        if source.stat().st_size > MOST_IMAGE_BYTES:
            raise ApiError(say("report.image_too_big", path="path", name=name, most=MOST_IMAGE_BYTES // 1_000_000))
        data = source.read_bytes()
    except OSError as error:
        raise ApiError(say("report.not_read", name=name, reason=error.strerror or str(error))) from None
    image = Image(str(after), name, str(caption), base64.b64encode(_upright(data, name)).decode("ascii"))
    found = replace(options, images=(*options.images, image))
    check_report(found, "report")
    document.edit(STEP, project.with_section("report", found))
    return report_options_get(workspace, project_id)


def report_image_delete(workspace: Workspace, project_id: str, image: int) -> dict:
    """Review R02-25, RF-3: take the picture ``image`` away (from 1, in the order of ``report_options_get``); one step
    «Report options»."""

    document = workspace.get(project_id)
    project = document.project
    options = project.section("report")
    if isinstance(image, bool) or not isinstance(image, int) or not 1 <= image <= len(options.images):
        raise ApiError(say("report.no_image", index=image))
    left = options.images[:image - 1] + options.images[image:]
    document.edit(STEP, project.with_section("report", replace(options, images=left)))
    return report_options_get(workspace, project_id)


def report_html(workspace: Workspace, project_id: str, translate: Callable[[str], str] | None = None,
                language: str = "en", figures: Sequence = (), cover_png: bytes | None = None,
                viewed: Mapping | None = None, pages: Mapping[str, int] | None = None,
                progress: Callable | None = None) -> dict:
    """RF-2 to RF-8, RF-10: the report as HTML. ``figures``: (caption, PNG bytes) pairs or ``Figure`` of the window;
    ``viewed``: the block in view of each failure; ``pages``: the page of each section for the table of contents."""

    from ogr_suprablock.api.report.builder import Figure, build

    found = [f if isinstance(f, Figure) else Figure(str(f[0]), bytes(f[1])) for f in figures]
    return build(workspace, project_id, translate, language, found, cover_png, viewed, pages, progress)


def write_text(path: str | Path, text: str) -> Path:
    """``text`` to ``path`` in UTF-8 (any path, ASCII or not); a file that cannot be written raises ``ApiError`` with
    the reason of the system (RF-15)."""

    target = Path(path)
    try:
        target.write_bytes(text.encode("utf-8"))
    except OSError as error:
        raise ApiError(say("report.not_written", name=target.name or str(target),
                           reason=error.strerror or str(error))) from None
    return target


def report_save(workspace: Workspace, project_id: str, path: str, translate: Callable[[str], str] | None = None,
                language: str = "en", figures: Sequence = (), cover_png: bytes | None = None,
                viewed: Mapping | None = None) -> dict:
    """RF-9, RF-15: the report written to ``path`` as a self-contained HTML file (its pictures inside)."""

    found = report_html(workspace, project_id, translate, language, figures, cover_png, viewed)
    written = write_text(path, found["html"])
    return {"path": str(written), "bytes": written.stat().st_size, "sections": [s["key"] for s in found["sections"]]}
