import math
import time
from collections import deque
from pathlib import Path

import cv2
import mediapipe as mp
import pyautogui
import pygetwindow as gw
from mediapipe.tasks.python import BaseOptions, vision

MODEL = Path(__file__).with_name("hand_landmarker.task")
MARGIN = 0.2
SMOOTHING = 0.3
PINCH_ON = 0.25
PINCH_OFF = 0.40
SCROLL_SPEED = 3000
SCROLL_DEADZONE = 0.005
HOLD_TIME = 0.5        # media gesture itni der pakadna hai
VOLUME_REPEAT = 0.25
SWIPE_DISTANCE = 0.18  # frame ki chaudai ka hissa
SWIPE_WINDOW = 0.7     # itne second ke andar swipe
SWIPE_COOLDOWN = 1.2
PALM_MEMORY = 0.4      # tez swipe me hatheli kuch der na dikhe to bhi chalega
RETURN_IGNORE = 2.0    # itne second tak ulta swipe (haath wapas laana) ignore
SLIDE_WINDOWS = ("slide show", "slideshow", "powerpoint", "google slides", ".pdf")
TITLE = "Nexora - GestureX (q = band)"

MODES = {ord("1"): "MOUSE", ord("2"): "MEDIA", ord("3"): "PRESENTATION"}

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
    return math.dist(pts[tip], pts[0]) > math.dist(pts[tip - 2], pts[0])


def get_pose(pts):
    up = tuple(finger_up(pts, t) for t in (8, 12, 16, 20))
    poses = {
        (False, False, False, False): "FIST",
        (True, False, False, False): "ONE",
        (True, True, False, False): "TWO",
        (True, True, True, True): "PALM",
    }
    return poses.get(up, "OTHER")


def focus_slideshow():
    """Slideshow window ko saamne laata hai. Safal ho to True."""
    active = (pyautogui.getActiveWindowTitle() or "").lower()
    if any(word in active for word in SLIDE_WINDOWS):
        return True

    windows = gw.getAllWindows()
    for word in SLIDE_WINDOWS:  # pehle slideshow, phir baaki
        for window in windows:
            if word in window.title.lower():
                try:
                    window.activate()
                except gw.PyGetWindowException as error:
                    print("Window select nahi hui:", error)
                    return False
                time.sleep(0.2)
                return True

    print("Slideshow window nahi mili. Pehle presentation kholo.")
    return False


class MouseMode:
    def __init__(self):
        self.cursor = None
        self.scroll_y = None
        self.pinched = {"left": False, "right": False}

    def update(self, hand, pts, pose):
        if pose == "TWO":
            self.cursor = None
            y = hand[9].y
            if self.scroll_y is None:
                self.scroll_y = y
            elif abs(self.scroll_y - y) > SCROLL_DEADZONE:
                pyautogui.scroll(int((self.scroll_y - y) * SCROLL_SPEED))
                self.scroll_y = y
            return

        self.scroll_y = None
        if pose == "FIST":
            self.cursor = None
            return

        target = (to_screen(hand[5].x, screen_w), to_screen(hand[5].y, screen_h))
        if self.cursor is None:
            self.cursor = target
        else:
            self.cursor = tuple(c + (t - c) * SMOOTHING
                                for c, t in zip(self.cursor, target))
        pyautogui.moveTo(*self.cursor)

        palm = math.dist(pts[0], pts[9]) or 1
        for button, tip in (("left", 8), ("right", 12)):
            gap = math.dist(pts[4], pts[tip]) / palm
            if not self.pinched[button] and gap < PINCH_ON:
                pyautogui.click(button=button)
                self.pinched[button] = True
            elif gap > PINCH_OFF:
                self.pinched[button] = False


class MediaMode:
    def __init__(self):
        self.pose = None
        self.since = 0
        self.last = 0
        self.played = False

    def update(self, hand, pts, pose):
        now = time.monotonic()
        if pose != self.pose:
            self.pose, self.since, self.played = pose, now, False
        if now - self.since < HOLD_TIME:
            return

        if pose in ("ONE", "TWO") and now - self.last >= VOLUME_REPEAT:
            pyautogui.press("volumeup" if pose == "ONE" else "volumedown")
            self.last = now
        elif pose == "PALM" and not self.played:
            pyautogui.press("playpause")
            self.played = True


class PresentationMode:
    def __init__(self):
        self.trail = deque()
        self.last = 0
        self.palm_seen = 0
        self.last_key = None

    def update(self, hand, pts, pose):
        now = time.monotonic()
        if pose == "PALM":
            self.palm_seen = now

        # mutthi, cooldown, ya kaafi der se hatheli nahi dikhi to reset
        if (pose == "FIST" or now - self.last < SWIPE_COOLDOWN
                or now - self.palm_seen > PALM_MEMORY):
            self.trail.clear()
            return

        self.trail.append((now, hand[9].x))
        while now - self.trail[0][0] > SWIPE_WINDOW:
            self.trail.popleft()

        moved = hand[9].x - self.trail[0][1]
        if abs(moved) > SWIPE_DISTANCE:
            # haath left le jao = agli slide
            key = "right" if moved < 0 else "left"
            self.trail.clear()
            if key != self.last_key and self.last_key and now - self.last < RETURN_IGNORE:
                return  # ye haath wapas laana hai
            if focus_slideshow():
                pyautogui.press(key)
                print("SWIPE mila:", key, "| window:", pyautogui.getActiveWindowTitle())
            self.last = now
            self.last_key = key


HANDLERS = {"MOUSE": MouseMode, "MEDIA": MediaMode, "PRESENTATION": PresentationMode}


def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise SystemExit("Camera nahi khula")

    mode = "MOUSE"
    handler = HANDLERS[mode]()

    cv2.namedWindow(TITLE)
    cv2.setWindowProperty(TITLE, cv2.WND_PROP_TOPMOST, 1)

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
            pose = "NO HAND"

            if result.hand_landmarks:
                hand = result.hand_landmarks[0]
                pts = [(p.x * w, p.y * h) for p in hand]
                pose = get_pose(pts)
                handler.update(hand, pts, pose)
                for x, y in pts:
                    cv2.circle(frame, (int(x), int(y)), 5, (0, 255, 0), -1)
            elif mode != "PRESENTATION":
                handler = HANDLERS[mode]()  # haath hata to state reset

            cv2.putText(frame, f"{mode} | {pose}", (10, 35),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)
            cv2.imshow(TITLE, frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key in MODES:
                mode = MODES[key]
                handler = HANDLERS[mode]()
                print("Mode:", mode)

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()