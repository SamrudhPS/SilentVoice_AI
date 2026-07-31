"""Official Groq SDK client; the project's only generative-AI provider."""

from __future__ import annotations

import os
import re
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env", override=False)

TEXT_MODEL = os.getenv("GROQ_TEXT_MODEL", "llama-3.3-70b-versatile")
VISION_MODEL = os.getenv("GROQ_VISION_MODEL", "qwen/qwen3.6-27b")


class GroqConfigError(RuntimeError):
    """Groq is not configured locally."""


class GroqAPIError(RuntimeError):
    """Groq rejected or could not complete a request."""


def get_api_key() -> str:
    key = (os.getenv("GROQ_API_KEY") or "").strip()
    if not key or key in {"your_groq_api_key_here", "REPLACE_ME"}:
        raise GroqConfigError(
            "GROQ_API_KEY is missing. Paste it into backend/.env after "
            "GROQ_API_KEY= and restart the backend."
        )
    return key


def is_configured() -> bool:
    try:
        get_api_key()
        return True
    except GroqConfigError:
        return False


def _client():
    from groq import Groq

    return Groq(api_key=get_api_key(), timeout=60.0)


# Reasoning models (e.g. Qwen) wrap their chain-of-thought in <think> tags that
# must never reach the caption bar or text-to-speech output.
_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_THINK_OPEN = re.compile(r"<think>.*\Z", re.DOTALL | re.IGNORECASE)


def _visible_answer(text: str) -> str:
    """Return only the user-facing part of a model reply."""
    cleaned = _THINK_BLOCK.sub("", text or "")
    # An unterminated tag means the answer was cut off mid-reasoning.
    cleaned = _THINK_OPEN.sub("", cleaned)
    return cleaned.strip().strip('"')


def _api_error(exc: Exception) -> GroqAPIError:
    message = str(exc)
    lowered = message.lower()
    if "401" in message or "unauthorized" in lowered or "invalid api key" in lowered:
        return GroqAPIError(
            "The Groq API key is invalid or unauthorized. Check GROQ_API_KEY "
            "in backend/.env."
        )
    if "429" in message or "rate limit" in lowered:
        return GroqAPIError("Groq rate limit exceeded. Please try again shortly.")
    return GroqAPIError(f"Groq API request failed: {message}")


def generate_text(
    prompt: str,
    *,
    system: str,
    max_tokens: int = 120,
) -> str:
    try:
        response = _client().chat.completions.create(
            model=TEXT_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_completion_tokens=max_tokens,
        )
    except GroqConfigError:
        raise
    except Exception as exc:
        raise _api_error(exc) from exc

    text = _visible_answer(response.choices[0].message.content or "")
    if not text:
        raise GroqAPIError("Groq returned an empty text response.")
    return text


def describe_image(
    prompt: str,
    image_base64: str,
    *,
    max_tokens: int = 700,
) -> str:
    raw = (image_base64 or "").strip()
    if not raw:
        raise GroqAPIError("No image was supplied for description.")

    mime = "image/jpeg"
    if raw.startswith("data:") and "," in raw:
        header, raw = raw.split(",", 1)
        if "png" in header:
            mime = "image/png"

    try:
        response = _client().chat.completions.create(
            model=VISION_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime};base64,{raw}",
                            },
                        },
                    ],
                }
            ],
            temperature=0.2,
            max_completion_tokens=max_tokens,
        )
    except GroqConfigError:
        raise
    except Exception as exc:
        raise _api_error(exc) from exc

    text = _visible_answer(response.choices[0].message.content or "")
    if not text:
        raise GroqAPIError("Groq returned an empty image description.")
    return text


def status() -> dict:
    return {
        "provider": "groq",
        "configured": is_configured(),
        "text_model": TEXT_MODEL,
        "vision_model": VISION_MODEL,
    }
