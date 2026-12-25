# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The project file, ``.ogrsb`` (spec 001, RF-6 to RF-11; plan, «Fichero» and «Guardado atómico»).

Strict JSON (RFC 8259: no ``NaN`` nor ``Infinity``), UTF-8 written as is, indented by 2, keys in the
fixed order the code writes them, a final newline: opening and saving an unchanged file gives the
same bytes. The envelope::

    {"format": "ogrsb", "format_version": 1,
     "written_by": {"program": …, "ogr_coreblock": …},
     "units": "metric_kpa",
     "model": {<one key per registered section, in their order>},
     "results": {<analysis>: {"model_fingerprint", "program", "ogr_coreblock", "data"}}}

The values of the model are internal units. In the results, a value that is not finite is written as
the text ``"inf"``, ``"-inf"`` or ``"nan"`` and read back as the number (RF-7; as OGR-Core writes
the arguments of its messages); in the model it is an error. A field this version does not know, or
one that is missing, is refused by its path (decision 26), and so is a later format version.

Each spec that adds a section raises :data:`CURRENT_VERSION` and registers in :data:`MIGRATIONS` the
step from the previous version (the missing section takes its defaults), with its sample file in
``tests/data/`` (RF-8; decision 33).

Version 1: spec 001 (``settings``). Version 2: spec 002 (``slope``). Version 3: spec 003 (``joints``).
Version 4: spec 004 (``settings.design``, ``settings.wedge``, ``joints.basal``). Version 5: spec 005
(``settings.planar``, and the planar analysis among ``settings.analyses``). Version 6: spec 006
(``settings.toppling``, and the toppling analysis among ``settings.analyses``). Version 7: spec 007
(``water``, and ``water`` in each joint property). Version 8: spec 008 (``loads``). Version 9: spec 009 (``support``,
and ``settings.toppling.bolt_force_couple``). Version 10: spec 010 (``views``). Version 11: spec 011
(``sensitivity``). Version 12: spec 012. Version 13: spec 013 (``bench``). Version 14: spec 015 (``mode_filter``,
``scale``). Version 15: spec 016 (``summary``, ``report``). Version 16: spec 018 (``settings.toppling.toppling_model``,
the intact rock in ``slope.material``, ``loads.application.shearing`` and ``.flexural``, two colours of the views).
Version 17: R01-04 (``settings.strength.barton_bandis_limit``). Version 18: R01-30 (``water.groundwater.percent`` and
``.peak``). Version 19: R01-12 (``mode_filter.minimum``). Version 20: R01-25 (the ``orientation`` of each pressure
and point load in ``loads``). Version 21: R01-31 (the distribution of the spacing of each joint set and of each bolt
property). Version 22: R02-04 (``slope.automatic_length``). Version 23: R02-11 (``views.display.results.force_diagrams``).
Version 24: R02-13 (the distributions of the pressures and of the seismic coefficients in ``loads.distributions``).
Version 25: R02-15 (``settings.toppling.bolt_tension_only``). Version 26: R02-10 (``water.ponded.enters_joints``).
Version 27: R02-19 (``random`` and ``strength`` in the statistics of each joint property). Version 28: R02-17
(``bonded_percent`` in each bolt property). Version 29: R02-25 (``slope.crack_statistics``, and ``images``, ``accent``,
``font`` and ``view_page`` in ``report``).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Collection, Mapping

from ogr_suprablock.core.messages import TYPE_NAMES, FieldError, ProjectError, Term, say
from ogr_suprablock.core.project.compute import ANALYSES, Result
from ogr_suprablock.core.project.model import Project
from ogr_suprablock.core.project.sections import (
    SECTIONS,
    NonFinite,
    expect_object,
    expect_text,
)

