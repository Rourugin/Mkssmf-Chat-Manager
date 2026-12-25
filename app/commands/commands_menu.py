from aiogram import Bot
from aiogram.types import BotCommand, BotCommandScopeDefault


async def set_commands(bot: Bot) -> None:
    commands = [
        BotCommand(
            command="start",
            description="запустить бота"
        ),
        BotCommand(
            command="random_post",
            description="случайный пост"
        ),
        BotCommand(
            command="casino",
            description="казино"
        ),
        BotCommand(
            command="chess",
            description="сыграть со мной на lichess"
        ),
        BotCommand(
            command="chess_cancel",
            description="отменить текущую партию"
        ),
        BotCommand(
            command="info",
            description="инфа о челике"
        ),
        BotCommand(
            command="credit",
            description="взять кредит"
        ),
        BotCommand(
            command="give",
            description="передать бананчики"
        )
    ]

    await bot.set_my_commands(commands, BotCommandScopeDefault())