"""Record gesture samples from webcam into data/<label>/*.jsonl"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import cv2
from mediapipe.tasks.python.vision import RunningMode

from features import build_features
from hand_mp import bgr_to_mp_image, create_hand_landmarker, results_to_hands

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


def main() -> None:
    parser = argparse.ArgumentParser(description="Record SignBridge gesture samples")
    parser.add_argument("--label", required=True, help="Class label, e.g. WANT")
    parser.add_argument("--samples", type=int, default=40, help="Frames to save")
    parser.add_argument("--camera", type=int, default=0)
    args = parser.parse_args()

    out_dir = DATA / args.label.upper()
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"session_{int(time.time())}.jsonl"

    landmarker = create_hand_landmarker(RunningMode.VIDEO, num_hands=2)
    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        raise SystemExit("Could not open camera")

    saved = 0
    ts = 0
    print(f"Recording {args.label.upper()} → {out_path}")
    print("Show the sign; press q to quit early")

    while saved < args.samples:
        ok, frame = cap.read()
        if not ok:
            break
        # Mirror for selfie-view (matches frontend training orientation)
        frame = cv2.flip(frame, 1)
        mp_image = bgr_to_mp_image(frame)
        ts += 33
        result = landmarker.detect_for_video(mp_image, ts)
        hands = results_to_hands(result)

        cv2.putText(
            frame,
            f"{args.label.upper()}  {saved}/{args.samples}  hands={len(hands)}",
            (12, 32),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 180),
            2,
        )
        cv2.imshow("SignBridge record", frame)

        if hands:
            feat = build_features(hands).tolist()
            with out_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"label": args.label.upper(), "features": feat}) + "\n")
            saved += 1

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    landmarker.close()
    print(f"Saved {saved} samples")


if __name__ == "__main__":
    main()
