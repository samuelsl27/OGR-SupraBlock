# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Whether VTK can paint here, asked to a child process also in a frozen program (spec 021, RF-20).

OGR-CoreBlock asks a child Python whether VTK paints off screen (its spec 015, RF-15): on a computer without OpenGL
3.2, VTK may say it has it and then end the process when it paints. A frozen program has no interpreter to ask, so the
core asks in the process itself (``ogr_coreblock.ui.view3d.scene._probe``), and there the program closed at once on
the Windows integration machine (2026-12-20), where with pip the view says it cannot start. Here the frozen program
asks itself: it runs again as ``OGR SupraBlock.exe --opengl-probe REPORT``, which runs the core's own test
(``scene.PROBE``) and writes what it printed; if that child does not say ``ok``, painting is not allowed
(``set_rendering_allowed(False)``) and the 3D view says why, as with pip. Outside a frozen program nothing changes.

A local copy until OGR-CoreBlock asks a frozen program this way itself (request of 2026-12-20,
``Block/Promps/2026_12_20_suprablock_pide_coreblock_prueba_de_opengl_congelado.md``); then this module goes.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

#: the option of the child process (``__main__``)
OPTION = "--opengl-probe"
#: how long the child may take (s): VTK starts in it; the core waits as long for its own child
TIMEOUT = 120.0

_LOCK = threading.Lock()
#: (can paint, why not) once asked, in this process
_ANSWER: tuple[bool, str] | None = None


def probe_main(report_path: str) -> int:
    """The child: the core's test of VTK off screen, what it prints (or why it stops) written to ``report_path``.

    A frozen program without a console has no standard output, so the text goes to the file."""

    from contextlib import redirect_stdout

    if sys.platform == "win32":
        # if VTK brings the child down (no OpenGL 3.2), it ends at once: without Windows' error report, which keeps
        # a crashed process alive for a while with its files in use (an installer could not replace them, GitHub
        # Actions, 2026-12-20). SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX | SEM_NOOPENFILEERRORBOX
        import ctypes

        ctypes.windll.kernel32.SetErrorMode(0x0001 | 0x0002 | 0x8000)
    from ogr_coreblock.ui.view3d import scene

    with open(report_path, "w", encoding="utf-8") as out, redirect_stdout(out):
        try:
            exec(compile(scene.PROBE, "<the OpenGL test of OGR-CoreBlock>", "exec"), {"__name__": "__probe__"})
        except SystemExit as stop:  # the test says why it cannot paint
            print(stop.code if isinstance(stop.code, str) else f"stopped ({stop.code})")
            return 1
    return 0


def ask_child(command: list[str]) -> tuple[bool, str]:
    """Run ``command`` + a report file and read it: (VTK painted, the reason when it did not)."""

    folder = tempfile.mkdtemp(prefix="ogr-suprablock-opengl-")
    report = Path(folder) / "probe.txt"
    try:
        done = subprocess.run([*command, str(report)], capture_output=True, text=True, timeout=TIMEOUT,
                              env=dict(os.environ), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        lines = report.read_text(encoding="utf-8").strip().splitlines() if report.is_file() else []
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, repr(exc)
    finally:
        report.unlink(missing_ok=True)
        os.rmdir(folder)
    if done.returncode == 0 and lines and lines[-1].startswith("ok"):
        return True, ""
    said = lines[-1] if lines else (done.stderr.strip().splitlines() or [""])[-1]
    return False, said or f"the test ended with code {done.returncode} ({done.returncode & 0xFFFFFFFF:#x})"


def check(frozen: bool | None = None, command: list[str] | None = None) -> tuple[bool, str] | None:
    """In a frozen program, ask a child once whether VTK paints, and forbid painting if it does not (RF-20).

    Returns (can paint, why not), or None outside a frozen program, where the core asks its own child. ``frozen`` and
    ``command`` are for the tests."""

    global _ANSWER
    frozen = bool(getattr(sys, "frozen", False)) if frozen is None else frozen
    if not frozen:
        return None
    with _LOCK:
        if _ANSWER is None:
            _ANSWER = ask_child(command or [sys.executable, OPTION])
            if not _ANSWER[0]:
                from ogr_coreblock.ui.view3d import set_rendering_allowed

                set_rendering_allowed(False)
        return _ANSWER


def forget() -> None:
    """Ask again next time (the tests)."""

    global _ANSWER
    with _LOCK:
        _ANSWER = None
