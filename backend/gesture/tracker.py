"""MediaPipe se haath ke 21 points nikalna."""
import time
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

# model backend folder me hai, yaani is folder se ek upar
MODEL = Path(__file__).resolve().parent.parent / "hand_landmarker.task"


class HandTracker:
    def __init__(self, num_hands=1):
        self.num_hands = num_hands
        self.detector = self._create(num_hands)

    @staticmethod
    def _create(num_hands):
        options = vision.HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(MODEL)),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=num_hands,
        )
        return vision.HandLandmarker.create_from_options(options)

    def set_num_hands(self, num_hands):
        """1 ya 2 haath pakadna. Badalne par detector dobara banta hai (thodi der lagti hai)."""
        if num_hands != self.num_hands:
            self.detector.close()
            self.num_hands = num_hands
            self.detector = self._create(num_hands)

    def detect_all(self, frame):
        """Dikhe hue sab haathon ke points ki list (khali list agar koi haath nahi)."""
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self.detector.detect_for_video(image, int(time.monotonic() * 1000))
        return list(result.hand_landmarks)

    def detect(self, frame):
        """Pehle haath ke points deta hai, haath na ho to None."""
        hands = self.detect_all(frame)
        return hands[0] if hands else None

    def close(self):
        self.detector.close()