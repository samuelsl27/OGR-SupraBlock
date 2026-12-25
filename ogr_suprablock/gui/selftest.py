# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Self-test of an installed or frozen OGR SupraBlock (spec 021, RF-5 and RF-6).

    OGR SupraBlock.exe --self-test REPORT.json        (or: python -m ogr_suprablock --self-test ...)

Without a screen, it checks what a frozen executable can lose on the way:

* ``wedge``: the classic wedge of Hoek and Bray (1981), the case and the tolerances of
  ``tests/test_wedge_validation.py`` (spec 004): V = 8262.8 m³ (±0.05) sliding on both joints with FS 1.751
  (±0.0005), in tonnes (rule 1: a published case, not what the program prints today);
* ``processes``: a probabilistic analysis in two processes gives, bit for bit, what it gives in this one, and says
  nothing of processes that did not start (spec 012; a frozen program has to start its processes itself);
* ``project``: a project saved in a folder with spaces and an accent opens again with the same model (spec 001);
* ``icons``: the icon set of spec 020;
* ``window``: Qt's Spanish catalogue loads, and a project window opens with its views (the 3D view is VTK's), draws
  the 3D view and closes; on a computer without OpenGL 3.2, the view loads and says it cannot draw (RF-20);
* ``examples``: every example model of R02-22 opens, and the wedge of Priest (1993) gives its published factor of
  safety, about 1.5;
* ``report``: the report of the default project is written as a PDF (spec 016).

It writes a JSON report and returns 0 when every check passes, 1 when one fails. The settings go to a temporary
folder (``OGR_SETTINGS_DIR``), so the user's are not touched.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import sys
import tempfile
import traceback
from dataclasses import replace
from pathlib import Path
from typing import Callable

#: Hoek and Bray (1981), as tests/test_wedge_validation.py takes it: (value, absolute tolerance)
HOEK_BRAY = {"volume": (8262.8, 0.05), "fs": (1.751, 0.0005)}
#: samples of the probabilistic check: at least the pool's threshold, so the processes are used
SAMPLES = 200


def _check_wedge() -> str:
    from ogr_suprablock.core.joints.model import Family, JointProperty, Joints, Orientation, default_parameters
    from ogr_suprablock.core.slope.model import Material, Slope, SlopeFace, UpperFace
    from ogr_suprablock.core.wedge.analysis import wedge_results

    # J1 45/105 (c = 2 t/m², φ = 20°), J2 70/235 (c = 5 t/m², φ = 30°), upper face 12/195, slope face 65/185,
    # H = 33 m, γ = 2.6 t/m³
    slope = Slope(face=SlopeFace(65.0, 185.0, 33.0, False, True, 25.0), upper_face=UpperFace(12.0, 195.0, True, 7.5),
                  material=Material(2.6))
    properties = tuple(
        JointProperty(f"p{i}", f"P{i}", "#e69f00", parameters={**default_parameters(), "mohr_coulomb": (c, phi, 0.0)})
        for i, (c, phi) in enumerate(((2.0, 20.0), (5.0, 30.0)), start=1))
    family = Family("f1", "Set", "#e69f00", base_property="p1",
                    orientations=(Orientation(45.0, 105.0, "p1"), Orientation(70.0, 235.0, "p2")))
    data = wedge_results(slope, Joints(properties, (family,)))
    if len(data["wedges"]) != 1:
        raise AssertionError(f"{len(data['wedges'])} wedges, not 1: {data['skipped']}")
    wedge = data["wedges"][0]
    wrong = [f"{key} = {wedge[key]:.4f} (Hoek and Bray {want} ± {tol})" for key, (want, tol) in HOEK_BRAY.items()
             if not abs(wedge[key] - want) <= tol]
    if wedge["mode"] != "sliding_two":
        wrong.append(f"mode {wedge['mode']} (sliding on both joints)")
    if wrong:
        raise AssertionError("; ".join(wrong))
    return f"V = {wedge['volume']:.1f} m³, FS = {wedge['fs']:.4f}, {wedge['mode']}"


