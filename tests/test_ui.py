from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from typing import ClassVar

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QMimeData, Qt, QUrl
from PySide6.QtGui import QColor, QImage
from unittest.mock import patch

from PySide6.QtWidgets import QApplication, QLabel, QPushButton

from clipnest.widgets import AppMessageDialog

from clipnest.app import MainWindow, encode_png
from clipnest.storage import ClipboardStore


class ClipboardUiTests(unittest.TestCase):
    app: ClassVar[QApplication]
    temp_dir: tempfile.TemporaryDirectory[str]
    store: ClipboardStore
    window: MainWindow

    @classmethod
    def setUpClass(cls) -> None:
        instance = QApplication.instance()
        cls.app = instance if isinstance(instance, QApplication) else QApplication([])

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = ClipboardStore(Path(self.temp_dir.name) / "history.sqlite3")
        self.app.clipboard().clear()
        self.app.processEvents()
        self.window = MainWindow(self.store)
        self.window.private_mode = False
        self.window.privacy_button.blockSignals(True)
        self.window.privacy_button.setChecked(False)
        self.window.privacy_button.blockSignals(False)

    def tearDown(self) -> None:
        self.window.search_timer.stop()
        self.window.list_refresh_timer.stop()
        self.window.clipboard.changed.disconnect(self.window._on_clipboard_changed)
        self.window.clipboard.clear()
        self.app.processEvents()
        self.window.deleteLater()
        self.app.processEvents()
        self.store.close()
        self.temp_dir.cleanup()

    def _copy_test_image(self) -> None:
        image = QImage(24, 16, QImage.Format.Format_RGB32)
        image.fill(QColor("red"))
        self.window.clipboard.setImage(image)
        self.app.processEvents()

    def test_kind_filters_partition_text_and_images(self) -> None:
        self.store.add_text("ordinary text")
        self._copy_test_image()
        self.window.refresh()

        expected = {
            "text": {"text"},
            "image": {"image"},
            None: {"text", "image"},
        }
        for kind, expected_kinds in expected.items():
            with self.subTest(kind=kind):
                button = self.window.filter_buttons[kind]
                button.click()
                self.app.processEvents()

                self.assertTrue(button.isChecked())
                self.assertEqual(
                    {card.clip.kind for card in self.window.cards.values()}, expected_kinds
                )

    def test_raw_image_mime_is_detected_without_qmimedata_has_image(self) -> None:
        image = QImage(24, 16, QImage.Format.Format_RGB32)
        image.fill(QColor("red"))
        image_data = encode_png(image)

        mime = QMimeData()
        mime.setData("image/png", image_data)
        self.assertFalse(mime.hasImage())

        extracted = MainWindow._extract_clipboard_image(mime, QImage())

        self.assertIsNotNone(extracted)
        if extracted is None:
            self.fail("raw PNG MIME should decode to an image")
        self.assertGreater(extracted.pixelColor(4, 4).red(), 200)

    def test_image_filter_shows_preview_and_copy_restores_image(self) -> None:
        self._copy_test_image()
        clip = self.store.list_clips(kind="image")[0]
        stored = self.store.get(clip.id)
        self.assertIsNotNone(stored)
        if stored is None:
            self.fail("captured image should be stored")
        self.assertTrue(stored.thumbnail)

        self.window.filter_buttons["image"].click()
        self.app.processEvents()
        card = self.window.cards[clip.id]
        preview_labels = [
            label
            for label in card.findChildren(QLabel)
            if label.pixmap() is not None and not label.pixmap().isNull()
        ]
        self.assertTrue(preview_labels, "image history card should contain a thumbnail")

        created_at = stored.created_at
        self.window._copy_clip(clip.id)
        self.app.processEvents()

        restored = self.store.get(clip.id)
        self.assertIsNotNone(restored)
        if restored is None:
            self.fail("image clip should remain after restoring it")
        self.assertEqual(self.store.counts()["image"], 1)
        self.assertEqual(restored.created_at, created_at)
        self.assertGreater(self.window.clipboard.image().pixelColor(4, 4).red(), 200)

    def test_private_mode_pauses_capture_without_deleting_history(self) -> None:
        self.store.add_text("kept clip")
        self.window.privacy_button.setChecked(True)
        self.app.processEvents()

        self.window.clipboard.setText("secret text")
        self.app.processEvents()

        self.assertTrue(self.window.private_mode)
        self.assertEqual(self.store.counts()["total"], 1)
        self.assertEqual(self.store.list_clips()[0].content, "kept clip")

    def test_pin_button_marks_clip_and_pinned_filter_shows_it(self) -> None:
        clip = self.store.add_text("pin me")
        self.window.refresh()
        card = self.window.cards[clip.id]

        card.pin_button.click()
        self.app.processEvents()

        pinned = self.store.get(clip.id)
        self.assertIsNotNone(pinned)
        if pinned is None:
            self.fail("pinned clip should remain in the store")
        self.assertTrue(pinned.pinned)

        self.window.pinned_button.click()
        self.app.processEvents()
        self.assertEqual(set(self.window.cards), {clip.id})
        self.assertEqual(self.window.status_chip.property("kind"), "pin")
        self.assertIn("نشان‌شده‌ها", self.window.status_label.text())

        self.window.cards[clip.id].pin_button.click()
        self.app.processEvents()
        unpinned = self.store.get(clip.id)
        self.assertIsNotNone(unpinned)
        if unpinned is None:
            self.fail("unpinned clip should remain in the store")
        self.assertFalse(unpinned.pinned)
        self.assertEqual(self.window.status_chip.property("kind"), "unpin")

    def test_restoring_text_does_not_reorder_history(self) -> None:
        first = self.store.add_text("older clip")
        second = self.store.add_text("newer clip")
        self.window.refresh()

        self.window._copy_clip(first.id)
        self.app.processEvents()

        restored = self.store.get(first.id)
        newest = self.store.get(second.id)
        self.assertIsNotNone(restored)
        self.assertIsNotNone(newest)
        if restored is None or newest is None:
            self.fail("both clips should remain after restoring text")
        self.assertEqual(self.window.clipboard.text(), "older clip")
        self.assertLess(restored.created_at, newest.created_at)
        self.assertEqual(self.store.counts()["total"], 2)

    def test_copied_files_are_captured_and_restored(self) -> None:
        sample = Path(self.temp_dir.name) / "copied.txt"
        sample.write_text("file payload", encoding="utf-8")
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(sample))])
        self.window.clipboard.setMimeData(mime)
        self.app.processEvents()

        clips = self.store.list_clips(kind="files")
        self.assertEqual(len(clips), 1)
        self.window.filter_buttons["files"].click()
        self.app.processEvents()
        self.assertEqual({card.clip.kind for card in self.window.cards.values()}, {"files"})

        created_at = clips[0].created_at
        self.window._copy_clip(clips[0].id)
        self.app.processEvents()

        restored = self.store.get(clips[0].id)
        self.assertIsNotNone(restored)
        if restored is None:
            self.fail("file clip should remain after restoring it")
        self.assertEqual(restored.created_at, created_at)
        urls = self.window.clipboard.mimeData().urls()
        self.assertEqual([url.toLocalFile() for url in urls], [str(sample)])

    def test_delete_asks_for_confirmation_before_removing_a_clip(self) -> None:
        clip = self.store.add_text("delete me")
        self.window.refresh()

        with patch.object(self.window, "_confirm_delete", return_value=False):
            self.window._delete_clip(clip.id)
        self.assertIsNotNone(self.store.get(clip.id))

        with patch.object(self.window, "_confirm_delete", return_value=True):
            self.window._delete_clip(clip.id)
        self.assertIsNone(self.store.get(clip.id))
        self.assertEqual(self.window.status_chip.property("kind"), "delete")
        self.assertIn("حذف", self.window.status_label.text())

    def test_delete_button_and_dialog_app_name_layout(self) -> None:
        clip = self.store.add_text("styled clip")
        self.window.refresh()
        delete_buttons = [
            button
            for button in self.window.cards[clip.id].findChildren(QPushButton)
            if button.objectName() == "deleteButton"
        ]
        self.assertEqual(len(delete_buttons), 1)

        dialog = AppMessageDialog("این مورد حذف شود؟", parent=self.window)
        title = dialog.findChild(QLabel, "dialogAppName")
        self.assertIsNotNone(title)
        if title is None:
            self.fail("dialog should show the Latin app name")
        self.assertEqual(title.text(), "ClipNest")
        self.assertTrue(title.alignment() & Qt.AlignmentFlag.AlignLeft)
        dialog.close()

    def test_tray_menu_is_right_aligned_and_has_icons(self) -> None:
        if self.window.tray_icon is None:
            self.skipTest("system tray is not available")
        menu = self.window.tray_icon.contextMenu()
        self.assertIsNotNone(menu)
        if menu is None:
            self.fail("tray menu should exist")
        self.assertEqual(menu.layoutDirection(), Qt.LayoutDirection.RightToLeft)
        labels = [action.text() for action in menu.actions() if action.text()]
        self.assertEqual(labels, ["نمایش ClipNest", "حالت خصوصی", "خروج"])
        for action in menu.actions():
            if action.isSeparator():
                continue
            self.assertFalse(action.icon().isNull())
            self.assertTrue(action.isIconVisibleInMenu())

    def test_theme_toggle_switches_and_persists_choice(self) -> None:
        original = self.window.theme
        self.window.theme_button.click()
        self.app.processEvents()

        self.assertNotEqual(self.window.theme, original)
        self.assertEqual(self.window.settings.value("theme", type=str), self.window.theme)


if __name__ == "__main__":
    unittest.main()
