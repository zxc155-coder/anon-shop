"""Admin-only commands (visible to OWNER_TELEGRAM_ID only)."""

from __future__ import annotations

import asyncio
import logging
from typing import cast

from aiogram import Bot, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from ..config import get_settings
from ..repository import (
    add_balance,
    list_user_ids,
    set_manual,
    stats,
)
from . import texts

router = Router(name="admin")
logger = logging.getLogger(__name__)


def _is_owner(message: Message) -> bool:
    settings = get_settings()
    return message.from_user is not None and message.from_user.id == settings.owner_telegram_id


def _fmt_money(value: int) -> str:
    return f"{value:,} ₽".replace(",", " ")


@router.message(Command("add_balance"))
async def cmd_add_balance(message: Message, command: CommandObject, bot: Bot) -> None:
    if not _is_owner(message):
        await message.answer(texts.ADMIN_DENIED)
        return
    args = (command.args or "").split()
    if len(args) != 2:
        await message.answer("Использование: <code>/add_balance &lt;user_id&gt; &lt;сумма&gt;</code>")
        return
    try:
        user_id = int(args[0])
        amount = int(args[1])
    except ValueError:
        await message.answer("user_id и сумма должны быть числами.")
        return
    if amount == 0:
        await message.answer("Сумма не может быть нулевой.")
        return

    new_balance = await add_balance(user_id, amount)
    await message.answer(
        f"✅ Баланс пользователя <code>{user_id}</code> изменён на {_fmt_money(amount)}.\n"
        f"Текущий баланс: <b>{_fmt_money(new_balance)}</b>"
    )

    try:
        await bot.send_message(
            user_id,
            f"💰 Ваш баланс пополнен на <b>{_fmt_money(amount)}</b>.\n"
            f"Текущий баланс: <b>{_fmt_money(new_balance)}</b>",
        )
    except TelegramAPIError as exc:
        logger.warning("Failed to notify user %s about balance change: %s", user_id, exc)


@router.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    if not _is_owner(message):
        await message.answer(texts.ADMIN_DENIED)
        return
    s = await stats()
    lines = [
        "<b>📊 Статистика</b>\n",
        f"👤 Пользователей: <b>{s['users']}</b>",
        f"🧾 Покупок: <b>{s['purchases']}</b>",
        f"💵 Выручка: <b>{_fmt_money(int(s['revenue']))}</b>",
    ]
    if s["by_category"]:
        lines.append("\n<b>По категориям:</b>")
        for row in s["by_category"]:
            cat = row["category"]
            lines.append(f"• {cat}: {row['c']} шт · {_fmt_money(int(row['r'] or 0))}")
    if s["by_day"]:
        lines.append("\n<b>По дням (последние 14):</b>")
        for row in s["by_day"]:
            lines.append(
                f"• {row['day']}: {row['c']} шт · {_fmt_money(int(row['r'] or 0))}"
            )
    await message.answer("\n".join(lines))


@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, command: CommandObject, bot: Bot) -> None:
    if not _is_owner(message):
        await message.answer(texts.ADMIN_DENIED)
        return
    text = command.args
    if not text:
        await message.answer(
            "Использование: <code>/broadcast &lt;текст&gt;</code>\n"
            "Можно использовать HTML-разметку."
        )
        return

    user_ids = await list_user_ids()
    await message.answer(f"📣 Рассылка стартует — {len(user_ids)} получателей.")

    sent = 0
    failed = 0
    for uid in user_ids:
        try:
            await bot.send_message(uid, text)
            sent += 1
        except TelegramAPIError as exc:
            failed += 1
            logger.info("Broadcast skipped %s: %s", uid, exc)
        await asyncio.sleep(0.05)  # gentle rate-limit
    await message.answer(f"✅ Отправлено: {sent} · ❌ Ошибок: {failed}")


@router.message(Command("set_manual"))
async def cmd_set_manual(message: Message, command: CommandObject) -> None:
    if not _is_owner(message):
        await message.answer(texts.ADMIN_DENIED)
        return
    args = (command.args or "").split(maxsplit=2)
    if len(args) < 2:
        await message.answer(
            "Использование: <code>/set_manual &lt;индекс&gt; &lt;url&gt; [название]</code>"
        )
        return
    try:
        idx = int(args[0])
    except ValueError:
        await message.answer("Индекс должен быть числом.")
        return
    url = args[1]
    title = args[2] if len(args) > 2 else None
    await set_manual(idx, url, title)
    await message.answer(f"✅ Мануал #{idx} обновлён.")


@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    if not _is_owner(message):
        await message.answer(texts.ADMIN_DENIED)
        return
    await message.answer(
        "<b>🛠 Админ-команды</b>\n\n"
        "• <code>/add_balance &lt;user_id&gt; &lt;сумма&gt;</code> — изменить баланс\n"
        "• <code>/stats</code> — статистика\n"
        "• <code>/broadcast &lt;текст&gt;</code> — рассылка\n"
        "• <code>/set_manual &lt;индекс&gt; &lt;url&gt; [название]</code> — обновить мануал"
    )


# Stop linters from removing `cast` if it is unused above.
_ = cast
