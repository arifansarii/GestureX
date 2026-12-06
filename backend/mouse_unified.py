import math
import time
from collections import deque
from pathlib import Path

import cv2
import mediapipe as mp
import pyautogui
from mediapipe.tasks.python import BaseOptions, vision

# ---------------------------------------------------------------------------
# UNIFIED MODE - mode badalne (1/2/3) ki zaroorat nahi
#
#   Cursor move     : khula haath (4 ungliyan khuli, thumb kuch bhi)
#   Slide next/prev : presentation window saamne ho to khula haath left/right
#                     ghumao (tab cursor freeze rehta hai, baaki jagah nahi)
#   Left click      : thumb + index pinch   (baaki 3 ungliyan khuli)
#   Right click     : thumb + middle pinch  (index, ring, pinky khuli)
#   Scroll          : index + middle khuli aur CHIPKI hui, haath upar/neeche
#   Volume up       : sirf index khuli
#   Volume down     : index + middle khuli aur ALAG (V shape)
#   Play/Pause      : mutthi (fist), FIST_HOLD second hold
#
#   Key: q = band
# ---------------------------------------------------------------------------

MODEL = Path(__file__).with_name("hand_landmarker.task")
MARGIN = 0.2
SMOOTHING = 0.3
PINCH_ON = 0.25
PINCH_OFF = 0.40
SCROLL_SPEED = 3000
SCROLL_DEADZONE = 0.005
FIST_HOLD = 0.5        # play/pause ke liye mutthi itni der pakadni hai
VOLUME_HOLD = 0.3      # volume pose itni der pakadna hai
VOLUME_REPEAT = 0.25
TITLE = "Nexora - GestureX (q = band)"

# --- slide swipe: sirf tab jab saamne wali (foreground) window presentation ki ho ---
# Title mein inme se koi shabd ho to slideshow mana jayega. "powerpoint" edit mode
# ki window par bhi lagta hai; sirf slideshow chahiye to use hata do.
SLIDE_WINDOWS = ("slide show", "slideshow", "powerpoint", "google slides", ".pdf")
SLIDE_POLL = 0.5       # window title itne second mein ek baar check hota hai
SWIPE_DISTANCE = 0.18  # frame ki chaudai ka hissa
AXIS_RATIO = 2.0       # swipe seedhi left/right ho, tirchi swipe ignore
SWIPE_WINDOW = 0.7     # itne second ke andar swipe
SWIPE_COOLDOWN = 1.2
PALM_MEMORY = 0.4      # tez swipe me hatheli kuch der na dikhe to bhi chalega
RETURN_IGNORE = 2.0    # itne second tak ulta swipe (haath wapas laana) ignore

# --- naye thresholds (haath ke size se normalized) ---
TOGETHER_ON = 0.28     # index-middle tip gap isse kam = chipki hui
TOGETHER_OFF = 0.38    # isse zyada = alag (hysteresis, flicker rokta hai)
STABLE_FRAMES = 3      # pose itne frame same rahe tabhi action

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


def slideshow_in_front():
    """Saamne wali window presentation ki hai to True."""
    try:
        title = (pyautogui.getActiveWindowTitle() or "").lower()
    except Exception:
        return False
    return any(word in title for word in SLIDE_WINDOWS)


