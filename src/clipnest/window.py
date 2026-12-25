from __future__ import annotations

import hashlib
import logging
import time
from pathlib import Path

from PySide6.QtCore import QMimeData, QSettings, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import (
    QAction,
    QClipboard,
    QImage,
    QKeySequence,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QPushButton,
    QScrollArea,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from clipnest.autostart import is_enabled as autostart_enabled
from clipnest.autostart import set_enabled as set_autostart_enabled
from clipnest.hotkey import HOTKEY_LABEL
from clipnest.media import create_app_icon, encode_png, encode_thumbnail, menu_icon
from clipnest.paths import APP_NAME
from clipnest.storage import Clip, ClipboardStore, decode_file_paths
from clipnest.styles import stylesheet_for
from clipnest.widgets import ClipCard, ask_app_confirmation

MAX_TEXT_CHARS = 1_000_000
MAX_IMAGE_BYTES = 12 * 1024 * 1024
MAX_IMAGE_PIXELS = 24_000_000
MAX_FILE_ITEMS = 100
PAGE_SIZE = 80
OWNED_CLIPBOARD_SECONDS = 1.5
SIDEBAR_RIGHT_ALIGNMENT = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute
LOGGER = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    showRequested = Signal()

    def __init__(self, store: ClipboardStore, hotkey_available: bool = False) -> None:
        super().__init__()
        self.store = store
        self.hotkey_available = hotkey_available
        self.settings = QSettings(APP_NAME, APP_NAME)
        saved_theme = self.settings.value("theme", "dark", type=str)
        self.theme: str = saved_theme if isinstance(saved_theme, str) else "dark"
        if self.theme not in ("dark", "light"):
            self.theme = "dark"
        self.clipboard = QApplication.clipboard()
        self.private_mode: bool = bool(self.settings.value("privacy_mode", False, type=bool))
        self.filter_pinned = False
        self.filter_kind: str | None = None
        self.selected_id: int | None = None
        self.display_limit = PAGE_SIZE
        self.cards: dict[int, ClipCard] = {}
        self._allow_close = False
        self._writing_clipboard = False
        self._owned_fingerprint: str | None = None
        self._owned_until = 0.0
        self._tray_available = QSystemTrayIcon.isSystemTrayAvailable()
        self.setWindowTitle(APP_NAME)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setWindowIcon(create_app_icon())
        self.setMinimumSize(780, 560)
        self.resize(1060, 720)

        self._build_interface()
        self._build_tray()
        self._connect_shortcuts()
        self.clipboard.changed.connect(self._on_clipboard_changed)
        self.refresh()

    def _build_interface(self) -> None:
        central = QWidget()
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        sidebar.setFixedWidth(238)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(19, 25, 19, 19)
        side_layout.setSpacing(12)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        logo = QLabel()
        logo.setObjectName("brandLogo")
        logo.setAutoFillBackground(False)
        logo.setPixmap(create_app_icon().pixmap(38, 38))
        brand_row.addWidget(logo)
        brand_text = QVBoxLayout()
        brand_text.setSpacing(0)
        brand_name = QLabel(APP_NAME)
        brand_name.setObjectName("brandName")
        brand_name.setAutoFillBackground(False)
        brand_name.setAlignment(SIDEBAR_RIGHT_ALIGNMENT | Qt.AlignmentFlag.AlignVCenter)
        brand_text.addWidget(brand_name)
        brand_tagline = QLabel("همیشه دمِ دست")
        brand_tagline.setObjectName("brandTagline")
        brand_tagline.setAutoFillBackground(False)
        brand_tagline.setAlignment(SIDEBAR_RIGHT_ALIGNMENT | Qt.AlignmentFlag.AlignVCenter)
        brand_tagline.setStyleSheet("font-size: 11px; background: transparent; border: none;")
        brand_text.addWidget(brand_tagline)
        brand_row.addLayout(brand_text)
        brand_row.addStretch(1)
        side_layout.addLayout(brand_row)
        side_layout.addSpacing(25)

        section = QLabel("کتابخانه")
        section.setObjectName("sectionLabel")
        section.setAlignment(SIDEBAR_RIGHT_ALIGNMENT | Qt.AlignmentFlag.AlignVCenter)
        side_layout.addWidget(section)

        self.all_button = QPushButton("◷   همهٔ موارد")
        self.all_button.setObjectName("navButton")
        self.all_button.setCheckable(True)
        self.all_button.setChecked(True)
        self.all_button.clicked.connect(lambda: self._set_scope(False))
        side_layout.addWidget(self.all_button)

        self.pinned_button = QPushButton("★   نشان‌شده‌ها")
        self.pinned_button.setObjectName("navButton")
        self.pinned_button.setCheckable(True)
        self.pinned_button.clicked.connect(lambda: self._set_scope(True))
        side_layout.addWidget(self.pinned_button)
        side_layout.addSpacing(13)

        privacy_heading = QLabel("حریم خصوصی")
        privacy_heading.setObjectName("sectionLabel")
        privacy_heading.setAlignment(SIDEBAR_RIGHT_ALIGNMENT | Qt.AlignmentFlag.AlignVCenter)
        side_layout.addWidget(privacy_heading)
        self.privacy_button = QPushButton()
        self.privacy_button.setObjectName("privacyButton")
        self.privacy_button.setCheckable(True)
        self.privacy_button.toggled.connect(self._set_private_mode)
        side_layout.addWidget(self.privacy_button)
        self.privacy_hint = QLabel()
        self.privacy_hint.setObjectName("muted")
        self.privacy_hint.setAlignment(SIDEBAR_RIGHT_ALIGNMENT | Qt.AlignmentFlag.AlignTop)
        self.privacy_hint.setWordWrap(True)
        self.privacy_hint.setStyleSheet("font-size: 11px; padding: 0 3px;")
        side_layout.addWidget(self.privacy_hint)
        self._update_privacy_ui()

        side_layout.addSpacing(16)
        shortcut_heading = QLabel("میان‌برها")
        shortcut_heading.setObjectName("sectionLabel")
        shortcut_heading.setAlignment(SIDEBAR_RIGHT_ALIGNMENT | Qt.AlignmentFlag.AlignVCenter)
        side_layout.addWidget(shortcut_heading)
        shortcut_lines = [
            "Ctrl+F  جست‌وجو",
            "Ctrl+Shift+P  حالت خصوصی",
            "Delete  حذف مورد انتخابی",
        ]
        if self.hotkey_available:
            shortcut_lines.append(f"{HOTKEY_LABEL}  نمایش پنجره")
        else:
            shortcut_lines.append("اجرای دوبارهٔ clipnest پنجره را نشان می‌دهد")
        shortcut_note = QLabel("\n".join(shortcut_lines))
        shortcut_note.setObjectName("muted")
        shortcut_note.setAlignment(SIDEBAR_RIGHT_ALIGNMENT | Qt.AlignmentFlag.AlignTop)
        shortcut_note.setWordWrap(True)
        shortcut_note.setStyleSheet("font-size: 11px; line-height: 1.5; padding: 2px 3px;")
        side_layout.addWidget(shortcut_note)

        side_layout.addSpacing(12)
        appearance_heading = QLabel("ظاهر")
        appearance_heading.setObjectName("sectionLabel")
        appearance_heading.setAlignment(SIDEBAR_RIGHT_ALIGNMENT | Qt.AlignmentFlag.AlignVCenter)
        side_layout.addWidget(appearance_heading)
        self.theme_button = QPushButton()
        self.theme_button.setObjectName("themeButton")
        self.theme_button.clicked.connect(self._toggle_theme)
        side_layout.addWidget(self.theme_button)
        self._update_theme_button()

        startup_heading = QLabel("شروع")
        startup_heading.setObjectName("sectionLabel")
        startup_heading.setAlignment(SIDEBAR_RIGHT_ALIGNMENT | Qt.AlignmentFlag.AlignVCenter)
        side_layout.addWidget(startup_heading)
        self.autostart_button = QPushButton()
        self.autostart_button.setObjectName("autostartButton")
        self.autostart_button.setCheckable(True)
        self.autostart_button.setChecked(autostart_enabled())
        self.autostart_button.toggled.connect(self._set_autostart)
        side_layout.addWidget(self.autostart_button)
        self._update_autostart_button()

        side_layout.addStretch(1)
        local_note = QLabel("●  ذخیره‌سازی محلی و خصوصی")
        local_note.setObjectName("muted")
        local_note.setAlignment(SIDEBAR_RIGHT_ALIGNMENT | Qt.AlignmentFlag.AlignVCenter)
        local_note.setStyleSheet("font-size: 10px; padding: 4px 2px;")
        side_layout.addWidget(local_note)

        content = QWidget()
        content.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(30, 25, 30, 18)
        content_layout.setSpacing(16)

        title_row = QHBoxLayout()
        title_column = QVBoxLayout()
        title_column.setSpacing(4)
        title = QLabel("تاریخچهٔ کلیپ‌بورد")
        title.setObjectName("pageTitle")
        title.setAlignment(SIDEBAR_RIGHT_ALIGNMENT | Qt.AlignmentFlag.AlignVCenter)
        subtitle = QLabel("متن‌ها، تصویرها و فایل‌هایی که کپی کرده‌ای، مرتب و قابل جست‌وجو")
        subtitle.setObjectName("muted")
        subtitle.setAlignment(SIDEBAR_RIGHT_ALIGNMENT | Qt.AlignmentFlag.AlignVCenter)
        title_column.addWidget(title)
        title_column.addWidget(subtitle)
        title_row.addLayout(title_column)
        title_row.addStretch(1)
        self.clear_button = QPushButton("پاک‌کردن تاریخچه")
        self.clear_button.clicked.connect(self._confirm_clear)
        title_row.addWidget(self.clear_button, alignment=Qt.AlignmentFlag.AlignTop)
        content_layout.addLayout(title_row)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("جست‌وجو در متن‌ها و مسیر فایل‌ها…")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setAccessibleName("جست‌وجو در تاریخچه کلیپ‌بورد")
        self.search_input.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)
        self.search_input.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        content_layout.addWidget(self.search_input)

        filter_row = QHBoxLayout()
        filter_row.setSpacing(6)
        self.filter_group = QButtonGroup(self)
        self.filter_group.setExclusive(True)
        self.filter_buttons: dict[str | None, QPushButton] = {}
        filter_labels = (
            (None, "همه"),
            ("text", "متن‌ها"),
            ("image", "تصویرها"),
            ("files", "فایل‌ها"),
        )
        for kind, label in filter_labels:
            button = QPushButton(label)
            button.setObjectName("filterButton")
            button.setCheckable(True)
            self.filter_group.addButton(button)
            self.filter_buttons[kind] = button
            if kind is None:
                button.setChecked(True)
            button.clicked.connect(
                lambda _checked=False, selected_kind=kind: self._set_kind_filter(selected_kind)
            )
            filter_row.addWidget(button)
        filter_row.addStretch(1)
        self.results_title = QLabel("موارد اخیر")
        self.results_title.setObjectName("resultsTitle")
        self.results_title.setAlignment(SIDEBAR_RIGHT_ALIGNMENT | Qt.AlignmentFlag.AlignVCenter)
        filter_row.addWidget(self.results_title)
        content_layout.addLayout(filter_row)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.list_content = QWidget()
        self.list_layout = QVBoxLayout(self.list_content)
        self.list_layout.setContentsMargins(2, 2, 10, 5)
        self.list_layout.setSpacing(10)
        self.scroll_area.setWidget(self.list_content)
        content_layout.addWidget(self.scroll_area, 1)

        footer = QHBoxLayout()
        self.status_chip = QFrame()
        self.status_chip.setObjectName("statusChip")
        self.status_chip.setProperty("kind", "info")
        status_layout = QHBoxLayout(self.status_chip)
        status_layout.setContentsMargins(10, 4, 12, 4)
        status_layout.setSpacing(6)
        self.status_icon = QLabel("●")
        self.status_icon.setObjectName("statusIcon")
        self.status_label = QLabel("در انتظار کلیپ‌بورد…")
        self.status_label.setObjectName("statusText")
        self.status_label.setAlignment(SIDEBAR_RIGHT_ALIGNMENT | Qt.AlignmentFlag.AlignVCenter)
        status_layout.addWidget(self.status_icon)
        status_layout.addWidget(self.status_label)
        self.count_label = QLabel()
        self.count_label.setObjectName("muted")
        self.count_label.setAlignment(SIDEBAR_RIGHT_ALIGNMENT | Qt.AlignmentFlag.AlignVCenter)
        footer.addWidget(self.status_chip)
        footer.addStretch(1)
        footer.addWidget(self.count_label)
        content_layout.addLayout(footer)

        root_layout.addWidget(sidebar)
        root_layout.addWidget(content, 1)
        self.setCentralWidget(central)

        self.search_timer = QTimer(self)
        self.search_timer.setSingleShot(True)
        self.search_timer.setInterval(140)
        self.search_timer.timeout.connect(self.refresh)
        self.search_input.textChanged.connect(self._queue_refresh)

        self.list_refresh_timer = QTimer(self)
        self.list_refresh_timer.setSingleShot(True)
        self.list_refresh_timer.setInterval(60)
        self.list_refresh_timer.timeout.connect(self.refresh)

    def _build_tray(self) -> None:
        self.tray_icon: QSystemTrayIcon | None = None
        self.tray_private_action: QAction | None = None
        if not self._tray_available:
            return

        tray_icon = QSystemTrayIcon(create_app_icon(), self)
        self.tray_icon = tray_icon
        tray_icon.setToolTip("clipnest — تاریخچهٔ کلیپ‌بورد")
        menu = QMenu(self)
        menu.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        menu.setMinimumWidth(220)
        show_action = QAction(menu_icon("show"), "نمایش ClipNest", self)
        show_action.setIconVisibleInMenu(True)
        show_action.triggered.connect(self._show_window)
        menu.addAction(show_action)

        private_action = QAction(menu_icon("privacy"), "حالت خصوصی", self)
        self.tray_private_action = private_action
        private_action.setCheckable(True)
        private_action.setChecked(self.private_mode)
        private_action.setIconVisibleInMenu(True)
        private_action.triggered.connect(self._set_private_mode)
        menu.addAction(private_action)
        menu.addSeparator()

        quit_action = QAction(menu_icon("quit"), "خروج", self)
        quit_action.setIconVisibleInMenu(True)
        quit_action.triggered.connect(self._quit_application)
        menu.addAction(quit_action)
        tray_icon.setContextMenu(menu)
        tray_icon.activated.connect(self._on_tray_activated)
        tray_icon.show()

    def _connect_shortcuts(self) -> None:
        find_shortcut = QShortcut(QKeySequence(QKeySequence.StandardKey.Find), self)
        find_shortcut.activated.connect(self._focus_search)

        privacy_shortcut = QShortcut(QKeySequence("Ctrl+Shift+P"), self)
        privacy_shortcut.activated.connect(self.privacy_button.toggle)

        delete_shortcut = QShortcut(QKeySequence("Delete"), self.list_content)
        delete_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        delete_shortcut.activated.connect(self._delete_selected_shortcut)

        escape_shortcut = QShortcut(QKeySequence("Escape"), self)
        escape_shortcut.activated.connect(self._clear_search)

    def _queue_refresh(self, _text: str) -> None:
        self.display_limit = PAGE_SIZE
        self.search_timer.start()

    def refresh(self) -> None:
        counts = self.store.counts()
        self.all_button.setText(f"◷   همهٔ موارد     {counts['total']}")
        self.pinned_button.setText(f"★   نشان‌شده‌ها     {counts['pinned']}")

        query = self.search_input.text().strip()
        clips = self.store.list_clips(
            query=query,
            pinned_only=self.filter_pinned,
            kind=self.filter_kind,
            limit=self.display_limit + 1,
            include_images=False,
            include_content=False,
            include_thumbnails=True,
        )
        has_more = len(clips) > self.display_limit
        clips = clips[: self.display_limit]
        self.results_title.setText("موارد نشان‌شده" if self.filter_pinned else "موارد اخیر")
        self._clear_list_widgets()
        self.cards.clear()

        if not clips:
            if query:
                empty_message = "جست‌وجویی نتیجه‌ای نداشت."
            elif self.filter_pinned:
                empty_message = "هنوز موردی را نشان‌دار نکرده‌ای."
            elif self.filter_kind == "text":
                empty_message = "هنوز متن کپی‌شده‌ای ثبت نشده است."
            elif self.filter_kind == "image":
                empty_message = "هنوز تصویری در تاریخچه ثبت نشده است."
            elif self.filter_kind == "files":
                empty_message = "هنوز فایلی در تاریخچه ثبت نشده است."
            else:
                empty_message = "هنوز موردی این‌جا نیست؛ چیزی کپی کن تا در تاریخچه‌ات ثبت شود."
            empty = QLabel(empty_message)
            empty.setObjectName("emptyState")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setMinimumHeight(170)
            self.list_layout.addWidget(empty)
            self.count_label.setText("۰ مورد")
            return

        for clip in clips:
            display_clip = self._clip_for_display(clip)
            if display_clip is None:
                continue
            card = ClipCard(display_clip, active=clip.id == self.selected_id)
            card.copyRequested.connect(self._copy_clip)
            card.pinRequested.connect(self._toggle_pin)
            card.deleteRequested.connect(self._delete_clip)
            card.selected.connect(self._select_clip)
            self.cards[clip.id] = card
            self.list_layout.addWidget(card)

        if has_more:
            more_button = QPushButton("نمایش موارد قدیمی‌تر")
            more_button.setToolTip("بارگذاری دستهٔ بعدی از تاریخچه")
            more_button.clicked.connect(self._load_more)
            self.list_layout.addWidget(more_button)
        self.list_layout.addStretch(1)

        shown = len(clips)
        self.count_label.setText(
            f"نمایش {shown} مورد" + (" · موارد بیشتری موجود است" if has_more else "")
        )

    def _clip_for_display(self, clip: Clip) -> Clip | None:
        if clip.kind != "image" or clip.thumbnail:
            return clip
        stored = self.store.get(clip.id)
        if stored is None:
            return None
        if stored.thumbnail:
            return stored
        if not stored.image_data:
            return stored
        image = QImage.fromData(stored.image_data)
        if image.isNull():
            return stored
        try:
            thumbnail = encode_thumbnail(image)
        except (OSError, ValueError):
            LOGGER.exception("Could not build a thumbnail for clip %s", clip.id)
            return stored
        self.store.set_thumbnail(stored.id, thumbnail)
        return Clip(
            id=stored.id,
            kind=stored.kind,
            content=stored.content,
            image_data=None,
            pinned=stored.pinned,
            created_at=stored.created_at,
            thumbnail=thumbnail,
        )

    def _clear_list_widgets(self) -> None:
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            if item is None:
                continue
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _set_scope(self, pinned: bool) -> None:
        self.filter_pinned = pinned
        self.all_button.setChecked(not pinned)
        self.pinned_button.setChecked(pinned)
        self.display_limit = PAGE_SIZE
        self.refresh()

    def _set_kind_filter(self, kind: str | None) -> None:
        button = self.filter_buttons.get(kind)
        if button is None:
            return
        self.filter_kind = kind
        button.setChecked(True)
        self.display_limit = PAGE_SIZE
        self.refresh()

    def _load_more(self) -> None:
        self.display_limit += PAGE_SIZE
        self.refresh()

    def _select_clip(self, clip_id: int) -> None:
        self.selected_id = clip_id
        for current_id, card in self.cards.items():
            card.set_active(current_id == clip_id)

    def _copy_clip(self, clip_id: int) -> None:
        clip = self.store.get(clip_id)
        if clip is None:
            return
        predicted = self._fingerprint_for_clip(clip)
        self._writing_clipboard = True
        self._mark_owned_clipboard(predicted)
        try:
            if clip.kind == "text":
                self.clipboard.setText(clip.content)
            elif clip.kind == "files":
                paths = decode_file_paths(clip.content)
                mime = QMimeData()
                mime.setUrls([QUrl.fromLocalFile(path) for path in paths])
                mime.setText("\n".join(paths))
                self.clipboard.setMimeData(mime)
            elif clip.image_data:
                image = QImage.fromData(clip.image_data)
                if image.isNull():
                    self._clear_owned_clipboard()
                    self._set_status("این تصویر قابل بازیابی نیست.")
                    return
                self.clipboard.setImage(image)
            mime = self.clipboard.mimeData()
            if mime is not None:
                actual = self._current_clipboard_fingerprint(mime)
                if actual:
                    self._mark_owned_clipboard(actual)
        finally:
            self._writing_clipboard = False
        self._set_status("مورد به کلیپ‌بورد کپی شد.", "success")

    def _toggle_pin(self, clip_id: int) -> None:
        pinned = self.store.toggle_pin(clip_id)
        if pinned is not None:
            if pinned:
                self._set_status("به نشان‌شده‌ها اضافه شد.", "pin")
            else:
                self._set_status("از نشان‌شده‌ها برداشته شد.", "unpin")
            self.refresh()

    def _delete_clip(self, clip_id: int) -> None:
        clip = self.store.get(clip_id)
        if clip is None:
            return
        if not self._confirm_delete():
            self._set_status("حذف انجام نشد.", "info")
            return
        if self.store.delete(clip_id):
            if self.selected_id == clip_id:
                self.selected_id = None
            self._set_status("مورد از تاریخچه حذف شد.", "delete")
            self.refresh()

    def _confirm_delete(self) -> bool:
        return ask_app_confirmation(
            self,
            "این مورد از فهرست کلیپ‌ها حذف شود؟ این کار قابل بازگشت نیست.",
        )

    def _delete_selected_shortcut(self) -> None:
        if isinstance(QApplication.focusWidget(), QLineEdit):
            return
        if self.selected_id is not None:
            self._delete_clip(self.selected_id)

    def _confirm_clear(self) -> None:
        counts = self.store.counts()
        if not counts["total"]:
            self._set_status("تاریخچه از قبل خالی است.")
            return
        confirmed = ask_app_confirmation(
            self,
            f"هر {counts['total']} مورد، از جمله موارد نشان‌شده، برای همیشه حذف شود؟",
        )
        if confirmed:
            self.store.clear()
            self.selected_id = None
            self._set_status("تاریخچه پاک شد.", "delete")
            self.refresh()

    def _toggle_theme(self) -> None:
        self.theme = "light" if self.theme == "dark" else "dark"
        self.settings.setValue("theme", self.theme)
        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.setStyleSheet(stylesheet_for(self.theme))
        self._update_theme_button()
        self._set_status("تم روشن فعال شد." if self.theme == "light" else "تم تیره فعال شد.")

    def _update_theme_button(self) -> None:
        if not hasattr(self, "theme_button"):
            return
        self.theme_button.setText(
            "☀   تغییر به حالت روشن" if self.theme == "dark" else "☾   تغییر به حالت تیره"
        )
        self.theme_button.setAccessibleName(self.theme_button.text())

    def _set_autostart(self, enabled: bool) -> None:
        try:
            set_autostart_enabled(enabled)
        except OSError:
            LOGGER.exception("Could not update ClipNest autostart")
            self.autostart_button.blockSignals(True)
            self.autostart_button.setChecked(autostart_enabled())
            self.autostart_button.blockSignals(False)
            self._update_autostart_button()
            self._set_status("تغییر شروع خودکار انجام نشد.")
            return
        self._update_autostart_button()
        self._set_status(
            "شروع خودکار با ورود به سیستم فعال شد."
            if enabled
            else "شروع خودکار خاموش شد."
        )

    def _update_autostart_button(self) -> None:
        if not hasattr(self, "autostart_button"):
            return
        enabled = self.autostart_button.isChecked()
        self.autostart_button.setText(
            "●   شروع با ورود به سیستم" if enabled else "○   شروع با ورود به سیستم"
        )
        self.autostart_button.setAccessibleName(self.autostart_button.text())

    def _set_private_mode(self, enabled: bool) -> None:
        self.private_mode = enabled
        self.settings.setValue("privacy_mode", enabled)
        self._update_privacy_ui()
        if self.tray_private_action is not None:
            self.tray_private_action.setChecked(enabled)
        self._set_status(
            "حالت خصوصی روشن است؛ کلیپ‌های جدید ثبت نمی‌شوند."
            if enabled
            else "ثبت تاریخچهٔ کلیپ‌بورد از سر گرفته شد."
        )

    def _update_privacy_ui(self) -> None:
        if not hasattr(self, "privacy_button"):
            return
        self.privacy_button.blockSignals(True)
        self.privacy_button.setChecked(self.private_mode)
        self.privacy_button.setText(
            "⏸   توقف ثبت کلیپ‌ها" if not self.private_mode else "●   حالت خصوصی روشن"
        )
        self.privacy_button.blockSignals(False)
        self.privacy_hint.setText(
            "محتوای جدید ذخیره نمی‌شود؛ تاریخچهٔ قبلی دست‌نخورده می‌ماند."
            if self.private_mode
            else "برای مکث موقت در ثبت کلیپ‌بورد روشنش کن."
        )

    @staticmethod
    def _extract_clipboard_image(mime: QMimeData, native_image: QImage) -> QImage | None:
        if not native_image.isNull():
            return native_image

        for mime_type in mime.formats():
            if not mime_type.lower().startswith("image/"):
                continue
            image_data = mime.data(mime_type).data()
            if not image_data or len(image_data) > MAX_IMAGE_BYTES:
                continue
            image = QImage.fromData(image_data)
            if not image.isNull():
                return image
        return None

    @staticmethod
    def _extract_local_files(mime: QMimeData) -> list[str]:
        if not mime.hasUrls():
            return []
        paths: list[str] = []
        for url in mime.urls():
            if not url.isLocalFile():
                continue
            local = url.toLocalFile()
            if local:
                paths.append(local)
            if len(paths) >= MAX_FILE_ITEMS:
                break
        return paths

    def _on_clipboard_changed(self, mode: QClipboard.Mode) -> None:
        if mode != QClipboard.Mode.Clipboard or self.private_mode:
            return
        mime = self.clipboard.mimeData()
        if mime is None:
            return

        fingerprint = self._current_clipboard_fingerprint(mime)
        if self._writing_clipboard or self._should_ignore_owned_clipboard(fingerprint):
            return

        try:
            files = self._extract_local_files(mime)
            if files:
                self.store.add_files(files)
            else:
                image = self._extract_clipboard_image(mime, self.clipboard.image())
                if image is not None:
                    if image.width() * image.height() > MAX_IMAGE_PIXELS:
                        self._set_status("این تصویر خیلی بزرگ است و برای ایمنی ذخیره نشد.")
                        return
                    image_data = encode_png(image)
                    if not image_data:
                        raise ValueError("Could not encode the clipboard image")
                    if len(image_data) > MAX_IMAGE_BYTES:
                        self._set_status("حجم تصویر از حد مجاز بیشتر است و ذخیره نشد.")
                        return
                    self.store.add_image(image_data, encode_thumbnail(image))
                elif mime.hasText():
                    text = mime.text()
                    if not text or not text.strip():
                        return
                    if len(text) > MAX_TEXT_CHARS:
                        self._set_status("این متن خیلی بلند است و برای ایمنی ذخیره نشد.")
                        return
                    self.store.add_text(text)
                else:
                    return
        except Exception:
            LOGGER.exception("Could not store clipboard content")
            self._set_status("ذخیرهٔ این کلیپ انجام نشد؛ جزئیات در گزارش برنامه ثبت شد.")
            return

        self._set_status("کلیپ جدید ذخیره شد.")
        self.list_refresh_timer.start()

    def _current_clipboard_fingerprint(self, mime: QMimeData) -> str | None:
        files = self._extract_local_files(mime)
        if files:
            return _fingerprint("files", "\0".join(files).encode("utf-8"))
        image = self._extract_clipboard_image(mime, self.clipboard.image())
        if image is not None:
            try:
                return _fingerprint("image", encode_png(image))
            except (OSError, ValueError):
                return None
        if mime.hasText():
            text = mime.text()
            if text:
                return _fingerprint("text", text.encode("utf-8"))
        return None

    def _fingerprint_for_clip(self, clip: Clip) -> str | None:
        if clip.kind == "text":
            return _fingerprint("text", clip.content.encode("utf-8"))
        if clip.kind == "files":
            paths = decode_file_paths(clip.content)
            return _fingerprint("files", "\0".join(paths).encode("utf-8"))
        if clip.kind == "image" and clip.image_data:
            image = QImage.fromData(clip.image_data)
            if image.isNull():
                return None
            try:
                return _fingerprint("image", encode_png(image))
            except (OSError, ValueError):
                return None
        return None

    def _mark_owned_clipboard(self, fingerprint: str | None) -> None:
        self._owned_fingerprint = fingerprint
        self._owned_until = time.monotonic() + OWNED_CLIPBOARD_SECONDS

    def _clear_owned_clipboard(self) -> None:
        self._owned_fingerprint = None
        self._owned_until = 0.0

    def _should_ignore_owned_clipboard(self, fingerprint: str | None) -> bool:
        if (
            fingerprint
            and self._owned_fingerprint
            and fingerprint == self._owned_fingerprint
            and time.monotonic() <= self._owned_until
        ):
            self._clear_owned_clipboard()
            return True
        if time.monotonic() > self._owned_until:
            self._clear_owned_clipboard()
        return False

    def _focus_search(self) -> None:
        self.search_input.setFocus()
        self.search_input.selectAll()

    def _clear_search(self) -> None:
        if self.search_input.hasFocus() and self.search_input.text():
            self.search_input.clear()

    def _set_status(self, message: str, kind: str = "info") -> None:
        icons = {
            "info": "●",
            "success": "✓",
            "pin": "★",
            "unpin": "☆",
            "delete": "×",
            "warning": "!",
        }
        self.status_label.setText(message)
        self.status_icon.setText(icons.get(kind, "●"))
        self.status_chip.setProperty("kind", kind)
        self.status_chip.style().unpolish(self.status_chip)
        self.status_chip.style().polish(self.status_chip)
        self.status_chip.update()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self._show_window()

    def _show_window(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _quit_application(self) -> None:
        self._allow_close = True
        if self.tray_icon is not None:
            self.tray_icon.hide()
        self.close()
        QApplication.quit()

    def closeEvent(self, event) -> None:
        if self._tray_available and not self._allow_close:
            self.hide()
            event.ignore()
            return
        event.accept()


def _fingerprint(kind: str, raw: bytes) -> str:
    return hashlib.sha256(kind.encode("ascii") + b"\0" + raw).hexdigest()
