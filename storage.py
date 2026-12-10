"""SQLite store for multiple private birthday journeys."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any


class Store:
    def __init__(self, path: str) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.path)
        con.row_factory = sqlite3.Row
        return con

    def _init_db(self) -> None:
        with self._connect() as con:
            con.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            con.execute(
                """CREATE TABLE IF NOT EXISTS sessions (
                    user_id INTEGER PRIMARY KEY,
                    mode TEXT NOT NULL,
                    step_index INTEGER NOT NULL,
                    expected_word TEXT,
                    wrong_attempts INTEGER NOT NULL DEFAULT 0,
                    started_at TEXT NOT NULL,
                    profile_key TEXT NOT NULL DEFAULT 'her'
                )"""
            )
            con.execute(
                """CREATE TABLE IF NOT EXISTS wishes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_key TEXT NOT NULL,
                    author_id INTEGER NOT NULL,
                    author_name TEXT NOT NULL,
                    text TEXT NOT NULL,
                    approved INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    UNIQUE(profile_key, author_id)
                )"""
            )
            # Upgrade an existing V3 database without discarding a recipient's progress.
            columns = {row[1] for row in con.execute("PRAGMA table_info(sessions)").fetchall()}
            if "profile_key" not in columns:
                con.execute("ALTER TABLE sessions ADD COLUMN profile_key TEXT NOT NULL DEFAULT 'her'")
            # Legacy V3 schedule flags are intentionally not imported: both new profiles
            # must be explicitly previewed and armed to prevent accidental duplicate DMs.
            for profile in ("her", "friend"):
                con.execute(
                    "INSERT OR IGNORE INTO settings(key, value) VALUES(?, '0')",
                    (f"armed:{profile}",),
                )
                con.execute(
                    "INSERT OR IGNORE INTO settings(key, value) VALUES(?, 'not_armed')",
                    (f"schedule_status:{profile}",),
                )
                con.execute(
                    "INSERT OR IGNORE INTO settings(key, value) VALUES(?, '0')",
                    (f"preview_completed:{profile}",),
                )

    def get_setting(self, key: str, default: str = "") -> str:
        with self._connect() as con:
            row = con.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return str(row["value"]) if row else default

    def set_setting(self, key: str, value: str) -> None:
        with self._connect() as con:
            con.execute(
                "INSERT INTO settings(key, value) VALUES(?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )

    @staticmethod
    def _profile_key(profile: str) -> str:
        value = profile.strip().casefold()
        if value not in {"her", "friend"}:
            raise ValueError("profile must be 'her' or 'friend'")
        return value

    def is_armed(self, profile: str = "her") -> bool:
        profile = self._profile_key(profile)
        return self.get_setting(f"armed:{profile}", "0") == "1"

    def set_armed(self, armed: bool, status: str, profile: str = "her") -> None:
        profile = self._profile_key(profile)
        with self._connect() as con:
            con.execute(
                "INSERT INTO settings(key, value) VALUES(?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (f"armed:{profile}", "1" if armed else "0"),
            )
            con.execute(
                "INSERT INTO settings(key, value) VALUES(?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (f"schedule_status:{profile}", status),
            )

    def disarm(self, profile: str = "her") -> str:
        """Disarm a profile without erasing evidence that a send already happened."""
        profile = self._profile_key(profile)
        current = self.get_status(profile)
        preserved = current if current in {"sent", "sending", "already_started"} else "disarmed"
        self.set_armed(False, preserved, profile)
        return preserved

    def get_status(self, profile: str = "her") -> str:
        profile = self._profile_key(profile)
        return self.get_setting(f"schedule_status:{profile}", "not_armed")

    def apply_revision_safety_migration(
        self, revision: str, profile_keys: tuple[str, ...], owner_user_id: int
    ) -> bool:
        """Invalidate pending preview approvals and arms when story content changes.

        Delivery states that may represent a completed or in-flight real DM are preserved
        to avoid accidentally authorising a duplicate send. Returns True when migrated.
        """
        previous = self.get_setting("app_revision", "")
        if previous == revision:
            return False

        preserved_states = {"sent", "sending", "already_started"}
        for profile_key in profile_keys:
            profile_key = self._profile_key(profile_key)
            if self.get_status(profile_key) not in preserved_states:
                self.set_armed(False, "revision_changed", profile_key)
                self.set_setting(f"preview_completed:{profile_key}", "0")

        owner_session = self.get_session(owner_user_id)
        if owner_session and owner_session.get("mode") == "preview":
            self.delete_session(owner_user_id)

        self.set_setting("app_revision", revision)
        return True

    def save_session(
        self,
        user_id: int,
        mode: str,
        step_index: int,
        expected_word: str | None,
        wrong_attempts: int = 0,
        profile_key: str = "her",
    ) -> None:
        from datetime import datetime, timezone

        profile_key = self._profile_key(profile_key)
        with self._connect() as con:
            con.execute(
                """INSERT INTO sessions(user_id, mode, step_index, expected_word, wrong_attempts, started_at, profile_key)
                   VALUES(?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(user_id) DO UPDATE SET
                     mode=excluded.mode,
                     step_index=excluded.step_index,
                     expected_word=excluded.expected_word,
                     wrong_attempts=excluded.wrong_attempts,
                     profile_key=excluded.profile_key""",
                (
                    user_id,
                    mode,
                    step_index,
                    expected_word,
                    wrong_attempts,
                    datetime.now(timezone.utc).isoformat(),
                    profile_key,
                ),
            )

    def update_progress(
        self,
        user_id: int,
        step_index: int,
        expected_word: str | None,
        wrong_attempts: int = 0,
    ) -> None:
        with self._connect() as con:
            con.execute(
                "UPDATE sessions SET step_index=?, expected_word=?, wrong_attempts=? WHERE user_id=?",
                (step_index, expected_word, wrong_attempts, user_id),
            )

    def get_session(self, user_id: int) -> dict[str, Any] | None:
        with self._connect() as con:
            row = con.execute("SELECT * FROM sessions WHERE user_id = ?", (user_id,)).fetchone()
        return dict(row) if row else None

    def delete_session(self, user_id: int) -> None:
        with self._connect() as con:
            con.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))


    # ---- community wish wall (wishes stay hidden until the organiser approves them) ----
    def add_wish(self, profile: str, author_id: int, author_name: str, text: str) -> bool:
        """Save or replace one wish per author. Returns True if it is a new wish."""
        from datetime import datetime, timezone

        profile = self._profile_key(profile)
        with self._connect() as con:
            existed = con.execute(
                "SELECT 1 FROM wishes WHERE profile_key=? AND author_id=?", (profile, author_id)
            ).fetchone()
            con.execute(
                """INSERT INTO wishes(profile_key, author_id, author_name, text, approved, created_at)
                   VALUES(?, ?, ?, ?, 0, ?)
                   ON CONFLICT(profile_key, author_id) DO UPDATE SET
                     author_name=excluded.author_name,
                     text=excluded.text,
                     approved=0,
                     created_at=excluded.created_at""",
                (profile, author_id, author_name, text, datetime.now(timezone.utc).isoformat()),
            )
        return not existed

    def list_wishes(self, profile: str, approved_only: bool = False) -> list[dict[str, Any]]:
        profile = self._profile_key(profile)
        query = "SELECT * FROM wishes WHERE profile_key=?"
        if approved_only:
            query += " AND approved=1"
        with self._connect() as con:
            rows = con.execute(query + " ORDER BY id", (profile,)).fetchall()
        return [dict(row) for row in rows]

    def set_wish_approved(self, profile: str, wish_id: int | None, approved: bool = True) -> int:
        """Approve one wish by id, or every wish when wish_id is None. Returns rows changed."""
        profile = self._profile_key(profile)
        with self._connect() as con:
            if wish_id is None:
                cur = con.execute("UPDATE wishes SET approved=? WHERE profile_key=?", (int(approved), profile))
            else:
                cur = con.execute(
                    "UPDATE wishes SET approved=? WHERE profile_key=? AND id=?", (int(approved), profile, wish_id)
                )
            return cur.rowcount

    def delete_wish(self, profile: str, wish_id: int) -> bool:
        profile = self._profile_key(profile)
        with self._connect() as con:
            return con.execute("DELETE FROM wishes WHERE profile_key=? AND id=?", (profile, wish_id)).rowcount > 0

    def delete_author_wish(self, profile: str, author_id: int) -> bool:
        profile = self._profile_key(profile)
        with self._connect() as con:
            return con.execute(
                "DELETE FROM wishes WHERE profile_key=? AND author_id=?", (profile, author_id)
            ).rowcount > 0
