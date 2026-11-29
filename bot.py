import asyncio

from aiogram import Bot, Dispatcher

from config import settings
from database import Database

async def main() -> None:
    #bot: Bot = Bot(token=settings.bot_token)

    #dp: Dispatcher = Dispatcher()

    db: Database = Database(settings.db_path)

    await db.open()

    #dp["db"] = db

    #await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