class UnifiedMode:
    def __init__(self):
        # slide swipe state (haath hatne par bhi bacha rehta hai)
        self.slides = False
        self.slides_checked = float("-inf")
        self.trail = deque()
        self.last = float("-inf")
        self.last_dir = None
        self.palm_seen = float("-inf")
        self.event = ""
        self.event_time = 0
        self.debug = ""
        self.reset_hand()

    def reset_hand(self):
        """Haath hatne par saari state reset."""
        self.cursor = None
        self.cursor_hist = deque(maxlen=6)
        self.scroll_y = None
        self.pinched = {"left": False, "right": False}
        self.clicked = None
        self.together = False
        self.cand = None
        self.count = 0
        self.stable = "NO HAND"
        self.since = 0
        self.last_vol = float("-inf")
        self.played = False

    def say(self, text):
        self.event, self.event_time = text, time.monotonic()
        print(text)

    # ---------------- pose pehchaan ----------------
    def classify(self, pts):
        palm = math.dist(pts[0], pts[9]) or 1
        up = tuple(finger_up(pts, t) for t in (8, 12, 16, 20))
        gap_i = math.dist(pts[4], pts[8]) / palm
        gap_m = math.dist(pts[4], pts[12]) / palm
        tip_gap = math.dist(pts[8], pts[12]) / palm

        # pinch pehle check hota hai (hysteresis ke saath), phir baaki poses
        self.clicked = None
        checks = (
            ("left", up[1] and up[2] and up[3], gap_i),
            ("right", up[0] and up[2] and up[3], gap_m),
        )
        for button, others_up, gap in checks:
            if self.pinched[button]:
                if not others_up or gap > PINCH_OFF:
                    self.pinched[button] = False
            elif (others_up and gap < PINCH_ON
                  and not any(self.pinched.values())):
                self.pinched[button] = True
                self.clicked = button

        self.debug = f"tipgap {tip_gap:.2f} | pinch {gap_i:.2f}/{gap_m:.2f}"

        if self.pinched["left"]:
            return "PINCH_L"
        if self.pinched["right"]:
            return "PINCH_R"

        count = sum(up)
        if count == 4:
            return "OPEN"
        if count == 0:
            return "FIST"
        if up == (True, False, False, False):
            return "VOLUME_UP"
        if up == (True, True, False, False):
            if self.together:
                if tip_gap > TOGETHER_OFF:
                    self.together = False
            elif tip_gap < TOGETHER_ON:
                self.together = True
            return "SCROLL" if self.together else "VOLUME_DOWN"
        return "OTHER"

    # ---------------- main update ----------------
    def update(self, hand, pts):
        now = time.monotonic()
        raw = self.classify(pts)
        clicked, self.clicked = self.clicked, None

        # stability filter: pose kuch frame same rahe tabhi maano
        if raw == self.cand:
            self.count += 1
        else:
            self.cand, self.count = raw, 1
        pinch = raw in ("PINCH_L", "PINCH_R")
        if (pinch or self.count >= STABLE_FRAMES) and raw != self.stable:
            print(f"POSE {self.stable} -> {raw} | {self.debug}")
            self.stable = raw
            self.since = now
            self.played = False
            self.scroll_y = None
            if raw != "OPEN" and not pinch:
                self.cursor = None

        # presentation saamne ho to swipe chalu, aur tab cursor freeze
        if now - self.slides_checked >= SLIDE_POLL:
            self.slides_checked = now
            self.slides = slideshow_in_front()
        if self.slides:
            self.track_swipe(hand, raw, now)
        else:
            self.trail.clear()

        pose = self.stable
        if clicked:
            # pinch shuru hone se pehle wali jagah par click, cursor khisakta nahi
            if self.cursor_hist:
                pyautogui.moveTo(*self.cursor_hist[0])
            pyautogui.click(button=clicked)
            self.say(f"{clicked.upper()} CLICK")
        elif pose == "OPEN":
            if not self.slides:
                self.move_cursor(hand)
        elif pose == "SCROLL":
            self.scroll(hand)
        elif pose in ("VOLUME_UP", "VOLUME_DOWN"):
            if (now - self.since >= VOLUME_HOLD
                    and now - self.last_vol >= VOLUME_REPEAT):
                pyautogui.press("volumeup" if pose == "VOLUME_UP" else "volumedown")
                self.last_vol = now
                self.say(pose)
        elif pose == "FIST":
            if not self.played and now - self.since >= FIST_HOLD:
                pyautogui.press("playpause")
                self.played = True
                self.say("PLAY/PAUSE")
        return raw

    # ---------------- cursor / scroll ----------------
    def move_cursor(self, hand):
        target = (to_screen(hand[5].x, screen_w), to_screen(hand[5].y, screen_h))
        if self.cursor is None:
            self.cursor = target
        else:
            self.cursor = tuple(c + (t - c) * SMOOTHING
                                for c, t in zip(self.cursor, target))
        self.cursor_hist.append(self.cursor)
        pyautogui.moveTo(*self.cursor)

    def scroll(self, hand):
        y = hand[9].y
        if self.scroll_y is None:
            self.scroll_y = y
        elif abs(self.scroll_y - y) > SCROLL_DEADZONE:
            pyautogui.scroll(int((self.scroll_y - y) * SCROLL_SPEED))
            self.scroll_y = y

    # ---------------- slide swipe (sirf presentation mein) ----------------
    def track_swipe(self, hand, raw, now):
        if raw == "OPEN":
            self.palm_seen = now

        # mutthi, cooldown, ya kaafi der se hatheli nahi dikhi to reset
        if (raw == "FIST" or now - self.last < SWIPE_COOLDOWN
                or now - self.palm_seen > PALM_MEMORY):
            self.trail.clear()
            return

        self.trail.append((now, hand[9].x, hand[9].y))
        while now - self.trail[0][0] > SWIPE_WINDOW:
            self.trail.popleft()

        _, x0, y0 = self.trail[0]
        dx, dy = hand[9].x - x0, hand[9].y - y0
        if abs(dx) > SWIPE_DISTANCE and abs(dx) > AXIS_RATIO * abs(dy):
            direction = "LEFT" if dx < 0 else "RIGHT"
        else:
            return

        self.trail.clear()
        if direction != self.last_dir and now - self.last < RETURN_IGNORE:
            return  # ye haath wapas laana hai
        self.last = now
        self.last_dir = direction
        # haath left le jao = agli slide
        pyautogui.press("right" if direction == "LEFT" else "left")
        self.say("NEXT SLIDE" if direction == "LEFT" else "PREV SLIDE")


def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise SystemExit("Camera nahi khula")

    handler = UnifiedMode()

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
                raw = handler.update(hand, pts)
                pose = f"{handler.stable} (raw {raw})"
                for x, y in pts:
                    cv2.circle(frame, (int(x), int(y)), 5, (0, 255, 0), -1)
            else:
                if handler.stable != "NO HAND":
                    print("POSE", handler.stable, "-> NO HAND (haath nahi dikha)")
                handler.reset_hand()  # haath hata to state reset

            tag = " [SLIDESHOW]" if handler.slides else ""
            cv2.putText(frame, f"UNIFIED{tag} | {pose}", (10, 35),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)
            if handler.debug:
                cv2.putText(frame, handler.debug, (10, h - 12),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
            if handler.event and time.monotonic() - handler.event_time < 1.5:
                cv2.putText(frame, handler.event, (10, 70),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 200, 0), 2)
            cv2.imshow(TITLE, frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()