from typing import Any
from aiogram.types import Message
from aiogram.exceptions import TelegramBadRequest


async def delete_message(message: Message) -> None:
    try:
        await message.delete()
    except TelegramBadRequest:
        pass
