# learn_llmapi

A small FastAPI app for logging Brazilian jiu-jitsu (BJJ) training sessions with an LLM.

- **Log a session** in plain text. The LLM turns it into structured data (date, duration, type, techniques, weak spots, partners, notes), and the app stores it in SQLite.
- **Ask questions** about your training, like "How many times did I train this week?" or "What did I practice most this month?". A coach LLM answers by calling query tools on the database.

## Setup

Run these from the repository root (`AI_engineering/`), not from inside `learn_llmapi/`:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r learn_llmapi/requirements.txt
```

Create a `.env` file in the repository root:

```
OPENAI_API_KEY=sk-...
```

The SQLite database is created automatically on startup at `learn_llmapi/db/sessions.db`. That path is relative, which is why every command here runs from the repository root.

## Run

```powershell
uvicorn learn_llmapi.main:app --reload
```

Then open the interactive API docs at http://127.0.0.1:8000/docs.

### Frontend

With the API running, start the Streamlit app in a second terminal (also from the repository root):

```powershell
streamlit run learn_llmapi/frontend/app.py
```

It opens at http://localhost:8501 and has three tabs: log a session, browse/edit/delete sessions, and chat with the coach. Chat history is shown on the page only; each question goes to `/ask` on its own.

## Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/sessions/health` | Health check |
| POST | `/sessions` | Log a session from free text: `{"text": "..."}` |
| GET | `/sessions` | List sessions, optional `date_from` / `date_to` (`YYYY-MM-DD`) |
| GET | `/sessions/{id}` | Get one session |
| PUT | `/sessions/{id}` | Replace a session's fields (`SessionEntry` JSON body) |
| DELETE | `/sessions/{id}` | Delete a session |
| POST | `/ask` | Ask the coach a question: `{"question": "..."}`, returns `{"answer": "..."}` |

Example from PowerShell:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ask -ContentType "application/json" -Body '{"question": "How many times did I train this month?"}'
```

## How `/ask` works

`services/coach.py` sends the question to the model together with a list of tools. When the model returns a tool call, the app runs the matching query from `db/queries.py` and sends the result back. This repeats until the model answers in plain text, up to 6 steps.

| Tool | Use |
|---|---|
| `get_stats` | Counts over a period: sessions, training days, minutes, breakdown by type |
| `sessions_per_week` | Sessions and minutes per week (weeks start Monday) |
| `top_items` | Most frequent techniques, partners or weak spots |
| `search_sessions` | Filter by technique, partner, weak spot, type and dates |
| `list_sessions` | Sessions in a date range, newest first |
| `get_session` | One session by id |

The model only chooses which tool to call and with what arguments. The dispatcher in `coach.py` maps each tool name to the actual Python function and passes in the database connection.

## Project layout

```
learn_llmapi/
├── main.py            # FastAPI app, registers routers, creates the DB
├── config.py          # loads OPENAI_API_KEY from .env
├── schema.py          # Pydantic models (SessionEntry, SessionType, requests)
├── routes/
│   ├── sessions.py    # session CRUD routes
│   └── ask.py         # /ask route
├── services/
│   ├── parser.py      # free text -> SessionEntry (structured output)
│   └── coach.py       # tool definitions, dispatcher, tool loop
├── db/
│   ├── db.py          # connection + table creation
│   └── queries.py     # SQL queries (CRUD + coach tools)
├── frontend/
│   └── app.py         # Streamlit UI (talks to the API over HTTP)
└── test.py            # manual test script using FastAPI's TestClient
```

## Test script

```powershell
python -m learn_llmapi.test
```

Run it as a module (`-m`) because the package uses relative imports. Any `POST /sessions` call left active in `test.py` writes a real row to `sessions.db`.
