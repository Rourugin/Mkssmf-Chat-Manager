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


def _tier_count(value: int, thresholds:tuple[tuple[int, int], ...]) -> int:
    for limit, count in thresholds:
        if value >= limit:
            return count

    return 0


def calc_debt_letters_count(debt: int) -> int:
    return _tier_count(
        max(0, debt),
        ((10000000, 20), (1000000, 10), (100000, 5), (1, 2)),
    )


def calc_bananas_penalty_count(bananas: int) -> int:
    deficit = max(0, -bananas)
    return _tier_count(
        deficit,
        ((1000000, 8), (50000, 4), (1000, 2), (1, 1)),
    )


def calc_respect_penalty_count(respect: int) -> int:
    deficit = max(0, -respect)
    return _tier_count(
        deficit,
        ((500, 10), (100, 5), (20, 3), (1, 1)),
    )


async def revoked_letters_for_debt(user: rq.User, count: int) -> list[str]:
    if count <= 0 or not user.available_letters:
        return []

    pool = [ch for ch in user.available_letters if ch not in consts.PROTECTED_CHARS]
    if not pool:
        return []
    removed: list[str] = []
    for _ in range(min(count, len(pool))):
        idx = secrets.randbelow(len(pool))
        removed.append(pool.pop(idx))

    removed_set = set(removed)
    user.available_letters = "".join(
        ch for ch in user.available_letters if ch not in removed_set
    )
    return removed
