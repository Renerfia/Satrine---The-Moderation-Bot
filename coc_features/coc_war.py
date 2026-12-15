import requests
import os
from urllib.parse import quote
from dotenv import load_dotenv
from database.clan_members_db import get_player_discord_id

API_BASE_URL = "https://api.clashk.ing/v2"
COC_API_BASE_URL = "https://api.clashofclans.com/v1"
REQUEST_TIMEOUT = 15


def _get_json(path: str) -> dict | None:
    response = requests.get(f"{API_BASE_URL}/{path}", timeout=REQUEST_TIMEOUT)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.json()


def _get_official_current_war(clan_tag: str) -> tuple[dict | None, str | None]:
    load_dotenv()
    api_key = os.getenv("COC_API_KEY")
    if not api_key:
        return None, "missing_key"

    normalized_tag = clan_tag.strip().upper()
    if not normalized_tag.startswith("#"):
        normalized_tag = f"#{normalized_tag}"
    encoded_tag = quote(normalized_tag, safe="")
    response = requests.get(
        f"{COC_API_BASE_URL}/clans/{encoded_tag}/currentwar",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
        },
        timeout=REQUEST_TIMEOUT,
    )
    if response.status_code in (401, 403):
        try:
            body = response.json()
        except requests.exceptions.JSONDecodeError:
            body = {}
        reason = body.get("reason") if isinstance(body, dict) else None
        if reason == "accessDenied.invalidIp":
            return None, "invalid_ip"
        if reason == "accessDenied.invalidScope":
            return None, "invalid_scope"
        return None, "api_access_denied"
    if response.status_code == 404:
        return {"state": "notInWar"}, None
    response.raise_for_status()

    data = response.json()
    return (data if isinstance(data, dict) else None), None


def get_current_war_details(clan_tag: str) -> dict[str, object]:
    """Get live current-war details and member remaining attacks."""
    war, error = _get_official_current_war(clan_tag)
    if war is None:
        return {"status": "api_error", "error": error, "members": []}

    state = war.get("state")
    if state not in ("preparation", "inWar"):
        return {"status": "inactive", "error": None, "members": []}

    attacks_per_member = war.get("attacksPerMember")
    if not isinstance(attacks_per_member, int):
        attacks_per_member = 0

    clan = war.get("clan")
    opponent = war.get("opponent")
    members = clan.get("members", []) if isinstance(clan, dict) else []
    if not isinstance(members, list):
        members = []

    members_with_attacks = []
    for member in members:
        if not isinstance(member, dict):
            continue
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

    return {
        "status": "active",
        "error": None,
        "members": members_with_attacks,
        "state": state,
        "attacks_per_member": attacks_per_member,
        "clan_name": clan.get("name") if isinstance(clan, dict) else None,
        "opponent_name": (
            opponent.get("name") if isinstance(opponent, dict) else None
        ),
        "start_time": war.get("startTime"),
        "end_time": war.get("endTime"),
        "team_size": war.get("teamSize"),
    }


def get_active_war_status_and_members(
    clan_tag: str,
) -> tuple[str, list[dict[str, str | int]]]:
    """Return the live war status and remaining attacks when available."""
    details = get_current_war_details(clan_tag)
    if details["status"] == "active":
        members = details["members"]
        return "active", members if isinstance(members, list) else []
    if details["status"] == "inactive":
        return "inactive", []
    if details["status"] == "api_error":
        return "api_error", []

    encoded_tag = quote(clan_tag.lstrip("#"), safe="")
    basic_war = _get_json(f"war/{encoded_tag}/basic")
    if basic_war is None:
        return "inactive", []
    if not isinstance(basic_war, dict):
        raise ValueError("Unexpected current war data from ClashKing API.")

    end_time = basic_war.get("endTime")
    if not isinstance(end_time, str):
        return "inactive", []

    end_time = quote(end_time, safe="")
    active_war = _get_json(f"war/{encoded_tag}/previous/{end_time}")
    if active_war is None:
        return "active_unavailable", []
    if not isinstance(active_war, dict):
        raise ValueError("Unexpected war data from ClashKing API.")
    if active_war.get("state") not in ("inWar", "preparation"):
        return "inactive", []

    attacks_per_member = active_war.get("attacksPerMember")
    if not isinstance(attacks_per_member, int):
        attacks_per_member = 0
    clan = active_war.get("clan")
    members = clan.get("members", []) if isinstance(clan, dict) else []
    if not isinstance(members, list):
        members = []
    members_with_attacks = []

    for member in members:
        if not isinstance(member, dict):
            continue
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

    return "active", members_with_attacks


def get_members_with_remaining_attacks(clan_tag: str) -> list[dict[str, str | int]]:
    """Return each member's tag, CoC name, and remaining war attacks."""
    _, members = get_active_war_status_and_members(clan_tag)
    return members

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