FORMAT = "ogrsb"
SUFFIX = ".ogrsb"
#: the version this program writes (2: spec 002 adds the slope; 3: spec 003 adds the joints; 4: spec 004
#: adds the design and wedge settings and the basal joint set; 5: spec 005 adds the planar analysis and its
#: orientation definition; 6: spec 006 adds the toppling analysis and its block generation; 7: spec 007 adds
#: the water and the water of each joint property; 8: spec 008 adds the loads; 9: spec 009 adds the support; 10: spec 010 adds the views;
#: 11: spec 011 adds the sensitivity analyses; 12: spec 012 adds the statistics of the settings, the distributions of
#: the data and the option of the probability in the titles; 13: spec 013 adds the persistence and the bench design;
#: 14: spec 015 adds the mode filter and the scaling of the blocks; 15: spec 016 adds the project summary and the options
#: of the report; 16: spec 018 adds the toppling model, the intact rock, two ratios of the point of application and two
#: colours of the toppling modes; 17: R01-04 adds the limit of the angle of Barton-Bandis; 18: R01-30 adds the percent
#: filled of the groundwater and the place of its peak pressure; 19: R01-12 adds the minimum size of the blocks; 20: R01-25
#: adds the orientation of the pressures and the point loads; 21: R01-31 adds the distribution of the spacing of each
#: joint set and the distributions of each bolt property; 22: R02-04 adds the automatic length of the slope;
#: 23: R02-11 adds the option of the force diagrams of the bolts; 24: R02-13 adds the distributions of the pressures and
#: of the seismic coefficients; 25: R02-15 adds the bolts of the toppling at their tensile capacity alone;
#: 26: R02-10 adds whether the ponded water enters the joints; 27: R02-19 adds the random shear strength of each joint
#: property; 28: R02-17 adds the bonded length of a bolt property as a percentage of the bolt;
#: 29: R02-25 adds the Fisher distribution of the tension crack, the pictures, the colour and the font of the report and
#: the header and footer of a printed view; 30: R02-28 adds the wireframe and the width of the edges of the 3D view)
CURRENT_VERSION = 30


def _version_1_to_2(document: dict) -> dict:
    """Spec 002, RF-21: a file of version 1 had no slope; it takes the default one."""

    model = document.get("model")
    if isinstance(model, dict) and "slope" not in model:
        slope = SECTIONS["slope"]
        document["model"] = {**model, "slope": slope.write(slope.default())}
    return document


def _version_2_to_3(document: dict) -> dict:
    """Spec 003, RF-21: a file of version 2 had no joints; it takes the default ones (English names)."""

    model = document.get("model")
    if isinstance(model, dict) and "joints" not in model:
        joints = SECTIONS["joints"]
        document["model"] = {**model, "joints": joints.write(joints.default())}
    return document


def _version_3_to_4(document: dict) -> dict:
    """Spec 004, RF-19: a file of version 3 had no design nor wedge settings, every registered analysis
    (the wedge now) is active, and the basal joint set is the default one (40/180 with the first
    property)."""

    from ogr_suprablock.core.joints.model import default_basal
    from ogr_suprablock.core.project.compute import ANALYSES

    model = document.get("model")
    if not isinstance(model, dict):
        return document
    model = dict(model)
    settings = model.get("settings")
    if isinstance(settings, dict) and "design" not in settings:
        defaults = SECTIONS["settings"].write(SECTIONS["settings"].default())
        analyses = settings.get("analyses")
        if isinstance(analyses, dict):
            analyses = {**{key: True for key in ANALYSES}, **analyses}
        model["settings"] = {**settings, "analyses": analyses, "design": defaults["design"],
                             "wedge": defaults["wedge"]}
    joints = model.get("joints")
    if isinstance(joints, dict) and "basal" not in joints:
        properties = joints.get("properties")
        first = properties[0].get("key", "") if isinstance(properties, list) and properties and \
            isinstance(properties[0], dict) else ""
        basal = default_basal(())
        model["joints"] = {**joints, "basal": {"colour": basal.colour, "orientations": [
            {"dip": o.dip, "dip_direction": o.dip_direction, "property": first} for o in basal.orientations]}}
    document["model"] = model
    return document


def _version_4_to_5(document: dict) -> dict:
    """Spec 005, RF-18: a file of version 4 had no planar settings: the true dip, and every registered
    analysis (the planar one now) active."""

    from ogr_suprablock.core.project.compute import ANALYSES

    model = document.get("model")
    if not isinstance(model, dict):
        return document
    settings = model.get("settings")
    if isinstance(settings, dict) and "planar" not in settings:
        defaults = SECTIONS["settings"].write(SECTIONS["settings"].default())
        analyses = settings.get("analyses")
        if isinstance(analyses, dict):
            analyses = {**{key: True for key in ANALYSES}, **analyses}
        document["model"] = {**model, "settings": {**settings, "analyses": analyses, "planar": defaults["planar"]}}
    return document


