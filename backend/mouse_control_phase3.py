import math
import time
from pathlib import Path

import cv2
import mediapipe as mp
import pyautogui
from mediapipe.tasks.python import BaseOptions, vision

MODEL = Path(__file__).with_name("hand_landmarker.task")
MARGIN = 0.2          # frame ke kinare ka hissa jo ignore hoga
SMOOTHING = 0.3       # kam = smooth, zyada = fast
PINCH_ON = 0.25
PINCH_OFF = 0.40
SCROLL_SPEED = 3000   # zyada = tez scroll
SCROLL_DEADZONE = 0.005

pyautogui.PAUSE = 0
screen_w, screen_h = pyautogui.size()

options = vision.HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=str(MODEL)),
    running_mode=vision.RunningMode.VIDEO,
    num_hands=1,
)


def to_screen(value, size):
    scaled = (value - MARGIN) / (1 - 2 * MARGIN)
    return min(max(scaled, 0), 1) * (size - 3) + 1


def finger_up(pts, tip):
    # ungli seedhi ho to uska sira beech wale jod se kalai se zyada door hota hai
    return math.dist(pts[tip], pts[0]) > math.dist(pts[tip - 2], pts[0])


def get_mode(pts):
    index, middle, ring, pinky = (finger_up(pts, t) for t in (8, 12, 16, 20))
    if not (index or middle or ring or pinky):
        return "PAUSE"
    if index and middle and not ring and not pinky:
        return "SCROLL"
    return "MOUSE"


cap = cv2.VideoCapture(0)
if not cap.isOpened():
    raise SystemExit("Camera nahi khula")

cursor = None
scroll_y = None
pinched = {"left": False, "right": False}

with vision.HandLandmarker.create_from_options(options) as detector:
    while True:
        ok, frame = cap.read()
        if not ok:
            break

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = detector.detect_for_video(image, int(time.monotonic() * 1000))
        h, w = frame.shape[:2]
        mode = "NO HAND"

        if result.hand_landmarks:
            hand = result.hand_landmarks[0]
            pts = [(p.x * w, p.y * h) for p in hand]
            mode = get_mode(pts)

            for x, y in pts:
                cv2.circle(frame, (int(x), int(y)), 5, (0, 255, 0), -1)

        if mode == "MOUSE":
            target = (to_screen(hand[5].x, screen_w), to_screen(hand[5].y, screen_h))
            if cursor is None:
                cursor = target
            else:
                cursor = tuple(c + (t - c) * SMOOTHING for c, t in zip(cursor, target))
            pyautogui.moveTo(*cursor)

            palm = math.dist(pts[0], pts[9]) or 1
            for button, tip in (("left", 8), ("right", 12)):
                gap = math.dist(pts[4], pts[tip]) / palm
                if not pinched[button] and gap < PINCH_ON:
                    pyautogui.click(button=button)
                    pinched[button] = True
                elif gap > PINCH_OFF:
                    pinched[button] = False
        else:
            cursor = None

        if mode == "SCROLL":
            y = hand[9].y
            if scroll_y is None:
                scroll_y = y
            elif abs(scroll_y - y) > SCROLL_DEADZONE:
                pyautogui.scroll(int((scroll_y - y) * SCROLL_SPEED))
                scroll_y = y
        else:
            scroll_y = None

        cv2.putText(frame, f"Mode: {mode}", (10, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
        cv2.imshow("Nexora - GestureX (q = band)", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

cap.release()
cv2.destroyAllWindows()