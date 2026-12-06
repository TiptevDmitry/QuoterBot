from aiogram.filters.callback_data import CallbackData


class QuotesPageCallbackData(CallbackData, prefix="quotes_page_callback_data"):
    page: int
    mode: str = "goto"  # "goto" | "refresh"
