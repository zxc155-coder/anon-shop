"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Global runtime settings. Values are read from environment / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    telegram_bot_token: str = Field(default="", description="Telegram bot token from @BotFather")
    owner_telegram_id: int = Field(default=0, description="Telegram ID of the bot owner / admin")
    owner_username: str = Field(default="vikysenkas", description="Owner Telegram @username (without @)")

    web_app_url: str = Field(default="", description="Public HTTPS URL where the Web App is served")
    port: int = Field(default=8080, description="HTTP port to bind FastAPI")
    host: str = Field(default="0.0.0.0", description="HTTP host to bind FastAPI")

    database_path: str = Field(default="./data/shop.db", description="Path to SQLite database file")

    keepalive_url: str = Field(
        default="",
        description=(
            "Public URL to ping every KEEPALIVE_INTERVAL seconds to prevent "
            "the hosting platform (e.g. Render) from putting the service to sleep. "
            "Leave empty to disable."
        ),
    )
    keepalive_interval: int = Field(
        default=300,
        description="How often (seconds) to ping KEEPALIVE_URL. Default: 5 minutes.",
    )

    welcome_manual_url: str = Field(
        default="https://telegra.ph/example-welcome",
        description="URL of the welcome manual gifted to new users",
    )
    manuals: str = Field(
        default=(
            "Как использовать Яндекс Сплит|https://telegra.ph/example-1,"
            "Инструкция для WB|https://telegra.ph/example-2,"
            "Правила безопасности|https://telegra.ph/example-3,"
            "Почему аккаунты падают|https://telegra.ph/example-4,"
            "Частые вопросы|https://telegra.ph/example-5"
        ),
        description="Comma-separated list of manuals in 'Title|URL' format (used as seed for the DB).",
    )

    anonimwallet_api_key: str = Field(
        default="",
        description="AnonimWallet Pay API key (aw_live_…) for TON top-ups. Empty disables crypto payments.",
    )
    anonimwallet_base_url: str = Field(
        default="https://ton-wallet-bot-vgur.onrender.com",
        description="AnonimWallet Pay API base URL.",
    )
    ton_rub_rate: float = Field(
        default=400.0,
        description="Static TON→RUB exchange rate used to convert top-up amounts. Override with env if needed.",
    )

    def parsed_manuals(self) -> list[tuple[str, str]]:
        """Parse the MANUALS env-var string into a list of (title, url) tuples."""
        result: list[tuple[str, str]] = []
        for raw in self.manuals.split(","):
            raw = raw.strip()
            if not raw or "|" not in raw:
                continue
            title, url = raw.split("|", 1)
            title = title.strip()
            url = url.strip()
            if title and url:
                result.append((title, url))
        return result

    def database_file(self) -> Path:
        """Return the database path as a Path, creating parent dirs on first use."""
        path = Path(self.database_path).expanduser().resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    # Allow CWD-based .env files even when invoked from another directory.
    cwd_env = Path.cwd() / ".env"
    if cwd_env.exists():
        os.environ.setdefault("_DOTENV_PRESENT", "1")
    return Settings()
