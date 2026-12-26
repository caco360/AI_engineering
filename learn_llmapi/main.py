from fastapi import FastAPI

from .db.db import init_db
from .routes import ask, sessions

init_db()

# raw_text = input("Enter training notes: ").strip()
# if not raw_text:
#     raise ValueError("Training notes cannot be empty.")

app=FastAPI()

app.include_router(sessions.router)
app.include_router(ask.router)
    

