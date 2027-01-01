import os
from typing import Any
from aiogram import Router, F
from dotenv import load_dotenv
from aiogram.types import Message, ReactionTypeEmoji

import app.database.models as md
import app.database.requests as rq


load_dotenv()
channel_ids_str = os.getenv('CHANNEL_IDS', '')
CHANNEL_IDS = [int(x.strip()) for x in channel_ids_str.split(',') if x.strip()]
background_r = Router()
background_r.message.filter(F.chat.type == 'supergroup')


@background_r.channel_post(F.chat.id.in_(CHANNEL_IDS))
async def new_post(message: Message) -> Any:
    await rq.set_post(
        channel_id=message.chat.id,
        post_id=message.message_id,
        media_group_id=message.media_group_id
    )


@background_r.message(F.text.lower().contains("-") | F.text.lower().contains("+"))
async def respect(message: Message) -> Any:
    if not message.reply_to_message or not message.reply_to_message.from_user:
        return

    target = message.reply_to_message.from_user
    if not target or target.is_bot:
        return

    delta = message.text.count('+') - message.text.count('-')
    if delta == 0:
        return
    
    await rq.change_rep(target.id, delta)


@background_r.message(F.text.lower().contains("🤡") | F.text.lower().contains("клоун"))
async def clown(message: Message) -> Any:
    await message.react([ReactionTypeEmoji(emoji="🤡")], is_big=True)


@background_r.message(F.text.lower().contains('хонк'))
async def honk(message: Message) -> Any:
    target = message.from_user
    if not target or target.is_bot:
        return
    
    await rq.change_rep(target.id, 15)
    await message.reply("какой ты у нас послушный маленький клоунишка")


@background_r.message(F.sticker)
async def check_sticker(message: Message) -> None:
    if not message.sticker:
        return

    if message.sticker.file_unique_id == "AQADAZUAAhuIoEpy":
        await message.reply_sticker("CAACAgIAAxkBAAIkh2shnJrm_iP-YNkSmX01sd3l56RaAALdtQACwnWgSkn_blbTMY8TPQQ")


@background_r.message(F.text == '~')
async def cmd_open_mini_app(message: Message) -> None:
    await message.reply("здесь будет миниапп")
