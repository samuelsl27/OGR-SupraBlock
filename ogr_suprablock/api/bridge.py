# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The channel between the window and the MCP server (spec 017, RF-8, RF-11; decisions 14 to 17; as OGR InfraBlock's
spec 015).

The window opens a channel local to the operating system — a named pipe on Windows, a Unix socket elsewhere — with
the standard library (``multiprocessing.connection``): it opens no port and makes no network call (RF-11; as the
single instance of spec 001). Who connects proves a random key first (an HMAC challenge); the address, the key, the
process and the version are in a discovery file in the folder of the user's settings, readable by the user alone.
The MCP server reads it on every call: with a window that answers, the call goes to the window; without one, to the
server's own projects.

The messages are JSON, one per message: ``{"hello": 1}``, ``{"op": name, "kwargs": {...}}`` or ``{"cancel":
project_id}``; the answer ``{"ok": true, "result": ...}`` or ``{"ok": false, "error": {...}}`` (the message of the
error, its terms and the path of its field). Bytes travel as ``{"__bytes__": base64}``. Only the standard library and
the API: no Qt, no ``mcp``.
"""

from __future__ import annotations

import base64
import getpass
import hashlib
import json
import os
import secrets
import sys
import tempfile
import threading
from multiprocessing.connection import Client, Listener
from pathlib import Path
from typing import Any, Callable

from ogr_suprablock.api.workspace import ApiError
from ogr_suprablock.core.messages import MESSAGES, FieldError, ProjectError, Said, Term, say

PROTOCOL = 1
DISCOVERY_NAME = "ogr-suprablock-bridge.json"
#: the longest message either side takes (a probabilistic result fits well)
MAX_BYTES = 256 * 1024 * 1024
#: RF-11: the only families of the channel (never a network address)
FAMILIES = ("AF_PIPE", "AF_UNIX")

Handler = Callable[[dict], Any]


# ------------------------------------------------------------ where


def settings_folder() -> Path:
    """The folder of the user's settings where the window announces its channel: ``OGR_SETTINGS_DIR`` when it is set
    (the tests point it at a folder of their own: rule 5), else the user's folder of application data."""

    override = os.environ.get("OGR_SETTINGS_DIR")
    if override:
        return Path(override)
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "OGR SupraBlock"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "OGR SupraBlock"
    return Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state") / "ogr-suprablock"


def discovery_path() -> Path:
    return settings_folder() / DISCOVERY_NAME


def _user_tag() -> str:
    try:
        who = getpass.getuser()
    except Exception:  # noqa: BLE001  (no user name: one tag for the machine)
        who = "user"
    return hashlib.sha256(who.encode("utf-8")).hexdigest()[:12]


def new_address() -> tuple[str, str]:
    """(address, family) of a new channel of this process."""

    if sys.platform == "win32":
        return rf"\\.\pipe\ogr-suprablock-{_user_tag()}-{os.getpid()}", "AF_PIPE"
    return str(Path(tempfile.gettempdir()) / f"ogr-suprablock-{_user_tag()}-{os.getpid()}.sock"), "AF_UNIX"


# ------------------------------------------------------------ the messages


