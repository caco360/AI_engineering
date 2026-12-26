import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from ..db.db import get_db
from ..schema import AskRequest
from ..services.coach import CoachError, ask_coach

# Route to ask the coach LLM questions about logged bjj sessions
router = APIRouter(prefix="/ask", tags=["ask"])


@router.post("")
def ask(body: AskRequest, conn: sqlite3.Connection = Depends(get_db)):
    if not body.question.strip():
        raise HTTPException(status_code=422, detail="question must not be empty")
    try:
        answer = ask_coach(conn, body.question)
    except CoachError as e:
        raise HTTPException(status_code=502, detail=str(e))
    return {"answer": answer}
