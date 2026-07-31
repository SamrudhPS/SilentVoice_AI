"""Surroundings scene description through Groq vision."""

from __future__ import annotations

from groq_client import describe_image


DESCRIBE_PROMPT = (
    "You are an accessibility assistant for a Deaf or hard-of-hearing user. "
    "Describe this camera view in 1–2 short, clear spoken sentences. "
    "Focus on people, objects, text, hazards, and spatial layout. "
    "Do not mention that you are an AI. Reply with only the description."
)

# The vision model may reason before answering; leave room for both so the
# visible description is never truncated away.
MAX_TOKENS = 700


def describe_scene(image_base64: str) -> dict:
    """Describe a JPEG/PNG camera frame using Groq."""
    return {
        "description": describe_image(
            DESCRIBE_PROMPT,
            image_base64,
            max_tokens=MAX_TOKENS,
        ),
        "provider": "groq",
    }
