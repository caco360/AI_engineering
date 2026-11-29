from openai import OpenAI

from .config import OPENAI_API_KEY
from .db.db import get_db, init_db
from .db.queries import save_session
from .schema import SessionEntry


def main():
    init_db()

    raw_text = input("Enter training notes: ").strip()
    if not raw_text:
        raise ValueError("Training notes cannot be empty.")

    client = OpenAI(api_key=OPENAI_API_KEY)
    response = client.responses.parse(
        model="gpt-6-luna",
        input=[
            {
                "role": "system",
                "content": (
                    "Extract structured details about this jiu-jitsu training "
                    "session. Use the session schema."
                ),
            },
            {"role": "user", "content": raw_text},
        ],
        text_format=SessionEntry,
    )

    entry = response.output_parsed
    if entry is None:
        raise RuntimeError("The model did not return a parsed session.")

    print("Parsed session:", entry.model_dump(mode="json"))

    db = get_db()
    conn = next(db)
    try:
        session_id = save_session(conn, entry, raw_text)
        db_path = conn.execute("PRAGMA database_list").fetchone()["file"]
        row_count = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
        print(f"Database file: {db_path}")
        print(f"Rows in this database: {row_count}")
    finally:
        db.close()

    print(f"Saved session with id {session_id}.")


if __name__ == "__main__":
    main()