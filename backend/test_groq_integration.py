"""Offline contract tests for the Groq service wrapper."""

from __future__ import annotations

import warnings
from types import SimpleNamespace
from unittest.mock import patch

import groq_client
warnings.filterwarnings(
    "ignore",
    message="Using `httpx` with `starlette.testclient` is deprecated",
)
from fastapi.testclient import TestClient
from groq_client import GroqAPIError
from server import app


def _response(text: str):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text))]
    )


class FakeCompletions:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return _response("Groq test response.")


def run() -> None:
    completions = FakeCompletions()
    fake_client = SimpleNamespace(
        chat=SimpleNamespace(completions=completions)
    )

    with patch.object(groq_client, "_client", return_value=fake_client):
        text = groq_client.generate_text(
            "Turn I WANT WATER into a sentence.",
            system="Accessibility assistant",
        )
        assert text == "Groq test response."
        assert completions.calls[-1]["model"] == groq_client.TEXT_MODEL

        description = groq_client.describe_image(
            "Describe this image.",
            "data:image/jpeg;base64,YWJj",
        )
        assert description == "Groq test response."
        vision_call = completions.calls[-1]
        assert vision_call["model"] == groq_client.VISION_MODEL
        content = vision_call["messages"][0]["content"]
        assert content[1]["image_url"]["url"].startswith(
            "data:image/jpeg;base64,"
        )

    client = TestClient(app)
    with patch("server.glosses_to_sentence", return_value="I want water."):
        response = client.post(
            "/sentence",
            json={"glosses": ["I", "WANT", "WATER"]},
        )
        assert response.status_code == 200
        assert response.json() == {
            "sentence": "I want water.",
            "provider": "groq",
        }

    with patch(
        "server.describe_scene",
        return_value={"description": "A clear walkway.", "provider": "groq"},
    ):
        response = client.post("/describe", json={"image_base64": "YWJj"})
        assert response.status_code == 200
        assert response.json()["provider"] == "groq"

    with patch(
        "server.glosses_to_sentence",
        side_effect=GroqAPIError("The Groq API key is invalid."),
    ):
        response = client.post("/sentence", json={"glosses": ["HELP"]})
        assert response.status_code == 502
        assert response.json()["detail"]["code"] == "groq_api_error"

    print("GROQ OFFLINE CONTRACT TESTS PASSED")


if __name__ == "__main__":
    run()
