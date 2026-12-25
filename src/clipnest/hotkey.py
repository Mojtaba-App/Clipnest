from __future__ import annotations

import ctypes
import ctypes.util
import logging
import os
import sys
from typing import Any

from PySide6.QtCore import QAbstractNativeEventFilter, QObject, QSocketNotifier, Signal
from PySide6.QtWidgets import QApplication

LOGGER = logging.getLogger(__name__)
HOTKEY_LABEL = "Ctrl+Shift+V"


class GlobalHotkey(QObject):
    """Register a desktop-wide shortcut that asks ClipNest to show its window."""

    activated = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.available = False
        self._backend: _HotkeyBackend | None = None

    def start(self) -> bool:
        if os.environ.get("QT_QPA_PLATFORM") == "offscreen":
            return False
        backend = _create_backend(self)
        if backend is None:
            LOGGER.info("Global shortcut %s is not available on this desktop", HOTKEY_LABEL)
            return False
        try:
            started = backend.start()
        except Exception:
            LOGGER.exception("Could not register the global shortcut")
            backend.stop()
            return False
        if not started:
            backend.stop()
            LOGGER.info("Global shortcut %s could not be registered", HOTKEY_LABEL)
            return False
        self._backend = backend
        self.available = True
        return True

    def stop(self) -> None:
        if self._backend is not None:
            self._backend.stop()
            self._backend = None
        self.available = False

    def _emit_activated(self) -> None:
        self.activated.emit()


class _HotkeyBackend:
    def start(self) -> bool:
        raise NotImplementedError

    def stop(self) -> None:
        raise NotImplementedError


def _create_backend(owner: GlobalHotkey) -> _HotkeyBackend | None:
    if sys.platform == "win32":
        return _WindowsHotkey(owner)
    if sys.platform == "darwin":
        return None
    session = os.environ.get("XDG_SESSION_TYPE", "").lower()
    if session == "wayland" or os.environ.get("WAYLAND_DISPLAY"):
        portal = _PortalHotkey(owner)
        return portal
    if os.environ.get("DISPLAY"):
        return _X11Hotkey(owner)
    return None


class _WindowsHotkey(_HotkeyBackend, QAbstractNativeEventFilter):
    WM_HOTKEY = 0x0312
    MOD_CONTROL = 0x0002
    MOD_SHIFT = 0x0004
    MOD_NOREPEAT = 0x4000
    HOTKEY_ID = 0xC11F

    def __init__(self, owner: GlobalHotkey) -> None:
        QAbstractNativeEventFilter.__init__(self)
        self._owner = owner
        self._registered = False

    def start(self) -> bool:
        user32 = ctypes.windll.user32
        registered = bool(
            user32.RegisterHotKey(
                None,
                self.HOTKEY_ID,
                self.MOD_CONTROL | self.MOD_SHIFT | self.MOD_NOREPEAT,
                0x56,
            )
        )
        if not registered:
            return False
        app = QApplication.instance()
        if app is None:
            user32.UnregisterHotKey(None, self.HOTKEY_ID)
            return False
        app.installNativeEventFilter(self)
        self._registered = True
        return True

    def stop(self) -> None:
        if not self._registered:
            return
        app = QApplication.instance()
        if app is not None:
            app.removeNativeEventFilter(self)
        ctypes.windll.user32.UnregisterHotKey(None, self.HOTKEY_ID)
        self._registered = False

    def nativeEventFilter(self, event_type: Any, message: Any) -> tuple[bool, int]:
        if event_type not in (b"windows_generic_MSG", "windows_generic_MSG"):
            return False, 0
        import ctypes.wintypes

        msg = ctypes.wintypes.MSG.from_address(int(message))
        if msg.message == self.WM_HOTKEY and msg.wParam == self.HOTKEY_ID:
            self._owner._emit_activated()
            return True, 0
        return False, 0


class _X11Hotkey(_HotkeyBackend):
    KEY_V = 0x56
    CONTROL_MASK = 1 << 2
    SHIFT_MASK = 1 << 0
    LOCK_MASK = 1 << 1
    MOD2_MASK = 1 << 4
    KEY_PRESS = 2
    GRAB_MODE_ASYNC = 1

    def __init__(self, owner: GlobalHotkey) -> None:
        self._owner = owner
        self._x11: ctypes.CDLL | None = None
        self._display: int | None = None
        self._notifier: QSocketNotifier | None = None
        self._keycode = 0

    def start(self) -> bool:
        library = ctypes.util.find_library("X11")
        if library is None:
            return False
        x11 = ctypes.cdll.LoadLibrary(library)
        x11.XOpenDisplay.restype = ctypes.c_void_p
        x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
        display = x11.XOpenDisplay(None)
        if not display:
            return False
        x11.XDefaultRootWindow.restype = ctypes.c_ulong
        x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
        x11.XKeysymToKeycode.restype = ctypes.c_uint
        x11.XKeysymToKeycode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        x11.XGrabKey.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_uint,
            ctypes.c_ulong,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
        ]
        x11.XConnectionNumber.restype = ctypes.c_int
        x11.XConnectionNumber.argtypes = [ctypes.c_void_p]
        x11.XPending.argtypes = [ctypes.c_void_p]
        x11.XPending.restype = ctypes.c_int
        x11.XNextEvent.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        x11.XSelectInput.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_long]

        root = x11.XDefaultRootWindow(display)
        keycode = int(x11.XKeysymToKeycode(display, self.KEY_V))
        if keycode == 0:
            x11.XCloseDisplay(display)
            return False
        for extra in (0, self.LOCK_MASK, self.MOD2_MASK, self.LOCK_MASK | self.MOD2_MASK):
            x11.XGrabKey(
                display,
                keycode,
                self.CONTROL_MASK | self.SHIFT_MASK | extra,
                root,
                True,
                self.GRAB_MODE_ASYNC,
                self.GRAB_MODE_ASYNC,
            )
        x11.XSelectInput(display, root, 1)
        fd = int(x11.XConnectionNumber(display))
        notifier = QSocketNotifier(fd, QSocketNotifier.Type.Read)
        notifier.activated.connect(self._read_events)
        self._x11 = x11
        self._display = display
        self._notifier = notifier
        self._keycode = keycode
        return True

    def stop(self) -> None:
        if self._notifier is not None:
            self._notifier.setEnabled(False)
            self._notifier = None
        if self._x11 is None or self._display is None:
            return
        root = self._x11.XDefaultRootWindow(self._display)
        if self._keycode:
            for extra in (0, self.LOCK_MASK, self.MOD2_MASK, self.LOCK_MASK | self.MOD2_MASK):
                self._x11.XUngrabKey(
                    self._display,
                    self._keycode,
                    self.CONTROL_MASK | self.SHIFT_MASK | extra,
                    root,
                )
        self._x11.XCloseDisplay(self._display)
        self._display = None
        self._x11 = None

    def _read_events(self) -> None:
        if self._x11 is None or self._display is None:
            return
        event = ctypes.create_string_buffer(192)
        while self._x11.XPending(self._display):
            self._x11.XNextEvent(self._display, event)
            event_type = ctypes.c_int.from_buffer(event).value
            if event_type == self.KEY_PRESS:
                self._owner._emit_activated()


