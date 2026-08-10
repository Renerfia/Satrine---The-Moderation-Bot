import sqlite3
from pathlib import Path

DB_PATH = Path("database/database.db")

def init_db():
    """Initialize the database."""
    if not DB_PATH.exists():
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS warnings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                moderator_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                reason TEXT ,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()

def add_warning(guild_id, moderator_id, user_id, reason):
    """Add a warning to the database."""

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO warnings (guild_id, moderator_id, user_id, reason)
        VALUES (?, ?, ?, ?)
    """, (guild_id, moderator_id, user_id, reason))
    conn.commit()
    conn.close()

def get_warnings(guild_id, user_id):
    """Retrieve warnings for a specific user in a guild."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM warnings WHERE guild_id = ? AND user_id = ?
    """, (guild_id, user_id))
    warnings = cursor.fetchall()
    conn.close()
    return warnings

def set_log_channel(guild_id, channel_id):
    """Set the log channel for a specific guild."""

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS config (
            guild_id INTEGER PRIMARY KEY,
            log_channel_id INTEGER)
        """)
    cursor.execute("""
        INSERT OR REPLACE INTO config (guild_id, log_channel_id) VALUES (?, ?)
    """, (guild_id, channel_id))
    
    conn.commit()
    conn.close()

def get_log_channel(guild_id):
    """"Get the log channel for a specific guild."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT log_channel_id FROM config WHERE guild_id = ?""",
        (guild_id,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None

