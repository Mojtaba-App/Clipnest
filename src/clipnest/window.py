from __future__ import annotations

import hashlib
import logging
import time

from PySide6.QtCore import QMimeData, QSettings, QSize, Qt, QTimer, QUrl, Signal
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
from clipnest.i18n import (
    format_number,
    layout_direction,
    saved_language,
    set_language,
    t,
    text_alignment,
)
from clipnest.media import create_app_icon, encode_png, encode_thumbnail, flag_icon, menu_icon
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
        self.language = set_language(saved_language(self.settings))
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
        self.setLayoutDirection(layout_direction())
        self.setWindowIcon(create_app_icon())
        self.setMinimumSize(780, 560)
        self.resize(1060, 720)

        self._build_interface()
        self._build_tray()
        self._connect_shortcuts()
        self.clipboard.changed.connect(self._on_clipboard_changed)
        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.setStyleSheet(stylesheet_for(self.theme, self.language))
        self.refresh()

    def _build_interface(self) -> None:
        central = QWidget()
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        self.sidebar = sidebar
        sidebar.setLayoutDirection(layout_direction())
        sidebar.setFixedWidth(238)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(19, 12, 19, 19)
        side_layout.setSpacing(12)

        self.language_bar = QWidget()
        self.language_bar.setObjectName("languageBar")
        self.language_bar.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        language_row = QHBoxLayout(self.language_bar)
        language_row.setContentsMargins(0, 0, 0, 0)
        language_row.setSpacing(4)
        self.language_group = QButtonGroup(self)
        self.language_group.setExclusive(True)
        self.flag_fa_button = self._make_flag_button("fa")
        self.flag_en_button = self._make_flag_button("en")
        language_row.addWidget(self.flag_fa_button)
        language_row.addWidget(self.flag_en_button)
        side_layout.addWidget(self.language_bar, alignment=Qt.AlignmentFlag.AlignHCenter)
        side_layout.addSpacing(14)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        self.brand_logo = QLabel()
        self.brand_logo.setObjectName("brandLogo")
        self.brand_logo.setAutoFillBackground(False)
        self.brand_logo.setPixmap(create_app_icon().pixmap(38, 38))
        brand_row.addWidget(self.brand_logo)
        brand_text = QVBoxLayout()
        brand_text.setSpacing(0)
        self.brand_name = QLabel(APP_NAME)
        self.brand_name.setObjectName("brandName")
        self.brand_name.setAutoFillBackground(False)
        self.brand_name.setAlignment(text_alignment())
        brand_text.addWidget(self.brand_name)
        self.brand_tagline = QLabel(t("brand_tagline"))
        self.brand_tagline.setObjectName("brandTagline")
        self.brand_tagline.setAutoFillBackground(False)
        self.brand_tagline.setAlignment(text_alignment())
        self.brand_tagline.setStyleSheet("font-size: 11px; background: transparent; border: none;")
        brand_text.addWidget(self.brand_tagline)
        brand_row.addLayout(brand_text)
        brand_row.addStretch(1)
        side_layout.addLayout(brand_row)
        side_layout.addSpacing(25)

        self.library_heading = QLabel(t("section_library"))
        self.library_heading.setObjectName("sectionLabel")
        self.library_heading.setAlignment(text_alignment())
        side_layout.addWidget(self.library_heading)

        self.all_button = QPushButton(t("nav_all"))
        self.all_button.setObjectName("navButton")
        self.all_button.setCheckable(True)
        self.all_button.setChecked(True)
        self.all_button.clicked.connect(lambda: self._set_scope(False))
        side_layout.addWidget(self.all_button)

        self.pinned_button = QPushButton(t("nav_pinned"))
        self.pinned_button.setObjectName("navButton")
        self.pinned_button.setCheckable(True)
        self.pinned_button.clicked.connect(lambda: self._set_scope(True))
        side_layout.addWidget(self.pinned_button)
        side_layout.addSpacing(13)

        self.privacy_heading = QLabel(t("section_privacy"))
        self.privacy_heading.setObjectName("sectionLabel")
        self.privacy_heading.setAlignment(text_alignment())
        side_layout.addWidget(self.privacy_heading)
        self.privacy_button = QPushButton()
        self.privacy_button.setObjectName("privacyButton")
        self.privacy_button.setCheckable(True)
        self.privacy_button.toggled.connect(self._set_private_mode)
        side_layout.addWidget(self.privacy_button)
        self.privacy_hint = QLabel()
        self.privacy_hint.setObjectName("muted")
        self.privacy_hint.setAlignment(text_alignment() | Qt.AlignmentFlag.AlignTop)
        self.privacy_hint.setWordWrap(True)
        self.privacy_hint.setStyleSheet("font-size: 11px; padding: 0 3px;")
        side_layout.addWidget(self.privacy_hint)
        self._update_privacy_ui()

        side_layout.addSpacing(16)
        self.shortcut_heading = QLabel(t("section_shortcuts"))
        self.shortcut_heading.setObjectName("sectionLabel")
        self.shortcut_heading.setAlignment(text_alignment())
        side_layout.addWidget(self.shortcut_heading)
        self.shortcut_note = QLabel(self._shortcut_text())
        self.shortcut_note.setObjectName("muted")
        self.shortcut_note.setAlignment(text_alignment() | Qt.AlignmentFlag.AlignTop)
        self.shortcut_note.setWordWrap(True)
        self.shortcut_note.setStyleSheet("font-size: 11px; line-height: 1.5; padding: 2px 3px;")
        side_layout.addWidget(self.shortcut_note)

        side_layout.addSpacing(12)
        self.appearance_heading = QLabel(t("section_appearance"))
        self.appearance_heading.setObjectName("sectionLabel")
        self.appearance_heading.setAlignment(text_alignment())
        side_layout.addWidget(self.appearance_heading)
        self.theme_button = QPushButton()
        self.theme_button.setObjectName("themeButton")
        self.theme_button.clicked.connect(self._toggle_theme)
        side_layout.addWidget(self.theme_button)
        self._update_theme_button()

        self.startup_heading = QLabel(t("section_startup"))
        self.startup_heading.setObjectName("sectionLabel")
        self.startup_heading.setAlignment(text_alignment())
        side_layout.addWidget(self.startup_heading)
        self.autostart_button = QPushButton()
        self.autostart_button.setObjectName("autostartButton")
        self.autostart_button.setCheckable(True)
        self.autostart_button.setChecked(autostart_enabled())
        self.autostart_button.toggled.connect(self._set_autostart)
        side_layout.addWidget(self.autostart_button)
        self._update_autostart_button()

        side_layout.addStretch(1)
        self.local_note = QLabel(t("local_storage"))
        self.local_note.setObjectName("muted")
        self.local_note.setAlignment(text_alignment())
        self.local_note.setStyleSheet("font-size: 10px; padding: 4px 2px;")
        side_layout.addWidget(self.local_note)

        content = QWidget()
        self.content = content
        content.setLayoutDirection(layout_direction())
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(30, 25, 30, 18)
        content_layout.setSpacing(16)

        title_row = QHBoxLayout()
        title_column = QVBoxLayout()
        title_column.setSpacing(4)
        self.page_title = QLabel(t("page_title"))
        self.page_title.setObjectName("pageTitle")
        self.page_title.setAlignment(text_alignment())
        self.page_subtitle = QLabel(t("page_subtitle"))
        self.page_subtitle.setObjectName("muted")
        self.page_subtitle.setAlignment(text_alignment())
        title_column.addWidget(self.page_title)
        title_column.addWidget(self.page_subtitle)
        title_row.addLayout(title_column)
        title_row.addStretch(1)
        self.clear_button = QPushButton(t("clear_history"))
        self.clear_button.clicked.connect(self._confirm_clear)
        title_row.addWidget(self.clear_button, alignment=Qt.AlignmentFlag.AlignTop)
        content_layout.addLayout(title_row)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(t("search_placeholder"))
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setAccessibleName(t("search_accessible"))
        self.search_input.setAlignment(text_alignment())
        self.search_input.setLayoutDirection(layout_direction())
        content_layout.addWidget(self.search_input)

        filter_row = QHBoxLayout()
        filter_row.setSpacing(6)
        self.filter_group = QButtonGroup(self)
        self.filter_group.setExclusive(True)
        self.filter_buttons: dict[str | None, QPushButton] = {}
        filter_labels = (
            (None, t("filter_all")),
            ("text", t("filter_text")),
            ("image", t("filter_image")),
            ("files", t("filter_files")),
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
        self.results_title = QLabel(t("results_recent"))
        self.results_title.setObjectName("resultsTitle")
        self.results_title.setAlignment(text_alignment())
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
        self.status_label = QLabel(t("status_waiting"))
        self.status_label.setObjectName("statusText")
        self.status_label.setAlignment(text_alignment())
        status_layout.addWidget(self.status_icon)
        status_layout.addWidget(self.status_label)
        self.count_label = QLabel()
        self.count_label.setObjectName("muted")
        self.count_label.setAlignment(text_alignment())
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

    def _make_flag_button(self, language: str) -> QPushButton:
        button = QPushButton()
        button.setObjectName("flagButton")
        button.setCheckable(True)
        button.setChecked(self.language == language)
        button.setIcon(flag_icon(language))
        button.setIconSize(QSize(22, 15))
        button.setFixedSize(26, 20)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setToolTip(t("flag_fa") if language == "fa" else t("flag_en"))
        button.setAccessibleName(button.toolTip())
        button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.language_group.addButton(button)
        button.clicked.connect(lambda _checked=False, selected=language: self._set_language(selected))
        return button

    def _lock_flag_sizes(self) -> None:
        if not hasattr(self, "flag_fa_button"):
            return
        for button in (self.flag_fa_button, self.flag_en_button):
            button.setFixedSize(26, 20)

    def _shortcut_text(self) -> str:
        lines = [
            t("shortcut_search"),
            t("shortcut_privacy"),
            t("shortcut_delete"),
        ]
        if self.hotkey_available:
            lines.append(t("shortcut_show", hotkey=HOTKEY_LABEL))
        else:
            lines.append(t("shortcut_relaunch"))
        return "\n".join(lines)

    def _set_language(self, language: str) -> None:
        if language == self.language:
            self._sync_flag_buttons()
            return
        self.language = set_language(language, persist=True, settings=self.settings)
        self._apply_language()
        self._set_status(t("status_language"))

    def _sync_flag_buttons(self) -> None:
        if not hasattr(self, "flag_fa_button"):
            return
        self.flag_fa_button.blockSignals(True)
        self.flag_en_button.blockSignals(True)
        self.flag_fa_button.setChecked(self.language == "fa")
        self.flag_en_button.setChecked(self.language == "en")
        self.flag_fa_button.blockSignals(False)
        self.flag_en_button.blockSignals(False)

    def _apply_language(self) -> None:
        direction = layout_direction()
        alignment = text_alignment()
        self.setLayoutDirection(direction)
        self.sidebar.setLayoutDirection(direction)
        self.content.setLayoutDirection(direction)
        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.setLayoutDirection(direction)
            app.setStyleSheet(stylesheet_for(self.theme, self.language))

        for label in (
            self.brand_name,
            self.brand_tagline,
            self.library_heading,
            self.privacy_heading,
            self.shortcut_heading,
            self.appearance_heading,
            self.startup_heading,
            self.local_note,
            self.page_title,
            self.page_subtitle,
            self.results_title,
            self.status_label,
            self.count_label,
        ):
            label.setAlignment(alignment)
        self.privacy_hint.setAlignment(alignment | Qt.AlignmentFlag.AlignTop)
        self.shortcut_note.setAlignment(alignment | Qt.AlignmentFlag.AlignTop)

        self.brand_tagline.setText(t("brand_tagline"))
        self.library_heading.setText(t("section_library"))
        self.privacy_heading.setText(t("section_privacy"))
        self.shortcut_heading.setText(t("section_shortcuts"))
        self.shortcut_note.setText(self._shortcut_text())
        self.appearance_heading.setText(t("section_appearance"))
        self.startup_heading.setText(t("section_startup"))
        self.local_note.setText(t("local_storage"))
        self.page_title.setText(t("page_title"))
        self.page_subtitle.setText(t("page_subtitle"))
        self.clear_button.setText(t("clear_history"))
        self.search_input.setPlaceholderText(t("search_placeholder"))
        self.search_input.setAccessibleName(t("search_accessible"))
        self.search_input.setAlignment(alignment)
        self.search_input.setLayoutDirection(direction)
        self.filter_buttons[None].setText(t("filter_all"))
        self.filter_buttons["text"].setText(t("filter_text"))
        self.filter_buttons["image"].setText(t("filter_image"))
        self.filter_buttons["files"].setText(t("filter_files"))
        self.flag_fa_button.setToolTip(t("flag_fa"))
        self.flag_fa_button.setAccessibleName(t("flag_fa"))
        self.flag_en_button.setToolTip(t("flag_en"))
        self.flag_en_button.setAccessibleName(t("flag_en"))
        self._lock_flag_sizes()
        self._sync_flag_buttons()
        self._update_privacy_ui()
        self._update_theme_button()
        self._update_autostart_button()
        self._rebuild_tray_menu()
        self.refresh()

    def _build_tray(self) -> None:
        self.tray_icon: QSystemTrayIcon | None = None
        self.tray_private_action: QAction | None = None
        if not self._tray_available:
            return

        tray_icon = QSystemTrayIcon(create_app_icon(), self)
        self.tray_icon = tray_icon
        tray_icon.activated.connect(self._on_tray_activated)
        self._rebuild_tray_menu()
        tray_icon.show()

    def _rebuild_tray_menu(self) -> None:
        if self.tray_icon is None:
            return
        self.tray_icon.setToolTip(t("tray_tooltip"))
        menu = QMenu(self)
        menu.setLayoutDirection(layout_direction())
        menu.setMinimumWidth(220)
        show_action = QAction(menu_icon("show"), t("tray_show"), self)
        show_action.setIconVisibleInMenu(True)
        show_action.triggered.connect(self._show_window)
        menu.addAction(show_action)

        private_action = QAction(menu_icon("privacy"), t("tray_privacy"), self)
        self.tray_private_action = private_action
        private_action.setCheckable(True)
        private_action.setChecked(self.private_mode)
        private_action.setIconVisibleInMenu(True)
        private_action.triggered.connect(self._set_private_mode)
        menu.addAction(private_action)
        menu.addSeparator()

        quit_action = QAction(menu_icon("quit"), t("tray_quit"), self)
        quit_action.setIconVisibleInMenu(True)
        quit_action.triggered.connect(self._quit_application)
        menu.addAction(quit_action)
        previous = self.tray_icon.contextMenu()
        self.tray_icon.setContextMenu(menu)
        if previous is not None:
            previous.deleteLater()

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
        self.all_button.setText(f"{t('nav_all')}     {format_number(counts['total'])}")
        self.pinned_button.setText(f"{t('nav_pinned')}     {format_number(counts['pinned'])}")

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
        self.results_title.setText(t("results_pinned") if self.filter_pinned else t("results_recent"))
        self._clear_list_widgets()
        self.cards.clear()

        if not clips:
            if query:
                empty_message = t("empty_search")
            elif self.filter_pinned:
                empty_message = t("empty_pinned")
            elif self.filter_kind == "text":
                empty_message = t("empty_text")
            elif self.filter_kind == "image":
                empty_message = t("empty_image")
            elif self.filter_kind == "files":
                empty_message = t("empty_files")
            else:
                empty_message = t("empty_all")
            empty = QLabel(empty_message)
            empty.setObjectName("emptyState")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setMinimumHeight(170)
            self.list_layout.addWidget(empty)
            self.count_label.setText(t("count_zero"))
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
            more_button = QPushButton(t("load_more"))
            more_button.setToolTip(t("load_more_tip"))
            more_button.clicked.connect(self._load_more)
            self.list_layout.addWidget(more_button)
        self.list_layout.addStretch(1)

        shown = len(clips)
        shown_text = t("count_shown", count=format_number(shown))
        self.count_label.setText(shown_text + (t("count_more") if has_more else ""))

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
                    self._set_status(t("status_image_unrestorable"))
                    return
                self.clipboard.setImage(image)
            mime = self.clipboard.mimeData()
            if mime is not None:
                actual = self._current_clipboard_fingerprint(mime)
                if actual:
                    self._mark_owned_clipboard(actual)
        finally:
            self._writing_clipboard = False
        self._set_status(t("status_copied"), "success")

    def _toggle_pin(self, clip_id: int) -> None:
        pinned = self.store.toggle_pin(clip_id)
        if pinned is not None:
            if pinned:
                self._set_status(t("status_pinned"), "pin")
            else:
                self._set_status(t("status_unpinned"), "unpin")
            self.refresh()

    def _delete_clip(self, clip_id: int) -> None:
        clip = self.store.get(clip_id)
        if clip is None:
            return
        if not self._confirm_delete():
            self._set_status(t("status_delete_cancelled"), "info")
            return
        if self.store.delete(clip_id):
            if self.selected_id == clip_id:
                self.selected_id = None
            self._set_status(t("status_deleted"), "delete")
            self.refresh()

    def _confirm_delete(self) -> bool:
        return ask_app_confirmation(
            self,
            t("confirm_delete"),
        )

    def _delete_selected_shortcut(self) -> None:
        if isinstance(QApplication.focusWidget(), QLineEdit):
            return
        if self.selected_id is not None:
            self._delete_clip(self.selected_id)

    def _confirm_clear(self) -> None:
        counts = self.store.counts()
        if not counts["total"]:
            self._set_status(t("status_history_empty"))
            return
        confirmed = ask_app_confirmation(
            self,
            t("confirm_clear", count=format_number(counts["total"])),
        )
        if confirmed:
            self.store.clear()
            self.selected_id = None
            self._set_status(t("status_history_cleared"), "delete")
            self.refresh()

    def _toggle_theme(self) -> None:
        self.theme = "light" if self.theme == "dark" else "dark"
        self.settings.setValue("theme", self.theme)
        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.setStyleSheet(stylesheet_for(self.theme, self.language))
        self._update_theme_button()
        self._set_status(t("status_theme_light") if self.theme == "light" else t("status_theme_dark"))

    def _update_theme_button(self) -> None:
        if not hasattr(self, "theme_button"):
            return
        self.theme_button.setText(
            t("theme_to_light") if self.theme == "dark" else t("theme_to_dark")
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
            self._set_status(t("status_autostart_failed"))
            return
        self._update_autostart_button()
        self._set_status(
            t("status_autostart_on") if enabled else t("status_autostart_off")
        )

    def _update_autostart_button(self) -> None:
        if not hasattr(self, "autostart_button"):
            return
        enabled = self.autostart_button.isChecked()
        self.autostart_button.setText(
            f"{'●' if enabled else '○'}   {t('autostart')}"
        )
        self.autostart_button.setAccessibleName(self.autostart_button.text())

    def _set_private_mode(self, enabled: bool) -> None:
        self.private_mode = enabled
        self.settings.setValue("privacy_mode", enabled)
        self._update_privacy_ui()
        if self.tray_private_action is not None:
            self.tray_private_action.setChecked(enabled)
        self._set_status(
            t("status_private_on") if enabled else t("status_private_off")
        )

    def _update_privacy_ui(self) -> None:
        if not hasattr(self, "privacy_button"):
            return
        self.privacy_button.blockSignals(True)
        self.privacy_button.setChecked(self.private_mode)
        self.privacy_button.setText(
            t("privacy_pause") if not self.private_mode else t("privacy_on")
        )
        self.privacy_button.blockSignals(False)
        self.privacy_hint.setText(
            t("privacy_hint_on") if self.private_mode else t("privacy_hint_off")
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
                        self._set_status(t("status_image_too_large"))
                        return
                    image_data = encode_png(image)
                    if not image_data:
                        raise ValueError("Could not encode the clipboard image")
                    if len(image_data) > MAX_IMAGE_BYTES:
                        self._set_status(t("status_image_too_big_bytes"))
                        return
                    self.store.add_image(image_data, encode_thumbnail(image))
                elif mime.hasText():
                    text = mime.text()
                    if not text or not text.strip():
                        return
                    if len(text) > MAX_TEXT_CHARS:
                        self._set_status(t("status_text_too_long"))
                        return
                    self.store.add_text(text)
                else:
                    return
        except Exception:
            LOGGER.exception("Could not store clipboard content")
            self._set_status(t("status_store_failed"))
            return

        self._set_status(t("status_saved"))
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

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._lock_flag_sizes()
        QTimer.singleShot(0, self, self._lock_flag_sizes)

    def closeEvent(self, event) -> None:
        if self._tray_available and not self._allow_close:
            self.hide()
            event.ignore()
            return
        event.accept()


def _fingerprint(kind: str, raw: bytes) -> str:
    return hashlib.sha256(kind.encode("ascii") + b"\0" + raw).hexdigest()
