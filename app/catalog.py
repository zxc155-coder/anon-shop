"""Product catalog, tier metadata and selling-screen texts.

The structures here are intentionally plain dictionaries / dataclasses so that the
owner can tweak prices, limits, and copy without touching the rest of the codebase.

Tiers (set by the user):

* ``wb`` — Wildberries аккаунты до 50 000 ₽.
* ``split_basic`` — обычный Яндекс Сплит до 50 000 ₽.
* ``split_improved`` — улучшенный Яндекс Сплит до 200 000 ₽.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

CategoryId = Literal["yandex_split", "wb"]
TierId = Literal["split_basic", "split_improved", "wb"]


@dataclass(frozen=True)
class Product:
    """Single buyable account tier."""

    id: str
    category: CategoryId
    tier: TierId
    title: str
    limit_rub: int
    price_rub: int
    badge: str = ""
    description: str = ""


def _badge_for_limit(limit_rub: int) -> str:
    """Return a compact «15к» / «150к» style badge for the limit."""
    if limit_rub >= 1000:
        return f"{limit_rub // 1000}к"
    return f"{limit_rub}"


# --- Catalog ----------------------------------------------------------------
# Каждый тариф расширили несколькими вариантами лимита, чтобы пользователь видел
# больше «свежих» аккаунтов и мог выбрать подходящую сумму.

CATALOG: list[Product] = [
    # ---------------- Яндекс Сплит · Обычный (до 50 000 ₽) -----------------
    Product(
        id="ys_basic_10k",
        category="yandex_split",
        tier="split_basic",
        title="Яндекс Сплит",
        limit_rub=10_000,
        price_rub=1_200,
        badge=_badge_for_limit(10_000),
        description="Стартовый аккаунт Сплита для небольших покупок.",
    ),
    Product(
        id="ys_basic_20k",
        category="yandex_split",
        tier="split_basic",
        title="Яндекс Сплит",
        limit_rub=20_000,
        price_rub=1_700,
        badge=_badge_for_limit(20_000),
        description="Базовый аккаунт Сплита — комфортный лимит для повседневных заказов.",
    ),
    Product(
        id="ys_basic_30k",
        category="yandex_split",
        tier="split_basic",
        title="Яндекс Сплит",
        limit_rub=30_000,
        price_rub=2_100,
        badge=_badge_for_limit(30_000),
        description="Удобный лимит — берут под средние корзины и подарки.",
    ),
    Product(
        id="ys_basic_40k",
        category="yandex_split",
        tier="split_basic",
        title="Яндекс Сплит",
        limit_rub=40_000,
        price_rub=2_400,
        badge=_badge_for_limit(40_000),
        description="Расширенный лимит — подходит для техники и крупных покупок.",
    ),
    Product(
        id="ys_basic_50k",
        category="yandex_split",
        tier="split_basic",
        title="Яндекс Сплит",
        limit_rub=50_000,
        price_rub=2_700,
        badge=_badge_for_limit(50_000),
        description="Максимум обычного тарифа Сплита — 50 000 ₽ под любые заказы.",
    ),
    # ---------------- Яндекс Сплит · Улучшенный (до 200 000 ₽) --------------
    Product(
        id="ys_pro_75k",
        category="yandex_split",
        tier="split_improved",
        title="Яндекс Сплит",
        limit_rub=75_000,
        price_rub=3_200,
        badge=_badge_for_limit(75_000),
        description="Улучшенный тариф — стартовый лимит для крупных корзин.",
    ),
    Product(
        id="ys_pro_100k",
        category="yandex_split",
        tier="split_improved",
        title="Яндекс Сплит",
        limit_rub=100_000,
        price_rub=3_700,
        badge=_badge_for_limit(100_000),
        description="Расширенный лимит — комфортно под бытовую технику и оптовые заказы.",
    ),
    Product(
        id="ys_pro_125k",
        category="yandex_split",
        tier="split_improved",
        title="Яндекс Сплит",
        limit_rub=125_000,
        price_rub=4_300,
        badge=_badge_for_limit(125_000),
        description="Высокий лимит — берут под крупные одноразовые заказы.",
    ),
    Product(
        id="ys_pro_150k",
        category="yandex_split",
        tier="split_improved",
        title="Яндекс Сплит",
        limit_rub=150_000,
        price_rub=4_800,
        badge=_badge_for_limit(150_000),
        description="Премиум-лимит для крупных корзин и оптовых закупок.",
    ),
    Product(
        id="ys_pro_175k",
        category="yandex_split",
        tier="split_improved",
        title="Яндекс Сплит",
        limit_rub=175_000,
        price_rub=5_200,
        badge=_badge_for_limit(175_000),
        description="Один из топовых лимитов — почти максимум, удобная цена.",
    ),
    Product(
        id="ys_pro_200k",
        category="yandex_split",
        tier="split_improved",
        title="Яндекс Сплит",
        limit_rub=200_000,
        price_rub=5_700,
        badge=_badge_for_limit(200_000),
        description="Максимум улучшенного Сплита — для бизнес-задач и закупа.",
    ),
    # ---------------- Wildberries (до 50 000 ₽) -----------------------------
    Product(
        id="wb_basic_10k",
        category="wb",
        tier="wb",
        title="Wildberries",
        limit_rub=10_000,
        price_rub=1_300,
        badge=_badge_for_limit(10_000),
        description="Аккаунт WB со стартовым лимитом — для тестовых закупок.",
    ),
    Product(
        id="wb_basic_20k",
        category="wb",
        tier="wb",
        title="Wildberries",
        limit_rub=20_000,
        price_rub=1_800,
        badge=_badge_for_limit(20_000),
        description="Базовый аккаунт WB — комфортный лимит под повседневные заказы.",
    ),
    Product(
        id="wb_basic_30k",
        category="wb",
        tier="wb",
        title="Wildberries",
        limit_rub=30_000,
        price_rub=2_200,
        badge=_badge_for_limit(30_000),
        description="Удобный лимит WB — для подарков, одежды, техники.",
    ),
    Product(
        id="wb_basic_40k",
        category="wb",
        tier="wb",
        title="Wildberries",
        limit_rub=40_000,
        price_rub=2_500,
        badge=_badge_for_limit(40_000),
        description="Расширенный лимит WB — берут под крупные заказы.",
    ),
    Product(
        id="wb_basic_50k",
        category="wb",
        tier="wb",
        title="Wildberries",
        limit_rub=50_000,
        price_rub=2_800,
        badge=_badge_for_limit(50_000),
        description="Максимум по WB — 50 000 ₽ готовых к оплате.",
    ),
]


def get_product(product_id: str) -> Product | None:
    """Look up a product by its catalog id."""
    for product in CATALOG:
        if product.id == product_id:
            return product
    return None


def products_by_category(category: CategoryId) -> list[Product]:
    """Return all products belonging to a category, ordered by limit."""
    return sorted([p for p in CATALOG if p.category == category], key=lambda p: p.limit_rub)


def products_by_tier(tier: TierId) -> list[Product]:
    """Return all products belonging to a tier, ordered by limit."""
    return sorted([p for p in CATALOG if p.tier == tier], key=lambda p: p.limit_rub)


# --- Tier metadata ---------------------------------------------------------
# Used by the WebApp segmented control on the «Аккаунты» tab.
TIER_META: dict[TierId, dict[str, str]] = {
    "split_basic": {
        "title": "Сплит обычный",
        "subtitle": "От 10 000 ₽ до 50 000 ₽",
        "color": "blue",
    },
    "split_improved": {
        "title": "Сплит улучшенный",
        "subtitle": "От 75 000 ₽ до 200 000 ₽",
        "color": "purple",
    },
    "wb": {
        "title": "Wildberries",
        "subtitle": "От 10 000 ₽ до 50 000 ₽",
        "color": "pink",
    },
}


# --- Selling screens -------------------------------------------------------
# Lightweight inline copy used in the bot (Web App carries the full UX).
SELLING_SCREENS: dict[CategoryId, str] = {
    "yandex_split": (
        "<b>🟡 Яндекс Сплит — почему его берут</b>\n\n"
        "✅ Работает с: <b>Ozon</b>, <b>Wildberries</b>, <b>Яндекс.Маркет</b>\n"
        "✅ Высокий лимит одобрения — до <b>200 000 ₽</b>\n"
        "✅ Без подтверждения фото паспорта\n"
        "✅ Быстрая замена при блокировке\n\n"
        "Открой Web App и выбери лимит."
    ),
    "wb": (
        "<b>🟣 Wildberries — для селлеров и закупщиков</b>\n\n"
        "✅ Лимит до <b>50 000 ₽</b>, готовый к оплате\n"
        "✅ Подходит для тестовых закупок и оптовых заказов\n"
        "✅ Быстрая выдача данных сразу после оплаты\n\n"
        "Открой Web App, чтобы оформить."
    ),
}


CATEGORY_TITLES: dict[CategoryId, str] = {
    "yandex_split": "Яндекс Сплит",
    "wb": "Wildberries",
}