def _check_processes() -> str:
    from ogr_suprablock.core.probabilistic import pool
    from ogr_suprablock.core.probabilistic.distribution import Distribution
    from ogr_suprablock.core.probabilistic.run import run
    from ogr_suprablock.core.project.model import default_project

    project = default_project("metric_kpa")
    slope = replace(project.section("slope"), distributions={"face.dip": Distribution("normal", 3.0, 9.0, 9.0)})
    project = project.with_section("slope", slope)
    project = project.with_section("settings", replace(project.section("settings"), probabilistic=True,
                                                       samples=SAMPLES))
    try:
        parallel = run(project, "wedge", count=2)
        executor = pool._EXECUTOR
        started = len(getattr(executor, "_processes", None) or {})
        series = run(project, "wedge", count=1)
    finally:
        pool.shutdown()
    notes = (parallel.get("probabilistic") or {}).get("notes")
    if notes:
        raise AssertionError(f"the processes said: {notes}")
    if not started:
        raise AssertionError("no process was started")
    if parallel != series:
        raise AssertionError("the samples in two processes differ from those in this one")
    return f"{SAMPLES} samples in {started} processes, the same as in one"


def save_project(path: Path) -> Path:
    """The default project, computed and saved at ``path``: also what ``packaging/check_installers.py`` opens."""

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace

    workspace = Workspace(auto_compute=False)
    pid = call(workspace, "project_new", compute=True)["project_id"]
    call(workspace, "project_save", project_id=pid, path=str(path))
    return path


def _check_project() -> str:
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace

    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-self-test-"))
    try:
        path = save_project(folder / "Talud de prueba ñ.ogrsb")
        opened = call(Workspace(auto_compute=False), "project_open", path=str(path))
        if opened["results"]["wedge"]["state"] != "current":
            raise AssertionError(f"the saved wedge result opens {opened['results']['wedge']['state']}")
        if not call(Workspace(), "project_validate", path=str(path))["valid"]:
            raise AssertionError(f"{path.name} is not valid")
        return f"{path.name}, {path.stat().st_size} bytes"
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _check_icons() -> str:
    from ogr_suprablock.gui.app_icon import ICO, SIZES, SVG, app_icon, icon_file

    files = [icon_file(size) for size in SIZES] + [ICO, SVG]
    missing = [str(f) for f in files if not f.is_file()]
    if missing:
        raise AssertionError("missing: " + ", ".join(missing))
    sizes = sorted(s.width() for s in app_icon().availableSizes())
    if sizes != sorted(SIZES):
        raise AssertionError(f"the icon has the sizes {sizes}")
    return f"{len(files)} files"


def _check_window() -> str:
    from PySide6.QtCore import QLibraryInfo, QTranslator
    from PySide6.QtWidgets import QApplication

    from ogr_suprablock.gui.app import SupraBlockApp, preferences
    from ogr_suprablock.i18n import install

    # Qt's own texts in Spanish come from qtbase_es.qm, a file a freeze can leave out
    folder = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if not QTranslator().load("qtbase_es", folder):
        raise AssertionError(f"Qt's Spanish catalogue qtbase_es is not in {folder}")
    install()
    app = SupraBlockApp(QApplication.instance(), preferences())
    window = app.new_project()
    try:
        window.show()
        QApplication.processEvents()
        if window.windowIcon().isNull():
            raise AssertionError("the window has no icon (spec 020)")
        # the 3D views are VTK's, imported by name when the window is shown: a freeze that left VTK out would only
        # show their placeholder, so they are loaded here and one of them draws a picture
        window.views.ensure_loaded()
        if not window.views.loaded:
            raise AssertionError("the 3D views did not load (VTK)")
        pane = next((p for p in window.views.panes() if p.view is not None), None)
        if pane is None:
            raise AssertionError("no 3D view in the window")
        title = window.windowTitle()
        from ogr_coreblock.ui.view3d.scene import rendering_available, rendering_reason

        if not rendering_available():  # RF-20: a computer without OpenGL 3.2; the view says so instead of drawing
            if "OpenGL 3.2" not in pane.view.canvas.message():
                raise AssertionError("no OpenGL 3.2 here, and the 3D view does not say so")
            why = rendering_reason()  # a frozen program asked itself as a child (OGR-CoreBlock 015, RF-15)
            return f"{title!r}, 3D view loaded, not drawn: no OpenGL 3.2 here ({why})"
        picture = pane.view.render_image(320, 240)
        if picture.isNull() or len({picture.pixel(x, y) for x in range(0, 320, 16) for y in range(0, 240, 16)}) < 2:
            raise AssertionError("the 3D view drew an empty picture")
    finally:
        window.closing_quietly = True
        window.close()
        window.deleteLater()
        QApplication.processEvents()
    return f"{title!r}, 3D view {picture.width()}x{picture.height()}"


