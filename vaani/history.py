"""Local dictation history (SQLite). Text only; audio is never stored."""

import os
import sqlite3
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from vaani import config


@dataclass(frozen=True)
class Entry:
    id: int
    created_at: float
    lens: str
    raw: str
    final: str


class HistoryStore:
    def __init__(self, path: Path | str = config.HISTORY_PATH, enabled: bool = True, limit: int = config.HISTORY_LIMIT) -> None:
        self._path = str(path)
        self.enabled = enabled  # when False, add() stores nothing
        self._limit = limit
        self._lock = threading.Lock()
        self._db: sqlite3.Connection | None = None

    def _conn(self) -> sqlite3.Connection:
        if self._db is None:
            if self._path != ":memory:":
                Path(self._path).parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            self._db = sqlite3.connect(self._path, check_same_thread=False)
            self._db.execute(
                "CREATE TABLE IF NOT EXISTS entries ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, created_at REAL NOT NULL, "
                "lens TEXT NOT NULL, raw TEXT NOT NULL, final TEXT NOT NULL)"
            )
            if self._path != ":memory:":
                os.chmod(self._path, 0o600)
        return self._db

    def add(self, lens: str, raw: str, final: str) -> None:
        if not self.enabled:
            return
        with self._lock, self._conn() as db:
            db.execute(
                "INSERT INTO entries (created_at, lens, raw, final) VALUES (?, ?, ?, ?)",
                (time.time(), lens, raw, final),
            )
            db.execute(
                "DELETE FROM entries WHERE id NOT IN (SELECT id FROM entries ORDER BY id DESC LIMIT ?)",
                (self._limit,),
            )

    def recent(self, limit: int = 10) -> list[Entry]:
        # Reads work even when saving is off, so old entries can still be viewed and deleted.
        if self._path != ":memory:" and not Path(self._path).exists():
            return []
        with self._lock:
            rows = self._conn().execute(
                "SELECT id, created_at, lens, raw, final FROM entries ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [Entry(*row) for row in rows]

    def get(self, entry_id: int) -> Entry | None:
        with self._lock:
            row = self._conn().execute(
                "SELECT id, created_at, lens, raw, final FROM entries WHERE id = ?", (entry_id,)
            ).fetchone()
        return Entry(*row) if row else None

    def delete(self, entry_id: int) -> None:
        with self._lock, self._conn() as db:
            db.execute("DELETE FROM entries WHERE id = ?", (entry_id,))

    def clear(self) -> None:
        with self._lock, self._conn() as db:
            db.execute("DELETE FROM entries")
