from __future__ import annotations

import os
import shlex
import sys
from pathlib import Path

from clipnest.paths import APP_NAME, asset_path

AUTOSTART_FILENAME = "clipnest.desktop"
WINDOWS_RUN_VALUE = "ClipNest"
MACOS_AGENT_NAME = "com.clipnest.ClipNest.plist"


def launch_command() -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable]
    executable = Path(sys.executable)
    candidate = executable.with_name("clipnest.exe" if os.name == "nt" else "clipnest")
    if candidate.is_file():
        return [str(candidate)]
    return [sys.executable, "-m", "clipnest"]


def is_enabled() -> bool:
    if sys.platform == "win32":
        return _windows_is_enabled()
    return autostart_path().is_file()


def set_enabled(enabled: bool) -> None:
    if sys.platform == "win32":
        _set_windows_enabled(enabled)
        return
    path = autostart_path()
    if not enabled:
        if path.exists():
            path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_autostart_contents(), encoding="utf-8")
    if os.name != "nt":
        path.chmod(0o644)


def autostart_path() -> Path:
    if sys.platform == "win32":
        return (
            Path.home()
            / "AppData"
            / "Roaming"
            / "Microsoft"
            / "Windows"
            / "Start Menu"
            / "Programs"
            / "Startup"
            / "ClipNest.cmd"
        )
    if sys.platform == "darwin":
        return Path.home() / "Library" / "LaunchAgents" / MACOS_AGENT_NAME
    config_home = os.environ.get("XDG_CONFIG_HOME")
    base = Path(config_home).expanduser() if config_home else Path.home() / ".config"
    if not base.is_absolute():
        base = Path.home() / ".config"
    return base / "autostart" / AUTOSTART_FILENAME


def desktop_entry(*, autostart: bool = False) -> str:
    command = _quoted_command(launch_command())
    icon = asset_path("Clipboard.webp")
    lines = [
        "[Desktop Entry]",
        "Type=Application",
        f"Name={APP_NAME}",
        "Comment=Local clipboard history",
        f"Exec={command}",
        f"Icon={icon}",
        "Terminal=false",
        "Categories=Utility;",
        "StartupNotify=false",
    ]
    if autostart:
        lines.append("X-GNOME-Autostart-enabled=true")
    lines.append("")
    return "\n".join(lines)


def _autostart_contents() -> str:
    if sys.platform == "darwin":
        arguments = "".join(
            f"        <string>{_xml_escape(part)}</string>\n" for part in launch_command()
        )
        return (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
            '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
            '<plist version="1.0">\n'
            "<dict>\n"
            "    <key>Label</key>\n"
            "    <string>com.clipnest.ClipNest</string>\n"
            "    <key>ProgramArguments</key>\n"
            "    <array>\n"
            f"{arguments}"
            "    </array>\n"
            "    <key>RunAtLoad</key>\n"
            "    <true/>\n"
            "</dict>\n"
            "</plist>\n"
        )
    return desktop_entry(autostart=True)


def _windows_is_enabled() -> bool:
    import winreg

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ) as key:
            winreg.QueryValueEx(key, WINDOWS_RUN_VALUE)
            return True
    except FileNotFoundError:
        return False


def _set_windows_enabled(enabled: bool) -> None:
    import winreg

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(
                key, WINDOWS_RUN_VALUE, 0, winreg.REG_SZ, _quoted_command(launch_command())
            )
        else:
            try:
                winreg.DeleteValue(key, WINDOWS_RUN_VALUE)
            except FileNotFoundError:
                return


def _quoted_command(command: list[str]) -> str:
    if os.name == "nt":
        return " ".join(f'"{part}"' if " " in part else part for part in command)
    return " ".join(shlex.quote(part) for part in command)


def _xml_escape(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
