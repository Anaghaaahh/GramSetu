import os
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

MODEL = "gemini-3.5-flash-lite" # use a current Flash model name from AI Studio if this errors
resp = client.models.generate_content(model=MODEL, contents="Say hello in Marathi")
print(resp.text)