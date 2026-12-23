# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The warnings of a toppling result, each said once (review R01-36, RF-2).

The toppling writes its warnings once per joint (upslope toppling and point loads off the blocks, spec 008, RF-14 and
RF-17; the straight base of the block flexure toppling, spec 018, RF-5), and a probabilistic result has one row per
joint and sample: 10 000 samples gave 10 000 times the same warning. Here they are grouped by their code and by the
fields that do not belong to the joint; a group of one joint whose fields agree is said with its own message, any
other with the template of the group, which names its joints in runs («1–5, 8»). In a probabilistic result it says in
how many of the samples it was found.

The base of the flexure is perpendicular to its joint, so it changes with the joint and with the dip sampled: it is
left out of the group (:data:`VARYING`), or a probabilistic analysis would still give one warning per sample.
"""

from __future__ import annotations

from typing import Mapping, Sequence

from ogr_suprablock.core.messages import Said, in_samples, say

#: code → the template of a group of several joints
GROUPS: dict[str, str] = {
    "toppling.upslope": "toppling.upslope.joints",
    "loads.point_off_blocks": "loads.point_off_blocks.joints",
    "support.spot_bolt_off_blocks": "support.spot_bolt_off_blocks.joints",  # R02-01, RF-4
    "support.tension_only": "support.tension_only.joints",  # R02-15, RF-5
    "support.bolt_couple": "support.bolt_couple.joints",  # R02-16, RF-4
    "support.spot_bolt_short": "support.spot_bolt_short.joints",  # R02-16, RF-5
    "toppling.flexure_base": "toppling.flexure_base.joints",
}
#: code → the fields that change from joint to joint and from sample to sample, left out of the group
VARYING: dict[str, tuple[str, ...]] = {"toppling.flexure_base": ("base",)}
#: code → the template of one joint whose varying fields differ from sample to sample
VARIED: dict[str, str] = {"toppling.flexure_base": "toppling.flexure_base.samples"}


def joint_ranges(joints: Sequence[str]) -> str:
    """The numbers of ``joints`` in order, each once, consecutive ones as a run: «1–5, 8». What is not a whole number
    is kept as it is, after them; a run of two is written «1, 2»."""

    numbers, others = set(), []
    for joint in joints:
        text = str(joint)
        if text.isdigit():
            numbers.add(int(text))
        elif text not in others:
            others.append(text)
    runs, ordered = [], sorted(numbers)
    start = previous = None
    for number in ordered + [None]:
        if start is not None and (number is None or number != previous + 1):
            if previous - start >= 2:
                runs.append(f"{start}–{previous}")
            else:  # a run of one or two numbers is written as they are
                runs.extend(str(n) for n in range(start, previous + 1))
            start = None
        if number is not None and start is None:
            start = number
        previous = number
    return ", ".join(runs + sorted(others))


def toppling_warnings(data: Mapping | None) -> list[Said]:
    """The warnings of the toppling result ``data`` (deterministic or probabilistic), grouped, in the order they first
    come."""

    if not data:
        return []
    groups: dict[tuple, dict] = {}
    for row in data.get("orientations") or []:
        for warning in row.get("warnings") or []:
            code = warning["code"]
            fields = {k: str(v) for k, v in (warning.get("fields") or {}).items()}
            varying = VARYING.get(code, ())
            # a code without the template of a group keeps its joint in the key: said once per joint
            shared = code in GROUPS
            kept = tuple(sorted((k, v) for k, v in fields.items() if (k != "joint" or not shared) and k not in varying))
            group = groups.setdefault((code, kept), {"joints": [], "fields": [], "samples": set()})
            joint = fields.get("joint", str(row.get("joint", "")))
            if joint not in group["joints"]:
                group["joints"].append(joint)
            if fields not in group["fields"]:
                group["fields"].append(fields)
            if row.get("sample") is not None:
                group["samples"].add(row["sample"])
    total = (data.get("probabilistic") or {}).get("samples")
    out = []
    for (code, kept), group in groups.items():
        if len(group["fields"]) == 1:
            said = Said(code, dict(group["fields"][0]))
        elif len(group["joints"]) == 1 and code in VARIED:
            said = say(VARIED[code], joint=group["joints"][0], **dict(kept))
        elif code in GROUPS:
            said = say(GROUPS[code], joints=joint_ranges(group["joints"]), **dict(kept))
        else:
            said = Said(code, dict(group["fields"][0]))
        if group["samples"] and total:
            said = say(in_samples(total), message=said, count=len(group["samples"]), total=int(total))
        out.append(said)
    return out
