from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def app_version() -> str:
    init_py = (ROOT / "src" / "clipnest" / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r'__version__\s*=\s*"([^"]+)"', init_py)
    if match is None:
        raise RuntimeError("Could not read ClipNest version")
    return match.group(1)
