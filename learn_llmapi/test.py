from openai import OpenAI
from dotenv import load_dotenv
import os
from pydantic import BaseModel

load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

client = OpenAI()

response = client.responses.create(
    model = "gpt-6-luna",
    input=[{"role": "user", "content": "say bubbly bath fast ten times"}],
    stream=True,
)
for event in response:
    if event.type == "response.output_text.delta":
        print(event.delta,end="", flush=True)

