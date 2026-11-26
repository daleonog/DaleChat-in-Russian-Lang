import time
from datetime import datetime, timedelta
from collections import defaultdict

from aiogram.types import Message, ChatPermissions

import config

# {(chat_id, user_id): [timestamps]}
_message_times: dict[tuple[int, int], list[float]] = defaultdict(list)


async def check_flood(message: Message) -> bool:
    """Возвращает True, если пользователя нужно замутить за флуд."""
    key = (message.chat.id, message.from_user.id)
    now = time.time()

    times = _message_times[key]
    times.append(now)
    # оставляем только сообщения из последнего окна
    cutoff = now - config.FLOOD_SECONDS
    times[:] = [t for t in times if t >= cutoff]

    if len(times) >= config.FLOOD_MESSAGES:
        times.clear()

        # не мутим админов
        member = await message.chat.get_member(message.from_user.id)
        if member.status in ("administrator", "creator"):
            return False

        until = datetime.now() + timedelta(minutes=config.FLOOD_MUTE_MINUTES)
        await message.chat.restrict(
            message.from_user.id,
            permissions=ChatPermissions(can_send_messages=False),
            until_date=until,
        )
        await message.reply(
            f"🔇 {message.from_user.first_name} словил антиспам и замучен на "
            f"{config.FLOOD_MUTE_MINUTES} минут."
        )
        return True

    return False
