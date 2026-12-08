import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.exceptions import TelegramAPIError
from aiogram.types import CallbackQuery, Message, TelegramObject

log = logging.getLogger(__name__)


class ThrottlingMiddleware(BaseMiddleware):
    def __init__(self, cooldown: float, time_to_live: float = 60.0) -> None:
        self._cooldown: float = cooldown
        self._time_to_live: float = time_to_live
        self._last: dict[tuple[int, int], float] = {}
        self._last_cleanup: float = time.monotonic()

    async def __call__(self, handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]], event: TelegramObject,
                       data: dict[str, Any]) -> Any:
        key: tuple[int, int] | None = self._get_key(event)

        if key is None:
            return await handler(event, data)

        now: float = time.monotonic()

        self._cleanup(now)

        if now - self._last.get(key, 0.0) < self._cooldown:
            await self._reject(event)

            return None

        self._last[key] = now

        return await handler(event, data)

    @staticmethod
    def _get_key(event: TelegramObject) -> tuple[int, int] | None:
        if isinstance(event, Message):
            if not (event.text or "").startswith("/") or event.from_user is None:
                return None

            return event.chat.id, event.from_user.id

        if isinstance(event, CallbackQuery):
            if event.message is None:
                return None

            return event.message.chat.id, event.from_user.id

        return None

    def _cleanup(self, now: float) -> None:
        if now - self._last_cleanup < self._time_to_live:
            return

        self._last_cleanup = now
        self._last = {k: t for k, t in self._last.items() if now - t < self._time_to_live}

    @staticmethod
    async def _reject(event: TelegramObject) -> None:
        if not isinstance(event, CallbackQuery):
            return

        try:
            await event.answer()
        except TelegramAPIError:
            log.debug("Failed to answer throttled callback %s", event.id, exc_info=True)