def _version_5_to_6(document: dict) -> dict:
    """Spec 006, RF-2: a file of version 5 had no toppling settings: the blocks by equal area, and every
    registered analysis (the toppling now) active."""

    from ogr_suprablock.core.project.compute import ANALYSES

    model = document.get("model")
    if not isinstance(model, dict):
        return document
    settings = model.get("settings")
    if isinstance(settings, dict) and "toppling" not in settings:
        defaults = SECTIONS["settings"].write(SECTIONS["settings"].default())
        analyses = settings.get("analyses")
        if isinstance(analyses, dict):
            analyses = {**{key: True for key in ANALYSES}, **analyses}
        document["model"] = {**model, "settings": {**settings, "analyses": analyses,
                                                   "toppling": defaults["toppling"]}}
    return document


def _version_6_to_7(document: dict) -> dict:
    """Spec 007, RF-5: a file of version 6 had no water: it takes the default one (dry, the metric unit weights),
    and every joint property the groundwater applied and no pressure."""

    model = document.get("model")
    if not isinstance(model, dict):
        return document
    model = dict(model)
    if "water" not in model:
        model["water"] = SECTIONS["water"].write(SECTIONS["water"].default())
    joints = model.get("joints")
    if isinstance(joints, dict) and isinstance(joints.get("properties"), list):
        model["joints"] = {**joints, "properties": [
            {**prop, "water": {"apply": True, "pressure": 0.0}} if isinstance(prop, dict) and "water" not in prop
            else prop for prop in joints["properties"]]}
    document["model"] = model
    return document


def _version_7_to_8(document: dict) -> dict:
    """Spec 008, RF-3: a file of version 7 had no loads: it takes the default ones (none, the ratio 0.75)."""

    model = document.get("model")
    if not isinstance(model, dict):
        return document
    if "loads" not in model:
        document["model"] = {**model, "loads": SECTIONS["loads"].write(SECTIONS["loads"].default())}
    return document


def _version_8_to_9(document: dict) -> dict:
    """Spec 009, RF-3: a file of version 8 had no support: it takes the default one (a bolt property, no bolt, no
    shotcrete), and the bolts inside the toppling blocks do not act as a force couple."""

    model = document.get("model")
    if not isinstance(model, dict):
        return document
    model = dict(model)
    if "support" not in model:
        model["support"] = SECTIONS["support"].write(SECTIONS["support"].default())
    settings = model.get("settings")
    if isinstance(settings, dict) and isinstance(settings.get("toppling"), dict) and \
            "bolt_force_couple" not in settings["toppling"]:
        model["settings"] = {**settings, "toppling": {**settings["toppling"], "bolt_force_couple": False}}
    document["model"] = model
    return document


def _version_9_to_10(document: dict) -> dict:
    """Spec 010, RF-30: a file of version 9 had no views: the default columns, no filter and the default display
    options."""

    model = document.get("model")
    if isinstance(model, dict) and "views" not in model:
        document["model"] = {**model, "views": SECTIONS["views"].write(SECTIONS["views"].default())}
    return document


def _version_10_to_11(document: dict) -> dict:
    """Spec 011, RF-15: a file of version 10 had no sensitivity analysis: none for any failure."""

    model = document.get("model")
    if isinstance(model, dict) and "sensitivity" not in model:
        document["model"] = {**model, "sensitivity": SECTIONS["sensitivity"].write(SECTIONS["sensitivity"].default())}
    return document


