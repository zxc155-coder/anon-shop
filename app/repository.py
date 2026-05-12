"""Data-access functions for users, purchases and manuals."""

from __future__ import annotations

from typing import Any

from .db import connect, row_to_dict
from .generator import GeneratedAccount

# --- Users -----------------------------------------------------------------

async def ensure_user(
    telegram_id: int,
    *,
    username: str | None = None,
    first_name: str | None = None,
    last_name: str | None = None,
) -> dict[str, Any]:
    """Insert the user if missing, otherwise refresh their profile info. Returns the row."""
    async with connect() as db:
        await db.execute(
            """
            INSERT INTO users (telegram_id, username, first_name, last_name)
                 VALUES (?, ?, ?, ?)
            ON CONFLICT(telegram_id) DO UPDATE SET
                username = COALESCE(excluded.username, users.username),
                first_name = COALESCE(excluded.first_name, users.first_name),
                last_name = COALESCE(excluded.last_name, users.last_name)
            """,
            (telegram_id, username, first_name, last_name),
        )
        await db.commit()
        cur = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
        row = await cur.fetchone()
        await cur.close()
        result = row_to_dict(row)
        assert result is not None
        return result


async def get_user(telegram_id: int) -> dict[str, Any] | None:
    async with connect() as db:
        cur = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
        row = await cur.fetchone()
        await cur.close()
        return row_to_dict(row)


async def mark_welcome_given(telegram_id: int) -> None:
    async with connect() as db:
        await db.execute(
            "UPDATE users SET welcome_given = 1 WHERE telegram_id = ?", (telegram_id,)
        )
        await db.commit()


async def add_balance(telegram_id: int, amount: int) -> int:
    """Increment user balance by `amount` and return the new balance."""
    async with connect() as db:
        await db.execute(
            "UPDATE users SET balance = balance + ? WHERE telegram_id = ?",
            (amount, telegram_id),
        )
        cur = await db.execute("SELECT balance FROM users WHERE telegram_id = ?", (telegram_id,))
        row = await cur.fetchone()
        await cur.close()
        await db.commit()
        return int(row["balance"]) if row else 0


async def list_user_ids() -> list[int]:
    async with connect() as db:
        cur = await db.execute("SELECT telegram_id FROM users")
        rows = await cur.fetchall()
        await cur.close()
        return [int(r["telegram_id"]) for r in rows]


# --- Purchases -------------------------------------------------------------

async def record_purchase(
    telegram_id: int,
    *,
    product_id: str,
    category: str,
    price_rub: int,
    limit_rub: int,
    account: GeneratedAccount,
) -> dict[str, Any]:
    """Atomically debit the user's balance and store the purchase. Returns the inserted row.

    Raises ValueError if the user does not have enough balance.
    """
    async with connect() as db:
        await db.execute("BEGIN IMMEDIATE")
        try:
            cur = await db.execute(
                "SELECT balance FROM users WHERE telegram_id = ?",
                (telegram_id,),
            )
            row = await cur.fetchone()
            await cur.close()
            if row is None:
                raise ValueError("user_not_found")
            current_balance = int(row["balance"])
            if current_balance < price_rub:
                raise ValueError("insufficient_balance")

            await db.execute(
                "UPDATE users SET balance = balance - ? WHERE telegram_id = ?",
                (price_rub, telegram_id),
            )
            cur = await db.execute(
                """
                INSERT INTO purchases (
                    telegram_id, product_id, category, price_rub, limit_rub,
                    acc_first, acc_last, acc_login, acc_password
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    telegram_id, product_id, category, price_rub, limit_rub,
                    account.first_name, account.last_name, account.login, account.password,
                ),
            )
            purchase_id = cur.lastrowid
            await cur.close()
            cur = await db.execute("SELECT * FROM purchases WHERE id = ?", (purchase_id,))
            inserted = await cur.fetchone()
            await cur.close()
            await db.commit()
            assert inserted is not None
            result = row_to_dict(inserted)
            assert result is not None
            return result
        except Exception:
            await db.rollback()
            raise


async def list_purchases(telegram_id: int, limit: int = 100) -> list[dict[str, Any]]:
    async with connect() as db:
        cur = await db.execute(
            "SELECT * FROM purchases WHERE telegram_id = ? ORDER BY id DESC LIMIT ?",
            (telegram_id, limit),
        )
        rows = await cur.fetchall()
        await cur.close()
        return [d for d in (row_to_dict(r) for r in rows) if d is not None]


# --- Manuals ---------------------------------------------------------------

async def list_manuals() -> list[dict[str, Any]]:
    async with connect() as db:
        cur = await db.execute("SELECT * FROM manuals ORDER BY idx ASC")
        rows = await cur.fetchall()
        await cur.close()
        return [d for d in (row_to_dict(r) for r in rows) if d is not None]


async def set_manual(idx: int, url: str, title: str | None = None) -> None:
    async with connect() as db:
        cur = await db.execute("SELECT title FROM manuals WHERE idx = ?", (idx,))
        existing = await cur.fetchone()
        await cur.close()
        if existing is None:
            await db.execute(
                "INSERT INTO manuals (idx, title, url) VALUES (?, ?, ?)",
                (idx, title or f"Мануал #{idx}", url),
            )
        else:
            await db.execute(
                "UPDATE manuals SET url = ?, title = COALESCE(?, title), "
                "updated_at = datetime('now') WHERE idx = ?",
                (url, title, idx),
            )
        await db.commit()


# --- Stats -----------------------------------------------------------------

async def stats() -> dict[str, Any]:
    """Aggregate basic stats for the admin /stats command."""
    async with connect() as db:
        cur = await db.execute("SELECT COUNT(*) AS c FROM users")
        users_count = (await cur.fetchone())["c"]  # type: ignore[index]
        await cur.close()

        cur = await db.execute("SELECT COUNT(*) AS c, COALESCE(SUM(price_rub), 0) AS r FROM purchases")
        row = await cur.fetchone()
        purchases_count = row["c"]  # type: ignore[index]
        revenue = row["r"]  # type: ignore[index]
        await cur.close()

        cur = await db.execute(
            """
            SELECT date(created_at) AS day, COUNT(*) AS c, SUM(price_rub) AS r
              FROM purchases
             GROUP BY day
             ORDER BY day DESC
             LIMIT 14
            """
        )
        by_day = [row_to_dict(r) for r in await cur.fetchall()]
        await cur.close()

        cur = await db.execute(
            """
            SELECT category, COUNT(*) AS c, SUM(price_rub) AS r
              FROM purchases
             GROUP BY category
             ORDER BY c DESC
            """
        )
        by_category = [row_to_dict(r) for r in await cur.fetchall()]
        await cur.close()

    return {
        "users": int(users_count),
        "purchases": int(purchases_count),
        "revenue": int(revenue or 0),
        "by_day": by_day,
        "by_category": by_category,
    }
