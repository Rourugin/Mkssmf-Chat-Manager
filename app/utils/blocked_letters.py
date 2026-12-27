import html
import secrets
from typing import Any
from aiogram.types import Message
from aiogram.exceptions import TelegramBadRequest

import app.database.requests as rq


async def delete_message(message: Message) -> None:
    try:
        await message.delete()
    except TelegramBadRequest:
        pass


async def filter_text(message: Message) -> str | None:
    if not message.text or not message.from_user:
        return None

    db_user = await rq.get_or_set_user(message.from_user.id)
    allowed = set(db_user.available_letters)
    filtered = "".join(c for c in message.text if c in allowed)

    mention = message.from_user.mention_html(message.from_user.first_name)
    safe_text = html.escape(filtered)
    return f"{mention} хотел сказать: {safe_text}"


def calc_saction_letters_count(debt: int, bananas: int) -> int:
    effective_debt = max(0, debt) + max(0, -bananas)
    if effective_debt >= 10000000:
        return 50
    elif effective_debt >= 1000000:
        return 25
    elif effective_debt >= 100000:
        return 10
    elif effective_debt > 0:
        return 5
    return 0


async def revoked_letters_for_debt(user: rq.User, debt: int = 0, count: int | None = None) -> list[str]:
    target_count = (calc_saction_letters_count(debt, user.bananas) if count is None else max(0, count))
    if target_count == 0 or not user.available_letters:
        return []

    pool = list(user.available_letters)
    removed: list[str] = []
    for _ in range(min(target_count, len(pool))):
        idx = secrets.randbelow(len(pool))
        removed.append(pool.pop(idx))

    removed_set = set(removed)
    user.available_letters = "".join(ch for ch in user.available_letters if ch not in removed_set)
    await rq.update_user(user)
    return removed
