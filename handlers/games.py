import random

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery

import database as db

router = Router()

# ---------- Кубик ----------

@router.message(Command("dice"))
async def cmd_dice(message: Message):
    await message.answer_dice(emoji="🎲")


# ---------- Камень-ножницы-бумага ----------

RPS_CHOICES = {"rock": "🪨 Камень", "scissors": "✂️ Ножницы", "paper": "📄 Бумага"}
RPS_BEATS = {"rock": "scissors", "scissors": "paper", "paper": "rock"}

# challenge_id -> {"chat_id", "p1_id", "p2_id", "p1_name", "p2_name", "choices": {}}
_rps_games: dict[str, dict] = {}


def _rps_keyboard(challenge_id: str) -> InlineKeyboardMarkup:
    buttons = [
        InlineKeyboardButton(text=label, callback_data=f"rps:{challenge_id}:{key}")
        for key, label in RPS_CHOICES.items()
    ]
    return InlineKeyboardMarkup(inline_keyboard=[buttons])


@router.message(Command("rps"))
async def cmd_rps(message: Message):
    p1 = message.from_user
    p2_id = None
    p2_name = None

    if message.reply_to_message:
        p2 = message.reply_to_message.from_user
        p2_id, p2_name = p2.id, p2.first_name
    else:
        parts = message.text.split()
        username = next((p[1:] for p in parts[1:] if p.startswith("@")), None)
        if not username:
            await message.reply(
                "Ответь этой командой на сообщение соперника, либо напиши /rps @username"
            )
            return
        row = await db.get_user_by_username(message.chat.id, username)
        if not row:
            await message.reply(
                f"Не нашёл @{username} в этом чате — он(а) должен(на) хотя бы раз написать "
                f"сообщение после того, как бот добавлен в чат."
            )
            return
        p2_id, p2_name = row["user_id"], row["first_name"] or row["username"]

    if p2_id == p1.id:
        await message.reply("Нельзя вызвать самого себя.")
        return

    challenge_id = f"{message.chat.id}_{message.message_id}"
    _rps_games[challenge_id] = {
        "chat_id": message.chat.id,
        "p1_id": p1.id,
        "p2_id": p2_id,
        "p1_name": p1.first_name,
        "p2_name": p2_name,
        "choices": {},
    }

    await message.reply(
        f"⚔️ {p1.first_name} вызывает {p2_name} на камень-ножницы-бумага!\n"
        f"Оба игрока — жмите кнопку ниже (в свои личные подсказки, выбор скрыт).",
        reply_markup=_rps_keyboard(challenge_id),
    )


@router.callback_query(lambda c: c.data and c.data.startswith("rps:"))
async def rps_callback(callback: CallbackQuery):
    _, challenge_id, choice = callback.data.split(":")
    game = _rps_games.get(challenge_id)

    if not game:
        await callback.answer("Игра уже завершена.", show_alert=True)
        return

    user_id = callback.from_user.id
    if user_id not in (game["p1_id"], game["p2_id"]):
        await callback.answer("Это не ваша игра!", show_alert=True)
        return

    if user_id in game["choices"]:
        await callback.answer("Вы уже сделали выбор.", show_alert=True)
        return

    game["choices"][user_id] = choice
    await callback.answer(f"Вы выбрали: {RPS_CHOICES[choice]}")

    if len(game["choices"]) < 2:
        return

    p1_choice = game["choices"][game["p1_id"]]
    p2_choice = game["choices"][game["p2_id"]]

    if p1_choice == p2_choice:
        result = "🤝 Ничья!"
    elif RPS_BEATS[p1_choice] == p2_choice:
        result = f"🏆 Победил {game['p1_name']}!"
    else:
        result = f"🏆 Победил {game['p2_name']}!"

    text = (
        f"{game['p1_name']}: {RPS_CHOICES[p1_choice]}\n"
        f"{game['p2_name']}: {RPS_CHOICES[p2_choice]}\n\n"
        f"{result}"
    )
    await callback.message.edit_text(text)
    del _rps_games[challenge_id]


# ---------- Викторина ----------

QUESTIONS = [
    {
        "question": "Столица Франции?",
        "options": ["Берлин", "Париж", "Мадрид", "Рим"],
        "correct": 1,
    },
    {
        "question": "Сколько будет 7 * 8?",
        "options": ["54", "56", "58", "64"],
        "correct": 1,
    },
    {
        "question": "Самая большая планета Солнечной системы?",
        "options": ["Земля", "Сатурн", "Юпитер", "Марс"],
        "correct": 2,
    },
    {
        "question": "Год основания Telegram?",
        "options": ["2011", "2013", "2015", "2017"],
        "correct": 1,
    },
]

_quiz_active: dict[int, dict] = {}  # chat_id -> {"correct": int, "answered": bool}
QUIZ_REWARD = 30


def _quiz_keyboard(chat_id: int, options: list[str]) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=opt, callback_data=f"quiz:{chat_id}:{i}")]
        for i, opt in enumerate(options)
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(Command("quiz"))
async def cmd_quiz(message: Message):
    if message.chat.id in _quiz_active:
        await message.reply("В этом чате уже идёт викторина, дождитесь ответа.")
        return

    q = random.choice(QUESTIONS)
    _quiz_active[message.chat.id] = {"correct": q["correct"], "answered": False}

    await message.answer(
        f"❓ {q['question']}\n(награда за правильный ответ: {QUIZ_REWARD} монет)",
        reply_markup=_quiz_keyboard(message.chat.id, q["options"]),
    )


@router.callback_query(lambda c: c.data and c.data.startswith("quiz:"))
async def quiz_callback(callback: CallbackQuery):
    _, chat_id_str, idx_str = callback.data.split(":")
    chat_id = int(chat_id_str)
    idx = int(idx_str)

    game = _quiz_active.get(chat_id)
    if not game or game["answered"]:
        await callback.answer("Викторина уже завершена.", show_alert=True)
        return

    if idx == game["correct"]:
        game["answered"] = True
        await db.get_or_create_user(
            chat_id, callback.from_user.id, callback.from_user.username, callback.from_user.first_name
        )
        new_balance = await db.change_balance(chat_id, callback.from_user.id, QUIZ_REWARD)
        await callback.message.edit_text(
            f"✅ {callback.from_user.first_name} ответил(а) правильно первым!\n"
            f"+{QUIZ_REWARD} монет (баланс: {new_balance})"
        )
        del _quiz_active[chat_id]
    else:
        await callback.answer("Неверно, попробуйте ещё раз!", show_alert=True)
