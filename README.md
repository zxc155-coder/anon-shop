# BURMALDA — Telegram Account Shop

Telegram-бот с Web App для продажи аккаунтов Яндекс.Сплит и Wildberries. Аккаунты
не хранятся в базе — они генерируются на лету при покупке (ФИО, логин, пароль, лимит).

## Стек

- **Python 3.10+**, [aiogram 3](https://docs.aiogram.dev) — бот
- **FastAPI** + **uvicorn** — REST API и раздача Web App
- **SQLite** (`aiosqlite`) — пользователи, покупки, мануалы
- **HTML/CSS/JS** — Web App с тёмной темой и неоновыми акцентами (шрифт Inter)

## Что умеет

- 🛒 **Web App** — каталог с двумя категориями (Сплит / WB), карточки с лимитом и
  ценой, плавающая кнопка «Мои покупки», все запросы валидируются по `initData`.
- 🟡 **Продающие экраны** перед выбором категории (преимущества + сравнение с
  аналогами) — тексты задаются в `app/catalog.py`.
- 📘 **Мануалы** — 5 кнопок-ссылок на Telegraph (хранятся в БД, меняются командой
  `/set_manual` или через переменную окружения `MANUALS`).
- 💰 **Пополнение баланса вручную** владельцем (`/add_balance <user_id> <сумма>`),
  пользователю автоматически уходит уведомление.
- 👨‍💻 **Админ-команды**: `/add_balance`, `/stats`, `/broadcast <текст>`,
  `/set_manual <idx> <url> [title]`, `/admin`.
- 🔒 Проверка Telegram WebApp `initData` (HMAC-SHA256 + срок жизни).

## Структура

```
app/
├── api.py            # FastAPI роуты Web App (/api/catalog, /api/me, /api/purchase, /api/purchases)
├── auth.py           # Валидация Telegram initData
├── bot/
│   ├── admin.py      # Админ-команды
│   ├── bot.py        # Сборка Bot / Dispatcher, уведомление о покупке
│   ├── handlers.py   # Пользовательские хэндлеры (start, manuals, cabinet, ...)
│   ├── keyboards.py  # Inline / reply клавиатуры
│   └── texts.py      # Тексты сообщений
├── catalog.py        # Каталог товаров и тексты продающих экранов
├── config.py         # Pydantic-настройки из .env
├── db.py             # Schema + connection
├── generator.py      # Рандомный генератор аккаунтов
├── main.py           # FastAPI app + lifespan, запускающий aiogram polling
├── repository.py     # CRUD по users / purchases / manuals
└── web/              # Web App (HTML/CSS/JS)
```

## Запуск локально

```bash
git clone <repo>
cd tg-accounts-shop
cp .env.example .env
# Отредактируйте .env: TELEGRAM_BOT_TOKEN, OWNER_TELEGRAM_ID, WEB_APP_URL

python -m venv .venv && source .venv/bin/activate
pip install -e .[dev]

python -m app.main         # запустит FastAPI на :8080 и aiogram polling
```

Telegram требует, чтобы Web App открывался по HTTPS. Для локального теста удобно
использовать [`cloudflared tunnel`](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/)
или ngrok — пробросьте `localhost:8080`, полученный HTTPS-URL пропишите в
`WEB_APP_URL` и установите его же кнопкой Web App в @BotFather → `/setdomain`.

## Деплой (Docker)

```bash
docker build -t burmalda .
docker run -p 8080:8080 --env-file .env -v $PWD/data:/app/data burmalda
```

## Переменные окружения

| Имя | Описание |
| --- | --- |
| `TELEGRAM_BOT_TOKEN` | Токен от @BotFather. |
| `OWNER_TELEGRAM_ID` | Telegram ID владельца — только он видит админ-команды. |
| `OWNER_USERNAME` | `@username` для текста «Свяжитесь с владельцем». |
| `WEB_APP_URL` | HTTPS-URL, на котором развёрнут Web App. |
| `PORT`, `HOST` | Порт/хост FastAPI. |
| `DATABASE_PATH` | Путь к SQLite-файлу (по умолчанию `./data/shop.db`). |
| `WELCOME_MANUAL_URL` | Ссылка на приветственный мануал. |
| `MANUALS` | Сид мануалов в формате `Название|URL,...`. |

## Каталог и цены

Меняются в `app/catalog.py` (`CATALOG`). Тиры:

* **Сплит обычный** — лимит до 50 000 ₽ (5 вариантов: 10 / 20 / 30 / 40 / 50 к).
* **Сплит улучшенный** — лимит до 200 000 ₽ (6 вариантов: 75 / 100 / 125 / 150 / 175 / 200 к).
* **Wildberries** — лимит до 50 000 ₽ (5 вариантов: 10 / 20 / 30 / 40 / 50 к).

| Категория | Лимит | Цена |
| --- | --- | --- |
| Сплит обычный | 10 000 ₽ | 1 200 ₽ |
| Сплит обычный | 20 000 ₽ | 1 700 ₽ |
| Сплит обычный | 30 000 ₽ | 2 100 ₽ |
| Сплит обычный | 40 000 ₽ | 2 400 ₽ |
| Сплит обычный | 50 000 ₽ | 2 700 ₽ |
| Сплит улучшенный | 75 000 ₽ | 3 200 ₽ |
| Сплит улучшенный | 100 000 ₽ | 3 700 ₽ |
| Сплит улучшенный | 125 000 ₽ | 4 300 ₽ |
| Сплит улучшенный | 150 000 ₽ | 4 800 ₽ |
| Сплит улучшенный | 175 000 ₽ | 5 200 ₽ |
| Сплит улучшенный | 200 000 ₽ | 5 700 ₽ |
| Wildberries | 10 000 ₽ | 1 300 ₽ |
| Wildberries | 20 000 ₽ | 1 800 ₽ |
| Wildberries | 30 000 ₽ | 2 200 ₽ |
| Wildberries | 40 000 ₽ | 2 500 ₽ |
| Wildberries | 50 000 ₽ | 2 800 ₽ |

## Безопасность

- Все API-роуты Web App требуют валидный `X-Telegram-Init-Data` заголовок —
  подпись проверяется через HMAC-SHA256 с ключом `HMAC("WebAppData", bot_token)`.
- `initData` старше 24 часов отклоняется.
- Админ-команды доступны только если `message.from_user.id == OWNER_TELEGRAM_ID`.
- Списание баланса и запись покупки выполняются в одной SQL-транзакции
  (`BEGIN IMMEDIATE` + `COMMIT`/`ROLLBACK`).
