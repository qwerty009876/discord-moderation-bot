import discord
from discord.ext import commands
from discord import app_commands
import asyncio
from datetime import timedelta

from database import (
    add_warning, get_warnings,
    get_warnings_count, clear_warnings, add_log
)
from config import LOG_CHANNEL_ID, WARN_THRESHOLDS


class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # ── Хелпер для відправки логів ────────────────────────────────────────────

    async def send_log(self, guild, embed):
        channel = guild.get_channel(LOG_CHANNEL_ID)
        if channel:
            await channel.send(embed=embed)

    # ── BAN ───────────────────────────────────────────────────────────────────

    @app_commands.command(name="ban", description="Забанити користувача")
    @app_commands.describe(
        member="Користувач якого банимо",
        reason="Причина бану"
    )
    @app_commands.checks.has_permissions(ban_members=True)
    async def ban(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: str = "Без причини"
    ):
        if member == interaction.user:
            await interaction.response.send_message(
                "❌ Не можна забанити самого себе!", ephemeral=True
            )
            return

        if member.top_role >= interaction.user.top_role:
            await interaction.response.send_message(
                "❌ Не можна банити користувача з вищою або рівною роллю!",
                ephemeral=True
            )
            return

        try:
            await member.send(
                f"🔨 Тебе забанено на сервері **{interaction.guild.name}**\n"
                f"Причина: {reason}"
            )
        except discord.Forbidden:
            pass  # юзер закрив ЛС

        await member.ban(reason=reason)
        await add_log(
            interaction.guild.id, "BAN",
            interaction.user.id, member.id, reason
        )

        embed = discord.Embed(
            title="🔨 Бан",
            color=discord.Color.red()
        )
        embed.add_field(name="Користувач", value=f"{member} ({member.id})")
        embed.add_field(name="Модератор", value=interaction.user.mention)
        embed.add_field(name="Причина", value=reason, inline=False)

        await interaction.response.send_message(
            f"✅ {member} забанено. Причина: {reason}"
        )
        await self.send_log(interaction.guild, embed)

    # ── UNBAN ─────────────────────────────────────────────────────────────────

    @app_commands.command(name="unban", description="Розбанити користувача")
    @app_commands.describe(user_id="ID користувача якого розбаніти")
    @app_commands.checks.has_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, user_id: str):
        # Прибираємо пробіли якщо є
        user_id = user_id.strip()

        try:
            user_id_int = int(user_id)
        except ValueError:
            await interaction.response.send_message(
                "❌ Невірний формат ID. Введи числовий ID користувача",
                ephemeral=True
            )
            return
        # Шукаємо юзера в списку банів сервера
        banned = None
        async for ban_entry in interaction.guild.bans():
            if ban_entry.user.id == user_id_int:
                banned = ban_entry
                break

        if not banned:
            await interaction.response.send_message(
                "❌ Користувач з таким ID не знайдений в списку банів",
                ephemeral=True
            )
            return

        await interaction.guild.unban(banned.user)
        await add_log(
            interaction.guild.id, "UNBAN",
            interaction.user.id, banned.user.id
        )

        embed = discord.Embed(title="✅ Розбан", color=discord.Color.green())
        embed.add_field(name="Користувач", value=f"{banned.user} ({banned.user.id})")
        embed.add_field(name="Модератор", value=interaction.user.mention)

        await interaction.response.send_message(
            f"✅ {banned.user} розбанено!"
        )
        await self.send_log(interaction.guild, embed)

    # ── KICK ──────────────────────────────────────────────────────────────────

    @app_commands.command(name="kick", description="Кікнути користувача")
    @app_commands.describe(
        member="Користувач якого кікаємо",
        reason="Причина кіку"
    )
    @app_commands.checks.has_permissions(kick_members=True)
    async def kick(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: str = "Без причини"
    ):
        if member == interaction.user:
            await interaction.response.send_message(
                "❌ Не можна кікнути самого себе!", ephemeral=True
            )
            return

        if member == interaction.guild.owner:
            await interaction.response.send_message(
                "❌ Не можна кікнути власника сервера!", ephemeral=True
            )
            return

        if interaction.user != interaction.guild.owner:
            if member.top_role >= interaction.user.top_role:
                await interaction.response.send_message(
                    "❌ Не можна кікнути користувача з вищою або рівною роллю!",
                    ephemeral=True
                )
                return

        try:
            await member.send(
                f"👢 Тебе кікнуто з сервера **{interaction.guild.name}**\n"
                f"Причина: {reason}"
            )
        except discord.Forbidden:
            pass

        await member.kick(reason=reason)
        await add_log(
            interaction.guild.id, "KICK",
            interaction.user.id, member.id, reason
        )

        embed = discord.Embed(title="👢 Кік", color=discord.Color.orange())
        embed.add_field(name="Користувач", value=f"{member} ({member.id})")
        embed.add_field(name="Модератор", value=interaction.user.mention)
        embed.add_field(name="Причина", value=reason, inline=False)

        await interaction.response.send_message(
            f"✅ {member} кікнуто. Причина: {reason}"
        )
        await self.send_log(interaction.guild, embed)

    # ── MUTE ──────────────────────────────────────────────────────────────────

    @app_commands.command(name="mute", description="Замутити користувача")
    @app_commands.describe(
        member="Користувач якого мутимо",
        minutes="На скільки хвилин",
        reason="Причина муту"
    )
    @app_commands.checks.has_permissions(moderate_members=True)
    async def mute(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        minutes: int = 10,
        reason: str = "Без причини"
    ):
        # Не можна замутити самого себе
        if member == interaction.user:
            await interaction.response.send_message(
                "❌ Не можна замутити самого себе!", ephemeral=True
            )
            return

        # Не можна замутити власника сервера
        if member == interaction.guild.owner:
            await interaction.response.send_message(
                "❌ Не можна замутити власника сервера!", ephemeral=True
            )
            return

        # Перевірка ролей тільки якщо той хто мутить не є власником
        if interaction.user != interaction.guild.owner:
            if member.top_role >= interaction.user.top_role:
                await interaction.response.send_message(
                    "❌ Не можна замутити користувача з вищою або рівною роллю!",
                    ephemeral=True
                )
                return

        duration = timedelta(minutes=minutes)
        await member.timeout(duration, reason=reason)
        await add_log(
            interaction.guild.id, f"MUTE ({minutes}хв)",
            interaction.user.id, member.id, reason
        )

        embed = discord.Embed(title="🔇 Мут", color=discord.Color.yellow())
        embed.add_field(name="Користувач", value=f"{member} ({member.id})")
        embed.add_field(name="Модератор", value=interaction.user.mention)
        embed.add_field(name="Тривалість", value=f"{minutes} хвилин")
        embed.add_field(name="Причина", value=reason, inline=False)

        await interaction.response.send_message(
            f"✅ {member} замучено на {minutes} хвилин. Причина: {reason}"
        )
        await self.send_log(interaction.guild, embed)

    # ── UNMUTE ────────────────────────────────────────────────────────────────

    @app_commands.command(name="unmute", description="Розмутити користувача")
    @app_commands.describe(member="Користувач якого розмучуємо")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def unmute(self, interaction: discord.Interaction, member: discord.Member):
        await member.timeout(None)
        await add_log(
            interaction.guild.id, "UNMUTE",
            interaction.user.id, member.id
        )

        embed = discord.Embed(title="🔊 Розмут", color=discord.Color.green())
        embed.add_field(name="Користувач", value=f"{member} ({member.id})")
        embed.add_field(name="Модератор", value=interaction.user.mention)

        await interaction.response.send_message(f"✅ {member} розмучено!")
        await self.send_log(interaction.guild, embed)

    # ── WARN ──────────────────────────────────────────────────────────────────

    @app_commands.command(name="warn", description="Видати попередження")
    @app_commands.describe(
        member="Користувач якому видаємо попередження",
        reason="Причина попередження"
    )
    @app_commands.checks.has_permissions(kick_members=True)
    async def warn(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: str
    ):
        await add_warning(
            member.id, interaction.guild.id,
            interaction.user.id, reason
        )

        count = await get_warnings_count(member.id, interaction.guild.id)

        try:
            await member.send(
                f"⚠️ Ти отримав попередження на **{interaction.guild.name}**\n"
                f"Причина: {reason}\n"
                f"Загальна кількість попереджень: {count}"
            )
        except discord.Forbidden:
            pass

        embed = discord.Embed(title="⚠️ Попередження", color=discord.Color.yellow())
        embed.add_field(name="Користувач", value=f"{member} ({member.id})")
        embed.add_field(name="Модератор", value=interaction.user.mention)
        embed.add_field(name="Причина", value=reason, inline=False)
        embed.add_field(name="Всього попереджень", value=str(count))

        await interaction.response.send_message(
            f"⚠️ {member} отримав попередження ({count}). Причина: {reason}"
        )
        await self.send_log(interaction.guild, embed)

        # Автоматичні покарання
        if count in WARN_THRESHOLDS:
            action = WARN_THRESHOLDS[count]
            if action == "mute":
                duration = timedelta(minutes=30)
                await member.timeout(duration, reason=f"Автомут: {count} попереджень")
                await interaction.followup.send(
                    f"🔇 {member} автоматично замучено на 30 хвилин ({count} попереджень)"
                )
            elif action == "ban":
                await member.ban(reason=f"Автобан: {count} попереджень")
                await interaction.followup.send(
                    f"🔨 {member} автоматично забанено ({count} попереджень)"
                )

    # ── WARNINGS ──────────────────────────────────────────────────────────────

    @app_commands.command(name="warnings", description="Переглянути попередження")
    @app_commands.describe(member="Користувач чиї попередження переглядаємо")
    @app_commands.checks.has_permissions(kick_members=True)
    async def warnings(
        self,
        interaction: discord.Interaction,
        member: discord.Member
    ):
        warns = await get_warnings(member.id, interaction.guild.id)

        if not warns:
            await interaction.response.send_message(
                f"✅ {member} не має попереджень", ephemeral=True
            )
            return

        embed = discord.Embed(
            title=f"⚠️ Попередження {member}",
            color=discord.Color.yellow()
        )

        for i, warn in enumerate(warns, 1):
            embed.add_field(
                name=f"#{i} — {warn['created_at'][:10]}",
                value=f"Причина: {warn['reason']}",
                inline=False
            )

        embed.set_footer(text=f"Всього: {len(warns)} попереджень")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # ── CLEAR ─────────────────────────────────────────────────────────────────

    @app_commands.command(name="clear", description="Видалити повідомлення")
    @app_commands.describe(amount="Кількість повідомлень для видалення (1-100)")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def clear(self, interaction: discord.Interaction, amount: int):
        if amount < 1 or amount > 100:
            await interaction.response.send_message(
                "❌ Вкажи число від 1 до 100", ephemeral=True
            )
            return

        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=amount)

        embed = discord.Embed(title="🗑 Очистка чату", color=discord.Color.blue())
        embed.add_field(name="Модератор", value=interaction.user.mention)
        embed.add_field(name="Видалено", value=f"{len(deleted)} повідомлень")
        embed.add_field(name="Канал", value=interaction.channel.mention)

        await interaction.followup.send(
            f"✅ Видалено {len(deleted)} повідомлень", ephemeral=True
        )
        await self.send_log(interaction.guild, embed)

    # ── Обробка помилок ───────────────────────────────────────────────────────

    @ban.error
    @kick.error
    @mute.error
    @warn.error
    @clear.error
    async def permission_error(
        self,
        interaction: discord.Interaction,
        error: app_commands.AppCommandError
    ):
        if isinstance(error, app_commands.MissingPermissions):
            await interaction.response.send_message(
                "❌ У тебе немає прав для цієї команди!", ephemeral=True
            )


async def setup(bot):
    await bot.add_cog(Moderation(bot))