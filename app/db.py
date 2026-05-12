"""SQLite layer using aiosqlite."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import aiosqlite

from .config import get_settings

_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    telegram_id     INTEGER PRIMARY KEY,
    username        TEXT,
    first_name      TEXT,
    last_name       TEXT,
    balance         INTEGER NOT NULL DEFAULT 0,
    welcome_given   INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS purchases (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id   INTEGER NOT NULL,
    product_id    TEXT NOT NULL,
    category      TEXT NOT NULL,
    price_rub     INTEGER NOT NULL,
    limit_rub     INTEGER NOT NULL,
    acc_first     TEXT NOT NULL,
    acc_last      TEXT NOT NULL,
    acc_login     TEXT NOT NULL,
    acc_password  TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (telegram_id) REFERENCES users(telegram_id)
);

CREATE INDEX IF NOT EXISTS idx_purchases_user ON purchases(telegram_id);
CREATE INDEX IF NOT EXISTS idx_purchases_date ON purchases(created_at);

CREATE TABLE IF NOT EXISTS manuals (
    idx        INTEGER PRIMARY KEY,
    title      TEXT NOT NULL,
    url        TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


async def init_db() -> None:
    """Create tables and seed default manuals if the DB is fresh."""
    settings = get_settings()
    db_path = settings.database_file()
    async with aiosqlite.connect(db_path) as db:
        await db.executescript(_SCHEMA)
        await db.commit()

        cur = await db.execute("SELECT COUNT(*) FROM manuals")
        (count,) = await cur.fetchone()  # type: ignore[misc]
        await cur.close()
        if count == 0:
            for i, (title, url) in enumerate(settings.parsed_manuals(), start=1):
                await db.execute(
                    "INSERT INTO manuals(idx, title, url) VALUES (?, ?, ?)",
                    (i, title, url),
                )
            await db.commit()


@asynccontextmanager
async def connect() -> AsyncIterator[aiosqlite.Connection]:
    """Async context manager that yields an aiosqlite connection with row_factory set."""
    settings = get_settings()
    db_path = settings.database_file()
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        yield db


def row_to_dict(row: aiosqlite.Row | None) -> dict[str, Any] | None:
    """Convert an aiosqlite Row to a plain dict (or None)."""
    if row is None:
        return None
    return {k: row[k] for k in row.keys()}
