# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The chart a spreadsheet draws by itself beside the table of an exported chart (review R02-25, RF-4).

DrawingML (ECMA-376, part 1, 21.2) written with the standard library, as the workbook of ``api.export``: the histogram
as bars, the scatter plot as points, and the cumulative plot, the bench design and the sensitivity analysis as lines.
Each series points at the cells of the table, so that it follows them, and keeps their values too, for the programs that
do not work them out.

A cell with a text («∞ (stable)») would be drawn as a 0: a curve is cut there into two series of one colour, with one
entry in the legend. An empty cell is a gap.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Mapping, Sequence
from xml.sax.saxutils import escape, quoteattr

from ogr_coreblock.colours import BLOCK_PALETTE

#: the colour of the bars, of what is highlighted and of the curves over them
BARS, HIGHLIGHT, OVER = "8fb0cf", "d55e00", ("000000", "009e73")

_C = "http://schemas.openxmlformats.org/drawingml/2006/chart"
_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'


@dataclass(frozen=True)
class Series:
    """The cells of the columns ``x`` and ``y`` from the row ``first`` to ``last`` (of the data, from 0)."""

    name: str
    x: int
    y: int
    first: int
    last: int
    colour: str
    kind: str = "line"  # «bars», «line», «lines» (without markers), «points»
    trend: str = ""  # the name of its least-squares line, drawn by the spreadsheet
    marked: tuple[int, ...] = ()  # rows highlighted
    dashed: bool = False
    in_legend: bool = True


@dataclass(frozen=True)
class NativeChart:
    title: str
    x_label: str
    y_label: str
    series: tuple[Series, ...] = ()
    x_max: float | None = None
    y_max: float | None = None
    x_format: str = "General"
    #: the table the series point at
    header: Sequence[str] = field(default=(), repr=False)
    rows: Sequence[Sequence] = field(default=(), repr=False)


# ------------------------------------------------------------ which chart


def _runs(rows: Sequence[Sequence], x: int, y: int, first: int, last: int) -> list[tuple[int, int]]:
    """The stretches from ``first`` to ``last`` without a text in either column."""

    out, start = [], None
    for index in range(first, last + 2):
        good = index <= last and not isinstance(rows[index][x], str) and not isinstance(rows[index][y], str)
        if good and start is None:
            start = index
        elif not good and start is not None:
            if any(rows[i][y] is not None for i in range(start, index)):
                out.append((start, index - 1))
            start = None
    return out


def _curve(rows, name: str, x: int, y: int, colour: str, first: int = 0, last: int | None = None, **more) -> list[Series]:
    last = len(rows) - 1 if last is None else last
    return [Series(name, x, y, a, b, colour, in_legend=not index, **more)
            for index, (a, b) in enumerate(_runs(rows, x, y, first, last))]


def _colour(index: int) -> str:
    return BLOCK_PALETTE[index % len(BLOCK_PALETTE)].lstrip("#").lower()


def native_chart(chart: Mapping, header: Sequence[str], rows: Sequence[Sequence],
                 translate: Callable[[str], str]) -> NativeChart | None:
    """The chart of ``chart`` (what ``chart_*`` or ``sensitivity_run`` gave) over its table, ``header`` and ``rows`` as
    they are written; None when no cell has anything to draw."""

    from ogr_suprablock.api.ops.charts import TEXTS

    kind = chart.get("kind")
    x_label, y_label, more = header[0], chart.get("y_label", ""), {}
    if kind == "histogram":
        x_label, found = chart["x_label"], _curve(rows, header[3], 2, 3, BARS, kind="bars")
        column = 4
        if chart.get("highlighted") is not None:
            found += _curve(rows, header[column], 2, column, HIGHLIGHT, kind="bars")
            column += 1
        for colour, key in zip(OVER, ("fit", "input")):
            if chart.get(key):
                found += _curve(rows, header[column], 2, column, colour, kind="lines")
                column += 1
        places = int(chart["x_places"])
        more["x_format"] = "0." + "0" * places if places else "0"
    elif kind == "scatter":
        x_label = chart["x_label"]
        marked = tuple(i for i, on in enumerate(chart.get("highlighted") or ()) if on)
        trend = translate(TEXTS["regression_name"]) if chart.get("regression") else ""
        found = _curve(rows, chart["y_label"], 1, 2, _colour(0), kind="points", marked=marked, trend=trend)
        if marked:  # its entry in the legend, over the first of them: with a single series whose points differ, a
            # spreadsheet writes an entry for each point
            found += _curve(rows, translate(TEXTS["highlighted"]), 1, 2, HIGHLIGHT, marked[0], marked[0],
                            kind="points", marked=marked[:1])
        more.update({f"{a}_max": chart[f"{a}_view"]["upper"] for a in "xy" if chart.get(f"{a}_view")})
    elif kind == "cumulative":
        x_label, found = chart["x_label"], _curve(rows, chart["y_label"], 0, 1, _colour(0), kind="lines")
        more["y_max"] = 1.0
        if chart.get("x_view"):
            more["x_max"] = chart["x_view"]["upper"]
    elif kind == "bench":
        x_label, found = chart["x_label"], []
        curves = list(chart["curves"]) + ([chart["guide"]] if chart.get("guide") else [])
        by_rows = len(header) == 3 and rows and isinstance(rows[0][0], str)  # one curve under another
        first = 0
        for index, curve in enumerate(curves):
            dashed = bool(chart.get("guide")) and index == len(curves) - 1
            if by_rows:
                last = first + len(curve["x"]) - 1
                found += _curve(rows, curve["label"], 1, 2, _colour(index), first, last, dashed=dashed)
                first = last + 1
            else:
                found += _curve(rows, curve["label"], 0, index + 1, _colour(index), dashed=dashed)
    else:  # a sweep of the sensitivity analysis: against the value of its one variable, or the percent of the range
        from ogr_suprablock.api.ops.sensitivity import TEXTS as SWEEP

        curves, found = list(chart["curves"]), []
        one = len(curves) == 1
        x_label = header[1] if one else header[0]
        y_label = translate(SWEEP["fs_axis"])
        for index, curve in enumerate(curves):
            found += _curve(rows, curve["label"], 1 if one else 0, 2 + 2 * index, _colour(index))
    if not found:
        return None
    return NativeChart(chart.get("title", ""), x_label, y_label, tuple(found), header=header, rows=rows, **more)


