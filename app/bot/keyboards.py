"""Inline / reply keyboards used by the bot."""

from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    WebAppInfo,
)


def _shop_button(web_app_url: str, screen: str | None = None, text: str = "🛒 Открыть магазин") -> InlineKeyboardButton:
    url = web_app_url if not screen else f"{web_app_url}?screen={screen}"
    return InlineKeyboardButton(text=text, web_app=WebAppInfo(url=url))


def main_menu(web_app_url: str) -> InlineKeyboardMarkup:
    """One big Web App button — like @worksplit_bot."""
    rows: list[list[InlineKeyboardButton]] = []
    if web_app_url:
        rows.append([_shop_button(web_app_url)])
        rows.append(
            [
                _shop_button(web_app_url, "manuals", "📘 Мануалы"),
                _shop_button(web_app_url, "topup", "💰 Пополнить"),
            ]
        )
    else:
        # Fallback when WEB_APP_URL is not configured — degraded mode for local dev.
        rows.append(
            [
                InlineKeyboardButton(text="📘 Мануалы", callback_data="manuals"),
                InlineKeyboardButton(text="💰 Пополнить", callback_data="topup"),
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def cabinet_keyboard(web_app_url: str) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    if web_app_url:
        rows.append([_shop_button(web_app_url)])
    rows.extend(
        [
            [InlineKeyboardButton(text="💰 Пополнить", callback_data="topup")],
            [InlineKeyboardButton(text="🔄 Проверить баланс", callback_data="cabinet")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")],
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def topup_keyboard(web_app_url: str = "") -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    if web_app_url:
        rows.append([_shop_button(web_app_url, "topup", "💰 Пополнить в Web App")])
    rows.extend(
        [
            [InlineKeyboardButton(text="🔄 Проверить баланс", callback_data="cabinet")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")],
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def manuals_keyboard(items: list[dict], web_app_url: str = "") -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    if web_app_url:
        rows.append([_shop_button(web_app_url, "manuals", "📘 Открыть в Web App")])
    rows.extend([[InlineKeyboardButton(text=str(m["title"]), url=str(m["url"]))] for m in items])
    rows.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