def _version_11_to_12(document: dict) -> dict:
    """Spec 012, RF-22: a file of version 11 is deterministic and no datum has a distribution: the statistics of the
    settings by default, no distribution in the slope, the water, the loads and the point loads, the joint properties
    without distributions nor correlation, the sets with their dip and dip direction apart and no orientation with
    statistics, and the probability in the titles as a fraction."""

    model = document.get("model")
    if not isinstance(model, dict):
        return document
    model = dict(model)
    settings = model.get("settings")
    if isinstance(settings, dict) and "statistics" not in settings:
        model["settings"] = {**settings,
                             "statistics": SECTIONS["settings"].write(SECTIONS["settings"].default())["statistics"]}
    for key in ("slope", "water", "loads"):
        section = model.get(key)
        if isinstance(section, dict) and "distributions" not in section:
            section = {**section, "distributions": {}}
            if key == "loads" and isinstance(section.get("point_loads"), list):
                section["point_loads"] = [{**p, "distribution": None} if isinstance(p, dict) and "distribution" not in p
                                          else p for p in section["point_loads"]]
            model[key] = section
    joints = model.get("joints")
    if isinstance(joints, dict):
        joints = dict(joints)
        statistics = {"method": "dip_dip_direction", "fisher_option": "std"}

        def family(item):
            if not isinstance(item, dict):
                return item
            item = {**item}
            item.setdefault("statistics", dict(statistics))
            if isinstance(item.get("orientations"), list):
                item["orientations"] = [{**o, "statistics": None} if isinstance(o, dict) and "statistics" not in o
                                        else o for o in item["orientations"]]
            return item

        if isinstance(joints.get("properties"), list):
            joints["properties"] = [{**p, "statistics": {"distributions": {}, "correlate": False, "correlation": -0.5}}
                                    if isinstance(p, dict) and "statistics" not in p else p
                                    for p in joints["properties"]]
        if isinstance(joints.get("families"), list):
            joints["families"] = [family(f) for f in joints["families"]]
        if isinstance(joints.get("basal"), dict):
            joints["basal"] = family(joints["basal"])
        model["joints"] = joints
    views = model.get("views")
    if isinstance(views, dict) and isinstance(views.get("display"), dict) and "results" not in views["display"]:
        model["views"] = {**views, "display": {**views["display"], "results": {"probability_percent": False}}}
    document["model"] = model
    return document


def _version_12_to_13(document: dict) -> dict:
    """Spec 013, RF-21: a file of version 12 had no persistence nor bench design: both off, with their defaults."""

    model = document.get("model")
    if isinstance(model, dict) and "bench" not in model:
        document["model"] = {**model, "bench": SECTIONS["bench"].write(SECTIONS["bench"].default())}
    return document


def _version_13_to_14(document: dict) -> dict:
    """Spec 015, RF-16: a file of version 13 had no mode filter nor scaling: neither applied, with their defaults."""

    model = document.get("model")
    if isinstance(model, dict):
        added = {key: SECTIONS[key].write(SECTIONS[key].default()) for key in ("mode_filter", "scale")
                 if key not in model}
        document["model"] = {**model, **added}
    return document


def _version_14_to_15(document: dict) -> dict:
    """Spec 016, RF-1, RF-18: a file of version 14 had no project summary nor options of the report: their defaults
    (the summary without a date)."""

    model = document.get("model")
    if isinstance(model, dict):
        added = {key: SECTIONS[key].write(SECTIONS[key].default()) for key in ("summary", "report")
                 if key not in model}
        document["model"] = {**model, **added}
    return document


def _version_15_to_16(document: dict) -> dict:
    """Spec 018, RF-2: a file of version 15 had the block toppling only: the model «block», the intact rock, the
    ratios of shearing and flexural blocks and the colours of their modes take their defaults."""

    model = document.get("model")
    if not isinstance(model, dict):
        return document
    model = dict(model)
    settings = model.get("settings")
    if isinstance(settings, dict) and isinstance(settings.get("toppling"), dict) and \
            "toppling_model" not in settings["toppling"]:
        toppling = settings["toppling"]
        model["settings"] = {**settings, "toppling": {"block_generation": toppling.get("block_generation"),
                                                      "toppling_model": "block",
                                                      **{k: v for k, v in toppling.items() if k != "block_generation"}}}
    defaults = {"slope": ("material", SECTIONS["slope"].write(SECTIONS["slope"].default())["material"]),
                "loads": ("application", SECTIONS["loads"].write(SECTIONS["loads"].default())["application"])}
    for key, (group, values) in defaults.items():
        section = model.get(key)
        if isinstance(section, dict) and isinstance(section.get(group), dict):
            model[key] = {**section, group: {**values, **section[group]}}
    views = model.get("views")
    if isinstance(views, dict) and isinstance(views.get("display"), dict) and \
            isinstance(views["display"].get("colours"), dict):
        from ogr_suprablock.core.views.model import COLOURS

        colours = views["display"]["colours"]
        model["views"] = {**views, "display": {**views["display"],
                                               "colours": {k: colours.get(k, COLOURS[k]) for k in COLOURS}
                                               | {k: v for k, v in colours.items() if k not in COLOURS}}}
    document["model"] = model
    return document


