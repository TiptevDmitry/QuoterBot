import asyncio
import logging

from aiogram import Bot, Dispatcher

from bot.callbacks import router as callbacks_router
from bot.handlers import quote_router
from bot.middlewares.error_handler import setup_error_handler
from bot.services.quotes_service import QuotesService
from configure_logging import configure_logging
from database import Database

configure_logging(level=logging.DEBUG)

from config import settings

log = logging.getLogger(__name__)


async def main() -> None:
    log.info("Starting bot...")

    db: Database = Database(settings.db_path)
    await db.open()

    bot: Bot = Bot(token=settings.bot_token)
    dp: Dispatcher = Dispatcher()

    dp["db"] = db
    dp["service"] = QuotesService(db)

    dp.include_router(quote_router)
    dp.include_router(callbacks_router)

    setup_error_handler(dp)

    try:
        await dp.start_polling(bot)
    finally:
        log.info("Bot shutdown...")

        if bot.session:
            try:
                await bot.session.close()
            except Exception:
                log.warning("Session close failed", exc_info=True)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
    except Exception:
        log.exception("Fatal error")

    log.info("Bot stopped")
