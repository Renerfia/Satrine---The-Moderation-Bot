import discord
from discord.ext import commands
from database.db import add_warning, get_warnings, set_log_channel, get_log_channel
import datetime

def parse_duration(duration:str) -> int:
    """Parse a duration string and return the duration in seconds.
    supported formats: 1h, 30m, 15s, etc.
    """

    if duration.endswith("h"):
        return int(duration[:-1]) * 3600
    elif duration.endswith("m"):
        return int(duration[:-1]) * 60
    elif duration.endswith("s"):
        return int(duration[:-1])
    else:
        raise ValueError("Invalid duration format. Use 'h' for hours, 'm' for minutes, or 's' for seconds.")

class Moderation(commands.Cog):
    def __init__(self,bot):
        self.bot = bot

   

    @discord.slash_command(name="warn", description="Warn a user")
    @commands.has_permissions(kick_members=True)
    async def warn(self, ctx, user: discord.Member, reason:str = "No reason provided"):
        """Warn a user with an optional reason.
        Parameters:
        - user: The user to warn.
        - ctx: The context of the command.it knows the user who sent the command and the channel it was sent in.
        - reason: The reason for the warning (default: "No reason provided").
        """
        add_warning(ctx.guild.id, ctx.author.id, user.id, reason)
        await ctx.respond(f"{user.mention} has been warned for: {reason}")
        await self.send_log(ctx, action="Warn", user=user, reason=reason)

    @discord.slash_command(name="warnings",description="Check warnings for a user")
    async def get_user_warnings(self, ctx, user: discord.Member):
        """Check the warnings for a specific user."""
        warnings = get_warnings(ctx.guild.id, user.id)

        if warnings:
            embed = discord.Embed(title=f"Warnings for {user}", color=discord.Color.orange())
            for warning in warnings:
                _,guild_id, moderator_id, user_id, reason, timestamp = warning
                moderator = ctx.guild.get_member(moderator_id)
                moderator_name = moderator.display_name if moderator else "Unknown"
                embed.add_field(name=f"Warning ID: {warning[0]}", value=f"Moderator: {moderator_name}\nReason: {reason}\nTimestamp: {timestamp}", inline=False)
            await ctx.respond(embed=embed)
        else:
            await ctx.respond(f"{user.mention} has no warnings.")

    @discord.slash_command(name="mute", description="Mute a user for a specified duration")
    @commands.has_permissions(moderate_members=True)
    async def mute(self, ctx, user: discord.Member, duration: str, reason: str = "No reason provided"):
        """Mute a user for a specified duration with an optional reason."""
        try:
            seconds = parse_duration(duration)
        except ValueError as e:
            await ctx.respond(str(e))
            return

        until = discord.utils.utcnow() + datetime.timedelta(seconds=seconds)
        await user.timeout(until=until, reason=reason)
        await ctx.respond(f"{user.mention} has been muted for {duration} for: {reason}")
        await self.send_log(ctx, action="Mute", user=user, reason=f"{reason} (Duration: {duration})")

    @discord.slash_command(name="unmute", description="Unmute a user")
    @commands.has_permissions(moderate_members=True)
    async def unmute(self, ctx, user: discord.Member):
        """Unmute a user."""
        await user.timeout(until=None, reason="Unmuted by command")
        await ctx.respond(f"{user.mention} has been unmuted.")
        await self.send_log(ctx, action="Unmute", user=user, reason="Unmuted by command")

    @discord.slash_command(name="kick", description="Kick a user from the server")
    @commands.has_permissions(kick_members=True)
    async def kick(self, ctx, user: discord.Member, reason:str = "No reason provided"):
        """Kick a user from the server with an optional reason."""
        await user.kick(reason=reason)
        await ctx.respond(f"{user.mention} has been kicked for: {reason}")
        await self.send_log(ctx, action="Kick", user=user, reason=reason)

    @discord.slash_command(name="ban", description="Ban a user from the server")
    @commands.has_permissions(ban_members=True)
    async def ban(self, ctx, user: discord.Member, reason:str = "No reason provided"):
        """Ban a user from the server with an optional reason."""
        await user.ban(reason=reason)
        await self.send_log(ctx, action="Ban", user=user, reason=reason)
        await ctx.respond(f"{user.mention} has been banned for: {reason}")

    @discord.slash_command(name="setlogchannel", description="Set the log channel for moderation actions")
    @commands.has_permissions(administrator=True)
    async def set_up_log_channel(self, ctx, channel:discord.TextChannel):
        """Set the log channel for moderation actions."""
        set_log_channel(ctx.guild.id, channel.id)
        await ctx.respond(f"Log channel has been set to {channel.mention}")

    @discord.slash_command(name="getlogchannel", description="Get the current log channel for moderation actions")
    async def get_log_channel_command(self, ctx):
        """Get the current log channel for moderation actions."""
        log_channel_id = get_log_channel(ctx.guild.id)
        if log_channel_id:
            log_channel = ctx.guild.get_channel(log_channel_id)
            if log_channel:
                await ctx.respond(f"The current log channel is {log_channel.mention}")
            else:
                await ctx.respond("The log channel is set, but it no longer exists.")
        else:
            await ctx.respond("No log channel has been set.")
    async def send_log(self, ctx, action:str, user:discord.Member, reason:str):
        """Send a log message to the configured log channel."""
        log_channel_id = get_log_channel(ctx.guild.id)
        if not log_channel_id:
            return  # No log channel set
        
        log_channel = ctx.guild.get_channel(log_channel_id)

        if not log_channel:
            return  # No log channel set

        embed = discord.Embed(title=f"{action} Action", color=discord.Color.red())
        embed.add_field(name="User", value=user.mention, inline=False)
        embed.add_field(name="Moderator", value=ctx.author.mention, inline=False)
        embed.add_field(name="Reason", value=reason, inline=False)
        await log_channel.send(embed=embed)


def setup(bot): #this function is called when the cog is loaded in bot.py and the bot parameter get automatically filled in the bot.py.
    bot.add_cog(Moderation(bot)) 