def _to_wire(value: Any) -> Any:
    if isinstance(value, (bytes, bytearray)):
        return {"__bytes__": base64.b64encode(bytes(value)).decode("ascii")}
    if isinstance(value, dict):
        return {str(k): _to_wire(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_wire(v) for v in value]
    if isinstance(value, Path):
        return str(value)
    return value


def _from_wire(value: Any) -> Any:
    if isinstance(value, dict):
        if set(value) == {"__bytes__"}:
            return base64.b64decode(value["__bytes__"])
        return {k: _from_wire(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_from_wire(v) for v in value]
    return value


def encode(message: dict) -> bytes:
    # non-finite numbers travel as JSON's Infinity and NaN: both ends are this program
    return json.dumps(_to_wire(message), ensure_ascii=False, default=str).encode("utf-8")


def decode(data: bytes) -> dict:
    return _from_wire(json.loads(data.decode("utf-8")))


def error_to_wire(error: BaseException) -> dict:
    said = error.said if isinstance(error, ProjectError) else say(
        "api.internal", operation="bridge", kind=type(error).__name__, detail=str(error))
    return {"code": said.code, "fields": {k: str(v) for k, v in said.fields.items()},
            "terms": [k for k, v in said.fields.items() if isinstance(v, Term)],
            "path": getattr(error, "path", None)}


def error_from_wire(data: dict) -> ProjectError:
    code = data["code"] if data.get("code") in MESSAGES else "api.internal"
    fields = data.get("fields") or {}
    said = Said(code, {k: Term(v) if k in data.get("terms", ()) else v for k, v in fields.items()})
    if data.get("path"):
        error = FieldError.__new__(FieldError)
        ProjectError.__init__(error, said)
        error.path = data["path"]
        return error
    return ApiError(said)


# ------------------------------------------------------------ the window's side


class BridgeServer:
    """The channel of a window: ``handler(request)`` answers each request (``{"op", "kwargs"}`` or ``{"cancel"}``),
    from a thread of the channel: the window's handler hands it to its own thread and waits."""

    def __init__(self, handler: Handler, version: str = "", title: str = "OGR SupraBlock") -> None:
        self.handler = handler
        self.version = version
        self.title = title
        self.address, self.family = new_address()
        self.authkey = secrets.token_bytes(32)
        self._listener: Listener | None = None
        self._thread: threading.Thread | None = None
        self._closed = threading.Event()

    def start(self) -> None:
        if self.family == "AF_UNIX" and Path(self.address).exists():
            Path(self.address).unlink()
        self._listener = Listener(self.address, family=self.family, authkey=self.authkey)
        self._thread = threading.Thread(target=self._accept, name="ogr-suprablock-bridge", daemon=True)
        self._thread.start()
        path = discovery_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        info = {"protocol": PROTOCOL, "address": self.address, "family": self.family, "authkey": self.authkey.hex(),
                "pid": os.getpid(), "version": self.version, "title": self.title}
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)  # readable by the user alone
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(info))

    def close(self) -> None:
        self._closed.set()
        path = discovery_path()
        try:
            if path.is_file() and json.loads(path.read_text(encoding="utf-8")).get("pid") == os.getpid():
                path.unlink()
        except (OSError, ValueError):
            pass
        if self._listener is not None:
            try:
                # wake the accept that waits, so its thread ends
                Client(self.address, family=self.family, authkey=self.authkey).close()
            except OSError:
                pass
            try:
                self._listener.close()
            except OSError:
                pass
            self._listener = None

    def _accept(self) -> None:
        while not self._closed.is_set():
            try:
                connection = self._listener.accept()
            except Exception:  # noqa: BLE001  (a peer that does not know the key, or the listener closed)
                if self._closed.is_set() or self._listener is None:
                    return
                continue
            if self._closed.is_set():
                connection.close()
                return
            threading.Thread(target=self._serve, args=(connection,), daemon=True).start()

    def _serve(self, connection) -> None:
        try:
            while True:
                try:
                    request = decode(connection.recv_bytes(MAX_BYTES))
                except (EOFError, OSError, ValueError):
                    return
                if "hello" in request:
                    answer = {"ok": True, "result": {"protocol": PROTOCOL, "pid": os.getpid(), "version": self.version,
                                                     "title": self.title}}
                else:
                    try:
                        answer = {"ok": True, "result": self.handler(request)}
                    except BaseException as error:  # noqa: BLE001  (RF-3: every failure goes back said)
                        answer = {"ok": False, "error": error_to_wire(error)}
                connection.send_bytes(encode(answer))
        finally:
            connection.close()


# ------------------------------------------------------------ the MCP server's side


def read_discovery() -> dict | None:
    try:
        info = json.loads(discovery_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(info, dict) or info.get("protocol") != PROTOCOL or info.get("family") not in FAMILIES:
        return None
    return info


class BridgeClient:
    """A window found by its discovery file: each call on a connection of its own."""

    def __init__(self, info: dict) -> None:
        self.info = info

    def _exchange(self, message: dict) -> Any:
        connection = Client(self.info["address"], family=self.info["family"],
                            authkey=bytes.fromhex(self.info["authkey"]))
        try:
            connection.send_bytes(encode(message))
            answer = decode(connection.recv_bytes(MAX_BYTES))
        finally:
            connection.close()
        if answer.get("ok"):
            return answer.get("result")
        raise error_from_wire(answer["error"])

    def hello(self) -> dict:
        return self._exchange({"hello": PROTOCOL})

    def call(self, op: str, **kwargs: Any) -> Any:
        return self._exchange({"op": op, "kwargs": kwargs})

    def cancel(self, project_id: str | None = None) -> None:
        try:
            self._exchange({"cancel": project_id})
        except (OSError, EOFError, ProjectError):
            pass


def find_window() -> BridgeClient | None:
    """The window that answers, by its discovery file, or None."""

    info = read_discovery()
    if info is None:
        return None
    client = BridgeClient(info)
    try:
        client.hello()
    except Exception:  # noqa: BLE001  (a window gone, or one that does not know the key: none)
        return None
    return client


class Router:
    """Where a call goes (RF-8): to the window when one answers (unless ``window`` is False), else to the server's own
    ``workspace``. The calls on the server's own projects go one at a time (decision 16)."""

    def __init__(self, workspace, window: bool = True, local: Callable | None = None) -> None:
        from ogr_suprablock.api.ops import call

        self.workspace = workspace
        self.window = window
        self.lock = threading.RLock()
        self._local = local or (lambda name, **kwargs: call(self.workspace, name, **kwargs))

    def target(self) -> BridgeClient | None:
        return find_window() if self.window else None

    def call(self, name: str, **kwargs: Any) -> Any:
        window = self.target()
        if window is not None:
            return window.call(name, **kwargs)
        with self.lock:
            return self._local(name, **kwargs)

    def status(self) -> dict:
        window = self.target()
        if window is None:
            return {"target": "server", "window": None}
        return {"target": "window", "window": window.hello()}
