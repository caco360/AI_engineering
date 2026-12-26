from pydantic import BaseModel
from datetime import date
from enum import StrEnum

class SessionRequest(BaseModel):
    text: str

class SessionType(StrEnum):
    gi ="gi"
    nogi="nogi"
    wrestling = "wrestling"
    other="other"

class SessionEntry(BaseModel):
    date: date
    duration_min : int | None = None
    session_type : SessionType = SessionType.other
    techniques : list[str] =[]
    weak_spots : list[str]=[]
    partners : list[str]=[]
    notes : str=""

class AskRequest(BaseModel):
    question: str