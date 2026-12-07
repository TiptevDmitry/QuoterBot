from typing import Annotated, Self
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import aiosqlite
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from constants import AppLimits, TelegramLimits


def _not_zero(i: int) -> int:
    if i == 0:
        raise ValueError("chat_id must not be 0")
    return i


def _known_tz(s: str) -> str:
    try:
        ZoneInfo(s)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError("unknown timezone") from exc
    return s


PositiveId = Annotated[int, Field(gt=0)]
NotZeroId = Annotated[int, AfterValidator(_not_zero)]
QuoteText = Annotated[str, StringConstraints(
    strip_whitespace=True, min_length=1, max_length=int(AppLimits.MAX_QUOTE_TEXT_LENGTH))]
AuthorName = Annotated[str, StringConstraints(
    strip_whitespace=True, min_length=1, max_length=int(TelegramLimits.MAX_AUTHOR_LENGTH))]
QuoteDate = Annotated[str, StringConstraints(
    strip_whitespace=True, min_length=1, max_length=int(AppLimits.MAX_QUOTE_DATE_LENGTH))]
TimeZone = Annotated[str, StringConstraints(
    strip_whitespace=True, min_length=1, max_length=int(AppLimits.MAX_TIMEZONE_LENGTH)),
AfterValidator(_known_tz)]
QuoteTime = Annotated[str, StringConstraints(
    strip_whitespace=True, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]


class NewQuote(BaseModel):
    model_config = ConfigDict(frozen=True)
    chat_id: NotZeroId
    quote_text: QuoteText
    author_id: PositiveId | None = None
    author_name: AuthorName
    quote_date: QuoteDate | None = None
    created_by: NotZeroId | None = None


class Quote(NewQuote):
    id: PositiveId
    quote_number: PositiveId

    @classmethod
    def from_row(cls, row: aiosqlite.Row) -> Self:
        return cls.model_validate(dict(row))


class ChatSettings(BaseModel):
    model_config = ConfigDict(frozen=True)

    chat_id: NotZeroId
    time_zone: TimeZone
    quote_time: QuoteTime
    autopost_enabled: bool

    @classmethod
    def from_row(cls, row: aiosqlite.Row) -> Self:
        return cls.model_validate(dict(row))