def _version_16_to_17(document: dict) -> dict:
    """R01-04, plan, decision 2: a file of version 16 had no limit of the angle of Barton-Bandis: it opens with it, the
    side the correction takes."""

    model = document.get("model")
    if isinstance(model, dict) and isinstance(model.get("settings"), dict) and "strength" not in model["settings"]:
        document["model"] = {**model, "settings": {**model["settings"], "strength": {"barton_bandis_limit": True}}}
    return document


def _version_17_to_18(document: dict) -> dict:
    """R01-30, RF-4: a file of version 17 had no percent filled of the groundwater: it opens with 100 % and the peak at
    mid-height, which nothing used (the method did not exist)."""

    model = document.get("model")
    water = model.get("water") if isinstance(model, dict) else None
    groundwater = water.get("groundwater") if isinstance(water, dict) else None
    if isinstance(groundwater, dict):
        groundwater = {**groundwater, "percent": groundwater.get("percent", 100.0),
                       "peak": groundwater.get("peak", "mid_height")}
        document["model"] = {**model, "water": {**water, "groundwater": groundwater}}
    return document


def _version_18_to_19(document: dict) -> dict:
    """R01-12, RF-3: a file of version 18 had no minimum size of the blocks: none ticked, with the default values."""

    model = document.get("model")
    found = model.get("mode_filter") if isinstance(model, dict) else None
    if isinstance(found, dict) and "minimum" not in found:
        from ogr_suprablock.core.modes.model import MinimumSize
        from ogr_suprablock.core.modes.section import write_minimum

        document["model"] = {**model, "mode_filter": {**found, "minimum": write_minimum(MinimumSize())}}
    return document


def _version_19_to_20(document: dict) -> dict:
    """R01-25, RF-1: a file of version 19 gave every pressure and point load by its trend and plunge: they open so (a
    new one is normal to its face)."""

    model = document.get("model")
    loads = model.get("loads") if isinstance(model, dict) else None
    if isinstance(loads, dict):
        loads = dict(loads)
        pressure = loads.get("pressure")
        if isinstance(pressure, dict):
            loads["pressure"] = {face: {**part, "orientation": part.get("orientation", "trend_plunge")}
                                 if isinstance(part, dict) else part for face, part in pressure.items()}
        points = loads.get("point_loads")
        if isinstance(points, list):
            loads["point_loads"] = [{**item, "orientation": item.get("orientation", "trend_plunge")}
                                    if isinstance(item, dict) else item for item in points]
        document["model"] = {**model, "loads": loads}
    return document


def _version_20_to_21(document: dict) -> dict:
    """R01-31, RF-5: a file of version 20 had no distribution of the spacing of a joint set nor of the parameters of a
    bolt property: they open without any (nothing was sampled; the fingerprints do not change)."""

    model = document.get("model")
    if not isinstance(model, dict):
        return document
    model = dict(model)
    joints = model.get("joints")
    if isinstance(joints, dict) and isinstance(joints.get("families"), list):
        model["joints"] = {**joints, "families": [
            {**f, "toppling": {**f["toppling"], "spacing_distribution": f["toppling"].get("spacing_distribution")}}
            if isinstance(f, dict) and isinstance(f.get("toppling"), dict) else f for f in joints["families"]]}
    support = model.get("support")
    if isinstance(support, dict) and isinstance(support.get("bolt_properties"), list):
        model["support"] = {**support, "bolt_properties": [
            {**p, "statistics": p.get("statistics", {"distributions": {}})} if isinstance(p, dict) else p
            for p in support["bolt_properties"]]}
    document["model"] = model
    return document


def _version_21_to_22(document: dict) -> dict:
    """R02-04, RF-1: a file of version 21 computed the automatic length of the slope with 25 m whatever its units: it
    opens so; opening it through the API then gives it the length of its units (25 ft in an imperial one) and says it
    (RF-4)."""

    model = document.get("model")
    slope = model.get("slope") if isinstance(model, dict) else None
    if isinstance(slope, dict):
        document["model"] = {**model, "slope": {**slope, "automatic_length": slope.get("automatic_length", 25.0)}}
    return document


