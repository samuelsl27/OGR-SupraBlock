# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, RF-14: a file opened from the explorer goes to the program already open.

The client runs in a process of its own, or in a thread with Qt's blocking calls (it waits; the server
answers from this thread's event loop), with a channel name of the test's own so a program the user has
open is never reached."""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

from _gui import qapp
from PySide6.QtNetwork import QLocalServer

from ogr_suprablock.gui import single_instance

ROOT = Path(__file__).resolve().parent.parent


def _client(name: str, paths: list[str]) -> subprocess.Popen:
    code = ("import sys\nfrom PySide6.QtCore import QCoreApplication\n"
            "from ogr_suprablock.gui.single_instance import forward\n"
            "app = QCoreApplication([])\n"
            f"print('taken' if forward({paths!r}, name={name!r}) else 'not taken')\n")
    return subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, env=dict(os.environ))


def test_the_open_program_takes_the_files_of_a_new_one():
    application = qapp()
    name = "ogr-suprablock-test-" + uuid.uuid4().hex[:8]
    received = []
    server = single_instance.Server(received.append, name=name)
    assert server.listen()
    try:
        client = _client(name, ["a.ogrsb", "b c.ogrsb"])
        deadline = time.monotonic() + 30
        while client.poll() is None and time.monotonic() < deadline:
            application.processEvents()
            time.sleep(0.01)
        out, err = client.communicate(timeout=5)
    finally:
        server.close()
    assert out.strip() == "taken", err
    assert [[Path(p).name for p in paths] for paths in received] == [["a.ogrsb", "b c.ogrsb"]]
    assert all(Path(p).is_absolute() for p in received[0])


def _forward_in_a_thread(paths, name):
    outcome = {}

    def run():
        began = time.monotonic()
        outcome["taken"] = single_instance.forward(paths, name=name)
        outcome["seconds"] = time.monotonic() - began

    thread = threading.Thread(target=run)
    thread.start()
    while thread.is_alive():
        qapp().processEvents()
        thread.join(0.01)
    qapp().processEvents()
    return outcome


def test_the_answer_of_the_open_program_is_read_before_the_time_runs_out():
    """Reported by OGR InfraBlock (2026-12-07): on Windows a named pipe with no event loop on the client's side
    moves its bytes only inside a wait, and one long wait read the answer at the end of the 2 s, or not at all.
    The open program took the files and the new one opened them too: two programs, what RF-14 avoids."""

    qapp()
    for paths in (["a.ogrsb", "dir ñ/b.ogrsb"], []):  # no files ask for a new project
        name = "ogr-suprablock-test-" + uuid.uuid4().hex[:8]
        received = []
        server = single_instance.Server(received.append, name=name)
        assert server.listen()
        try:
            outcome = _forward_in_a_thread(paths, name)
        finally:
            server.close()
        assert outcome["taken"] is True, outcome
        assert received == [[str(Path(p).resolve()) for p in paths]]


def test_a_program_that_does_not_answer_lets_the_new_one_open_the_files_itself():
    qapp()
    name = "ogr-suprablock-test-" + uuid.uuid4().hex[:8]
    silent = QLocalServer()  # listens, never reads: a program that hangs
    assert silent.listen(name)
    try:
        began = time.monotonic()
        assert not single_instance.forward(["a.ogrsb"], name=name)
        assert time.monotonic() - began < 2.5
    finally:
        silent.close()


def test_with_no_program_open_nothing_takes_the_files():
    qapp()
    assert not single_instance.forward(["a.ogrsb"], name="ogr-suprablock-test-" + uuid.uuid4().hex[:8])


def test_the_channel_is_named_after_the_user_and_is_local():
    assert single_instance.server_name("ana") != single_instance.server_name("luis")
    assert single_instance.server_name("ana").startswith("ogr-suprablock-")
    source = (ROOT / "ogr_suprablock" / "gui" / "single_instance.py").read_text(encoding="utf-8")
    assert "QTcp" not in source and "QUdp" not in source and "socket.socket" not in source
