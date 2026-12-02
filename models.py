import re
from typing import Self
from dataclasses import dataclass
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import aiosqlite
from pydantic import BaseModel, ConfigDict, Field, field_validator

from constants import AppLimits, TelegramLimits


class Quote(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: int | None = Field(default=None, gt=0)
    chat_id: int
    quote_number: int | None = Field(default=None, gt=0)
    quote_text: str
    author_id: int | None = Field(default=None, gt=0)
    author_name: str
    quote_date: str | None = Field(default=None)
    created_by: int = Field(gt=0)

    @field_validator("chat_id")
    @classmethod
    def _validate_chat_id(cls, v: int) -> int:
        if v == 0:
            raise ValueError("chat_id must not be 0")

        return v

    @field_validator("quote_text")
    @classmethod
    def _validate_quote_text(cls, s: str) -> str:
        s = s.strip()

        if not (1 <= len(s) <= int(AppLimits.MAX_QUOTE_TEXT_LENGTH)):
            raise ValueError("invalid quote_text length")

        return s

    @field_validator("author_name")
    @classmethod
    def _validate_author_name(cls, s: str) -> str:
        s = s.strip()

        if not (1 <= len(s) <= int(TelegramLimits.MAX_AUTHOR_LENGTH)):
            raise ValueError("invalid author_name length")

        return s

    @field_validator("quote_date")
    @classmethod
    def _validate_quote_date(cls, s: str | None) -> str | None:
        if s is None:
            return None

        s = s.strip()

        if not (1 <= len(s) <= int(AppLimits.MAX_QUOTE_DATE_LENGTH)):
            raise ValueError("invalid quote_date length")

        return s

    @classmethod
    def from_row(cls, row: aiosqlite.Row) -> Self:
        return cls.model_validate(dict(row))


class ChatSettings(BaseModel):
    model_config = ConfigDict(frozen=True)

    chat_id: int
    time_zone: str
    quote_time: str
    autopost_enabled: bool

    @field_validator("chat_id")
    @classmethod
    def _validate_chat_id(cls, i: int) -> int:
        if i == 0:
            raise ValueError("chat_id must not be 0")

        return i

    @field_validator("time_zone")
    @classmethod
    def _validate_time_zone(cls, s: str) -> str:
        s = s.strip()

        if not (1 <= len(s) <= AppLimits.MAX_TIMEZONE_LENGTH):
            raise ValueError("invalid time_zone length")

        try:
            ZoneInfo(s)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError("unknown timezone") from exc

        return s

    @field_validator("quote_time")
    @classmethod
    def _validate_quote_time(cls, s: str) -> str:
        s = s.strip()

        if not re.compile(r"^([01]\d|2[0-3]):[0-5]\d$").match(s):
            raise ValueError("invalid quote_time format, expected HH:MM")

        return s

    @classmethod
    def from_row(cls, row: aiosqlite.Row) -> Self:
        return cls.model_validate(dict(row))
