from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "ClipNest"
APP_DISPLAY_NAME = "clipnest"


def asset_path(name: str) -> Path:
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        return Path(bundle) / "clipnest" / "assets" / name
    return Path(__file__).resolve().parent / "assets" / name


def data_directory() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        configured = os.environ.get("XDG_DATA_HOME")
        base = Path(configured).expanduser() if configured else Path.home() / ".local" / "share"
        if not base.is_absolute():
            base = Path.home() / ".local" / "share"
    return base / APP_NAME
