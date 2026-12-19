# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the dialogs say of the data that only the analyses turned off use (review R01-40, RF-1).

The window passes each dialog the analyses on (the keys ``settings.active()`` gives); a datum that only analyses off
use is grey and says which one uses it and where it is turned on, as the intact rock says the block flexure toppling
(spec 018, RF-3). Each reason is a whole text of ``tr()``, not one made of the names of the analyses: Spanish changes
the gender and the number around them. Without the analyses on (``None``) every analysis is taken as on, as before.
"""

from __future__ import annotations

from collections.abc import Iterable

from ogr_ui.i18n import tr

#: every analysis of the specs, for a dialog built without the analyses on
ALL = frozenset(("wedge", "planar", "toppling"))


def on(analyses: Iterable[str] | None) -> frozenset[str]:
    """The analyses on: ``analyses``, or all of them when it is None."""

    return ALL if analyses is None else frozenset(analyses)


def used(analyses: Iterable[str] | None, *keys: str) -> bool:
    """Whether any analysis of ``keys`` is on: a datum those analyses use counts."""

    return bool(on(analyses) & set(keys))


def reason(*keys: str) -> str:
    """Why a datum that only the analyses ``keys`` use is grey, and where they are turned on."""

    users = frozenset(keys)
    if users == {"toppling"}:
        return tr("Only the toppling analysis uses it: tick «Toppling» in «Project Settings > Analysis»")
    if users == {"planar"}:
        return tr("Only the planar analysis uses it: tick «Planar» in «Project Settings > Analysis»")
    if users == {"wedge"}:
        return tr("Only the wedge analysis uses it: tick «Wedge» in «Project Settings > Analysis»")
    if users == {"wedge", "planar"}:
        return tr("Only the wedge and planar analyses use it: tick «Wedge» or «Planar» in «Project Settings > "
                  "Analysis»")
    raise ValueError(f"no reason for the analyses {sorted(users)}")
