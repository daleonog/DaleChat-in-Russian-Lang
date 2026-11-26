import random

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

import database as db
import config

router = Router()


@router.message(Command("balance", "bal"))
async def cmd_balance(message: Message):
    user = await db.get_user(message.chat.id, message.from_user.id)
    balance = user["balance"] if user else 0
    await message.reply(f"💰 Баланс {message.from_user.first_name}: {balance} монет")


@router.message(Command("daily"))
async def cmd_daily(message: Message):
    can_claim, wait = await db.can_claim_daily(
        message.chat.id, message.from_user.id, config.DAILY_COOLDOWN_HOURS
    )
    if not can_claim:
        hours = int(wait.total_seconds() // 3600)
        minutes = int((wait.total_seconds() % 3600) // 60)
        await message.reply(f"⏳ Следующий бонус можно забрать через {hours}ч {minutes}мин.")
        return

    amount = random.randint(config.DAILY_MIN, config.DAILY_MAX)
    await db.set_last_daily(message.chat.id, message.from_user.id)
    new_balance = await db.change_balance(message.chat.id, message.from_user.id, amount)
    await message.reply(
        f"🎁 {message.from_user.first_name} получил ежедневный бонус: +{amount} монет!\n"
        f"Баланс: {new_balance}"
    )


@router.message(Command("casino"))
async def cmd_casino(message: Message):
    parts = message.text.split()
    if len(parts) < 2 or not parts[1].isdigit():
        await message.reply(f"Использование: /casino <ставка> (минимум {config.CASINO_MIN_BET})")
        return

    bet = int(parts[1])
    if bet < config.CASINO_MIN_BET:
        await message.reply(f"Минимальная ставка — {config.CASINO_MIN_BET} монет.")
        return

    user = await db.get_user(message.chat.id, message.from_user.id)
    balance = user["balance"] if user else 0
    if bet > balance:
        await message.reply("Недостаточно монет на балансе.")
        return

    # 45% шанс выиграть x2, иначе проигрыш ставки
    if random.random() < 0.45:
        new_balance = await db.change_balance(message.chat.id, message.from_user.id, bet)
        await message.reply(f"🎰 Победа! +{bet} монет. Баланс: {new_balance}")
    else:
        new_balance = await db.change_balance(message.chat.id, message.from_user.id, -bet)
        await message.reply(f"🎰 Не повезло... -{bet} монет. Баланс: {new_balance}")


@router.message(Command("transfer", "give"))
async def cmd_transfer(message: Message):
    if not message.reply_to_message:
        await message.reply("Ответьте этой командой на сообщение получателя: /transfer <сумма>")
        return

    parts = message.text.split()
    if len(parts) < 2 or not parts[1].isdigit():
        await message.reply("Использование: /transfer <сумма> (в ответ на сообщение получателя)")
        return

    amount = int(parts[1])
    target = message.reply_to_message.from_user

    if target.id == message.from_user.id:
        await message.reply("Нельзя перевести монеты самому себе.")
        return

    user = await db.get_user(message.chat.id, message.from_user.id)
    balance = user["balance"] if user else 0
    if amount <= 0 or amount > balance:
        await message.reply("Недостаточно монет для перевода.")
        return

    await db.get_or_create_user(message.chat.id, target.id, target.username, target.first_name)
    await db.change_balance(message.chat.id, message.from_user.id, -amount)
    new_target_balance = await db.change_balance(message.chat.id, target.id, amount)

    await message.reply(
        f"💸 {message.from_user.first_name} перевёл {amount} монет "
        f"{target.first_name} (баланс: {new_target_balance})"
    )


@router.message(Command("top", "richest"))
async def cmd_top(message: Message):
    rows = await db.top_balance(message.chat.id, limit=10)
    if not rows:
        await message.reply("Пока никто не заработал монет.")
        return

    lines = ["🏆 Топ по балансу:"]
    for i, row in enumerate(rows, start=1):
        name = row["first_name"] or row["username"] or "???"
        lines.append(f"{i}. {name} — {row['balance']} монет")

    await message.reply("\n".join(lines))
