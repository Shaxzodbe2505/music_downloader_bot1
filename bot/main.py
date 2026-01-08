# bot/main.py
"""Main entry point for the Telegram bot."""

import asyncio
import logging
import signal
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from bot.config.settings import settings
from bot.handlers import start, download, inline, playlist, movies, admin, voice
from bot.middleware.rate_limit import RateLimitMiddleware
from bot.middleware.error_handler import ErrorHandlerMiddleware
from bot.middleware.metrics import MetricsMiddleware
from bot.utils.file_manager import FileManager

# Configure logging with UTF-8 encoding for emoji support
import sys

# Set UTF-8 encoding for stdout/stderr on Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(settings.LOGS_PATH / "bot.log", encoding='utf-8'),
        logging.StreamHandler(),
    ],
)

logger = logging.getLogger(__name__)


async def cleanup_old_files():
    """Periodic task to clean up old downloaded files."""
    file_manager = FileManager()
    while True:
        try:
            await asyncio.sleep(settings.FILE_CLEANUP_INTERVAL)
            await file_manager.cleanup_old_files(max_age=settings.FILE_MAX_AGE)
            logger.info("Completed periodic file cleanup")
        except Exception as e:
            logger.error(f"Error in cleanup task: {e}")


async def on_startup(bot: Bot):
    """Execute on bot startup."""
    logger.info("Bot starting up...")

    # Clean existing downloads
    file_manager = FileManager()
    await file_manager.cleanup_all()

    logger.info(f"Bot started successfully: @{(await bot.me()).username}")


async def on_shutdown(bot: Bot):
    """Execute on bot shutdown."""
    logger.info("Bot shutting down...")

    # Clean up all downloads
    file_manager = FileManager()
    await file_manager.cleanup_all()

    logger.info("Bot stopped")


async def main():
    """Initialize and run the bot."""

    # Initialize storage (Redis or MemoryStorage)
    storage = None
    redis = None

    try:
        # Lazy import to avoid hard dependency on redis package
        from aiogram.fsm.storage.redis import RedisStorage
        from redis.asyncio import Redis as AsyncRedis

        redis = AsyncRedis.from_url(settings.REDIS_URL, decode_responses=True)
        await redis.ping()
        storage = RedisStorage(redis=redis)
        logger.info("Redis connected successfully")
    except Exception as e:
        logger.warning(f"Redis connection failed or unavailable: {e}. Using MemoryStorage instead.")
        storage = MemoryStorage()
        redis = None

    # Initialize bot with default properties
    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN)
    )

    # Initialize dispatcher
    dp = Dispatcher(storage=storage)

    # Add semaphore for concurrent downloads
    dp["download_semaphore"] = asyncio.Semaphore(settings.MAX_CONCURRENT_DOWNLOADS)

    # Register middleware
    # dp.message.middleware(RateLimitMiddleware())  # Disabled - no rate limit
    # dp.callback_query.middleware(RateLimitMiddleware())  # Disabled - no rate limit
    dp.message.middleware(ErrorHandlerMiddleware())
    dp.callback_query.middleware(ErrorHandlerMiddleware())
    dp.message.middleware(MetricsMiddleware())
    dp.callback_query.middleware(MetricsMiddleware())

    # Register routers
    dp.include_router(admin.router)  # Admin first (has priority)
    dp.include_router(start.router)
    dp.include_router(movies.router)
    dp.include_router(download.router)
    dp.include_router(inline.router)
    dp.include_router(playlist.router)
    dp.include_router(voice.router)

    # Register startup/shutdown hooks
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    # Start cleanup task
    cleanup_task = asyncio.create_task(cleanup_old_files())

    try:
        # Start polling
        logger.info("Starting polling...")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        cleanup_task.cancel()
        if redis:
            await redis.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped by user")