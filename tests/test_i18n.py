from __future__ import annotations

import unittest

from clipnest.i18n import (
    STRINGS,
    catalogs_share_keys,
    content_is_rtl,
    current_language,
    format_number,
    is_rtl,
    layout_direction,
    normalize_language,
    set_language,
    t,
)
from PySide6.QtCore import Qt


class TranslationCatalogTests(unittest.TestCase):
    def tearDown(self) -> None:
        set_language("fa")

    def test_persian_and_english_catalogs_have_the_same_keys(self) -> None:
        self.assertTrue(catalogs_share_keys())
        self.assertGreater(len(STRINGS["fa"]), 40)
        for key, persian in STRINGS["fa"].items():
            english = STRINGS["en"][key]
            self.assertTrue(persian.strip(), key)
            self.assertTrue(english.strip(), key)

    def test_unknown_language_falls_back_to_persian(self) -> None:
        self.assertEqual(normalize_language("de"), "fa")
        self.assertEqual(normalize_language(None), "fa")
        self.assertEqual(set_language("en"), "en")
        self.assertEqual(current_language(), "en")
        self.assertFalse(is_rtl())
        self.assertEqual(layout_direction(), Qt.LayoutDirection.LeftToRight)
        self.assertEqual(t("page_title"), "Clipboard history")
        self.assertEqual(format_number(12), "12")

    def test_persian_numbers_and_clipboard_text_direction(self) -> None:
        set_language("fa")
        self.assertTrue(is_rtl())
        self.assertEqual(layout_direction(), Qt.LayoutDirection.RightToLeft)
        self.assertEqual(format_number(12), "۱۲")
        self.assertEqual(t("page_title"), "تاریخچهٔ کلیپ‌بورد")
        self.assertTrue(content_is_rtl("سلام دنیا"))
        self.assertFalse(content_is_rtl("hello world"))


if __name__ == "__main__":
    unittest.main()
