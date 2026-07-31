"""Map MediaPipe GestureRecognizer labels → SignBridge glosses.

Primary path: Google's pretrained gesture_recognizer.task
Fallback: landmark geometry for signs the stock model does not cover (I, WATER).
"""

from __future__ import annotations

from gesture_geometry import classify_hands

# Official MediaPipe gesture labels → demo vocabulary
MEDIAPIPE_TO_GLOSS = {
    "Closed_Fist": "YES",
    "Open_Palm": "STOP",
    "Pointing_Up": "YOU",
    "Thumb_Up": "WANT",
    "Thumb_Down": "NO",
    "Victory": "HELP",
    "ILoveYou": "THANK_YOU",
    "None": "NEUTRAL",
}

# Gloss list exposed by /health for the UI
CLASSES = [
    "I",
    "WANT",
    "WATER",
    "HELP",
    "YES",
    "NO",
    "THANK_YOU",
    "STOP",
    "YOU",
    "NEUTRAL",
]

# Minimum MediaPipe score to trust the pretrained label
MIN_MP_SCORE = 0.55


def map_mediapipe_gesture(name: str | None, score: float = 0.0) -> tuple[str, float] | None:
    if not name or name == "None":
        return None
    gloss = MEDIAPIPE_TO_GLOSS.get(name)
    if not gloss or gloss == "NEUTRAL":
        return None
    if float(score) < MIN_MP_SCORE:
        return None
    return gloss, float(score)


def classify_prediction(
    hands: list[dict],
    gestures: list[dict] | None = None,
) -> tuple[str, float]:
    """Hybrid: pretrained MediaPipe gesture first, then landmark fallback."""
    if not hands:
        return "NEUTRAL", 1.0

    # Prefer strongest MediaPipe gesture across hands
    best_mp: tuple[str, float] | None = None
    for g in gestures or []:
        mapped = map_mediapipe_gesture(g.get("name"), float(g.get("score") or 0))
        if mapped is None:
            continue
        if best_mp is None or mapped[1] > best_mp[1]:
            best_mp = mapped

    if best_mp is not None:
        return best_mp

    # Landmark geometry covers I / WATER / raised THANK_YOU / two-hand HELP, etc.
    return classify_hands(hands)
