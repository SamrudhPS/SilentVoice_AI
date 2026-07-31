"""Live preview: camera + landmarks + feature vector sanity check."""

from __future__ import annotations

import cv2
from mediapipe.tasks.python.vision import RunningMode

from features import build_features
from hand_mp import bgr_to_mp_image, create_hand_landmarker, results_to_hands


def main() -> None:
    landmarker = create_hand_landmarker(RunningMode.VIDEO, num_hands=2)
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise SystemExit("Could not open camera")

    print("Preview running — press q to quit")
    ts = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv2.flip(frame, 1)
        mp_image = bgr_to_mp_image(frame)
        ts += 33
        result = landmarker.detect_for_video(mp_image, ts)
        hands = results_to_hands(result)
        feat = build_features(hands)
        left_nz = int((feat[:63] != 0).sum())
        right_nz = int((feat[63:] != 0).sum())

        labels = ",".join(h["handedness"] for h in hands) or "none"
        cv2.putText(
            frame,
            f"hands={labels}  Lnz={left_nz} Rnz={right_nz}",
            (12, 32),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 180),
            2,
        )
        cv2.imshow("SignBridge preview", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    landmarker.close()


if __name__ == "__main__":
    main()
