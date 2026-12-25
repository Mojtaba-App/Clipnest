from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "packaging" / ".build"
SPEC = Path(__file__).with_name("clipnest.spec")


def freeze() -> Path:
    dist = BUILD / "frozen"
    work = BUILD / "pyinstaller"
    if dist.exists():
        shutil.rmtree(dist)
    if work.exists():
        shutil.rmtree(work)
    dist.mkdir(parents=True, exist_ok=True)
    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--distpath",
        str(dist),
        "--workpath",
        str(work),
        str(SPEC),
    ]
    subprocess.run(command, check=True, cwd=ROOT)
    frozen = dist / "clipnest"
    binary = frozen / ("clipnest.exe" if sys.platform == "win32" else "clipnest")
    if not binary.exists():
        raise RuntimeError(f"Frozen ClipNest binary was not created at {binary}")
    return frozen
