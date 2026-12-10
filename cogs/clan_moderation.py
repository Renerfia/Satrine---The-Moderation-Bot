import discord
from discord.ext import commands

from database.clan_members_db import (
    add_discord_user_to_clan,
    remove_discord_user_from_clan,
)

CLAN_MODERATOR_ROLE_ID = 1580487673313763491


class ClanModeration(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @discord.slash_command(name="clan-add", description="Link a clan tag to a Discord user")
    @commands.has_any_role(CLAN_MODERATOR_ROLE_ID)
    async def clan_add(self, ctx, member_tag: str, member: discord.Member):
        add_discord_user_to_clan(member_tag, member.id)
        await ctx.respond(f"Linked {member.mention} to clan tag `{member_tag}`.")

    @discord.slash_command(name="clan-remove", description="Remove a clan tag link")
    @commands.has_any_role(CLAN_MODERATOR_ROLE_ID)
    async def clan_remove(self, ctx, member_tag: str):
        removed = remove_discord_user_from_clan(member_tag)

        if removed:
            await ctx.respond(f"Removed the player from the clan database `{member_tag}`.")
        else:
            await ctx.respond(f"No saved member found for `{member_tag}`.")

def setup(bot):
    bot.add_cog(ClanModeration(bot))