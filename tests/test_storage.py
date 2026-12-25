from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from clipnest.storage import ClipboardStore, decode_file_paths


class ClipboardStoreTests(unittest.TestCase):
    temp_dir: tempfile.TemporaryDirectory[str]
    store: ClipboardStore

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = ClipboardStore(Path(self.temp_dir.name) / "clips.sqlite3", max_items=3)

    def tearDown(self) -> None:
        self.store.close()
        self.temp_dir.cleanup()

    def test_duplicate_updates_existing_item_without_losing_pin(self) -> None:
        first = self.store.add_text("same clip")
        self.assertTrue(self.store.toggle_pin(first.id))

        duplicate = self.store.add_text("same clip")

        self.assertEqual(duplicate.id, first.id)
        self.assertTrue(duplicate.pinned)
        self.assertEqual(self.store.counts()["total"], 1)

    def test_history_limit_evicts_oldest_unpinned_item(self) -> None:
        self.store.close()
        self.store = ClipboardStore(Path(self.temp_dir.name) / "clips.sqlite3", max_items=2)
        pinned = self.store.add_text("keep me")
        self.store.toggle_pin(pinned.id)
        second = self.store.add_text("second")
        self.store.add_text("third")
        self.store.add_text("fourth")

        clips = self.store.list_clips(limit=10)
        self.assertEqual({clip.content for clip in clips}, {"keep me", "third", "fourth"})
        self.assertIsNone(self.store.get(second.id))
        pinned_clip = self.store.get(pinned.id)
        self.assertIsNotNone(pinned_clip)
        if pinned_clip is None:
            self.fail("pinned clip should remain in the history")
        self.assertTrue(pinned_clip.pinned)

    def test_byte_budget_evicts_old_unpinned_items(self) -> None:
        self.store.close()
        self.store = ClipboardStore(
            Path(self.temp_dir.name) / "small.sqlite3",
            max_items=10,
            max_unpinned_bytes=8,
        )
        self.store.add_text("four")
        self.store.add_text("last")
        newest = self.store.add_text("newest")

        self.assertEqual([clip.id for clip in self.store.list_clips()], [newest.id])

    def test_list_can_load_a_short_text_preview(self) -> None:
        clip = self.store.add_text("x" * 1000)

        preview = self.store.list_clips(include_content=False)[0]

        self.assertEqual(preview.id, clip.id)
        self.assertEqual(len(preview.content), 512)
        restored = self.store.get(clip.id)
        self.assertIsNotNone(restored)
        if restored is None:
            self.fail("full clip content should remain available")
        self.assertEqual(len(restored.content), 1000)

    def test_search_kind_and_pinned_filters(self) -> None:
        text = self.store.add_text("A useful Python snippet")
        self.store.add_text("Another note")
        image = self.store.add_image(b"test image bytes", thumbnail=b"thumb")
        self.store.toggle_pin(text.id)

        self.assertEqual([clip.id for clip in self.store.list_clips(query="python")], [text.id])
        image_with_data = self.store.list_clips(kind="image")[0]
        image_metadata = self.store.list_clips(kind="image", include_images=False)[0]
        self.assertEqual(image_with_data.id, image.id)
        self.assertEqual(image_with_data.image_data, b"test image bytes")
        self.assertEqual(image_with_data.thumbnail, b"thumb")
        self.assertIsNone(image_metadata.image_data)
        self.assertEqual(image_metadata.thumbnail, b"thumb")
        self.assertEqual([clip.id for clip in self.store.list_clips(pinned_only=True)], [text.id])

    def test_search_is_unicode_case_insensitive(self) -> None:
        clip = self.store.add_text("ClipNest Search")

        found = self.store.list_clips(query="clipnest")

        self.assertEqual([item.id for item in found], [clip.id])

    def test_file_clips_are_stored_searchable_and_deduplicated(self) -> None:
        first = self.store.add_files(["/tmp/report.txt", "/tmp/notes.md"])
        duplicate = self.store.add_files(["/tmp/report.txt", "/tmp/notes.md"])

        self.assertEqual(duplicate.id, first.id)
        self.assertEqual(self.store.counts()["files"], 1)
        self.assertEqual(decode_file_paths(first.content), ["/tmp/report.txt", "/tmp/notes.md"])
        self.assertEqual(
            [clip.id for clip in self.store.list_clips(query="notes.md", kind="files")],
            [first.id],
        )

    def test_unsafe_file_paths_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.store.add_files(["", "bad\0path"])

    def test_delete_and_clear_return_counts(self) -> None:
        first = self.store.add_text("first")
        self.store.add_text("second")

        self.assertTrue(self.store.delete(first.id))
        self.assertFalse(self.store.delete(first.id))
        self.assertEqual(self.store.clear(), 1)
        self.assertEqual(self.store.counts()["total"], 0)

    def test_data_survives_reopening_database(self) -> None:
        clip = self.store.add_text("persistent")
        path = self.store.path
        self.store.close()
        self.store = ClipboardStore(path, max_items=3)

        restored = self.store.get(clip.id)
        self.assertIsNotNone(restored)
        if restored is None:
            self.fail("clip should survive reopening the database")
        self.assertEqual(restored.content, "persistent")

    def test_legacy_database_is_migrated_without_losing_history(self) -> None:
        self.store.close()
        path = Path(self.temp_dir.name) / "legacy.sqlite3"
        connection = sqlite3.connect(path)
        connection.executescript(
            """
            CREATE TABLE clips (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL CHECK (kind IN ('text', 'image')),
                content TEXT NOT NULL DEFAULT '',
                image_data BLOB,
                digest TEXT NOT NULL UNIQUE,
                pinned INTEGER NOT NULL DEFAULT 0 CHECK (pinned IN (0, 1)),
                created_at INTEGER NOT NULL
            );
            INSERT INTO clips (kind, content, image_data, digest, pinned, created_at)
            VALUES ('text', 'legacy clip', NULL, 'abc', 1, 10);
            """
        )
        connection.close()

        self.store = ClipboardStore(path, max_items=3)
        clips = self.store.list_clips()

        self.assertEqual(len(clips), 1)
        self.assertEqual(clips[0].content, "legacy clip")
        self.assertTrue(clips[0].pinned)
        image = self.store.add_image(b"migrated-image", thumbnail=b"thumb")
        stored = self.store.get(image.id)
        self.assertIsNotNone(stored)
        if stored is None:
            self.fail("migrated store should accept image thumbnails")
        self.assertEqual(stored.thumbnail, b"thumb")
        files = self.store.add_files(["/tmp/legacy.txt"])
        self.assertEqual(files.kind, "files")


if __name__ == "__main__":
    unittest.main()
