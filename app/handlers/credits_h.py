import secrets
from typing import Any
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

import app.database.models as md
import app.database.requests as rq
import app.keyboards.credit_k as kb


credit_r = Router()
credit_r.message.filter(F.chat.type == "supergroup")


@credit_r.message(Command(commands=['credit']))
async def cmd_credit(message: Message) -> Any:
    if not message.from_user:
        return

    user = message.from_user
    if await rq.is_creditor(user.id):
        creditor = await rq.get_or_create_credit(user.id, 0, 0, 0)
        text = f"у тебя уже есть кредит на {creditor.debt} под {creditor.percent}%\n\nон просрочен на {(creditor.debt_free_term)*(-1)}, удачки :3"
        await message.reply(text, reply_markup=kb.credit_pay)
        return

    mention = message.from_user.mention_html(message.from_user.first_name)
    bank = await rq.get_or_change_bank(True, 0)
    text = f"ВЫГОДНЫЙ КРЕДИТ ДЛЯ {mention}!\n\nнынешний банк: {bank.debt}"
    parts = message.text.split()
    if len(parts) == 1:
        if bank.debt >= 100000:
            text += f"\n\nпредложено взять кредит на 100000 бананчиков"
        else:
            text += f"\n\nпредложено взять кредит на {bank.debt} бананчиков"
    elif len(parts) > 1:
        if not parts[1].isdigit():
            await message.reply("введи целое число, down")
            return
        if int(parts[1]) < 1:
            await message.reply("ну на какое отрицательное число ты будешь кредит брать чел...")
            return
        elif int(parts[1]) > 100000000 or int(parts[1]) > bank.debt:
            await message.reply("блять, я на рандом нули вписал, как ты их превысил? аппетиты уменьши")
            return
        text += f"\n\nпредложено взять кредит на сумму {parts[1]} бананчиков"
    await message.reply(text, reply_markup=kb.credit_main, parse_mode="HTML")


@credit_r.callback_query(F.data == 'take_credit')
async def take_credit(callback: CallbackQuery) -> Any:
    await callback.message.edit_reply_markup(reply_markup=None)
    reply = callback.message.reply_to_message
    if not reply or not reply.from_user or not callback.from_user:
        return
    if reply.from_user.id == callback.from_user.id:
        tg_user = callback.from_user

        bank = await rq.get_or_change_bank(True)
        amount = 100000 if bank.debt > 100000 else bank.debt
        if len(reply.text.split()) > 1:
            amount = int(reply.text.split()[1])
        debt_free_term = secrets.randbelow(15) + 1
        percent = secrets.randbelow(30) + 10
        user = await rq.get_or_set_user(tg_user.id)
        user.bananas += amount
        await rq.update_user(user)
        await rq.get_or_change_bank(False, (amount*(-1)))
        await rq.get_or_create_credit(tg_user.id, amount, percent, debt_free_term)
        await callback.message.edit_text("поздравляю с кредитным рабством:3")
    elif reply.from_user.id != callback.from_user.id:
        await callback.answer("сам себе кредит возьми, а не у других воруй")
    await callback.answer()


@credit_r.callback_query(F.data == 'credit_info')
async def credit_info(callback: CallbackQuery) -> Any:
    await callback.message.reply("ты можешь взять кредит, какой-то срок можешь его не платить, потом придётся выплачивать и твой долг будет увеличиваться, пока ты не выплатишь его полностью. если долг дойдёт до определённой отметки, то может произойти несчастье:3\n\nвзять кредит на какую-то сумму - /credit n, где n ∈ Z")


@credit_r.callback_query(F.data == 'pay_full_credit')
async def credit_pay_full(callback: CallbackQuery) -> Any:
    await callback.message.edit_reply_markup(reply_markup=None)
    reply = callback.message.reply_to_message
    if not reply or not reply.from_user or not callback.from_user:
        return
    if reply.from_user.id == callback.from_user.id:
        tg_user = callback.from_user
        user = await rq.get_or_set_user(tg_user.id)
        creditor = await rq.get_or_create_credit(tg_user.id)
        if user.bananas >= creditor.debt:
            user.bananas -= creditor.debt
            await rq.get_or_change_bank(False, creditor.debt)
            creditor.debt = 0
            await rq.update_user(user)
            await rq.update_credits(creditor)
        elif user.bananas < creditor.debt:
            await callback.answer("у тя денег нет, нищета")
    elif reply.from_user.id != callback.from_user.id:
        await callback.answer("сам себе кредит возьми, а не у других воруй")
    await callback.answer()


@credit_r.callback_query(F.data == 'pay_available_credit')
async def credit_pay_available(callback: CallbackQuery) -> Any:
    reply = callback.message.reply_to_message
    if not reply or not reply.from_user or not callback.from_user:
        return
    if reply.from_user.id == callback.from_user.id:
        tg_user = callback.from_user
        user = await rq.get_or_set_user(tg_user.id)
        creditor = await rq.get_or_create_credit(tg_user.id)
        if user.bananas > 0:
            paid = min(user.bananas, creditor.debt)
            user.bananas -= paid
            creditor.debt -= paid
            await rq.get_or_change_bank(False, paid)
            await rq.update_user(user)
            await rq.update_credits(creditor)
            await callback.message.edit_reply_markup(reply_markup=None)
            await callback.message.edit_text("кредит закрыт полностью!" if creditor.debt <= 0 else f"внёс {paid} бананчиков, остаток долга: {creditor.debt}")
        elif user.bananas <= 0:
            await callback.answer("у тя денег нет, нищиёб, даже 1 бананчика")
    elif reply.from_user.id != callback.from_user.id:
        await callback.answer("сам себе кредит возьми, а не у других воруй")
    await callback.answer()
