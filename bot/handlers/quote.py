import logging

from aiogram import Router
from aiogram.filters import Command, CommandObject, BaseFilter
from aiogram.types import Message

import validators
from bot import texts
from bot.keyboards import quotes_list_keyboard
from constants import TelegramLimits
from exceptions import TypeValidationError
from services.quotes_service import QuotesService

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


class Subcommand(BaseFilter):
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
    log.debug("raw_args = %s", raw_args)

    chat_id: int = message.chat.id
    page: int = 1

    if raw_args.strip():
        if not raw_args.strip().isdigit():
            await message.answer(texts.ParameterMustBePositiveInt)
            return

        page = int(raw_args.strip())

    quotes, page, total_pages = await service.get_quotes_page_info(chat_id, page)

    if not quotes:
        await message.answer(texts.QUOTES_LIST_EMPTY)
        return

    quotes_numbers: list[int] = [quote.quote_number for quote in quotes]
    quotes_texts: list[str] = [quote.quote_text for quote in quotes]
    quotes_authors_names: list[str] = [quote.author_name for quote in quotes]
    quotes_dates: list[str] = [quote.quote_date if quote.quote_date else "" for quote in quotes]

    await message.answer(
        texts.format_quotes_list(quotes_numbers, quotes_texts, quotes_authors_names, quotes_dates, page, total_pages),
        reply_markup=quotes_list_keyboard(page, total_pages))

    log.debug("completed")


@router.message(Command("цитата", ignore_case=True), Subcommand("дня", "время"))
async def _day_time(message: Message, raw_args: str, service: QuotesService) -> None:
    log.debug("raw_args = %s", raw_args)

    chat_id: int = message.chat.id
    args: list[str] = raw_args.split(maxsplit=2)

    if len(args) < 2:
        await message.answer(texts.RequiredParameterMissing)
        return

    time_zone: str = args[0]
    quote_time: str = args[1]

    if (error := validators.time_zone_validator(time_zone)) is not TypeValidationError.Valid:
        await message.answer(texts.bot_error_to_message_text(error))
        log.debug("type_validation_error: %s", error.name)
        return

    if (error := validators.quote_time_validator(quote_time)) is not TypeValidationError.Valid:
        await message.answer(texts.bot_error_to_message_text(error))
        log.debug("type_validation_error: %s", error.name)
        return

    await service.set_chat_schedule(chat_id, time_zone, quote_time)

    await message.answer(texts.AutopostTimeSet, reply_to_message_id=message.message_id)


@router.message(Command("цитата", ignore_case=True), Subcommand("дня", "автопост"))
async def _day_autopost(message: Message, raw_args: str, service: QuotesService) -> None:
    log.debug("raw_args = %s", raw_args)

    chat_id: int = message.chat.id
    enabled: bool

    if not raw_args:
        await message.answer(texts.RequiredParameterMissing)
        return

    arg: str = raw_args.strip().lower()

    if arg in texts.EnabledText:
        enabled = True
    elif arg in texts.DisabledText:
        enabled = False
    else:
        await message.answer(texts.ParameterMustBeEnabledOrDisabledText)
        return

    await service.set_chat_autopost(chat_id, enabled)

    await message.answer(texts.AutopostEnabled if enabled else texts.DisabledEnabled,
                         reply_to_message_id=message.message_id)


@router.message(Command("цитата", ignore_case=True), Subcommand("дня"))
async def _day(message: Message, raw_args: str, service: QuotesService) -> None:
    log.debug("raw_args = %s", raw_args)

    if (quote := await service.get_random_quote(message.chat.id)) is not None:
        await message.answer(quote.quote_text)
    else:
        await message.answer(texts.NoQuotes)

    log.debug("completed")


