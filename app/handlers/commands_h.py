import logging
from typing import Any
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command
from aiogram.exceptions import TelegramBadRequest


import app.database.requests as rq
import app.keyboards.chess_k as kb
import app.utils.lichess as lc


commands_r = Router()
commands_r.message.filter(F.chat.type == 'supergroup')


@commands_r.message(Command(commands=['random_post']))
async def cmd_random_post(message: Message) -> Any:
    post = await rq.get_random_post()
    if post is None:
        return None

    try:
        await message.bot.copy_message(
            chat_id=message.chat.id,
            from_chat_id=post.channel_id,
            message_id=post.post_id
        )
    except TelegramBadRequest as e:
        logging.error(f"Не удалось отправить пост #{post.post_id}: {e}")
        await message.answer("Этот пост был удалён или недоступен, попробуйте ещё раз.")


@commands_r.message(Command(commands=['chess']))
async def cmd_chess(message: Message) -> Any:
    existing_game = await rq.get_active_chess_game(message.from_user.id)
    if existing_game:
        await message.reply("партию доиграй педик", reply_markup=await kb.get_return_game_rb(existing_game.game_url))
        return
    
    game_data = await lc.create_open_game()
    if not game_data:
        await message.reply("не удалось создать партию на Lichess. можешь за щеку взять хз.")
        return
    
    game_id, game_url = game_data
    await rq.create_chess_game(game_id=game_id, chat_id=message.chat.id, creator_id=message.from_user.id, game_url=game_url)

    await message.reply("ну принимай, если не ссыкло", reply_markup=await kb.get_accept_game_kb(game_url))


@commands_r.message(Command(commands=['chess_cancel']))
async def cmd_chess_cancel(message: Message) -> Any:
    existing_game = await rq.get_active_chess_game(message.from_user.id)
    if not existing_game:
        await message.reply("у тебя нет активной партии.")
        return
    
    data = await lc.fetch_game_status(existing_game.game_id)
    await rq.finish_chess_game(existing_game.game_id)

    if data and data.get("status") not in ("created", "started"):
        text = await lc.format_game_finish_message(data, existing_game.game_url)
        await message.reply(text, parse_mode="HTML", disable_web_page_preview=True)
        return

    await message.reply("партия уничтожена.")
