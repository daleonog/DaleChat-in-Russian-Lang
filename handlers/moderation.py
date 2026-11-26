from datetime import datetime, timedelta

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, ChatPermissions

import database as db
import config

router = Router()


async def is_admin(message: Message) -> bool:
    member = await message.chat.get_member(message.from_user.id)
    return member.status in ("administrator", "creator")


async def get_target(message: Message):
    """Определяем, к кому применяется команда модерации (по реплаю)."""
    if message.reply_to_message:
        return message.reply_to_message.from_user
    return None


@router.message(Command("warn"))
async def cmd_warn(message: Message):
    if not await is_admin(message):
        await message.reply("Эта команда только для админов.")
        return
    target = await get_target(message)
    if not target:
        await message.reply("Ответьте этой командой на сообщение того, кого хотите предупредить.")
        return

    await db.get_or_create_user(message.chat.id, target.id, target.username, target.first_name)
    warns = await db.add_warn(message.chat.id, target.id)

    text = f"⚠️ {target.first_name} получил предупреждение ({warns}/{config.WARN_BAN_THRESHOLD})"

    if warns >= config.WARN_BAN_THRESHOLD:
        await message.chat.ban(target.id)
        await db.reset_warns(message.chat.id, target.id)
        text += f"\n🚫 Достигнут лимит варнов — {target.first_name} забанен."
    elif warns >= config.WARN_MUTE_THRESHOLD:
        until = datetime.now() + timedelta(minutes=config.WARN_MUTE_MINUTES)
        await message.chat.restrict(
            target.id,
            permissions=ChatPermissions(can_send_messages=False),
            until_date=until,
        )
        text += f"\n🔇 Замучен на {config.WARN_MUTE_MINUTES} минут."

    await message.reply(text)


@router.message(Command("unwarn"))
async def cmd_unwarn(message: Message):
    if not await is_admin(message):
        await message.reply("Эта команда только для админов.")
        return
    target = await get_target(message)
    if not target:
        await message.reply("Ответьте этой командой на сообщение нужного пользователя.")
        return
    warns = await db.remove_warn(message.chat.id, target.id)
    await message.reply(f"Снял варн у {target.first_name}. Осталось: {warns}")


@router.message(Command("warns"))
async def cmd_warns(message: Message):
    target = await get_target(message) or message.from_user
    user = await db.get_user(message.chat.id, target.id)
    warns = user["warns"] if user else 0
    await message.reply(f"У {target.first_name} варнов: {warns}/{config.WARN_BAN_THRESHOLD}")


@router.message(Command("ban"))
async def cmd_ban(message: Message):
    if not await is_admin(message):
        await message.reply("Эта команда только для админов.")
        return
    target = await get_target(message)
    if not target:
        await message.reply("Ответьте этой командой на сообщение того, кого хотите забанить.")
        return
    await message.chat.ban(target.id)
    await message.reply(f"🚫 {target.first_name} забанен.")


@router.message(Command("kick"))
async def cmd_kick(message: Message):
    if not await is_admin(message):
        await message.reply("Эта команда только для админов.")
        return
    target = await get_target(message)
    if not target:
        await message.reply("Ответьте этой командой на сообщение того, кого хотите кикнуть.")
        return
    await message.chat.ban(target.id)
    await message.chat.unban(target.id)
    await message.reply(f"👢 {target.first_name} кикнут.")


@router.message(Command("mute"))
async def cmd_mute(message: Message):
    if not await is_admin(message):
        await message.reply("Эта команда только для админов.")
        return
    target = await get_target(message)
    if not target:
        await message.reply("Ответьте этой командой на сообщение того, кого хотите замутить.")
        return

    parts = message.text.split()
    minutes = config.WARN_MUTE_MINUTES
    if len(parts) > 1:
        arg = parts[1].strip().lower()
        if arg.isdigit():
            minutes = int(arg)
        elif arg.endswith("m") and arg[:-1].isdigit():
            minutes = int(arg[:-1])
        elif arg.endswith("h") and arg[:-1].isdigit():
            minutes = int(arg[:-1]) * 60
        elif arg.endswith("d") and arg[:-1].isdigit():
            minutes = int(arg[:-1]) * 60 * 24
        else:
            await message.reply(
                "Не понял время. Используй, например: /mute 30 (минуты), /mute 2h (часы), /mute 1d (дни)"
            )
            return

    until = datetime.now() + timedelta(minutes=minutes)
    await message.chat.restrict(
        target.id,
        permissions=ChatPermissions(can_send_messages=False),
        until_date=until,
    )
    await message.reply(f"🔇 {target.first_name} замучен на {minutes} минут.")


@router.message(Command("unmute"))
async def cmd_unmute(message: Message):
    if not await is_admin(message):
        await message.reply("Эта команда только для админов.")
        return
    target = await get_target(message)
    if not target:
        await message.reply("Ответьте этой командой на сообщение того, кого хотите размутить.")
        return
    await message.chat.restrict(
        target.id,
        permissions=ChatPermissions(
            can_send_messages=True,
            can_send_media_messages=True,
            can_send_other_messages=True,
            can_add_web_page_previews=True,
        ),
    )
    await message.reply(f"🔊 {target.first_name} размучен.")
