"""Tests for Telegram WebApp initData verification."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

import pytest

from app.auth import InitDataError, authenticate, verify_init_data

BOT_TOKEN = "123456:TEST-token-VALUE"


def _build_init_data(user: dict, auth_date: int | None = None, token: str = BOT_TOKEN) -> str:
    auth_date = auth_date if auth_date is not None else int(time.time())
    pairs = {
        "auth_date": str(auth_date),
        "query_id": "AAH123",
        "user": json.dumps(user, separators=(",", ":")),
    }
    data_check = "\n".join(f"{k}={pairs[k]}" for k in sorted(pairs.keys()))
    secret = hmac.new(b"WebAppData", token.encode("utf-8"), hashlib.sha256).digest()
    digest = hmac.new(secret, data_check.encode("utf-8"), hashlib.sha256).hexdigest()
    pairs["hash"] = digest
    return urlencode(pairs)


def test_valid_init_data_passes() -> None:
    payload = _build_init_data({"id": 42, "first_name": "Иван", "username": "ivan"})
    user, parsed = authenticate(payload, BOT_TOKEN)
    assert user.id == 42
    assert user.first_name == "Иван"
    assert user.username == "ivan"
    assert "hash" not in parsed


def test_hash_mismatch_is_rejected() -> None:
    payload = _build_init_data({"id": 1, "first_name": "X"}, token="other-token")
    with pytest.raises(InitDataError):
        verify_init_data(payload, BOT_TOKEN)


def test_expired_init_data_is_rejected() -> None:
    long_ago = int(time.time()) - 7 * 86_400
    payload = _build_init_data({"id": 1, "first_name": "X"}, auth_date=long_ago)
    with pytest.raises(InitDataError):
        verify_init_data(payload, BOT_TOKEN)


def test_empty_init_data_is_rejected() -> None:
    with pytest.raises(InitDataError):
        verify_init_data("", BOT_TOKEN)


def test_missing_token_is_rejected() -> None:
    payload = _build_init_data({"id": 1, "first_name": "X"})
    with pytest.raises(InitDataError):
        verify_init_data(payload, "")
