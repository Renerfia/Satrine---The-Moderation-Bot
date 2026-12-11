import discord
from discord.ext import commands



class DirectMessageModeration(commands.Cog):
    def __init__(self,bot):
        self.bot = bot

    @discord.slash_command(name="dm", description="Send a private message")
    @commands.has_permissions(administrator=True)
    async def dm_friend(
        self,
        ctx,
        user: discord.User,
        message: str,
    ):
        try:
            await user.send(message + "\nPlease do not reply.")
            await ctx.respond(
                f"{str(user.mention)}-কে message পাঠানো হয়েছে.",
                ephemeral=True,
            )
        except discord.Forbidden:
            await ctx.respond(
                "ব্যবহারকারী DM বন্ধ রেখেছেন।",
                ephemeral=True,
            )


def setup(bot):
    bot.add_cog(DirectMessageModeration(bot))