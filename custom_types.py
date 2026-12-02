from dataclasses import dataclass
import aiosqlite


@dataclass(frozen=True, slots=True)
class Quote:
    id: int
    chat_id: int
    quote_number: int
    quote_text: str
    author_name: str
    author_id: int
    quote_date: str | None
    created_by: int

    @classmethod
    def from_row(cls, row: aiosqlite.Row) -> Quote:
        return cls(
            id=row["id"],
            chat_id=row["chat_id"],
            quote_number=row["quote_number"],
            quote_text=row["quote_text"],
            author_name=row["author_name"],
            author_id=row["author_id"],
            quote_date=row["quote_date"],
            created_by=row["created_by"],
        )


@dataclass(frozen=True, slots=True)
class ChatSettings:
    chat_id: int
    time_zone: str
    quote_time: str
    autopost_enabled: bool

    @classmethod
    def from_row(cls, row: aiosqlite.Row) -> ChatSettings:
        return cls(
            chat_id=row["chat_id"],
            time_zone=row["time_zone"],
            quote_time=row["quote_time"],
            autopost_enabled=bool(row["autopost_enabled"]),
        )
