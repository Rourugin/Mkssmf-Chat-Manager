import os
import logging
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from aiogram.client.telegram import TelegramAPIServer
from aiogram.client.session.aiohttp import AiohttpSession

import app.utils.constants as consts
from app.database.models import async_main
import app.utils.middlewares as middlewares
from app.utils.lichess import watch_chess_games
from app.handlers.__init__ import setup_routers
from app.utils.sync_posts import sync_all_channels
from app.commands.commands_menu import set_commands
from app.database.requests import ensure_credit_bank



async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    os.makedirs("data", exist_ok=True)
    await async_main()
    await ensure_credit_bank(100000000)
    #Подключение бота и диспетчера по токену из .env
    load_dotenv()
    bot = Bot(token=os.getenv('TOKEN'))
    dp = Dispatcher()
    channel_ids_str = os.getenv('CHANNEL_IDS', '')
    channel_ids = [int(x.strip()) for x in channel_ids_str.split(',') if x.strip()]
    print("bot is working")

    sync_task = asyncio.create_task(sync_all_channels(bot=bot, channel_ids=channel_ids, admin_id=consts.ADMIN_ID))
    sync_task.add_done_callback(lambda t: logging.error("Ошибка в sync_task:", exc_info=t.exception()) if not t.cancelled() and t.exception() else None)
    chess_task = asyncio.create_task(watch_chess_games(bot=bot, interval=15))
    chess_task.add_done_callback(lambda t: logging.error("Ошибка в chess_task:", exc_info=t.exception()) if not t.cancelled() and t.exception() else None)
    dp.update.middleware(middlewares.UserMiddleware())
    dp.message.outer_middleware(middlewares.StatusMiddleware())
    dp.message.outer_middleware(middlewares.CommentMiddleware())
    dp.message.outer_middleware(middlewares.CreditMiddleware())

    #Подключение роутеров к диспетчеру и вывод базовых команд
    dp.include_routers(setup_routers())
    await bot.delete_webhook(drop_pending_updates=True)
    await set_commands(bot=bot)
    try:
        await dp.start_polling(bot, polling_timeout=10)
    finally:
        sync_task.cancel()
        try:
            await sync_task
        except asyncio.CancelledError:
            pass
        chess_task.cancel()
        try:
            await chess_task
        except asyncio.CancelledError:
            pass
        await bot.session.close()
        print("bot was disabled")


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass