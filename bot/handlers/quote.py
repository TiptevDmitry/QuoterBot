import logging

from aiogram import Bot, Router
from aiogram.enums import ChatMemberStatus, ChatType
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import BaseFilter, Command, CommandObject
from aiogram.types import Chat, ChatMember, InlineKeyboardMarkup, Message, User

import validators
from bot import texts
from bot.keyboards import quotes_list_keyboard
from bot.services.autopost_scheduler import AutopostScheduler
from bot.services.quotes_service import QuotesService
from constants import TelegramLimits, TelegramServiceIds
from exceptions import BotError, TypeValidationError
from models import Quote, ChatSettings

log = logging.getLogger(__name__)

router: Router = Router(name="quote")

"""""""""""""""""""""""""""
    Internal methods
"""""""""""""""""""""""""""

_ADMIN_STATUSES: tuple[ChatMemberStatus, ...] = (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.CREATOR)
_SERVICE_IDS: tuple[int, ...] = (int(TelegramServiceIds.GROUP_ANONYMOUS_BOT), int(TelegramServiceIds.CHANNEL_BOT))


def _resolve_author(message: Message) -> tuple[int | None, str]:
    target: Message = message.reply_to_message or message
    target_user: User | None = target.from_user

    if target_user is not None and target_user.id not in _SERVICE_IDS:
        name: str = target_user.full_name.strip() or target_user.username or "Unknown"

        return target_user.id, name[: int(TelegramLimits.MAX_AUTHOR_LENGTH)]

    if target.sender_chat is not None and target.sender_chat.title:
        return None, target.sender_chat.title[: int(TelegramLimits.MAX_AUTHOR_LENGTH)]

    user: User | None = message.from_user

    if user is not None and user.id not in _SERVICE_IDS:
        name = user.full_name.strip() or user.username or "Unknown"

        return None, name[: int(TelegramLimits.MAX_AUTHOR_LENGTH)]

    return None, "Unknown"


async def _reply_to_user(message: Message, message_text: str, reply_markup: InlineKeyboardMarkup | None = None,
                         bot_error: BotError = TypeValidationError.Valid) -> Message:
    chat: Chat = message.chat
    user: User | None = message.from_user

    log.info(
        "Reply to user: chat_id = %s, chat_type = %s, chat_name = %s, user_id = %s, username = %s, message_id = %s, user_message = \"%s\"",
        chat.id, chat.type, chat.title or chat.username or "-", user.id if user is not None else None,
        user.username if user is not None else "-", message.message_id, message.text or message.caption or "",
        stacklevel=2)

    if bot_error is not TypeValidationError.Valid:
        log.info(
            "Reply to user with error: chat_id = %s, chat_type = %s, chat_name = %s, user_id = %s, username = %s, message_id = %s, bot_error = %s",
            chat.id, chat.type, chat.title or chat.username or "-", user.id if user is not None else None,
            user.username if user is not None else "-", message.message_id, bot_error.name,
            stacklevel=2)

    return await message.reply(text=message_text, reply_markup=reply_markup, allow_sending_without_reply=True)


async def _is_sender_of_command_an_admin(bot: Bot, message: Message) -> bool:
    chat: Chat = message.chat

    if chat.type == ChatType.PRIVATE:
        return True

    sender_chat: Chat | None = message.sender_chat

    if sender_chat is not None:
        if sender_chat.id == chat.id:
            return True

        return False

    user: User | None = message.from_user

    if user is None or user.id in _SERVICE_IDS:
        return False

    try:
        member: ChatMember = await bot.get_chat_member(chat.id, user.id)
    except TelegramAPIError:
        log.warning("get_chat_member failed: chat_id = %s, user_id = %s", chat.id, user.id)
        return False

    return member.status in _ADMIN_STATUSES


async def _can_modify_quote(bot: Bot, message: Message, quote: Quote) -> bool:
    if await _is_sender_of_command_an_admin(bot, message):
        return True

    user: User | None = message.from_user

    if user is None or user.id in _SERVICE_IDS or quote.author_id is None:
        return False

    return user.id == quote.author_id


"""""""""""""""""""""""""""
    Filters
"""""""""""""""""""""""""""


