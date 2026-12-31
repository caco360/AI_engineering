from datetime import date

from fastapi import APIRouter, Depends, HTTPException
import sqlite3
from ..schema import SessionEntry, SessionRequest
from ..db.db import get_db
from ..db import queries
from ..services.parser import structure_session
#Routes to read and modify bjj sessions
router = APIRouter(prefix="/sessions", tags=["sessions"])

@router.get("/health")
async def health_check():
    return {"status": "ok"}

@router.post("")
async def add_session(body: SessionRequest, conn: sqlite3.Connection = Depends(get_db)):
    if not body.text.strip():
        raise HTTPException(status_code=422, detail="text must not be empty")
    try:
        entry = structure_session(body)
    except :
        raise HTTPException(status_code=502, detail="Could not parse the session")
    id = queries.save_session(conn,entry,body.text)
    return(queries.get_session(conn,id))

@router.get("/{id}")
async def get_session(id: int, conn:sqlite3.Connection = Depends(get_db)):
    session = queries.get_session(conn,id)
    if session is None:
        raise HTTPException(status_code=404,detail="session not found")
    return(session)

@router.get("")
async def get_sessions( date_from: date | None = None,   # "YYYY-MM-DD"
                        date_to: date | None = None,     # "YYYY-MM-DD"
                        limit: int = 50, 
                        conn: sqlite3.Connection = Depends(get_db)):
    sessions = queries.list_sessions(
            conn,
            date_from=date_from.isoformat() if date_from else None,
            date_to=date_to.isoformat() if date_to else None,
            limit=limit)
    if sessions is None:
        raise HTTPException(status_code=404,detail="session not found")
    return(sessions)

@router.put("/{id}")
def update_session(id: int, entry: SessionEntry, conn: sqlite3.Connection = Depends(get_db)):
    updated = queries.update_session(conn, entry, id)
    if not updated:
        raise HTTPException(status_code=404, detail="session not found")
    return queries.get_session(conn, id)

@router.delete("/{id}")
async def delete_session(
    id: int,
    conn: sqlite3.Connection = Depends(get_db),
):
    deleted = queries.delete_session(conn, id)
    if not deleted:
        raise HTTPException(status_code=404, detail="session not found")
    return {"detail": "session deleted"}