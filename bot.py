"""
Entry point for the Telegram AI Bot.
Initialises the bot, dispatcher, middleware stack and starts polling.
"""
import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.fsm.storage.memory import MemoryStorage

from app.config import settings
from app.db.engine import engine, async_session_factory
from app.db.models import Base
from app.handlers import router as main_router
from app.middlewares.db import DbSessionMiddleware
from app.middlewares.throttling import ThrottlingMiddleware
from app.utils.logger import setup_logging


async def on_startup(bot: Bot) -> None:
    """Actions performed on bot startup."""
    # Create all tables if they don't exist (use Alembic for production migrations)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    await bot.delete_webhook(drop_pending_updates=True)
    logger = logging.getLogger(__name__)
    me = await bot.get_me()
    logger.info("Bot started: @%s (id=%s)", me.username, me.id)


async def on_shutdown(bot: Bot) -> None:
    """Actions performed on bot shutdown."""
    logger = logging.getLogger(__name__)
    logger.info("Bot is shutting down…")
    await engine.dispose()


async def main() -> None:
    setup_logging(settings.LOG_LEVEL)
    logger = logging.getLogger(__name__)

    # ── Storage ──────────────────────────────────────────────────────────────
    if settings.REDIS_URL:
        storage = RedisStorage.from_url(settings.REDIS_URL)
        logger.info("FSM storage: Redis")
    else:
        storage = MemoryStorage()
        logger.warning("FSM storage: MemoryStorage (not suitable for production)")

    # ── Bot & Dispatcher ──────────────────────────────────────────────────────
    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=storage)

    # ── Middleware ────────────────────────────────────────────────────────────
    dp.update.outer_middleware(DbSessionMiddleware(session_factory=async_session_factory))
    dp.message.middleware(ThrottlingMiddleware(rate_limit=settings.THROTTLE_RATE_LIMIT))

    # ── Routers ───────────────────────────────────────────────────────────────
    dp.include_router(main_router)

    # ── Lifecycle hooks ───────────────────────────────────────────────────────
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    # ── Start polling ─────────────────────────────────────────────────────────
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(0)
