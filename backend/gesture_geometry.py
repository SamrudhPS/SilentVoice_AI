"""Geometry-based static sign classifier from MediaPipe 21-point hands.

This replaces random synthetic clusters with rules over real landmark structure
so live webcam signs map to glosses for the hackathon demo.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# MediaPipe landmark indices
WRIST = 0
THUMB_TIP, INDEX_TIP, MIDDLE_TIP, RING_TIP, PINKY_TIP = 4, 8, 12, 16, 20
THUMB_IP, INDEX_PIP, MIDDLE_PIP, RING_PIP, PINKY_PIP = 3, 6, 10, 14, 18
INDEX_MCP, MIDDLE_MCP, RING_MCP, PINKY_MCP = 5, 9, 13, 17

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


def _pts(landmarks) -> np.ndarray:
    arr = np.asarray(landmarks, dtype=np.float64).reshape(21, 3)
    return arr


def _dist(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.linalg.norm(a - b))


def _finger_extended(pts: np.ndarray, tip: int, pip: int) -> bool:
    """Tip farther from wrist than PIP → roughly extended."""
    return _dist(pts[tip], pts[WRIST]) > _dist(pts[pip], pts[WRIST]) * 1.05


def _finger_curled(pts: np.ndarray, tip: int, mcp: int) -> bool:
    return _dist(pts[tip], pts[WRIST]) < _dist(pts[mcp], pts[WRIST]) * 1.15


@dataclass
class HandShape:
    thumb: bool
    index: bool
    middle: bool
    ring: bool
    pinky: bool
    openness: float
    wrist_y: float


def describe_hand(landmarks) -> HandShape:
    pts = _pts(landmarks)
    thumb = _finger_extended(pts, THUMB_TIP, THUMB_IP)
    index = _finger_extended(pts, INDEX_TIP, INDEX_PIP)
    middle = _finger_extended(pts, MIDDLE_TIP, MIDDLE_PIP)
    ring = _finger_extended(pts, RING_TIP, RING_PIP)
    pinky = _finger_extended(pts, PINKY_TIP, PINKY_PIP)
    tips = [INDEX_TIP, MIDDLE_TIP, RING_TIP, PINKY_TIP]
    openness = float(np.mean([_dist(pts[t], pts[WRIST]) for t in tips]))
    return HandShape(thumb, index, middle, ring, pinky, openness, float(pts[WRIST][1]))


def _score_label(shape: HandShape, label: str) -> float:
    """Return confidence 0..1 for a label given one hand shape."""
    e = [shape.thumb, shape.index, shape.middle, shape.ring, shape.pinky]
    n_ext = sum(e)
    raised = shape.wrist_y < 0.48

    if label == "STOP":
        # Open palm at mid/lower frame (not the "thank you" raise)
        if n_ext >= 4 and not raised:
            return 0.93
        if n_ext >= 4:
            return 0.4
        if n_ext == 3 and not raised:
            return 0.55
        return 0.1

    if label == "YES":
        # Fist — few/no fingers extended
        return 0.9 if n_ext <= 1 else (0.4 if n_ext == 2 else 0.05)

    if label == "YOU":
        # Index point
        if shape.index and not shape.middle and not shape.ring and not shape.pinky:
            return 0.93
        if shape.index and n_ext <= 2:
            return 0.6
        return 0.05

    if label == "I":
        # Pinky up (ASL "I")
        if shape.pinky and not shape.index and not shape.middle and not shape.ring:
            return 0.93
        if shape.pinky and n_ext <= 2:
            return 0.55
        return 0.05

    if label == "WATER":
        # W: index+middle+ring up
        if shape.index and shape.middle and shape.ring and not shape.pinky:
            return 0.92
        if shape.index and shape.middle and shape.ring:
            return 0.7
        return 0.08

    if label == "NO":
        # Thumb + index (+ middle) — pinch / wave family
        if shape.thumb and shape.index and not shape.ring and not shape.pinky:
            return 0.88
        if shape.thumb and shape.index and n_ext <= 3:
            return 0.55
        return 0.08

    if label == "THANK_YOU":
        # Open hand raised toward face/chin
        if n_ext >= 4 and raised:
            return 0.95
        if n_ext >= 3 and shape.wrist_y < 0.55:
            return 0.6
        return 0.1

    if label == "WANT":
        # Claw: bent fingers, medium openness (not fist, not flat open)
        if 0.16 <= shape.openness <= 0.40 and 1 <= n_ext <= 3:
            return 0.9
        if 0.14 <= shape.openness <= 0.42 and n_ext <= 4:
            return 0.55
        return 0.08

    if label == "HELP":
        # Prefer two-hand logic in classify_hands; single-hand weak fist+open mix
        if n_ext <= 1:
            return 0.35
        if n_ext >= 4:
            return 0.35
        return 0.1

    if label == "NEUTRAL":
        return 0.35

    return 0.0


def classify_hands(hands: list[dict]) -> tuple[str, float]:
    """Classify API-shaped hands → (word, confidence)."""
    if not hands:
        return "NEUTRAL", 1.0

    # Two-hand HELP: one fist + one open
    if len(hands) >= 2:
        shapes = [describe_hand(h["landmarks"]) for h in hands[:2]]
        n0 = sum(
            [shapes[0].thumb, shapes[0].index, shapes[0].middle, shapes[0].ring, shapes[0].pinky]
        )
        n1 = sum(
            [shapes[1].thumb, shapes[1].index, shapes[1].middle, shapes[1].ring, shapes[1].pinky]
        )
        if (n0 <= 1 and n1 >= 4) or (n1 <= 1 and n0 >= 4):
            return "HELP", 0.9

    primary = None
    for h in hands:
        if h.get("handedness") == "Right":
            primary = h
            break
    if primary is None:
        primary = hands[0]

    shape = describe_hand(primary["landmarks"])
    n_ext = sum([shape.thumb, shape.index, shape.middle, shape.ring, shape.pinky])
    raised = shape.wrist_y < 0.48

    # Priority rules — most distinctive shapes first
    if (
        shape.index
        and not shape.thumb
        and not shape.middle
        and not shape.ring
        and not shape.pinky
    ):
        return "YOU", 0.93

    if (
        shape.pinky
        and not shape.thumb
        and not shape.index
        and not shape.middle
        and not shape.ring
    ):
        return "I", 0.93

    if shape.index and shape.middle and shape.ring and not shape.pinky:
        return "WATER", 0.92

    # WANT: index+middle claw (ring/pinky curled) — distinct from WATER
    if (
        shape.index
        and shape.middle
        and not shape.ring
        and not shape.pinky
        and not shape.thumb
    ):
        return "WANT", 0.88

    # NO: thumb + index up, ring+pinky down
    if shape.thumb and shape.index and not shape.ring and not shape.pinky:
        return "NO", 0.9

    if n_ext <= 1:
        return "YES", 0.9

    if n_ext >= 4:
        if raised:
            return "THANK_YOU", 0.95
        return "STOP", 0.93

    # Soft claw fallback
    if 0.14 <= shape.openness <= 0.45 and 2 <= n_ext <= 3:
        return "WANT", 0.8

    # Soft fallbacks via score table
    best_label = "NEUTRAL"
    best_score = 0.35
    for label in CLASSES:
        if label in ("NEUTRAL", "HELP"):
            continue
        s = _score_label(shape, label)
        if s > best_score:
            best_score = s
            best_label = label

    if best_score < 0.5:
        return "NEUTRAL", max(0.5, 1.0 - best_score)
    return best_label, float(best_score)


def make_template_landmarks(label: str, handedness: str = "Right", rng=None) -> list[list[float]]:
    """Build a plausible 21-point hand for offline training/bootstrapping."""
    rng = rng or np.random.default_rng(0)
    # Base open hand in normalized image coords
    base = np.array(
        [
            [0.50, 0.70, 0.00],  # wrist
            [0.45, 0.62, 0.02],
            [0.42, 0.55, 0.03],
            [0.40, 0.48, 0.03],
            [0.38, 0.42, 0.02],  # thumb tip
            [0.48, 0.55, 0.01],
            [0.48, 0.45, 0.01],
            [0.48, 0.35, 0.01],
            [0.48, 0.25, 0.01],  # index tip
            [0.52, 0.55, 0.00],
            [0.52, 0.44, 0.00],
            [0.52, 0.33, 0.00],
            [0.52, 0.23, 0.00],  # middle tip
            [0.56, 0.56, -0.01],
            [0.56, 0.46, -0.01],
            [0.56, 0.36, -0.01],
            [0.56, 0.27, -0.01],  # ring tip
            [0.60, 0.58, -0.02],
            [0.60, 0.49, -0.02],
            [0.60, 0.41, -0.02],
            [0.60, 0.33, -0.02],  # pinky tip
        ],
        dtype=np.float64,
    )

    pts = base.copy()

    def curl(tip: int, mcp: int, amount: float = 0.12) -> None:
        pts[tip] = pts[mcp] + (pts[tip] - pts[mcp]) * (1.0 - amount)
        pts[tip][1] += amount * 0.08

    if label == "YES":
        for tip, mcp in [
            (THUMB_TIP, 2),
            (INDEX_TIP, INDEX_MCP),
            (MIDDLE_TIP, MIDDLE_MCP),
            (RING_TIP, RING_MCP),
            (PINKY_TIP, PINKY_MCP),
        ]:
            curl(tip, mcp, 0.85)
    elif label == "YOU":
        for tip, mcp in [
            (MIDDLE_TIP, MIDDLE_MCP),
            (RING_TIP, RING_MCP),
            (PINKY_TIP, PINKY_MCP),
            (THUMB_TIP, 2),
        ]:
            curl(tip, mcp, 0.8)
    elif label == "I":
        for tip, mcp in [
            (INDEX_TIP, INDEX_MCP),
            (MIDDLE_TIP, MIDDLE_MCP),
            (RING_TIP, RING_MCP),
            (THUMB_TIP, 2),
        ]:
            curl(tip, mcp, 0.8)
    elif label == "WATER":
        curl(PINKY_TIP, PINKY_MCP, 0.75)
        curl(THUMB_TIP, 2, 0.5)
    elif label == "NO":
        curl(RING_TIP, RING_MCP, 0.8)
        curl(PINKY_TIP, PINKY_MCP, 0.8)
        curl(MIDDLE_TIP, MIDDLE_MCP, 0.55)
    elif label == "WANT":
        # Index+middle claw; ring/pinky curled (must not look like WATER)
        curl(RING_TIP, RING_MCP, 0.75)
        curl(PINKY_TIP, PINKY_MCP, 0.8)
        curl(THUMB_TIP, 2, 0.75)
        curl(INDEX_TIP, INDEX_MCP, 0.12)
        curl(MIDDLE_TIP, MIDDLE_MCP, 0.12)
    elif label == "THANK_YOU":
        pts[:, 1] -= 0.32  # raise hand toward face
    elif label == "STOP":
        pts[:, 1] += 0.05  # keep mid-frame so it doesn't look raised
        pass  # open
    elif label == "HELP":
        # fist-like for single-hand template
        for tip, mcp in [
            (INDEX_TIP, INDEX_MCP),
            (MIDDLE_TIP, MIDDLE_MCP),
            (RING_TIP, RING_MCP),
            (PINKY_TIP, PINKY_MCP),
        ]:
            curl(tip, mcp, 0.85)
    elif label == "NEUTRAL":
        for tip, mcp in [
            (INDEX_TIP, INDEX_MCP),
            (MIDDLE_TIP, MIDDLE_MCP),
            (RING_TIP, RING_MCP),
            (PINKY_TIP, PINKY_MCP),
        ]:
            curl(tip, mcp, 0.25)

    if handedness == "Left":
        pts[:, 0] = 1.0 - pts[:, 0]

    pts += rng.normal(0, 0.008, size=pts.shape)
    return pts.tolist()
