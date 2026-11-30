from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from database import Database

router: Router = Router(name="quote")

@router.message(Command("цитата", ignore_case=True))
async def command_quote(message: Message, command: CommandObject, db: Database)-> None:
    if not message.from_user or not message.chat:
        return

    args: str = (command.args or "").strip()
    
    if args:
        args = args.lower()
    #else:
