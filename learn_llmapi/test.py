from dotenv import load_dotenv
from fastapi import FastAPI

from learn_llmapi.routes import sessions
from .services.parser import structure_session
from .schema import SessionRequest
from .db.queries import save_session
from .db.db import get_db, init_db
from fastapi.testclient import TestClient

init_db()

app=FastAPI()

app.include_router(sessions.router)

with TestClient(app) as client:
    response = client.post(
        "/sessions",
        json={"text": "yerterday We worked on recovering from a passed guard(double leg, duck under..) then we did 6 5minutes rolls. my elbow was hurting less. last workout before chritsmas"},
    )
    # response = client.get(
    #     "/sessions",
    #     params={"date_to":"2026-12-05"})
    print(response.status_code)
    print(response.json())
    response.raise_for_status()
