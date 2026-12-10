import logging
from zoneinfo import ZoneInfo

from apscheduler.job import Job
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from bot import texts
from bot.services.message_sender import MessageSender
from bot.services.quotes_service import QuotesService
from constants import AppLimits
from models import ChatSettings, Quote

log = logging.getLogger(__name__)


class AutopostScheduler:
    def __init__(self, sender: MessageSender, service: QuotesService) -> None:
        self._sender: MessageSender = sender
        self._service: QuotesService = service
        self._scheduler: AsyncIOScheduler = AsyncIOScheduler()

    async def start(self) -> None:
        for chat_settings in await self._service.get_autopost_chats():
            try:
                self.schedule(chat_settings)
            except Exception:
                log.exception("Failed to schedule autopost: chat_id = %s", chat_settings.chat_id)

        self._scheduler.start()

        log.info("Autopost scheduler started (%d jobs)", len(self._scheduler.get_jobs()))

    def shutdown(self) -> None:
        if self._scheduler.running:
            self._scheduler.shutdown(wait=False)

    def schedule(self, chat_settings: ChatSettings) -> None:
        hour, minute = map(int, chat_settings.quote_time.split(":"))

        self._scheduler.add_job(self._post_quote, trigger=CronTrigger(hour=hour, minute=minute,
                                                                      timezone=ZoneInfo(chat_settings.time_zone)),
                                id=self._job_id(chat_settings.chat_id), replace_existing=True,
                                kwargs={"chat_id": chat_settings.chat_id}, coalesce=True, max_instances=1,
                                misfire_grace_time=int(
                                    AppLimits.MAXIMUM_COUNT_MINUTES_OF_WAITING_FOR_OVERDUE_AUTOPOST) * 60)

        log.info("Autopost schedule upserted: chat_id = %s, quote_time = %s, time_zone = %s", chat_settings.chat_id,
                 chat_settings.quote_time, chat_settings.time_zone)

    def unschedule(self, chat_id: int) -> None:
        job: Job | None = self._scheduler.get_job(self._job_id(chat_id))

        if job is not None:
            job.remove()

            log.info("Autopost schedule remove: chat_id = %s", chat_id)

    @staticmethod
    def _job_id(chat_id: int) -> str:
        return f"autopost:{chat_id}"

    async def _post_quote(self, chat_id: int) -> None:
        quote: Quote | None = await self._service.get_random_quote(chat_id)

        if quote is None:
            log.info("Autopost failed: no quotes for posting in chat %s", chat_id)

            return

        text: str = texts.format_quote_day(quote.quote_text, quote.author_name, quote.quote_date or "")

        await self._sender.enqueue(chat_id, text, quote.quote_number)