class Subcommand(BaseFilter):
    """Matches the command arguments against the subcommand chain and returns the remaining arguments"""

    def __init__(self, *subcommands: str) -> None:
        normalized: tuple[str, ...] = tuple(s.strip().lower() for s in subcommands)

        assert all(len(s.split()) == 1 for s in normalized), "Subcommand expects one word per argument."

        self.subcommands: tuple[str, ...] = normalized

    async def __call__(self, message: Message, command: CommandObject) -> bool | dict[str, str]:
        rest: str = command.args or ""

        for expected in self.subcommands:
            parts: list[str] = rest.split(maxsplit=1)

            if not parts or parts[0].lower() != expected:
                return False

            rest = parts[1] if len(parts) > 1 else ""

        return {"raw_args": rest}


"""""""""""""""""""""""""""
    Commands
"""""""""""""""""""""""""""


@router.message(Command("цитата", ignore_case=True), Subcommand("список"))
async def _list_quotes(message: Message, raw_args: str, service: QuotesService) -> None:
    chat_id: int = message.chat.id
    page: int = 1
    quotes, page, total_pages = await service.get_quotes_page_info(chat_id, page)

    if not quotes:
        await _reply_to_user(message, texts.NO_QUOTES)
        return

    quotes_numbers: list[int] = [quote.quote_number for quote in quotes]
    quotes_texts: list[str] = [quote.quote_text for quote in quotes]
    quotes_authors_names: list[str] = [quote.author_name for quote in quotes]
    quotes_dates: list[str] = [quote.quote_date if quote.quote_date else "" for quote in quotes]

    await _reply_to_user(message,
                         texts.format_quotes_list(quotes_numbers, quotes_texts, quotes_authors_names, quotes_dates),
                         reply_markup=quotes_list_keyboard(page, total_pages))


@router.message(Command("цитата", ignore_case=True), Subcommand("дня", "время"))
async def _day_time(message: Message, bot: Bot, raw_args: str, service: QuotesService,
                    autopost_scheduler: AutopostScheduler) -> None:
    if not await _is_sender_of_command_an_admin(bot, message):
        await _reply_to_user(message, texts.DOES_NOT_HAVE_SUFFICIENT_RIGHTS)
        return

    chat_id: int = message.chat.id
    args: list[str] = raw_args.split(maxsplit=1)

    if len(args) < 2:
        await _reply_to_user(message, texts.REQUIRED_PARAMETER_MISSING)
        return

    time_zone: str = args[0]
    quote_time: str = args[1].strip()

    if (error := validators.time_zone_validator(time_zone)) is not TypeValidationError.Valid:
        await _reply_to_user(message, texts.PARAMETER_HAS_INVALID_FORMAT, bot_error=error)
        return

    if (error := validators.quote_time_validator(quote_time)) is not TypeValidationError.Valid:
        await _reply_to_user(message, texts.PARAMETER_HAS_INVALID_FORMAT, bot_error=error)
        return

    await service.set_chat_schedule(chat_id, time_zone, quote_time)

    chat_settings: ChatSettings | None = await service.get_chat_settings(chat_id)

    if chat_settings is not None and chat_settings.autopost_enabled:
        autopost_scheduler.schedule(chat_settings)

    await _reply_to_user(message, texts.autopost_time_set(time_zone, quote_time))


@router.message(Command("цитата", ignore_case=True), Subcommand("дня", "автопост"))
async def _day_autopost(message: Message, bot: Bot, raw_args: str, service: QuotesService,
                        autopost_scheduler: AutopostScheduler) -> None:
    if not await _is_sender_of_command_an_admin(bot, message):
        await _reply_to_user(message, texts.DOES_NOT_HAVE_SUFFICIENT_RIGHTS)
        return

    chat_id: int = message.chat.id
    enabled: bool

    if not raw_args:
        await _reply_to_user(message, texts.REQUIRED_PARAMETER_MISSING)
        return

    arg: str = raw_args.strip().lower()

    if arg in texts.ENABLED_TEXTS:
        enabled = True
    elif arg in texts.DISABLED_TEXTS:
        enabled = False
    else:
        await _reply_to_user(message, texts.PARAMETER_HAS_INVALID_FORMAT)
        return

    await service.set_chat_autopost(chat_id, enabled)

    if enabled:
        chat_settings: ChatSettings | None = await service.get_chat_settings(chat_id)

        if chat_settings is not None:
            autopost_scheduler.schedule(chat_settings)
    else:
        autopost_scheduler.unschedule(chat_id)

    await _reply_to_user(message, texts.AUTOPOST_ENABLED if enabled else texts.AUTOPOST_DISABLED)


