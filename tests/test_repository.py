"""End-to-end-ish tests for repository + DB interactions."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

from app.catalog import get_product
from app.config import get_settings
from app.db import init_db
from app.generator import generate_account
from app.repository import (
    add_balance,
    ensure_user,
    list_manuals,
    list_purchases,
    record_purchase,
    set_manual,
    stats,
)


@pytest.fixture(autouse=True)
def fresh_db(monkeypatch: pytest.MonkeyPatch) -> None:
    tmp = tempfile.mkdtemp()
    db_path = Path(tmp) / "test.db"
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    monkeypatch.setenv("MANUALS", "Гайд 1|https://t.me/1,Гайд 2|https://t.me/2")
    get_settings.cache_clear()  # type: ignore[attr-defined]
    yield
    get_settings.cache_clear()  # type: ignore[attr-defined]
    try:
        os.unlink(db_path)
    except OSError:
        pass


@pytest.mark.asyncio
async def test_full_purchase_flow() -> None:
    await init_db()
    user = await ensure_user(1000, username="alice", first_name="Alice")
    assert user["balance"] == 0

    new_balance = await add_balance(1000, 5000)
    assert new_balance == 5000

    product = get_product("ys_basic_50k")
    assert product is not None
    acc = generate_account(product)

    purchase = await record_purchase(
        1000,
        product_id=product.id,
        category=product.category,
        price_rub=product.price_rub,
        limit_rub=product.limit_rub,
        account=acc,
    )
    assert purchase["price_rub"] == product.price_rub
    assert purchase["acc_login"] == acc.login

    history = await list_purchases(1000)
    assert len(history) == 1

    s = await stats()
    assert s["users"] == 1
    assert s["purchases"] == 1
    assert s["revenue"] == product.price_rub


@pytest.mark.asyncio
async def test_insufficient_balance_raises() -> None:
    await init_db()
    await ensure_user(2000, first_name="Bob")
    product = get_product("ys_pro_200k")
    assert product is not None
    acc = generate_account(product)
    with pytest.raises(ValueError, match="insufficient_balance"):
        await record_purchase(
            2000,
            product_id=product.id,
            category=product.category,
            price_rub=product.price_rub,
            limit_rub=product.limit_rub,
            account=acc,
        )


@pytest.mark.asyncio
async def test_manuals_seed_and_update() -> None:
    await init_db()
    seeded = await list_manuals()
    assert len(seeded) == 2

    await set_manual(1, "https://t.me/new", "Обновлённый гайд")
    items = await list_manuals()
    titles = {m["title"]: m["url"] for m in items}
    assert titles["Обновлённый гайд"] == "https://t.me/new"
