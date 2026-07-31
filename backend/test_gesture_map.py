"""Unit tests for MediaPipe gesture → gloss mapping (no network)."""

from __future__ import annotations

from gesture_geometry import make_template_landmarks
from gesture_map import classify_prediction, map_mediapipe_gesture


def test_mediapipe_map() -> None:
    assert map_mediapipe_gesture("Closed_Fist", 0.9) == ("YES", 0.9)
    assert map_mediapipe_gesture("Open_Palm", 0.88) == ("STOP", 0.88)
    assert map_mediapipe_gesture("Pointing_Up", 0.8) == ("YOU", 0.8)
    assert map_mediapipe_gesture("Thumb_Up", 0.77) == ("WANT", 0.77)
    assert map_mediapipe_gesture("Thumb_Down", 0.8) == ("NO", 0.8)
    assert map_mediapipe_gesture("Victory", 0.85) == ("HELP", 0.85)
    assert map_mediapipe_gesture("ILoveYou", 0.9) == ("THANK_YOU", 0.9)
    assert map_mediapipe_gesture("None", 1.0) is None
    assert map_mediapipe_gesture("Closed_Fist", 0.2) is None
    print("OK mediapipe mapping")


def test_hybrid_prefers_mediapipe() -> None:
    hands = [
        {
            "handedness": "Right",
            "landmarks": make_template_landmarks("WATER"),
        }
    ]
    gestures = [{"handedness": "Right", "name": "Closed_Fist", "score": 0.95}]
    word, conf = classify_prediction(hands, gestures)
    assert word == "YES", word
    assert conf >= 0.9
    print("OK hybrid prefers MediaPipe over landmarks")


def test_geometry_fallback() -> None:
    hands = [
        {
            "handedness": "Right",
            "landmarks": make_template_landmarks("WATER"),
        }
    ]
    word, conf = classify_prediction(hands, [{"name": "None", "score": 0}])
    assert word == "WATER", word
    assert conf >= 0.5
    print("OK geometry fallback for WATER")


def test_empty() -> None:
    word, conf = classify_prediction([], [])
    assert word == "NEUTRAL"
    print("OK empty → NEUTRAL")


if __name__ == "__main__":
    test_mediapipe_map()
    test_hybrid_prefers_mediapipe()
    test_geometry_fallback()
    test_empty()
    print("ALL GESTURE MAP TESTS PASSED")
