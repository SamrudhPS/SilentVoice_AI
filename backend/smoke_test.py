"""Geometry classifier unit checks + HTTP smoke (server must be up)."""

from __future__ import annotations

import sys
import base64

import numpy as np
import requests

from features import HAND_DIM, build_features, normalize_hand
from gesture_geometry import classify_hands, make_template_landmarks
from gesture_map import classify_prediction

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"


def solid_png(size: int = 64) -> str:
    """Base64 PNG for the /describe check.

    Groq's vision model rejects images smaller than 2px per side, so build a
    real frame-sized image here (stdlib only, no Pillow requirement).
    """
    import struct
    import zlib

    row = b"\x00" + bytes([40, 90, 150] * size)

    def chunk(tag: bytes, data: bytes) -> bytes:
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(row * size))
        + chunk(b"IEND", b"")
    )
    return base64.b64encode(png).decode()


def fake_landmarks(seed: float = 0.2) -> list[list[float]]:
    rng = np.random.default_rng(int(seed * 1000))
    pts = rng.normal(loc=seed, scale=0.05, size=(21, 3))
    pts[0] = [0.5, 0.5, 0.0]
    return pts.tolist()


def test_features() -> None:
    right_only = [{"handedness": "Right", "landmarks": fake_landmarks(0.3)}]
    left_only = [{"handedness": "Left", "landmarks": fake_landmarks(0.4)}]
    fr = build_features(right_only)
    fl = build_features(left_only)
    assert fr.shape == (126,)
    assert np.allclose(fr[:HAND_DIM], 0), "Right-only must zero Left slot"
    assert not np.allclose(fr[HAND_DIM:], 0), "Right-only must fill Right slot"
    assert not np.allclose(fl[:HAND_DIM], 0), "Left-only must fill Left slot"
    assert np.allclose(fl[HAND_DIM:], 0), "Left-only must zero Right slot"
    n = normalize_hand(fake_landmarks())
    assert n.shape == (63,)
    print("OK features.py handedness slots")


def test_geometry() -> None:
    cases = {
        "STOP": make_template_landmarks("STOP"),
        "YES": make_template_landmarks("YES"),
        "YOU": make_template_landmarks("YOU"),
        "I": make_template_landmarks("I"),
        "WATER": make_template_landmarks("WATER"),
    }
    for label, lm in cases.items():
        word, conf = classify_hands([{"handedness": "Right", "landmarks": lm}])
        assert word == label, f"expected {label}, got {word} ({conf})"
        assert conf >= 0.5
        print(f"OK geometry {label} conf={conf:.2f}")

    help_word, help_conf = classify_hands(
        [
            {"handedness": "Right", "landmarks": make_template_landmarks("YES")},
            {"handedness": "Left", "landmarks": make_template_landmarks("STOP")},
        ]
    )
    assert help_word == "HELP", help_word
    print(f"OK geometry HELP conf={help_conf:.2f}")


def test_http() -> None:
    r = requests.get(f"{BASE}/health", timeout=5)
    r.raise_for_status()
    health = r.json()
    assert health["status"] == "ok"
    assert health["model_loaded"] is True
    assert isinstance(health["classes"], list) and len(health["classes"]) >= 4
    assert health["ai"]["provider"] == "groq"
    assert "mediapipe" in str(health.get("classifier", "")).lower()
    print("OK GET /health", health)

    r = requests.post(f"{BASE}/predict", json={"hands": []}, timeout=5)
    r.raise_for_status()
    empty = r.json()
    assert empty["word"] == "NEUTRAL"
    assert empty["emit"] is False
    print("OK POST /predict empty hands -> NEUTRAL")

    r = requests.post(f"{BASE}/predict/reset", timeout=5)
    r.raise_for_status()
    print("OK POST /predict/reset")

    # Pretrained MediaPipe gesture path
    mp_payload = {
        "hands": [
            {
                "handedness": "Right",
                "landmarks": make_template_landmarks("YES"),
            }
        ],
        "gestures": [
            {"handedness": "Right", "name": "Closed_Fist", "score": 0.94},
        ],
    }
    requests.post(f"{BASE}/predict/reset", timeout=5)
    emitted = None
    last = None
    for _ in range(8):
        r = requests.post(f"{BASE}/predict", json=mp_payload, timeout=5)
        r.raise_for_status()
        last = r.json()
        assert "word" in last and "confidence" in last
        if last.get("emit"):
            emitted = last["stable_word"]
    assert last["word"] == "YES", last
    assert emitted == "YES"
    print("OK POST /predict MediaPipe Closed_Fist → YES", last)

    # Landmark fallback (WATER) when gesture is None
    geo_payload = {
        "hands": [
            {
                "handedness": "Right",
                "landmarks": make_template_landmarks("WATER"),
            }
        ],
        "gestures": [{"handedness": "Right", "name": "None", "score": 0.0}],
    }
    requests.post(f"{BASE}/predict/reset", timeout=5)
    word, _ = classify_prediction(geo_payload["hands"], geo_payload["gestures"])
    assert word == "WATER", word
    for _ in range(8):
        r = requests.post(f"{BASE}/predict", json=geo_payload, timeout=5)
        r.raise_for_status()
        last = r.json()
    assert last["word"] == "WATER", last
    print("OK POST /predict landmark WATER fallback", last)

    r = requests.post(
        f"{BASE}/sentence",
        json={"glosses": ["I", "WANT", "WATER"]},
        timeout=15,
    )
    if health["ai"]["configured"]:
        r.raise_for_status()
        sent = r.json()
        assert sent["provider"] == "groq"
        assert sent["sentence"]
        print("OK POST /sentence via Groq", sent)
    else:
        assert r.status_code == 503, r.text
        assert r.json()["detail"]["code"] == "groq_not_configured"
        print("OK POST /sentence missing-key error")

    r = requests.post(
        f"{BASE}/describe",
        json={"image_base64": f"data:image/png;base64,{solid_png()}"},
        timeout=90,
    )
    if health["ai"]["configured"]:
        r.raise_for_status()
        desc = r.json()
        assert desc["provider"] == "groq"
        assert desc["description"]
        # Reasoning models must never leak their chain-of-thought to captions/TTS
        assert "<think>" not in desc["description"].lower(), desc["description"]
        print("OK POST /describe via Groq", desc["description"][:120])
    else:
        assert r.status_code == 503, r.text
        assert r.json()["detail"]["code"] == "groq_not_configured"
        print("OK POST /describe missing-key error")


if __name__ == "__main__":
    test_features()
    test_geometry()
    test_http()
    print("ALL SMOKE TESTS PASSED")