def _version_22_to_23(document: dict) -> dict:
    """R02-11, RF-3: a file of version 22 had no force diagrams on the bolts: it opens without them."""

    model = document.get("model")
    views = model.get("views") if isinstance(model, dict) else None
    display = views.get("display") if isinstance(views, dict) else None
    results = display.get("results") if isinstance(display, dict) else None
    if isinstance(results, dict):
        results = {**results, "force_diagrams": results.get("force_diagrams", False)}
        document["model"] = {**model, "views": {**views, "display": {**display, "results": results}}}
    return document


def _version_23_to_24(document: dict) -> dict:
    """R02-13, RF-4: ``loads.distributions`` takes five keys more; a file of version 23 has none of them and stays as it
    is. The version goes up so that an earlier program says the file is of a later one."""

    return document


def _version_24_to_25(document: dict) -> dict:
    """R02-15, RF-4: a file of version 24 took the diagram of each bolt in the toppling: it opens so."""

    model = document.get("model")
    settings = model.get("settings") if isinstance(model, dict) else None
    toppling = settings.get("toppling") if isinstance(settings, dict) else None
    if isinstance(toppling, dict):
        toppling = {**toppling, "bolt_tension_only": toppling.get("bolt_tension_only", False)}
        document["model"] = {**model, "settings": {**settings, "toppling": toppling}}
    return document


def _version_25_to_26(document: dict) -> dict:
    """R02-10, RF-7: in a file of version 25 the ponded water only loaded the free faces: it opens so."""

    model = document.get("model")
    water = model.get("water") if isinstance(model, dict) else None
    ponded = water.get("ponded") if isinstance(water, dict) else None
    if isinstance(ponded, dict):
        ponded = {**ponded, "enters_joints": ponded.get("enters_joints", False)}
        document["model"] = {**model, "water": {**water, "ponded": ponded}}
    return document


def _version_26_to_27(document: dict) -> dict:
    """R02-19, RF-5: in a file of version 26 only the parameters of a joint property were random: it opens so."""

    from ogr_suprablock.core.joints.model import DEFAULT_STRENGTH_CV, PARAMETERS, STRENGTH_DISTRIBUTIONS

    model = document.get("model")
    joints = model.get("joints") if isinstance(model, dict) else None
    properties = joints.get("properties") if isinstance(joints, dict) else None
    if isinstance(properties, list):
        new = {"random": PARAMETERS, "strength": {"distribution": STRENGTH_DISTRIBUTIONS[0], "cv": DEFAULT_STRENGTH_CV}}
        properties = [{**p, "statistics": {**p["statistics"], **{k: p["statistics"].get(k, v) for k, v in new.items()}}}
                      if isinstance(p, dict) and isinstance(p.get("statistics"), dict) else p for p in properties]
        document["model"] = {**model, "joints": {**joints, "properties": properties}}
    return document


def _version_27_to_28(document: dict) -> dict:
    """R02-17, RF-1d: in a file of version 27 the bonded length was always in m: it opens so."""

    model = document.get("model")
    support = model.get("support") if isinstance(model, dict) else None
    if isinstance(support, dict) and isinstance(support.get("bolt_properties"), list):
        properties = [{**p, "bonded_percent": p.get("bonded_percent")} if isinstance(p, dict) else p
                      for p in support["bolt_properties"]]
        document["model"] = {**model, "support": {**support, "bolt_properties": properties}}
    return document


def _version_28_to_29(document: dict) -> dict:
    """R02-25, RF-6: a file of version 28 opens with the dip and the dip direction of the crack apart, as it was, and
    the report and the printed views without anything new."""

    model = document.get("model")
    if isinstance(model, dict):
        model = dict(model)
        if isinstance(model.get("slope"), dict):
            model["slope"] = {"crack_statistics": {"method": "dip_dip_direction", "fisher_option": "std",
                                                   "fisher": None}, **model["slope"]}
        if isinstance(model.get("report"), dict):
            model["report"] = {"images": [], "accent": "", "font": "",
                               "view_page": {"header": "", "own_footer": False, "footer": ""}, **model["report"]}
        document["model"] = model
    return document


