"""Train classifier from geometry templates (real landmark structure, not random)."""

from __future__ import annotations

import argparse
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from features import build_features
from gesture_geometry import CLASSES, make_template_landmarks

ROOT = Path(__file__).resolve().parent
MODEL_OUT = ROOT / "models" / "classifier.joblib"


def build_dataset(n_per_class: int = 100) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(7)
    xs: list[np.ndarray] = []
    ys: list[str] = []

    for label in CLASSES:
        for i in range(n_per_class):
            handedness = "Right" if i % 3 else "Left"
            # HELP: two hands — fist + open
            if label == "HELP":
                fist = make_template_landmarks("YES", "Right", rng)
                open_h = make_template_landmarks("STOP", "Left", rng)
                hands = [
                    {"handedness": "Right", "landmarks": fist},
                    {"handedness": "Left", "landmarks": open_h},
                ]
            elif label == "NEUTRAL":
                hands = []
                # also some weak poses
                if i % 2:
                    hands = [
                        {
                            "handedness": handedness,
                            "landmarks": make_template_landmarks("NEUTRAL", handedness, rng),
                        }
                    ]
            else:
                hands = [
                    {
                        "handedness": handedness,
                        "landmarks": make_template_landmarks(label, handedness, rng),
                    }
                ]
            xs.append(build_features(hands))
            ys.append(label)

    return np.stack(xs), np.asarray(ys)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=120)
    args = parser.parse_args()

    X, y = build_dataset(args.n)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    clf = Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "rf",
                RandomForestClassifier(
                    n_estimators=200,
                    max_depth=16,
                    random_state=42,
                    n_jobs=-1,
                    class_weight="balanced",
                ),
            ),
        ]
    )
    clf.fit(X_train, y_train)
    acc = float(clf.score(X_test, y_test))
    print(f"Geometry-template holdout accuracy: {acc:.3f}")
    print(f"Classes: {CLASSES}")

    MODEL_OUT.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": clf,
            "classes": CLASSES,
            "mode": "geometry_templates",
        },
        MODEL_OUT,
    )
    print(f"Wrote {MODEL_OUT}")


if __name__ == "__main__":
    main()
