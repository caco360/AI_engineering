from datetime import datetime
import json
from zoneinfo import ZoneInfo

from openai import OpenAI

from ..config import OPENAI_API_KEY
from ..db import queries
from ..schema import SessionType

client = OpenAI(api_key=OPENAI_API_KEY)
MODEL = "gpt-6-luna"


class CoachError(Exception):
    pass


# ---------------------------------------------------------------------------
# Tool schemas (what the model sees). strict=True => every property must be in
# "required"; optional ones are made nullable instead.
# ---------------------------------------------------------------------------

_DATE_FROM = {"type": ["string", "null"], "description": "Start date YYYY-MM-DD, inclusive. null = no lower bound."}
_DATE_TO = {"type": ["string", "null"], "description": "End date YYYY-MM-DD, inclusive. null = no upper bound."}


def _tool(name: str, description: str, properties: dict) -> dict:
    return {
        "type": "function",
        "name": name,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": properties,
            "required": list(properties),
            "additionalProperties": False,
        },
        "strict": True,
    }


TOOLS = [
    _tool(
        "get_stats",
        "Aggregate numbers over a period: number of sessions, distinct training days, total and "
        "average minutes, count per session type, first and last session date. "
        "ALWAYS use this for 'how many / how much / how often' questions instead of counting yourself.",
        {"date_from": _DATE_FROM, "date_to": _DATE_TO},
    ),
    _tool(
        "sessions_per_week",
        "Number of sessions and minutes per week (weeks start Monday) over a period. "
        "Use for consistency / trend questions.",
        {"date_from": _DATE_FROM, "date_to": _DATE_TO},
    ),
    _tool(
        "top_items",
        "Most frequent techniques, partners or weak spots over a period, with count and last date seen.",
        {
            "field": {"type": "string", "enum": ["techniques", "partners", "weak_spots"]},
            "date_from": _DATE_FROM,
            "date_to": _DATE_TO,
            "limit": {"type": ["integer", "null"], "description": "Max items, default 10."},
        },
    ),
    _tool(
        "search_sessions",
        "Find sessions matching filters (all combined with AND). Text filters are case-insensitive "
        "substring matches, e.g. technique='guard' matches 'K guard'. Use short keywords. "
        "Results are newest first and include full session details.",
        {
            "technique": {"type": ["string", "null"]},
            "partner": {"type": ["string", "null"]},
            "weak_spot": {"type": ["string", "null"]},
            "session_type": {"type": ["string", "null"], "enum": [t.value for t in SessionType] + [None]},
            "date_from": _DATE_FROM,
            "date_to": _DATE_TO,
            "limit": {"type": ["integer", "null"], "description": "Max sessions, default 20."},
        },
    ),
    _tool(
        "list_sessions",
        "List sessions in a date range with full details, newest first. Use to see what was "
        "practiced in a period, or with limit=1 to get the most recent session.",
        {
            "date_from": _DATE_FROM,
            "date_to": _DATE_TO,
            "limit": {"type": ["integer", "null"], "description": "Max sessions, default 50."},
        },
    ),
    _tool(
        "get_session",
        "Get one session by its id.",
        {"session_id": {"type": "integer"}},
    ),
]


# ---------------------------------------------------------------------------
# Dispatcher: tool name (string from the model) -> real Python call.
# The model never sees `conn`; we inject it here.
# ---------------------------------------------------------------------------

def _get_session(conn, session_id):
    row = queries.get_session(conn, session_id)
    return queries.to_coach_dict(row) if row else {"error": f"no session with id {session_id}"}


def _list_sessions(conn, date_from, date_to, limit):
    rows = queries.list_sessions(conn, date_from, date_to, limit or 50)
    return [queries.to_coach_dict(r) for r in rows]


_HANDLERS = {
    "get_stats": lambda conn, a: queries.get_stats(conn, a["date_from"], a["date_to"]),
    "sessions_per_week": lambda conn, a: queries.sessions_per_week(conn, a["date_from"], a["date_to"]),
    "top_items": lambda conn, a: queries.top_items(
        conn, a["field"], a["date_from"], a["date_to"], a["limit"] or 10
    ),
    "search_sessions": lambda conn, a: queries.search_sessions(
        conn,
        technique=a["technique"],
        partner=a["partner"],
        weak_spot=a["weak_spot"],
        session_type=a["session_type"],
        date_from=a["date_from"],
        date_to=a["date_to"],
        limit=a["limit"] or 20,
    ),
    "list_sessions": lambda conn, a: _list_sessions(conn, a["date_from"], a["date_to"], a["limit"]),
    "get_session": lambda conn, a: _get_session(conn, a["session_id"]),
}


def _run_tool(conn, name: str, arguments: str):
    handler = _HANDLERS.get(name)
    if handler is None:
        return {"error": f"unknown tool {name}"}
    try:
        return handler(conn, json.loads(arguments))
    except Exception as e:  # send the error back so the model can retry / explain
        return {"error": f"{type(e).__name__}: {e}"}


# ---------------------------------------------------------------------------
# Tool loop
# ---------------------------------------------------------------------------

def _system_prompt() -> str:
    today = datetime.now(ZoneInfo("America/New_York")).strftime("%A, %Y-%m-%d")
    return (
        "You are a BJJ coach answering questions about the user's logged training sessions. "
        f"Today is {today}. Weeks start on Monday. Convert relative periods ('this week', "
        "'last month', 'since September') to explicit YYYY-MM-DD ranges before calling tools. "
        "Use get_stats for any counting. Answer only from tool results; if there is no data, "
        "say so. Be concise and concrete."
    )


def ask_coach(conn, question: str, max_steps: int = 6) -> str:
    input_items: list = [
        {"role": "system", "content": _system_prompt()},
        {"role": "user", "content": question},
    ]

    for _ in range(max_steps):
        response = client.responses.create(model=MODEL, input=input_items, tools=TOOLS)
        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:
            return response.output_text

        input_items += response.output  # the model's tool-call items must precede their outputs
        for call in calls:
            result = _run_tool(conn, call.name, call.arguments)
            input_items.append({
                "type": "function_call_output",
                "call_id": call.call_id,
                "output": json.dumps(result, default=str),
            })

    raise CoachError(f"No answer after {max_steps} tool steps")
