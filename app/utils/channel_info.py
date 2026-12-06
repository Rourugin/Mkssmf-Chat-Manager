import html
from aiogram import Bot


_chat_cache: dict[int, tuple[str, str | None]] = {}


async def get_channel_source_line(bot: Bot, channel_id: int, post_id: int | None = None) -> str:
    if channel_id not in _chat_cache:
        chat = await bot.get_chat(channel_id)
        title = chat.title or f"Канал {channel_id}"
        username = getattr(chat, "username", None)
        _chat_cache[channel_id] = (title, username)

    title, username = _chat_cache[channel_id]
    safe_title = html.escape(title)

    if username:
        url = f"https://t.me/{username}/{post_id}" if post_id else f"https://t.me/{username}"

        return f"Спижено из <a href='{url}'>{safe_title}</a>"

    return f"Спизжено из <b>{safe_title}</b> (приватный педик)"