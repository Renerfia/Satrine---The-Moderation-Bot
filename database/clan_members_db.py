import json
import sqlite3
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

DB_PATH = Path("database/database.db")


def init_db():
    """Create the clan_members table if it does not already exist."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS clan_members (
                member_tag TEXT PRIMARY KEY,
                discord_user_id INTEGER NOT NULL
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS clan_roster (
                clan_tag TEXT NOT NULL,
                member_tag TEXT NOT NULL,
                member_name TEXT NOT NULL,
                member_data TEXT NOT NULL,
                synced_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (clan_tag, member_tag)
            )
        """)


def save_clan_roster(
    clan_tag: str,
    members: Sequence[Mapping[str, Any]],
) -> None:
    """Save a clan's current roster and remove members no longer in the clan."""
    init_db()

    rows: list[tuple[str, str, str, str]] = []
    for member in members:
        member_tag = member.get("tag")
        member_name = member.get("name")
        if not isinstance(member_tag, str) or not isinstance(member_name, str):
            raise ValueError("Each clan member must have a string tag and name.")
        rows.append(
            (clan_tag, member_tag, member_name, json.dumps(member))
        )

    with sqlite3.connect(DB_PATH) as connection:
        if rows:
            connection.executemany(
                """
                INSERT INTO clan_roster (clan_tag, member_tag, member_name, member_data)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(clan_tag, member_tag) DO UPDATE SET
                    member_name = excluded.member_name,
                    member_data = excluded.member_data,
                    synced_at = CURRENT_TIMESTAMP
                """,
                rows,
            )
            member_tags = [row[1] for row in rows]
            placeholders = ",".join("?" for _ in member_tags)
            connection.execute(
                f"""
                DELETE FROM clan_roster
                WHERE clan_tag = ? AND member_tag NOT IN ({placeholders})
                """,
                (clan_tag, *member_tags),
            )
        else:
            connection.execute(
                "DELETE FROM clan_roster WHERE clan_tag = ?",
                (clan_tag,),
            )


def get_saved_clan_roster(clan_tag: str) -> list[dict[str, Any]]:
    """Return the saved Clash of Clans roster for a clan."""
    init_db()

    with sqlite3.connect(DB_PATH) as connection:
        rows = connection.execute(
            """
            SELECT member_data FROM clan_roster
            WHERE clan_tag = ?
            ORDER BY member_name COLLATE NOCASE
            """,
            (clan_tag,),
        ).fetchall()

    members = [json.loads(row[0]) for row in rows]
    return [member for member in members if isinstance(member, dict)]


def add_discord_user_to_clan(member_tag: str, discord_user_id: int) -> None:
    """Associate a Clash of Clans member tag with a Discord user ID."""
    init_db()

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """
            INSERT INTO clan_members (member_tag, discord_user_id)
            VALUES (?, ?)
            ON CONFLICT(member_tag) DO UPDATE SET
                discord_user_id = excluded.discord_user_id
            """,
            (member_tag, discord_user_id),
        )


def remove_discord_user_from_clan(member_tag: str) -> bool:
    """Remove a clan member mapping and return whether a row was deleted."""
    init_db()

    with sqlite3.connect(DB_PATH) as connection:
        cursor = connection.execute(
            "DELETE FROM clan_members WHERE member_tag = ?",
            (member_tag,),
        )
        return cursor.rowcount > 0

def get_player_discord_id(member_tag: str) -> int | None:
    """Return the linked Discord user ID, or None if the tag is not registered."""
    init_db()

    with sqlite3.connect(DB_PATH) as connection:
        cursor = connection.execute(
            """
            SELECT discord_user_id FROM clan_members
            WHERE member_tag = ?
            """,
            (member_tag,),
        )
        result = cursor.fetchone()

    return result[0] if result is not None else None
    