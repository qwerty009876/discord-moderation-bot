import os
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
LOG_CHANNEL_ID = int(os.getenv("LOG_CHANNEL_ID", "0"))

SPAM_MESSAGE_LIMIT = 5
SPAM_TIME_WINDOW = 5
SPAM_MUTE_DURATION = 10

WARN_THRESHOLDS = {
    3: "mute",
    5: "ban"
}