import asyncio
import os

import discord
from dotenv import load_dotenv

from coc_features.coc_war import get_members_with_remaining_attacks
from database.clan_members_db import get_player_discord_id

DEFAULT_CLAN_TAG = "2UQQJ088P"


def build_war_reminder(clan_tag: str) -> str:
    """Build a reminder with CoC names and mentions for remaining attacks."""
    members = get_members_with_remaining_attacks(clan_tag)
    if not members:
        return "No active war or no members with remaining attacks."

    lines = []
    for member in members:
        member_tag = str(member["tag"])
        member_name = str(member["name"])
        remaining_attacks = int(member["remaining_attacks"])
        discord_id = get_player_discord_id(member_tag)
        mention = f" <@{discord_id}>" if discord_id is not None else ""
        lines.append(
            f"- {member_name} ({member_tag}) — "
            f"{remaining_attacks} attack(s) left{mention}"
        )

    return "Members with remaining war attacks:\n" + "\n".join(lines)


async def send_war_reminder() -> None:
    """Send one war reminder to the configured Discord channel."""
    load_dotenv()

    token = os.getenv("BOT_TOKEN")
    channel_id_value = os.getenv("WAR_CHANNEL_ID")
    clan_tag = os.getenv("CLAN_TAG") or DEFAULT_CLAN_TAG
    if not token:
        raise RuntimeError("BOT_TOKEN environment variable is not set.")
    if not channel_id_value:
        raise RuntimeError("WAR_CHANNEL_ID environment variable is not set.")
    try:
        channel_id = int(channel_id_value)
    except ValueError as error:
        raise ValueError("WAR_CHANNEL_ID must be a numeric Discord channel ID.") from error

    client = discord.Client(intents=discord.Intents.none())
    try:
        await client.login(token)
        channel = await client.fetch_channel(channel_id)
        if not isinstance(channel, discord.abc.Messageable):
            raise TypeError(f"Channel {channel_id} cannot receive messages.")

        message = await asyncio.to_thread(build_war_reminder, clan_tag)
        await channel.send(
            message,
            allowed_mentions=discord.AllowedMentions(
                users=True,
                roles=False,
                everyone=False,
            ),
        )
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(send_war_reminder())
