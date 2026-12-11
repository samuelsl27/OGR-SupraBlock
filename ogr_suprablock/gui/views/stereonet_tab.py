# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The stereonet in a tab (spec 010, RF-19 to RF-21): the widget of OGR-CoreBlock 014 with what
:func:`ogr_suprablock.core.views.stereo.stereo_data` gives, labelled by failure («Joint 1 - Wedge 45/125»; the widget
adds the orientation), the poles in the colour of their set, the failures with the colour of state and a ring, the
sliding direction of the blocks in view, and the kinematic limits when asked (decision 3)."""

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
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ogr_ui.i18n import tr

from ogr_suprablock.gui.views.common import analysis_name

_ROLE_COLOURS = {"face": "stereo_face", "upper_face": "stereo_upper_face", "tension_crack": "stereo_upper_face",
                 "wedge": "stereo_wedge", "planar": "stereo_planar", "toppling": "stereo_toppling",
                 "joint": "stereo_wedge"}


def stereonet_data(found: dict, display) -> StereonetData:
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
                                  colours[_ROLE_COLOURS.get(role, "stereo_wedge")],
                                  "dash" if role in ("face", "upper_face", "tension_crack") else "solid",
                                  show_pole=plane["number"] is not None, failed=any(plane["failures"].values()),
                                  failures=failures, family=plane["family"] if plane["family"] in families else None))
    intersections = [StereoIntersection(i["key"], i["planes"], "", colours["selection"] if i["viewed"] else None,
                                        failed=i["failed"]) for i in found["intersections"]]
    lines = [StereoLine(line["key"], tr("Sliding {analysis}").format(analysis=analysis_name(line["analysis"])),
                        line["trend"], line["plunge"], colours[_ROLE_COLOURS[line["analysis"]]], "circle",
                        failed=line["failed"]) for line in found["lines"]]
    cones = []
    if limits_on:
        for limit in found["limits"]:
            name = tr("Planar lateral limit") if limit["analysis"] == "planar" else tr("Toppling lateral limit")
            lines.append(StereoLine(limit["key"], f"{name} ±{limit['limit']:g}°", limit["trend"], 0.0,
                                    colours[_ROLE_COLOURS[limit["analysis"]]], "plus", "radius"))
        for cone in found["cones"]:
            cones.append(StereoCone.friction(cone["key"], tr("Friction cone: {name}").format(name=cone["name"]),
                                             cone["phi"], "planes", cone["colour"], "dot"))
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
        if options:
            wanted = StereonetOptions.from_dict(options)
            if wanted != self.widget.options():
                self.widget.blockSignals(True)
                self.widget.set_options(wanted)
                self.widget.blockSignals(False)
