import discord
from discord.ext import commands
import asyncio
import logging

from config import TOKEN
from database import init_db

# Налаштування логів в консоль
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class ModerationBot(commands.Bot):
    def __init__(self):
        # Інтенти — дозволи бота на отримання певних подій
        intents = discord.Intents.default()
        intents.message_content = True  # читати вміст повідомлень
        intents.members = True          # бачити учасників сервера
        intents.guilds = True           # бачити сервери

        super().__init__(
            command_prefix="!",
            intents=intents,
            help_command=None  # вимикаємо стандартну команду !help
        )

    async def setup_hook(self):
        """Викликається при запуску бота — завантажуємо cogs"""

        # Ініціалізуємо базу даних
        await init_db()
        logger.info("База даних ініціалізована")

        # Завантажуємо всі cogs
        cogs = [
            "cogs.moderation",
            "cogs.antispam",
            "cogs.logs"
        ]

        for cog in cogs:
            try:
                await self.load_extension(cog)
                logger.info(f"✅ Завантажено: {cog}")
            except Exception as e:
                logger.error(f"❌ Помилка завантаження {cog}: {e}")

        # Синхронізуємо slash команди з Discord
        await self.tree.sync()
        logger.info("Slash команди синхронізовані")

    async def on_ready(self):
        """Викликається коли бот підключився до Discord"""
        logger.info(f"Бот запущений як {self.user}")
        logger.info(f"Підключено до {len(self.guilds)} серверів")

        # Статус бота
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name=f"{len(self.guilds)} серверів | /help"
            )
        )

    async def on_guild_join(self, guild: discord.Guild):
        """Викликається коли бот доданий на новий сервер"""
        logger.info(f"Доданий на сервер: {guild.name} ({guild.id})")

        # Оновлюємо статус
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name=f"{len(self.guilds)} серверів | /help"
            )
        )

    async def on_command_error(self, ctx, error):
        """Глобальний обробник помилок"""
        if isinstance(error, commands.CommandNotFound):
            return
        logger.error(f"Помилка команди: {error}")


async def main():
    bot = ModerationBot()
    async with bot:
        await bot.start(TOKEN)


if __name__ == "__main__":
    asyncio.run(main())