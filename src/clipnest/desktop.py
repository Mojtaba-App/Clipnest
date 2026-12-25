from __future__ import annotations

import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PySide6.QtGui import QIcon

from clipnest.autostart import launch_command, _quoted_command
from clipnest.media import create_app_icon
from clipnest.paths import APP_NAME

LOGGER = logging.getLogger(__name__)
DESKTOP_FILENAME = "clipnest.desktop"
ICON_SIZES = (16, 24, 32, 48, 64, 128, 256)


def data_home() -> Path:
    configured = os.environ.get("XDG_DATA_HOME")
    base = Path(configured).expanduser() if configured else Path.home() / ".local" / "share"
    if not base.is_absolute():
        base = Path.home() / ".local" / "share"
    return base


def install_desktop_integration(*, force: bool = False) -> Path | None:
    if sys.platform != "linux":
        return None
    if not force and os.environ.get("QT_QPA_PLATFORM") == "offscreen":
        return None

    applications = data_home() / "applications"
    applications.mkdir(parents=True, exist_ok=True)
    icon_root = data_home() / "icons" / "hicolor"
    icon_path = _install_icons(icon_root)
    desktop_path = applications / DESKTOP_FILENAME
    desktop_path.write_text(_launcher_entry(icon_path), encoding="utf-8")
    desktop_path.chmod(0o644)
    _refresh_desktop_caches(applications, icon_root)
    return desktop_path


def _install_icons(icon_root: Path) -> Path:
    icon = create_app_icon()
    installed: Path | None = None
    for size in ICON_SIZES:
        destination = icon_root / f"{size}x{size}" / "apps" / "clipnest.png"
        destination.parent.mkdir(parents=True, exist_ok=True)
        pixmap = icon.pixmap(size, size)
        if pixmap.isNull() or not pixmap.save(str(destination), "PNG"):
            LOGGER.warning("Could not write ClipNest icon at %s", destination)
            continue
        destination.chmod(0o644)
        installed = destination
    if installed is None:
        from clipnest.paths import asset_path

        fallback = asset_path("Clipboard.webp")
        return fallback
    scalable = icon_root / "256x256" / "apps" / "clipnest.png"
    return scalable if scalable.is_file() else installed


def _launcher_entry(icon_path: Path) -> str:
    command = _quoted_command(launch_command())
    return "\n".join(
        [
            "[Desktop Entry]",
            "Version=1.0",
            "Type=Application",
            f"Name={APP_NAME}",
            "Name[fa]=ClipNest",
            "Comment=Local clipboard history",
            "Comment[fa]=تاریخچهٔ کلیپ‌بورد",
            f"Exec={command}",
            f"Icon={icon_path}",
            "Terminal=false",
            "Categories=Utility;Qt;",
            "StartupNotify=false",
            "StartupWMClass=clipnest",
            "",
        ]
    )


def _refresh_desktop_caches(applications: Path, icon_root: Path) -> None:
    commands = []
    desktop_db = shutil.which("update-desktop-database")
    if desktop_db:
        commands.append([desktop_db, str(applications)])
    icon_cache = shutil.which("gtk-update-icon-cache")
    if icon_cache and icon_root.is_dir():
        commands.append([icon_cache, "-f", "-t", str(icon_root)])
    for command in commands:
        try:
            subprocess.run(command, check=False, capture_output=True, timeout=8)
        except (OSError, subprocess.TimeoutExpired):
            LOGGER.info("Could not refresh desktop cache with %s", command[0])


def launcher_icon() -> QIcon:
    return create_app_icon()
