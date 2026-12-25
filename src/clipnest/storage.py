from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

SCHEMA_VERSION = 2
MAX_FILE_PATHS = 100
MAX_FILE_PATH_CHARS = 4096
ALLOWED_KINDS = (None, "text", "image", "files")


@dataclass(frozen=True, slots=True)
class Clip:
    id: int
    kind: str
    content: str
    image_data: bytes | None
    pinned: bool
    created_at: int
    thumbnail: bytes | None = None


class ClipboardStore:
    """Small, local-only SQLite store for clipboard history."""

    def __init__(
        self,
        path: Path,
        max_items: int = 500,
        max_unpinned_bytes: int = 128 * 1024 * 1024,
    ) -> None:
        if max_items < 1:
            raise ValueError("max_items must be positive")
        if max_unpinned_bytes < 1:
            raise ValueError("max_unpinned_bytes must be positive")

        self.path = Path(path)
        self.max_items = max_items
        self.max_unpinned_bytes = max_unpinned_bytes
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self._connection = sqlite3.connect(self.path, timeout=5)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA journal_mode = WAL")
        self._connection.execute("PRAGMA synchronous = NORMAL")
        self._connection.execute("PRAGMA busy_timeout = 5000")
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.create_function("unicode_lower", 1, _unicode_lower, deterministic=True)
        self._migrate()
        self._restrict_permissions()

    def add_text(self, text: str) -> Clip:
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        raw = text.encode("utf-8")
        if len(raw) > self.max_unpinned_bytes:
            raise ValueError("text exceeds the maximum stored item size")
        return self._add("text", text, None, None, raw)

    def add_image(self, image_data: bytes, thumbnail: bytes | None = None) -> Clip:
        if not isinstance(image_data, bytes) or not image_data:
            raise ValueError("image_data must be non-empty bytes")
        if len(image_data) > self.max_unpinned_bytes:
            raise ValueError("image exceeds the maximum stored item size")
        if thumbnail is not None:
            if not isinstance(thumbnail, bytes) or not thumbnail:
                raise ValueError("thumbnail must be non-empty bytes")
            if len(thumbnail) > self.max_unpinned_bytes:
                raise ValueError("thumbnail exceeds the maximum stored item size")
        return self._add("image", "", image_data, thumbnail, image_data)

    def add_files(self, paths: list[str]) -> Clip:
        normalized = normalize_file_paths(paths)
        if not normalized:
            raise ValueError("paths must contain at least one safe local path")
        content = json.dumps(normalized, ensure_ascii=False)
        raw = content.encode("utf-8")
        if len(raw) > self.max_unpinned_bytes:
            raise ValueError("file list exceeds the maximum stored item size")
        return self._add("files", content, None, None, raw)

    def set_thumbnail(self, clip_id: int, thumbnail: bytes) -> bool:
        if not isinstance(thumbnail, bytes) or not thumbnail:
            raise ValueError("thumbnail must be non-empty bytes")
        with self._connection:
            cursor = self._connection.execute(
                """
                UPDATE clips
                SET thumbnail = ?
                WHERE id = ? AND kind = 'image'
                """,
                (thumbnail, clip_id),
            )
        self._restrict_permissions()
        return cursor.rowcount > 0

    def _add(
        self,
        kind: str,
        content: str,
        image_data: bytes | None,
        thumbnail: bytes | None,
        raw: bytes,
    ) -> Clip:
        digest = hashlib.sha256(kind.encode("ascii") + b"\0" + raw).hexdigest()
        with self._connection:
            last_created_at = int(
                self._connection.execute(
                    "SELECT COALESCE(MAX(created_at), 0) FROM clips"
                ).fetchone()[0]
            )
            created_at = max(time.time_ns() // 1_000_000, last_created_at + 1)
            self._connection.execute(
                """
                INSERT INTO clips (kind, content, image_data, thumbnail, digest, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(digest) DO UPDATE SET
                    created_at = excluded.created_at,
                    thumbnail = COALESCE(excluded.thumbnail, clips.thumbnail)
                """,
                (kind, content, image_data, thumbnail, digest, created_at),
            )
            row = self._connection.execute(
                "SELECT id FROM clips WHERE digest = ?", (digest,)
            ).fetchone()
            self._trim_history()

        self._restrict_permissions()
        clip = self.get(int(row["id"]))
        if clip is None:
            raise RuntimeError("The newly saved clipboard item could not be loaded")
        return clip

    def _trim_history(self) -> None:
        rows = self._connection.execute(
            """
            SELECT id,
                   length(CAST(content AS BLOB))
                   + COALESCE(length(image_data), 0)
                   + COALESCE(length(thumbnail), 0) AS size
            FROM clips
            WHERE pinned = 0
            ORDER BY created_at DESC, id DESC
            """
        ).fetchall()
        retained_count = 0
        retained_bytes = 0
        evicted_ids: list[tuple[int]] = []
        for row in rows:
            item_size = int(row["size"])
            if (
                retained_count < self.max_items
                and retained_bytes + item_size <= self.max_unpinned_bytes
            ):
                retained_count += 1
                retained_bytes += item_size
            else:
                evicted_ids.append((int(row["id"]),))

        self._connection.executemany("DELETE FROM clips WHERE id = ?", evicted_ids)

    def list_clips(
        self,
        *,
        query: str = "",
        pinned_only: bool = False,
        kind: str | None = None,
        limit: int = 500,
        include_images: bool = True,
        include_content: bool = True,
        include_thumbnails: bool = True,
    ) -> list[Clip]:
        if kind not in ALLOWED_KINDS:
            raise ValueError("kind must be 'text', 'image', 'files', or None")
        if limit < 1:
            raise ValueError("limit must be positive")

        clauses: list[str] = []
        parameters: list[object] = []
        if pinned_only:
            clauses.append("pinned = 1")
        if kind is not None:
            clauses.append("kind = ?")
            parameters.append(kind)
        if query:
            clauses.append("instr(unicode_lower(content), unicode_lower(?)) > 0")
            parameters.append(query)

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        image_column = "image_data" if include_images else "NULL AS image_data"
        thumbnail_column = "thumbnail" if include_thumbnails else "NULL AS thumbnail"
        content_column = "content" if include_content else "substr(content, 1, 512) AS content"
        rows = self._connection.execute(
            f"""
            SELECT id, kind, {content_column}, {image_column}, {thumbnail_column},
                   pinned, created_at
            FROM clips {where}
            ORDER BY created_at DESC, id DESC
            LIMIT ?
            """,
            (*parameters, limit),
        ).fetchall()
        return [self._row_to_clip(row) for row in rows]

    def get(self, clip_id: int) -> Clip | None:
        row = self._connection.execute(
            """
            SELECT id, kind, content, image_data, thumbnail, pinned, created_at
            FROM clips WHERE id = ?
            """,
            (clip_id,),
        ).fetchone()
        return self._row_to_clip(row) if row is not None else None

    def toggle_pin(self, clip_id: int) -> bool | None:
        with self._connection:
            row = self._connection.execute(
                "SELECT pinned FROM clips WHERE id = ?", (clip_id,)
            ).fetchone()
            if row is None:
                return None
            pinned = not bool(row["pinned"])
            self._connection.execute(
                "UPDATE clips SET pinned = ? WHERE id = ?", (int(pinned), clip_id)
            )
            self._trim_history()
        self._restrict_permissions()
        return pinned

    def delete(self, clip_id: int) -> bool:
        with self._connection:
            cursor = self._connection.execute("DELETE FROM clips WHERE id = ?", (clip_id,))
        return cursor.rowcount > 0

    def clear(self) -> int:
        with self._connection:
            cursor = self._connection.execute("DELETE FROM clips")
        return cursor.rowcount

    def counts(self) -> dict[str, int]:
        row = self._connection.execute(
            """
            SELECT COUNT(*) AS total,
                   COALESCE(SUM(pinned), 0) AS pinned,
                   COALESCE(SUM(kind = 'text'), 0) AS text,
                   COALESCE(SUM(kind = 'image'), 0) AS image,
                   COALESCE(SUM(kind = 'files'), 0) AS files
            FROM clips
            """
        ).fetchone()
        return {key: int(row[key]) for key in ("total", "pinned", "text", "image", "files")}

    def close(self) -> None:
        self._connection.close()

    def _migrate(self) -> None:
        version = int(self._connection.execute("PRAGMA user_version").fetchone()[0])
        table_exists = self._connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'clips'"
        ).fetchone()
        if table_exists is None:
            self._create_schema()
            self._connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            return
        if version < SCHEMA_VERSION:
            self._rebuild_schema()
            self._connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        else:
            self._create_indexes()

    def _create_schema(self) -> None:
        self._connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS clips (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL CHECK (kind IN ('text', 'image', 'files')),
                content TEXT NOT NULL DEFAULT '',
                image_data BLOB,
                thumbnail BLOB,
                digest TEXT NOT NULL UNIQUE,
                pinned INTEGER NOT NULL DEFAULT 0 CHECK (pinned IN (0, 1)),
                created_at INTEGER NOT NULL,
                CHECK (
                    (kind = 'text' AND image_data IS NULL) OR
                    (kind = 'image' AND image_data IS NOT NULL) OR
                    (kind = 'files' AND image_data IS NULL AND content != '')
                )
            );
            """
        )
        self._create_indexes()

    def _rebuild_schema(self) -> None:
        columns = {
            str(row["name"])
            for row in self._connection.execute("PRAGMA table_info(clips)").fetchall()
        }
        thumbnail_select = "thumbnail" if "thumbnail" in columns else "NULL"
        with self._connection:
            self._connection.execute("ALTER TABLE clips RENAME TO clips_legacy")
            self._connection.executescript(
                """
                CREATE TABLE clips (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL CHECK (kind IN ('text', 'image', 'files')),
                    content TEXT NOT NULL DEFAULT '',
                    image_data BLOB,
                    thumbnail BLOB,
                    digest TEXT NOT NULL UNIQUE,
                    pinned INTEGER NOT NULL DEFAULT 0 CHECK (pinned IN (0, 1)),
                    created_at INTEGER NOT NULL,
                    CHECK (
                        (kind = 'text' AND image_data IS NULL) OR
                        (kind = 'image' AND image_data IS NOT NULL) OR
                        (kind = 'files' AND image_data IS NULL AND content != '')
                    )
                );
                """
            )
            self._connection.execute(
                f"""
                INSERT INTO clips (
                    id, kind, content, image_data, thumbnail, digest, pinned, created_at
                )
                SELECT id, kind, content, image_data, {thumbnail_select}, digest, pinned, created_at
                FROM clips_legacy
                """
            )
            self._connection.execute("DROP TABLE clips_legacy")
            self._create_indexes()

    def _create_indexes(self) -> None:
        self._connection.execute(
            """
            CREATE INDEX IF NOT EXISTS clips_recent_idx
                ON clips (created_at DESC, id DESC)
            """
        )
        self._connection.execute(
            """
            CREATE INDEX IF NOT EXISTS clips_pinned_recent_idx
                ON clips (pinned, created_at DESC, id DESC)
            """
        )

    def _restrict_permissions(self) -> None:
        if os.name == "nt":
            return
        self.path.parent.chmod(0o700)
        for suffix in ("", "-wal", "-shm"):
            candidate = self.path if not suffix else Path(str(self.path) + suffix)
            if candidate.exists():
                candidate.chmod(0o600)

    @staticmethod
    def _row_to_clip(row: sqlite3.Row) -> Clip:
        image_data = row["image_data"]
        thumbnail = row["thumbnail"] if "thumbnail" in row.keys() else None
        return Clip(
            id=int(row["id"]),
            kind=str(row["kind"]),
            content=str(row["content"]),
            image_data=bytes(image_data) if image_data is not None else None,
            pinned=bool(row["pinned"]),
            created_at=int(row["created_at"]),
            thumbnail=bytes(thumbnail) if thumbnail is not None else None,
        )


def normalize_file_paths(paths: list[str]) -> list[str]:
    if not isinstance(paths, list):
        raise TypeError("paths must be a list of strings")
    normalized: list[str] = []
    seen: set[str] = set()
    for path in paths:
        if not isinstance(path, str):
            raise TypeError("paths must be a list of strings")
        cleaned = path.strip()
        if not cleaned or "\0" in cleaned or len(cleaned) > MAX_FILE_PATH_CHARS:
            continue
        if cleaned in seen:
            continue
        seen.add(cleaned)
        normalized.append(cleaned)
        if len(normalized) >= MAX_FILE_PATHS:
            break
    return normalized


def decode_file_paths(content: str) -> list[str]:
    try:
        loaded = json.loads(content)
    except json.JSONDecodeError:
        return [line for line in content.splitlines() if line]
    if not isinstance(loaded, list):
        return []
    return [item for item in loaded if isinstance(item, str) and item]


def _unicode_lower(value: object) -> str:
    if value is None:
        return ""
    return str(value).casefold()
