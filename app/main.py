"""FastAPI entrypoint that also runs the aiogram bot in the same process.

Run locally:
    uvicorn app.main:app --reload --port 8080

In production: deployed on Render via the bundled Dockerfile / render.yaml.
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .api import router as api_router
from .config import get_settings
from .db import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s :: %(message)s",
)
logger = logging.getLogger(__name__)


async def _keepalive_loop(url: str, interval: int) -> None:
    """Periodically ping the public health endpoint so Render doesn't sleep the service."""
    # Tiny upfront delay so the service has time to bind the port before we poke it.
    await asyncio.sleep(15)
    timeout = httpx.Timeout(10.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        while True:
            try:
                resp = await client.get(url)
                logger.debug("keepalive ping %s -> %s", url, resp.status_code)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.warning("keepalive ping failed: %s", exc)
            try:
                await asyncio.sleep(interval)
            except asyncio.CancelledError:
                raise


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialise the DB and (optionally) start the aiogram polling loop."""
    await init_db()

    settings = get_settings()
    bot_task: asyncio.Task | None = None
    keepalive_task: asyncio.Task | None = None

    if settings.telegram_bot_token:
        from .bot.bot import build_bot, build_dispatcher

        bot = build_bot()
        dp = build_dispatcher()

        async def _polling() -> None:
            logger.info("Starting Telegram bot polling…")
            try:
                await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
            except asyncio.CancelledError:  # graceful shutdown
                logger.info("Bot polling cancelled")
                raise
            except Exception:
                logger.exception("Bot polling crashed")
            finally:
                try:
                    await bot.session.close()
                except Exception:  # pragma: no cover
                    pass

        bot_task = asyncio.create_task(_polling(), name="aiogram-polling")
    else:
        logger.warning(
            "TELEGRAM_BOT_TOKEN not set — bot will NOT start. Only the Web App API is available."
        )

    if settings.keepalive_url:
        ping_url = settings.keepalive_url.rstrip("/") + "/health"
        logger.info("Starting keepalive pings -> %s every %ss", ping_url, settings.keepalive_interval)
        keepalive_task = asyncio.create_task(
            _keepalive_loop(ping_url, settings.keepalive_interval),
            name="keepalive",
        )

    try:
        yield
    finally:
        for task in (bot_task, keepalive_task):
            if task is not None:
                task.cancel()
                try:
                    await task
                except (asyncio.CancelledError, Exception):
                    pass


def create_app() -> FastAPI:
    app = FastAPI(
        title="BURMALDA — Магазин аккаунтов",
        version="0.2.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_router)

    @app.get("/health")
    async def health() -> JSONResponse:
        """Lightweight liveness probe — used by Render + the in-process keepalive."""
        return JSONResponse({"status": "ok"})

    web_dir = Path(__file__).parent / "web"
    if web_dir.exists():
        app.mount(
            "/static",
            StaticFiles(directory=str(web_dir)),
            name="static",
        )

        @app.get("/")
        async def root() -> FileResponse:
            return FileResponse(web_dir / "index.html")

        @app.get("/app")
        async def webapp() -> FileResponse:
            return FileResponse(web_dir / "index.html")

    return app


app = create_app()


def main() -> None:  # pragma: no cover - thin CLI wrapper
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=False,
    )


if __name__ == "__main__":  # pragma: no cover
    main()
