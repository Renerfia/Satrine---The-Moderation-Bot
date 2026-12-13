import os
from urllib.parse import quote

import requests

API_BASE_URL = "https://api.clashofclans.com/v1"
REQUEST_TIMEOUT = 15


def get_members_with_remaining_attacks(clan_tag: str) -> list[dict[str, str | int]]:
    """Return each member's tag, CoC name, and remaining war attacks."""
    api_token = os.getenv("COC_API_TOKEN")
    if not api_token:
        raise RuntimeError("COC_API_TOKEN environment variable is not set.")

    normalized_tag = clan_tag.strip().upper()
    if not normalized_tag:
        raise ValueError("Clan tag cannot be empty.")
    if not normalized_tag.startswith("#"):
        normalized_tag = f"#{normalized_tag}"

    encoded_tag = quote(normalized_tag, safe="")
    url = f"{API_BASE_URL}/clans/{encoded_tag}/currentwar"
    response = requests.get(
        url,
        headers={"Authorization": f"Bearer {api_token}"},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()

    data = response.json()
    if not isinstance(data, dict):
        raise ValueError("Unexpected response from the Clash of Clans API.")

    if data.get("state") != "inWar":
        return []

    attacks_per_member = data.get("attacksPerMember")
    if not isinstance(attacks_per_member, int) or attacks_per_member < 1:
        raise ValueError("Current war response has invalid attacksPerMember.")

    clan = data.get("clan")
    if not isinstance(clan, dict) or not isinstance(clan.get("members"), list):
        raise ValueError("Current war response does not contain clan members.")

    members = clan["members"]
    members_with_attacks = []

    for member in members:
        if not isinstance(member, dict):
            raise ValueError("Current war response contains an invalid clan member.")
        tag = member.get("tag")
        name = member.get("name")
        if not isinstance(tag, str) or not isinstance(name, str):
            raise ValueError(
                "Current war response contains a member without a valid tag or name."
            )

        attacks = member.get("attacks", [])
        if attacks is None:
            attacks = []
        if not isinstance(attacks, list):
            raise ValueError(f"Current war response has invalid attacks for {tag}.")

        attacks_done = len(attacks)
        remaining = max(0, attacks_per_member - attacks_done)
        if remaining:
            members_with_attacks.append(
                {"tag": tag, "name": name, "remaining_attacks": remaining}
            )

    return members_with_attacks


def get_tags_with_remaining_attacks(clan_tag: str) -> list[str]:
    """Return only the tags for members who still have war attacks."""
    members = get_members_with_remaining_attacks(clan_tag)
    return [str(member["tag"]) for member in members]


if __name__ == "__main__":
    clan_tag = "2UQQJ088P"
    members = get_members_with_remaining_attacks(clan_tag)

    if members:
        print("Members with remaining attacks:")
        for member in members:
            print(
                f"- {member['name']} ({member['tag']}): "
                f"{member['remaining_attacks']} attack(s) left"
            )
    else:
        print("No regular war battle is in progress or no attacks remain.")
