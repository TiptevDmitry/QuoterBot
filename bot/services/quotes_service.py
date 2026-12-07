from pydantic import ValidationError, validate_call

from constants import AppLimits
from database import Database
from exceptions import CommandValidationError
from models import Quote, NotZeroId, PositiveId, NewQuote, QuoteDate, TimeZone, QuoteTime, AuthorName, QuoteText


class QuotesService:
    def __init__(self, db: Database) -> None:
        self.db = db

    @validate_call
    async def get_quote(self, chat_id: NotZeroId, quote_number: PositiveId) -> Quote | None:
        return await self.db.get_quote(chat_id, quote_number)

    @validate_call
    async def get_count_quotes(self, chat_id: NotZeroId) -> int:
        return await self.db.get_count_quotes(chat_id)

    @validate_call
    async def get_quotes_page(self, chat_id: NotZeroId, page: PositiveId) -> list[Quote]:
        return await self.db.get_quotes_page(
            chat_id, page, int(AppLimits.MAX_COUNT_QUOTES_PER_PAGE))

    @validate_call
    async def get_quotes_page_info(self, chat_id: NotZeroId, page: int) -> tuple[list[Quote], int, int]:

        total: int = await self.get_count_quotes(chat_id)
        per_page: int = int(AppLimits.MAX_COUNT_QUOTES_PER_PAGE)
        total_pages: int = max(1, (total + per_page - 1) // per_page)
        page = max(1, min(page, total_pages))

        quotes: list[Quote] = await self.get_quotes_page(chat_id, page)

        return quotes, page, total_pages

    @validate_call
    async def get_random_quote(self, chat_id: NotZeroId) -> Quote | None:
        return await self.db.get_random_quote(chat_id)

    async def add_quote(
            self,
            *,
            chat_id: NotZeroId,
            quote_text: QuoteText,
            author_id: PositiveId | None,
            author_name: AuthorName,
            quote_date: QuoteDate,
            created_by: NotZeroId | None,
    ) -> int:
        try:
            new_quote: NewQuote = NewQuote(
                chat_id=chat_id,
                quote_text=quote_text,
                author_id=author_id,
                author_name=author_name,
                quote_date=quote_date,
                created_by=created_by,
            )
        except ValidationError:
            raise CommandValidationError

        quote_number = await self.db.add_quote(new_quote)
        return quote_number

    @validate_call
    async def update_quote_date(self, chat_id: NotZeroId, quote_number: PositiveId, new_date: QuoteDate) -> bool:
        return await self.db.update_quote_date(chat_id, quote_number, new_date)

    @validate_call
    async def delete_quote(self, chat_id: NotZeroId, quote_number: PositiveId) -> bool:
        return await self.db.delete_quote(chat_id, quote_number)

    @validate_call
    async def set_chat_schedule(self, chat_id: NotZeroId, time_zone: TimeZone, quote_time: QuoteTime) -> None:
        return await self.db.set_chat_schedule(chat_id, time_zone, quote_time)

    @validate_call
    async def set_chat_autopost(self, chat_id: NotZeroId, enabled: bool) -> None:
        return await self.db.set_chat_autopost(chat_id, enabled)

    @validate_call
    async def save_quote_message(self, chat_id: NotZeroId, message_id: PositiveId, quote_number: PositiveId) -> bool:
        return await self.db.save_quote_message(chat_id, message_id, quote_number)

    @validate_call
    async def get_quote_number_by_message(self, chat_id: NotZeroId, message_id: PositiveId) -> int | None:
        return await self.db.get_quote_number_by_message(chat_id, message_id)
