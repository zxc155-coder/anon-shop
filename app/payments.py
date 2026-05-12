"""AnonimWallet Pay API client and helpers for TON-based top-ups."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import math
from typing import Any

import httpx

from .config import Settings

logger = logging.getLogger(__name__)


class PaymentError(RuntimeError):
    """Raised for any AnonimWallet API failure."""


async def create_invoice(
    *,
    settings: Settings,
    amount_ton: float,
    payload: str,
    description: str,
    callback_url: str,
    ttl_seconds: int = 3600,
) -> dict[str, Any]:
    """Call POST /api/v1/invoice/create and return the parsed JSON response."""
    if not settings.anonimwallet_api_key:
        raise PaymentError("payments_disabled: ANONIMWALLET_API_KEY is not set")
    url = f"{settings.anonimwallet_base_url.rstrip('/')}/api/v1/invoice/create"
    body = {
        "amount": amount_ton,
        "asset": "TON",
        "description": description,
        "payload": payload,
        "callback_url": callback_url,
        "ttl_seconds": ttl_seconds,
    }
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            url,
            json=body,
            headers={"X-API-Key": settings.anonimwallet_api_key},
        )
    if resp.status_code not in (200, 201):
        raise PaymentError(
            f"invoice_create_failed: HTTP {resp.status_code} {resp.text[:200]}"
        )
    return resp.json()


def verify_webhook_signature(api_key: str, raw_body: bytes, sig_header: str) -> bool:
    """Verify the X-AnonimWallet-Signature header against the raw request body."""
    if not api_key or not sig_header:
        return False
    expected = hmac.new(api_key.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, sig_header)


def encode_payload(*, user_id: int, amount_rub: int) -> str:
    """Encode user_id and amount_rub into a compact payload string returned by webhook."""
    return json.dumps({"u": user_id, "r": amount_rub}, separators=(",", ":"))


def decode_payload(payload: str) -> tuple[int, int]:
    """Decode payload back into (user_id, amount_rub). Raises ValueError on bad input."""
    data = json.loads(payload)
    return int(data["u"]), int(data["r"])


def rub_to_ton(amount_rub: int, rate: float) -> float:
    """Convert RUB → TON, rounding up to 2 decimal places to ensure customer pays enough."""
    if rate <= 0:
        raise ValueError("rate_must_be_positive")
    raw = amount_rub / rate
    return math.ceil(raw * 100) / 100
