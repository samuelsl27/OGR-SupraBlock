# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-22: the example models installed with the program, against the result each source published (rule 1)."""

from __future__ import annotations

import tempfile
from contextlib import contextmanager
from pathlib import Path

from _gui import answers, program

from ogr_ui.i18n import set_language
from ogr_suprablock.api import units
from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core import examples
from ogr_suprablock.core.messages import ProjectError

#: the published factor of safety of each deterministic example and the tolerance of the figures it was given with
PUBLISHED = {
    "planar_priest": (1.049, 0.0005),  # Priest (1993)
    "planar_kliche": (1.5, 0.005),  # Kliche (1999): the bolt that gives 1.5, to the whole ton
    "wedge_priest": (1.5, 0.05),  # Priest (1993): «about 1.5»
    "wedge_dinar": (0.99, 0.005),  # Kumsar, Aydan and Ulusay (2000)
    "toppling_goodman_bray": (1.00, 0.005),  # Goodman and Bray (1976), example 1
    "toppling_flexure": (2.0, 0.05),  # by finite elements
}


def _computed(key: str) -> tuple[Workspace, str, str]:
    workspace = Workspace(auto_compute=False)
    opened = call(workspace, "example_open", key=key, compute=True)
    failure = dict(examples.EXAMPLES)[key]
    assert [a for a, on in opened["analyses"].items() if on] == [failure]
    assert opened["results"][failure]["state"] == "current"
    return workspace, opened["project_id"], failure


def test_rf7_every_deterministic_example_gives_its_published_result():
    for key, (published, tolerance) in PUBLISHED.items():
        workspace, pid, failure = _computed(key)
        table = call(workspace, "results_table", project_id=pid, analysis=failure)
        assert table["total"] == 1, key
        assert abs(table["min_fs"] - published) <= tolerance, (key, table["min_fs"])


def test_rf7_the_probabilistic_example_gives_the_statistics_of_hoek():
    """Hoek (2007), chapter 8: mean 1.34, standard deviation 0.23, probability of failure 6.4 % with 5000 samples of a
    Latin Hypercube. Two samplings of 5000 differ in the probability by its sampling error, √(p(1−p)/n) = 0.35 % for a
    simple sampling: two and a half of them; the mean and the deviation, a hundredth."""

    from ogr_suprablock.core.probabilistic import pool

    try:
        workspace, pid, failure = _computed("planar_hoek_probabilistic")
        found = call(workspace, "probabilistic_summary", project_id=pid)["summaries"][failure]
    finally:
        pool.shutdown()
    assert found["samples"] == 5000 and found["method"] == "latin_hypercube"
    assert abs(found["mean"] - 1.34) <= 0.01, found["mean"]
    assert abs(found["std"] - 0.23) <= 0.01, found["std"]
    assert abs(found["probability_of_failure"] - 0.064) <= 0.009, found


def test_rf2_what_the_summary_says_the_program_gives_is_what_it_gives():
    """The figures written in the files, read back from their text."""

    import re

    for e in examples.examples():
        if e.key == "planar_hoek_probabilistic":
            continue  # its statistics, above
        said = re.search(r"FS = ([\d.]+\d)", e.result).group(1)
        workspace, pid, failure = _computed(e.key)
        got = call(workspace, "results_table", project_id=pid, analysis=failure)["min_fs"]
        assert f"{got:.{len(said.split('.')[1])}f}" == said, (e.key, got, said)


def test_rf2_the_results_without_the_bolt_and_without_the_earthquake():
    """The second figure of two of the examples: 2.02 without the earthquake is published too."""

    workspace, pid, _ = _computed("planar_kliche")
    call(workspace, "spot_bolts_set", project_id=pid, bolts=[], compute=True)
    assert round(call(workspace, "results_table", project_id=pid, analysis="planar")["min_fs"], 3) == 1.222
    workspace, pid, _ = _computed("wedge_dinar")
    call(workspace, "seismic_load_set", project_id=pid, coefficient=0.0, compute=True)
    assert abs(call(workspace, "results_table", project_id=pid, analysis="wedge")["min_fs"] - 2.02) <= 0.005


def test_rf6_rf7_the_files_installed_are_those_of_the_list_and_the_package_takes_them():
    import tomllib

    keys = {key for key, _failure in examples.EXAMPLES}
    assert {p.stem for p in examples.FOLDER.iterdir()} == keys and len(keys) == 7
    root = Path(__file__).resolve().parent.parent
    patterns = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["setuptools"][
        "package-data"]["ogr_suprablock"]
    packaged = {p for pattern in patterns for p in (root / "ogr_suprablock").glob(pattern)}
    assert set(examples.FOLDER.iterdir()) <= packaged


def test_rf2_rf5_the_list_says_what_each_one_is():
    listed = call(Workspace(), "example_list")["examples"]
    assert [e["key"] for e in listed] == [key for key, _failure in examples.EXAMPLES]
    for e in listed:
        assert all(e.values()), e
        assert e["published"].startswith("Published result: ") and e["source"].startswith("Source: "), e
        assert not set(e["title"]) & set('<>:"/\\|?*.'), e["title"]  # it is the name a save proposes
    assert len({e["title"] for e in listed}) == len(listed)


def test_the_list_brings_no_scipy_which_would_slow_the_start():
    """The menu of the first window asks for the list: the probabilistic example, read whole, imported SciPy."""

    import subprocess
    import sys

    code = ("import sys\nfrom ogr_suprablock.core import examples\nassert len(examples.examples()) == 7\n"
            "assert 'scipy' not in sys.modules")
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120,
                          cwd=Path(__file__).resolve().parent.parent)
    assert done.returncode == 0, done.stderr