@router.message(Command("цитата", ignore_case=True), Subcommand("дата"))
async def _date(message: Message, raw_args: str, service: QuotesService) -> None:
    log.debug("raw_args = %s", raw_args)

    chat_id: int = message.chat.id
    quote_number: int
    new_date: str
    args: list[str] = raw_args.split(maxsplit=2)

    if not args:
        await message.answer(texts.RequiredParameterMissing)
        return
    elif message.reply_to_message is not None:
        target: Message = message.reply_to_message

        if (quote_number_by_message := await service.get_quote_number_by_message(target.chat.id,
                                                                                 target.message_id)) is not None:
            quote_number = quote_number_by_message

            new_date = args[0]
        else:
            await message.answer(texts.ReplyIsNotQuote)
            return
    elif len(args) >= 2:
        if not args[0].isdigit():
            await message.answer(texts.ParameterMustBePositiveInt)
            return

        quote_number = int(args[0])

        new_date = args[1]
    else:
        await message.answer(texts.RequiredParameterMissing)
        return

    if (error := validators.quote_number_validator(quote_number)) is not TypeValidationError.Valid:
        await message.answer(texts.bot_error_to_message_text(error))
        log.debug("type_validation_error: %s", error.name)
        return

    if (error := validators.quote_date_validator(new_date)) is not TypeValidationError.Valid:
        await message.answer(texts.bot_error_to_message_text(error))
        log.debug("type_validation_error: %s", error.name)
        return

    await service.update_quote_date(chat_id, quote_number, new_date)

    await message.answer(texts.QuoteDateSet, reply_to_message_id=message.message_id)

    log.debug("completed, new_date = %s", new_date)


@router.message(Command("цитата", ignore_case=True), Subcommand("удалить"))
async def _delete(message: Message, raw_args: str, service: QuotesService) -> None:
    log.debug("raw_args = %s", raw_args)

    target: Message
    quote_number: int

    if message.reply_to_message is not None:
        target = message.reply_to_message

        if (quote_number_by_message := await service.get_quote_number_by_message(target.chat.id,
                                                                                 target.message_id)) is not None:
            quote_number = quote_number_by_message
        else:
            await message.answer(texts.ReplyIsNotQuote)
            return
    elif raw_args.strip():
        target = message

        if not raw_args.isdigit():
            await message.answer(texts.ParameterMustBePositiveInt)
            return

        quote_number = int(raw_args)
    else:
        await message.answer(texts.RequiredParameterMissing)
        return

    chat_id: int = target.chat.id

    if (error := validators.quote_number_validator(quote_number)) is not TypeValidationError.Valid:
        await message.answer(texts.bot_error_to_message_text(error))
        log.debug("type_validation_error: %s", error.name)
        return

    if (deleted := await service.delete_quote(chat_id, quote_number)) is True:
        await message.answer(texts.QuoteDelete, reply_to_message_id=message.message_id)
    else:
        await message.answer(texts.QuoteNotDelete, reply_to_message_id=message.message_id)

    log.debug("completed, deleted = %s", deleted)


@router.message(Command("цитата", ignore_case=True), Subcommand())
async def _fallback(message: Message, raw_args: str, service: QuotesService) -> None:
    log.debug("raw_args = %s", raw_args)

    target: Message
    quote_text: str

    if message.reply_to_message is not None:
        target = message.reply_to_message
        quote_text = (target.text or target.caption or "").strip()
    elif raw_args.strip():
        target = message
        quote_text = raw_args.strip()
    else:
        await message.answer(texts.HELP)
        return

    if message.from_user is None:
        await message.answer(texts.NotIdentifyAuthorError)
        return

    chat_id: int = message.chat.id
    author_id, author_name = _resolve_author(message)
    quote_date: str = target.date.strftime("%d-%m-%Y %H:%M")
    created_by: int = message.from_user.id

    if (error := validators.quote_text_validator(quote_text)) is not TypeValidationError.Valid:
        await message.answer(texts.bot_error_to_message_text(error))
        log.debug("type_validation_error: %s", error.name)
        return

    if (error := validators.author_id_validator(author_id)) is not TypeValidationError.Valid:
        await message.answer(texts.bot_error_to_message_text(error))
        log.debug("type_validation_error: %s", error.name)
        return

    if (error := validators.author_name_validator(author_name)) is not TypeValidationError.Valid:
        await message.answer(texts.bot_error_to_message_text(error))
        log.debug("type_validation_error: %s", error.name)
        return

    if (error := validators.quote_date_validator(quote_date)) is not TypeValidationError.Valid:
        await message.answer(texts.bot_error_to_message_text(error))
        log.debug("type_validation_error: %s", error.name)
        return

    if (error := validators.created_by_validator(created_by)) is not TypeValidationError.Valid:
        await message.answer(texts.bot_error_to_message_text(error))
        log.debug("type_validation_error: %s", error.name)
        return

    quote_number: int = await service.add_quote(
        chat_id=chat_id,
        quote_text=quote_text,
        author_id=author_id,
        author_name=author_name,
        quote_date=quote_date,
        created_by=created_by,
    )

    await service.save_quote_message(chat_id, target.message_id, quote_number)

    await message.answer(texts.quote_saved(quote_number), reply_to_message_id=message.message_id)

    log.debug("completed, quote_number = %s", quote_number)