# ------------------------------------------------------------ its parts


def _column(index: int) -> str:
    from ogr_suprablock.api.export import _column_name

    return _column_name(index)


def _text(text: str) -> str:
    return escape("".join(ch for ch in str(text) if ch in "\t\n\r" or ord(ch) >= 0x20))


def _title(text: str, size: int, bold: bool = False) -> str:
    return (f'<c:title><c:tx><c:rich><a:bodyPr/><a:p><a:pPr><a:defRPr sz="{size}" b="{int(bold)}"/></a:pPr><a:r>'
            f'<a:rPr sz="{size}" b="{int(bold)}"/><a:t>{_text(text)}</a:t></a:r></a:p></c:rich></c:tx>'
            f'<c:overlay val="0"/></c:title>')


def _line(colour: str | None, width: int = 19050, dashed: bool = False) -> str:
    if colour is None:
        return "<a:ln><a:noFill/></a:ln>"
    dash = '<a:prstDash val="dash"/>' if dashed else ""
    return f'<a:ln w="{width}"><a:solidFill><a:srgbClr val="{colour}"/></a:solidFill>{dash}</a:ln>'


def _numbers(chart: NativeChart, sheet: str, column: int, item: Series, code: str = "General") -> str:
    """The cells of a column, with their values."""

    quoted = "'" + sheet.replace("'", "''") + "'"
    name = _column(column)
    points = "".join(f'<c:pt idx="{i}"><c:v>{chart.rows[row][column]!r}</c:v></c:pt>'
                     for i, row in enumerate(range(item.first, item.last + 1)) if chart.rows[row][column] is not None)
    return (f"<c:numRef><c:f>{_text(quoted)}!${name}${item.first + 2}:${name}${item.last + 2}</c:f><c:numCache>"
            f'<c:formatCode>{code}</c:formatCode><c:ptCount val="{item.last - item.first + 1}"/>{points}'
            f"</c:numCache></c:numRef>")


def _marker(colour: str, size: int = 5) -> str:
    return (f'<c:marker><c:symbol val="circle"/><c:size val="{size}"/><c:spPr><a:solidFill><a:srgbClr val="{colour}"/>'
            f"</a:solidFill>{_line(colour, 6350)}</c:spPr></c:marker>")


def _series(chart: NativeChart, sheet: str, index: int, item: Series) -> str:
    head = (f'<c:ser><c:idx val="{index}"/><c:order val="{index}"/><c:tx><c:v>{_text(item.name)}</c:v></c:tx>')
    if item.kind == "bars":
        return (f'{head}<c:spPr><a:solidFill><a:srgbClr val="{item.colour}"/></a:solidFill>{_line("ffffff", 6350)}</c:spPr>'
                f'<c:invertIfNegative val="0"/><c:cat>{_numbers(chart, sheet, item.x, item, chart.x_format)}</c:cat>'
                f"<c:val>{_numbers(chart, sheet, item.y, item)}</c:val></c:ser>")
    points = item.kind == "points"
    out = head + f"<c:spPr>{_line(None if points else item.colour, dashed=item.dashed)}</c:spPr>"
    out += _marker(item.colour) if item.kind in ("points", "line") else '<c:marker><c:symbol val="none"/></c:marker>'
    out += "".join(f'<c:dPt><c:idx val="{row - item.first}"/>{_marker(HIGHLIGHT, 7)}<c:bubble3D val="0"/></c:dPt>'
                   for row in item.marked if item.first <= row <= item.last)
    if item.trend:
        out += (f"<c:trendline><c:name>{_text(item.trend)}</c:name><c:spPr>{_line(OVER[0])}</c:spPr>"
                f'<c:trendlineType val="linear"/><c:dispRSqr val="0"/><c:dispEq val="0"/></c:trendline>')
    over_bars = any(s.kind == "bars" for s in chart.series)
    x, y = ("cat", "val") if over_bars else ("xVal", "yVal")
    return (f"{out}<c:{x}>{_numbers(chart, sheet, item.x, item, chart.x_format)}</c:{x}>"
            f"<c:{y}>{_numbers(chart, sheet, item.y, item)}</c:{y}>" + '<c:smooth val="0"/></c:ser>')


