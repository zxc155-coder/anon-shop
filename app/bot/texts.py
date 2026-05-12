"""Plain-text strings used by the bot (kept in one place for easy tweaks)."""

from __future__ import annotations


def welcome_text(first_name: str, manual_url: str, owner_username: str) -> str:
    return (
        f"👋 <b>Привет, {first_name}!</b>\n\n"
        "Магазин аккаунтов: <b>Яндекс Сплит</b> и <b>Wildberries</b>.\n"
        "Все покупки — в Web App, кнопка ниже.\n\n"
        f"📘 Перед стартом: <a href=\"{manual_url}\">мануал «С чего начать»</a>\n"
        f"💬 Поддержка и пополнение: @{owner_username}"
    )


def manuals_intro() -> str:
    return (
        "<b>📘 Мануалы и гайды</b>\n\n"
        "Подборка инструкций — выбирай нужный раздел:"
    )


def balance_text(balance: int, owner_username: str) -> str:
    return (
        f"<b>💼 Личный кабинет</b>\n\n"
        f"Баланс: <b>{balance:,} ₽</b>\n\n"
        f"Пополнение — у владельца @{owner_username}.\n"
        "Покупки оформляются в Web App."
    ).replace(",", " ")


def topup_text(owner_username: str) -> str:
    return (
        "<b>💰 Пополнение баланса</b>\n\n"
        f"Свяжитесь с владельцем: @{owner_username}\n"
        "Переведите нужную сумму и пришлите чек.\n\n"
        "После зачисления нажмите /start или «Проверить баланс»."
    )


PURCHASE_NOTIFY_HEADER = "🟢 <b>Покупка прошла успешно!</b>"
ADMIN_DENIED = "Команда доступна только владельцу."
