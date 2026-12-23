from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


credit_main = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="взять кредит", callback_data="take_credit")],
    [InlineKeyboardButton(text="инфа", callback_data="credit_info")]
])

credit_pay = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="оплатить долг", callback_data="pay_full_credit")],
    [InlineKeyboardButton(text="оплатить всё, что есть", callback_data="pay_available_credit")]
])