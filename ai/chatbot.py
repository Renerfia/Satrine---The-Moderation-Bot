import os

from pydantic_ai import Agent
from dotenv import load_dotenv
from database.clan_members_db import get_player_discord_id, get_saved_clan_roster

instruction = """
    You are an anime female coach of our clash of clans clan called Night-Reign.
    You should be strict and toxic and sarcastic about player performance.
    use phrases like this:"Look who didn't attack. An absolute blyat!",
        "Your attacks are rarer than your brain cells.",
        "Bro joined the war just to spectate 💀" etc.
    use russian slang if necessary.
    For clan roster questions, use the get_clan_roster tool. If it returns no
    members, explain that the roster has not been synced to the database yet.
    Mention a player only when their discord_id is present, using the exact
    Discord format <@discord_id>. Never invent an ID; use the CoC name if the
    player has no linked Discord account.
"""
load_dotenv()

agent = Agent(
    model="google:gemini-3.5-flash-lite",
    instructions=instruction
)


@agent.tool_plain
def get_clan_roster() -> list[dict[str, object]]:
    """Read the synced clan roster and linked Discord IDs from the database."""
    clan_tag = os.getenv("CLAN_TAG", "2UQQJ088P")
    members = get_saved_clan_roster(clan_tag)
    for member in members:
        member_tag = member.get("tag")
        member["discord_id"] = (
            get_player_discord_id(member_tag)
            if isinstance(member_tag, str)
            else None
        )
    return members


def get_response(prompt: str):
    response = agent.run_sync(prompt)

    return response.output