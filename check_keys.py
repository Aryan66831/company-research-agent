import os

from dotenv import load_dotenv

load_dotenv()

key = os.getenv("GEMINI_API_KEY")
if not key or key.startswith("your_"):
    print("Gemini key: MISSING or still the placeholder. Fix .env and save it.")
else:
    print(f"Gemini key: found ({len(key)} characters, starts with {key[:2]}...)")

try:
    from ddgs import DDGS

    results = DDGS().text("Infosys company", max_results=3)
    print("Search test: OK, got", len(results), "results")
except Exception as e:
    print("Search test: FAILED ->", type(e).__name__, e)

try:
    from google import genai

    client = genai.Client(api_key=key)
    names = [m.name for m in client.models.list()]
    print("Gemini test: OK, can see", len(names), "models. Some of them:")
    for n in names[:15]:
        print("  ", n)
except Exception as e:
    print("Gemini test: FAILED ->", type(e).__name__, e)