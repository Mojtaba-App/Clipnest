from __future__ import annotations

import hashlib
import logging
from pathlib import Path

from PySide6.QtCore import QLockFile, QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

LOGGER = logging.getLogger(__name__)
SHOW_COMMAND = b"show"
CONNECT_TIMEOUT_MS = 400


def server_name_for(directory: Path) -> str:
    digest = hashlib.sha256(str(Path(directory).resolve()).encode("utf-8")).hexdigest()[:16]
    return f"ClipNest-{digest}"


class SingleInstance(QObject):
    """Allow only one ClipNest process and forward later launches to it."""

    showRequested = Signal()

    def __init__(self, directory: Path, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.server_name = server_name_for(self.directory)
        self._lock = QLockFile(str(self.directory / "clipnest.lock"))
        self._lock.setStaleLockTime(10_000)
        self._server: QLocalServer | None = None
        self._sockets: list[QLocalSocket] = []

    def acquire_or_notify(self) -> bool:
        if self._notify_existing():
            return False
        if not self._lock.tryLock(200):
            if self._notify_existing():
                return False
            LOGGER.warning("Could not acquire the ClipNest instance lock")
            return False
        return self._listen()

    def release(self) -> None:
        for socket in list(self._sockets):
            socket.close()
            socket.deleteLater()
        self._sockets.clear()
        if self._server is not None:
            self._server.close()
            self._server.deleteLater()
            self._server = None
        QLocalServer.removeServer(self.server_name)
        if self._lock.isLocked():
            self._lock.unlock()

    def _listen(self) -> bool:
        QLocalServer.removeServer(self.server_name)
        server = QLocalServer(self)
        if not server.listen(self.server_name):
            LOGGER.error("Could not start the ClipNest instance server: %s", server.errorString())
            self._lock.unlock()
            return False
        server.newConnection.connect(self._on_new_connection)
        self._server = server
        return True

    def _notify_existing(self) -> bool:
        socket = QLocalSocket()
        socket.connectToServer(self.server_name)
        if not socket.waitForConnected(CONNECT_TIMEOUT_MS):
            socket.abort()
            return False
        socket.write(SHOW_COMMAND)
        socket.flush()
        socket.waitForBytesWritten(CONNECT_TIMEOUT_MS)
        socket.disconnectFromServer()
        if socket.state() != QLocalSocket.LocalSocketState.UnconnectedState:
            socket.waitForDisconnected(CONNECT_TIMEOUT_MS)
        socket.abort()
        return True

    def _on_new_connection(self) -> None:
        if self._server is None:
            return
        while self._server.hasPendingConnections():
            socket = self._server.nextPendingConnection()
            if socket is None:
                continue
            socket.setParent(self)
            self._sockets.append(socket)
            socket.readyRead.connect(self._read_pending_commands)
            socket.disconnected.connect(self._cleanup_socket)
            if socket.bytesAvailable():
                self._read_command(socket)

    def _read_pending_commands(self) -> None:
        socket = self.sender()
        if isinstance(socket, QLocalSocket):
            self._read_command(socket)

    def _read_command(self, socket: QLocalSocket) -> None:
        payload = bytes(socket.readAll().data())
        socket.disconnectFromServer()
        if payload.strip() == SHOW_COMMAND:
            self.showRequested.emit()

    def _cleanup_socket(self) -> None:
        socket = self.sender()
        if not isinstance(socket, QLocalSocket):
            return
        if socket in self._sockets:
            self._sockets.remove(socket)
        socket.deleteLater()
