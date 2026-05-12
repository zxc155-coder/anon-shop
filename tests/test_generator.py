"""Tests for the random account generator."""

from __future__ import annotations

import re

from app.catalog import CATALOG, get_product, products_by_category
from app.generator import generate_account


def test_catalog_has_expected_tiers() -> None:
    ids = {p.id for p in CATALOG}
    assert {"ys_basic_50k", "ys_pro_100k", "ys_pro_150k", "ys_pro_200k", "wb_basic_50k"} <= ids


def test_yandex_split_login_format() -> None:
    product = get_product("ys_pro_100k")
    assert product is not None
    for _ in range(20):
        acc = generate_account(product)
        assert acc.login.startswith("split")
        assert acc.login.endswith("@yandex.ru")
        assert re.match(r"^split[a-z]+_\d@yandex\.ru$", acc.login)
        assert acc.balance == product.limit_rub
        assert acc.category == "yandex_split"
        assert 8 <= len(acc.password) <= 10


def test_wb_login_format() -> None:
    product = get_product("wb_basic_50k")
    assert product is not None
    for _ in range(20):
        acc = generate_account(product)
        assert acc.login.startswith("wb_")
        assert acc.login.endswith("@mail.ru")
        assert acc.balance == 50_000
        assert acc.category == "wb"


def test_password_is_alphanumeric() -> None:
    product = get_product("ys_basic_50k")
    assert product is not None
    for _ in range(50):
        acc = generate_account(product)
        assert acc.password.isalnum()
        assert acc.password.isascii()


def test_products_by_category_sorted_by_limit() -> None:
    items = products_by_category("yandex_split")
    assert [p.limit_rub for p in items] == sorted(p.limit_rub for p in items)
