from __future__ import annotations

import logging
import os
import sqlite3
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PySide6.QtGui import QFont, QGuiApplication
from PySide6.QtWidgets import QApplication

from clipnest.desktop import install_desktop_integration
from clipnest.hotkey import GlobalHotkey
from clipnest.i18n import saved_language, set_language, t
from clipnest.instance import SingleInstance
from clipnest.media import create_app_icon, encode_png, load_local_font
from clipnest.paths import APP_NAME, data_directory
from clipnest.storage import ClipboardStore
from clipnest.styles import stylesheet_for
from clipnest.widgets import show_app_message
from clipnest.window import MainWindow

LOGGER = logging.getLogger(__name__)

__all__ = ["MainWindow", "encode_png", "main"]


def configure_logging(directory: Path) -> None:
    try:
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        if os.name != "nt":
            directory.chmod(0o700)
        log_path = directory / "clipnest.log"
        handler = RotatingFileHandler(
            log_path,
            maxBytes=1_000_000,
            backupCount=2,
            encoding="utf-8",
        )
        if os.name != "nt":
            log_path.chmod(0o600)
    except OSError:
        handler = logging.StreamHandler()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[handler],
    )


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setOrganizationName(APP_NAME)
    language = set_language(saved_language())
    app.setStyle("Fusion")
    app.setWindowIcon(create_app_icon())
    QGuiApplication.setDesktopFileName("clipnest")
    try:
        install_desktop_integration()
    except OSError:
        LOGGER.exception("Could not install the ClipNest desktop launcher")

    data_dir = data_directory()
    configure_logging(data_dir)
    instance = SingleInstance(data_dir)
    if not instance.acquire_or_notify():
        return 0

    settings_theme = _saved_theme()
    font_family = load_local_font()
    if font_family:
        app.setFont(QFont(font_family, 10))
    app.setStyleSheet(stylesheet_for(settings_theme, language))

    database_path = data_dir / "history.sqlite3"
    try:
        store = ClipboardStore(database_path)
    except (OSError, sqlite3.Error) as error:
        instance.release()
        show_app_message(None, t("db_open_failed", error=error))
        return 1

    hotkey = GlobalHotkey()
    hotkey_available = hotkey.start()
    window = MainWindow(store, hotkey_available=hotkey_available)
    instance.showRequested.connect(window._show_window)
    hotkey.activated.connect(window._show_window)
    app.aboutToQuit.connect(store.close)
    app.aboutToQuit.connect(hotkey.stop)
    app.aboutToQuit.connect(instance.release)
    window.show()
    return app.exec()


def _saved_theme() -> str:
    from PySide6.QtCore import QSettings

    settings = QSettings(APP_NAME, APP_NAME)
    theme = settings.value("theme", "dark", type=str)
    if theme not in ("dark", "light"):
        return "dark"
    return theme if isinstance(theme, str) else "dark"


if __name__ == "__main__":
    raise SystemExit(main())
