from aiogram import Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, Message

from bot import texts
from bot.callback_data import QuotesPageCallbackData
from bot.keyboards import quotes_list_keyboard
from bot.services.quotes_service import QuotesService

router: Router = Router(name="callbacks")


@router.callback_query(QuotesPageCallbackData.filter())
async def _quotes_page_callback(callback: CallbackQuery, callback_data: QuotesPageCallbackData,
                                service: QuotesService) -> None:
    """Rendering the requested quotes page in the same message"""

    if not isinstance(callback.message, Message):
        await callback.answer(texts.LIST_OUTDATED, show_alert=True)
        return

    chat_id: int = callback.message.chat.id

    quotes, page, total_pages = await service.get_quotes_page_info(chat_id, callback_data.page)

    if not quotes:
        await callback.answer(texts.NO_QUOTES, show_alert=True)
        return

    quotes_numbers: list[int] = [quote.quote_number for quote in quotes]
    quotes_texts: list[str] = [quote.quote_text for quote in quotes]
    quotes_authors_names: list[str] = [quote.author_name for quote in quotes]
    quotes_dates: list[str] = [quote.quote_date if quote.quote_date else "" for quote in quotes]

    try:
        await callback.message.edit_text(
            texts.format_quotes_list(quotes_numbers, quotes_texts, quotes_authors_names, quotes_dates),
            reply_markup=quotes_list_keyboard(page, total_pages))
    except TelegramBadRequest as e:
        description: str = str(e).lower()

        if "message is not modified" in description:
            pass
        elif "message can't be edited" in description or "message to edit not found" in description:
            await callback.answer(texts.LIST_OUTDATED, show_alert=True)
            return
        else:
            raise

    await callback.answer()
