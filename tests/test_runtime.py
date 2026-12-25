from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from typing import ClassVar
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtNetwork import QLocalServer
from PySide6.QtWidgets import QApplication

from clipnest.autostart import desktop_entry, is_enabled, set_enabled
from clipnest.desktop import install_desktop_integration
from clipnest.hotkey import GlobalHotkey
from clipnest.instance import SingleInstance, server_name_for


class RuntimeSupportTests(unittest.TestCase):
    app: ClassVar[QApplication]
    temp_dir: tempfile.TemporaryDirectory[str]

    @classmethod
    def setUpClass(cls) -> None:
        instance = QApplication.instance()
        cls.app = instance if isinstance(instance, QApplication) else QApplication([])

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()

    def tearDown(self) -> None:
        QLocalServer.removeServer(server_name_for(Path(self.temp_dir.name)))
        self.app.processEvents()
        self.temp_dir.cleanup()

    def test_second_instance_notifies_the_first_instead_of_starting(self) -> None:
        first = SingleInstance(Path(self.temp_dir.name))
        self.assertTrue(first.acquire_or_notify())
        shown: list[bool] = []
        first.showRequested.connect(lambda: shown.append(True))

        second = SingleInstance(Path(self.temp_dir.name))
        self.assertFalse(second.acquire_or_notify())
        for _ in range(20):
            self.app.processEvents()
            if shown:
                break

        self.assertEqual(shown, [True])
        first.release()
        self.app.processEvents()

    def test_offscreen_session_does_not_register_a_global_hotkey(self) -> None:
        hotkey = GlobalHotkey()
        self.assertFalse(hotkey.start())
        self.assertFalse(hotkey.available)
        hotkey.stop()

    def test_linux_autostart_file_can_be_enabled_and_removed(self) -> None:
        if os.name == "nt":
            self.skipTest("Windows autostart uses the registry")
        config_home = Path(self.temp_dir.name) / "config"
        with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(config_home)}, clear=False):
            self.assertFalse(is_enabled())
            set_enabled(True)
            self.assertTrue(is_enabled())
            desktop = (config_home / "autostart" / "clipnest.desktop").read_text(encoding="utf-8")
            self.assertIn("Exec=", desktop)
            self.assertIn("X-GNOME-Autostart-enabled=true", desktop)
            set_enabled(False)
            self.assertFalse(is_enabled())

    def test_desktop_entry_launches_clipnest(self) -> None:
        entry = desktop_entry()
        self.assertIn("[Desktop Entry]", entry)
        self.assertIn("Name=ClipNest", entry)
        self.assertIn("Exec=", entry)

    def test_linux_launcher_installs_app_icon_and_desktop_file(self) -> None:
        if os.name == "nt":
            self.skipTest("desktop launchers are installed on Linux")
        data_home = Path(self.temp_dir.name) / "share"
        with patch.dict(os.environ, {"XDG_DATA_HOME": str(data_home)}, clear=False):
            installed = install_desktop_integration(force=True)
        self.assertIsNotNone(installed)
        desktop = data_home / "applications" / "clipnest.desktop"
        icon = data_home / "icons" / "hicolor" / "256x256" / "apps" / "clipnest.png"
        self.assertTrue(desktop.is_file())
        self.assertTrue(icon.is_file())
        contents = desktop.read_text(encoding="utf-8")
        self.assertIn("Name=ClipNest", contents)
        self.assertIn("Icon=", contents)
        self.assertIn("clipnest.png", contents)


if __name__ == "__main__":
    unittest.main()
