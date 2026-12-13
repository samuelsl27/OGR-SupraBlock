# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017, RF-5, RF-8, RF-11 (decisions 14, 15): the channel between the window and the MCP server."""

from __future__ import annotations

import json
import os
import threading
import time
from multiprocessing.connection import Client

from ogr_suprablock.api import bridge
from ogr_suprablock.api.errors import error_info
from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import ProjectError


def _window_of_the_test(workspace: Workspace):
    """A channel whose «window» runs each call on ``workspace`` (the window of the program hands them to its thread:
    T10), one at a time."""

    lock = threading.Lock()

    def handler(request: dict):
        if "cancel" in request:
            return {"cancelled": request["cancel"]}
        if request["op"] == "picture":
            return {"png": b"\x89PNG\r\n\x1a\n"}
        with lock:
            return call(workspace, request["op"], **request["kwargs"])

    return bridge.BridgeServer(handler, version="0.0.test")


def test_rf8_a_window_that_announces_its_channel_receives_the_calls_and_its_errors_come_back():
    window_projects, own = Workspace(auto_compute=False), Workspace(auto_compute=False)
    server = _window_of_the_test(window_projects)
    assert bridge.find_window() is None
    server.start()
    try:
        info = json.loads(bridge.discovery_path().read_text(encoding="utf-8"))
        assert info["pid"] == os.getpid() and info["version"] == "0.0.test" and len(info["authkey"]) == 64
        assert info["family"] in ("AF_PIPE", "AF_UNIX")  # RF-11: never a network address
        router = bridge.Router(own)
        assert router.status()["target"] == "window" and router.status()["window"]["version"] == "0.0.test"
        new = router.call("project_new")
        assert new["project_id"] in window_projects.documents and not own.documents
        try:
            router.call("joint_orientation_set", project_id=new["project_id"], number=1, dip=95.0)
        except ProjectError as error:
            found = error_info(error)
            assert found["field"] == "joints.families[0].orientations[0].dip" and found["code"] == "field.between"
            assert found["value"] == "95"
        else:
            raise AssertionError("no error came back")
        assert router.call("picture") == {"png": b"\x89PNG\r\n\x1a\n"}
        assert bridge.find_window().call("project_list")["projects"][0]["project_id"] == new["project_id"]
        # a peer without the key is refused, and the channel goes on
        try:
            Client(server.address, family=server.family, authkey=b"not the key").close()
        except Exception:  # noqa: BLE001
            pass
        answers = []
        threads = [threading.Thread(target=lambda: answers.append(router.call("project_new")["project_id"]))
                   for _ in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(10)
        assert sorted(answers) == sorted(set(answers)) and len(answers) == 4  # none lost, each its own
        # without the window (the option of the server), its own projects
        assert bridge.Router(own, window=False).call("project_new")["project_id"] in own.documents
    finally:
        server.close()
    assert not bridge.discovery_path().exists() and bridge.find_window() is None
    assert bridge.Router(own).status() == {"target": "server", "window": None}


def test_rf8_a_discovery_file_left_by_a_window_that_ended_badly_is_not_a_window():
    path = bridge.discovery_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    address, family = bridge.new_address()
    path.write_text(json.dumps({"protocol": 1, "address": address + "-gone", "family": family, "authkey": "00" * 32,
                                "pid": 1, "version": "x"}), encoding="utf-8")
    try:
        assert bridge.find_window() is None
        assert bridge.Router(Workspace()).call("project_list") == {"projects": []}
        path.write_text(json.dumps({"protocol": 1, "address": ["127.0.0.1", 9], "family": "AF_INET",
                                    "authkey": "00" * 32, "pid": 1}), encoding="utf-8")
        assert bridge.read_discovery() is None  # RF-11: a network address is never used
    finally:
        path.unlink()


# ------------------------------------------------------------ the window of the program (T10)


def _through(function):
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
    application, deadline = qapp(), time.monotonic() + 60
    while thread.is_alive() and time.monotonic() < deadline:
        application.processEvents()
        time.sleep(0.002)
    thread.join(1)
    if "error" in box:
        raise box["error"]
    return box["result"]


def test_rf8_rf5_the_calls_act_on_the_window_and_its_history_undoes_them():
    from _gui import program

    from ogr_suprablock.gui.agent_bridge import AgentBridge

    with program() as app:
        channel = AgentBridge(app)
        channel.start()
        try:
            router = bridge.Router(Workspace())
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
            # a long one with the window's task, and the project closed with its window
            done = _through(lambda: router.call("compute", project_id=pid, everything=True))
            assert done["results"]["wedge"]["state"] == "current"
            _through(lambda: router.call("project_close", project_id=pid, discard=True))
            assert app.windows() == [] and pid not in app.workspace.documents
        finally:
            channel.close()
    assert bridge.find_window() is None
