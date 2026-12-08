import logging

from aiogram import Dispatcher
from aiogram.exceptions import (
    TelegramAPIError,
    TelegramForbiddenError,
    TelegramRetryAfter,
)
from aiogram.filters import ExceptionTypeFilter
from aiogram.types import Update, CallbackQuery, Message
from aiogram.types.error_event import ErrorEvent

from bot import texts

log = logging.getLogger(__name__)


async def _on_forbidden(event: ErrorEvent) -> None:
    """Logs that the bot was blocked or lost access to the chat"""

    log.warning("Bot blocked: %s", event.exception)


async def _on_retry_after(event: ErrorEvent) -> None:
    """Logs a Telegram flood-control error"""

    log.warning("Flood control: %s", event.exception)


async def _on_any_error(event: ErrorEvent) -> None:
    log.error("Unhandled exception on update_id = %s", event.update.update_id, exc_info=event.exception)

    update: Update = event.update

    if update.callback_query:
        callback_query: CallbackQuery = update.callback_query

        try:
            await callback_query.answer(texts.UNKNOWN_ERROR, show_alert=True)
        except TelegramAPIError:
            if isinstance(callback_query.message, Message):
                try:
                    await callback_query.message.answer(texts.UNKNOWN_ERROR)
                except TelegramAPIError:
                    return
    elif update.message:
        try:
            await update.message.answer(texts.UNKNOWN_ERROR)
        except TelegramAPIError:
            return


def setup_error_handler(dp: Dispatcher) -> None:
    dp.errors.register(_on_forbidden, ExceptionTypeFilter(TelegramForbiddenError))
    dp.errors.register(_on_retry_after, ExceptionTypeFilter(TelegramRetryAfter))
    dp.errors.register(_on_any_error, ExceptionTypeFilter(Exception))
