from typing import Annotated, Self

import aiosqlite
from pydantic import AfterValidator, BaseModel, ConfigDict, Field

import validators
from exceptions import TypeValidationError, CommandValidationError


def _check_positive_int(i: int) -> int:
    if (error := validators.positive_int_validator(i)) is not TypeValidationError.Valid:
        raise CommandValidationError(error)

    return i


def _check_chat_id(i: int) -> int:
    if (error := validators.chat_id_validator(i)) is not TypeValidationError.Valid:
        raise CommandValidationError(error)

    return i


def _check_quote_number(i: int) -> int:
    if (error := validators.quote_number_validator(i)) is not TypeValidationError.Valid:
        raise CommandValidationError(error)

    return i


def _check_quote_text(s: str) -> str:
    if (error := validators.quote_text_validator(s)) is not TypeValidationError.Valid:
        raise CommandValidationError(error)

    return s


def _check_author_id(i: int) -> int:
    if (error := validators.author_id_validator(i)) is not TypeValidationError.Valid:
        raise CommandValidationError(error)

    return i


def _check_author_name(s: str) -> str:
    if (error := validators.author_name_validator(s)) is not TypeValidationError.Valid:
        raise CommandValidationError(error)

    return s


def _check_quote_date(s: str) -> str:
    if (error := validators.quote_date_validator(s)) is not TypeValidationError.Valid:
        raise CommandValidationError(error)

    return s


def _check_created_by(i: int) -> int:
    if (error := validators.created_by_validator(i)) is not TypeValidationError.Valid:
        raise CommandValidationError(error)

    return i


def _check_time_zone(s: str) -> str:
    if (error := validators.time_zone_validator(s)) is not TypeValidationError.Valid:
        raise CommandValidationError(error)

    return s


def _check_quote_time(s: str) -> str:
    if (error := validators.quote_time_validator(s)) is not TypeValidationError.Valid:
        raise CommandValidationError(error)

    return s


PositiveInt = Annotated[int, AfterValidator(_check_positive_int)]

QuoteId = Annotated[int, AfterValidator(_check_positive_int)]
ChatId = Annotated[int, AfterValidator(_check_chat_id)]
AuthorId = Annotated[int, AfterValidator(_check_author_id)]
QuoteNumber = Annotated[int, AfterValidator(_check_quote_number)]
CreatedBy = Annotated[int, AfterValidator(_check_created_by)]
QuoteText = Annotated[str, AfterValidator(_check_quote_text)]
AuthorName = Annotated[str, AfterValidator(_check_author_name)]
QuoteDate = Annotated[str, AfterValidator(_check_quote_date)]
TimeZone = Annotated[str, AfterValidator(_check_time_zone)]
QuoteTime = Annotated[str, AfterValidator(_check_quote_time)]

SendRate = Annotated[int, Field(ge=1, le=30)]
SendWorkers = Annotated[int, Field(ge=1, le=100)]
ThrottleCooldown = Annotated[float, Field(ge=0)]


class NewQuote(BaseModel):
    model_config = ConfigDict(frozen=True)

    chat_id: ChatId
    quote_text: QuoteText
    author_id: AuthorId | None = None
    author_name: AuthorName
    quote_date: QuoteDate | None = None
    created_by: CreatedBy | None = None


class Quote(NewQuote):
    id: QuoteId
    quote_number: QuoteNumber

    @classmethod
    def from_row(cls, row: aiosqlite.Row) -> Self:
        return cls.model_validate(dict(row))


class ChatSettings(BaseModel):
    model_config = ConfigDict(frozen=True)

    chat_id: ChatId
    time_zone: TimeZone
    quote_time: QuoteTime
    autopost_enabled: bool

    @classmethod
    def from_row(cls, row: aiosqlite.Row) -> Self:
        return cls.model_validate(dict(row))
