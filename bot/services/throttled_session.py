import asyncio
import logging

from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import TelegramRetryAfter
from aiogram.methods import GetUpdates, TelegramMethod
from aiogram.methods.base import TelegramType

from bot.services.rate_limiter import RateLimiter

log = logging.getLogger(__name__)


class ThrottledSession(AiohttpSession):
    def __init__(self, *args, rate: int, max_retries: int, **kwargs) -> None:
        super().__init__(*args, **kwargs)

        self._limiter: RateLimiter = RateLimiter(rate)
        self._max_retries: int = max_retries

    async def make_request(self, bot: Bot, method: TelegramMethod[TelegramType],
                           timeout: int | None = None) -> TelegramType:
        if isinstance(method, GetUpdates):
            return await super().make_request(bot, method, timeout)

        for attempt in range(self._max_retries):
            await self._limiter.acquire()

            try:
                return await super().make_request(bot, method, timeout)
            except TelegramRetryAfter as e:
                log.warning("Flood control on %s: retry_after = %s (attempt %d)", type(method).__name__, e.retry_after,
                            attempt + 1)

                await asyncio.sleep(e.retry_after + 1)

        await self._limiter.acquire()

        return await super().make_request(bot, method, timeout)
