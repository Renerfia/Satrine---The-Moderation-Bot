import requests


def get_members_with_remaining_attacks(clan_tag: str) -> list[dict[str, str | int]]:
    """Return each member's tag, CoC name, and remaining war attacks."""
    url = f"https://api.clashk.ing/v2/clan/{clan_tag}/wars"
    response = requests.get(url, timeout=15)
    response.raise_for_status()

    data = response.json()
    if not isinstance(data, dict):
        raise ValueError("Unexpected response from ClashKing API.")

    wars = data.get("items", [])
    if not isinstance(wars, list):
        raise ValueError("Unexpected wars data from ClashKing API.")

    active_war = next(
        (war for war in wars if war.get("state") == "inWar"),
        None,
    )
    if active_war is None:
        return []

    attacks_per_member = active_war.get("attacksPerMember", 0)
    members = active_war.get("clan", {}).get("members", [])
    members_with_attacks = []

    for member in members:
        tag = member.get("tag")
        name = member.get("name")
        if not isinstance(tag, str) or not isinstance(name, str):
            continue

        attacks_done = len(member.get("attacks") or [])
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
        print("No active war or no remaining attacks.")