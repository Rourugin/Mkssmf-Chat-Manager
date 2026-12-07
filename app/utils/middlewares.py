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
            rand_event = secrets.randbelow(10)
            match rand_event:
                case 0:
                    await event.react([ReactionTypeEmoji(emoji="🤡")], is_big=True)
                case 1:
                    await event.reply("🤡")
                case 2:
                    await event.reply("позорник ебучий")
                case 3:
                    await event.reply("твоё мнение не учитывается бтв")
                case 4:
                    await event.reply("ебать ты клоун кнш")
                case 5:
                    await event.reply_animation("CgACAgIAAxkBAAFY7iRrFwrsI9MvS98G_yyAo2GLoxM6XAACW4wAAjrp4ErwmfDMU3LQ3D0E")
                case 6:
                    await event.reply_animation("CgACAgQAAxkBAAFY7ixrFwuH99f7tVeeAdRNErlc8ExVbQACRQgAAjL-nVFrbAmSVLXnsj0E")
                case 7:
                    await event.reply_animation("CgACAgIAAxkBAAFY7i5rFwuRsOgEo1LYhwABIhmPs9ngKGsAAg07AAJOzShIeDRmhF3HtK49BA")
                case 8:
                    await event.reply_animation("CgACAgIAAxkBAAFY7jBrFwuTN6UkR_wvWhjgreMwJvLGqwACXZoAAo-RKUmR0Buyu5MsMj0E")
                case 9:
                    await event.reply("ну, давай, сделай *хонк-хонк*")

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
                    user.bananas += 150
                case 1:
                    user.bananas += 300
                case 2:
                    user.bananas += 600
                case 3:
                    user.bananas += 900
                case 4:
                    user.bananas += 1200
                case 5:
                    user.bananas += 1500
                case _:
                    user.bananas += 2000
            await rq.update_user(user)

        return await handler(event, data)
