"""FastAPI routes powering the Web App."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import BaseModel, Field

from .auth import InitDataError, WebAppUser, authenticate
from .catalog import CATALOG, TIER_META, get_product
from .config import Settings, get_settings
from .generator import generate_account
from .repository import (
    ensure_user,
    get_user,
    list_manuals,
    list_purchases,
    record_purchase,
)

router = APIRouter()
logger = logging.getLogger(__name__)


# --- Dependencies ----------------------------------------------------------

async def current_user(
    request: Request,
    x_telegram_init_data: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> WebAppUser:
    """Validate the Telegram WebApp initData header and return the authenticated user."""
    init_data = x_telegram_init_data or request.query_params.get("init_data") or ""
    try:
        user, _ = authenticate(init_data, settings.telegram_bot_token)
    except InitDataError as exc:
        logger.info("WebApp auth rejected: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"telegram_auth_failed: {exc}",
        ) from exc

    # Mirror the Telegram profile into the local DB so the WebApp / bot stay in sync.
    await ensure_user(
        telegram_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name,
    )
    return user


# --- Schemas ---------------------------------------------------------------

class ProductOut(BaseModel):
    id: str
    category: str
    tier: str
    title: str
    badge: str
    limit_rub: int = Field(serialization_alias="limit")
    price_rub: int = Field(serialization_alias="price")
    description: str


class TierOut(BaseModel):
    id: str
    title: str
    subtitle: str
    color: str


class ManualOut(BaseModel):
    idx: int
    title: str
    url: str


class MeOut(BaseModel):
    id: int
    first_name: str
    last_name: str | None = None
    username: str | None = None
    balance: int
    owner_username: str
    web_app_url: str


class PurchaseRequest(BaseModel):
    product_id: str


class PurchaseOut(BaseModel):
    id: int
    product_id: str
    category: str
    price_rub: int
    limit_rub: int
    first_name: str
    last_name: str
    login: str
    password: str
    created_at: str
    balance_after: int


class PurchaseHistoryItem(BaseModel):
    id: int
    product_id: str
    category: str
    price_rub: int
    limit_rub: int
    first_name: str
    last_name: str
    login: str
    password: str
    created_at: str


# --- Routes ----------------------------------------------------------------

@router.get("/api/catalog", response_model=list[ProductOut])
async def catalog_endpoint() -> list[ProductOut]:
    return [
        ProductOut(
            id=p.id,
            category=p.category,
            tier=p.tier,
            title=p.title,
            badge=p.badge,
            limit_rub=p.limit_rub,
            price_rub=p.price_rub,
            description=p.description,
        )
        for p in CATALOG
    ]


@router.get("/api/tiers", response_model=list[TierOut])
async def tiers_endpoint() -> list[TierOut]:
    return [
        TierOut(id=tier_id, title=meta["title"], subtitle=meta["subtitle"], color=meta["color"])
        for tier_id, meta in TIER_META.items()
    ]


@router.get("/api/manuals", response_model=list[ManualOut])
async def manuals_endpoint() -> list[ManualOut]:
    rows = await list_manuals()
    return [
        ManualOut(idx=int(r["idx"]), title=str(r["title"]), url=str(r["url"]))
        for r in rows
    ]


@router.get("/api/me", response_model=MeOut)
async def me_endpoint(
    user: WebAppUser = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> MeOut:
    stored = await get_user(user.id)
    balance = int(stored["balance"]) if stored else 0
    return MeOut(
        id=user.id,
        first_name=user.first_name,
        last_name=user.last_name,
        username=user.username,
        balance=balance,
        owner_username=settings.owner_username,
        web_app_url=settings.web_app_url,
    )


@router.post("/api/purchase", response_model=PurchaseOut)
async def purchase_endpoint(
    payload: PurchaseRequest,
    user: WebAppUser = Depends(current_user),
) -> PurchaseOut:
    product = get_product(payload.product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="product_not_found")

    account = generate_account(product)
    try:
        purchase = await record_purchase(
            user.id,
            product_id=product.id,
            category=product.category,
            price_rub=product.price_rub,
            limit_rub=product.limit_rub,
            account=account,
        )
    except ValueError as exc:
        code = str(exc)
        if code == "insufficient_balance":
            raise HTTPException(status_code=402, detail="insufficient_balance") from exc
        raise HTTPException(status_code=400, detail=code) from exc

    refreshed = await get_user(user.id)
    balance_after = int(refreshed["balance"]) if refreshed else 0

    # Mirror to Telegram chat asynchronously (best-effort, never blocks the response).
    try:
        from .bot.bot import notify_purchase

        await notify_purchase(user.id, product=product, account=account, balance=balance_after)
    except Exception:  # pragma: no cover - we never want to fail the purchase API on notify
        logger.exception("Failed to notify Telegram chat about purchase")

    return PurchaseOut(
        id=int(purchase["id"]),
        product_id=str(purchase["product_id"]),
        category=str(purchase["category"]),
        price_rub=int(purchase["price_rub"]),
        limit_rub=int(purchase["limit_rub"]),
        first_name=str(purchase["acc_first"]),
        last_name=str(purchase["acc_last"]),
        login=str(purchase["acc_login"]),
        password=str(purchase["acc_password"]),
        created_at=str(purchase["created_at"]),
        balance_after=balance_after,
    )


@router.get("/api/purchases", response_model=list[PurchaseHistoryItem])
async def purchases_endpoint(user: WebAppUser = Depends(current_user)) -> list[PurchaseHistoryItem]:
    rows = await list_purchases(user.id)
    return [
        PurchaseHistoryItem(
            id=int(r["id"]),
            product_id=str(r["product_id"]),
            category=str(r["category"]),
            price_rub=int(r["price_rub"]),
            limit_rub=int(r["limit_rub"]),
            first_name=str(r["acc_first"]),
            last_name=str(r["acc_last"]),
            login=str(r["acc_login"]),
            password=str(r["acc_password"]),
            created_at=str(r["created_at"]),
        )
        for r in rows
    ]


@router.get("/api/health")
async def health() -> dict[str, Any]:
    return {"status": "ok"}
