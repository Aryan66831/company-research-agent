"""One place that talks to Gemini. Every other file calls ask_llm()."""
import json
import os
import re

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

_client = None
_model = None


def _get_client():
    global _client
    if _client is None:
        key = os.getenv("GEMINI_API_KEY")
        if not key or key.startswith("your_"):
            raise RuntimeError("GEMINI_API_KEY is missing in .env")
        _client = genai.Client(api_key=key)
    return _client


def get_model() -> str:
    """Use GEMINI_MODEL from .env if set, otherwise pick a cheap 'flash' model."""
    global _model
    if _model:
        return _model
    env_model = os.getenv("GEMINI_MODEL")
    if env_model:
        _model = env_model
        return _model
    names = []
    for m in _get_client().models.list():
        actions = getattr(m, "supported_actions", None) or ["generateContent"]
        if "generateContent" in actions:
            names.append(m.name)
    bad = ("image", "tts", "live", "audio", "embedding", "lite", "preview")
    flash = [n for n in names if "flash" in n and not any(b in n for b in bad)]
    _model = min(flash, key=len) if flash else names[0]
    return _model


def ask_llm(prompt: str, system: str | None = None, json_mode: bool = False) -> dict:
    """Return {'text': ..., 'input_tokens': ..., 'output_tokens': ...}."""
    config = types.GenerateContentConfig(
        system_instruction=system,
        temperature=0,
        response_mime_type="application/json" if json_mode else None,
    )
    resp = _get_client().models.generate_content(model=get_model(), contents=prompt, config=config)
    usage = resp.usage_metadata
    return {
        "text": resp.text or "",
        "input_tokens": getattr(usage, "prompt_token_count", 0) or 0,
        "output_tokens": getattr(usage, "candidates_token_count", 0) or 0,
    }


def parse_json(text: str):
    """Parse JSON from a model reply, even if it wrapped it in ```json fences."""
    cleaned = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    return json.loads(cleaned)