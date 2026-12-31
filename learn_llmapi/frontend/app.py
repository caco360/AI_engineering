"""Streamlit frontend for the learn_llmapi backend.

Run the API first:   uvicorn learn_llmapi.main:app --reload
Then this app:       streamlit run learn_llmapi/frontend/app.py
"""
import json
from datetime import date

import httpx
import streamlit as st

API_URL = "http://127.0.0.1:8000"
SESSION_TYPES = ["gi", "nogi", "wrestling", "other"]
LIST_FIELDS = ("techniques", "weak_spots", "partners")

st.set_page_config(page_title="BJJ training log", page_icon="🥋", layout="centered")


# ---------------------------------------------------------------------------
# API helpers
# ---------------------------------------------------------------------------

def api(method: str, path: str, **kwargs):
    """Call the backend; show an error and return None on failure."""
    try:
        r = httpx.request(method, f"{API_URL}{path}", timeout=60, **kwargs)
    except httpx.ConnectError:
        st.error(f"Can't reach the API at {API_URL}. Is uvicorn running?")
        return None
    if r.is_error:
        try:
            detail = r.json().get("detail", r.text)
        except ValueError:
            detail = r.text
        st.error(f"{r.status_code}: {detail}")
        return None
    return r.json()


def decode(session: dict) -> dict:
    """The API stores lists as JSON strings; turn them back into lists."""
    s = dict(session)
    for f in LIST_FIELDS:
        if isinstance(s.get(f), str):
            s[f] = json.loads(s[f]) if s[f] else []
    return s


def split_list(text: str) -> list[str]:
    return [x.strip() for x in text.split(",") if x.strip()]


# ---------------------------------------------------------------------------
# UI pieces
# ---------------------------------------------------------------------------

def show_session(s: dict):
    duration = f"{s['duration_min']} min" if s.get("duration_min") else "duration ?"
    st.markdown(f"**{s['session_date']}** · {s['session_type']} · {duration}")
    if s["techniques"]:
        st.markdown("**Techniques:** " + ", ".join(s["techniques"]))
    if s["weak_spots"]:
        st.markdown("**Weak spots:** " + ", ".join(s["weak_spots"]))
    if s["partners"]:
        st.markdown("**Partners:** " + ", ".join(s["partners"]))
    if s.get("notes"):
        st.caption(s["notes"])


def edit_form(s: dict):
    with st.form(key=f"edit-{s['id']}"):
        c1, c2, c3 = st.columns(3)
        d = c1.date_input("Date", value=date.fromisoformat(s["session_date"]))
        duration = c2.number_input("Duration (min)", min_value=0, value=s.get("duration_min"), step=5)
        stype = c3.selectbox(
            "Type",
            SESSION_TYPES,
            index=SESSION_TYPES.index(s["session_type"]) if s["session_type"] in SESSION_TYPES else 3,
        )
        techniques = st.text_input("Techniques (comma-separated)", ", ".join(s["techniques"]))
        weak_spots = st.text_input("Weak spots (comma-separated)", ", ".join(s["weak_spots"]))
        partners = st.text_input("Partners (comma-separated)", ", ".join(s["partners"]))
        notes = st.text_area("Notes", s.get("notes") or "")

        if st.form_submit_button("Save changes"):
            body = {
                "date": d.isoformat(),
                "duration_min": int(duration) if duration else None,
                "session_type": stype,
                "techniques": split_list(techniques),
                "weak_spots": split_list(weak_spots),
                "partners": split_list(partners),
                "notes": notes,
            }
            if api("PUT", f"/sessions/{s['id']}", json=body) is not None:
                st.toast("Session updated")
                st.rerun()


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------

st.title("🥋 BJJ training log")
tab_log, tab_sessions, tab_coach = st.tabs(["Log a session", "Sessions", "Ask the coach"])

with tab_log:
    with st.form("log", clear_on_submit=True):
        text = st.text_area(
            "Describe your session",
            placeholder="Yesterday 90 min nogi, drilled K guard and De La Riva with Emile, felt slow in rolls...",
            height=120,
        )
        submitted = st.form_submit_button("Log it")
    if submitted and text.strip():
        with st.spinner("Parsing with the LLM..."):
            saved = api("POST", "/sessions", json={"text": text})
        if saved:
            st.success(f"Saved as session #{saved['id']}")
            show_session(decode(saved))

with tab_sessions:
    c1, c2 = st.columns(2)
    date_from = c1.date_input("From", value=None)
    date_to = c2.date_input("To", value=None)
    params = {"limit": 100}
    if date_from:
        params["date_from"] = date_from.isoformat()
    if date_to:
        params["date_to"] = date_to.isoformat()

    sessions = api("GET", "/sessions", params=params) or []
    st.caption(f"{len(sessions)} session(s)")
    for raw in sessions:
        s = decode(raw)
        label = f"{s['session_date']} · {s['session_type']} · " + (", ".join(s["techniques"][:3]) or "no techniques")
        with st.expander(label):
            show_session(s)
            if st.toggle("Edit", key=f"toggle-{s['id']}"):
                edit_form(s)
            if st.button("Delete", key=f"del-{s['id']}", type="secondary"):
                if api("DELETE", f"/sessions/{s['id']}") is not None:
                    st.toast("Session deleted")
                    st.rerun()

with tab_coach:
    # Display-only history: each question is sent to /ask on its own (no follow-up context yet).
    if "chat" not in st.session_state:
        st.session_state.chat = []

    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    question = st.chat_input("How many times did I train this month?")
    if question:
        st.session_state.chat.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                result = api("POST", "/ask", json={"question": question})
            answer = result["answer"] if result else "_Something went wrong, see the error above._"
            st.markdown(answer)
        st.session_state.chat.append({"role": "assistant", "content": answer})
