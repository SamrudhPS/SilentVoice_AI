"""Shared MediaPipe Tasks HandLandmarker helpers (IMAGE / VIDEO)."""

from __future__ import annotations

from pathlib import Path

import mediapipe as mp
from mediapipe.tasks.python.core.base_options import BaseOptions
from mediapipe.tasks.python.vision import HandLandmarker, HandLandmarkerOptions, RunningMode

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "models" / "hand_landmarker.task"


def create_hand_landmarker(running_mode: RunningMode, num_hands: int = 2) -> HandLandmarker:
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(
            f"Missing {MODEL_PATH}. Download hand_landmarker.task into models/."
        )
    options = HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(MODEL_PATH)),
        running_mode=running_mode,
        num_hands=num_hands,
        min_hand_detection_confidence=0.6,
    )
    return HandLandmarker.create_from_options(options)


def bgr_to_mp_image(bgr_frame):
    """OpenCV BGR ndarray → mediapipe Image (SRGB)."""
    import cv2

    rgb = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB)
    return mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)


def results_to_hands(result) -> list[dict]:
    """Convert Tasks result to API-shaped hands list."""
    hands: list[dict] = []
    if not result.hand_landmarks:
        return hands

    for i, landmarks in enumerate(result.hand_landmarks):
        category = "Unknown"
        if result.handedness and i < len(result.handedness) and result.handedness[i]:
            category = result.handedness[i][0].category_name
        hands.append(
            {
                "handedness": category,
                "landmarks": [[lm.x, lm.y, lm.z] for lm in landmarks],
            }
        )
    return hands
