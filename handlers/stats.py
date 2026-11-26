from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

import database as db
import config

router = Router()


@router.message(Command("profile", "me"))
async def cmd_profile(message: Message):
    target = message.reply_to_message.from_user if message.reply_to_message else message.from_user
    user = await db.get_user(message.chat.id, target.id)

    if not user:
        await message.reply("Пользователь ещё не писал в чате после установки бота.")
        return

    text = (
        f"👤 Профиль {target.first_name}\n"
        f"💰 Баланс: {user['balance']}\n"
        f"💬 Сообщений: {user['messages']}\n"
        f"⚠️ Варнов: {user['warns']}/{config.WARN_BAN_THRESHOLD}"
    )
    await message.reply(text)


@router.message(Command("stats"))
async def cmd_stats(message: Message):
    rows = await db.top_messages(message.chat.id, limit=10)
    if not rows:
        await message.reply("Пока нет статистики по сообщениям.")
        return

    lines = ["📊 Топ по активности:"]
    for i, row in enumerate(rows, start=1):
        name = row["first_name"] or row["username"] or "???"
        lines.append(f"{i}. {name} — {row['messages']} сообщений")

    await message.reply("\n".join(lines))
