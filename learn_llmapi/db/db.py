import sqlite3

#called by api route to get a instance of db to access it
def get_db():
    con = sqlite3.connect("learn_llmapi/db/sessions.db",
                          check_same_thread=False)
    con.row_factory = sqlite3.Row
    try:
        yield con
    finally:
        con.close()


def init_db():
    con = sqlite3.connect("learn_llmapi/db/sessions.db",
    check_same_thread=False)
    con.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            raw_text TEXT NOT NULL,
            session_date TEXT,
            duration_min INTEGER,
            session_type TEXT,
            techniques TEXT,   -- JSON list
            weak_spots TEXT,   -- JSON list
            partners TEXT,     -- JSON list
            notes TEXT
        )""")
    con.commit()
    con.close()


