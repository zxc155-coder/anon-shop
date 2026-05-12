"""Aiogram message / callback handlers for the customer-facing flow."""

from __future__ import annotations

import logging
from typing import Any

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    CallbackQuery,
    InaccessibleMessage,
    Message,
)

from ..config import Settings, get_settings
from ..repository import (
    ensure_user,
    get_user,
    list_manuals,
    mark_welcome_given,
)
from . import keyboards, texts

router = Router(name="customer")
logger = logging.getLogger(__name__)


def _settings() -> Settings:
    return get_settings()


async def _show(callback: CallbackQuery, text: str, **kwargs: Any) -> None:
    """Edit the current message in-place; fall back to a new message if not possible."""
    target = callback.message
    if target is None or isinstance(target, InaccessibleMessage):
        bot = callback.bot
        if bot is not None and callback.from_user is not None:
            await bot.send_message(callback.from_user.id, text, **kwargs)
        return
    try:
        await target.edit_text(text, **kwargs)
    except Exception:
        await target.answer(text, **kwargs)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    settings = _settings()
    if message.from_user is None:
        return
    await ensure_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name,
    )
    await _send_welcome(message, settings)


async def _send_welcome(message: Message, settings: Settings) -> None:
    if message.from_user is None:
        return
    user_row = await get_user(message.from_user.id)
    first_name = message.from_user.first_name or "друг"

    text = texts.welcome_text(first_name, settings.welcome_manual_url, settings.owner_username)
    await message.answer(
        text,
        reply_markup=keyboards.main_menu(settings.web_app_url),
        disable_web_page_preview=True,
    )

    if user_row and not user_row["welcome_given"]:
        await mark_welcome_given(message.from_user.id)


@router.callback_query(F.data == "back_main")
async def cb_back_main(callback: CallbackQuery) -> None:
    settings = _settings()
    if callback.from_user is None:
        await callback.answer()
        return
    text = texts.welcome_text(
        callback.from_user.first_name or "друг",
        settings.welcome_manual_url,
        settings.owner_username,
    )
    await _show(
        callback,
        text,
        reply_markup=keyboards.main_menu(settings.web_app_url),
        disable_web_page_preview=True,
    )
    await callback.answer()


@router.callback_query(F.data == "manuals")
async def cb_manuals(callback: CallbackQuery) -> None:
    settings = _settings()
    items = await list_manuals()
    if not items:
        await callback.answer("Мануалы пока не загружены", show_alert=True)
        return
    await _show(
        callback,
        texts.manuals_intro(),
        reply_markup=keyboards.manuals_keyboard(items, settings.web_app_url),
        disable_web_page_preview=True,
    )
    await callback.answer()


@router.callback_query(F.data == "cabinet")
async def cb_cabinet(callback: CallbackQuery) -> None:
    settings = _settings()
    if callback.from_user is None:
        await callback.answer()
        return
    user_row = await ensure_user(
        telegram_id=callback.from_user.id,
        username=callback.from_user.username,
        first_name=callback.from_user.first_name,
        last_name=callback.from_user.last_name,
    )
    balance = int(user_row["balance"])
    text = texts.balance_text(balance, settings.owner_username)
    await _show(callback, text, reply_markup=keyboards.cabinet_keyboard(settings.web_app_url))
    await callback.answer("Баланс обновлён")


@router.callback_query(F.data == "topup")
async def cb_topup(callback: CallbackQuery) -> None:
    settings = _settings()
    text = texts.topup_text(settings.owner_username)
    await _show(callback, text, reply_markup=keyboards.topup_keyboard(settings.web_app_url))
    await callback.answer()


@router.message(Command("balance"))
async def cmd_balance(message: Message) -> None:
    settings = _settings()
    if message.from_user is None:
        return
    user_row = await ensure_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name,
    )
    balance = int(user_row["balance"])
    await message.answer(
        texts.balance_text(balance, settings.owner_username),
        reply_markup=keyboards.cabinet_keyboard(settings.web_app_url),
    )


@router.message(Command("manuals"))
async def cmd_manuals(message: Message) -> None:
    settings = _settings()
    items = await list_manuals()
    if not items:
        await message.answer("Мануалы пока не загружены.")
        return
    await message.answer(
        texts.manuals_intro(),
        reply_markup=keyboards.manuals_keyboard(items, settings.web_app_url),
        disable_web_page_preview=True,
    )


@router.message(Command("shop"))
async def cmd_shop(message: Message) -> None:
    settings = _settings()
    if not settings.web_app_url:
        await message.answer("Web App пока не настроен. Свяжитесь с владельцем.")
        return
    await message.answer(
        "🛒 Жми кнопку ниже — откроется магазин аккаунтов.",
        reply_markup=keyboards.main_menu(settings.web_app_url),
    )