@router.message(Command("цитата", ignore_case=True), Subcommand("дня"))
async def _day(message: Message, service: QuotesService) -> None:
    if (quote := await service.get_random_quote(message.chat.id)) is not None:
        reply_message: Message = await _reply_to_user(message,
                                                      texts.format_quote_day(quote.quote_text, quote.author_name,
                                                                             quote.quote_date if quote.quote_date else ""))

        await service.save_quote_message(message.chat.id, reply_message.message_id, quote.quote_number)
    else:
        await _reply_to_user(message, texts.NO_QUOTES)


@router.message(Command("цитата", ignore_case=True), Subcommand("дата"))
async def _date(message: Message, bot: Bot, raw_args: str, service: QuotesService) -> None:
    chat_id: int = message.chat.id
    quote_number: int
    new_date: str

    if not raw_args:
        await _reply_to_user(message, texts.REQUIRED_PARAMETER_MISSING)
        return
    elif message.reply_to_message is not None:
        target: Message = message.reply_to_message

        if target.chat.id != chat_id:
            await _reply_to_user(message, texts.REPLY_IS_NOT_QUOTE)
            return

        if (quote_number_by_message := await service.get_quote_number_by_message(chat_id,
                                                                                 target.message_id)) is not None:
            quote_number = quote_number_by_message
            new_date = raw_args.strip()
        else:
            await _reply_to_user(message, texts.REPLY_IS_NOT_QUOTE)
            return
    else:
        args: list[str] = raw_args.split(maxsplit=1)

        if len(args) < 2:
            await _reply_to_user(message, texts.REQUIRED_PARAMETER_MISSING)
            return
        if not args[0].isdecimal() or len(args[0]) > 18:
            await _reply_to_user(message, texts.PARAMETER_HAS_INVALID_FORMAT)
            return

        quote_number = int(args[0])
        new_date = args[1].strip()

    if (error := validators.quote_number_validator(quote_number)) is not TypeValidationError.Valid:
        await _reply_to_user(message, texts.PARAMETER_HAS_INVALID_FORMAT, bot_error=error)
        return

    if (error := validators.quote_date_validator(new_date)) is not TypeValidationError.Valid:
        await _reply_to_user(message, texts.PARAMETER_HAS_INVALID_FORMAT, bot_error=error)
        return

    quote: Quote | None = await service.get_quote(chat_id, quote_number)

    if quote is None:
        await _reply_to_user(message, texts.COMMAND_NOT_EXECUTED + texts.quote_does_not_exist(quote_number))
        return

    if not await _can_modify_quote(bot, message, quote):
        await _reply_to_user(message, texts.DOES_NOT_HAVE_SUFFICIENT_RIGHTS)
        return

    reply_message: Message

    if (updated := await service.update_quote_date(chat_id, quote_number, new_date)) is True:
        reply_message = await _reply_to_user(message, texts.quote_date_set(quote_number, new_date))
    else:
        reply_message = await _reply_to_user(message, texts.quote_date_not_set(quote_number))

    await service.save_quote_message(chat_id, reply_message.message_id, quote_number)


