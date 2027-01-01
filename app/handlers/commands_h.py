import os
import re
import logging
import asyncio
from typing import Any
from aiogram import Router, F
from dotenv import load_dotenv
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.exceptions import TelegramBadRequest


import app.utils.lichess as lc
import app.utils.membership as mb
import app.database.requests as rq
import app.keyboards.chess_k as kb
import app.utils.channel_info as ci
import app.utils.constants as consts
import app.utils.blocked_letters as bl


commands_r = Router()
commands_r.message.filter(F.chat.type == 'supergroup')


@commands_r.message(Command(commands=['random_post']))
async def cmd_random_post(message: Message) -> Any:
    post = await rq.get_random_post()
    if post is None:
        return None

    try:
        copied = await message.bot.copy_message(
            chat_id=message.chat.id,
            from_chat_id=post.channel_id,
            message_id=post.post_id,
        )
    except TelegramBadRequest as e:
        logging.error(f"Не удалось отправить пост #{post.post_id}: {e}")
        await message.answer("Этот пост был удалён или недоступен, попробуйте ещё раз.")
        return

    try:
        source_text = await ci.get_channel_source_line(bot=message.bot, channel_id=post.channel_id, post_id=post.post_id)
        await message.bot.send_message(chat_id=message.chat.id, text=source_text, reply_to_message_id=copied.message_id, parse_mode="HTML", disable_notification=True, disable_web_page_preview=True)
    except Exception as e:
        logging.warning(f"Не удалось добавить источник для поста #{post.post_id}: {e}")


@commands_r.message(Command(commands=['chess']))
async def cmd_chess(message: Message) -> Any:
    existing_game = await rq.get_active_chess_game(message.from_user.id)
    if existing_game:
        url = existing_game.game_url
        if existing_game.white_tg_id == message.from_user.id:
            url = lc.build_color_url(url, "white")
        elif existing_game.black_tg_id == message.from_user.id:
            url = lc.build_color_url(url, "black")
        await message.reply("партию доиграй педик", reply_markup=await kb.get_return_game_kb(url))
        return
    
    game_data = await lc.create_open_game()
    if not game_data:
        await message.reply("не удалось создать партию на Lichess. можешь за щеку взять хз.")
        return
    
    game_id, game_url = game_data
    await rq.create_chess_game(game_id=game_id, chat_id=message.chat.id, creator_id=message.from_user.id, game_url=game_url)

    await message.reply("ну принимай, если не ссыкло", reply_markup=await kb.get_accept_game_kb(game_id))


@commands_r.callback_query(F.data.startswith("chess_join:"))
async def cb_chess_join(callback: CallbackQuery) -> Any:
    if not callback.from_user:
        return

    try:
        game_id = callback.data.split(":", 1)[1]
        game = await rq.get_chess_game(game_id)
        if not game or not game.is_active:
            await callback.answer("партия не активна", show_alert=True)
            return
        
        status, color, is_full = await rq.join_chess_game(game_id, callback.from_user.id)
        if status == "not_found":
            await callback.answer("партия была уничтожена", show_alert=True)
            return
        if status == "full":
            await callback.answer("оба стула заняты", show_alert=True)
            return

        fresh_game = await rq.get_chess_game(game_id)
        if not fresh_game:
            await callback.answer("партия не найдена", show_alert=True)
            return

        player_url = lc.build_color_url(fresh_game.game_url, color)
        color_ru = "белые" if color == "white" else "чёрные"
        await callback.answer(text=f"Твой цвет: {color_ru}")

        if callback.message:
            mention = f"<a href='tg://user?id={callback.from_user.id}'>{callback.from_user.first_name}</a>"
            if status == "already_in":
                text = f"{mention}, ты уже в этой партии (цвет: <b>{color_ru}</b>)."
            else:
                text = f"{mention} занял цвет: <b>{color_ru}</b>."

            await callback.message.reply(text=text, parse_mode="HTML", reply_markup=await kb.get_return_game_kb(player_url, f"Войти за {color_ru}"),)

        if is_full:
            try:
                await callback.message.edit_reply_markup(reply_markup=None)
            except TelegramBadRequest:
                pass
    except Exception as e:
        logging.error(f"Ошибка в cb_chess_join: {e}")
        try:
            await callback.answer(
                "произошла ошибка при входе в партию", show_alert=True
            )
        except TelegramBadRequest:
            pass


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


