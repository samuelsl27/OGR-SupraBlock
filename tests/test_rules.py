# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, RF-2 and RF-3 (licence): rules 9 and 4 of AGENTS.md over every versioned file.

Rule 9: no versioned file names the company of the reference program, its programs or its file
extensions. The list is OGR-CoreBlock's, assembled from fragments (``_shared.rule9``); no line is
exempt. Rule 4: every Python file and every YAML file of the continuous integration starts with the
two lines of the suite's licence.
"""

from __future__ import annotations

import shutil
import tempfile
import tomllib
from pathlib import Path

from _shared import ROOT, rule9

SPDX = "# SPDX-License-Identifier: AGPL-3.0-or-later"
COPYRIGHT = "# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena"


def header_problems(root: Path, files: list[Path]) -> list[str]:
    """``file: what is wrong`` for each file that needs the two lines and lacks them."""

    problems = []
    for path in files:
        relative = path.relative_to(root).as_posix()
        if not (relative.endswith(".py") or (relative.startswith(".github/")
                                             and relative.endswith((".yml", ".yaml")))):
            continue
        lines = path.read_text(encoding="utf-8").splitlines()[:2]
        if not lines or lines[0] != SPDX:
            problems.append(f"{relative}: line 1 is not «{SPDX}»")
        elif len(lines) < 2 or lines[1] != COPYRIGHT:
            problems.append(f"{relative}: line 2 is not «{COPYRIGHT}»")
    return problems


def test_no_versioned_file_names_the_reference_program():
    checks = rule9()
    files, how = checks.versioned_files(ROOT)
    assert files, f"no file found ({how})"
    problems, _warnings = checks.violations(ROOT, files, checks.binary_metadata)
    assert not problems, "\n".join(problems)


def test_a_forbidden_name_is_found_with_its_line():
    checks = rule9()
    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-rule9-"))
    try:
        company = "Roc" + "science"  # assembled here, so this file never carries it whole
        bad = folder / "notes.md"
        bad.write_text("clean line\nas the " + company + " manual says\n", encoding="utf-8")
        good = folder / "fine.md"
        good.write_text("the joint dip and the sliding direction\n", encoding="utf-8")
        problems, _ = checks.violations(folder, [bad, good])
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    assert len(problems) == 1 and problems[0].startswith("notes.md:2:"), problems


def test_every_code_file_starts_with_the_two_licence_lines():
    files, _ = rule9().versioned_files(ROOT)
    problems = header_problems(ROOT, files)
    assert not problems, "\n".join(problems)


def test_a_file_without_both_lines_is_named():
    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-header-"))
    try:
        (folder / ".github" / "workflows").mkdir(parents=True)
        texts = {"good.py": f"{SPDX}\n{COPYRIGHT}\nx = 1\n", "bare.py": "x = 1\n",
                 "half.py": f"{SPDX}\nx = 1\n", ".github/workflows/ci.yml": "name: tests\n",
                 "notes.md": "no header needed\n"}
        for name, text in texts.items():
            (folder / name).write_text(text, encoding="utf-8")
        problems = header_problems(folder, sorted(folder / n for n in texts))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    assert problems == [f".github/workflows/ci.yml: line 1 is not «{SPDX}»", f"bare.py: line 1 is not «{SPDX}»",
                        f"half.py: line 2 is not «{COPYRIGHT}»"], problems


def test_the_packaging_says_the_licence_as_an_spdx_expression():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["license"] == "AGPL-3.0-or-later", project["license"]
    assert "GNU AFFERO GENERAL PUBLIC LICENSE" in (ROOT / "LICENSE").read_text(encoding="utf-8")[:300]
