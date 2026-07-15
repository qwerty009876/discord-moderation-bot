Discord Moderation Bot

A full-featured Discord moderation bot built with discord.py.
Includes slash commands, anti-spam system, automatic punishments and logging.

Features

Moderation Commands:
- /ban    — Ban a user with reason
- /unban  — Unban a user by ID
- /kick   — Kick a user from the server
- /mute   — Timeout a user for a specified duration
- /unmute — Remove timeout from a user
- /warn   — Issue a warning to a user
- /warnings — View all warnings for a user
- /clear  — Bulk delete messages (1-100)

Anti-Spam System:
- Automatically detects and mutes users who send too many messages
- Blocks and deletes suspicious links
- Auto-warns spammers and logs all actions

Automatic Punishments:
- 3 warnings → automatic mute (30 minutes)
- 5 warnings → automatic ban

Logging:
- All moderation actions are logged to a dedicated channel
- Member join/leave events
- Deleted and edited messages

Tech Stack

discord.py      — Main library for Discord API interaction
aiosqlite       — Async SQLite database for warnings and logs
python-dotenv   — Environment variable management

Project Structure

discord_bot/
│
├── .env                  # Bot token and settings (not in git)
├── .gitignore
├── requirements.txt
├── README.md
│
├── bot.py                # Entry point
├── config.py             # Configuration and constants
├── database.py           # Database functions
│
└── cogs/
    ├── moderation.py     # Ban, kick, mute, warn, clear commands
    ├── antispam.py       # Auto spam and link detection
    └── logs.py           # Member and message event logging

Getting Started

1. Clone the repository
git clone https://github.com/qwerty009876/discord-moderation-bot
cd discord-mod-bot

2. Install dependencies
pip install -r requirements.txt

3. Create .env file
DISCORD_TOKEN=your_bot_token_here
LOG_CHANNEL_ID=your_log_channel_id_here

4. Enable Intents
Go to discord.com/developers → Your App → Bot
Enable: Message Content Intent, Server Members Intent, Presence Intent

5. Invite the bot to your server
Go to OAuth2 → URL Generator
Select: bot + applications.commands + Administrator

6. Run the bot
python bot.py

Configuration

Edit config.py to customize anti-spam settings:

SPAM_MESSAGE_LIMIT = 5     # Messages before mute
SPAM_TIME_WINDOW   = 5     # Time window in seconds
SPAM_MUTE_DURATION = 10    # Mute duration in minutes

WARN_THRESHOLDS = {
    3: "mute",             # 3 warnings = mute
    5: "ban"               # 5 warnings = ban
}

Requirements

discord.py==2.3.2
aiosqlite==0.20.0
python-dotenv==1.0.0

Permissions Required

Ban Members
Kick Members
Moderate Members (for timeout/mute)
Manage Messages (for clear command)