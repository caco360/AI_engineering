import sqlite3
from ..schema import SessionEntry
import json
from datetime import date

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
    row = conn.execute("SELECT  * FROM sessions WHERE id = ? ",(session_id,)).fetchone()
    return _row_to_dict(row)

def save_session(conn : sqlite3.Connection, entry: SessionEntry, raw_text : str) -> int :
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

def update_session(conn : sqlite3.Connection, entry: SessionEntry, session_id: int)->int:
    cur = conn.execute(
        """
        UPDATE sessions SET
            session_date = ?, duration_min = ?, session_type = ?,
            techniques = ?, rounds = ?, weak_spots = ?, partners = ?, notes = ?
        WHERE id = ?
        """,
        (*_entry_to_values(entry), session_id),
    )
    conn.commit()
    return cur.rowcount > 0

def list_sessions(
    conn: sqlite3.Connection,
    date_from: str | None = None,   # "YYYY-MM-DD"
    date_to: str | None = None,     # "YYYY-MM-DD"
    limit: int = 50,
) -> list[dict]:
    query = "SELECT * FROM sessions"
    query = "SELECT * FROM sessions"
    conditions: list[str] = []
    params: list = []

    if date_from:
        conditions.append("session_date >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("session_date <= ?")
        params.append(date_to)
    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY id DESC LIMIT ?"
    params.append(limit)

    rows = conn.execute(query, params).fetchall()
    return [_row_to_dict(r) for r in rows]

def delete_session(cur:sqlite3.Connection ,session_id: int)->bool:
    cursor =cur.execute("DELETE FROM sessions WHERE id =?", (session_id,))
    cur.commit()
    return cursor.rowcount > 0