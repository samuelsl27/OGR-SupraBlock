# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the pieces of the views share (spec 010): the names of the failures, the letters and colours of the toppling
modes and of the failure modes of the bolts (decision 11), the title of a view with its factor of safety (B5) and the
icons of the status bar (RF-22)."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap, QPolygonF

from ogr_ui.i18n import tr
from ogr_ui.numbers import format_number
from ogr_ui.themes import theme_color
from ogr_coreblock.colours import BOLT_FAILURE_COLOURS

from ogr_suprablock.core.support.blocks import FAILURES

ANALYSES = ("wedge", "planar", "toppling")


def analysis_name(analysis: str) -> str:
    return {"wedge": tr("Wedge"), "planar": tr("Planar"), "toppling": tr("Toppling")}[analysis]


#: the key of the tab of the chart of a sensitivity analysis of a failure (spec 011): «sensitivity:wedge»…
SENSITIVITY_TAB = "sensitivity:"


def tab_title(analysis: str) -> str:
    if analysis.startswith(SENSITIVITY_TAB):  # spec 011, RF-8: «Sensitivity (wedge)»
        return tr("Sensitivity ({analysis})").format(analysis=analysis_name(analysis[len(SENSITIVITY_TAB):]).lower())
    if analysis.startswith("chart:"):  # spec 014, RF-1: «Histogram (wedge)»
        _, kind, failure = analysis.split(":")
        name = analysis_name(failure).lower()
        return {"histogram": tr("Histogram ({analysis})"), "scatter": tr("Scatter ({analysis})"),
                "cumulative": tr("Cumulative ({analysis})"), "bench": tr("Bench ({analysis})")}[kind].format(
            analysis=name)
    return {"all": tr("All Analyses"), "wedge": tr("Wedge"), "planar": tr("Planar"), "toppling": tr("Toppling"),
            "stereonet": tr("Stereonet")}[analysis]


#: the toppling modes: colour key of the display options and the letter of each (B4: never the colour alone)
MODE_COLOURS = {"stable": "toppling_stable", "toppling": "toppling_toppling", "sliding": "toppling_sliding",
                "flexural": "toppling_flexural", "shearing": "toppling_shearing"}  # spec 018, RF-12


def mode_letter(mode: str) -> str:
    """The letter of a toppling mode in each block and in the legend (decision 11)."""

    return {"stable": tr("St"), "toppling": tr("To"), "sliding": tr("Sl"), "flexural": tr("Fl"),
            "shearing": tr("Sh")}.get(mode, "?")


def mode_name(mode: str) -> str:
    return {"stable": tr("Stable"), "toppling": tr("Toppling"), "sliding": tr("Sliding"),
            "flexural": tr("Flexural bending"), "shearing": tr("Shearing")}.get(mode, mode)


#: the failure modes of the bolts and their colours, those of OGR-CoreBlock (its spec 008, RF-26), the same in the two
#: programs of blocks (decision 11); "" is not a mode: the colour of a bolt whose property is gone
BOLT_COLOURS = {**{FAILURES[mode]: colour for mode, colour in BOLT_FAILURE_COLOURS.items()}, "": "#1060ff"}


def bolt_mode_name(mode: str) -> str:
    return {"pullout": tr("Pull-out"), "tensile": tr("Tensile"), "compression": tr("Compression"),
            "stripping": tr("Stripping"), "shear": tr("Shear"), "simple_force": tr("Simple force"),
            "user_defined": tr("User-defined"), "": tr("No failure")}.get(mode, mode)


def probability_text(value: float, percent: bool = False) -> str:
    """A probability as a fraction («0.342») or a percentage («34.2 %») (spec 012, RF-15)."""

    return f"{format_number(100.0 * value, 1)} %" if percent else format_number(value, 3)


#: why a result has no block when every one is left out (spec 015, RF-5; review R01-12, RF-2)
ALL_EXCLUDED = ("filter.all_excluded", "size.all_excluded", "filter_size.all_excluded")


def excluded_by_filter(data) -> bool:
    """Whether a result has no block because the failure mode filter, the minimum size or both leave every one out
    (spec 015, RF-5; review R01-12, RF-2)."""

    return bool(data) and (data.get("reason") or {}).get("code") in ALL_EXCLUDED


def all_excluded_title(analysis: str, data) -> str:
    """«Planar: the mode filter excludes every block», or what left every block out instead (review R01-12)."""

    name = analysis_name(analysis)
    code = (data.get("reason") or {}).get("code")
    if code == "size.all_excluded":
        return tr("{analysis}: every block is smaller than the minimum size").format(analysis=name)
    if code == "filter_size.all_excluded":
        return tr("{analysis}: the mode filter and the minimum size exclude every block").format(analysis=name)
    return tr("{analysis}: the mode filter excludes every block").format(analysis=name)


