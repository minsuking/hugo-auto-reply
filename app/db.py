import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from app.config import settings


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_db_dir() -> None:
    db_dir = os.path.dirname(settings.SQLITE_PATH)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)


@contextmanager
def get_conn():
    conn = sqlite3.connect(settings.SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    ensure_db_dir()
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS comment_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                comment_id TEXT NOT NULL UNIQUE,
                media_id TEXT,
                parent_id TEXT,
                from_id TEXT,
                username TEXT,
                text TEXT,
                created_time TEXT,
                raw_payload TEXT NOT NULL,
                inserted_at TEXT NOT NULL
            )
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reply_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                comment_id TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL,
                fail_reason TEXT,
                sent_message_id TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )