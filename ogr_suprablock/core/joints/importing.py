# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Importing joints from a file (spec 003, RF-18, RF-18b; plan, «Importación en
`core/joints/importing.py`»).

OGR-CoreBlock 011 reads the file (``JointImport``: the project of version 7 or 8 of the stereonet
program, the archive or its data text alone, the results file of its version 9 (review R02-18), or a CSV
table, recognised by their content): every pole with its plane and set, the sets, the user planes and what was left out. Here the options choose what of it
becomes sets of this project:

- **planes**: ``"poles"`` (every pole), ``"means"`` (the mean plane of each set of the file, Fisher
  1953, weighted by Terzaghi 1965 if asked: ``JointImport.set_statistics``) or ``"user"`` (the planes
  the user drew);
- **keep the sets** of the file as sets (with the poles without a set in a set apart, if asked), or
  put everything in one ``target`` set (an existing one, or a new one);
- **replace** the existing sets (or the orientations of the target) or add to them;
- the joint **property** of what is imported (the first one by default);
- the **names** of the sets made, in the language of the caller.

An orientation already in its set (to 1e-9°) is not imported twice, and is counted (RF-18b): the
finished projects of the tutorials of the reference program have the orientations of their files less
those repeated in a set (decision 8 of spec 003). ``ogr_coreblock.io`` is imported when used: it brings
the statistics (scipy) with it, too slow for the start of the program.

Units: degrees.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from pathlib import Path

from ogr_suprablock.core.joints.model import (
    FISHER,
    FISHER_K,
    Family,
    Joints,
    Orientation,
    check_joints,
    free_colour,
    free_key,
)
from ogr_suprablock.core.messages import FieldError, ProjectError, Said, say

PLANES = ("poles", "means", "user")
#: the reasons of OGR-CoreBlock 011 a file is not read at all, and the message that says each
_FILE_REASONS = ("not_a_joint_file", "version_unknown", "orientation_format_unknown", "archive_unsafe",
                 "archive_too_large", "archive_damaged", "no_data", "csv_columns_unknown")


@dataclass(frozen=True)
class ImportNames:
    """The names of the sets an import makes, in the language of the caller: ``joint_set`` with
    ``{n}``, for a set of the file without a name and for a new target set."""

    joint_set: str = "Joint set {n}"
    unassigned: str = "Unassigned joints"
    user_planes: str = "User planes"


@dataclass(frozen=True)
class ImportOptions:
    """What an import takes (RF-18): see the module. ``target``: the key of an existing set, or "" for a
    new one; ``property``: the key of a property, or "" for the first one."""

    planes: str = "poles"
    keep_sets: bool = True
    target: str = ""
    replace: bool = True
    unassigned: bool = True
    property: str = ""
    terzaghi: bool = False
    names: ImportNames = field(default_factory=ImportNames)


@dataclass(frozen=True)
class ImportReport:
    """What an import gives: the ``joints`` after it (None when nothing would be imported, with the
    ``reason``), how many sets it made, how many orientations it brought and how many repeated ones it
    left out, and what OGR-CoreBlock 011 left out of the file: the ``skipped`` rows, the ``notices``
    (the line of each; in a results file, the place of the pole in its list, from 1)
    and the keys of what the file brings and is ``not_imported``."""

    joints: Joints | None
    families: int
    orientations: int
    repeated: int
    skipped: tuple = ()
    notices: tuple = ()
    not_imported: tuple = ()
    reason: Said | None = None

    def as_dict(self) -> dict:
        """JSON-able, for the API: the counts, the lines left out and the keys not imported."""

        return {"families": self.families, "orientations": self.orientations, "repeated": self.repeated,
                "skipped": [{"line": int(i.line), "text": i.text} for i in self.skipped],
                "notices": [{"line": int(i.line), "text": i.text} for i in self.notices],
                "not_imported": list(self.not_imported),
                "reason": self.reason.as_dict() if self.reason is not None else None}


def read_joint_file(path) -> "JointImport":  # noqa: F821  (ogr_coreblock.io, imported when used)
    """The joints of a file, by its content: a CSV table if its name ends in .csv, a project or a
    results file of the stereonet program otherwise (OGR-CoreBlock 011). A file that cannot be read raises
    :class:`ProjectError` with why."""

    from ogr_coreblock.io import JointImport, JointImportError

    path = Path(path)
    try:
        if path.suffix.lower() == ".csv":
            return JointImport.from_csv(path)
        return JointImport.from_file(path)
    except JointImportError as error:
        code = f"import.{error.reason}" if error.reason in _FILE_REASONS else "import.not_a_joint_file"
        if error.reason == "version_unknown" and not error.found:
            code = "import.version_missing"  # R02-18: a results file that does not say its version
        raise ProjectError(say(code, name=path.name, found=error.found or "")) from error
    except OSError as error:
        raise ProjectError(say("import.cannot_read", name=path.name, reason=error.strerror or str(error))) from error


