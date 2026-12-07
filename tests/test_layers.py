# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, RF-4: the layers go one way, ``core → api → {gui, mcp_server}``.

Read in the code (every ``import``, relative ones resolved) and seen in ``sys.modules`` of a fresh
process that imports the whole of ``core`` and ``api``. Each problem names the module and the
import.
"""

from __future__ import annotations

import ast
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from _shared import ROOT

PACKAGE = ROOT / "ogr_suprablock"

_QT_VTK = ("PySide6", "shiboken6", "vtk", "vtkmodules", "pyvista", "pyvistaqt", "ogr_ui", "ogr_coreblock.ui", "mcp")
#: what each layer must not import (a name or the start of a dotted name)
FORBIDDEN = {
    "core": _QT_VTK + ("matplotlib", "ogr_coreblock.units", "{pkg}.api", "{pkg}.gui", "{pkg}.mcp_server",
                       "{pkg}.i18n"),
    "api": _QT_VTK + ("{pkg}.gui", "{pkg}.mcp_server", "{pkg}.i18n"),
    "gui": ("{pkg}.mcp_server", "mcp"),
    "mcp_server": ("{pkg}.gui", "PySide6", "ogr_ui"),
}
#: OGR-Core (OGR Slip2D's core) as a whole word: ``ogr_coreblock`` is another name
OGR_CORE = re.compile(r"\bogr[_-]core\b")


def _imports(path: Path, module: str) -> list[tuple[int, str]]:
    """(line, absolute name) of every import of a file whose dotted name is ``module``."""

    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    package = module if path.name == "__init__.py" else module.rpartition(".")[0]
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [(node.lineno, alias.name) for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parts = package.split(".")
                parts = parts[: len(parts) - node.level + 1]
                base = ".".join(parts + ([node.module] if node.module else []))
            found.append((node.lineno, base))
            found += [(node.lineno, f"{base}.{alias.name}") for alias in node.names if alias.name != "*"]
    return found


def _hits(name: str, banned: str) -> bool:
    return name == banned or name.startswith(banned + ".")


def layer_problems(package: Path) -> list[str]:
    """``module:line imports name (layer)`` for every import a layer must not make."""

    pkg = package.name
    problems = []
    for path in sorted(package.rglob("*.py")):
        relative = path.relative_to(package.parent).with_suffix("")
        parts = list(relative.parts)
        if parts[-1] == "__init__":
            parts = parts[:-1]
        module = ".".join(parts)
        layer = parts[1] if len(parts) > 1 else None
        banned = [b.format(pkg=pkg) for b in FORBIDDEN.get(layer, ())]
        told = set()  # one problem per import statement: «from PySide6 import QtCore» is one
        for line, name in _imports(path, module):
            if line in told:
                continue
            for ban in banned:
                if _hits(name, ban):
                    problems.append(f"{module}:{line} imports {name} (the {layer} layer must not import {ban})")
                    told.add(line)
                    break
    return problems


def test_no_layer_imports_what_it_must_not():
    problems = layer_problems(PACKAGE)
    assert not problems, "\n".join(problems)


def test_a_core_module_that_imports_qt_is_named():
    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-layers-"))
    try:
        fake = folder / "fakepkg"
        (fake / "core").mkdir(parents=True)
        (fake / "api").mkdir()
        (fake / "__init__.py").write_text("", encoding="utf-8")
        (fake / "core" / "__init__.py").write_text("", encoding="utf-8")
        (fake / "core" / "bad.py").write_text("import os\nfrom PySide6 import QtCore\n", encoding="utf-8")
        (fake / "api" / "__init__.py").write_text("from ..gui import window\n", encoding="utf-8")
        problems = layer_problems(fake)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    assert problems == [
        "fakepkg.api:1 imports fakepkg.gui (the api layer must not import fakepkg.gui)",
        "fakepkg.core.bad:2 imports PySide6 (the core layer must not import PySide6)",
    ], problems


def test_importing_core_and_api_loads_no_qt_vtk_or_mcp():
    modules = []
    for layer in ("core", "api"):
        for path in sorted((PACKAGE / layer).rglob("*.py")):
            parts = list(path.relative_to(ROOT).with_suffix("").parts)
            if parts[-1] == "__init__":
                parts = parts[:-1]
            modules.append(".".join(parts))
    code = ("import importlib, sys\n"
            f"for m in {modules!r}: importlib.import_module(m)\n"
            f"bad = [n for n in sys.modules if n.split('.')[0] in {('PySide6', 'shiboken6', 'vtk', 'vtkmodules', 'pyvista', 'pyvistaqt', 'ogr_ui', 'mcp')!r}]\n"
            "print(sorted(bad))\n")
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120,
                          env=dict(os.environ))
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == "[]", done.stdout


def test_nothing_names_ogr_core():
    found = []
    for path in sorted(PACKAGE.rglob("*.py")) + [ROOT / "pyproject.toml"]:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if OGR_CORE.search(line):
                found.append(f"{path.relative_to(ROOT).as_posix()}:{number}: {line.strip()}")
    assert not found, "\n".join(found)