def _version_29_to_30(document: dict) -> dict:
    """R02-28, RF-3 and RF-5: a file of version 29 opens with the 3D view as it was drawn: with faces, and its edges of
    1.5 px."""

    model = document.get("model")
    views = model.get("views") if isinstance(model, dict) else None
    display = views.get("display") if isinstance(views, dict) else None
    if isinstance(display, dict) and isinstance(display.get("view3d"), dict):
        view3d = {"wireframe": False, "edge_width": 1.5, **display["view3d"]}
        document["model"] = {**model, "views": {**views, "display": {**display, "view3d": view3d}}}
    return document


#: version n → the step that turns a file of version n into one of version n + 1
MIGRATIONS: dict[int, Callable[[dict], dict]] = {1: _version_1_to_2, 2: _version_2_to_3, 3: _version_3_to_4,
                                                 4: _version_4_to_5, 5: _version_5_to_6, 6: _version_6_to_7,
                                                 7: _version_7_to_8, 8: _version_8_to_9,
                                                 9: _version_9_to_10, 10: _version_10_to_11, 11: _version_11_to_12,
                                                 12: _version_12_to_13, 13: _version_13_to_14,
                                                 14: _version_14_to_15, 15: _version_15_to_16,
                                                 16: _version_16_to_17, 17: _version_17_to_18,
                                                 18: _version_18_to_19, 19: _version_19_to_20,
                                                 20: _version_20_to_21, 21: _version_21_to_22,
                                                 22: _version_22_to_23, 23: _version_23_to_24,
                                                 24: _version_24_to_25, 25: _version_25_to_26,
                                                 26: _version_26_to_27, 27: _version_27_to_28,
                                                 28: _version_28_to_29, 29: _version_29_to_30}

_ENVELOPE = ("format", "format_version", "written_by", "units", "model", "results")
_RESULT = ("model_fingerprint", "program", "ogr_coreblock", "data")
_NON_FINITE = {"inf": math.inf, "-inf": -math.inf, "nan": math.nan}


@dataclass(frozen=True)
class Loaded:
    """What a file gave: the project, its stored results, the version it was converted from (None
    when it was current) and who wrote it."""

    project: Project
    results: Mapping[str, Result]
    converted_from: int | None
    written_by: Mapping[str, str]


# ------------------------------------------------------------ writing (RF-6, RF-7)