@commands_r.message(Command(commands=['info']))
async def cmd_info(message: Message) -> Any:
    if message.reply_to_message and message.reply_to_message.from_user and not message.reply_to_message.from_user.is_bot:
        target_user = message.reply_to_message.from_user
    else:
        target_user = message.from_user

    if not target_user:
        return

    user = await rq.get_or_set_user(target_user.id)
    name = target_user.first_name

    status = ""
    match user.status:
        case 0:
            status = "клоун"
        case 1:
            status = "average макс меф subscriber"
        case 2:
            status = "пешка"
        case 3:
            status = "котёнок:3"
        case 4:
            status = "председатель комиссии по чайный тарив США"
        case 5:
            status = "ОГРОМНЫЙ ЧЕЛ"
        case _:
            status = "сам макс меф"
    text = f"{name}\n\nid: {user.id}\nстатус: {status}\nреспект: {user.respect}\nбананчики: {user.bananas}"
    await message.reply(text=text)


@commands_r.message(Command(commands=['give']))
async def cmd_give(message: Message) -> Any:
    reply = message.reply_to_message
    if not reply or not reply.from_user or reply.from_user.is_bot:
        return

    if message.from_user.id == reply.from_user.id:
        await message.reply("самому себе нельзя, шиз")
        return

    parts = (message.text or "").split()
    if len(parts) < 2 or not re.fullmatch(r"-?\d+", parts[1]):
        await message.reply("бестолочь, команда вводится в формате /give [сумма в целых числах]")
        return

    giver = await rq.get_or_set_user(message.from_user.id)
    recipient = await rq.get_or_set_user(reply.from_user.id)
    amount = int(parts[1])

    if amount == 0:
        await message.reply("нах иди")
        return

    if recipient.user_id == consts.ADMIN_ID and amount < 0:
        giver.bananas = consts.clamp_int64(giver.bananas - abs(amount) * 2)
        await rq.update_user(giver)
        return

    if amount > 0:
        if giver.bananas < amount:
            await message.reply("у тя недостаточно денег, нищиёб")
            return

        fee = max(1, (amount * consts.COMMISSION_PERCENT) // 100) if amount > 1 else 0
        recieved = amount - fee

        giver.bananas = consts.clamp_int64(giver.bananas - amount)
        recipient.bananas = consts.clamp_int64(recipient.bananas + recieved)
        if fee > 0:
            await rq.get_or_change_bank(False, fee)
        
        await rq.update_user(giver)
        await rq.update_user(recipient)
        return

    min_allowed = giver.bananas  # например, -500
    if amount < min_allowed:
        await message.reply(f"ты молодец ваня, но твой минимум - {min_allowed}")
        return

    abs_amount = abs(amount)
    fee = max(1, (abs_amount * consts.COMMISSION_PERCENT) // 100) if abs_amount > 1 else 0
    total_recipient_delta = abs_amount + fee

    if recipient.bananas - total_recipient_delta <= consts.SQLITE_MIN_INT:
        await message.reply("он и так в лимит упирается, куда ешё меньше-то")
        return

    giver.bananas = consts.clamp_int64(giver.bananas + abs_amount)
    recipient.bananas = consts.clamp_int64(recipient.bananas - total_recipient_delta)
    if fee > 0:
        await rq.get_or_change_bank(False, fee)
        
    await rq.update_user(giver)
    await rq.update_user(recipient)


@commands_r.message(Command(commands=['delete']))
async def cmd_delete(message: Message) -> Any:
    if not message.from_user or message.from_user.is_bot:
        return

    if message.from_user.id != consts.ADMIN_ID:
        await message.reply("команда для админа чел")
        return
    
    reply = message.reply_to_message
    if not reply:
        return
    
    await bl.delete_message(reply)


@commands_r.message(Command(commands=['sync_members']))
async def cmd_sync_members(message: Message) -> Any:
    if not message.from_user or message.from_user.is_bot:
        return
    
    if message.from_user.id != consts.ADMIN_ID:
        await message.reply("команда для админа чел")
        return

    users = await rq.get_all_users()
    synced = 0
    for user in users:
        await mb.check_and_sync_chat_member(message.bot, message.chat.id, user.user_id)
        synced += 1
        await asyncio.sleep(0.05)

    await message.answer(f"sdkalhgal {synced}")
