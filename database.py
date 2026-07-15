import aiosqlite

DB_PATH = "moderation.db"


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:

        # Попередження
        await db.execute("""
            CREATE TABLE IF NOT EXISTS warnings (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id    INTEGER NOT NULL,
                guild_id   INTEGER NOT NULL,
                moderator_id INTEGER NOT NULL,
                reason     TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Логи модерації
        await db.execute("""
            CREATE TABLE IF NOT EXISTS mod_logs (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id   INTEGER NOT NULL,
                action     TEXT NOT NULL,
                moderator_id INTEGER NOT NULL,
                target_id  INTEGER NOT NULL,
                reason     TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await db.commit()


# ── Попередження ──────────────────────────────────────────────────────────────

async def add_warning(user_id, guild_id, moderator_id, reason):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO warnings (user_id, guild_id, moderator_id, reason)
               VALUES (?, ?, ?, ?)""",
            (user_id, guild_id, moderator_id, reason)
        )
        await db.commit()


async def get_warnings(user_id, guild_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """SELECT * FROM warnings
               WHERE user_id=? AND guild_id=?
               ORDER BY created_at DESC""",
            (user_id, guild_id)
        )
        return await cursor.fetchall()


async def get_warnings_count(user_id, guild_id):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT COUNT(*) FROM warnings WHERE user_id=? AND guild_id=?",
            (user_id, guild_id)
        )
        return (await cursor.fetchone())[0]


async def clear_warnings(user_id, guild_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "DELETE FROM warnings WHERE user_id=? AND guild_id=?",
            (user_id, guild_id)
        )
        await db.commit()


# ── Логи ──────────────────────────────────────────────────────────────────────

async def add_log(guild_id, action, moderator_id, target_id, reason=None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO mod_logs (guild_id, action, moderator_id, target_id, reason)
               VALUES (?, ?, ?, ?, ?)""",
            (guild_id, action, moderator_id, target_id, reason)
        )
        await db.commit()