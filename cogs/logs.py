import discord
from discord.ext import commands
from config import LOG_CHANNEL_ID


class Logs(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def send_log(self, guild, embed):
        channel = guild.get_channel(LOG_CHANNEL_ID)
        if channel:
            await channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        embed = discord.Embed(
            title="👋 New user",
            color=discord.Color.green()
        )
        embed.set_author(
            name=str(member),
            icon_url=member.display_avatar.url
        )
        embed.add_field(name="ID", value=member.id)
        embed.add_field(
            name="Account created",
            value=member.created_at.strftime("%d.%m.%Y")
        )
        embed.set_footer(
            text=f"Users on the server: {member.guild.member_count}"
        )

        await self.send_log(member.guild, embed)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        embed = discord.Embed(
            title="👋 User has left the server.",
            color=discord.Color.red()
        )
        embed.set_author(
            name=str(member),
            icon_url=member.display_avatar.url
        )
        embed.add_field(name="ID", value=member.id)
        embed.set_footer(
            text=f"Users on the server: {member.guild.member_count}"
        )

        await self.send_log(member.guild, embed)

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message):
        if message.author.bot:
            return
        if not message.guild:
            return

        embed = discord.Embed(
            title="🗑 Message deleted",
            color=discord.Color.red()
        )
        embed.set_author(
            name=str(message.author),
            icon_url=message.author.display_avatar.url
        )
        embed.add_field(
            name="Channel",
            value=message.channel.mention
        )
        embed.add_field(
            name="Contents",
            value=message.content[:1024] if message.content else "*(empty)*",
            inline=False
        )

        await self.send_log(message.guild, embed)

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message):
        if before.author.bot:
            return
        if not before.guild:
            return
        if before.content == after.content:
            return

        embed = discord.Embed(
            title="✏️ Message edited",
            color=discord.Color.yellow()
        )
        embed.set_author(
            name=str(before.author),
            icon_url=before.author.display_avatar.url
        )
        embed.add_field(name="Channel", value=before.channel.mention)
        embed.add_field(
            name="Before",
            value=before.content[:512] if before.content else "*(empty)*",
            inline=False
        )
        embed.add_field(
            name="After",
            value=after.content[:512] if after.content else "*(empty)*",
            inline=False
        )

        await self.send_log(before.guild, embed)


async def setup(bot):
    await bot.add_cog(Logs(bot))