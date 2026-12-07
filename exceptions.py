from enum import IntEnum


class QuoterBotError(Exception):
    pass


class BotError(IntEnum):
    pass


"""""""""""""""""""""""""""
CommandValidationErrors
"""""""""""""""""""""""""""


class TypeValidationError(BotError):
    Valid = 0


class CommandValidationError(QuoterBotError):
    def __init__(self, bot_errors: BotError) -> None:
        self.bot_errors = bot_errors


"""""""""""""""""""""""""""
ServiceErrors
"""""""""""""""""""""""""""


class ServiceError(QuoterBotError):
    pass
