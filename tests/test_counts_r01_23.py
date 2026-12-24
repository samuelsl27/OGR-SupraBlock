# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-23, RF-3: a count that can be one is written in the singular when it is one, in both languages.

The review saw «1 familias nuevas» (mended by R01-19); the same was left in «1 values take the cap», «Wedge: 1 pairs»,
«1 rows exported», «1 pages», «1 poles, 1 joint sets, 1 user planes», the notes of the report and the samples. The
census of the catalogue keeps a new one from going out in the plural: every text with a count before a plural noun has
its text in the singular, or the reason it is never one.
"""

from __future__ import annotations

import re

from _gui import qapp

from ogr_ui.i18n import current_language, set_language
from ogr_suprablock.core.messages import MESSAGES, in_samples
from ogr_suprablock.i18n import install, spanish

#: the nouns counted in the texts of the program, in the plural
NOUNS = ("values|blocks|pairs|orientations|poles|sets|planes|rows|pages|samples|minutes|points|warnings|numbers|"
         "joints|bolts|data|cells|families|loads|variables|seconds|files|projects|steps|lines|columns")
COUNTED = re.compile(r"\{\w+\} (?:[a-z]+ ){0,2}(?:%s)\b" % NOUNS)

#: each text with a count and its text for a count of one
SINGULAR = {
    "Factor of safety capped at {cap}: {count} values take the cap":
        "Factor of safety capped at {cap}: 1 value takes the cap",
    "Filter «{name}» applied: {shown} of {total} blocks": "Filter «{name}» applied: {shown} of 1 block",
    "Minimum size: {count} blocks left out": "Minimum size: 1 block left out",
    "Planar: {tried} of {count} orientations": "Planar: {tried} of 1 orientation",
    "Toppling: {tried} of {count} orientations": "Toppling: {tried} of 1 orientation",
    "Wedge: {pairs} pairs": "Wedge: 1 pair",
    "Sampling: {method}, {samples} samples, seed {seed}": "Sampling: {method}, 1 sample, seed {seed}",
    "The {shown} blocks of least factor of safety of {total}; the whole table is exported to CSV or Excel":
        "The block of least factor of safety of {total}; the whole table is exported to CSV or Excel",
    "{count} blocks are stable whatever the forces (FS ∞): they are counted as stable and kept out of the statistics "
    "of the factor of safety": "1 block is stable whatever the forces (FS ∞): it is counted as stable and kept out of "
                               "the statistics of the factor of safety",
    # R02-09
    "{count} blocks are stable whatever the forces (FS ∞): they are counted as stable and take the cap in the statistics "
    "of the factor of safety": "1 block is stable whatever the forces (FS ∞): it is counted as stable and takes the cap "
                               "in the statistics of the factor of safety",
    "{count} blocks smaller than the minimum size are left out of these results: they count as valid blocks that do "
    "not fail": "1 block smaller than the minimum size is left out of these results: it counts as a valid block that "
                "does not fail",
    "{count} orientations already in their set are left out.": "1 orientation already in its set is left out.",
    "{message} (in {count} of {total} samples)": "{message} (in {count} of 1 sample)",
    "{orientations} orientations will come in {families} new joint sets.":
        "{orientations} orientations will come in 1 new joint set.",
    "{orientations} orientations will come in 1 new joint set.": "1 orientation will come in 1 new joint set.",
    "{orientations} orientations will come into «{name}».": "1 orientation will come into «{name}».",
    "{pages} pages": "1 page",
    "{poles} poles": "1 pole",
    "{rows} rows exported to {name}": "1 row exported to {name}",
    "{samples} samples may take about {minutes} minutes for each failure. Compute them?":
        "{samples} samples may take about 1 minute for each failure. Compute them?",
    "{sets} joint sets": "1 joint set",
    "{user} user planes": "1 user plane",
    # R02-12: the bolts of a block
    "{count} bolts: active {active}, passive {passive}; against the sliding {against}":
        "1 bolt: active {active}, passive {passive}; against the sliding {against}",
    "This block has {count} bolts: their list is kept only for the critical block when the blocks of the failure carry "
    "more than {most}; active {active}, passive {passive}":
        "This block has 1 bolt: its list is kept only for the critical block when the blocks of the failure carry more "
        "than {most}; active {active}, passive {passive}",
}
#: the texts with a count that is never one, each with its reason
NEVER_ONE = {
    "Hollow marker: fewer than {count} valid blocks in the cell": "a threshold of the chart, a constant above one",
    "unreliable: fewer than {count} valid blocks": "the same threshold, in the bench design",
    "Not with more than {count} data: they could not be read": "a limit of the chart, a constant (200)",
    "Not with more than {count} values: they would hide the curve": "a limit of the chart, a constant",
    "Phreatic surface of {count} points: edit it with «Slope > Edit Phreatic Surface…»":
        "a phreatic surface has two points at least",
    "Phreatic surface of {count} points: only the method «Water surface» uses it":
        "a phreatic surface has two points at least",
    "Stable blocks (FS ∞) not drawn: {count} ({fraction} of the blocks)": "the count is a number after a colon; "
                                                                          "«the blocks» is the whole",
    "{count} warnings": "said only when two warnings or more do not fit (R01-36)",
    "{path}: expected {count} numbers, found {found}": "a point (3), the factors (15) or the parameters of a "
                                                       "strength model (3 or 4)",
    "{samples} samples may take about 1 minute for each failure. Compute them?": "asked above 100 000 samples",
}


def test_every_count_that_can_be_one_has_its_singular_or_the_reason_it_is_never_one():
    catalogue = spanish()
    counted = {key for key in catalogue if COUNTED.search(key)}
    unknown = sorted(counted - set(SINGULAR) - set(NEVER_ONE))
    assert unknown == [], f"a count without its singular: {unknown}"
    assert sorted((set(SINGULAR) | set(NEVER_ONE)) - counted) == []  # nothing listed that is not there any more
    for plural, singular in SINGULAR.items():
        assert singular in catalogue, singular  # and it has its Spanish (the census of test_i18n checks its use)


def test_the_counts_of_one_in_the_window_and_the_report():
    qapp()
    install()
    from types import SimpleNamespace

    from ogr_suprablock.api.report.results import _counted
    from ogr_suprablock.gui.joint_dialogs import combinations_text
    from ogr_suprablock.gui.main_window import rows_exported
    from ogr_suprablock.gui.questions import many_samples_text

    before = current_language()
    try:
        set_language("es")
        assert rows_exported(1).format(name="a.csv") == "1 fila exportada a a.csv"
        assert rows_exported(3).format(rows=3, name="a.csv") == "3 filas exportadas a a.csv"
        assert many_samples_text(200_000, 0.4) == "200000 muestras pueden tardar alrededor de 1 minuto por rotura. " \
                                                  "¿Calcularlas?"
        assert "unos 3 minutos" in many_samples_text(200_000, 3.2)
        joints = SimpleNamespace(families=[SimpleNamespace(included=True, orientations=[object()])])
        one = SimpleNamespace(wedge=[object()], planar=[object()], toppling=[], reference=object())
        assert combinations_text(one, joints) == "Cuña: 1 par · Plana: 1 de 1 orientación · Vuelco: 0 de 1 orientación"
    finally:
        set_language(before)
    assert _counted("infinite", 1) == "infinite_one" and _counted("infinite", 2) == "infinite"
    assert in_samples(1) == "toppling.in_samples_one" and in_samples(30) == "toppling.in_samples"
    assert MESSAGES["toppling.in_samples_one"] == "{message} (in {count} of 1 sample)"
