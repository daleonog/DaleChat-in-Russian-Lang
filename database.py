import aiosqlite
from datetime import datetime, timedelta

from config import DB_PATH

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS users (
    chat_id INTEGER,
    user_id INTEGER,
    username TEXT,
    first_name TEXT,
    balance INTEGER DEFAULT 0,
    messages INTEGER DEFAULT 0,
    warns INTEGER DEFAULT 0,
    last_daily TEXT,
    PRIMARY KEY (chat_id, user_id)
);
"""


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(CREATE_TABLE_SQL)
        await db.commit()


async def get_or_create_user(chat_id: int, user_id: int, username: str | None, first_name: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO users (chat_id, user_id, username, first_name)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(chat_id, user_id) DO UPDATE SET
                username=excluded.username,
                first_name=excluded.first_name
            """,
            (chat_id, user_id, username, first_name),
        )
        await db.commit()


async def increment_messages(chat_id: int, user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET messages = messages + 1 WHERE chat_id=? AND user_id=?",
            (chat_id, user_id),
        )
        await db.commit()


async def get_user(chat_id: int, user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM users WHERE chat_id=? AND user_id=?", (chat_id, user_id)
        )
        return await cur.fetchone()


async def change_balance(chat_id: int, user_id: int, delta: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET balance = balance + ? WHERE chat_id=? AND user_id=?",
            (delta, chat_id, user_id),
        )
        await db.commit()
        cur = await db.execute(
            "SELECT balance FROM users WHERE chat_id=? AND user_id=?", (chat_id, user_id)
        )
        row = await cur.fetchone()
        return row[0] if row else 0


async def add_warn(chat_id: int, user_id: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET warns = warns + 1 WHERE chat_id=? AND user_id=?",
            (chat_id, user_id),
        )
        await db.commit()
        cur = await db.execute(
            "SELECT warns FROM users WHERE chat_id=? AND user_id=?", (chat_id, user_id)
        )
        row = await cur.fetchone()
        return row[0] if row else 0


async def reset_warns(chat_id: int, user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET warns = 0 WHERE chat_id=? AND user_id=?", (chat_id, user_id)
        )
        await db.commit()


async def remove_warn(chat_id: int, user_id: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET warns = MAX(warns - 1, 0) WHERE chat_id=? AND user_id=?",
            (chat_id, user_id),
        )
        await db.commit()
        cur = await db.execute(
            "SELECT warns FROM users WHERE chat_id=? AND user_id=?", (chat_id, user_id)
        )
        row = await cur.fetchone()
        return row[0] if row else 0


async def can_claim_daily(chat_id: int, user_id: int, cooldown_hours: int) -> tuple[bool, timedelta | None]:
    user = await get_user(chat_id, user_id)
    if not user or not user["last_daily"]:
        return True, None
    last = datetime.fromisoformat(user["last_daily"])
    delta = datetime.utcnow() - last
    if delta >= timedelta(hours=cooldown_hours):
        return True, None
    return False, timedelta(hours=cooldown_hours) - delta


async def set_last_daily(chat_id: int, user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET last_daily=? WHERE chat_id=? AND user_id=?",
            (datetime.utcnow().isoformat(), chat_id, user_id),
        )
        await db.commit()


async def get_user_by_username(chat_id: int, username: str):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM users WHERE chat_id=? AND LOWER(username)=LOWER(?)",
            (chat_id, username),
        )
        return await cur.fetchone()


async def top_balance(chat_id: int, limit: int = 10):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM users WHERE chat_id=? ORDER BY balance DESC LIMIT ?",
            (chat_id, limit),
        )
        return await cur.fetchall()


async def top_messages(chat_id: int, limit: int = 10):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM users WHERE chat_id=? ORDER BY messages DESC LIMIT ?",
            (chat_id, limit),
        )
        return await cur.fetchall()
