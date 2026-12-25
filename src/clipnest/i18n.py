from __future__ import annotations

from PySide6.QtCore import Qt, QSettings
from PySide6.QtWidgets import QApplication

from clipnest.paths import APP_NAME

SUPPORTED_LANGUAGES = ("fa", "en")
DEFAULT_LANGUAGE = "fa"
_FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_RTL_RANGES = (
    (0x0590, 0x08FF),
    (0xFB1D, 0xFDFF),
    (0xFE70, 0xFEFF),
)

STRINGS: dict[str, dict[str, str]] = {
    "fa": {
        "brand_tagline": "همیشه دمِ دست",
        "section_library": "کتابخانه",
        "nav_all": "◷   همهٔ موارد",
        "nav_pinned": "★   نشان‌شده‌ها",
        "section_privacy": "حریم خصوصی",
        "privacy_pause": "⏸   توقف ثبت کلیپ‌ها",
        "privacy_on": "●   حالت خصوصی روشن",
        "privacy_hint_on": "محتوای جدید ذخیره نمی‌شود؛ تاریخچهٔ قبلی دست‌نخورده می‌ماند.",
        "privacy_hint_off": "برای مکث موقت در ثبت کلیپ‌بورد روشنش کن.",
        "section_shortcuts": "میان‌برها",
        "shortcut_search": "Ctrl+F  جست‌وجو",
        "shortcut_privacy": "Ctrl+Shift+P  حالت خصوصی",
        "shortcut_delete": "Delete  حذف مورد انتخابی",
        "shortcut_show": "{hotkey}  نمایش پنجره",
        "shortcut_relaunch": "اجرای دوبارهٔ clipnest پنجره را نشان می‌دهد",
        "section_appearance": "ظاهر",
        "theme_to_light": "☀   تغییر به حالت روشن",
        "theme_to_dark": "☾   تغییر به حالت تیره",
        "section_startup": "شروع",
        "autostart": "شروع با ورود به سیستم",
        "local_storage": "●  ذخیره‌سازی محلی و خصوصی",
        "page_title": "تاریخچهٔ کلیپ‌بورد",
        "page_subtitle": "متن‌ها، تصویرها و فایل‌هایی که کپی کرده‌ای، مرتب و قابل جست‌وجو",
        "clear_history": "پاک‌کردن تاریخچه",
        "search_placeholder": "جست‌وجو در متن‌ها و مسیر فایل‌ها…",
        "search_accessible": "جست‌وجو در تاریخچه کلیپ‌بورد",
        "filter_all": "همه",
        "filter_text": "متن‌ها",
        "filter_image": "تصویرها",
        "filter_files": "فایل‌ها",
        "results_recent": "موارد اخیر",
        "results_pinned": "موارد نشان‌شده",
        "empty_search": "جست‌وجویی نتیجه‌ای نداشت.",
        "empty_pinned": "هنوز موردی را نشان‌دار نکرده‌ای.",
        "empty_text": "هنوز متن کپی‌شده‌ای ثبت نشده است.",
        "empty_image": "هنوز تصویری در تاریخچه ثبت نشده است.",
        "empty_files": "هنوز فایلی در تاریخچه ثبت نشده است.",
        "empty_all": "هنوز موردی این‌جا نیست؛ چیزی کپی کن تا در تاریخچه‌ات ثبت شود.",
        "count_zero": "۰ مورد",
        "count_shown": "نمایش {count} مورد",
        "count_more": " · موارد بیشتری موجود است",
        "load_more": "نمایش موارد قدیمی‌تر",
        "load_more_tip": "بارگذاری دستهٔ بعدی از تاریخچه",
        "status_waiting": "در انتظار کلیپ‌بورد…",
        "status_image_unrestorable": "این تصویر قابل بازیابی نیست.",
        "status_copied": "مورد به کلیپ‌بورد کپی شد.",
        "status_pinned": "به نشان‌شده‌ها اضافه شد.",
        "status_unpinned": "از نشان‌شده‌ها برداشته شد.",
        "status_delete_cancelled": "حذف انجام نشد.",
        "status_deleted": "مورد از تاریخچه حذف شد.",
        "confirm_delete": "این مورد از فهرست کلیپ‌ها حذف شود؟ این کار قابل بازگشت نیست.",
        "status_history_empty": "تاریخچه از قبل خالی است.",
        "confirm_clear": "هر {count} مورد، از جمله موارد نشان‌شده، برای همیشه حذف شود؟",
        "status_history_cleared": "تاریخچه پاک شد.",
        "status_theme_light": "تم روشن فعال شد.",
        "status_theme_dark": "تم تیره فعال شد.",
        "status_autostart_failed": "تغییر شروع خودکار انجام نشد.",
        "status_autostart_on": "شروع خودکار با ورود به سیستم فعال شد.",
        "status_autostart_off": "شروع خودکار خاموش شد.",
        "status_private_on": "حالت خصوصی روشن است؛ کلیپ‌های جدید ثبت نمی‌شوند.",
        "status_private_off": "ثبت تاریخچهٔ کلیپ‌بورد از سر گرفته شد.",
        "status_image_too_large": "این تصویر خیلی بزرگ است و برای ایمنی ذخیره نشد.",
        "status_image_too_big_bytes": "حجم تصویر از حد مجاز بیشتر است و ذخیره نشد.",
        "status_text_too_long": "این متن خیلی بلند است و برای ایمنی ذخیره نشد.",
        "status_store_failed": "ذخیرهٔ این کلیپ انجام نشد؛ جزئیات در گزارش برنامه ثبت شد.",
        "status_saved": "کلیپ جدید ذخیره شد.",
        "status_language": "زبان رابط به فارسی تغییر کرد.",
        "tray_tooltip": "clipnest — تاریخچهٔ کلیپ‌بورد",
        "tray_show": "نمایش ClipNest",
        "tray_privacy": "حالت خصوصی",
        "tray_quit": "خروج",
        "kind_text": "متن",
        "kind_image": "تصویر",
        "kind_files": "فایل",
        "pin": "سنجاق‌کردن",
        "unpin": "برداشتن از نشان‌شده‌ها",
        "delete_item": "حذف این مورد",
        "copy": "کپی",
        "copy_tip": "بازگرداندن به کلیپ‌بورد",
        "empty_text_clip": "متن خالی",
        "image_preview": "پیش‌نمایش تصویر",
        "image_preview_missing": "پیش‌نمایش تصویر در دسترس نیست",
        "confirm": "تأیید",
        "cancel": "انصراف",
        "ok": "باشه",
        "delete": "حذف",
        "files_empty": "فهرست فایل خالی است",
        "files_more": "و {count} مورد دیگر",
        "db_open_failed": "پایگاه دادهٔ تاریخچه باز یا ساخته نشد:\n{error}",
        "flag_fa": "فارسی",
        "flag_en": "English",
        "language_accessible": "انتخاب زبان",
    },
    "en": {
        "brand_tagline": "Always within reach",
        "section_library": "Library",
        "nav_all": "◷   All items",
        "nav_pinned": "★   Pinned",
        "section_privacy": "Privacy",
        "privacy_pause": "⏸   Pause clip capture",
        "privacy_on": "●   Private Mode on",
        "privacy_hint_on": "New content is not saved. Existing history stays in place.",
        "privacy_hint_off": "Turn this on to pause clipboard capture for a while.",
        "section_shortcuts": "Shortcuts",
        "shortcut_search": "Ctrl+F  Search",
        "shortcut_privacy": "Ctrl+Shift+P  Private Mode",
        "shortcut_delete": "Delete  Remove selected item",
        "shortcut_show": "{hotkey}  Show window",
        "shortcut_relaunch": "Opening clipnest again shows the window",
        "section_appearance": "Appearance",
        "theme_to_light": "☀   Switch to light mode",
        "theme_to_dark": "☾   Switch to dark mode",
        "section_startup": "Startup",
        "autostart": "Start when you sign in",
        "local_storage": "●  Local and private storage",
        "page_title": "Clipboard history",
        "page_subtitle": "Copied text, images, and files, organized and searchable",
        "clear_history": "Clear history",
        "search_placeholder": "Search text and file paths…",
        "search_accessible": "Search clipboard history",
        "filter_all": "All",
        "filter_text": "Text",
        "filter_image": "Images",
        "filter_files": "Files",
        "results_recent": "Recent items",
        "results_pinned": "Pinned items",
        "empty_search": "No clips matched that search.",
        "empty_pinned": "No pinned items yet.",
        "empty_text": "No copied text has been saved yet.",
        "empty_image": "No images have been saved yet.",
        "empty_files": "No files have been saved yet.",
        "empty_all": "Nothing here yet. Copy something to save it in history.",
        "count_zero": "0 items",
        "count_shown": "Showing {count} items",
        "count_more": " · more available",
        "load_more": "Show older items",
        "load_more_tip": "Load the next batch of history",
        "status_waiting": "Waiting for the clipboard…",
        "status_image_unrestorable": "This image cannot be restored.",
        "status_copied": "Item copied back to the clipboard.",
        "status_pinned": "Added to pinned items.",
        "status_unpinned": "Removed from pinned items.",
        "status_delete_cancelled": "Delete cancelled.",
        "status_deleted": "Item removed from history.",
        "confirm_delete": "Delete this clip from history? This cannot be undone.",
        "status_history_empty": "History is already empty.",
        "confirm_clear": "Permanently delete all {count} items, including pinned clips?",
        "status_history_cleared": "History cleared.",
        "status_theme_light": "Light theme enabled.",
        "status_theme_dark": "Dark theme enabled.",
        "status_autostart_failed": "Could not update automatic startup.",
        "status_autostart_on": "ClipNest will start when you sign in.",
        "status_autostart_off": "Automatic startup turned off.",
        "status_private_on": "Private Mode is on. New clips will not be saved.",
        "status_private_off": "Clipboard history capture resumed.",
        "status_image_too_large": "This image is too large and was not saved.",
        "status_image_too_big_bytes": "This image exceeds the size limit and was not saved.",
        "status_text_too_long": "This text is too long and was not saved.",
        "status_store_failed": "Could not save this clip. Details were written to the app log.",
        "status_saved": "New clip saved.",
        "status_language": "Interface language switched to English.",
        "tray_tooltip": "clipnest — clipboard history",
        "tray_show": "Show ClipNest",
        "tray_privacy": "Private Mode",
        "tray_quit": "Quit",
        "kind_text": "Text",
        "kind_image": "Image",
        "kind_files": "Files",
        "pin": "Pin",
        "unpin": "Unpin",
        "delete_item": "Delete this item",
        "copy": "Copy",
        "copy_tip": "Restore to clipboard",
        "empty_text_clip": "Empty text",
        "image_preview": "Image preview",
        "image_preview_missing": "Image preview unavailable",
        "confirm": "Confirm",
        "cancel": "Cancel",
        "ok": "OK",
        "delete": "Delete",
        "files_empty": "File list is empty",
        "files_more": "and {count} more",
        "db_open_failed": "Could not open or create the history database:\n{error}",
        "flag_fa": "فارسی",
        "flag_en": "English",
        "language_accessible": "Choose language",
    },
}

