from enum import IntEnum, auto


class QuoterBotError(Exception):
    pass


class BotError(IntEnum):
    pass


"""""""""""""""""""""""""""
CommandValidationErrors
"""""""""""""""""""""""""""


class TypeValidationError(BotError):
    Valid = auto()
    NotPositiveInt = auto()
    IncorrectLengthQuoteText = auto()
    IncorrectLengthAuthorName = auto()
    IncorrectLengthQuoteDate = auto()
    CreatedByIsZero = auto()
    IncorrectLengthTimeZone = auto()
    IncorrectTimeZone = auto()
    ChatIdIsZero = auto()
    IncorrectQuoteTime = auto()


class CommandValidationError(QuoterBotError):
    def __init__(self, bot_errors: BotError) -> None:
        self.bot_errors = bot_errors


"""""""""""""""""""""""""""
ServiceErrors
"""""""""""""""""""""""""""


class ServiceError(QuoterBotError):
    pass
