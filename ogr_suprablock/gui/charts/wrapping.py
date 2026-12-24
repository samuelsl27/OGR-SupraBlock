# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The long texts of a chart in lines that fit (R02-24, RF-3b): the entries of the legend in the width of the axes and
the notes below in that of the figure. matplotlib does not wrap a legend, and an entry with many data went out of the
chart. The width is measured with the font it is drawn with, never counted in characters."""

from __future__ import annotations

from collections.abc import Callable

#: where a line may end, the best first: between two data, between two values, between two words
BREAKS = ("; ", ", ", " ")
#: what a legend takes besides its text, in the size of its font: its handle, its paddings and its distance to the axes
#: (the defaults of matplotlib: 2 + 0.8 + 2·0.4 + 2·0.5), and a little room
_LEGEND_EMS = 5.5


def wrapped(text: str, width: float, measure: Callable[[str], float]) -> str:
    """``text`` in lines not wider than ``width`` as ``measure`` gives them; a word wider than that stays whole."""

    lines = []
    for rest in text.split("\n"):
        while measure(rest) > width:
            cut = _cut(rest, width, measure)
            if cut is None:
                break
            lines.append(rest[:cut].rstrip())
            rest = rest[cut:].lstrip()
        lines.append(rest)
    return "\n".join(lines)


def _cut(text: str, width: float, measure: Callable[[str], float]) -> int | None:
    """Where to end the first line of ``text``: the last of the best breaks that fits, or the first word if none does."""

    for mark in BREAKS:
        best, at = None, text.find(mark)
        while at >= 0:
            end = at + len(mark)
            if measure(text[:end].rstrip()) > width:
                break
            if end < len(text):
                best = end
            at = text.find(mark, end)
        if best is not None:
            return best
    first = text.find(" ")
    return first + 1 if 0 <= first < len(text) - 1 else None


def _measure(figure, font) -> Callable[[str], float]:
    renderer = figure.canvas.get_renderer()
    return lambda text: renderer.get_text_width_height_descent(text, font, False)[0] if text else 0.0


def fit_text(artist, text: str, width: float) -> None:
    """``artist`` with ``text`` in lines not wider than ``width`` pixels."""

    artist.set_text(wrapped(text, width, _measure(artist.get_figure(), artist.get_fontproperties())))


def fit_legend(ax, texts: list[str]) -> None:
    """The legend of ``ax``, if it has one, with ``texts`` in lines that fit in the axes."""

    legend = ax.get_legend()
    if legend is None:
        return
    for artist, text in zip(legend.get_texts(), texts):
        em = artist.get_fontsize() * ax.figure.dpi / 72.0
        fit_text(artist, text, ax.bbox.width - _LEGEND_EMS * em)
