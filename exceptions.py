from pydantic import ValidationError
from pydantic_core import ErrorDetails


class QuoterBotError(Exception):
    pass


"""
CommandValidationErrors
"""


class CommandValidationError(QuoterBotError):
    def __init__(self, message: str, field: str | None = None) -> None:
        super().__init__(message)
        self.field = field

    @classmethod
    def from_validation_error(cls, e: ValidationError) -> CommandValidationError:
        errors: list[ErrorDetails] = e.errors()

        if not errors:
            return cls("invalid data")

        first: ErrorDetails = errors[0]
        field: str | None = str(first["loc"][0]) if first.get("loc") else None
        message: str = first.get("msg", "invalid data")

        return cls(message=message, field=field)


class NotIdentifyAuthorError(CommandValidationError):
    pass


"""
ServiceErrors
"""


class ServiceError(QuoterBotError):
    pass
