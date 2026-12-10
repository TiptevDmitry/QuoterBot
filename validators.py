import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from constants import AppLimits, TelegramLimits
from exceptions import TypeValidationError


def positive_int_validator(positive_int: int) -> TypeValidationError:
    if positive_int <= 0:
        return TypeValidationError.NotPositiveInt

    return TypeValidationError.Valid


def chat_id_validator(chat_id: int) -> TypeValidationError:
    if chat_id == 0:
        return TypeValidationError.ChatIdIsZero

    return TypeValidationError.Valid


def quote_number_validator(quote_number: int) -> TypeValidationError:
    return positive_int_validator(quote_number)


def quote_text_validator(quote_text: str) -> TypeValidationError:
    length: int = get_specific_length(quote_text)

    if length < 1 or length > int(AppLimits.MAX_QUOTE_TEXT_LENGTH):
        return TypeValidationError.IncorrectLengthQuoteText

    return TypeValidationError.Valid


def author_id_validator(author_id: int | None) -> TypeValidationError:
    if author_id is None:
        return TypeValidationError.Valid

    return positive_int_validator(author_id)


def author_name_validator(author_name: str) -> TypeValidationError:
    length: int = get_specific_length(author_name)

    if length < 1 or length > int(TelegramLimits.MAX_AUTHOR_LENGTH):
        return TypeValidationError.IncorrectLengthAuthorName

    return TypeValidationError.Valid


def quote_date_validator(quote_date: str) -> TypeValidationError:
    length: int = get_specific_length(quote_date)

    if length < 1 or length > int(AppLimits.MAX_QUOTE_DATE_LENGTH):
        return TypeValidationError.IncorrectLengthQuoteDate

    return TypeValidationError.Valid


def created_by_validator(created_by: int | None) -> TypeValidationError:
    if created_by is not None and created_by == 0:
        return TypeValidationError.CreatedByIsZero

    return TypeValidationError.Valid


def time_zone_validator(time_zone: str) -> TypeValidationError:
    length: int = get_specific_length(time_zone)

    if length < 1 or length > int(AppLimits.MAX_TIMEZONE_LENGTH):
        return TypeValidationError.IncorrectLengthTimeZone

    try:
        ZoneInfo(time_zone)
    except (ZoneInfoNotFoundError, ValueError):
        return TypeValidationError.IncorrectTimeZone

    return TypeValidationError.Valid


def quote_time_validator(quote_time: str) -> TypeValidationError:
    if not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", quote_time, re.ASCII):
        return TypeValidationError.IncorrectQuoteTime

    return TypeValidationError.Valid


def get_specific_length(s: str) -> int:
    return len(s.encode("utf-16-le")) // 2
