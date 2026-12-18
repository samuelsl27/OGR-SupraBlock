# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The stereonet in a tab (spec 010, RF-19 to RF-21): the widget of OGR-CoreBlock 014 with what
:func:`ogr_suprablock.core.views.stereo.stereo_data` gives, labelled by failure («Joint 1 - Wedge 45/125»; the widget
adds the orientation), the poles in the colour of their set, the failures with the colour of state and a ring, the
sliding direction of the blocks in view, and the kinematic limits when asked (decision 3).

Review R01-24: with more than :data:`MANY_JOINTS` joints the net opens with the poles alone while the project keeps no
options of its own (RF-2), and every colour is brought to the ink of the theme just enough to read on its canvas
(RF-3). That no label is on another, and that the rest are named under the cursor, is the widget's (RF-1)."""

from __future__ import annotations

from ogr_coreblock.ui.stereonet import (
    StereoCone,
    StereoFamily,
    StereoIntersection,
    StereoLine,
    StereonetData,
    StereonetOptions,
    StereonetWidget,
    StereoPlane,
)
from dataclasses import replace

from ogr_coreblock.ui.colours import contrast_ratio
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ogr_ui.i18n import tr
from ogr_ui.themes import current_theme, theme_color

from ogr_suprablock.gui.views.common import analysis_name

_ROLE_COLOURS = {"face": "stereo_face", "upper_face": "stereo_upper_face", "tension_crack": "stereo_upper_face",
                 "wedge": "stereo_wedge", "planar": "stereo_planar", "toppling": "stereo_toppling",
                 "joint": "stereo_wedge"}

#: review R01-24, RF-2: more numbered joints than this and the net opens with the poles alone (111 joints give 2297
#: wedge intersections; 12 give 66 at most)
MANY_JOINTS = 12
#: review R01-24, RF-3: the contrast with the canvas of a colour that carries a label (WCAG 2.1, 1.4.3, text) and of
#: one that does not (1.4.11, graphical objects)
TEXT_CONTRAST, GRAPHIC_CONTRAST = 4.5, 3.0


def _rgb(colour: str) -> tuple[int, int, int]:
    text = colour.lstrip("#")
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


def readable(colour: str, background: str, ink: str, least: float) -> str:
    """``colour`` if its contrast with ``background`` reaches ``least`` (WCAG 2.1, «contrast ratio»); else mixed with
    ``ink`` (the text colour of the theme, which reads on that background) in steps of 5 % until it does: the same
    hue, only as much nearer the ink as it needs (review R01-24, RF-3)."""

    if contrast_ratio(colour, background) >= least:
        return colour
    start, end = _rgb(colour), _rgb(ink)
    mixed = colour
    for step in range(1, 21):
        t = step / 20.0
        mixed = "#" + "".join(f"{round(a + (b - a) * t):02x}" for a, b in zip(start, end))
        if contrast_ratio(mixed, background) >= least:
            break
    return mixed


def joint_count(found: dict) -> int:
    """The numbered joints (spec 003) among the planes of ``found`` (what ``stereo_data`` gives)."""

    return sum(1 for plane in found["planes"] if plane["number"] is not None)


def opening_options(found: dict) -> StereonetOptions:
    """The options of a net whose project keeps none (review R01-24, RF-2): those of the widget, without the great
    circles and the intersections when there are more than :data:`MANY_JOINTS` joints (poles for many planes: Hoek
    and Bray 1981, ch. 3)."""

    options = StereonetOptions()
    if joint_count(found) > MANY_JOINTS:
        options = replace(options, show_planes=False, show_intersections=False)
    return options


def stereonet_data(found: dict, display) -> StereonetData:
    theme = current_theme()
    background, ink = theme_color("canvas_bg", theme), theme_color("ink", theme)

    def labelled(colour: str) -> str:  # a plane or a line: it carries a label
        return readable(colour, background, ink, TEXT_CONTRAST)

    def graphic(colour: str) -> str:
        return readable(colour, background, ink, GRAPHIC_CONTRAST)

    colours = display["colours"]
    limits_on = bool(display["stereonet"]["kinematic_limits"])
    families = {f["key"]: f for f in found["families"]}
    planes = []
    for plane in found["planes"]:
        role = plane["role"]
        if role == "face":
            name = tr("Slope Face")
        elif role == "upper_face":
            name = tr("Upper Face")
        elif role == "tension_crack":
            name = tr("Tension Crack")
        else:
            analyses = ", ".join(analysis_name(a) for a in plane["analyses"])
            joint = tr("Joint {number}").format(number=plane["number"])
            name = f"{joint} - {analyses}" if analyses else joint
        failures = tuple(f"{analysis_name(a)} - {tr('Failed') if failed else tr('Passed')}"
                         for a, failed in plane["failures"].items())
        planes.append(StereoPlane(plane["key"], name, plane["dip"], plane["dip_direction"],
                                  labelled(colours[_ROLE_COLOURS.get(role, "stereo_wedge")]),
                                  "dash" if role in ("face", "upper_face", "tension_crack") else "solid",
                                  show_pole=plane["number"] is not None, failed=any(plane["failures"].values()),
                                  failures=failures, family=plane["family"] if plane["family"] in families else None))
    viewed = graphic(colours["selection"])
    intersections = [StereoIntersection(i["key"], i["planes"], "", viewed if i["viewed"] else None,
                                        failed=i["failed"]) for i in found["intersections"]]
    lines = [StereoLine(line["key"], tr("Sliding {analysis}").format(analysis=analysis_name(line["analysis"])),
                        line["trend"], line["plunge"], labelled(colours[_ROLE_COLOURS[line["analysis"]]]), "circle",
                        failed=line["failed"]) for line in found["lines"]]
    cones = []
    if limits_on:
        for limit in found["limits"]:
            name = tr("Planar lateral limit") if limit["analysis"] == "planar" else tr("Toppling lateral limit")
            lines.append(StereoLine(limit["key"], f"{name} ±{limit['limit']:g}°", limit["trend"], 0.0,
                                    labelled(colours[_ROLE_COLOURS[limit["analysis"]]]), "plus", "radius"))
        for cone in found["cones"]:
            cones.append(StereoCone.friction(cone["key"], tr("Friction cone: {name}").format(name=cone["name"]),
                                             cone["phi"], "planes", graphic(cone["colour"]), "dot"))
    family_items = [StereoFamily(f["key"], f["name"], f["colour"]) for f in found["families"]]
    return StereonetData(tuple(planes), tuple(intersections), tuple(lines), tuple(cones), (), tuple(family_items),
                         bool(found["computed"]))


class StereonetTab(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("tab_stereonet")
        self.widget = StereonetWidget(self)
        self.widget.set_fields_visible(False)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.widget)

    def set_stereo(self, found: dict, display) -> None:
        self.widget.set_data(stereonet_data(found, display))
        options = dict(display["stereonet"]["options"])
        # review R01-24, RF-2: a project that keeps no options opens as its joints say; set without the signal, as the
        # kept ones, so that opening the tab writes nothing in the project
        wanted = StereonetOptions.from_dict(options) if options else opening_options(found)
        if wanted != self.widget.options():
            self.widget.blockSignals(True)
            self.widget.set_options(wanted)
            self.widget.blockSignals(False)
