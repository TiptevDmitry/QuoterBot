from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot import texts
from bot.callback_data import QuotesPageCallbackData


def quotes_list_keyboard(page: int, total_pages: int) -> InlineKeyboardMarkup:
    """Builds the inline previous / page-info / next keyboard for the quotes list"""

    builder: InlineKeyboardBuilder = InlineKeyboardBuilder()
    buttons: list[InlineKeyboardButton] = []

    if page > 1:
        buttons.append(
            InlineKeyboardButton(
                text=texts.QUOTES_LIST_BUTTON_PREV,
                callback_data=QuotesPageCallbackData(page=page - 1, mode="goto").pack(),
            )
        )

    buttons.append(
        InlineKeyboardButton(
            text=texts.quotes_list_button_info(page, total_pages),
            callback_data=QuotesPageCallbackData(page=page, mode="refresh").pack(),
        )
    )

    if page < total_pages:
        buttons.append(
            InlineKeyboardButton(
                text=texts.QUOTES_LIST_BUTTON_NEXT,
                callback_data=QuotesPageCallbackData(page=page + 1, mode="goto").pack(),
            )
        )

    builder.row(*buttons)

    return builder.as_markup()
