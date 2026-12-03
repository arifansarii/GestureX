"""MediaPipe se haath ke 21 points nikalna."""
import time
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

# model backend folder me hai, yaani is folder se ek upar
MODEL = Path(__file__).resolve().parent.parent / "hand_landmarker.task"


class HandTracker:
    def __init__(self):
        options = vision.HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(MODEL)),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=1,
        )
        self.detector = vision.HandLandmarker.create_from_options(options)

    def detect(self, frame):
        """Pehle haath ke points deta hai, haath na ho to None."""
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self.detector.detect_for_video(image, int(time.monotonic() * 1000))
        return result.hand_landmarks[0] if result.hand_landmarks else None

    def close(self):
        self.detector.close()
