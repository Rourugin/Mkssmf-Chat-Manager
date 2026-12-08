import os
from typing import Any
from aiogram import Router, F
from dotenv import load_dotenv
from aiogram.types import Message
from aiogram.filters import CommandStart


#Создаём роутер и заставляем обрабатывать его сообщения в групповых чатах
main_r = Router()
main_r.message.filter(F.chat.type == 'supergroup')

load_dotenv()
ADMIN_ID = int(os.getenv("ADMIN_ID", ""))


@main_r.message(CommandStart())
async def cmd_start(message: Message) -> Any:
    await message.reply("Ебать ты клоун, конечно, но молодец, что воспользовался командой")


@main_r.message(F.chat.type == "private", F.from_user.id == ADMIN_ID)
async def get_file_id(message: Message) -> Any:
    if message.animation:
        await message.answer(f"Animation file_id:\n<code>{message.animation.file_id}</code>", parse_mode="HTML")
    elif message.sticker:
        await message.answer(f"Sticker file_id:\n<code>{message.sticker.file_id}</code>", parse_mode="HTML")
    else:
        await message.answerr("nah")