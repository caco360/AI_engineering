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
    response = client.delete(
        "/sessions/2",
    )
    # response = client.get(
    #     "/sessions",
    #     params={"date_to":"2026-12-05"})
    print(response.status_code)
    print(response.json())
    response.raise_for_status()
