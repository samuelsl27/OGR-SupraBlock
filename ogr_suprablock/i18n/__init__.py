# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The Spanish of OGR SupraBlock (spec 001, RF-3, RF-33; rule 2).

The key of every text is its English (``ogr_ui.i18n``: English is the reference). The dictionaries
are split by where the texts are used: the messages of the core (``es_messages``), the window
(``es_window``), the project and its settings (``es_project``) the slope (``es_slope``, spec 002) the joints (``es_joints``, spec 003), the wedge (``es_wedge``, spec 004), the planar failure
(``es_planar``, spec 005), the toppling (``es_toppling``, spec 006), the water (``es_water``, spec 007), the loads (``es_loads``, spec 008) the support (``es_support``, spec 009), the views (``es_views``, spec 010) and the sensitivity analysis
(``es_sensitivity``, spec 011), the probabilistic analysis (``es_probabilistic``, spec 012) and the persistence and
the bench design (``es_bench``, spec 013), the charts (``es_charts``, spec 014), the mode filter and the scaling
(``es_scale``, spec 015) and the project summary, the report and the 3D geometry (``es_report``, spec 016) and the batch calculation (``es_batch``, spec 017)
and the example models (``es_examples``, R02-22). :func:`install` gives them to
``ogr_ui.i18n`` at start; a key OGR-GUI already translates keeps OGR-GUI's translation (the list of
keys it would change must be empty: a test says so).
"""

from __future__ import annotations

from ogr_suprablock.i18n.es_batch import ES as _BATCH
from ogr_suprablock.i18n.es_bench import ES as _BENCH
from ogr_suprablock.i18n.es_charts import ES as _CHARTS
from ogr_suprablock.i18n.es_examples import ES as _EXAMPLES
from ogr_suprablock.i18n.es_joints import ES as _JOINTS
from ogr_suprablock.i18n.es_loads import ES as _LOADS
from ogr_suprablock.i18n.es_messages import ES as _MESSAGES
from ogr_suprablock.i18n.es_planar import ES as _PLANAR
from ogr_suprablock.i18n.es_probabilistic import ES as _PROBABILISTIC
from ogr_suprablock.i18n.es_report import ES as _REPORT
from ogr_suprablock.i18n.es_scale import ES as _SCALE
from ogr_suprablock.i18n.es_project import ES as _PROJECT
from ogr_suprablock.i18n.es_sensitivity import ES as _SENSITIVITY
from ogr_suprablock.i18n.es_slope import ES as _SLOPE
from ogr_suprablock.i18n.es_support import ES as _SUPPORT
from ogr_suprablock.i18n.es_toppling import ES as _TOPPLING
from ogr_suprablock.i18n.es_water import ES as _WATER
from ogr_suprablock.i18n.es_views import ES as _VIEWS
from ogr_suprablock.i18n.es_wedge import ES as _WEDGE
from ogr_suprablock.i18n.es_window import ES as _WINDOW


def spanish() -> dict[str, str]:
    """Every Spanish text of the program, by its English key."""

    return {**_MESSAGES, **_WINDOW, **_PROJECT, **_SLOPE, **_JOINTS, **_WEDGE, **_PLANAR, **_TOPPLING, **_WATER, **_LOADS,
            **_SUPPORT, **_VIEWS, **_SENSITIVITY, **_PROBABILISTIC, **_BENCH,
            **_CHARTS, **_SCALE, **_REPORT, **_BATCH, **_EXAMPLES}


def install() -> list[str]:
    """Register the Spanish with ``ogr_ui.i18n``; the keys of OGR-GUI it would change (none)."""

    from ogr_ui.i18n import add_translations, package_translations

    package = package_translations("es")
    changed = sorted(k for k, v in spanish().items() if k in package and package[k] != v)
    add_translations("es", {k: v for k, v in spanish().items() if k not in package})
    return changed
