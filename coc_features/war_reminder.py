import asyncio
import os
import random
import discord
from dotenv import load_dotenv

from coc_features.coc_war import get_current_war_details
from database.clan_members_db import get_player_discord_id

DEFAULT_CLAN_TAG = "2UQQJ088P"

phrases = [
    "Look who didn't attack. An absolute blyat!",
    "Your attacks are rarer than your brain cells.",
    "Bro joined the war just to spectate 💀",
    "Congratulations! You've mastered the art of doing absolutely nothing.",
    "Even the enemy clan is disappointed in you.",
    "Did you forget you're actually playing?",
    "Your war participation is a work of fiction.",
    "Bro thinks this is a sightseeing tour.",
    "The clan donated troops. You donated disappointment.",
    "Wake up, soldier. This isn't a retirement home.",
    "Your village called. Even it wants you to attack.",
    "At this point, the enemy deserves your stars.",
    "NPC behavior detected.",
    "Two attacks available. Zero brain activity.",
    "Bro's attack strategy: remain offline."
]


def build_war_reminder(clan_tag: str) -> str:
    """Build a reminder with CoC names and mentions for remaining attacks."""
    war = get_current_war_details(clan_tag)
    status = war["status"]
    members = war["members"]
    if status == "inactive":
        return "No active war."
    if status == "api_error":
        error = war["error"]
        if error == "missing_key":
            return "War data unavailable: COC_API_KEY is not configured."
        if error == "invalid_ip":
            return "War data unavailable: COC_API_KEY does not allow this IP address."
        if error == "invalid_scope":
            return "War data unavailable: COC_API_KEY cannot access the Clash of Clans API."
        return "War data unavailable: the Clash of Clans API rejected the request."
    if status == "active_unavailable":
        return (
            "Active war detected, but ClashKing has not returned the member "
            "and attack details yet."
        )
    if not members:
        opponent = war.get("opponent_name")
        opponent_text = f" vs **{opponent}**" if opponent else ""
        return f"Active war{opponent_text}: no members have remaining attacks."

    lines = []
    for member in members:
        member_tag = str(member["tag"])
        member_name = str(member["name"])
        remaining_attacks = int(member["remaining_attacks"])
        discord_id = get_player_discord_id(member_tag)
        player = (
            f"<@{discord_id}> ({member_name})"
            if discord_id is not None
            else f"{member_name} ({member_tag})"
        )
        attack_word = "attack" if remaining_attacks == 1 else "attacks"
        bot_feedback = random.choice(phrases)

        lines.append(
            f"- {player}: You still have **{remaining_attacks} {attack_word}** "
            f"left to use. {bot_feedback}"
        )

    opponent = war.get("opponent_name")
    opponent_text = f"Night Reign vs **{opponent}**" if opponent else ""
    header = f"ATTENTION SENATORS! {opponent_text}:\n"
    return header + "\n".join(lines)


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
