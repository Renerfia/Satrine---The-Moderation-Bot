import asyncio
import json
import os

import discord
from discord.ext import commands

from coc_features.coc_war import get_war_performance
from ai.chatbot import get_response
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

    @discord.slash_command(
        name="war-performance",
        description="Show player performance from the latest completed war",
    )
    @commands.has_any_role(CLAN_MODERATOR_ROLE_ID)
    async def send_war_performance(self, ctx):
        await ctx.defer()
        clan_tag = os.getenv("CLAN_TAG") or "2UQQJ088P"
        players = await asyncio.to_thread(get_war_performance, clan_tag)
        if not players:
            await ctx.respond("No completed war performance found.")
            return

        report_data = [
            {
                "name": player.get("name"),
                "discord_id": player.get("discord_id"),
                "townhall_level": player.get("townhall_level"),
                "attacks_used": player.get("attacks_used", 0),
                "stars_earned": player.get("stars_earned", 0),
            }
            for player in players
        ]
        performance_context = (
            "Previous completed-war player data:\n"
            f"{json.dumps(report_data, ensure_ascii=False)}"
        )
        try:
            ai_summary = await asyncio.to_thread(get_response, performance_context)
        except Exception:
            ai_summary = "AI summary unavailable; showing the recorded war stats."

        lines = []
        for player in players:
            discord_id = player.get("discord_id")
            name = str(player.get("name") or "Unknown player")
            player_label = (
                f"<@{discord_id}>"
                if isinstance(discord_id, int) and discord_id > 0
                else name
            )
            attacks_used = player.get("attacks_used", 0)
            stars_earned = player.get("stars_earned", 0)
            lines.append(
                f"{player_label}: {attacks_used} attacks, {stars_earned} stars"
            )

        report_lines = [str(ai_summary).strip(), "", "Player stats:", *lines]
        chunks = []
        current_chunk = ""
        for line in report_lines:
            if len(current_chunk) + len(line) + 1 > 1900:
                chunks.append(current_chunk.rstrip())
                current_chunk = ""
            current_chunk += line + "\n"
        if current_chunk.strip():
            chunks.append(current_chunk.rstrip())

        allowed_mentions = discord.AllowedMentions(
            users=True,
            roles=False,
            everyone=False,
        )
        await ctx.respond(chunks[0], allowed_mentions=allowed_mentions)
        for chunk in chunks[1:]:
            await ctx.followup.send(chunk, allowed_mentions=allowed_mentions)


def setup(bot):
    bot.add_cog(ClanModeration(bot))