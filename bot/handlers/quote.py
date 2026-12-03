import logging
from typing import LiteralString

from aiogram import Router, F
from aiogram.filters import Command, CommandObject, BaseFilter
from aiogram.types import Message
from pydantic import ValidationError

from constants import TelegramLimits
from database import Database
from models import Quote, ChatSettings
from services.quotes_service import QuotesService
from bot import texts
from exceptions import NotIdentifyAuthorError

log = logging.getLogger(__name__)

router: Router = Router(name="quote")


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


class SubcommandMatcher(BaseFilter):
    def __init__(self, *subcommands: str, must_contain_text: bool) -> None:
        self.subcommands: tuple[str, ...] = tuple(word.lower() for word in subcommands)
        self.must_contain_text: bool = must_contain_text

    async def __call__(self, message: Message, command: CommandObject) -> bool | dict[str, str]:
        rest: str = command.args or ""

        for expected in self.subcommands:
            parts: list[str] = rest.split(maxsplit=1)

            if not parts or parts[0].lower() != expected:
                return False

            rest = parts[1] if len(parts) > 1 else ""

        if self.must_contain_text and not rest.strip():
            return False

        return {"quote_text": rest}


@router.message(Command("цитата", ignore_case=True), F.reply_to_message)
async def _handle_add_quote_from_reply(message: Message, service: QuotesService) -> None:
    reply: Message | None = message.reply_to_message
    quote_text: str = reply.text if reply and reply.text else ""

    log.debug("_handle_add_quote_from_reply: %s", quote_text)

    if message.from_user is None:
        log.warning("Cannot determine created_by: message.from_user is None in chat %s", message.chat.id)
        raise NotIdentifyAuthorError

    target: Message = message.reply_to_message or message
    author_id, author_name = _resolve_author(message)
    quote_date: str = target.date.strftime("%d-%m-%Y %H:%M")

    quote_number: int = await service.add_quote(
        chat_id=message.chat.id,
        quote_text=quote_text,
        author_id=author_id,
        author_name=author_name,
        quote_date=quote_date,
        created_by=message.from_user.id,
    )

    await message.answer(texts.quote_saved(quote_number))

    log.debug("_handle_add_quote_from_reply: %s\ncompleted", quote_text)


@router.message(Command("цитата", ignore_case=True), SubcommandMatcher(must_contain_text=True))
async def _handle_add_quote(message: Message, quote_text: str, service: QuotesService) -> None:
    log.debug("_handle_add_quote: %s", quote_text)

    if message.from_user is None:
        log.warning("Cannot determine created_by: message.from_user is None in chat %s", message.chat.id)
        raise NotIdentifyAuthorError

    target: Message = message.reply_to_message or message
    author_id, author_name = _resolve_author(message)
    quote_date: str = target.date.strftime("%d-%m-%Y %H:%M")

    quote_number: int = await service.add_quote(
        chat_id=message.chat.id,
        quote_text=quote_text,
        author_id=author_id,
        author_name=author_name,
        quote_date=quote_date,
        created_by=message.from_user.id,
    )

    await message.answer(texts.quote_saved(quote_number))

    log.debug("_handle_add_quote: %s\ncompleted", quote_text)

    @router.message(Command("цитата", ignore_case=True))
    async def _handle_help(message: Message) -> None:
        log.debug("_handle_help")

        await message.answer(texts.HELP)

        log.debug("_handle_help\ncompleted")


# def _split_command_args(args: str) -> tuple[str, str]:
#    if not args:
#        return "", ""
#
#    parts: list[str] = args.split(maxsplit=1)
#
#    return parts[0], (parts[1].strip() if len(parts) > 1 else "")

#     @router.message(Command("цитата", ignore_case=True))
#     async def command_quote(message: Message, command: CommandObject, db: Database) -> None:
#        if not message.from_user or not message.chat:
#            return
#
#        service: QuotesService = QuotesService(db)
#
#
#
#    raw_args: str = (command.args or "").strip()
#    command_arg, command_tail = _split_command_args(raw_args)
#    command_arg_lower: str = command_arg.lower()
#
#    # /цитата список
#    if command_arg_lower == "список":
#        await _handle_list_quotes(message, service)
#    # /цитата дня ...
#    elif command_arg_lower == "дня":
#        day_arg, day_tail = _split_command_args(command_tail)
#        day_arg_lower = day_arg.lower()
#
#        # /цитата дня время <часовой пояс> <время>
#        if day_arg_lower == "время":
#            await _handle_set_autopost_time(message, day_tail, service)
#        # /цитата дня автопост <вкл/выкл>
#        elif day_arg_lower == "автопост":
#            await _handle_set_autopost_enabled(message, day_tail, service)  #
#        # /цитата дня
#        else:
#            await _handle_show_quote_of_day(message, service)
#    # /цитата дата ...
#    elif command_arg_lower == "дата":
#        # /цитата дата <новая дата> + реплай
#        if message.reply_to_message is not None:
#            await _handle_set_quote_date_by_reply(message, command_tail, service)
#        # /цитата дата <номер> <новая дата>
#        else:
#            await _handle_set_quote_date(message, command_tail, service)
#    # /цитата удалить ...
#    elif command_arg_lower == "удалить":
#        # /цитата удалить + реплай
#        if message.reply_to_message is not None:
#            await _handle_delete_quote_by_reply(message, command_tail, service)
#        # /цитата удалить <номер>
#        else:
#            await _handle_delete_quote(message, command_tail, service)
#    # /цитата + реплай
#    elif message.reply_to_message is not None:
#        await _handle_add_quote_from_reply(message, service)
#    # /цитата <текст>
#    # elif raw_args:
#    #    await _handle_add_quote(message, raw_args, service)
#    # /цитата
#    else:
#        await _handle_help(message)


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
