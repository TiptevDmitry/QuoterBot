from aiogram.types import Message
from pydantic import ValidationError

from models import Quote
from database import Database
from exceptions import CommandValidationError


class QuotesService:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def add_quote(
            self,
            *,
            chat_id: int,
            quote_text: str,
            author_id: int | None,
            author_name: str,
            quote_date: str,
            created_by: int,
    ) -> int:
        try:
            quote: Quote = Quote(
                chat_id=chat_id,
                quote_text=quote_text,
                author_id=author_id,
                author_name=author_name,
                quote_date=quote_date,
                created_by=created_by,
            )
        except ValidationError as e:
            raise CommandValidationError.from_validation_error(e) from e

        quote_number = await self.db.add_quote(quote)
        return quote_number
