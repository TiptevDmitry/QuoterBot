import asyncio
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from typing import Any

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError, TelegramBadRequest, TelegramRetryAfter, \
    TelegramNetworkError, TelegramServerError

log = logging.getLogger(__name__)

_CHAT_UNAVAILABLE_MARKERS: tuple[str, ...] = ("chat not found", "peer_id_invalid", "user is deactivated",
                                              "bot was kicked",
                                              "bot is not a member", "bot was blocked", "not enough rights",
                                              "have no rights",
                                              "chat_write_forbidden", "topic_closed")


@dataclass(frozen=True, slots=True)
class SendTask:
    chat_id: int
    text: str
    quote_number: int | None = None
    attempts: int = 0


class MessageSender:
    def __init__(self, bot: Bot, workers: int) -> None:
        self._bot: Bot = bot
        self._workers_count: int = workers
        self._queue: asyncio.Queue[SendTask] = asyncio.Queue()
        self._workers: list[asyncio.Task[None]] = []
        self.on_chat_unavailable: Callable[[int], Awaitable[None]] | None = None
        self.on_quote_sent: Callable[[int, int, int], Awaitable[bool]] | None = None
        self._max_send_retries: int = 3

    def start(self) -> None:
        self._workers = [asyncio.create_task(self._worker(), name=f"sender-{i}") for i in range(self._workers_count)]

        log.info("Message sender started (%d workers)", self._workers_count)

    async def stop(self, timeout: float = 30.0) -> None:
        try:
            await asyncio.wait_for(self._queue.join(), timeout=timeout)
        except asyncio.TimeoutError:
            log.warning("Send queue drain timed out, %d tasks left", self._queue.qsize())

        for worker in self._workers:
            worker.cancel()

        await asyncio.gather(*self._workers, return_exceptions=True)

        log.info("Message sender stopped")

    async def enqueue(self, chat_id: int, text: str, quote_number: int | None = None) -> None:
        await self._queue.put(SendTask(chat_id, text, quote_number))

    async def _worker(self) -> None:
        while True:
            task: SendTask = await self._queue.get()

            try:
                await self._send(task)
            except Exception:
                log.exception("Unexpected send error: chat_id = %s", task.chat_id)
            finally:
                self._queue.task_done()

    async def _send(self, task: SendTask) -> None:
        try:
            message = await self._bot.send_message(task.chat_id, task.text)

            if task.quote_number is not None and self.on_quote_sent is not None:
                await self.on_quote_sent(task.chat_id, message.message_id, task.quote_number)
        except (TelegramRetryAfter, TelegramNetworkError, TelegramServerError) as e:
            if task.attempts >= self._max_send_retries:
                log.error("Dropping after %d transient retries: chat_id = %s", task.attempts, task.chat_id)
                return

            delay: Any = getattr(e, "retry_after", 1)

            log.warning("Transient send error, requeue: chat_id = %s delay = %s attempt = %d", task.chat_id, delay,
                        task.attempts + 1)

            await asyncio.sleep(delay)

            await self._queue.put(replace(task, attempts=task.attempts + 1))
        except TelegramForbiddenError:
            await self._disable_chat(task.chat_id, "bot has no access")
        except TelegramBadRequest as e:
            if self._is_chat_unavailable(e):
                await self._disable_chat(task.chat_id, str(e))
            else:
                log.error("Send failed: chat_id = %s, error = %s", task.chat_id, e)
        except TelegramAPIError as e:
            log.error("Send failed: chat_id = %s, error = %s", task.chat_id, e)

    @staticmethod
    def _is_chat_unavailable(error: TelegramBadRequest) -> bool:
        description: str = str(error).lower()

        return any(marker in description for marker in _CHAT_UNAVAILABLE_MARKERS)

    async def _disable_chat(self, chat_id: int, reason: str) -> None:
        log.warning("Chat %s is unavailable (%s), disabling autopost", chat_id, reason)

        if self.on_chat_unavailable is not None:
            try:
                await self.on_chat_unavailable(chat_id)
            except Exception:
                log.exception("Failed to disable autopost: chat_id = %s", chat_id)