def _check_report() -> str:
    from dataclasses import replace as copy

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.gui.report.pages import ReportPages

    workspace = Workspace(auto_compute=False)
    pid = call(workspace, "project_new", compute=True)["project_id"]
    found = call(workspace, "report_html", project_id=pid)
    pages = ReportPages(found, copy(workspace.get(pid).project.section("report")))
    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-self-test-"))
    try:
        path = folder / "Informe ñ.pdf"
        said = pages.write_pdf(path)
        if said is not None:
            raise AssertionError(said.english)
        if not path.read_bytes().startswith(b"%PDF"):
            raise AssertionError(f"{path.name} is not a PDF")
        return f"{pages.page_count()} pages, {path.stat().st_size} bytes"
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _check_examples() -> str:
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace

    workspace = Workspace(auto_compute=False)
    listed = call(workspace, "example_list")["examples"]
    opened = {e["key"]: call(workspace, "example_open", key=e["key"])["project_id"] for e in listed}
    pid = opened["wedge_priest"]
    call(workspace, "compute", project_id=pid)
    fs = call(workspace, "results_table", project_id=pid, analysis="wedge")["min_fs"]
    if round(fs, 1) != 1.5:
        raise AssertionError(f"FS = {fs:.4f} (Priest 1.5)")
    return f"{len(opened)} examples, FS = {fs:.4f}"


CHECKS: tuple[tuple[str, Callable[[], str]], ...] = (
    ("wedge", _check_wedge), ("processes", _check_processes), ("project", _check_project), ("icons", _check_icons),
    ("window", _check_window), ("examples", _check_examples), ("report", _check_report),
)


def run_self_test(report_path: str | os.PathLike, isolate_settings: bool = True) -> int:
    """Run every check, write the JSON report to ``report_path`` and return 0 (all pass) or 1."""

    from PySide6.QtWidgets import QApplication

    from ogr_suprablock import __version__

    if isolate_settings:  # the user's preferences are not read nor written (ogr_ui.user_prefs)
        os.environ["OGR_SETTINGS_DIR"] = tempfile.mkdtemp(prefix="ogr-suprablock-self-test-settings-")
    _app = QApplication.instance() or QApplication([sys.argv[0]])  # noqa: F841 - kept alive while checking
    checks = []
    for name, check in CHECKS:
        try:
            checks.append({"name": name, "ok": True, "detail": check()})
        except Exception as exc:  # noqa: BLE001 - one failed check must not hide the others
            checks.append({"name": name, "ok": False, "detail": f"{type(exc).__name__}: {exc}",
                           "traceback": traceback.format_exc()})
    report = {
        "ok": all(c["ok"] for c in checks),
        "version": __version__,
        "frozen": bool(getattr(sys, "frozen", False)),
        "executable": sys.executable,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "checks": checks,
    }
    Path(report_path).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0 if report["ok"] else 1


def self_test_main(report_path: str) -> int:
    """Entry point of ``--self-test``: no screen, isolated settings, one line on stdout when there is one."""

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    code = run_self_test(report_path)
    if sys.stdout is not None:  # a windowed executable has no console
        print(f"OGR SupraBlock self-test: {'passed' if code == 0 else 'FAILED'} ({report_path})")
    return code
