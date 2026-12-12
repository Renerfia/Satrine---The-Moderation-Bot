import os
from typing import Any
from urllib.parse import quote

import requests
from dotenv import load_dotenv

from database.clan_members_db import save_clan_roster

API_BASE_URL = "https://api.clashk.ing/v2"
REQUEST_TIMEOUT = 15
DEFAULT_CLAN_TAG = "2UQQJ088P"


def get_clan_members(clan_tag: str) -> list[dict[str, Any]]:
    """Fetch the member list from ClashKing's cached clan profile."""
    normalized_tag = clan_tag.strip().upper()
    if not normalized_tag:
        raise ValueError("Clan tag cannot be empty.")
    if not normalized_tag.startswith("#"):
        normalized_tag = f"#{normalized_tag}"

    encoded_tag = quote(normalized_tag, safe="")
    url = f"{API_BASE_URL}/clan/{encoded_tag}/cached"
    response = requests.get(url, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()

    try:
        clan_data = response.json()
    except requests.exceptions.JSONDecodeError as error:
        raise ValueError("ClashKing returned invalid JSON.") from error

    if clan_data is None:
        raise LookupError(
            "ClashKing has no cached profile for this clan, so its full member list is unavailable."
        )
    if not isinstance(clan_data, dict):
        raise ValueError("Unexpected response from ClashKing.")

    members = clan_data.get("members")
    if not isinstance(members, list):
        raise ValueError("ClashKing response does not contain a member list.")

    if any(
        not isinstance(member, dict)
        or not isinstance(member.get("tag"), str)
        or not isinstance(member.get("name"), str)
        for member in members
    ):
        raise ValueError("ClashKing returned a member without a valid tag or name.")

    return members


def print_clan_members(clan_tag: str) -> None:
    """Print each cached clan member's name, tag, and Town Hall level."""
    members = get_clan_members(clan_tag)
    save_clan_roster(clan_tag, members)

    print(f"Clan members ({len(members)}):")
    for member in members:
        town_hall = member.get("townHallLevel", "Unknown")
        print(f"- {member['name']} | {member['tag']} | Town Hall {town_hall}")


if __name__ == "__main__":
    load_dotenv()
    clan_tag = os.getenv("CLAN_TAG") or DEFAULT_CLAN_TAG
    try:
        print_clan_members(clan_tag)
    except LookupError as error:
        print(f"Unable to list every clan member: {error}")
