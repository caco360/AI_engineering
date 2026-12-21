from datetime import datetime
from zoneinfo import ZoneInfo

from pydantic import ValidationError

from ..config import OPENAI_API_KEY
from openai import OpenAI
from ..schema import SessionEntry, SessionRequest

client = OpenAI(api_key=OPENAI_API_KEY)

def llm_call(body:SessionRequest)->dict:
    today = datetime.now(ZoneInfo("America/New_York")).strftime("%A, %Y-%m-%d")

    response = client.responses.parse(
            model="gpt-6-luna",
            input=[
                {
                    "role": "system",
                    "content": ("You are a personal assistant for a jiujitsu practitioner, help with summarizing training sessions."
                                f"Today is {today}. Resolve relative dates like 'yesterday' or 'last Monday' against today's date. If the user gives no date, use today's date."
    )},
                {"role": "user", "content": body.text},
            ],
            text_format=SessionEntry
        )
    
    return(response.output_parsed)

class ParseError(Exception):
    pass 

def structure_session(body: SessionRequest)->SessionEntry|None:
    for attempts in range(3):
        try:
            entry = llm_call(body=body)
            return entry
        except ValidationError:
            continue
    raise ParseError("Couldnt validate llm output after 3 tries")

