
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

# Read settings directly from backend/.env
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(env_path, override=True)

api_key = os.getenv("GEMINI_API_KEY", "").strip()
model = os.getenv("LLM_MODEL", "").strip()

# Normalize model ID if a prefix was accidentally added
model = model.removeprefix("gemini/").removeprefix("models/")

if not api_key:
    print("ERROR: GEMINI_API_KEY is missing in backend/.env")
    raise SystemExit(1)

if not model:
    print("ERROR: LLM_MODEL is missing in backend/.env")
    raise SystemExit(1)

url = (
    "https://generativelanguage.googleapis.com/v1beta/"
    f"models/{model}:generateContent"
)

headers = {
    "Content-Type": "application/json",
    "x-goog-api-key": api_key,
}

payload = {
    "contents": [
        {
            "parts": [
                {"text": "Reply with exactly: TripMind API is working"}
            ]
        }
    ]
}

try:
    response = httpx.post(
        url,
        headers=headers,
        json=payload,
        timeout=60,
    )

    print("HTTP Status:", response.status_code)

    if response.is_success:
        data = response.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        print("SUCCESS: Gemini API is responding.")
        print("AI Response:", text)
    else:
        print("API ERROR:")
        print(response.text)

except httpx.TimeoutException:
    print("ERROR: Request timed out. Try again later.")

except httpx.RequestError as error:
    print("CONNECTION ERROR:", str(error))

except (KeyError, IndexError, ValueError):
    print("ERROR: API responded, but the expected text was not found.")
