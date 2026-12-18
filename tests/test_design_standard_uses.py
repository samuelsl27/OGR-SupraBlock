# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-20, RF-2 and RF-3: the dialog of design standards says what each partial factor acts on in this program
(the text ``factor_uses`` of OGR-CoreBlock 016, RF-34 to RF-36), in English and Spanish, under the table and in the
tooltip of its row; the bolt editor too; and the shotcrete keeps its factor 1 with Eurocode 7, which says so.

What each factor acts on is read from the code that applies it (OGR-CoreBlock 009: ``design_joint``,
``design_weight``, ``design_load``, ``design_seismic``, ``design_water``, ``design_bolts``, ``design_shotcrete``)."""

from __future__ import annotations

from _gui import program
from ogr_coreblock.design import FACTORS, STANDARDS
from ogr_ui.i18n import set_language
from PySide6.QtTest import QTest

from ogr_suprablock.core.support.model import Shotcrete, Support

from test_support_forces import _wedges


def _page(app):
    from ogr_suprablock.gui.project_settings import DesignStandardPage

    window = app.new_project()
    window.do_project_settings()
    dialog = window.settings_dialog
    page = next(p for p in dialog.pages if isinstance(p, DesignStandardPage))
    return dialog, page


def test_every_factor_has_its_text_in_both_languages():
    """RF-2: the fifteen factors, each with a text of its own, translated; none left without one."""

    from ogr_suprablock.gui.factor_uses import FACTOR_USES

    assert set(FACTOR_USES) == {info.key for info in FACTORS}
    with program():
        try:
            english = {key: use() for key, use in FACTOR_USES.items()}
            set_language("es")
            spanish = {key: use() for key, use in FACTOR_USES.items()}
        finally:
            set_language("en")
    for key in FACTOR_USES:
        assert english[key] and spanish[key] and english[key] != spanish[key], key
    assert len(set(english.values())) == len(english)  # no two factors say the same


def test_the_chosen_factor_says_under_the_table_and_in_its_tooltip_what_it_acts_on():
    """RF-2: the line under the table gives the text of the row chosen, the tooltip of the row the same, and both
    follow the language."""

    from ogr_suprablock.gui.factor_uses import FACTOR_USES

    with program() as app:
        try:
            dialog, page = _page(app)
            dialog.show()
            dialog.tree.setCurrentItem(dialog.tree.topLevelItem(dialog.pages.index(page)))
            table = page.editor.factors
            assert table.use_note.isVisibleTo(dialog)
            for row, info in enumerate(FACTORS):
                table.setCurrentCell(row, 1)
                QTest.qWait(1)
                assert table.use_note.text() == FACTOR_USES[info.key](), info.key
                assert table.item(row, 1).toolTip() == FACTOR_USES[info.key](), info.key
            row = [info.key for info in FACTORS].index("shotcrete_shear_strength")
            table.setCurrentCell(row, 1)
            english = table.use_note.text()
            set_language("es")
            QTest.qWait(20)
            assert table.use_note.text() != english and "gunita" in table.use_note.text()
            dialog.reject()
        finally:
            set_language("en")


def test_the_bolt_editor_says_what_its_factors_act_on():
    """RF-2: the tab of partial factors of the bolt editor (the same table) gives the texts of the anchorage."""

    from ogr_suprablock.gui.factor_uses import FACTOR_USES
    from ogr_suprablock.gui.support_dialogs import BoltPropertiesPage

    anchorage = [info.key for info in FACTORS if info.group == "anchorage"]
    got = {"support": {"bolt_properties": []}, "users": {}}
    with program():
        page = BoltPropertiesPage(got, None)
        table = page.editor.factors
        assert table.rowCount() == len(anchorage) == 3
        for row, key in enumerate(anchorage):
            assert table.item(row, 1).toolTip() == FACTOR_USES[key](), key
        page.deleteLater()


def test_the_shotcrete_text_says_eurocode_7_leaves_it_at_1_and_the_toppling_does_not_take_it():
    """RF-3: in English and Spanish, the text of the shotcrete names Eurocode 7 and the toppling."""

    from ogr_suprablock.gui.factor_uses import FACTOR_USES

    use = FACTOR_USES["shotcrete_shear_strength"]
    with program():
        try:
            text = use()
            assert "Eurocode 7" in text and "toppling" in text and "1" in text
            set_language("es")
            text = use()
            assert "Eurocódigo 7" in text and "vuelco" in text and "1" in text
        finally:
            set_language("en")


def test_eurocode_7_does_not_reduce_the_shotcrete():
    """RF-3: with every Eurocode 7 standard the shotcrete factor is 1 (EN 1997-1 does not deal with shotcrete), so the
    force of the shotcrete on the wedge 3-4 of tutorial 1 is the same as without a standard, while a factor of 2
    halves it (rule 7: the factor is not idle)."""

    shot = Support(shotcrete=Shotcrete(True, 0.2))
    plain = _wedges(shot)[(3, 4)]["support"]["shotcrete"]["force"]
    for key in ("eurocode_7_da1_c1", "eurocode_7_da1_c2", "eurocode_7_da2", "eurocode_7_da3"):
        assert STANDARDS[key].factor("shotcrete_shear_strength") == 1.0, key
        assert _wedges(shot, standard=STANDARDS[key])[(3, 4)]["support"]["shotcrete"]["force"] == plain, key
    halved = STANDARDS["eurocode_7_da2"].derive("Halved", shotcrete_shear_strength=2.0)
    force = _wedges(shot, standard=halved)[(3, 4)]["support"]["shotcrete"]["force"]
    assert all(abs(2.0 * a - b) < 1e-9 for a, b in zip(force, plain))
