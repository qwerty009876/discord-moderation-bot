import discord
from discord.ext import commands
from discord import app_commands
from datetime import timedelta

from database import (
    add_warning, get_warnings,
    get_warnings_count, add_log
)
from config import LOG_CHANNEL_ID, WARN_THRESHOLDS


class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def send_log(self, guild, embed):
        channel = guild.get_channel(LOG_CHANNEL_ID)
        if channel:
            await channel.send(embed=embed)

    @app_commands.command(name="ban", description="Ban a user")
    @app_commands.describe(
        member="User to ban",
        reason="Reason for the ban"
    )
    @app_commands.checks.has_permissions(ban_members=True)
    async def ban(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: str = "No reason"
    ):
        if member == interaction.user:
            await interaction.response.send_message(
                "❌ You cannot ban yourself!", ephemeral=True
            )
            return

        if member == interaction.guild.owner:
            await interaction.response.send_message(
                "❌ You cannot ban the server owner!", ephemeral=True
            )
            return

        if interaction.user != interaction.guild.owner:
            if member.top_role >= interaction.user.top_role:
                await interaction.response.send_message(
                    "❌ You cannot ban a user with a higher or equal role!",
                    ephemeral=True
                )
                return

        try:
            await member.send(
                f"🔨 You have been banned from **{interaction.guild.name}**\n"
                f"Reason: {reason}"
            )
        except discord.Forbidden:
            pass

        await member.ban(reason=reason)
        await add_log(
            interaction.guild.id, "BAN",
            interaction.user.id, member.id, reason
        )

        embed = discord.Embed(
            title="🔨 Ban",
            color=discord.Color.red()
        )
        embed.add_field(name="User", value=f"{member} ({member.id})")
        embed.add_field(name="Moderator", value=interaction.user.mention)
        embed.add_field(name="Reason", value=reason, inline=False)

        await interaction.response.send_message(
            f"✅ {member} has been banned. Reason: {reason}"
        )
        await self.send_log(interaction.guild, embed)

    @app_commands.command(name="unban", description="Unban a user")
    @app_commands.describe(user_id="ID of the user to unban")
    @app_commands.checks.has_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, user_id: str):
        user_id = user_id.strip()

        try:
            user_id_int = int(user_id)
        except ValueError:
            await interaction.response.send_message(
                "❌ Invalid ID format. Please enter a numeric user ID",
                ephemeral=True
            )
            return

        banned = None
        async for ban_entry in interaction.guild.bans():
            if ban_entry.user.id == user_id_int:
                banned = ban_entry
                break

        if not banned:
            await interaction.response.send_message(
                "❌ User with this ID was not found in the ban list",
                ephemeral=True
            )
            return

        await interaction.guild.unban(banned.user)
        await add_log(
            interaction.guild.id, "UNBAN",
            interaction.user.id, banned.user.id
        )

        embed = discord.Embed(title="✅ Unban", color=discord.Color.green())
        embed.add_field(name="User", value=f"{banned.user} ({banned.user.id})")
        embed.add_field(name="Moderator", value=interaction.user.mention)

        await interaction.response.send_message(
            f"✅ {banned.user} has been unbanned!"
        )
        await self.send_log(interaction.guild, embed)

    @app_commands.command(name="kick", description="Kick a user")
    @app_commands.describe(
        member="User to kick",
        reason="Reason for the kick"
    )
    @app_commands.checks.has_permissions(kick_members=True)
    async def kick(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: str = "No reason"
    ):
        if member == interaction.user:
            await interaction.response.send_message(
                "❌ You cannot kick yourself!", ephemeral=True
            )
            return

        if member == interaction.guild.owner:
            await interaction.response.send_message(
                "❌ You cannot kick the server owner!", ephemeral=True
            )
            return

        if interaction.user != interaction.guild.owner:
            if member.top_role >= interaction.user.top_role:
                await interaction.response.send_message(
                    "❌ You cannot kick a user with a higher or equal role!",
                    ephemeral=True
                )
                return

        try:
            await member.send(
                f"👢 You have been kicked from **{interaction.guild.name}**\n"
                f"Reason: {reason}"
            )
        except discord.Forbidden:
            pass

        await member.kick(reason=reason)
        await add_log(
            interaction.guild.id, "KICK",
            interaction.user.id, member.id, reason
        )

        embed = discord.Embed(title="👢 Kick", color=discord.Color.orange())
        embed.add_field(name="User", value=f"{member} ({member.id})")
        embed.add_field(name="Moderator", value=interaction.user.mention)
        embed.add_field(name="Reason", value=reason, inline=False)

        await interaction.response.send_message(
            f"✅ {member} has been kicked. Reason: {reason}"
        )
        await self.send_log(interaction.guild, embed)

    @app_commands.command(name="mute", description="Timeout a user")
    @app_commands.describe(
        member="User to mute",
        minutes="Duration in minutes",
        reason="Reason for the mute"
    )
    @app_commands.checks.has_permissions(moderate_members=True)
    async def mute(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        minutes: int = 10,
        reason: str = "No reason"
    ):
        if member == interaction.user:
            await interaction.response.send_message(
                "❌ You cannot mute yourself!", ephemeral=True
            )
            return

        if member == interaction.guild.owner:
            await interaction.response.send_message(
                "❌ You cannot mute the server owner!", ephemeral=True
            )
            return

        if interaction.user != interaction.guild.owner:
            if member.top_role >= interaction.user.top_role:
                await interaction.response.send_message(
                    "❌ You cannot mute a user with a higher or equal role!",
                    ephemeral=True
                )
                return

        duration = timedelta(minutes=minutes)
        await member.timeout(duration, reason=reason)
        await add_log(
            interaction.guild.id, f"MUTE ({minutes}min)",
            interaction.user.id, member.id, reason
        )

        embed = discord.Embed(title="🔇 Mute", color=discord.Color.yellow())
        embed.add_field(name="User", value=f"{member} ({member.id})")
        embed.add_field(name="Moderator", value=interaction.user.mention)
        embed.add_field(name="Duration", value=f"{minutes} minutes")
        embed.add_field(name="Reason", value=reason, inline=False)

        await interaction.response.send_message(
            f"✅ {member} has been muted for {minutes} minutes. Reason: {reason}"
        )
        await self.send_log(interaction.guild, embed)

    @app_commands.command(name="unmute", description="Remove timeout from a user")
    @app_commands.describe(member="User to unmute")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def unmute(self, interaction: discord.Interaction, member: discord.Member):
        await member.timeout(None)
        await add_log(
            interaction.guild.id, "UNMUTE",
            interaction.user.id, member.id
        )

        embed = discord.Embed(title="🔊 Unmute", color=discord.Color.green())
        embed.add_field(name="User", value=f"{member} ({member.id})")
        embed.add_field(name="Moderator", value=interaction.user.mention)

        await interaction.response.send_message(f"✅ {member} has been unmuted!")
        await self.send_log(interaction.guild, embed)

    @app_commands.command(name="warn", description="Issue a warning to a user")
    @app_commands.describe(
        member="User to warn",
        reason="Reason for the warning"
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
                f"⚠️ You have received a warning on **{interaction.guild.name}**\n"
                f"Reason: {reason}\n"
                f"Total warnings: {count}"
            )
        except discord.Forbidden:
            pass

        embed = discord.Embed(title="⚠️ Warning", color=discord.Color.yellow())
        embed.add_field(name="User", value=f"{member} ({member.id})")
        embed.add_field(name="Moderator", value=interaction.user.mention)
        embed.add_field(name="Reason", value=reason, inline=False)
        embed.add_field(name="Total warnings", value=str(count))

        await interaction.response.send_message(
            f"⚠️ {member} has received a warning ({count}). Reason: {reason}"
        )
        await self.send_log(interaction.guild, embed)

        if count in WARN_THRESHOLDS:
            action = WARN_THRESHOLDS[count]
            if action == "mute":
                duration = timedelta(minutes=30)
                await member.timeout(duration, reason=f"Auto-mute: {count} warnings")
                await interaction.followup.send(
                    f"🔇 {member} has been automatically muted for 30 minutes ({count} warnings)"
                )
            elif action == "ban":
                await member.ban(reason=f"Auto-ban: {count} warnings")
                await interaction.followup.send(
                    f"🔨 {member} has been automatically banned ({count} warnings)"
                )

    @app_commands.command(name="warnings", description="View warnings for a user")
    @app_commands.describe(member="User whose warnings to view")
    @app_commands.checks.has_permissions(kick_members=True)
    async def warnings(
        self,
        interaction: discord.Interaction,
        member: discord.Member
    ):
        warns = await get_warnings(member.id, interaction.guild.id)

        if not warns:
            await interaction.response.send_message(
                f"✅ {member} has no warnings", ephemeral=True
            )
            return

        embed = discord.Embed(
            title=f"⚠️ Warnings for {member}",
            color=discord.Color.yellow()
        )

        for i, warn in enumerate(warns, 1):
            embed.add_field(
                name=f"#{i} — {warn['created_at'][:10]}",
                value=f"Reason: {warn['reason']}",
                inline=False
            )

        embed.set_footer(text=f"Total: {len(warns)} warnings")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="clear", description="Delete messages")
    @app_commands.describe(amount="Number of messages to delete (1-100)")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def clear(self, interaction: discord.Interaction, amount: int):
        if amount < 1 or amount > 100:
            await interaction.response.send_message(
                "❌ Please enter a number between 1 and 100", ephemeral=True
            )
            return

        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=amount)

        embed = discord.Embed(title="🗑 Chat Cleared", color=discord.Color.blue())
        embed.add_field(name="Moderator", value=interaction.user.mention)
        embed.add_field(name="Deleted", value=f"{len(deleted)} messages")
        embed.add_field(name="Channel", value=interaction.channel.mention)

        await interaction.followup.send(
            f"✅ Deleted {len(deleted)} messages", ephemeral=True
        )
        await self.send_log(interaction.guild, embed)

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
                "❌ You don't have permission to use this command!", ephemeral=True
            )


async def setup(bot):
    await bot.add_cog(Moderation(bot))