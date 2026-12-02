from aiogram.types import Message

from models import Quote
from database import Database


class QuotesService:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def add_quote(self, quote: Quote) -> None:
        await self.db.add_quote(quote)
