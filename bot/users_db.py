"""SQLite user tracking for stats / future broadcast."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from bot.config import ROOT

DB_PATH = ROOT / "data" / "users.db"


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def _conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


def init_users_db() -> None:
    with _conn() as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                chat_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                started_at TEXT NOT NULL,
                last_active_at TEXT NOT NULL,
                opted_out INTEGER NOT NULL DEFAULT 0,
                blocked INTEGER NOT NULL DEFAULT 0
            )
            """
        )


def touch_user(
    chat_id: int,
    *,
    username: str | None = None,
    first_name: str | None = None,
    is_start: bool = False,
) -> None:
    """Create or refresh user activity."""
    now = _utc_now()
    with _conn() as con:
        row = con.execute(
            "SELECT chat_id, opted_out FROM users WHERE chat_id = ?",
            (chat_id,),
        ).fetchone()
        if row is None:
            con.execute(
                """
                INSERT INTO users
                (chat_id, username, first_name, started_at, last_active_at, opted_out, blocked)
                VALUES (?, ?, ?, ?, ?, 0, 0)
                """,
                (chat_id, username, first_name, now, now),
            )
        else:
            # Activity clears blocked; /start can clear opted_out if they return
            opted = 0 if is_start else int(row["opted_out"])
            con.execute(
                """
                UPDATE users
                SET username = COALESCE(?, username),
                    first_name = COALESCE(?, first_name),
                    last_active_at = ?,
                    opted_out = ?,
                    blocked = 0
                WHERE chat_id = ?
                """,
                (username, first_name, now, opted, chat_id),
            )


def opt_out(chat_id: int) -> None:
    with _conn() as con:
        con.execute(
            "UPDATE users SET opted_out = 1, last_active_at = ? WHERE chat_id = ?",
            (_utc_now(), chat_id),
        )
        # ensure row exists
        if con.total_changes == 0:
            now = _utc_now()
            con.execute(
                """
                INSERT OR IGNORE INTO users
                (chat_id, started_at, last_active_at, opted_out, blocked)
                VALUES (?, ?, ?, 1, 0)
                """,
                (chat_id, now, now),
            )


def get_stats(active_days: int = 30) -> dict:
    cutoff = (datetime.now(timezone.utc) - timedelta(days=active_days)).strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    with _conn() as con:
        total = con.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        opted = con.execute(
            "SELECT COUNT(*) AS c FROM users WHERE opted_out = 1"
        ).fetchone()["c"]
        active = con.execute(
            """
            SELECT COUNT(*) AS c FROM users
            WHERE opted_out = 0
              AND blocked = 0
              AND last_active_at >= ?
            """,
            (cutoff,),
        ).fetchone()["c"]
    return {
        "total": total,
        "active": active,
        "opted_out": opted,
        "active_days": active_days,
    }