@router.message(Command("цитата", ignore_case=True), Subcommand("удалить"))
async def _delete(message: Message, bot: Bot, raw_args: str, service: QuotesService) -> None:
    chat_id: int = message.chat.id
    quote_number: int

    if message.reply_to_message is not None:
        target: Message = message.reply_to_message

        if target.chat.id != chat_id:
            await _reply_to_user(message, texts.REPLY_IS_NOT_QUOTE)
            return

        if (quote_number_by_message := await service.get_quote_number_by_message(chat_id,
                                                                                 target.message_id)) is not None:
            quote_number = quote_number_by_message
        else:
            await _reply_to_user(message, texts.REPLY_IS_NOT_QUOTE)
            return
    elif arg := raw_args.strip():
        if not arg.isdecimal() or len(arg) > 18:
            await _reply_to_user(message, texts.PARAMETER_HAS_INVALID_FORMAT)
            return

        quote_number = int(arg)
    else:
        await _reply_to_user(message, texts.REQUIRED_PARAMETER_MISSING)
        return

    if (error := validators.quote_number_validator(quote_number)) is not TypeValidationError.Valid:
        await _reply_to_user(message, texts.PARAMETER_HAS_INVALID_FORMAT, bot_error=error)
        return

    quote: Quote | None = await service.get_quote(chat_id, quote_number)

    if quote is None:
        await _reply_to_user(message, texts.COMMAND_NOT_EXECUTED + texts.quote_does_not_exist(quote_number))
        return

    if not await _can_modify_quote(bot, message, quote):
        await _reply_to_user(message, texts.DOES_NOT_HAVE_SUFFICIENT_RIGHTS)
        return

    if (deleted := await service.delete_quote(chat_id, quote_number)) is True:
        await _reply_to_user(message, texts.quote_delete(quote_number))
    else:
        await _reply_to_user(message, texts.quote_not_delete(quote_number))


@router.message(Command("цитата", ignore_case=True), Subcommand())
async def _fallback(message: Message, bot: Bot, raw_args: str, service: QuotesService) -> None:
    chat_id: int = message.chat.id
    target: Message
    quote_text: str

    if message.reply_to_message is not None:
        target = message.reply_to_message

        if target.chat.id != chat_id:
            await _reply_to_user(message, texts.REPLY_IS_NOT_QUOTE)
            return

        if (quote_number_by_message := await service.get_quote_number_by_message(chat_id,
                                                                                 target.message_id)) is not None:
            m: Message = await _reply_to_user(message, texts.COMMAND_NOT_EXECUTED + texts.reply_is_quote(
                quote_number_by_message))

            await service.save_quote_message(chat_id, m.message_id, quote_number_by_message)
            return

        quote_text = (target.text or target.caption or "").strip()

    elif raw_args.strip():
        target = message
        quote_text = raw_args.strip()
    else:
        await _reply_to_user(message, texts.help_text(await _is_sender_of_command_an_admin(bot, message)))
        return

    author_id, author_name = _resolve_author(message)
    quote_date: str = target.date.strftime("%d-%m-%Y %H:%M")
    created_by: int | None = (
        message.sender_chat.id if message.sender_chat else message.from_user.id if message.from_user else None)

    if (error := validators.quote_text_validator(quote_text)) is not TypeValidationError.Valid:
        await _reply_to_user(message, texts.PARAMETER_HAS_INVALID_FORMAT, bot_error=error)
        return

    if (error := validators.author_id_validator(author_id)) is not TypeValidationError.Valid:
        await _reply_to_user(message, texts.PARAMETER_HAS_INVALID_FORMAT, bot_error=error)
        return

    if (error := validators.author_name_validator(author_name)) is not TypeValidationError.Valid:
        await _reply_to_user(message, texts.PARAMETER_HAS_INVALID_FORMAT, bot_error=error)
        return

    if (error := validators.quote_date_validator(quote_date)) is not TypeValidationError.Valid:
        await _reply_to_user(message, texts.PARAMETER_HAS_INVALID_FORMAT, bot_error=error)
        return

    if (error := validators.created_by_validator(created_by)) is not TypeValidationError.Valid:
        await _reply_to_user(message, texts.PARAMETER_HAS_INVALID_FORMAT, bot_error=error)
        return

    quote_number: int = await service.add_quote(chat_id=chat_id, quote_text=quote_text, author_id=author_id,
                                                author_name=author_name, quote_date=quote_date, created_by=created_by)

    await service.save_quote_message(chat_id, target.message_id, quote_number)

    reply_message: Message = await _reply_to_user(message, texts.quote_saved(quote_number))

    await service.save_quote_message(chat_id, reply_message.message_id, quote_number)
