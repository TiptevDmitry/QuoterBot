import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.types import User

from bot.callbacks import router as callbacks_router
from bot.handlers import quote_router
from bot.middlewares.error_handler import setup_error_handler
from bot.middlewares.throttling_middleware import ThrottlingMiddleware
from bot.services.autopost_scheduler import AutopostScheduler
from bot.services.message_sender import MessageSender
from bot.services.quotes_service import QuotesService
from bot.services.throttled_session import ThrottledSession
from configure_logging import configure_logging
from constants import AppLimits
from database import Database

configure_logging(level=logging.INFO)

from config import settings

log = logging.getLogger(__name__)


async def main() -> None:
    log.info("Starting bot...")

    db: Database = Database(settings.db_path)

    await db.open()

    bot: Bot | None = None
    message_sender: MessageSender | None = None
    autopost_scheduler: AutopostScheduler | None = None

    try:
        bot = Bot(token=settings.bot_token, session=ThrottledSession(rate=settings.send_rate, max_retries=int(
            AppLimits.MAXIMUM_COUNT_OF_RETRIES_FOR_API_REQUESTS)))

        if bot is None:
            return

        service: QuotesService = QuotesService(db)
        message_sender = MessageSender(bot, workers=settings.send_workers)

        if message_sender is None:
            return

        autopost_scheduler = AutopostScheduler(message_sender, service)

        if autopost_scheduler is None:
            return

        async def disable_autopost(chat_id: int) -> None:
            """Turns autopost off in the database and removes the chat's job when the chat becomes unreachable"""

            await service.set_chat_autopost(chat_id, False)

            if autopost_scheduler is not None:
                autopost_scheduler.unschedule(chat_id)

        message_sender.on_chat_unavailable = disable_autopost
        message_sender.on_quote_sent = service.save_quote_message

        dp: Dispatcher = Dispatcher()

        dp["db"] = db
        dp["service"] = service
        dp["autopost_scheduler"] = autopost_scheduler

        dp.message.outer_middleware(ThrottlingMiddleware(cooldown=settings.throttle_cooldown))
        dp.callback_query.outer_middleware(ThrottlingMiddleware(cooldown=settings.throttle_cooldown))
        dp.include_router(quote_router)
        dp.include_router(callbacks_router)

        setup_error_handler(dp)

        me: User = await bot.get_me()

        log.info("Authorized as @%s (id = %s)", me.username, me.id)

        message_sender.start()
        await autopost_scheduler.start()

        await bot.delete_webhook(drop_pending_updates=False)

        await dp.start_polling(bot)
    finally:
        log.info("Bot shutdown...")

        if autopost_scheduler is not None:
            autopost_scheduler.shutdown()

        if message_sender is not None:
            await message_sender.stop()

        if bot is not None and bot.session:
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
