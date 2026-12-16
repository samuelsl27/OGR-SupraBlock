# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The data of the failure mode filter (spec 015, RF-1, RF-2; plan, «Dos secciones nuevas»; decision 5).

Whether the filter is applied and, for each failure mode of a wedge or a planar block, whether it is admitted (all of
them by default): sliding on joints 1 and 2, on joint 1 only, on joint 2 only, on the basal joint only, on joint 1 and
the basal joint, on joint 2 and the basal joint (the six of the file of the program of reference); infinitely stable
blocks, blocks that slide upslope and blocks that lose contact with the joints (fall or lift off every face). The
toppling has no filter (decision 4).

**The minimum size** (review R01-12, RF-1 to RF-3): a minimum volume (m³) and a minimum weight (kN), each ticked or not
with its value, independent of «applied»: the wedges and planar blocks smaller than one ticked are left out of the
results and count as valid blocks that do not fail. None by default; the values not ticked change nothing.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

#: the options, in the order of the dialog (the first that excludes a block is the one said: decision 5)
JOINT_OPTIONS = ("both", "joint_1", "joint_2", "basal", "joint_1_basal", "joint_2_basal")
BLOCK_OPTIONS = ("stable", "upslope", "lose_contact")
OPTIONS = JOINT_OPTIONS + BLOCK_OPTIONS
#: the options that act only with the wedge shape «basal joint» (RF-1)
BASAL_OPTIONS = ("basal", "joint_1_basal", "joint_2_basal")
#: the mode of each option, as the table and the status bar say what a block is excluded for (keys of ``tr()``)
OPTION_NAMES = {"both": "Sliding on joints 1 and 2", "joint_1": "Sliding on joint 1 only",
                "joint_2": "Sliding on joint 2 only", "basal": "Sliding on the basal joint only",
                "joint_1_basal": "Sliding on joint 1 and the basal joint",
                "joint_2_basal": "Sliding on joint 2 and the basal joint", "stable": "Infinitely stable",
                "upslope": "Sliding upslope", "lose_contact": "Losing contact with the joints"}


#: the measures of the minimum size, in the order of the dialog (internal units: m³, kN)
SIZE_MEASURES = ("volume", "weight")
#: why a block is left out for its size (the ``excluded_by`` of its row; review R01-12)
SIZE = "minimum_size"
#: the reason of each block left out, as the table says it (keys of ``tr()``): the options and the size
EXCLUDED_NAMES = {**OPTION_NAMES, SIZE: "Smaller than the minimum size"}


@dataclass(frozen=True)
class SizeLimit:
    """A minimum of the size: ``active`` (ticked) and its ``value`` (internal unit, > 0)."""

    active: bool = False
    value: float = 1.0


@dataclass(frozen=True)
class MinimumSize:
    """The minimum volume (m³) and weight (kN) of a block (review R01-12): none ticked by default."""

    volume: SizeLimit = SizeLimit(False, 0.1)
    weight: SizeLimit = SizeLimit(False, 1.0)

    def of(self, measure: str) -> SizeLimit:
        return getattr(self, measure)

    def active(self) -> dict[str, float]:
        """The minimums ticked, measure → value (empty: no minimum)."""

        return {m: float(self.of(m).value) for m in SIZE_MEASURES if self.of(m).active}


@dataclass(frozen=True)
class ModeFilter:
    """The ``mode_filter`` section: ``applied`` and one flag per option of :data:`OPTIONS` (True: admitted)."""

    applied: bool = False
    both: bool = True
    joint_1: bool = True
    joint_2: bool = True
    basal: bool = True
    joint_1_basal: bool = True
    joint_2_basal: bool = True
    stable: bool = True
    upslope: bool = True
    lose_contact: bool = True
    #: the minimum size (review R01-12): it acts whether the filter is applied or not
    minimum: MinimumSize = MinimumSize()

    def admits(self, option: str) -> bool:
        return bool(getattr(self, option))

    def as_dict(self) -> dict:
        return asdict(self)


def excludes(found: ModeFilter | None) -> tuple[str, ...]:
    """The options the filter excludes, in their order: none when it is not applied (RF-2)."""

    if found is None or not found.applied:
        return ()
    return tuple(option for option in OPTIONS if not found.admits(option))


def effective(found: ModeFilter | None) -> bool:
    """Whether the filter changes a result: applied with some option cleared («Casos límite»: applied with every box
    ticked changes nothing and is not said)."""

    return bool(excludes(found))