def test_rf3_rf5_the_api_opens_it_as_a_new_project_and_twice_are_two():
    workspace = Workspace(auto_compute=False)
    first = call(workspace, "example_open", key="wedge_priest")
    second = call(workspace, "example_open", key="wedge_priest")
    assert first["project_id"] != second["project_id"]
    assert first["path"] is None and not first["modified"] and first["undo"] is None
    assert first["results"]["wedge"]["state"] == "missing"  # the files carry no results
    try:
        call(workspace, "example_open", key="nothing")
    except ProjectError as error:
        assert error.said.code == "example.unknown" and "wedge_priest" in error.said.english
    else:
        raise AssertionError("no error")
    try:  # a save without a path never goes to the file installed
        call(workspace, "project_save", project_id=first["project_id"])
    except ApiError as error:
        assert error.said.code == "api.no_path"
    else:
        raise AssertionError("no error")


@contextmanager
def _folder_without(key: str):
    """The examples from a copy of their folder without one of them."""

    import shutil

    keep = examples.FOLDER
    with tempfile.TemporaryDirectory() as folder:
        for path in keep.iterdir():
            if path.stem != key:
                shutil.copy(path, folder)
        examples.FOLDER = Path(folder)
        examples.examples.cache_clear()
        try:
            yield
        finally:
            examples.FOLDER = keep
            examples.examples.cache_clear()


def test_a_missing_file_leaves_the_others_and_says_why_when_it_is_opened():
    with _folder_without("planar_priest"):
        listed = call(Workspace(), "example_list")["examples"]
        assert len(listed) == 7 and listed[0]["title"] == "planar_priest.ogrsb" and listed[1]["source"]
        with program() as app:
            window, told = app.new_project(), []
            with answers(tell_error=lambda _parent, title, text: told.append((title, text))):
                assert app.open_example("planar_priest", window) is None
            assert len(told) == 1 and "planar_priest.ogrsb" in told[0][1], told
            assert app.windows() == [window]
            assert app.open_example("wedge_priest", window) is not None


def _items(window):
    return [a for a in window.examples_menu.actions() if not a.isSeparator()]


def test_rf1_rf3_the_menu_opens_it_in_its_window_without_file_nor_changes_nor_recents():
    before = {p.name: p.read_bytes() for p in examples.FOLDER.iterdir()}
    with program() as app, tempfile.TemporaryDirectory() as folder:
        window = app.new_project()
        titles = [a.menu() for a in window.menus["file"].actions() if a.menu() is not None]
        assert titles.index(window.examples_menu) == titles.index(window.recent_menu) + 1
        actions = _items(window)
        assert [a.data() for a in actions] == [key for key, _failure in examples.EXAMPLES]
        assert sum(a.isSeparator() for a in window.examples_menu.actions()) == 2  # three failures
        action = next(a for a in actions if a.data() == "wedge_dinar")
        assert "FS = 0.99" in action.statusTip() and "Kumsar" in action.statusTip()
        action.trigger()
        [_, new] = app.windows()
        assert new.project_name() == "Wedge - the earthquake of Dinar (Kumsar, Aydan and Ulusay)"
        assert new.windowTitle().startswith(new.project_name()) and not new.isWindowModified()
        assert new.document.path is None and app.recent_files() == []
        assert new.document.results["wedge"].is_current(new.document.project)  # computed on opening
        assert "Project Summary" in new.statusBar().currentMessage()
        # saving it asks where, with its name; then it is a project as any other
        asked, target = [], Path(folder) / "mine.ogrsb"
        with answers(save_path=lambda _window, name: asked.append(name) or str(target)):
            assert new.save(as_new=False)
        assert asked == ["Wedge - the earthquake of Dinar (Kumsar, Aydan and Ulusay)"]
        assert new.project_name() == "mine.ogrsb" and target.is_file()
    assert {p.name: p.read_bytes() for p in examples.FOLDER.iterdir()} == before


def test_without_automatic_computation_it_opens_uncomputed():
    with program() as app:
        app.set_auto_compute(False)
        assert app.open_example("wedge_priest").document.results == {}


def test_rf4_in_spanish_its_texts_are_spanish_and_a_new_language_keeps_them():
    with program() as app:
        set_language("es")
        window = app.new_project()
        assert window.examples_menu.title() == "Abrir ejemplo"
        action = next(a for a in _items(window) if a.data() == "planar_kliche")
        assert action.text() == "Plana - talud con bulones y sismo (Kliche)" and "Fuente: " in action.statusTip()
        action.trigger()
        new = app.windows()[-1]
        project = new.document.project
        assert new.project_name() == action.text() and not new.document.modified
        assert project.section("summary").comments[2].startswith("Resultado publicado: ")
        assert [f.name for f in project.section("joints").families] == ["Familia 1"]
        assert [p.name for p in project.section("joints").properties] == ["Propiedad de junta 1"]
        assert [b.name for b in project.section("support").bolt_properties] == ["Propiedad de bulón 1"]
        english = examples.load("planar_kliche", units.UNIT_KEYS)
        assert not set(examples.texts(project)) & {t for t in examples.texts(english) if t}
        app.change_language("en")
        assert app.windows()[-1].project_name() == "Plana - talud con bulones y sismo (Kliche)"
        assert app.windows()[-1].examples_menu.title() == "Open Example"
