from aiogram import Router, F
from aiogram.types import ChatMemberUpdated

import app.utils.membership as mb


membership_r = Router()
membership_r.chat_member.filter(F.chat.type == "supergroup")


@membership_r.chat_member()
async def on_chat_member_update(event: ChatMemberUpdated) -> None:
    target_user = event.new_chat_member.user
    if target_user.is_bot:
        return

    await mb.check_and_sync_chat_member(bot=bot, chat_id=event.chat.id, user_id=target_user.id)
