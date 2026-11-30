import asyncio

from aiogram import Bot, Dispatcher

from config import settings
from database import Database
from bot.handlers import quote_router

async def main() -> None:
    db: Database = Database(settings.db_path)
    await db.open()

    bot: Bot = Bot(token=settings.bot_token)
    dp: Dispatcher = Dispatcher()

    dp["db"] = db
    dp.include_router(quote_router)

    try:
        await dp.start_polling(bot)
    finally:
        if bot.session:
            await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
