from aiogram.types import Message
from pydantic import ValidationError, validate_call

from models import Quote, ChatId, PositiveId, NewQuote, QuoteDate
from database import Database
from exceptions import CommandValidationError


class QuotesService:
    def __init__(self, db: Database) -> None:
        self.db = db

    @validate_call
    async def get_random_quote(self, chat_id: ChatId) -> Quote | None:
        return await self.db.get_random_quote(chat_id)

    async def add_quote(
            self,
            *,
            chat_id: ChatId,
            quote_text: str,
            author_id: int | None,
            author_name: str,
            quote_date: str,
            created_by: int,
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
        except ValidationError as e:
            # raise CommandValidationError.from_validation_error(e) from e
            pass

        quote_number = await self.db.add_quote(new_quote)
        return quote_number

    @validate_call
    async def update_quote_date(self, chat_id: ChatId, quote_number: PositiveId, new_date: QuoteDate) -> bool:
        return await self.db.update_quote_date(chat_id, quote_number, new_date)

    @validate_call
    async def delete_quote(self, chat_id: ChatId, quote_number: PositiveId) -> bool:
        return await self.db.delete_quote(chat_id, quote_number)

    @validate_call
    async def set_chat_autopost(self, chat_id: ChatId, enabled: bool) -> None:
        return await self.db.set_chat_autopost(chat_id, enabled)

    @validate_call
    async def save_quote_message(self, chat_id: ChatId, message_id: PositiveId, quote_number: PositiveId) -> bool:
        return await self.db.save_quote_message(chat_id, message_id, quote_number)

    @validate_call
    async def get_quote_number_by_message(self, chat_id: ChatId, message_id: PositiveId) -> int | None:
        return await self.db.get_quote_number_by_message(chat_id, message_id)
