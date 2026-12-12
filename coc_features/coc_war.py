import requests
from urllib.parse import quote
from database.clan_members_db import get_player_discord_id

API_BASE_URL = "https://api.clashk.ing/v2"


def _get_json(path: str) -> dict | None:
    response = requests.get(f"{API_BASE_URL}/{path}", timeout=15)
    response.raise_for_status()
    return response.json()


def get_members_with_remaining_attacks(clan_tag: str) -> list[dict[str, str | int]]:
    """Return each member's tag, CoC name, and remaining war attacks."""
    encoded_tag = quote(clan_tag.lstrip("#"), safe="")
    basic_war = _get_json(f"war/{encoded_tag}/basic")
    if basic_war is None:
        return []
    if not isinstance(basic_war, dict):
        raise ValueError("Unexpected current war data from ClashKing API.")

    end_time = basic_war.get("endTime")
    if not isinstance(end_time, str):
        raise ValueError("Current war data is missing its end time.")

    end_time = quote(end_time, safe="")
    active_war = _get_json(f"war/{encoded_tag}/previous/{end_time}")
    if not isinstance(active_war, dict):
        raise ValueError("Unexpected war data from ClashKing API.")
    if active_war.get("state") != "inWar":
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

def get_war_performance(clan_tag: str) -> list[dict[str, object]]:
    """Return clan member performance from the latest completed war."""
    encoded_tag = quote(clan_tag.lstrip("#"), safe="")
    response = requests.get(
        f"https://api.clashk.ing/war/{encoded_tag}/previous",
        params={"limit": 1},
        timeout=15,
    )
    response.raise_for_status()
    war_history = response.json()
    if not isinstance(war_history, dict):
        raise ValueError("Unexpected war history data from ClashKing API.")

    wars = war_history.get("items", [])
    if not isinstance(wars, list):
        raise ValueError("Unexpected war history data from ClashKing API.")

    completed_war = next(
        (
            war
            for war in wars
            if isinstance(war, dict) and war.get("state") == "warEnded"
        ),
        None,
    )
    if completed_war is None:
        return []

    clan = completed_war.get("clan")
    if not isinstance(clan, dict):
        return []
    members = clan.get("members", [])
    if not isinstance(members, list):
        return []

    performance = []
    for member in members:
        if not isinstance(member, dict):
            continue

        member_tag = member.get("tag")
        discord_id = (
            get_player_discord_id(member_tag)
            if isinstance(member_tag, str)
            else None
        )
        attacks = member.get("attacks") or []
        if not isinstance(attacks, list):
            attacks = []
        attacks = [attack for attack in attacks if isinstance(attack, dict)]
        stars_earned = sum(
            attack["stars"]
            for attack in attacks
            if isinstance(attack.get("stars"), (int, float))
        )
        performance.append(
            {
                "name": member.get("name"),
                "tag": member_tag,
                "discord_id": discord_id,
                "townhall_level": member.get("townhallLevel"),
                "attacks_used": len(attacks),
                "stars_earned": stars_earned,
                "attacks": attacks,
            }
        )

    return performance

if __name__ == "__main__":
    clan_tag = input("Clan tag (default #2UQQJ088P): ").strip() or "#2UQQJ088P"
    players = get_war_performance(clan_tag)

    if not players:
        print("No completed war performance found.")
    else:
        for player in players:
            print(
                f"{player['name']} ({player['tag']}) | Discord ID: "
                f"{player['discord_id']} | "
                f"TH{player['townhall_level']} | "
                f"{player['attacks_used']} attacks | "
                f"{player['stars_earned']} stars"
            )
            attacks = player["attacks"]
            if not isinstance(attacks, list):
                continue
            for attack_number, attack in enumerate(attacks, start=1):
                if not isinstance(attack, dict):
                    continue
                print(
                    f"  Attack {attack_number}: {attack.get('stars', 0)} stars, "
                    f"{attack.get('destructionPercentage', 0)}% destruction"
                )