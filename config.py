import os
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
LOG_CHANNEL_ID = int(os.getenv("LOG_CHANNEL_ID", "0"))

# Антиспам налаштування
SPAM_MESSAGE_LIMIT = 5    # кількість повідомлень
SPAM_TIME_WINDOW = 5      # за скільки секунд
SPAM_MUTE_DURATION = 10   # мут в хвилинах

# Автоматичні покарання за кількістю попереджень
WARN_THRESHOLDS = {
    3: "mute",   # 3 попередження → мут
    5: "ban"     # 5 попереджень → бан
}