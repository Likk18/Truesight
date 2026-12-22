"""Shared Groq API helper with 429 circuit breaker and automatic Gemini fallback."""
import json
import logging
import os
import time
from functools import lru_cache
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
logger = logging.getLogger(__name__)

_groq_cooldown_until: float = 0.0


@lru_cache(maxsize=1)
def get_groq_client():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set. Add it to your .env file.")
    return Groq(api_key=api_key)


GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")


def _gemini_fallback_json(prompt: str) -> dict:
    from google import genai
    from google.genai import types

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Neither Groq nor GEMINI_API_KEY is available.")
    model = os.getenv("GEMINI_TEXT_MODEL", "gemini-3.5-flash-lite")
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    text = (response.text or "").strip()
    if not text:
        raise RuntimeError("Gemini fallback returned an empty response.")
    return json.loads(text)


def groq_chat_json(prompt):
    global _groq_cooldown_until

    now = time.monotonic()
    if now < _groq_cooldown_until:
        return _gemini_fallback_json(prompt)

    try:
        response = get_groq_client().chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "Return only valid JSON. Ground every conclusion in the provided evidence. Do not invent facts.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content
        if not content:
            raise RuntimeError("Groq returned an empty response.")
        return json.loads(content)
    except Exception as exc:
        err_text = str(exc)
        if "429" in err_text or "rate_limit" in err_text.lower():
            # Longer cooldown for daily limits (RPD), shorter for per-minute limits
            cooldown = 900.0 if ("RPD" in err_text or "per day" in err_text.lower()) else 60.0
            _groq_cooldown_until = time.monotonic() + cooldown
            logger.warning("Groq rate-limited; routing to Gemini for %.0fs.", cooldown)
        else:
            logger.warning("Groq evidence call failed (%s); falling back to Gemini.", exc)
        return _gemini_fallback_json(prompt)
