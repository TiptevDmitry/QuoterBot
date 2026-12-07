from constants import TelegramLimits, AppLimits
from exceptions import BotError

AUTOPOST_ENABLED: str = "В чате был включён автопост цитаты дня"
DISABLED_ENABLED: str = "В чате был выключён автопост цитаты дня"
NO_QUOTES: str = "Цитат нет"

COMMAND_NOT_EXECUTED: str = "Команда не выполнена.\n"
GETTING_HELP_WITH_COMMANDS: str = "\nИспользуйте команду \"/цитата\" для получения справки по доступным командам"
REQUIRED_PARAMETER_MISSING: str = f"{COMMAND_NOT_EXECUTED}Отсутствует обязательный (-ые) параметр (-ы). {GETTING_HELP_WITH_COMMANDS}"
PARAMETER_HAS_INVALID_FORMAT: str = f"{COMMAND_NOT_EXECUTED}Параметр (-ы) имеет (-ют) неправильный формат. {GETTING_HELP_WITH_COMMANDS}"
REPLY_IS_NOT_QUOTE: str = f"{COMMAND_NOT_EXECUTED}Указанное сообщение не является цитатой"
DOES_NOT_HAVE_SUFFICIENT_RIGHTS: str = f"{COMMAND_NOT_EXECUTED}У вас нет прав на её выполнение. {GETTING_HELP_WITH_COMMANDS}"
UNKNOWN_ERROR: str = "Неизвестная ошибка.\nПожалуйста, повторите попытку позже."

QUOTES_LIST_BUTTON_PREV = "<"
QUOTES_LIST_BUTTON_NEXT = ">"

EnabledText: list[str] = ["1", "on", "enabled", "вкл", "включить"]
DisabledText: list[str] = ["0", "off", "disabled", "выкл", "выключить"]


def autopost_time_set(time_zone: str, quote_time: str) -> str:
    return f"Время публикации цитаты дня изменено на {quote_time} по часовому поясу \"{time_zone}\""


def quote_date_set(quote_number: int, new_date: str) -> str:
    return f"Время цитаты №{quote_number} изменено на \"{new_date}\""


def quote_date_not_set(quote_number: int) -> str:
    return f"Время цитаты №{quote_number} не изменено"


def quote_delete(quote_number: int) -> str:
    return f"Цитата №{quote_number} удалена"


def quote_not_delete(quote_number: int) -> str:
    return f"Цитата №{quote_number} не удалена"


def quote_saved(quote_number: int) -> str:
    return f"Цитата сохранена под №{quote_number}"


def quote_does_not_exist(quote_number: int) -> str:
    return f"Цитата №{quote_number} не существует"


def quotes_list_button_info(page: int, total: int) -> str:
    return f"{page}/{total}"


def format_quote_day(quote_text: str, quote_author: str, quote_date: str) -> str:
    return f"«{quote_text}»\n— {quote_author}, {quote_date}"


def format_quote(quote_number: int, quote_text: str, quote_author: str, quote_date: str) -> str:
    return f"№{quote_number} «{quote_text}»\n— {quote_author}, {quote_date}"


def format_quotes_list(quotes_numbers: list[int], quotes_texts: list[str], quotes_authors_names: list[str],
                       quotes_dates: list[str]) -> str:
    blocks: list[str] = []

    for quote_number, text, author, date in zip(quotes_numbers, quotes_texts, quotes_authors_names, quotes_dates):
        blocks.append(format_quote(quote_number, text, author, date))

    result = "Цитаты:"

    for block in blocks:
        candidate = f"{result}\n\n{block}"

        if len(candidate) > int(TelegramLimits.MAX_MESSAGE_LENGTH):
            result += "\n\n…"
            break

        result = candidate

    return result


def help_text(is_admin: bool) -> str:
    text: str = (
        f"""
Команды:

Помощь:
    \"/цитата\" — получить справку по доступным командам

Сохранить цитату:
    \"/цитата <текст>\" — сохранить текст
    \"/цитата\" + (ответ на сообщение) — сохранить сообщение

Читать:
    \"/цитата список\" — получить список цитат чата по {AppLimits.MAX_COUNT_QUOTES_PER_PAGE} на страницу
    \"/цитата дня\" — получить случайную цитату

Редактировать:
    \"/цитата дата <номер> <дата>\" — изменить дату цитаты по номеру цитата
    \"/цитата дата <дата>\" + (ответ на цитату) — изменить дату цитаты

Удалить:
    \"/цитата удалить <номер>\" — удалить цитату по её номеру
    \"/цитата удалить\" + (ответ на цитату) — удалить цитату
"""
    )

    if is_admin:
        text += (
            """
Автопост цитаты дня:
    \"/цитата дня время <часовой_пояс> <время>\" — задать расписание автопоста цитата дня
    \"/цитата дня автопост <вкл/выкл>\" — включить или выключить автопост цитаты дня
"""
        )

    text += (
        f"""
Ограничения:
    \'<текст>\' - любой текст (1 <= длинна текста <= {AppLimits.MAX_QUOTE_TEXT_LENGTH}) 
    \'<номер>\' - чисто (0 < значение числа)
    \'<дата>\' - любой текст (1 <= длинна даты <= {AppLimits.MAX_QUOTE_DATE_LENGTH})"""
    )

    if is_admin:
        text += (
            f"""
    \'<часовой_пояс>\' - часовой пояс в формате Регион/Город на английском языке
    \'<время>\' - время в формате ЧЧ:ММ (00:00 <= время <= 23:59)
    \'<вкл/выкл>\' - один из вариантов для включения: {EnabledText}, для выключения {DisabledText}
"""
        )
    else:
        text += (
            """
    В группе вы можете удалять только свои цитаты.
"""
        )

    return text
