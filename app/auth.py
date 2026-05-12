"""Telegram WebApp initData verification.

Reference: https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import parse_qsl


class InitDataError(ValueError):
    """Raised when initData validation fails."""


@dataclass(frozen=True)
class WebAppUser:
    """Parsed `user` object from initData."""

    id: int
    first_name: str
    last_name: str | None
    username: str | None
    language_code: str | None

    @classmethod
    def from_json(cls, raw: str) -> WebAppUser:
        data = json.loads(raw)
        return cls(
            id=int(data["id"]),
            first_name=str(data.get("first_name", "")),
            last_name=data.get("last_name"),
            username=data.get("username"),
            language_code=data.get("language_code"),
        )


def verify_init_data(
    init_data: str,
    bot_token: str,
    *,
    max_age_seconds: int = 86_400,
) -> dict[str, str]:
    """Validate `initData` from Telegram Web App and return the parsed key/value mapping.

    Raises InitDataError on any validation problem.
    """
    if not init_data:
        raise InitDataError("empty initData")
    if not bot_token:
        raise InitDataError("bot token is not configured")

    pairs = dict(parse_qsl(init_data, keep_blank_values=True, strict_parsing=False))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        raise InitDataError("hash field missing")

    data_check_string = "\n".join(f"{k}={pairs[k]}" for k in sorted(pairs.keys()))

    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    computed = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()

    if not hmac.compare_digest(computed, received_hash):
        raise InitDataError("hash mismatch")

    auth_date_raw = pairs.get("auth_date")
    if auth_date_raw is not None:
        try:
            auth_date = int(auth_date_raw)
        except ValueError as exc:
            raise InitDataError("invalid auth_date") from exc
        if max_age_seconds > 0 and (time.time() - auth_date) > max_age_seconds:
            raise InitDataError("initData expired")

    return pairs


def extract_user(parsed: dict[str, str]) -> WebAppUser:
    """Extract the `user` object from parsed initData."""
    raw_user = parsed.get("user")
    if not raw_user:
        raise InitDataError("user field missing")
    try:
        return WebAppUser.from_json(raw_user)
    except Exception as exc:
        raise InitDataError("malformed user field") from exc


def authenticate(init_data: str, bot_token: str) -> tuple[WebAppUser, dict[str, Any]]:
    """Full pipeline — validate and return (user, parsed_init_data)."""
    parsed = verify_init_data(init_data, bot_token)
    user = extract_user(parsed)
    return user, parsed
