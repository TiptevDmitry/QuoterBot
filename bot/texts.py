from constants import TelegramLimits, AppLimits
from validators import get_specific_length

AUTOPOST_ENABLED: str = "В чате был включён автопост цитаты дня"
AUTOPOST_DISABLED: str = "В чате был выключён автопост цитаты дня"
NO_QUOTES: str = "Цитат нет"
LIST_OUTDATED: str = "Список устарел. Запросите его заново: \"/цитата список\""

COMMAND_NOT_EXECUTED: str = "Команда не выполнена.\n"
GETTING_HELP_WITH_COMMANDS: str = "\nИспользуйте команду \"/цитата\" для получения справки по доступным командам"
REQUIRED_PARAMETER_MISSING: str = f"{COMMAND_NOT_EXECUTED}Отсутствует обязательный (-ые) параметр (-ы). {GETTING_HELP_WITH_COMMANDS}"
PARAMETER_HAS_INVALID_FORMAT: str = f"{COMMAND_NOT_EXECUTED}Параметр (-ы) имеет (-ют) неправильный формат. {GETTING_HELP_WITH_COMMANDS}"
REPLY_IS_NOT_QUOTE: str = f"{COMMAND_NOT_EXECUTED}Указанное сообщение не является цитатой"
DOES_NOT_HAVE_SUFFICIENT_RIGHTS: str = f"{COMMAND_NOT_EXECUTED}У вас нет прав на её выполнение. {GETTING_HELP_WITH_COMMANDS}"
UNKNOWN_ERROR: str = "Неизвестная ошибка.\nПожалуйста, повторите попытку позже."

QUOTES_LIST_BUTTON_PREV = "<"
QUOTES_LIST_BUTTON_NEXT = ">"

ENABLED_TEXTS: list[str] = ["1", "on", "enabled", "вкл", "включить"]
DISABLED_TEXTS: list[str] = ["0", "off", "disabled", "выкл", "выключить"]


def autopost_time_set(time_zone: str, quote_time: str) -> str:
    return f"Время публикации цитаты дня изменено на {quote_time} по часовому поясу \"{time_zone}\""


def quote_date_set(quote_number: int, new_date: str) -> str:
    return f"Дата цитаты № {quote_number} изменена на \"{new_date}\""


def quote_date_not_set(quote_number: int) -> str:
    return f"Дата цитаты № {quote_number} не изменена"


def quote_delete(quote_number: int) -> str:
    return f"Цитата № {quote_number} удалена"


def quote_not_delete(quote_number: int) -> str:
    return f"Цитата № {quote_number} не удалена"


def quote_saved(quote_number: int) -> str:
    return f"Цитата сохранена под № {quote_number}"


def quote_does_not_exist(quote_number: int) -> str:
    return f"Цитата № {quote_number} не существует"


def reply_is_quote(quote_number: int) -> str:
    return f"Указанное сообщение уже является цитатой № {quote_number}"


def quotes_list_button_info(page: int, total: int) -> str:
    return f"{page}/{total}"


def format_quote_day(quote_text: str, quote_author: str, quote_date: str) -> str:
    return f"Цитата дня: «{quote_text}»\n— {quote_author}, {quote_date}"


def format_quote(quote_number: int, quote_text: str, quote_author: str, quote_date: str) -> str:
    return f"№ {quote_number} «{quote_text}»\n— {quote_author}, {quote_date}"


def format_quotes_list(quotes_numbers: list[int], quotes_texts: list[str], quotes_authors_names: list[str],
                       quotes_dates: list[str]) -> str:
    blocks: list[str] = []

    for quote_number, text, author, date in zip(quotes_numbers, quotes_texts, quotes_authors_names, quotes_dates):
        blocks.append(format_quote(quote_number, text, author, date))

    result = "Цитаты:"

    for block in blocks:
        candidate = f"{result}\n\n{block}"

        if get_specific_length(candidate) > int(TelegramLimits.MAX_MESSAGE_LENGTH):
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
    \"/цитата <текст>\" — сохранить текст как цитату. Автором цитаты будете вы
    \"/цитата\" + (ответ на сообщение) — сохранить текст сообщения, на которое вы отвечаете, как цитату. Автором цитаты будет автор сообщения на которое вы отвечаете

Читать:
    \"/цитата список\" — вывести список цитат чата по {AppLimits.MAX_COUNT_QUOTES_PER_PAGE} на страницу
    \"/цитата дня\" — показать случайную цитату из чата

Редактировать:
    \"/цитата дата <номер> <дата>\" — изменить дату цитаты по её номеру
    \"/цитата дата <дата>\" + (ответ на цитату) — изменить дату цитаты, привязанной к сообщению, на которое вы отвечаете

Удалить:
    \"/цитата удалить <номер>\" — удалить цитату по её номеру
    \"/цитата удалить\" + (ответ на цитату) — удалить цитату, привязанную к сообщению, на которое вы отвечаете
"""
    )

    if is_admin:
        text += (
            """
Автопост цитаты дня:
    \"/цитата дня время <часовой_пояс> <время>\" — настроить расписание ежедневной публикации цитаты дня
    \"/цитата дня автопост <вкл/выкл>\" — включить или выключить ежедневную автоматическую публикацию цитаты дня
"""
        )

    text += (
        f"""
Ограничения:
    \'<текст>\' - любой текст (1 <= длина текста <= {AppLimits.MAX_QUOTE_TEXT_LENGTH})
    \'<номер>\' - число (0 < значение числа)
    \'<дата>\' - любой текст (1 <= длина даты <= {AppLimits.MAX_QUOTE_DATE_LENGTH})"""
    )

    if is_admin:
        text += (
            f"""
    \'<часовой_пояс>\' - IANA-зона на английском языке ("Регион/Город", "UTC", "Etc/GMT+5", ...)
    \'<время>\' - время в формате ЧЧ:ММ (00:00 <= время <= 23:59)
    \'<вкл/выкл>\' - один из вариантов для включения: {ENABLED_TEXTS}, для выключения {DISABLED_TEXTS}
"""
        )
    else:
        text += (
            """
    В группе вы можете изменять и удалять только свои цитаты.
"""
        )

    return text
