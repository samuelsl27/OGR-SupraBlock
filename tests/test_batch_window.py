# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017 in the window, off screen: «File > Batch Compute…» (RF-12, RF-16, RF-17; decision 25), its grey and why,
the folder proposed, the run with its progress, the projects completed and the warnings, in English and Spanish."""

from __future__ import annotations

from pathlib import Path

from _batch import read_workbook, save
from _gui import answers, folder, program

from ogr_ui.i18n import set_language
from ogr_ui.testing import menus

from ogr_suprablock.core.project.model import default_project


def test_rf12_the_batch_is_in_the_file_menu_and_in_the_command_search():
    with program() as app:
        window = app.new_project()
        assert "Batch Compute…" in menus.menu_texts(window)
        action = window.actions_by_key["batch_compute"]
        assert action.isEnabled() and "without changing them" in action.statusTip()
        assert window.menus["file"] in [w for w in action.associatedObjects()]  # reachable from the File menu (B7)


def test_rf12_rf16_rf17_the_dialog_computes_the_queue_and_says_what_each_project_gave():
    with program() as app, folder() as where:
        window = app.new_project()
        good = save(default_project("metric_kpa"), where / "good.ogrsb")
        broken = where / "broken.ogrsb"
        broken.write_text("{", encoding="utf-8")
        window.do_batch_compute()
        dialog = window.batch_dialog
        assert dialog.isVisible() and not dialog.isModal()
        # B6: what is grey says why
        assert not dialog.compute_button.isEnabled() and "queue" in dialog.compute_button.toolTip()
        assert not dialog.remove_button.isEnabled() and not dialog.open_button.isEnabled()
        with answers(project_paths=lambda window, parent=None: [str(good), str(broken)]):
            dialog.add_files_button.click()
        assert dialog.paths() == [str(good), str(broken)]
        # decision 18: the folder proposed next to the first project, in view before computing
        assert Path(dialog.folder.text()) == where / "Batch Results"
        dialog.folder.setText("")
        assert not dialog.compute_button.isEnabled() and "folder" in dialog.compute_button.toolTip()
        dialog.folder.setText(str(where / "out"))
        assert [dialog.kind.itemData(i) for i in range(dialog.kind.count())] == ["xlsx", "csv"]
        result = dialog.compute()
        assert [p["state"] for p in result["projects"]] == ["computed", "not_opened"]
        completed = [dialog.completed.item(i).text() for i in range(dialog.completed.count())]
        assert completed[:2] == ["good: Computed", "broken: Not opened"] and completed[2].startswith("Summary: ")
        warnings = [dialog.warnings.item(i).text() for i in range(dialog.warnings.count())]
        assert any(w.startswith("broken: ") and "JSON" in w for w in warnings)
        assert dialog.open_button.isEnabled()
        assert list(read_workbook((where / "out" / "good results.xlsx").read_bytes())) == ["Wedge", "Planar",
                                                                                          "Toppling"]
        dialog.queue.item(1).setSelected(True)
        assert dialog.remove_button.isEnabled()
        dialog.remove_button.click()
        assert dialog.paths() == [str(good)]
        dialog.clear_button.click()
        assert dialog.paths() == [] and not dialog.compute_button.isEnabled()
        assert menus.silent_disabled(window, window.actions_by_key) == []


def test_decision26_the_dialog_writes_the_files_in_the_language_of_the_window():
    with program() as app, folder() as where:
        set_language("es")
        app.rebuild_windows()
        window = app.new_project()
        project = save(default_project("metric_kpa"), where / "talud.ogrsb")
        window.do_batch_compute()
        dialog = window.batch_dialog
        assert dialog.windowTitle() == "Cálculo por lotes" and dialog.compute_button.text() == "Calcular"
        dialog.add_folder(str(where))
        assert dialog.queue.item(0).text() == f"{where.name} (sus proyectos)"
        assert Path(dialog.folder.text()) == where / "Resultados del lote"
        dialog.kind.setCurrentIndex(1)
        result = dialog.compute()
        assert [p["state_text"] for p in result["projects"]] == ["Calculado"]
        assert (where / "Resultados del lote" / "talud resultados.csv").is_file()
        assert (where / "Resultados del lote" / "resumen del lote.csv").is_file()
        assert project.is_file()
