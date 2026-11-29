import sqlite3
from ..schema import SessionEntry
import json

def _row_to_dict(row: sqlite3.Row) -> dict | None:
    if row is None:
        return None
    return {key: row[key] for key in row.keys()}

def _entry_to_values(entry : SessionEntry)-> tuple:
    return(
        entry.date.isoformat(),
        entry.duration_min,
        entry.session_type.value,
        json.dumps(entry.techniques),
        json.dumps(entry.weak_spots),
        json.dumps(entry.partners),
        entry.notes
    )

def get_session(conn : sqlite3.Connection, session_id: int) -> dict| None:
    row = conn.execute("SELECT  * FROM sessions WHERE id = ? ",(session_id)).fetchone()
    return _row_to_dict(row)

def save_session(conn : sqlite3.Connection, entry: SessionEntry, raw_text = str) -> int :
    cur = conn.execute(
        """
        INSERT INTO sessions
            (raw_text, session_date, duration_min, session_type,
             techniques, weak_spots, partners, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (raw_text, *_entry_to_values(entry)),
    )
    conn.commit()
    return cur.lastrowid