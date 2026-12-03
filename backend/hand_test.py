import time
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

MODEL = Path(__file__).with_name("hand_landmarker.task")

options = vision.HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=str(MODEL)),
    running_mode=vision.RunningMode.VIDEO,
    num_hands=1,
)

cap = cv2.VideoCapture(0)
if not cap.isOpened():
    raise SystemExit("Camera nahi khula")

with vision.HandLandmarker.create_from_options(options) as detector:
    while True:
        ok, frame = cap.read()
        if not ok:
            print("Camera se frame nahi mila")
            break

        frame = cv2.flip(frame, 1)  # mirror view
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = detector.detect_for_video(image, int(time.monotonic() * 1000))

        h, w = frame.shape[:2]
        for hand in result.hand_landmarks:
            for point in hand:
                center = (int(point.x * w), int(point.y * h))
                cv2.circle(frame, center, 5, (0, 255, 0), -1)

        cv2.imshow("Nexora - GestureX (q = band)", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

cap.release()
cv2.destroyAllWindows()