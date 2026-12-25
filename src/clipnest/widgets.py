from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from clipnest.paths import APP_NAME
from clipnest.storage import Clip, decode_file_paths

KIND_LABELS = {"text": "متن", "image": "تصویر", "files": "فایل"}


class ClipCard(QFrame):
    copyRequested = Signal(int)
    pinRequested = Signal(int)
    deleteRequested = Signal(int)
    selected = Signal(int)

    def __init__(self, clip: Clip, active: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.clip = Clip(
            id=clip.id,
            kind=clip.kind,
            content=clip.content,
            image_data=None,
            pinned=clip.pinned,
            created_at=clip.created_at,
            thumbnail=None,
        )
        clip_id = clip.id
        self.setObjectName("clipCard")
        self.setProperty("active", active)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 13, 15, 13)
        layout.setSpacing(9)

        header = QHBoxLayout()
        header.setSpacing(8)
        type_badge = QLabel(KIND_LABELS.get(clip.kind, clip.kind))
        type_badge.setObjectName("typeBadge")
        header.addWidget(type_badge)

        timestamp = datetime.fromtimestamp(clip.created_at / 1000).strftime("%Y-%m-%d  %H:%M")
        time_label = QLabel(timestamp)
        time_label.setObjectName("muted")
        time_label.setStyleSheet("font-size: 11px;")
        header.addWidget(time_label)
        header.addStretch(1)

        self.pin_button = QPushButton("★" if clip.pinned else "☆")
        self.pin_button.setObjectName("iconButton")
        self.pin_button.setToolTip("برداشتن از نشان‌شده‌ها" if clip.pinned else "سنجاق‌کردن")
        self.pin_button.setAccessibleName(self.pin_button.toolTip())
        self.pin_button.clicked.connect(lambda: self.pinRequested.emit(clip_id))
        header.addWidget(self.pin_button)

        delete_button = QPushButton("×")
        delete_button.setObjectName("deleteButton")
        delete_button.setToolTip("حذف این مورد")
        delete_button.setAccessibleName("حذف این مورد")
        delete_button.clicked.connect(lambda: self.deleteRequested.emit(clip_id))
        header.addWidget(delete_button)

        copy_button = QPushButton("کپی")
        copy_button.setObjectName("primaryButton")
        copy_button.setToolTip("بازگرداندن به کلیپ‌بورد")
        copy_button.clicked.connect(lambda: self.copyRequested.emit(clip_id))
        header.addWidget(copy_button)
        layout.addLayout(header)

        preview = QLabel()
        preview.setObjectName("clipPreview")
        preview.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        preview.setWordWrap(True)
        preview.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignTop
        )
        preview.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        if clip.kind == "image":
            self._set_image_preview(preview, clip)
        elif clip.kind == "files":
            preview.setText(_files_preview(clip.content))
            preview.setMaximumHeight(72)
        else:
            text = clip.content.replace("\r\n", "\n").replace("\r", "\n").strip()
            if not text:
                text = "متن خالی"
            elif len(text) > 280:
                text = text[:280].rstrip() + "…"
            preview.setText(text)
            preview.setMaximumHeight(58)
        layout.addWidget(preview)

    def set_active(self, active: bool) -> None:
        self.setProperty("active", active)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            self.selected.emit(self.clip.id)
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.copyRequested.emit(self.clip.id)
        super().mouseDoubleClickEvent(event)

    @staticmethod
    def _set_image_preview(preview: QLabel, clip: Clip) -> None:
        payload = clip.thumbnail or clip.image_data
        if payload:
            image = QImage.fromData(payload)
            if not image.isNull():
                thumbnail = image.scaled(
                    116,
                    72,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                preview.setPixmap(QPixmap.fromImage(thumbnail))
                preview.setAccessibleName("پیش‌نمایش تصویر")
                return
        preview.setText("پیش‌نمایش تصویر در دسترس نیست")


class AppMessageDialog(QDialog):
    def __init__(
        self,
        message: str,
        *,
        confirm_text: str = "تأیید",
        cancel_text: str | None = "انصراف",
        danger: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("appMessageDialog")
        self.setWindowTitle(APP_NAME)
        self.setModal(True)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.setMinimumWidth(380)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(14)

        app_name = QLabel(APP_NAME)
        app_name.setObjectName("dialogAppName")
        app_name.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        app_name.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(app_name)

        body = QLabel(message)
        body.setWordWrap(True)
        body.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        body.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignTop
        )
        layout.addWidget(body)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        if cancel_text:
            cancel_button = QPushButton(cancel_text)
            cancel_button.clicked.connect(self.reject)
            buttons.addWidget(cancel_button)
        confirm_button = QPushButton(confirm_text)
        if danger:
            confirm_button.setObjectName("dangerButton")
        else:
            confirm_button.setObjectName("primaryButton")
        confirm_button.clicked.connect(self.accept)
        buttons.addWidget(confirm_button)
        layout.addLayout(buttons)


def ask_app_confirmation(
    parent: QWidget | None,
    message: str,
    *,
    confirm_text: str = "حذف",
) -> bool:
    dialog = AppMessageDialog(
        message,
        confirm_text=confirm_text,
        cancel_text="انصراف",
        danger=True,
        parent=parent,
    )
    return dialog.exec() == QDialog.DialogCode.Accepted


def show_app_message(parent: QWidget | None, message: str) -> None:
    dialog = AppMessageDialog(
        message,
        confirm_text="باشه",
        cancel_text=None,
        danger=False,
        parent=parent,
    )
    dialog.exec()


def _files_preview(content: str) -> str:
    paths = decode_file_paths(content)
    if not paths:
        return "فهرست فایل خالی است"
    names = [path.rstrip("/\\").split("/")[-1].split("\\")[-1] or path for path in paths[:4]]
    preview = "\n".join(names)
    extra = len(paths) - len(names)
    if extra > 0:
        preview += f"\nو {extra} مورد دیگر"
    return preview
