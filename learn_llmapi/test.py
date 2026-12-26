from dotenv import load_dotenv
from fastapi import FastAPI

from learn_llmapi.routes import sessions, ask
from .services.parser import structure_session
from .schema import SessionRequest
from .db.queries import save_session
from .db.db import get_db, init_db
from fastapi.testclient import TestClient

init_db()

app=FastAPI()

app.include_router(sessions.router)
app.include_router(ask.router)

with TestClient(app) as client:
    response = client.post(
        "/ask",
        json={"question":"which technique did i do the most this year? (for example count different guilliotines as the same they are all guillotines , same for other techinques)" }
    )
    # response = client.post(
    #     "/sessions",
    #     json={"text":"Today i trained kimura from bottom haf guard and soeme choi bars. then i dod a good 5x5minute rounds. i need to get better at controling the arms"}
    # )
    # response = client.get(
    #     "/sessions",
    #     params={"date_to":"2026-12-05"})
    print(response.status_code)
    print(response.json())
    response.raise_for_status()