def _axis(tag: str, number: int, other: int, place: str, label: str, most: float | None, code: str, more: str) -> str:
    grid = "" if tag == "catAx" else f'<c:majorGridlines><c:spPr>{_line("d9d9d9", 6350)}</c:spPr></c:majorGridlines>'
    top = f'<c:max val="{float(most)!r}"/>' if most is not None else ""
    return (f'<c:{tag}><c:axId val="{number}"/><c:scaling><c:orientation val="minMax"/>{top}</c:scaling>'
            f'<c:delete val="0"/><c:axPos val="{place}"/>{grid}{_title(label, 1000)}'
            f'<c:numFmt formatCode="{code}" sourceLinked="0"/><c:majorTickMark val="out"/><c:minorTickMark val="none"/>'
            f'<c:tickLblPos val="low"/><c:crossAx val="{other}"/><c:crosses val="min"/>{more}</c:{tag}>')


def chart_part(chart: NativeChart, sheet: str) -> str:
    """The part of the chart (``xl/charts/chart1.xml``) over the cells of ``sheet``."""

    numbered = list(enumerate(chart.series))
    bars = [(i, s) for i, s in numbered if s.kind == "bars"]
    others = [(i, s) for i, s in numbered if s.kind != "bars"]

    def written(items) -> str:
        return "".join(_series(chart, sheet, i, s) for i, s in items)

    axes = '<c:axId val="111"/><c:axId val="222"/>'
    if bars:  # the bars touch each other, and those highlighted go over the whole ones
        plot = ('<c:barChart><c:barDir val="col"/><c:grouping val="clustered"/><c:varyColors val="0"/>'
                f'{written(bars)}<c:gapWidth val="0"/><c:overlap val="100"/>{axes}</c:barChart>')
        if others:
            plot += (f'<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>{written(others)}'
                     f'<c:marker val="1"/>{axes}</c:lineChart>')
        plot += _axis("catAx", 111, 222, "b", chart.x_label, None, chart.x_format,
                      '<c:auto val="0"/><c:lblAlgn val="ctr"/><c:lblOffset val="100"/><c:noMultiLvlLbl val="1"/>')
    else:
        plot = (f'<c:scatterChart><c:scatterStyle val="lineMarker"/><c:varyColors val="0"/>{written(others)}{axes}'
                f'</c:scatterChart>')
        plot += _axis("valAx", 111, 222, "b", chart.x_label, chart.x_max, "General", '<c:crossBetween val="midCat"/>')
    plot += _axis("valAx", 222, 111, "l", chart.y_label, chart.y_max, "General",
                  f'<c:crossBetween val="{"between" if bars else "midCat"}"/>')
    legend = ""
    if sum(s.in_legend for s in chart.series) > 1 or any(s.trend for s in chart.series):
        hidden = "".join(f'<c:legendEntry><c:idx val="{i}"/><c:delete val="1"/></c:legendEntry>'
                         for i, s in numbered if not s.in_legend)
        legend = f'<c:legend><c:legendPos val="b"/>{hidden}<c:overlay val="0"/></c:legend>'
    return (f'{_HEAD}<c:chartSpace xmlns:c="{_C}" xmlns:a="{_A}" xmlns:r="{_R}"><c:roundedCorners val="0"/><c:chart>'
            f'{_title(chart.title, 1200, True)}<c:autoTitleDeleted val="0"/><c:plotArea><c:layout/>{plot}</c:plotArea>'
            f'{legend}<c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart></c:chartSpace>')


def drawing_part(chart: NativeChart) -> str:
    """The part that puts the chart at the right of the table (``xl/drawings/drawing1.xml``)."""

    left = len(chart.header) + 1
    name = quoteattr(chart.title or "Chart")
    return (f'{_HEAD}<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" '
            f'xmlns:a="{_A}"><xdr:twoCellAnchor>'
            f"<xdr:from><xdr:col>{left}</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>1</xdr:row><xdr:rowOff>0</xdr:rowOff>"
            f"</xdr:from><xdr:to><xdr:col>{left + 11}</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>26</xdr:row>"
            f'<xdr:rowOff>0</xdr:rowOff></xdr:to><xdr:graphicFrame macro=""><xdr:nvGraphicFramePr>'
            f'<xdr:cNvPr id="2" name="Chart 1" descr={name}/><xdr:cNvGraphicFramePr/></xdr:nvGraphicFramePr><xdr:xfrm>'
            f'<a:off x="0" y="0"/><a:ext cx="0" cy="0"/></xdr:xfrm><a:graphic><a:graphicData uri="{_C}">'
            f'<c:chart xmlns:c="{_C}" xmlns:r="{_R}" r:id="rId1"/></a:graphicData></a:graphic></xdr:graphicFrame>'
            f"<xdr:clientData/></xdr:twoCellAnchor></xdr:wsDr>")
