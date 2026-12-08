import asyncio
import time
from asyncio import Lock
from collections import deque


class RateLimiter:
    """An asynchronous rate limiter for Telegram API calls, implemented using the sliding window principle."""

    def __init__(self, rate: int, per: float = 1.0) -> None:
        self._rate: int = rate
        self._per: float = per
        self._lock: Lock = asyncio.Lock()
        self._stamps: deque[float] = deque()

    async def acquire(self) -> None:
        while True:
            async with self._lock:
                now: float = time.monotonic()

                while self._stamps and now - self._stamps[0] >= self._per:
                    self._stamps.popleft()

                if len(self._stamps) < self._rate:
                    self._stamps.append(now)

                    return

                delay = self._per - (now - self._stamps[0])
            await asyncio.sleep(delay)