_language = DEFAULT_LANGUAGE


def normalize_language(value: object) -> str:
    if isinstance(value, str) and value in SUPPORTED_LANGUAGES:
        return value
    return DEFAULT_LANGUAGE


def current_language() -> str:
    return _language


def is_rtl(language: str | None = None) -> bool:
    return (language or _language) == "fa"


def layout_direction(language: str | None = None) -> Qt.LayoutDirection:
    if is_rtl(language):
        return Qt.LayoutDirection.RightToLeft
    return Qt.LayoutDirection.LeftToRight


def leading_alignment(language: str | None = None) -> Qt.AlignmentFlag:
    if is_rtl(language):
        return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute
    return Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignAbsolute


def text_alignment(language: str | None = None) -> Qt.AlignmentFlag:
    return leading_alignment(language) | Qt.AlignmentFlag.AlignVCenter


def content_is_rtl(text: str) -> bool:
    for char in text:
        code = ord(char)
        if any(start <= code <= end for start, end in _RTL_RANGES):
            return True
        if char.isalpha():
            return False
    return is_rtl()


def t(key: str, **kwargs: object) -> str:
    catalog = STRINGS.get(_language, STRINGS[DEFAULT_LANGUAGE])
    template = catalog.get(key) or STRINGS[DEFAULT_LANGUAGE].get(key) or key
    if kwargs:
        return template.format(**kwargs)
    return template


def format_number(value: int) -> str:
    text = str(value)
    if _language == "fa":
        return text.translate(_FA_DIGITS)
    return text


def saved_language(settings: QSettings | None = None) -> str:
    store = settings or QSettings(APP_NAME, APP_NAME)
    return normalize_language(store.value("language", DEFAULT_LANGUAGE, type=str))


def set_language(language: str, *, persist: bool = False, settings: QSettings | None = None) -> str:
    global _language
    _language = normalize_language(language)
    if persist:
        store = settings or QSettings(APP_NAME, APP_NAME)
        store.setValue("language", _language)
    app = QApplication.instance()
    if isinstance(app, QApplication):
        app.setLayoutDirection(layout_direction())
    return _language


def catalogs_share_keys() -> bool:
    return set(STRINGS["fa"]) == set(STRINGS["en"])