def _groups(data, options: ImportOptions, ks: dict | None = None) \
        -> tuple[list[tuple[str, list[tuple[float, float]]]], Said | None]:
    """(name, planes) of each set the import makes; with ``keep_sets`` false, a single group whose name
    is not used. Or why there is nothing. With the mean planes, ``ks`` gets the Fisher K of each (spec 012, RF-20;
    OGR-CoreBlock 011, ``set_statistics``)."""

    names = options.names
    if options.planes == "means":
        if not data.sets:
            return [], say("import.no_sets")
        stats = data.set_statistics(weighted=options.terzaghi)
        groups = [(s.name or names.joint_set.format(n=s.id), [(float(stats.dip[i]), float(stats.dip_direction[i]))])
                  for i, s in enumerate(data.sets) if stats.valid[i]]
        if ks is not None:
            for i in range(len(data.sets)):
                k = float(stats.k[i])
                if stats.valid[i] and math.isfinite(k) and k > 0.0:
                    ks[(round(float(stats.dip[i]), 9), round(float(stats.dip_direction[i]) % 360.0, 9))] = k
    elif options.planes == "user":
        if not data.user_planes:
            return [], say("import.no_user_planes")
        groups = [(names.user_planes, [(float(p.dip), float(p.dip_direction)) for p in data.user_planes])]
    else:
        planes = list(zip((float(v) for v in data.dip), (float(v) for v in data.dip_direction)))
        if not options.keep_sets:
            return [("", planes)], None
        groups = []
        for s in data.sets:
            members = [planes[i] for i in range(len(planes)) if data.set_id[i] == s.id]
            if members:
                groups.append((s.name or names.joint_set.format(n=s.id), members))
        loose = [planes[i] for i in range(len(planes)) if data.set_id[i] == 0]
        if options.unassigned and loose:
            groups.append((names.unassigned, loose))
    if not options.keep_sets:
        groups = [("", [p for _, members in groups for p in members])]
    return groups, None


def _unique(planes, existing=()) -> tuple[list[tuple[float, float]], int]:
    """``planes`` without those already in ``existing`` or earlier in the list (to 1e-9°)."""

    seen = {(round(d, 9), round(a % 360.0, 9)) for d, a in existing}
    out = []
    for dip, direction in planes:
        key = (round(dip, 9), round(direction % 360.0, 9))
        if key not in seen:
            seen.add(key)
            out.append((dip, direction))
    return out, len(planes) - len(out)


def _free_name(name: str, taken: set[str]) -> str:
    if name not in taken:
        return name
    number = 2
    while f"{name} ({number})" in taken:
        number += 1
    return f"{name} ({number})"


def imported(joints: Joints, data, options: ImportOptions) -> ImportReport:
    """``joints`` with what ``data`` (a ``JointImport`` of OGR-CoreBlock 011) gives under ``options``."""

    left_out = dict(skipped=tuple(data.skipped), notices=tuple(data.notices), not_imported=tuple(data.not_imported))
    prop = options.property or joints.properties[0].key
    ks: dict = {}
    groups, reason = _groups(data, options, ks)

    def orientation(dip: float, direction: float) -> Orientation:
        # spec 012, RF-20: a mean plane brings its Fisher K
        return Orientation(dip, direction, prop, fisher=ks.get((round(dip, 9), round(direction % 360.0, 9))))

    fisher = {"statistics": FISHER, "fisher_option": FISHER_K} if ks else {}
    if reason is None and not groups:
        reason = say("import.nothing")
    if reason is not None:
        return ImportReport(None, 0, 0, 0, reason=reason, **left_out)

    families, made, brought, repeated = list(joints.families), 0, 0, 0
    if options.keep_sets:
        if options.replace:
            families = []
        for name, planes in groups:
            unique, dropped = _unique(planes)
            repeated += dropped
            taken = {f.name for f in families}
            families.append(Family(free_key("f", (f.key for f in families)), _free_name(name, taken),
                                   free_colour(f.colour for f in families), base_property=prop,
                                   orientations=tuple(orientation(d, a) for d, a in unique), **fisher))
            made += 1
            brought += len(unique)
    else:
        [(_, planes)] = groups
        index = next((i for i, f in enumerate(families) if f.key == options.target), None)
        if index is None:
            unique, repeated = _unique(planes)
            taken = {f.name for f in families}
            number = len(families) + 1
            while options.names.joint_set.format(n=number) in taken:
                number += 1
            families.append(Family(free_key("f", (f.key for f in families)), options.names.joint_set.format(n=number),
                                   free_colour(f.colour for f in families), base_property=prop,
                                   orientations=tuple(orientation(d, a) for d, a in unique), **fisher))
            made = 1
        else:
            target = families[index]
            existing = () if options.replace else [(o.dip, o.dip_direction) for o in target.orientations]
            unique, repeated = _unique(planes, existing)
            kept = () if options.replace else target.orientations
            families[index] = replace(target, orientations=kept + tuple(orientation(d, a) for d, a in unique),
                                      **(fisher if not kept else {}))
        brought = len(unique)
    if brought == 0:
        return ImportReport(None, 0, 0, repeated, reason=say("import.nothing"), **left_out)
    result = replace(joints, families=tuple(families))
    try:
        check_joints(result)
    except FieldError as error:
        return ImportReport(None, 0, 0, repeated, reason=error.said, **left_out)
    return ImportReport(result, made, brought, repeated, **left_out)
