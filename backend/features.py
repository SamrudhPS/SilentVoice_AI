"""Hand landmark feature engineering for SignBridge."""

from __future__ import annotations

import numpy as np

FEATURE_DIM = 126  # 63 per hand × 2 anatomical slots
LANDMARKS_PER_HAND = 21
COORDS = 3
HAND_DIM = LANDMARKS_PER_HAND * COORDS  # 63


def normalize_hand(landmarks) -> np.ndarray:
    """Translation + scale invariant 63-vector from 21 MediaPipe landmarks.

    Subtract wrist (landmark 0), divide by max distance from wrist.
    """
    pts = np.asarray(landmarks, dtype=np.float64)
    if pts.shape != (LANDMARKS_PER_HAND, COORDS):
        pts = pts.reshape(LANDMARKS_PER_HAND, COORDS)

    wrist = pts[0]
    centered = pts - wrist
    scale = float(np.linalg.norm(centered, axis=1).max())
    if scale < 1e-8:
        return centered.reshape(-1)
    return (centered / scale).reshape(-1)


def build_features(hands: list[dict]) -> np.ndarray:
    """Fixed anatomical slots: Left -> [0:63], Right -> [63:126].

    A lone Right hand MUST leave [0:63] zero; a lone Left leaves [63:126] zero.
    """
    left = np.zeros(HAND_DIM, dtype=np.float64)
    right = np.zeros(HAND_DIM, dtype=np.float64)

    for hand in hands or []:
        label = hand.get("handedness")
        landmarks = hand.get("landmarks")
        if landmarks is None or label not in ("Left", "Right"):
            continue
        feat = normalize_hand(landmarks)
        if label == "Left":
            left = feat
        else:
            right = feat

    return np.concatenate([left, right])
