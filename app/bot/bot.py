"""Aiogram bot bootstrap and shared instance accessors."""

from __future__ import annotations

import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from ..catalog import Product
from ..config import get_settings
from ..generator import GeneratedAccount
from . import admin, handlers, texts

logger = logging.getLogger(__name__)

_bot: Bot | None = None
_dispatcher: Dispatcher | None = None


def build_bot() -> Bot:
    """Construct a singleton Bot instance using the configured token."""
    global _bot
    if _bot is not None:
        return _bot
    settings = get_settings()
    if not settings.telegram_bot_token:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN is not set — the bot cannot start without a token."
        )
    _bot = Bot(
        token=settings.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    return _bot


def build_dispatcher() -> Dispatcher:
    """Build and cache a Dispatcher with all routers registered."""
    global _dispatcher
    if _dispatcher is not None:
        return _dispatcher
    dp = Dispatcher()
    dp.include_router(admin.router)
    dp.include_router(handlers.router)
    _dispatcher = dp
    return dp


def get_bot() -> Bot | None:
    return _bot


async def notify_purchase(
    user_id: int,
    *,
    product: Product,
    account: GeneratedAccount,
    balance: int,
) -> None:
    """Send the freshly-bought account credentials to the customer's Telegram chat."""
    bot = get_bot()
    if bot is None:
        logger.warning("notify_purchase called before bot was initialised")
        return
    fmt_balance = f"{balance:,} ₽".replace(",", " ")
    fmt_limit = f"{product.limit_rub:,} ₽".replace(",", " ")
    fmt_price = f"{product.price_rub:,} ₽".replace(",", " ")
    text = (
        f"{texts.PURCHASE_NOTIFY_HEADER}\n\n"
        f"<b>{product.title}</b> · {product.badge}\n"
        f"Лимит: <b>{fmt_limit}</b>\n"
        f"Списано: <b>{fmt_price}</b>\n"
        f"Баланс: <b>{fmt_balance}</b>\n\n"
        "<b>Данные аккаунта:</b>\n"
        f"👤 ФИО: <code>{account.last_name} {account.first_name}</code>\n"
        f"📧 Логин: <code>{account.login}</code>\n"
        f"🔑 Пароль: <code>{account.password}</code>\n\n"
        "Сохрани сообщение — данные также доступны в Web App → «Мои покупки»."
    )
    try:
        await bot.send_message(user_id, text)
    except Exception:
        logger.exception("Failed to send purchase notification to %s", user_id)


async def notify_topup(
    user_id: int,
    *,
    amount_rub: int,
    balance: int,
    token: str = "",
) -> None:
    """Send a Telegram message confirming a successful crypto top-up.

    Falls back to a one-shot Bot client when the long-running bot isn't
    initialised yet (e.g. during webhook handling on a fresh process).
    """
    fmt_amount = f"{amount_rub:,} ₽".replace(",", " ")
    fmt_balance = f"{balance:,} ₽".replace(",", " ")
    text = (
        "✅ <b>Оплата зачислена</b>\n\n"
        f"Получили: <b>{fmt_amount}</b>\n"
        f"Баланс: <b>{fmt_balance}</b>\n\n"
        "Можно покупать аккаунты в Web App → «Аккаунты»."
    )
    bot = get_bot()
    owned_bot: Bot | None = None
    if bot is None and token:
        owned_bot = Bot(
            token=token,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )
        bot = owned_bot
    if bot is None:
        logger.warning("notify_topup: no bot available (token missing)")
        return
    try:
        await bot.send_message(user_id, text)
    except Exception:
        logger.exception("Failed to send topup notification to %s", user_id)
    finally:
        if owned_bot is not None:
            try:
                await owned_bot.session.close()
            except Exception:
                logger.exception("Failed to close one-shot Bot session")