def _encode(value: Any) -> Any:
    if isinstance(value, float) and not math.isfinite(value):
        return "nan" if math.isnan(value) else ("inf" if value > 0 else "-inf")
    if isinstance(value, Mapping):
        return {k: _encode(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_encode(v) for v in value]
    return value


def to_bytes(project: Project, results: Mapping[str, Result], program: str, core: str) -> bytes:
    """The file of ``project`` and its results (only those computed without error)."""

    document = {
        "format": FORMAT,
        "format_version": CURRENT_VERSION,
        "written_by": {"program": program, "ogr_coreblock": core},
        "units": project.units,
        "model": {key: SECTIONS[key].write(value) for key, value in project.sections.items()},
        "results": {key: {"model_fingerprint": r.model_fingerprint, "program": r.program,
                          "ogr_coreblock": r.ogr_coreblock, "data": _encode(dict(r.data))}
                    for key, r in results.items() if r.data is not None and r.error is None},
    }
    text = json.dumps(document, indent=2, ensure_ascii=False, allow_nan=False)
    return (text + "\n").encode("utf-8")


# ------------------------------------------------------------ reading (RF-8, RF-9)


def _decode(value: Any, path: str) -> Any:
    if isinstance(value, NonFinite):
        raise FieldError("field.not_finite", path, found=value.literal)
    if isinstance(value, str) and value in _NON_FINITE:
        return _NON_FINITE[value]
    if isinstance(value, dict):
        return {k: _decode(v, f"{path}.{k}") for k, v in value.items()}
    if isinstance(value, list):
        return [_decode(v, f"{path}[{i}]") for i, v in enumerate(value)]
    return value


def parse(data: bytes) -> Any:
    """The JSON of a file, with ``NaN`` and ``Infinity`` kept as :class:`NonFinite` so that the
    field that holds one is named (RF-9)."""

    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ProjectError(say("file.not_text")) from exc
    try:
        return json.loads(text, parse_constant=NonFinite)
    except json.JSONDecodeError as exc:
        raise ProjectError(say("file.not_json", detail=f"line {exc.lineno}, column {exc.colno}: {exc.msg}")) from exc


def _upgrade(document: dict) -> tuple[dict, int | None]:
    version = document.get("format_version")
    if isinstance(version, bool) or not isinstance(version, int) or version < 0:
        raise FieldError("field.version", "format_version", found=json.dumps(version, default=str))
    if version > CURRENT_VERSION:
        raise ProjectError(say("file.newer", found=version, current=CURRENT_VERSION))
    if version == CURRENT_VERSION:
        return document, None
    start = version
    while version < CURRENT_VERSION:
        step = MIGRATIONS.get(version)
        if step is None:
            raise ProjectError(say("file.no_conversion", found=version))
        document = step(dict(document))
        version += 1
        document["format_version"] = version
    return document, start


def from_document(document: Any, unit_keys: Collection[str]) -> Loaded:
    """The project of a parsed file. ``unit_keys``: the keys of the unit systems of OGR-CoreBlock
    012, which the API gives (this layer does not import the units: RF-4)."""

    if not isinstance(document, dict) or document.get("format") != FORMAT:
        raise ProjectError(say("file.not_project"))
    document, converted_from = _upgrade(document)
    # the envelope: its fields have no parent, so their path is their name
    for key in document:
        if key not in _ENVELOPE:
            raise FieldError("field.unknown", key)
    for key in _ENVELOPE:
        if key not in document:
            raise FieldError("field.missing", key)
    written = expect_object(document["written_by"], "written_by", ("program", "ogr_coreblock"))
    written_by = {k: expect_text(written[k], f"written_by.{k}") for k in ("program", "ogr_coreblock")}
    units = expect_text(document["units"], "units")
    if units not in unit_keys:
        raise FieldError("field.choice", "units", found=units, allowed=", ".join(unit_keys))
    model = expect_object(document["model"], "model", tuple(SECTIONS))
    sections = {key: section.read(model[key], f"model.{key}") for key, section in SECTIONS.items()}
    stored = expect_object(document["results"], "results", (), tuple(ANALYSES))
    results = {}
    for key, value in stored.items():
        path = f"results.{key}"
        value = expect_object(value, path, _RESULT)
        stamp = [expect_text(value[k], f"{path}.{k}") for k in _RESULT[:3]]
        data = _decode(value["data"], f"{path}.data")
        if not isinstance(data, dict):
            raise FieldError("field.type", f"{path}.data", expected=Term(TYPE_NAMES[dict]), found=Term(TYPE_NAMES.get(type(data), type(data).__name__)))
        results[key] = Result(*stamp, data=data)
    return Loaded(Project(units, sections), results, converted_from, written_by)


def from_bytes(data: bytes, unit_keys: Collection[str]) -> Loaded:
    return from_document(parse(data), unit_keys)


# ------------------------------------------------------------ the disk (RF-10, RF-11)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_file(path: Path) -> bytes:
    try:
        return Path(path).read_bytes()
    except OSError as exc:
        raise ProjectError(say("file.cannot_read", name=Path(path).name, reason=exc.strerror or str(exc))) from exc


def on_disk_digest(path: Path) -> str | None:
    """The SHA-256 of what is on disk now, or None when there is nothing there."""

    try:
        return digest(Path(path).read_bytes())
    except OSError:
        return None


def changed_on_disk(path: Path, remembered: str | None) -> bool:
    """RF-11: the file is there and is not what was read or written last (by content: a copy or a
    synchronised folder can change its date without changing it)."""

    now = on_disk_digest(path)
    return now is not None and remembered is not None and now != remembered


def write_file(path: Path, data: bytes) -> str:
    """RF-10: write a temporary file in the same folder and replace the old one with it, so a
    failure leaves the old file as it was. Returns the digest of what was written."""

    path = Path(path)
    handle, temporary = None, None
    try:
        handle, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
        with os.fdopen(handle, "wb") as out:
            handle = None
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temporary, path)
        temporary = None
    except OSError as exc:
        raise ProjectError(say("file.cannot_write", name=path.name, reason=exc.strerror or str(exc))) from exc
    finally:
        if handle is not None:
            os.close(handle)
        if temporary is not None and os.path.exists(temporary):
            os.remove(temporary)
    return digest(data)
