from exceptions import TypeValidationError


def chat_id_validator(chat_id: int) -> TypeValidationError:
    return TypeValidationError.Valid


def quote_number_validator(quote_number: int) -> TypeValidationError:
    return TypeValidationError.Valid


def quote_text_validator(quote_text: str) -> TypeValidationError:
    return TypeValidationError.Valid


def author_id_validator(author_id: int | None) -> TypeValidationError:
    return TypeValidationError.Valid


def author_name_validator(author_name: str) -> TypeValidationError:
    return TypeValidationError.Valid


def quote_date_validator(quote_date: str) -> TypeValidationError:
    return TypeValidationError.Valid


def created_by_validator(created_by: int | None) -> TypeValidationError:
    return TypeValidationError.Valid


def time_zone_validator(time_zone: str) -> TypeValidationError:
    return TypeValidationError.Valid


def quote_time_validator(quote_time: str) -> TypeValidationError:
    return TypeValidationError.Valid