def _fs_text(fs: float, limited, decimals: int) -> str:
    """A factor of safety of a title with the mark of its limit (spec 006): «0.989», «≥ 10.000», «∞»."""

    if math.isinf(fs):
        return "∞"
    text = format_number(fs, decimals)
    if limited == "upper":
        return "≥ " + text
    if limited == "lower":
        return "≤ " + text
    return text


def is_least(fs, least_fs) -> bool:
    """Whether a factor is the least one of its analysis: two factors within 1e-9 relative are equal, as the analyses
    choose their critical block (specs 004–006)."""

    return fs <= least_fs + 1e-9 * abs(least_fs)


def fs_title(analysis: str, data, over_design: bool = False, decimals: int = 3, percent: bool = False,
             row=None) -> str:
    """«Wedge FS: 0.989» of a result, or what it has instead (B5, B11; RF-2, RF-8); of a probabilistic one, its
    probability of failure with its criterion, «Wedge PF (FS < 1): 0.342» (spec 012, RF-15), and that of the blocks
    formed when some blocks generated form none (R01-08, RF-3). ``row``: the block drawn; when its factor is not the
    least one, the title gives both, «Wedge FS: 0.608 (minimum 0.237)» (R01-08, RF-1)."""

    name = analysis_name(analysis)
    if data is None:
        return name
    found = data.get("probabilistic")
    if found:
        summary = found["summary"]
        design = f"{float(summary['design_fs']):g}"
        if not summary["valid"]:
            return tr("{analysis}: 0 valid blocks of {generated} generated").format(analysis=name,
                                                                                   generated=summary["generated"])
        title = tr("{analysis} PF (FS < {design}): {probability}").format(
            analysis=name, design=design, probability=probability_text(summary["probability_of_failure"], percent))
        formed = summary.get("probability_of_sliding")
        if summary.get("invalid") and formed is not None:  # R01-08, RF-3: the PF is diluted by those that form none
            title = tr("{title}; of the blocks formed: {probability}").format(
                title=title, probability=probability_text(formed, percent))
        return title
    fs = data.get("min_fs")
    if fs is None and excluded_by_filter(data):  # spec 015, RF-5: not «no block is formed» (R01-12: or the size)
        return all_excluded_title(analysis, data)
    if fs is None:
        return tr("{analysis}: no block is formed").format(analysis=name)
    drawn = None if row is None else row.get("fs")
    if drawn is not None and not is_least(drawn, fs):  # R01-08, RF-1: the factor of the block drawn and the least
        title = tr("{analysis} FS: {fs} (minimum {minimum})").format(
            analysis=name, fs=_fs_text(drawn, row.get("limited"), decimals),
            minimum=_fs_text(fs, data.get("limited"), decimals))
    elif math.isinf(fs):
        return tr("{analysis}: stable without limit").format(analysis=name)
    else:
        title = tr("{analysis} FS: {fs}").format(analysis=name, fs=_fs_text(fs, data.get("limited"), decimals))
    if over_design or data.get("over_design"):
        title += " " + tr("(over-design factor)")
    return title


def is_dry(project) -> bool:
    """No groundwater and no ponded water (spec 007): nothing for the water contours (RF-28)."""

    water = project.section("water")
    return water.groundwater.method == "dry" and not water.ponded.apply


def analysis_icon(analysis: str, size: int = 14) -> QPixmap:
    """A small drawing of each failure for the status bar (RF-22): a wedge, a block on a plane, two toppling
    columns. Its strokes in the ink of the theme active now (review R01-23, RF-1: a fixed grey #505050 was 1.41 of
    contrast with the dark status bar, and the plane of the planar failure was lost): built again when the theme
    changes (``MainWindow.set_status_icons``)."""

    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(theme_color("ink")), 1))
    s = float(size)
    if analysis == "wedge":
        painter.setBrush(QColor("#ff8c00"))
        painter.drawPolygon(QPolygonF([QPointF(1, 2), QPointF(s - 1, 2), QPointF(s / 2, s - 1)]))
    elif analysis == "planar":
        painter.drawLine(QPointF(1, s - 2), QPointF(s - 1, 3))
        painter.setBrush(QColor("#ff8c00"))
        painter.drawPolygon(QPolygonF([QPointF(3, s - 4), QPointF(s - 4, 4), QPointF(s - 2, 7), QPointF(6, s - 1)]))
    else:
        painter.setBrush(QColor("#7d9ec0"))
        painter.drawRect(2, 4, 4, int(s) - 5)
        painter.drawRect(8, 1, 4, int(s) - 2)
    painter.end()
    return pixmap
