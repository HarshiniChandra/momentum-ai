import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    name TEXT NOT NULL, tz TEXT NOT NULL, ai_opt_in INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS habits (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL,
    weekly_days TEXT NOT NULL, min_minutes INTEGER NOT NULL, start_date TEXT
);
CREATE TABLE IF NOT EXISTS habit_rules (
    habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
    until TEXT NOT NULL, weekly_days TEXT NOT NULL, min_minutes INTEGER NOT NULL,
    PRIMARY KEY (habit_id, until)
);
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY,
    habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
    minutes INTEGER NOT NULL CHECK (minutes >= 0), distance_km REAL,
    started_at_utc TEXT NOT NULL, local_date TEXT NOT NULL, tz TEXT NOT NULL,
    journal TEXT, request_id TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS rest_days (day TEXT PRIMARY KEY);
"""


@contextmanager
def connect(path: Path) -> Iterator[sqlite3.Connection]:
    """One short-lived connection per operation: commits on success, always closes."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()
