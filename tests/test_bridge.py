# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017, RF-5, RF-8 (decisions 14, 15) and spec 019, RF-5 to RF-7: the window of the program and the channel of
the MCP server.

Spec 019: the channel, its discovery file and its queue are OGR-CoreBlock's (C-017), whose suite tests them; here is
what this program adds: its windows, its history and its catalogue through the channel."""

from __future__ import annotations

import threading
import time
from types import SimpleNamespace

from ogr_coreblock.automation.bridge import BridgeServer, Router, find_window
from ogr_coreblock.automation.messages import Messages
from ogr_coreblock.automation.messages import ProjectError as CoreProjectError

from ogr_suprablock.api.program import PROGRAM
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import ProjectError


def _through(function, wait: float = 60.0):
    """``function`` in a thread, as the MCP server calls, while the window runs its events; its result."""

    from _gui import qapp

    box: dict = {}

    def run():
        try:
            box["result"] = function()
        except BaseException as error:  # noqa: BLE001
            box["error"] = error

    thread = threading.Thread(target=run)
    thread.start()
    application, deadline = qapp(), time.monotonic() + wait
    while thread.is_alive() and time.monotonic() < deadline:
        application.processEvents()
        time.sleep(0.002)
    thread.join(1)
    if "error" in box:
        raise box["error"]
    return box["result"]


def _events(seconds: float) -> None:
    from _gui import qapp

    application, deadline = qapp(), time.monotonic() + seconds
    while time.monotonic() < deadline:
        application.processEvents()
        time.sleep(0.002)


def test_rf8_rf5_the_calls_act_on_the_window_and_its_history_undoes_them():
    from _gui import program

    from ogr_suprablock.gui.agent_bridge import agent_bridge

    with program() as app:
        channel = agent_bridge(app)
        channel.start()
        try:
            router = Router(PROGRAM, Workspace())
            pid = _through(lambda: router.call("project_new"))["project_id"]
            assert [w.project_id for w in app.windows()] == [pid]  # RF-8: in its window
            window = app.windows()[0]
            _through(lambda: router.call("slope_geometry_set", project_id=pid, face={"dip": 60.0}))
            _through(lambda: router.call("seismic_load_set", project_id=pid, horizontal=0.1))
            assert window.document.history.steps()[-2:] == ["Slope geometry", "Seismic load"]
            assert window.actions_by_key["undo"].text() == "Undo: Seismic load"  # the window shows it
            assert window.document.state_of("wedge").value == "current"  # computed as after a change of its own
            window.do_undo()  # RF-5, B9: the user undoes what the agent did
            assert window.document.project.section("loads").seismic.horizontal == 0.0
            # the user edits in the window while the agent calls: each step in order, none lost (decision 15)
            answers = []
            threads = [threading.Thread(target=lambda: answers.append(router.call("project_list")))
                       for _ in range(3)]
            for thread in threads:
                thread.start()
            window.run("slope_properties_set", material={"unit_weight": 25.0})
            _through(lambda: [thread.join(30) for thread in threads])
            assert len(answers) == 3 and all(a["projects"][0]["project_id"] == pid for a in answers)
            assert window.document.history.steps()[-1] == "Slope properties"
            # a value refused comes back with its field (spec 017, RF-3)
            try:
                _through(lambda: router.call("joint_orientation_set", project_id=pid, number=1, dip=95.0))
            except ProjectError as error:
                assert error.said.code == "field.between"
                assert error.path == "joints.families[0].orientations[0].dip"
            else:
                raise AssertionError("no error came back")
            # a long one with the window's task, and the project closed with its window
            done = _through(lambda: router.call("compute", project_id=pid, everything=True))
            assert done["results"]["wedge"]["state"] == "current"
            _through(lambda: router.call("project_close", project_id=pid, discard=True))
            assert app.windows() == [] and pid not in app.workspace.documents
        finally:
            channel.close()
    assert find_window(PROGRAM) is None


def test_spec019_rf6_rf5_while_the_user_computes_the_agent_waits_and_its_cancel_does_not_stop_the_user():
    from _gui import program

    from ogr_suprablock.gui.agent_bridge import agent_bridge

    with program() as app:
        channel = agent_bridge(app)
        channel.start()
        try:
            router = Router(PROGRAM, Workspace())
            pid = _through(lambda: router.call("project_new"))["project_id"]
            window = app.windows()[0]
            steps = list(window.document.history.steps())
            box: dict = {}

            def edit():
                try:
                    box["result"] = router.call("seismic_load_set", project_id=pid, horizontal=0.1)
                except BaseException as error:  # noqa: BLE001
                    box["error"] = error

            # the user's Compute, as OGR-GUI's run_task puts it while it computes
            users = SimpleNamespace(stop=threading.Event())
            window.task_worker = users
            try:
                agent = threading.Thread(target=edit)
                agent.start()
                _events(0.5)
                # RF-6: it waits in the queue: the model the user's calculation reads does not change
                assert agent.is_alive() and window.document.history.steps() == steps
                assert window.document.project.section("loads").seismic.horizontal == 0.0
                # RF-5: the agent's cancel drops its own call and leaves the user's calculation alone
                find_window(PROGRAM).cancel(pid)
                agent.join(10)
                _events(0.2)
                assert not agent.is_alive() and box["error"].said.code == "compute.cancelled"
                assert not users.stop.is_set() and window.document.history.steps() == steps
                # another call waits too, and runs once the user's calculation ends
                box.clear()
                later = threading.Thread(target=edit)
                later.start()
                _events(0.3)
                assert later.is_alive()
            finally:
                window.task_worker = None
            _through(lambda: later.join(30))
            assert "error" not in box and window.document.history.steps()[-1] == "Seismic load"
        finally:
            channel.close()


def test_spec019_rf7_an_error_with_a_code_this_side_does_not_know_is_said_as_internal():
    """A window of a later version may say a message this server's catalogue lacks (anomaly R1 of C-017)."""

    later = Messages({"later.code": "A message of a later version about {x}"})

    def handler(request):
        raise CoreProjectError(later.say("later.code", x="the slope"))

    window = BridgeServer(PROGRAM, handler)
    window.start()
    try:
        try:
            Router(PROGRAM, Workspace()).call("project_list")
        except ProjectError as error:
            assert error.said.code == "api.internal"
            assert error.said.english == ("bridge failed unexpectedly (later.code): A message of a later version "
                                          "about the slope")
        else:
            raise AssertionError("no error came back")
    finally:
        window.close()
