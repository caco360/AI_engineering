from ..config import OPENAI_API_KEY
from openai import OpenAI
from ..schema import SessionEntry

client = OpenAI(api_key=OPENAI_API_KEY)
input = "Today I trained no gi. we practiced very chill drills double unders, and some butterfly moves. During roles I felt a bit slow but Im practicing new positions like k guard and delariva."
response = client.responses.parse(
    model="gpt-6-luna",
    input=[
        {
            "role": "system",
            "content": "You are a personal assistant for a jiujitsu practitioner, help with summarizing training sessions.",
        },
        {"role": "user", "content": input},
    ],
    text_format=SessionEntry
)

print(response.output_parsed)