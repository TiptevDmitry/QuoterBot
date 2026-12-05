from exceptions import BotError

HELP: str = "HELP"
NotIdentifyAuthorError: str = "NotIdentifyAuthorError"
ParameterMustBePositiveInt: str = "ParameterMustBePositiveInt"
ReplyIsNotQuote: str = "ReplyIsNotQuote"
QuoteDelete: str = "QuoteDelete"
QuoteNotDelete: str = "QuoteNotDelete"
NoQuotes: str = "NoQuotes"
RequiredParameterMissing: str = "RequiredParameterMissing"
ParameterMustBeEnabledOrDisabledText: str = "ParameterMustBeEnabledOrDisabledText"
AutopostEnabled: str = "AutopostEnabled"
DisabledEnabled: str = "DisabledEnabled"

EnabledText: list[str] = ["1", "on", "enabled", "вкл", "включил"]
DisabledText: list[str] = ["0", "off", "disabled", "выкл", "выключил"]


def quote_saved(number: int) -> str:
    return f"Цитата сохранена под номером {number}"


def bot_error_to_message_text(bot_error: BotError) -> str:
    return "bot_error_to_message_text"
