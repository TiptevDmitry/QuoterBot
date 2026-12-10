import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.exceptions import TelegramAPIError
from aiogram.types import CallbackQuery, Message, TelegramObject

log = logging.getLogger(__name__)


class ThrottlingMiddleware(BaseMiddleware):
    def __init__(self, cooldown: float, max_delay: float = 30, time_to_live: float = 60.0) -> None:
        self._cooldown: float = cooldown
        self._max_delay: float = max_delay
        self._time_to_live: float = time_to_live
        self._next_slot: dict[tuple[int, int], float] = {}
        self._next_slot_cleanup: float = time.monotonic()

    async def __call__(self, handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]], event: TelegramObject,
                       data: dict[str, Any]) -> Any:
        key: tuple[int, int] | None = self._get_key(event)

        if key is None:
            return await handler(event, data)

        now: float = time.monotonic()

        self._cleanup(now)

        slot: float = max(now, self._next_slot.get(key, now))
        delay: float = slot - now

        if delay > self._max_delay:
            await self._reject(event)
            return None

        self._next_slot[key] = slot + self._cooldown

        if delay > 0:
            await asyncio.sleep(delay)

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
        if now - self._next_slot_cleanup < self._time_to_live:
            return

        self._next_slot_cleanup = now
        self._next_slot = {k: t for k, t in self._next_slot.items() if t > now}

    @staticmethod
    async def _reject(event: TelegramObject) -> None:
        if not isinstance(event, CallbackQuery):
            return

        try:
            await event.answer()
        except TelegramAPIError:
            log.debug("Failed to answer throttled callback %s", event.id, exc_info=True)
