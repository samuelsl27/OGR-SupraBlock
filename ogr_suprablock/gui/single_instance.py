# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""One program per user: a file opened from the explorer goes to the program already open (spec
001, RF-14; plan, «Una sola instancia con QLocalServer»; decision 19).

The channel is local to the operating system — a named pipe on Windows, a local socket on Linux and
macOS — named after the user, and opens no port: it is not a network call (AGENTS.md, no network).
The message is one line of JSON, ``{"open": [absolute paths]}`` (an empty list asks for a new
project), and the answer ``ok``. If the program that is open does not answer within
:data:`TIMEOUT_MS`, the new one opens the files itself.
"""

from __future__ import annotations

import getpass
import hashlib
import json
import time
from pathlib import Path
from typing import Callable

from PySide6.QtCore import QObject
from PySide6.QtNetwork import QLocalServer, QLocalSocket

TIMEOUT_MS = 2000
#: one wait of the client (see forward)
_STEP_MS = 20


def server_name(user: str | None = None) -> str:
    try:
        who = user or getpass.getuser()
    except Exception:  # noqa: BLE001  (no user name: one channel for the machine)
        who = "user"
    return "ogr-suprablock-" + hashlib.sha256(who.encode("utf-8")).hexdigest()[:16]


def forward(paths, name: str | None = None, timeout_ms: int = TIMEOUT_MS) -> bool:
    """Hand ``paths`` to the program already open; True when it took them."""

    deadline = time.monotonic() + timeout_ms / 1000.0

    def left() -> int:
        return max(1, int((deadline - time.monotonic()) * 1000))

    socket = QLocalSocket()
    socket.connectToServer(name or server_name())
    if not socket.waitForConnected(left()):
        return False
    message = json.dumps({"open": [str(Path(p).resolve()) for p in paths]}) + "\n"
    socket.write(message.encode("utf-8"))
    # Short waits, again and again: on Windows a named pipe with no event loop on this side moves its bytes
    # only inside a wait, and one long wait read the answer at the end of the 2 s, or missed it while the open
    # program had taken the files (two programs; reported by OGR InfraBlock, which does the same).
    while socket.bytesToWrite() and time.monotonic() < deadline:
        socket.waitForBytesWritten(min(_STEP_MS, left()))
    answer = b""
    while b"\n" not in answer and time.monotonic() < deadline:
        if socket.state() == QLocalSocket.LocalSocketState.UnconnectedState and not socket.bytesAvailable():
            break
        if socket.waitForReadyRead(min(_STEP_MS, left())) or socket.bytesAvailable():
            answer += bytes(socket.readAll())
    socket.abort()
    return answer.strip() == b"ok"


class Server(QObject):
    """Listens for the files of a program launched later; ``on_open(paths)`` opens them."""

    def __init__(self, on_open: Callable[[list[str]], None], name: str | None = None, parent=None) -> None:
        super().__init__(parent)
        self.on_open = on_open
        self.name = name or server_name()
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.server.newConnection.connect(self._take)
        self._buffers: dict[QLocalSocket, bytes] = {}

    def listen(self) -> bool:
        """Start listening; a name left behind by a program that ended badly is removed first
        (only possible on Linux and macOS: a socket file)."""

        if self.server.listen(self.name):
            return True
        QLocalServer.removeServer(self.name)
        return self.server.listen(self.name)

    def close(self) -> None:
        self.server.close()

    def _take(self) -> None:
        while self.server.hasPendingConnections():
            socket = self.server.nextPendingConnection()
            self._buffers[socket] = b""
            socket.readyRead.connect(lambda s=socket: self._read(s))
            socket.disconnected.connect(lambda s=socket: self._buffers.pop(s, None))
            if socket.bytesAvailable():
                self._read(socket)

    def _read(self, socket: QLocalSocket) -> None:
        self._buffers[socket] = self._buffers.get(socket, b"") + bytes(socket.readAll())
        if b"\n" not in self._buffers[socket]:
            return
        line = self._buffers.pop(socket).split(b"\n", 1)[0]
        try:
            paths = [str(p) for p in json.loads(line.decode("utf-8")).get("open", [])]
        except (ValueError, AttributeError):
            socket.abort()
            return
        socket.write(b"ok\n")
        socket.flush()
        socket.disconnectFromServer()
        self.on_open(paths)
