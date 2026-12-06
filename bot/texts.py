from constants import TelegramLimits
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
QuoteDateSet: str = "QuoteDateSet"
AutopostTimeSet: str = "AutopostTimeSet"
QUOTES_LIST_BUTTON_PREV = "<"
QUOTES_LIST_BUTTON_NEXT = ">"
QUOTES_LIST_EMPTY: str = "QUOTES_LIST_EMPTY"

EnabledText: list[str] = ["1", "on", "enabled", "вкл", "включил"]
DisabledText: list[str] = ["0", "off", "disabled", "выкл", "выключил"]


def quote_saved(number: int) -> str:
    return f"Цитата сохранена под номером {number}"


def bot_error_to_message_text(bot_error: BotError) -> str:
    return "bot_error_to_message_text"


def quotes_list_button_info(page: int, total: int) -> str:
    return f"{page}/{total}"


def format_quotes_list(quotes_numbers: list[int], quotes_texts: list[str], quotes_authors_names: list[str],
                       quotes_dates: list[str], page: int, total_pages: int) -> str:
    blocks: list[str] = []

    for quote_number, text, author, date in zip(quotes_numbers, quotes_texts, quotes_authors_names, quotes_dates):
        blocks.append(f"№{quote_number} «{text}»\n— {author}, {date}")

    result = "Цитаты:"

    for block in blocks:
        candidate = f"{result}\n\n{block}"

        if len(candidate) > int(TelegramLimits.MAX_MESSAGE_LENGTH):
            result += "\n\n…"
            break

        result = candidate

    return result
