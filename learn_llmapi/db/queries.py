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
            techniques = ?, weak_spots = ?, partners = ?, notes = ?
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

    query += " ORDER BY session_date DESC, id DESC LIMIT ?"
    params.append(limit)

    rows = conn.execute(query, params).fetchall()
    return [_row_to_dict(r) for r in rows]

def delete_session(cur:sqlite3.Connection ,session_id: int)->bool:
    cursor =cur.execute("DELETE FROM sessions WHERE id =?", (session_id,))
    cur.commit()
    return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Read-only queries meant to be exposed as tools to the coach LLM.
# Dates are "YYYY-MM-DD" strings, both bounds inclusive.
# ---------------------------------------------------------------------------

_LIST_FIELDS = {"techniques", "weak_spots", "partners"}


def _date_filter(date_from: str | None, date_to: str | None) -> tuple[list[str], list]:
    conditions: list[str] = []
    params: list = []
    if date_from:
        conditions.append("session_date >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("session_date <= ?")
        params.append(date_to)
    return conditions, params


def _where(conditions: list[str]) -> str:
    return (" WHERE " + " AND ".join(conditions)) if conditions else ""


def to_coach_dict(row: sqlite3.Row | dict) -> dict:
    """Session row/dict -> dict with JSON lists decoded and raw_text dropped (saves LLM tokens)."""
    d = dict(row)
    d.pop("raw_text", None)
    d.pop("created_at", None)
    for field in _LIST_FIELDS:
        d[field] = json.loads(d[field]) if d.get(field) else []
    return d


def get_stats(
    conn: sqlite3.Connection,
    date_from: str | None = None,
    date_to: str | None = None,
) -> dict:
    """Totals over a period: session count, distinct training days, minutes, breakdown by type."""
    conditions, params = _date_filter(date_from, date_to)
    where = _where(conditions)

    row = conn.execute(
        f"""
        SELECT COUNT(*)                     AS total_sessions,
               COUNT(DISTINCT session_date) AS training_days,
               SUM(duration_min)            AS total_minutes,
               ROUND(AVG(duration_min), 1)  AS avg_minutes,
               COUNT(duration_min)          AS sessions_with_duration,
               MIN(session_date)            AS first_session,
               MAX(session_date)            AS last_session
        FROM sessions{where}
        """,
        params,
    ).fetchone()

    by_type = conn.execute(
        f"SELECT session_type, COUNT(*) AS n FROM sessions{where} GROUP BY session_type ORDER BY n DESC",
        params,
    ).fetchall()

    stats = _row_to_dict(row)
    stats["by_type"] = {r["session_type"]: r["n"] for r in by_type}
    stats["date_from"] = date_from
    stats["date_to"] = date_to
    return stats


def sessions_per_week(
    conn: sqlite3.Connection,
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[dict]:
    """Session count and minutes per week (weeks start Monday), oldest first."""
    conditions, params = _date_filter(date_from, date_to)
    rows = conn.execute(
        f"""
        SELECT date(session_date, '-' || ((strftime('%w', session_date) + 6) % 7) || ' days') AS week_start,
               COUNT(*)          AS sessions,
               SUM(duration_min) AS total_minutes
        FROM sessions{_where(conditions)}
        GROUP BY week_start
        ORDER BY week_start
        """,
        params,
    ).fetchall()
    return [_row_to_dict(r) for r in rows]


def top_items(
    conn: sqlite3.Connection,
    field: str,
    date_from: str | None = None,
    date_to: str | None = None,
    limit: int = 10,
) -> list[dict]:
    """Most frequent techniques / weak_spots / partners over a period, with last date seen."""
    if field not in _LIST_FIELDS:
        raise ValueError(f"field must be one of {sorted(_LIST_FIELDS)}")
    conditions, params = _date_filter(date_from, date_to)
    rows = conn.execute(
        f"""
        SELECT j.value              AS item,
               COUNT(*)             AS count,
               MAX(s.session_date)  AS last_seen
        FROM sessions AS s, json_each(s.{field}) AS j
        {_where(conditions)}
        GROUP BY lower(j.value)
        ORDER BY count DESC, last_seen DESC
        LIMIT ?
        """,
        (*params, limit),
    ).fetchall()
    return [_row_to_dict(r) for r in rows]


def search_sessions(
    conn: sqlite3.Connection,
    technique: str | None = None,
    partner: str | None = None,
    weak_spot: str | None = None,
    session_type: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    limit: int = 20,
) -> list[dict]:
    """Sessions matching all given filters. Text filters are case-insensitive substring
    matches on list items (e.g. technique='guard' matches 'K guard' and 'Guard passing')."""
    conditions, params = _date_filter(date_from, date_to)

    for field, value in (("techniques", technique), ("partners", partner), ("weak_spots", weak_spot)):
        if value:
            conditions.append(
                f"EXISTS (SELECT 1 FROM json_each(sessions.{field}) WHERE lower(value) LIKE ?)"
            )
            params.append(f"%{value.lower()}%")

    if session_type:
        conditions.append("session_type = ?")
        params.append(session_type)

    rows = conn.execute(
        f"SELECT * FROM sessions{_where(conditions)} ORDER BY session_date DESC, id DESC LIMIT ?",
        (*params, limit),
    ).fetchall()
    return [to_coach_dict(r) for r in rows]