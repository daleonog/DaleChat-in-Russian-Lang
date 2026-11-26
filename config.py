import os

# Токен бота получаем у @BotFather (команда /newbot) и вставляем сюда
# либо задаём переменной окружения BOT_TOKEN
BOT_TOKEN = os.getenv("BOT_TOKEN", "TOKEN_BOTFATHER")

DB_PATH = "bot.db"

# ---------- Модерация ----------
WARN_MUTE_THRESHOLD = 3     # после скольки варнов — мут
WARN_MUTE_MINUTES = 60      # на сколько минут мутить при превышении варнов
WARN_BAN_THRESHOLD = 5      # после скольки варнов — бан

# ---------- Антиспам (флуд-контроль) ----------
FLOOD_MESSAGES = 6          # сколько сообщений
FLOOD_SECONDS = 8           # ...за сколько секунд считается флудом
FLOOD_MUTE_MINUTES = 10     # на сколько мутить нарушителя

# ---------- Экономика ----------
DAILY_MIN = 50
DAILY_MAX = 200
DAILY_COOLDOWN_HOURS = 24
CASINO_MIN_BET = 10
