import secrets
from aiogram import BaseMiddleware
from typing import Any, Callable, Dict, Awaitable
from aiogram.types import Message, Update, ReactionTypeEmoji

import app.database.requests as rq


SQLITE_MAX_INT = 9_223_372_036_854_775_807
SQLITE_MIN_INT = -9_223_372_036_854_775_808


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
                    await event.reply_animation("CgACAgIAAxkBAAIkb2sYYBxuq6I8rU-5op1MfC6dmdu8AAJbjAACOungSm4Mgp8JsQTTPQQ")
                case 6:
                    await event.reply_animation("CgACAgIAAxkBAAIkcmsYYZ0rM8Pn2TTzQOKh7ZYh2oQYAAJdmgACj5EpSRR9-WZAdJJVPQQ")
                case 7:
                    await event.reply_animation("CgACAgIAAxkBAAIkdGsYYauESemQnK4uBNXHxt5DhUpJAAINOwACTs0oSD3pHDawjR77PQQ")
                case 8:
                    await event.reply_animation("CgACAgQAAxkBAAIkdmsYYbXRYRsGIhGFdCUIu9XKhLr1AAJFCAACMv6dUQpAIwuGw_CePQQ")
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
            if user.bananas > 1000:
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


class CreditMiddleware(BaseMiddleware):
    async def __call__(self, handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]], event: Message, data: Dict[str, Any]) -> Any:
        tg_user = event.from_user
        if not tg_user or tg_user.is_bot:
            return await handler(event, data)

        try:
            if not await rq.is_creditor(tg_user.id):
                return await handler(event, data)

            creditor = await rq.get_or_create_credit(tg_user.id)
            user = await rq.get_or_set_user(tg_user.id)
            if creditor.debt_free_term > 0:
                creditor.debt_free_term -= 1
            elif creditor.debt_free_term <= 0:
                interest = max(1, (creditor.debt * creditor.percent)//100)
                creditor.debt += interest
                payment = min(creditor.debt, 69452)
                creditor.debt -= payment
                user.bananas -= payment
                await rq.get_or_change_bank(False, payment)
                creditor.debt_free_term -= 1
            creditor.debt = max(SQLITE_MIN_INT, min(SQLITE_MAX_INT, creditor.debt))
            user.bananas = max(SQLITE_MIN_INT, min(SQLITE_MAX_INT, user.bananas))
            await rq.update_credits(creditor)
            await rq.update_user(user)
        except Exception:
            pass

        return await handler(event, data)
