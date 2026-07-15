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
        # Словник для відстеження повідомлень кожного юзера
        # {user_id: [timestamp1, timestamp2, ...]}
        self.message_tracker = defaultdict(list)

        # Юзери яких вже попереджали щоб не спамити повідомленнями
        self.warned_users = set()

    # ── Головний обробник повідомлень ─────────────────────────────────────────

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        # Ігноруємо ботів і повідомлення поза серверами
        if message.author.bot:
            return
        if not message.guild:
            return

        # Ігноруємо адмінів і модераторів
        if message.author.guild_permissions.administrator:
            return

        await self.check_spam(message)
        await self.check_links(message)

    # ── Перевірка спаму ───────────────────────────────────────────────────────

    async def check_spam(self, message: discord.Message):
        user_id = message.author.id
        now = time.time()

        # Додаємо поточний час повідомлення
        self.message_tracker[user_id].append(now)

        # Залишаємо тільки повідомлення в межах часового вікна
        self.message_tracker[user_id] = [
            t for t in self.message_tracker[user_id]
            if now - t < SPAM_TIME_WINDOW
        ]

        count = len(self.message_tracker[user_id])

        if count >= SPAM_MESSAGE_LIMIT:
            await self.punish_spammer(message)

    # ── Перевірка посилань ────────────────────────────────────────────────────

    async def check_links(self, message: discord.Message):
        suspicious = ["discord.gg", "http://", "https://"]
        text = message.content.lower()

        # Перевіряємо чи є підозрілі посилання
        if any(link in text for link in suspicious):
            try:
                await message.delete()
            except discord.Forbidden:
                return

            warning_msg = await message.channel.send(
                f"⚠️ {message.author.mention} посилання заборонені на цьому сервері!",
            )

            # Видаляємо попередження через 5 секунд
            await discord.utils.sleep_until(
                discord.utils.utcnow().replace(second=discord.utils.utcnow().second + 5)
            )

            try:
                await warning_msg.delete()
            except discord.NotFound:
                pass

            # Логуємо
            await add_log(
                message.guild.id, "AUTOMOD_LINK",
                self.bot.user.id, message.author.id,
                f"Заблоковане посилання: {message.content[:50]}"
            )

            await self.send_log(
                message.guild,
                message.author,
                "🔗 Заблоковане посилання",
                f"Повідомлення: {message.content[:100]}",
                discord.Color.orange()
            )

    # ── Покарання спамера ─────────────────────────────────────────────────────

    async def punish_spammer(self, message: discord.Message):
        user = message.author
        user_id = user.id

        # Не спамимо попередженнями якщо вже попереджали
        if user_id in self.warned_users:
            return

        self.warned_users.add(user_id)

        # Очищаємо трекер щоб не спрацьовувало знову одразу
        self.message_tracker[user_id] = []

        # Додаємо попередження в БД
        await add_warning(
            user_id, message.guild.id,
            self.bot.user.id,
            "Автоматичне попередження: спам"
        )

        warn_count = await get_warnings_count(user_id, message.guild.id)

        # Мутимо
        duration = timedelta(minutes=SPAM_MUTE_DURATION)
        try:
            await user.timeout(duration, reason="Антиспам: забагато повідомлень")
        except discord.Forbidden:
            pass

        await add_log(
            message.guild.id, f"AUTOMUTE ({SPAM_MUTE_DURATION}хв)",
            self.bot.user.id, user_id,
            "Антиспам"
        )

        # Повідомлення в канал
        try:
            warning = await message.channel.send(
                f"🔇 {user.mention} замучено на {SPAM_MUTE_DURATION} хвилин за спам! "
                f"(Попередження: {warn_count})"
            )
        except discord.Forbidden:
            pass

        await self.send_log(
            message.guild, user,
            "🔇 Автомут за спам",
            f"Повідомлень за {SPAM_TIME_WINDOW} секунд: {SPAM_MESSAGE_LIMIT}+\n"
            f"Тривалість: {SPAM_MUTE_DURATION} хвилин\n"
            f"Всього попереджень: {warn_count}",
            discord.Color.red()
        )

        # Знімаємо захист через хвилину щоб знову міг отримати попередження
        await discord.utils.sleep_until(
            discord.utils.utcnow().replace(
                second=(discord.utils.utcnow().second + 60) % 60
            )
        )
        self.warned_users.discard(user_id)

    # ── Хелпер для логів ──────────────────────────────────────────────────────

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