import logging

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message
from pydantic import ValidationError

from constants import TelegramLimits
from database import Database
from models import Quote, ChatSettings
from services.quotes_service import QuotesService

log = logging.getLogger(__name__)

router: Router = Router(name="quote")


def _split_command_args(args: str) -> tuple[str, str]:
    if not args:
        return "", ""

    parts: list[str] = args.split(maxsplit=1)

    return parts[0], (parts[1].strip() if len(parts) > 1 else "")


@router.message(Command("цитата", ignore_case=True))
async def command_quote(message: Message, command: CommandObject, db: Database) -> None:
    if not message.from_user or not message.chat:
        return

    service: QuotesService = QuotesService(db)

    raw_args: str = (command.args or "").strip()
    command_arg, command_tail = _split_command_args(raw_args)
    command_arg_lower: str = command_arg.lower()

    # /цитата список
    if command_arg_lower == "список":
        await _handle_list_quotes(message, service)
    # /цитата дня ...
    elif command_arg_lower == "дня":
        day_arg, day_tail = _split_command_args(command_tail)
        day_arg_lower = day_arg.lower()

        # /цитата дня время <часовой пояс> <время>
        if day_arg_lower == "время":
            await _handle_set_autopost_time(message, day_tail, service)
        # /цитата дня автопост <вкл/выкл>
        elif day_arg_lower == "автопост":
            await _handle_set_autopost_enabled(message, day_tail, service)  #
        # /цитата дня
        else:
            await _handle_show_quote_of_day(message, service)
    # /цитата дата ...
    elif command_arg_lower == "дата":
        # /цитата дата <новая дата> + реплай
        if message.reply_to_message is not None:
            await _handle_set_quote_date_by_reply(message, command_tail, service)
        # /цитата дата <номер> <новая дата>
        else:
            await _handle_set_quote_date(message, command_tail, service)
    # /цитата удалить ...
    elif command_arg_lower == "удалить":
        # /цитата удалить + реплай
        if message.reply_to_message is not None:
            await _handle_delete_quote_by_reply(message, command_tail, service)
        # /цитата удалить <номер>
        else:
            await _handle_delete_quote(message, command_tail, service)
    # /цитата + реплай
    elif message.reply_to_message is not None:
        await _handle_add_quote_from_reply(message, service)
    # /цитата <текст>
    elif raw_args:
        await _handle_add_quote(message, raw_args, service)
    # /цитата
    else:
        await _handle_help(message)


def _resolve_author(message: Message) -> tuple[int | None, str]:
    target: Message = message.reply_to_message or message

    if target.from_user is not None:
        name: str = target.from_user.full_name.strip() or target.from_user.username or "Unknown"

        return target.from_user.id, name[: int(TelegramLimits.MAX_AUTHOR_LENGTH)]

    if target.sender_chat is not None and target.sender_chat.title:
        return None, target.sender_chat.title[: int(TelegramLimits.MAX_AUTHOR_LENGTH)]

    if message.from_user is not None:
        name: str = message.from_user.full_name.strip() or message.from_user.username or "Unknown"

        return None, name[: int(TelegramLimits.MAX_AUTHOR_LENGTH)]

    return None, "Unknown"


async def _handle_list_quotes(message: Message, service: QuotesService):
    log.debug("_handle_list_quotes")
    pass


async def _handle_set_autopost_time(message: Message, message_text: str, service: QuotesService):
    log.debug("_handle_set_autopost_time %s", message_text)
    pass


async def _handle_set_autopost_enabled(message: Message, message_text: str, service: QuotesService):
    log.debug("_handle_set_autopost_enabled %s", message_text)
    pass


async def _handle_show_quote_of_day(message: Message, service: QuotesService):
    log.debug("_handle_show_quote_of_day")
    pass


async def _handle_set_quote_date_by_reply(message: Message, message_text: str, service: QuotesService):
    log.debug("_handle_set_quote_date_by_reply %s", message_text)
    pass


async def _handle_set_quote_date(message: Message, message_text: str, service: QuotesService):
    log.debug("_handle_set_quote_date %s", message_text)
    pass


async def _handle_delete_quote_by_reply(message: Message, message_text: str, service: QuotesService):
    log.debug("_handle_delete_quote_by_reply %s", message_text)
    pass


async def _handle_delete_quote(message: Message, message_text: str, service: QuotesService):
    log.debug("_handle_delete_quote %s", message_text)
    pass


async def _handle_add_quote_from_reply(message: Message, service: QuotesService):
    log.debug("_handle_add_quote_from_reply")
    pass


async def _handle_add_quote(message: Message, message_text: str, service: QuotesService):
    log.debug("_handle_add_quote %s", message_text)

    if message.from_user is None:
        log.warning("Cannot determine created_by: message.from_user is None in chat %s", message.chat.id)
        await message.answer(
            "Не удалось определить автора: сообщение отправлено анонимно или от имени канала. Сохранить цитату невозможно")

        return

    target: Message = message.reply_to_message or message
    author_id, author_name = _resolve_author(message)
    quote_date: str = target.date.strftime("%d-%m-%Y %H:%M")

    try:
        quote: Quote = Quote(
            id=None,
            chat_id=message.chat.id,
            quote_number=None,
            quote_text=message_text,
            author_id=author_id,
            author_name=author_name,
            quote_date=quote_date,
            created_by=message.from_user.id,
        )
    except ValidationError as e:
        log.warning(
            "Quote validation failed in chat %s: %s",
            message.chat.id,
            e.errors(),
        )

        # await message.answer(message_to_user_from_error(e))

        return

    await service.add_quote(quote)

    await message.answer("Цитата сохранена")


async def _handle_help(message: Message):
    log.debug("_handle_help")

    await message.answer("help")
    pass
