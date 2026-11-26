import asyncio
import logging

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command
from aiogram.types import Message

import config
import database as db
from handlers import moderation, economy, games, stats
from handlers.antispam import check_flood

logging.basicConfig(level=logging.INFO)

core_router = Router()


@core_router.message(Command("start", "help"))
async def cmd_start(message: Message):
    await message.answer(
        "👋 Привет! Я бот для чата.\n\n"
        "📊 Статистика: /profile, /stats\n"
        "💰 Экономика: /balance, /daily, /casino <ставка>, /transfer <сумма> (в ответ), /top\n"
        "🎮 Игры: /dice, /rps (в ответ), /quiz\n"
        "🛡 Модерация (для админов): /warn, /unwarn, /warns, /mute, /unmute, /ban, /kick\n"
    )


# Этот хендлер должен идти ПОСЛЕДНИМ — считает сообщения и проверяет флуд,
# но не должен мешать обработке команд выше (aiogram сам не пойдёт сюда,
# если сообщение обработано более ранним хендлером с Command-фильтром,
# т.к. они зарегистрированы в отдельных Router и добавлены раньше).
@core_router.message()
async def track_activity(message: Message):
    if not message.from_user or message.from_user.is_bot:
        return

    await db.get_or_create_user(
        message.chat.id, message.from_user.id, message.from_user.username, message.from_user.first_name
    )
    await db.increment_messages(message.chat.id, message.from_user.id)

    # антиспам только в группах
    if message.chat.type in ("group", "supergroup"):
        await check_flood(message)


async def main():
    await db.init_db()

    bot = Bot(token=config.BOT_TOKEN)
    dp = Dispatcher()

    # Порядок важен: сначала команды модерации/экономики/игр/статистики,
    # потом общий трекер сообщений (core_router) — иначе он "съест" все апдейты первым.
    dp.include_router(moderation.router)
    dp.include_router(economy.router)
    dp.include_router(games.router)
    dp.include_router(stats.router)
    dp.include_router(core_router)

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
