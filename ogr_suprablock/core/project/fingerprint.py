# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The two fingerprints of a project (spec 001, RF-12, RF-15, RF-19; plan, «Dos huellas»).

- **Of the model**: what a result depends on. Without the unit system, names, colours or display
  (each section leaves out its own). A result whose fingerprint differs is out of date.
- **Of the document**: everything that is saved but the results. «Modified» is this one differing
  from the one saved, so undoing back to the saved state leaves the project unmodified (as OGR FEM2D
  and OGR Data; decision 29).

SHA-256 of the canonical JSON: keys sorted, no spaces, no NaN.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from ogr_suprablock.core.project.sections import SECTIONS


def _digest(value: Any) -> str:
    text = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def model_fingerprint(project) -> str:
    """Of the model; in a probabilistic analysis also of its statistics and distributions (spec 012), which a
    deterministic one leaves out, so that its fingerprint is the one of format 11; with the block flexure toppling also
    of the model and of the data only it uses (spec 018), which the block toppling leaves out, so that its fingerprint
    is the one of format 15; with a joint property of Barton-Bandis also of the limit of its angle (R01-04), which
    moves nothing without one, so that its fingerprint is the one of format 16; with
    the bolts of the toppling at their tensile capacity alone, also of that, when there is a bolt it moves (R02-15)."""

    data = {key: SECTIONS[key].fingerprint_data(value) for key, value in project.sections.items()
            if not getattr(SECTIONS[key], "results_independent", False)}  # spec 016, decision 5
    if "settings" in project.sections and getattr(project.section("settings"), "probabilistic", False):
        from ogr_suprablock.core.probabilistic.variables import fingerprint_data

        data["probabilistic"] = fingerprint_data(project)
    if "settings" in project.sections and getattr(project.section("settings"), "toppling_model", None) == "block_flexure":
        from ogr_suprablock.core.toppling.analysis import flexure_fingerprint_data

        data["flexure"] = flexure_fingerprint_data(project)  # spec 018: only with the block flexure
    if "settings" in project.sections and "joints" in project.sections and \
            any(p.model == "barton_bandis" for p in project.section("joints").properties):
        data["barton_bandis"] = {"limit": bool(project.section("settings").barton_bandis_limit)}  # R01-04
    if "settings" in project.sections and getattr(project.section("settings"), "bolt_tension_only", False) and \
            "support" in project.sections and project.section("support").has_strength_bolts():
        data["bolt_tension_only"] = True  # R02-15: only when it moves something
    return _digest(data)


def document_fingerprint(project) -> str:
    return _digest({"units": project.units,
                    "model": {key: SECTIONS[key].write(value) for key, value in project.sections.items()}})
