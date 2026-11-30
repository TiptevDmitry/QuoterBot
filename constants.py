from enum import IntEnum

class TelegramLimits(IntEnum):
    """Telegram limits"""
    MAX_MESSAGE_LENGTH = 4096
    MAX_FIRST_NAME_LENGTH = 64
    MAX_LAST_NAME_LENGTH = 64
    MAX_AUTHOR_LENGTH = 129  # MAX_FIRST_NAME_LENGTH + ' ' + MAX_LAST_NAME_LENGTH

class AppLimits(IntEnum):
    """App limits"""
    MAX_TIMEZONE_LENGTH = 64
    MAX_QUOTE_DATE_LENGTH = 256