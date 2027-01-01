import secrets

import app.database.requests as rq
import app.utils.constants as consts


async def get_missing_letter(user: rq.User) -> list[str]:
    missing = set(consts.DEFAULT_AVAILABLE_LETTERS) - set(user.available_letters)
    if not missing:
        return []
    return sorted(missing)


async def calc_letter_price(missing_count: int) -> int:
    if missing_count < 0:
        return 0
    price = consts.SHOP_LETTER_BASE_PRICE + consts.SHOP_LETTER_STEP * (missing_count ** 1.6)
    return int(min(consts.SHOP_LETTER_MAX_PRICE, price))


async def buy_random_letter(user_id: int) -> consts.ExitCode:
    user = await rq.get_or_set_user(user_id)
    missing = await get_missing_letter(user)
    if not missing:
        return consts.ExitCode(
            success=False,
            code='no_missing_letters',
            reason='У вас уже есть все буквы',
        )
    price = await calc_letter_price(len(missing))
    if user.bananas < price:
        return consts.ExitCode(
            success=False,
            code='not_enough_bananas',
            reason='У вас недостаточно бананов',
        )
    symbol = missing[secrets.randbelow(len(missing))]
    user.available_letters += symbol
    user.bananas -= price
    await rq.update_user(user)
    return consts.ExitCode(
        success=True,
        code='success',
        reason=f'случайная буква куплена',
    )
