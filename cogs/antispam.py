import discord
from discord.ext import commands
from collections import defaultdict
import time

from config import SPAM_MESSAGE_LIMIT, SPAM_TIME_WINDOW, SPAM_MUTE_DURATION, LOG_CHANNEL_ID
from database import add_warning, get_warnings_count, add_log
from datetime import timedelta


class AntiSpam(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.message_tracker = defaultdict(list)

        self.warned_users = set()


    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return
        if not message.guild:
            return

        if message.author.guild_permissions.administrator:
            return

        await self.check_spam(message)
        await self.check_links(message)


    async def check_spam(self, message: discord.Message):
        user_id = message.author.id
        now = time.time()

        self.message_tracker[user_id].append(now)

        self.message_tracker[user_id] = [
            t for t in self.message_tracker[user_id]
            if now - t < SPAM_TIME_WINDOW
        ]

        count = len(self.message_tracker[user_id])

        if count >= SPAM_MESSAGE_LIMIT:
            await self.punish_spammer(message)


    async def check_links(self, message: discord.Message):
        suspicious = ["discord.gg", "http://", "https://"]
        text = message.content.lower()

        if any(link in text for link in suspicious):
            try:
                await message.delete()
            except discord.Forbidden:
                return

            warning_msg = await message.channel.send(
                f"⚠️ {message.author.mention} Links are prohibited on this server!",
            )

            await discord.utils.sleep_until(
                discord.utils.utcnow().replace(second=discord.utils.utcnow().second + 5)
            )

            try:
                await warning_msg.delete()
            except discord.NotFound:
                pass

            await add_log(
                message.guild.id, "AUTOMOD_LINK",
                self.bot.user.id, message.author.id,
                f"Blocked link: {message.content[:50]}"
            )

            await self.send_log(
                message.guild,
                message.author,
                "🔗 Blocked link",
                f"Message: {message.content[:100]}",
                discord.Color.orange()
            )

    async def punish_spammer(self, message: discord.Message):
        user = message.author
        user_id = user.id

        if user_id in self.warned_users:
            return

        self.warned_users.add(user_id)

        self.message_tracker[user_id] = []

        await add_warning(
            user_id, message.guild.id,
            self.bot.user.id,
            "Automatic warning: spam"
        )

        warn_count = await get_warnings_count(user_id, message.guild.id)

        duration = timedelta(minutes=SPAM_MUTE_DURATION)
        try:
            await user.timeout(duration, reason="Anti-spam: too many messages")
        except discord.Forbidden:
            pass

        await add_log(
            message.guild.id, f"AUTOMUTE ({SPAM_MUTE_DURATION}хв)",
            self.bot.user.id, user_id,
            "Anti-spam"
        )

        try:
            warning = await message.channel.send(
                f"🔇 {user.mention} muted for {SPAM_MUTE_DURATION} minutes for spam! "
                f"(Warning: {warn_count})"
            )
        except discord.Forbidden:
            pass

        await self.send_log(
            message.guild, user,
            "🔇 Automatic mute for spam",
            f"Messages for {SPAM_TIME_WINDOW} seconds: {SPAM_MESSAGE_LIMIT}+\n"
            f"Duration: {SPAM_MUTE_DURATION} minutes\n"
            f"Total warnings: {warn_count}",
            discord.Color.red()
        )

        await discord.utils.sleep_until(
            discord.utils.utcnow().replace(
                second=(discord.utils.utcnow().second + 60) % 60
            )
        )
        self.warned_users.discard(user_id)

    async def send_log(self, guild, user, title, description, color):
        channel = guild.get_channel(LOG_CHANNEL_ID)
        if not channel:
            return

        embed = discord.Embed(
            title=title,
            description=description,
            color=color
        )
        embed.set_author(
            name=str(user),
            icon_url=user.display_avatar.url
        )
        embed.set_footer(text=f"ID: {user.id}")

        await channel.send(embed=embed)


async def setup(bot):
    await bot.add_cog(AntiSpam(bot))