from aiogram import Bot
from aiogram.enums import ChatMemberStatus
from aiogram.exceptions import TelegramBadRequest

import app.database.requests as rq


ACTIVE_STATUS = {
    ChatMemberStatus.CREATOR,
    ChatMemberStatus.ADMINISTRATOR,
    ChatMemberStatus.MEMBER
}


def is_member_status(status: ChatMemberStatus, is_member: bool | None = None) -> bool:
    if status in ACTIVE_STATUS:
        return True
    if status == ChatMemberStatus.RESTRICTED:
        return bool(is_member)
    return False


async def check_and_sync_chat_member(bot: Bot, chat_id: int, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id, user_id)
    except TelegramBadRequest:
        return False
    

    in_chat = is_member_status(member.status, getattr(member, 'is_member', None))

    user = await rq.get_or_set_user(user_id)
    if user.chat_member != in_chat:
        user.chat_member = in_chat
        await rq.update_user(user)
    return in_chat
