from datetime import date

from fastapi import APIRouter, Depends, HTTPException
import sqlite3
from ..schema import SessionRequest
from ..db.db import get_db
from ..db import queries
from ..services.parser import structure_session
#Routes to read and modify bjj sessions
router = APIRouter(prefix="/ask", tags=["ask"])