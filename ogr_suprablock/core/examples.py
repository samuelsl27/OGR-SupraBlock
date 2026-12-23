# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The example models installed with the program (R02-22): published cases, each in a project file of ``examples/``.

What a model is, how it was built, its published result, the program's and its source are written once, in the project
summary of its file (spec 016): :data:`EXAMPLES` only says which there are, in their order, and of which failure. The
files are in English; who opens one gives its texts in another language (:func:`translated`), as the names of a new
project are given.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path
from typing import Mapping

from ogr_suprablock.core.messages import ProjectError, say
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.model import Project
from ogr_suprablock.core.summary.model import Summary
from ogr_suprablock.core.summary.section import SUMMARY

FOLDER = Path(__file__).resolve().parent.parent / "examples"
SUFFIX = ".ogrsb"

#: the examples in the order of the menu: (key, the name of its file without the suffix; failure)
EXAMPLES: tuple[tuple[str, str], ...] = (
    ("planar_priest", "planar"),
    ("planar_kliche", "planar"),
    ("planar_hoek_probabilistic", "planar"),
    ("wedge_priest", "wedge"),
    ("wedge_dinar", "wedge"),
    ("toppling_goodman_bray", "toppling"),
    ("toppling_flexure", "toppling"),
)


@dataclass(frozen=True)
class Example:
    """An example and what its summary says; one whose file cannot be read has the name of the file as its title and
    no other text."""

    key: str
    failure: str
    title: str
    analysis: str = ""
    description: str = ""
    model: str = ""
    published: str = ""
    result: str = ""
    source: str = ""


def path_of(key: str) -> Path:
    """The file of an example; an error when there is none with that key."""

    keys = [k for k, _failure in EXAMPLES]
    if key not in keys:
        raise ProjectError(say("example.unknown", key=str(key), keys=", ".join(keys)))
    return FOLDER / f"{key}{SUFFIX}"


def load(key: str, unit_keys) -> Project:
    """The project of an example, of the format of its file or converted to the current one."""

    return fileformat.from_bytes(fileformat.read_file(path_of(key)), unit_keys).project


def _summary(key: str) -> Summary:
    """The project summary of an example alone. The whole project would bring what its distributions need (SciPy), some
    seconds when the program starts: the menu of the first window asks for every example."""

    try:
        return SUMMARY.read(json.loads(fileformat.read_file(path_of(key)))["model"]["summary"], "summary")
    except (ValueError, KeyError, TypeError) as error:
        raise ProjectError(say("file.not_project")) from error


@lru_cache(maxsize=1)
def examples() -> tuple[Example, ...]:
    """Every example with its texts, in English. Read once: the files of an installation do not change."""

    found = []
    for key, failure in EXAMPLES:
        try:
            summary = _summary(key)
        except ProjectError:  # opening it says why; the others are still there
            found.append(Example(key, failure, key + SUFFIX))
            continue
        found.append(Example(key, failure, summary.title, summary.analysis, *summary.comments))
    return tuple(found)


def texts(project: Project) -> tuple[str, ...]:
    """The texts of the project of an example: those of its summary and the names of its joint sets, joint properties
    and bolt properties."""

    summary, joints = project.section("summary"), project.section("joints")
    return (summary.title, summary.analysis, *summary.comments, *(f.name for f in joints.families),
            *(p.name for p in joints.properties), *(b.name for b in project.section("support").bolt_properties))


def translated(project: Project, words: Mapping[str, str]) -> Project:
    """The project with its :func:`texts` in another language, ``{English: text}``; one that is not there stays."""

    def say_it(text: str) -> str:
        return words.get(text, text)

    def named(items):
        return tuple(replace(item, name=say_it(item.name)) for item in items)

    summary, joints, support = (project.section(k) for k in ("summary", "joints", "support"))
    project = project.with_section("summary", replace(
        summary, title=say_it(summary.title), analysis=say_it(summary.analysis),
        comments=tuple(say_it(c) for c in summary.comments)))
    project = project.with_section("joints", replace(joints, families=named(joints.families),
                                                     properties=named(joints.properties)))
    return project.with_section("support", replace(support, bolt_properties=named(support.bolt_properties)))
