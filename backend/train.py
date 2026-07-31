"""Train gesture classifier — real data/ samples or synthetic placeholder."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from features import FEATURE_DIM, HAND_DIM

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
MODEL_OUT = ROOT / "models" / "classifier.joblib"

# Placeholder classes until real recordings exist
SYNTH_CLASSES = ["I", "NEUTRAL", "WANT", "WATER"]


def load_recorded() -> tuple[np.ndarray, np.ndarray] | None:
    xs: list[list[float]] = []
    ys: list[str] = []
    if not DATA.is_dir():
        return None
    for path in DATA.rglob("*.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            feat = row.get("features")
            label = row.get("label")
            if feat and label and len(feat) == FEATURE_DIM:
                xs.append(feat)
                ys.append(label)
    if not xs:
        return None
    return np.asarray(xs, dtype=np.float64), np.asarray(ys)


def make_synthetic(n_per_class: int = 80) -> tuple[np.ndarray, np.ndarray]:
    """Distinct fake clusters in Left/Right slots so the pipeline can boot."""
    rng = np.random.default_rng(42)
    xs: list[np.ndarray] = []
    ys: list[str] = []

    # Each class gets a unique offset pattern in the feature space
    centers = {
        "I": (0.4, 0.0),       # primarily left-slot energy
        "NEUTRAL": (0.0, 0.0),
        "WANT": (0.0, 0.45),   # primarily right-slot
        "WATER": (0.35, 0.35), # both
    }

    for label, (left_amp, right_amp) in centers.items():
        for _ in range(n_per_class):
            vec = np.zeros(FEATURE_DIM, dtype=np.float64)
            if left_amp > 0:
                vec[:HAND_DIM] = left_amp + 0.05 * rng.standard_normal(HAND_DIM)
            if right_amp > 0:
                vec[HAND_DIM:] = right_amp + 0.05 * rng.standard_normal(HAND_DIM)
            if label == "NEUTRAL":
                vec += 0.01 * rng.standard_normal(FEATURE_DIM)
            xs.append(vec)
            ys.append(label)

    return np.stack(xs), np.asarray(ys)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--synthetic",
        action="store_true",
        help="Force synthetic placeholder dataset",
    )
    args = parser.parse_args()

    loaded = None if args.synthetic else load_recorded()
    if loaded is None:
        print("No recorded data found — generating synthetic placeholder dataset")
        X, y = make_synthetic()
        classes = SYNTH_CLASSES
    else:
        X, y = loaded
        classes = sorted(set(y.tolist()))
        print(f"Loaded {len(X)} recorded samples across {classes}")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    clf = Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "rf",
                RandomForestClassifier(
                    n_estimators=120,
                    max_depth=12,
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    clf.fit(X_train, y_train)
    acc = float(clf.score(X_test, y_test))
    print(f"Holdout accuracy: {acc:.3f}")

    MODEL_OUT.parent.mkdir(parents=True, exist_ok=True)
    payload = {"model": clf, "classes": classes}
    joblib.dump(payload, MODEL_OUT)
    print(f"Wrote {MODEL_OUT}")


if __name__ == "__main__":
    main()
