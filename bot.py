import discord
from discord.ext import commands
import asyncio
import logging

from config import TOKEN
from database import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class ModerationBot(commands.Bot):
    def __init__(self):

        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.guilds = True

        super().__init__(
            command_prefix="!",
            intents=intents,
            help_command=None
        )

    async def setup_hook(self):

        await init_db()
        logger.info("Database has been initialized.")

        cogs = [
            "cogs.moderation",
            "cogs.antispam",
            "cogs.logs"
        ]

        for cog in cogs:
            try:
                await self.load_extension(cog)
                logger.info(f"✅ Loaded: {cog}")
            except Exception as e:
                logger.error(f"❌ Download error {cog}: {e}")

        await self.tree.sync()
        logger.info("Slash commands synchronized")

    async def on_ready(self):
        logger.info(f"The bot is launched as {self.user}")
        logger.info(f"Connected to {len(self.guilds)} servers")

        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name=f"{len(self.guilds)} servers | /help"
            )
        )

    async def on_guild_join(self, guild: discord.Guild):
        logger.info(f"Added to the server: {guild.name} ({guild.id})")

        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name=f"{len(self.guilds)} servers | /help"
            )
        )

    async def on_command_error(self, ctx, error):
        if isinstance(error, commands.CommandNotFound):
            return
        logger.error(f"Command error: {error}")


async def main():
    bot = ModerationBot()
    async with bot:
        await bot.start(TOKEN)


if __name__ == "__main__":
    asyncio.run(main())