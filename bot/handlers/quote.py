from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from database import Database

router: Router = Router(name="quote")

def _split_command_args(args: str) -> tuple[str, str]:
    if not args:
        return "", ""

    parts: list[str] = args.split(maxsplit=1)

    return parts[0], (parts[1].strip() if len(parts) > 1 else "")

@router.message(Command("цитата", ignore_case=True))
async def command_quote(message: Message, command: CommandObject, db: Database)-> None:
    if not message.from_user or not message.chat:
        return

    #service: QuotesService = QuotesService(db)
    service = 1

    raw_args : str = (command.args  or "").strip()
    command_arg, command_tail  = _split_command_args(raw_args )
    command_arg_lower: str = command_arg.lower()

    """if raw_args:
        await message.reply(raw_args)
    if command_arg:
        await message.reply(command_arg)
    if command_tail:
        await message.reply(command_tail)"""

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
            await _handle_set_autopost_enabled(message, day_tail, service) #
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

async def _handle_list_quotes(message: Message, service: """QuotesService"""):
    await message.answer(f"_handle_list_quotes")
    pass

async def _handle_set_autopost_time(message: Message, message_text: str, service: """QuotesService"""):
    await message.answer(f"_handle_set_autopost_time {message_text}")
    pass

async def _handle_set_autopost_enabled(message: Message, message_text: str, service: """QuotesService"""):
    await message.answer(f"_handle_set_autopost_enabled {message_text}")
    pass

async def _handle_show_quote_of_day(message: Message, service: """QuotesService"""):
    await message.answer(f"_handle_show_quote_of_day")
    pass

async def _handle_set_quote_date_by_reply(message: Message, message_text: str, service: """QuotesService"""):
    await message.answer(f"_handle_set_quote_date_by_reply {message_text}")
    pass

async def _handle_set_quote_date(message: Message, message_text: str, service: """QuotesService"""):
    await message.answer(f"_handle_set_quote_date {message_text}")
    pass

async def _handle_delete_quote_by_reply(message: Message, message_text: str, service: """QuotesService"""):
    await message.answer(f"_handle_delete_quote_by_reply {message_text}")
    pass

async def _handle_delete_quote(message: Message, message_text: str, service: """QuotesService"""):
    await message.answer(f"_handle_delete_quote {message_text}")
    pass

async def _handle_add_quote_from_reply(message: Message, service: """QuotesService"""):
    await message.answer(f"_handle_add_quote_from_reply")
    pass

async def _handle_add_quote(message: Message, message_text: str, service: """QuotesService"""):
    await message.answer(f"_handle_add_quote {message_text}")
    pass

async def _handle_help(message: Message):
    await message.answer(f"_handle_help")
    pass

