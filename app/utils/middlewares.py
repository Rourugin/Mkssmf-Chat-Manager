import secrets
from aiogram import BaseMiddleware
from typing import Any, Callable, Dict, Awaitable
from aiogram.types import Message, Update, ReactionTypeEmoji

import app.database.requests as rq


class UserMiddleware(BaseMiddleware):
    async def __call__(self, handler: Callable[[Update, Dict[str, Any]], Awaitable[Any]], event: Update, data: Dict[str, Any]) -> Any:

        tg_user = None
        if event.callback_query:
            tg_user = event.callback_query.from_user
        elif event.message:
            tg_user = event.message.from_user

        if not tg_user or tg_user.is_bot:
            return await handler(event, data)

        data["user"] = await rq.get_or_set_user(tg_user.id)

        return await handler(event, data)


class StatusMiddleware(BaseMiddleware):
    async def __call__(self, handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]], event: Message, data: Dict[str, Any]) ->  Any:
        user = data.get("user")
        if not user:
            return await handler(event, data)

        if user.status == 0:
            rand_event = secrets.randbelow(4)
            match rand_event:
                case 0:
                    await event.react([ReactionTypeEmoji(emoji="🤡")], is_big=True)
                case 1:
                    await event.reply("🤡")
                case 2:
                    await event.reply("позорник ебучий")
                case 3:
                    await event.reply("твоё мнение не учитывается бтв")

        return await handler(event, data)


class CommentMiddleware(BaseMiddleware):
    async def __call__(self, handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]], event: Message, data: Dict[str, Any]) -> Any:
        if not event.reply_to_message:
            return await handler(event, data)
        
        replied_id = event.reply_to_message.forward_from_message_id or event.reply_to_message.message_id

        if await rq.is_post_exist(replied_id):
            user = data.get("user")
            if not user:
                return await handler(event, data)
            match user.status:
                case 0:
                    user.bananas += 15
                case 1:
                    user.bananas += 30
                case 2:
                    user.bananas += 60
                case 3:
                    user.bananas += 90
                case 4:
                    user.bananas += 120
                case 5:
                    user.bananas += 150
                case _:
                    user.bananas += 200
            await rq.update_user(user)

        return await handler(event, data)
