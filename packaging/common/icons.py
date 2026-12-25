from __future__ import annotations

import struct
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, Qt
from PySide6.QtGui import QGuiApplication, QIcon, QImage

ROOT = Path(__file__).resolve().parents[2]
ICON_SIZES = (16, 24, 32, 48, 64, 128, 256)


def source_icon() -> Path:
    return ROOT / "src" / "clipnest" / "assets" / "Clipboard.webp"


def ensure_app() -> QGuiApplication:
    app = QGuiApplication.instance()
    if app is None:
        app = QGuiApplication([])
    return app


def export_pngs(destination: Path) -> dict[int, Path]:
    ensure_app()
    destination.mkdir(parents=True, exist_ok=True)
    icon = QIcon(str(source_icon()))
    written: dict[int, Path] = {}
    for size in ICON_SIZES:
        pixmap = icon.pixmap(size, size)
        path = destination / f"clipnest-{size}.png"
        if pixmap.isNull() or not pixmap.save(str(path), "PNG"):
            raise RuntimeError(f"Could not export {size}px ClipNest icon")
        written[size] = path
    master = destination / "clipnest.png"
    master.write_bytes(written[256].read_bytes())
    written[256] = master
    return written


def export_ico(destination: Path) -> Path:
    pngs = export_pngs(destination.parent / "png")
    images: list[tuple[int, bytes]] = []
    for size in (16, 24, 32, 48, 64, 128, 256):
        images.append((size, pngs[size].read_bytes() if size != 256 else pngs[256].read_bytes()))
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(_pngs_to_ico(images))
    return destination


def _pngs_to_ico(images: list[tuple[int, bytes]]) -> bytes:
    count = len(images)
    offset = 6 + (16 * count)
    entries = bytearray()
    payload = bytearray()
    for size, data in images:
        width = 0 if size >= 256 else size
        entries.extend(struct.pack("<BBBBHHII", width, width, 0, 0, 1, 32, len(data), offset))
        payload.extend(data)
        offset += len(data)
    header = struct.pack("<HHH", 0, 1, count)
    return header + entries + payload


def png_bytes(size: int = 256) -> bytes:
    ensure_app()
    image = QImage(str(source_icon()))
    if image.isNull():
        raise RuntimeError("Could not read Clipboard.webp")
    scaled = image.scaled(
        size,
        size,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    scaled.save(buffer, "PNG")
    return bytes(buffer.data().data())
