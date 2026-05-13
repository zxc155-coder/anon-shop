"""Product catalog, tier metadata and selling-screen texts.

The structures here are intentionally plain dictionaries / dataclasses so that the
owner can tweak prices, limits, and copy without touching the rest of the codebase.

Tiers (set by the user):

* ``wb`` — Wildberries аккаунты до 50 000 ₽.
* ``split_basic`` — обычный Яндекс Сплит до 50 000 ₽.
* ``split_improved`` — улучшенный Яндекс Сплит до 200 000 ₽.
* ``ozon`` — Ozon рассрочка (Pay-Later) до 60 000 ₽.
* ``tinkoff_dolyami`` — Тинькофф Долями / split-сервисы до 30 000 ₽.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

CategoryId = Literal["yandex_split", "wb", "ozon", "tinkoff"]
TierId = Literal["split_basic", "split_improved", "wb", "ozon", "tinkoff_dolyami"]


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
    highlight: str = ""  # optional "хит", "новинка", "топ"


def _badge_for_limit(limit_rub: int) -> str:
    """Return a compact «15к» / «150к» style badge for the limit."""
    if limit_rub >= 1000:
        return f"{limit_rub // 1000}к"
    return f"{limit_rub}"


# --- Catalog ----------------------------------------------------------------
# Каждый тариф расширен — даём пользователю больше «свежих» лимитов и
# возможность точно подобрать сумму под нужную покупку.

CATALOG: list[Product] = [
    # ---------------- Яндекс Сплит · Обычный (до 50 000 ₽) -----------------
    Product(
        id="ys_basic_5k",
        category="yandex_split",
        tier="split_basic",
        title="Яндекс Сплит",
        limit_rub=5_000,
        price_rub=900,
        badge=_badge_for_limit(5_000),
        description="Мини-лимит Сплита — для теста и быстрых покупок.",
        highlight="новинка",
    ),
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
        id="ys_basic_15k",
        category="yandex_split",
        tier="split_basic",
        title="Яндекс Сплит",
        limit_rub=15_000,
        price_rub=1_450,
        badge=_badge_for_limit(15_000),
        description="Чаще всего берут под подарки и одежду.",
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
        highlight="хит",
    ),
    Product(
        id="ys_basic_25k",
        category="yandex_split",
        tier="split_basic",
        title="Яндекс Сплит",
        limit_rub=25_000,
        price_rub=1_900,
        badge=_badge_for_limit(25_000),
        description="Удобный лимит — для среднего чека на маркетплейсах.",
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
        id="ys_basic_35k",
        category="yandex_split",
        tier="split_basic",
        title="Яндекс Сплит",
        limit_rub=35_000,
        price_rub=2_250,
        badge=_badge_for_limit(35_000),
        description="Лимит под пару заказов техники или одежды.",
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
        id="ys_basic_45k",
        category="yandex_split",
        tier="split_basic",
        title="Яндекс Сплит",
        limit_rub=45_000,
        price_rub=2_550,
        badge=_badge_for_limit(45_000),
        description="Почти полный лимит обычного Сплита — для крупного заказа.",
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
        highlight="топ",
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
        highlight="новинка",
    ),
    Product(
        id="ys_pro_90k",
        category="yandex_split",
        tier="split_improved",
        title="Яндекс Сплит",
        limit_rub=90_000,
        price_rub=3_500,
        badge=_badge_for_limit(90_000),
        description="Удобный шаг лимита — между 75к и 100к.",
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
        highlight="хит",
    ),
    Product(
        id="ys_pro_110k",
        category="yandex_split",
        tier="split_improved",
        title="Яндекс Сплит",
        limit_rub=110_000,
        price_rub=4_000,
        badge=_badge_for_limit(110_000),
        description="Промежуточный лимит — берут под мебель и оргтехнику.",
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
        id="ys_pro_135k",
        category="yandex_split",
        tier="split_improved",
        title="Яндекс Сплит",
        limit_rub=135_000,
        price_rub=4_550,
        badge=_badge_for_limit(135_000),
        description="Лимит для крупных корзин и комплектов техники.",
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
        id="ys_pro_165k",
        category="yandex_split",
        tier="split_improved",
        title="Яндекс Сплит",
        limit_rub=165_000,
        price_rub=5_000,
        badge=_badge_for_limit(165_000),
        description="Высокий лимит — берут под закупку под бизнес.",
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
        highlight="топ",
    ),
    # ---------------- Wildberries (до 50 000 ₽) -----------------------------
    Product(
        id="wb_basic_5k",
        category="wb",
        tier="wb",
        title="Wildberries",
        limit_rub=5_000,
        price_rub=950,
        badge=_badge_for_limit(5_000),
        description="Мини-лимит WB — для проверки доставки и одного заказа.",
        highlight="новинка",
    ),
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
        id="wb_basic_15k",
        category="wb",
        tier="wb",
        title="Wildberries",
        limit_rub=15_000,
        price_rub=1_550,
        badge=_badge_for_limit(15_000),
        description="Удобный лимит WB — под одежду и обувь.",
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
        highlight="хит",
    ),
    Product(
        id="wb_basic_25k",
        category="wb",
        tier="wb",
        title="Wildberries",
        limit_rub=25_000,
        price_rub=2_000,
        badge=_badge_for_limit(25_000),
        description="Удобный лимит WB — под подарки и небольшую технику.",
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
        id="wb_basic_35k",
        category="wb",
        tier="wb",
        title="Wildberries",
        limit_rub=35_000,
        price_rub=2_350,
        badge=_badge_for_limit(35_000),
        description="Расширенный лимит WB — для крупных заказов.",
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
        id="wb_basic_45k",
        category="wb",
        tier="wb",
        title="Wildberries",
        limit_rub=45_000,
        price_rub=2_650,
        badge=_badge_for_limit(45_000),
        description="Почти максимум WB — комфортный лимит под крупную покупку.",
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
        highlight="топ",
    ),
    # ---------------- Ozon Pay-Later (рассрочка Озон) -----------------------
    Product(
        id="ozon_10k",
        category="ozon",
        tier="ozon",
        title="Ozon рассрочка",
        limit_rub=10_000,
        price_rub=1_200,
        badge=_badge_for_limit(10_000),
        description="Стартовая рассрочка Ozon — комфортный лимит для теста.",
        highlight="новинка",
    ),
    Product(
        id="ozon_20k",
        category="ozon",
        tier="ozon",
        title="Ozon рассрочка",
        limit_rub=20_000,
        price_rub=1_700,
        badge=_badge_for_limit(20_000),
        description="Базовый лимит Ozon — техника, одежда, FMCG.",
    ),
    Product(
        id="ozon_30k",
        category="ozon",
        tier="ozon",
        title="Ozon рассрочка",
        limit_rub=30_000,
        price_rub=2_100,
        badge=_badge_for_limit(30_000),
        description="Расширенный лимит Ozon — техника среднего сегмента.",
        highlight="хит",
    ),
    Product(
        id="ozon_45k",
        category="ozon",
        tier="ozon",
        title="Ozon рассрочка",
        limit_rub=45_000,
        price_rub=2_600,
        badge=_badge_for_limit(45_000),
        description="Большой лимит Ozon — под крупные покупки.",
    ),
    Product(
        id="ozon_60k",
        category="ozon",
        tier="ozon",
        title="Ozon рассрочка",
        limit_rub=60_000,
        price_rub=3_100,
        badge=_badge_for_limit(60_000),
        description="Максимум по Ozon — берут под технику и комплекты.",
        highlight="топ",
    ),
    # ---------------- Тинькофф Долями (split-сервис) ------------------------
    Product(
        id="tinkoff_5k",
        category="tinkoff",
        tier="tinkoff_dolyami",
        title="Тинькофф Долями",
        limit_rub=5_000,
        price_rub=850,
        badge=_badge_for_limit(5_000),
        description="Мини-аккаунт Долями — для одного заказа.",
        highlight="новинка",
    ),
    Product(
        id="tinkoff_10k",
        category="tinkoff",
        tier="tinkoff_dolyami",
        title="Тинькофф Долями",
        limit_rub=10_000,
        price_rub=1_250,
        badge=_badge_for_limit(10_000),
        description="Стартовый лимит — подходит для большинства маркетплейсов.",
    ),
    Product(
        id="tinkoff_15k",
        category="tinkoff",
        tier="tinkoff_dolyami",
        title="Тинькофф Долями",
        limit_rub=15_000,
        price_rub=1_500,
        badge=_badge_for_limit(15_000),
        description="Расширенный лимит — для одежды и техники.",
        highlight="хит",
    ),
    Product(
        id="tinkoff_20k",
        category="tinkoff",
        tier="tinkoff_dolyami",
        title="Тинькофф Долями",
        limit_rub=20_000,
        price_rub=1_750,
        badge=_badge_for_limit(20_000),
        description="Комфортный лимит — под средние корзины.",
    ),
    Product(
        id="tinkoff_30k",
        category="tinkoff",
        tier="tinkoff_dolyami",
        title="Тинькофф Долями",
        limit_rub=30_000,
        price_rub=2_200,
        badge=_badge_for_limit(30_000),
        description="Максимум Долями — для крупных одноразовых заказов.",
        highlight="топ",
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
        "title": "Сплит",
        "subtitle": "5к–50к ₽",
        "color": "blue",
    },
    "split_improved": {
        "title": "Сплит PRO",
        "subtitle": "75к–200к ₽",
        "color": "purple",
    },
    "wb": {
        "title": "Wildberries",
        "subtitle": "5к–50к ₽",
        "color": "pink",
    },
    "ozon": {
        "title": "Ozon",
        "subtitle": "10к–60к ₽",
        "color": "orange",
    },
    "tinkoff_dolyami": {
        "title": "Долями",
        "subtitle": "5к–30к ₽",
        "color": "green",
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
    "ozon": (
        "<b>🟠 Ozon рассрочка — Pay-Later</b>\n\n"
        "✅ Лимит до <b>60 000 ₽</b>\n"
        "✅ Без проверки кредитной истории\n"
        "✅ Подходит под технику, бытовые товары\n\n"
        "Открой Web App, чтобы выбрать лимит."
    ),
    "tinkoff": (
        "<b>🟢 Тинькофф Долями</b>\n\n"
        "✅ Лимит до <b>30 000 ₽</b>\n"
        "✅ Работает на всех маркетплейсах с Долями\n"
        "✅ Быстрая выдача — данные сразу после оплаты\n\n"
        "Открой Web App, чтобы выбрать тариф."
    ),
}


CATEGORY_TITLES: dict[CategoryId, str] = {
    "yandex_split": "Яндекс Сплит",
    "wb": "Wildberries",
    "ozon": "Ozon рассрочка",
    "tinkoff": "Тинькофф Долями",
}


# --- FAQ -------------------------------------------------------------------
# Items shown in the Web App «FAQ» tab. Kept as a static list — the user wants
# clear, copy-pasteable safety guidance.

FAQ_ITEMS: list[dict[str, str]] = [
    {
        "id": "no_passport",
        "title": "Нужно ли показывать паспорт при получении?",
        "category": "Безопасность",
        "body": (
            "Нет. Все наши аккаунты идут на готовые ФИО, которые мы выдаём "
            "после оплаты. При самовывозе в постамате или ПВЗ паспорт не "
            "спрашивают — нужно только QR / SMS-код. Если курьер всё-таки "
            "запросил паспорт — откажитесь от заказа и оформите возврат."
        ),
    },
    {
        "id": "postamat",
        "title": "Как забрать через постамат безопасно?",
        "category": "Доставка",
        "body": (
            "1. Выбирайте постамат «Halva», «PickPoint», «5Post», «Halva Box» "
            "или «СберЛогистика».\n"
            "2. В адресе доставки указывайте ближайший постамат, а НЕ свой "
            "домашний адрес.\n"
            "3. SMS / push с кодом приходит на тот номер, который привязан к "
            "выданному аккаунту — переключитесь на него заранее или попросите "
            "у саппорта переотправку.\n"
            "4. Заходите в постамат в маске, без светящихся вещей и капюшона "
            "(чтобы не привлекать внимание камеры).\n"
            "5. Берите 1 заказ — 1 поход в постамат."
        ),
    },
    {
        "id": "pvz",
        "title": "Что говорить в ПВЗ если попросят документы?",
        "category": "Доставка",
        "body": (
            "Покажите QR-код и SMS с цифровым кодом — этого достаточно в 99% "
            "ПВЗ. Если оператор настаивает на паспорте, скажите: «Я заказывал "
            "доставку по упрощённой системе, паспорта с собой нет, заказ "
            "отдайте по коду». Это законное право — у вас есть электронный "
            "идентификатор. Если отказывают — оформляйте возврат и забираем "
            "следующий заказ в другом ПВЗ."
        ),
    },
    {
        "id": "cancel",
        "title": "Что делать если заказ заблокировали?",
        "category": "Возвраты",
        "body": (
            "Сразу пишите в саппорт (@vikysenkas) — мы бесплатно меняем "
            "аккаунт в течение 24 часов после покупки, если по нему не "
            "успели сделать заказ. Если заказ уже оформлен и заблокирован "
            "магазином, расскажите оператору магазина «не пользовался "
            "сервисом, прошу отменить» — деньги вернутся на аккаунт, ничего "
            "платить не придётся."
        ),
    },
    {
        "id": "sim",
        "title": "Нужна ли отдельная SIM-карта?",
        "category": "Безопасность",
        "body": (
            "Желательно. Купите дешёвую виртуалку (eSIM от «Тинькофф Мобайл», "
            "«Yota eSIM», «sms-activate» — на разовый код) и привяжите её к "
            "купленному аккаунту. Так SMS с кодами не будут приходить на ваш "
            "основной номер и не свяжут заказ с реальной личностью."
        ),
    },
    {
        "id": "ip",
        "title": "Можно ли заходить с домашнего Wi-Fi?",
        "category": "Безопасность",
        "body": (
            "Не рекомендуется. Используйте мобильный интернет другого "
            "оператора или VPN с локацией внутри РФ. Это нужно, чтобы IP "
            "адрес не пересекался с другими покупками — иначе магазин может "
            "связать аккаунты и заблокировать сразу несколько."
        ),
    },
    {
        "id": "delivery_address",
        "title": "Какой адрес доставки указывать?",
        "category": "Доставка",
        "body": (
            "Никогда не указывайте свой домашний адрес. Используйте:\n"
            "• постаматы 5Post / PickPoint / СберЛогистика;\n"
            "• ПВЗ Wildberries / Ozon в торговом центре;\n"
            "• нейтральный адрес (адрес съёмной квартиры, офиса, гостиницы).\n"
            "На каждый заказ — новый адрес. Не повторяйте."
        ),
    },
    {
        "id": "items",
        "title": "Какие товары лучше заказывать?",
        "category": "Полезное",
        "body": (
            "Безопаснее всего: техника, одежда, бытовые товары, парфюм. "
            "Эти товары не требуют активации и легко перепродаются. "
            "Опаснее: алкоголь, табак, рецептурные товары — там часто "
            "проверяют паспорт по закону."
        ),
    },
    {
        "id": "split_works",
        "title": "Сплит точно одобрит покупку?",
        "category": "Сплит",
        "body": (
            "Да. Все наши аккаунты Сплита уже одобрены на указанный лимит. "
            "При оплате выбирайте «Сплит» и сумму делите ≤ лимита аккаунта. "
            "Если магазин неожиданно отказал — пишите саппорту, поможем "
            "разобраться или заменим аккаунт."
        ),
    },
    {
        "id": "wb_works",
        "title": "Можно ли с WB-аккаунта оформить рассрочку?",
        "category": "WB",
        "body": (
            "Да, WB-аккаунт идёт с активированной WB Pay рассрочкой на "
            "указанный лимит. На странице оплаты выбирайте «WB Кошелёк» "
            "или «WB Pay в рассрочку». Никаких дополнительных проверок."
        ),
    },
    {
        "id": "refund",
        "title": "Что если я хочу вернуть товар?",
        "category": "Возвраты",
        "body": (
            "Возврат оформляется как обычно: через приложение магазина, "
            "ПВЗ или постамат. Деньги возвращаются на тот же Сплит / WB Pay, "
            "то есть на счёт купленного аккаунта (не вам). Дальше — у "
            "аккаунта будет «обнулённый» лимит, его можно перепродать или "
            "использовать дальше."
        ),
    },
    {
        "id": "support",
        "title": "Как быстро отвечает поддержка?",
        "category": "Полезное",
        "body": (
            "Среднее время ответа — 5–20 минут с 09:00 до 02:00 МСК. "
            "Ночью отвечаем дольше — до 1 часа. Все вопросы пиши на "
            "@vikysenkas. Замены аккаунтов делаем в течение 24 часов."
        ),
    },
]


REVIEWS: list[dict[str, str]] = [
    {
        "author": "Артём, Москва",
        "rating": "5",
        "text": (
            "Брал сплит 100к — взял технику в Ozon, всё прошло без проблем. "
            "Постамат, QR, забрал. Спасибо!"
        ),
    },
    {
        "author": "Дарья, СПб",
        "rating": "5",
        "text": (
            "Понравилось, что данные приходят сразу после оплаты. Купила "
            "WB 30к, забрала всё через ПВЗ, паспорт не спрашивали."
        ),
    },
    {
        "author": "Максим, Казань",
        "rating": "4",
        "text": (
            "Аккаунт Долями норм, заказ прошёл. Минус: SMS приходит не сразу, "
            "пришлось ждать минут 10."
        ),
    },
    {
        "author": "Кристина, Екатеринбург",
        "rating": "5",
        "text": (
            "Это уже третий аккаунт у вас — всегда чисто. Заказала Ozon 45к, "
            "взяла мультиварку. Огонь!"
        ),
    },
    {
        "author": "Игорь, Краснодар",
        "rating": "5",
        "text": (
            "Долго выбирал, где брать сплит. Здесь данные дают сразу, "
            "никаких ожиданий. Цены адекватные."
        ),
    },
    {
        "author": "Ольга, Новосибирск",
        "rating": "5",
        "text": (
            "Поддержка прям 10/10 — ответили в час ночи, помогли с заменой "
            "за 15 минут."
        ),
    },
]
