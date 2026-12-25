from __future__ import annotations

import logging
from typing import Callable, cast

from PySide6.QtCore import QBuffer, QIODevice, Qt
from PySide6.QtGui import QColor, QFontDatabase, QIcon, QImage, QPainter, QPen, QPixmap

from clipnest.paths import asset_path

LOGGER = logging.getLogger(__name__)
THUMBNAIL_WIDTH = 232
THUMBNAIL_HEIGHT = 144


def load_local_font() -> str | None:
    font_path = asset_path("Vazirmatn-Variable.ttf")
    if not font_path.is_file():
        LOGGER.warning("Local Vazirmatn font not found at %s", font_path)
        return None
    font_id = QFontDatabase.addApplicationFont(str(font_path))
    if font_id < 0:
        LOGGER.warning("Could not load local Vazirmatn font from %s", font_path)
        return None
    families = QFontDatabase.applicationFontFamilies(font_id)
    return families[0] if families else None


def encode_png(image: QImage) -> bytes:
    buffer = QBuffer()
    if not buffer.open(QIODevice.OpenModeFlag.WriteOnly):
        raise OSError("Could not open an in-memory image buffer")
    save_image = cast(Callable[[QIODevice, str], bool], image.save)
    if not save_image(buffer, "PNG"):
        raise ValueError("Could not encode the clipboard image")
    return bytes(buffer.data().data())


def encode_thumbnail(image: QImage) -> bytes:
    thumbnail = image.scaled(
        THUMBNAIL_WIDTH,
        THUMBNAIL_HEIGHT,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    return encode_png(thumbnail)


def create_app_icon() -> QIcon:
    icon_path = asset_path("Clipboard.webp")
    icon = QIcon(str(icon_path))
    if not icon.isNull():
        return icon
    LOGGER.warning(
        "Could not load application icon from %s; using the built-in fallback", icon_path
    )

    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#7668db"))
    painter.drawRoundedRect(3, 3, 58, 58, 18, 18)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(QColor("#ffffff"), 4))
    painter.drawRoundedRect(17, 15, 26, 18, 7, 7)
    painter.drawRoundedRect(21, 31, 26, 18, 7, 7)
    painter.end()
    return QIcon(pixmap)


def menu_icon(kind: str) -> QIcon:
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    if kind == "show":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#7668db"))
        painter.drawRoundedRect(4, 6, 24, 18, 5, 5)
        painter.setBrush(QColor("#ffffff"))
        painter.drawRoundedRect(8, 10, 16, 10, 3, 3)
    elif kind == "privacy":
        painter.setPen(QPen(QColor("#d7a15a"), 2.4))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(9, 14, 14, 11, 3, 3)
        painter.drawArc(11, 6, 10, 12, 0, 180 * 16)
    elif kind == "quit":
        painter.setPen(QPen(QColor("#e06b6b"), 2.6))
        painter.drawLine(9, 9, 23, 23)
        painter.drawLine(23, 9, 9, 23)
    else:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#7668db"))
        painter.drawEllipse(8, 8, 16, 16)
    painter.end()
    return QIcon(pixmap)
