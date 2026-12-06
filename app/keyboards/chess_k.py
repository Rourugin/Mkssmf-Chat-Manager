from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


async def get_return_game_rb(url: str, text: str = "Вернуться в текущую партию") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=text, url=url)]
        ]
    )


async def get_accept_game_kb(game_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Принять вызов (Unlimited)", callback_data=f"chess_join:{game_id}")]
        ]
    )