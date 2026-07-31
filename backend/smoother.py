"""Temporal gloss smoother — emit each held sign exactly once."""

from __future__ import annotations

from collections import Counter


class GlossSmoother:
    """Sliding window majority vote; NEUTRAL re-arms so the next sign can emit."""

    def __init__(
        self,
        window: int = 6,
        majority: int = 4,
        min_confidence: float = 0.55,
    ) -> None:
        self.window = window
        self.majority = majority
        self.min_confidence = min_confidence
        self._buf: list[tuple[str, float]] = []
        self._armed = True
        self._last_emitted: str | None = None

    def reset(self) -> None:
        self._buf.clear()
        self._armed = True
        self._last_emitted = None

    def update(self, word: str, confidence: float) -> dict:
        word = word or "NEUTRAL"
        confidence = float(confidence)

        self._buf.append((word, confidence))
        if len(self._buf) > self.window:
            self._buf.pop(0)

        # Passing through NEUTRAL re-arms so the next held sign can emit once
        if word == "NEUTRAL":
            self._armed = True
            return {
                "word": "NEUTRAL",
                "confidence": confidence,
                "emit": False,
                "stable_word": None,
            }

        if len(self._buf) < self.window:
            return {
                "word": word,
                "confidence": confidence,
                "emit": False,
                "stable_word": None,
            }

        counts = Counter(w for w, _ in self._buf)
        top, n = counts.most_common(1)[0]
        mean_conf = sum(c for w, c in self._buf if w == top) / max(n, 1)

        if (
            self._armed
            and top != "NEUTRAL"
            and n >= self.majority
            and mean_conf >= self.min_confidence
            and top != self._last_emitted
        ):
            self._armed = False
            self._last_emitted = top
            return {
                "word": word,
                "confidence": confidence,
                "emit": True,
                "stable_word": top,
            }

        return {
            "word": word,
            "confidence": confidence,
            "emit": False,
            "stable_word": None,
        }
