"""Gloss → natural sentence through Groq."""

from __future__ import annotations

from groq_client import generate_text


def glosses_to_sentence(glosses: list[str]) -> str:
    """Turn sign glosses into a spoken English sentence using Groq."""
    clean = [g for g in (glosses or []) if g and g != "NEUTRAL"]
    if not clean:
        return "No signs yet."

    prompt = (
        "Convert these American Sign Language glosses into one short, "
        "natural English sentence. Reply with only the sentence — no quotes, "
        "no explanation.\n\n"
        f"Glosses: {', '.join(clean)}"
    )

    text = generate_text(
        prompt,
        system=(
            "You are SilentVoice_AI, an accessibility assistant. "
            "Output one clear spoken English sentence."
        ),
        max_tokens=80,
    )
    return " ".join(text.split())