class _PortalHotkey(_HotkeyBackend):
    PORTAL_SERVICE = "org.freedesktop.portal.Desktop"
    PORTAL_PATH = "/org/freedesktop/portal/desktop"
    SHORTCUTS_IFACE = "org.freedesktop.portal.GlobalShortcuts"
    REQUEST_IFACE = "org.freedesktop.portal.Request"

    def __init__(self, owner: GlobalHotkey) -> None:
        self._owner = owner
        self._bus = None
        self._session_handle = ""
        self._request_paths: list[str] = []

    def start(self) -> bool:
        from PySide6.QtDBus import QDBusConnection, QDBusInterface

        bus = QDBusConnection.sessionBus()
        if not bus.isConnected():
            return False
        iface = QDBusInterface(self.PORTAL_SERVICE, self.PORTAL_PATH, self.SHORTCUTS_IFACE, bus)
        if not iface.isValid():
            return False
        self._bus = bus
        token = f"clipnest{os.getpid()}"
        options = {
            "handle_token": token,
            "session_handle_token": f"{token}session",
        }
        reply = iface.call("CreateSession", options)
        if reply.type() != reply.MessageType.ReplyMessage or not reply.arguments():
            return False
        request_path = str(reply.arguments()[0])
        self._request_paths.append(request_path)
        bus.connect(
            self.PORTAL_SERVICE,
            request_path,
            self.REQUEST_IFACE,
            "Response",
            self._on_session_created,
        )
        bus.connect(
            self.PORTAL_SERVICE,
            self.PORTAL_PATH,
            self.SHORTCUTS_IFACE,
            "Activated",
            self._on_activated,
        )
        return True

    def stop(self) -> None:
        if self._bus is None:
            return
        if self._session_handle:
            from PySide6.QtDBus import QDBusInterface

            session = QDBusInterface(
                self.PORTAL_SERVICE,
                self._session_handle,
                "org.freedesktop.portal.Session",
                self._bus,
            )
            if session.isValid():
                session.call("Close")
        self._session_handle = ""
        self._bus = None

    def _on_session_created(self, response: int, results: dict) -> None:
        if int(response) != 0:
            LOGGER.info("Desktop portal declined the global shortcut session")
            return
        session_handle = str(results.get("session_handle", ""))
        if not session_handle:
            return
        self._session_handle = session_handle
        self._bind_shortcuts()

    def _bind_shortcuts(self) -> None:
        if self._bus is None or not self._session_handle:
            return
        from PySide6.QtDBus import QDBusInterface, QDBusObjectPath

        iface = QDBusInterface(
            self.PORTAL_SERVICE, self.PORTAL_PATH, self.SHORTCUTS_IFACE, self._bus
        )
        shortcuts = [
            (
                "show-clipnest",
                {
                    "description": "Show ClipNest",
                    "preferred_trigger": "CTRL+SHIFT+v",
                },
            )
        ]
        options = {"handle_token": f"clipnestbind{os.getpid()}"}
        reply = iface.call(
            "BindShortcuts",
            QDBusObjectPath(self._session_handle),
            shortcuts,
            "",
            options,
        )
        if reply.type() != reply.MessageType.ReplyMessage or not reply.arguments():
            LOGGER.info("Could not bind the ClipNest global shortcut through the desktop portal")
            return
        request_path = str(reply.arguments()[0])
        self._request_paths.append(request_path)
        self._bus.connect(
            self.PORTAL_SERVICE,
            request_path,
            self.REQUEST_IFACE,
            "Response",
            self._on_shortcuts_bound,
        )

    def _on_shortcuts_bound(self, response: int, _results: dict) -> None:
        if int(response) != 0:
            LOGGER.info("Desktop portal did not bind the ClipNest global shortcut")
            return
        self._owner.available = True

    def _on_activated(
        self, session_handle: str, shortcut_id: str, _timestamp: int, _options: dict
    ) -> None:
        if shortcut_id == "show-clipnest" and (
            not self._session_handle or str(session_handle) == self._session_handle
        ):
            self._owner._emit_activated()
