"""UNIFIED mode: mouse, media aur presentation teeno ek saath, mode badalne ki zaroorat nahi.

    Cursor move     : khula haath (4 ungliyan khuli, thumb kuch bhi)
    Left click      : thumb + index pinch   (baaki 3 ungliyan khuli)
    Right click     : thumb + middle pinch  (index, ring, pinky khuli)
    Scroll          : index + middle khuli aur CHIPKI hui, haath upar/neeche
    Volume up       : sirf index khuli
    Volume down     : index + middle khuli aur ALAG (V shape)
    Play/Pause      : mutthi (fist), FIST_HOLD second hold
    Slide next/prev : presentation window saamne ho to khula haath left/right
                      ghumao (tab cursor freeze rehta hai, baaki jagah nahi)
"""
import math
import time
from collections import deque

from . import actions
from .recognizer import finger_up

SMOOTHING = 0.3
PINCH_ON = 0.25
PINCH_OFF = 0.40
SCROLL_SPEED = 3000
SCROLL_DEADZONE = 0.005
FIST_HOLD = 0.5        # play/pause ke liye mutthi itni der pakadni hai
VOLUME_HOLD = 0.3      # volume pose itni der pakadna hai
VOLUME_REPEAT = 0.25

TOGETHER_ON = 0.28     # index-middle tip gap isse kam = chipki hui
TOGETHER_OFF = 0.38    # isse zyada = alag (hysteresis, flicker rokta hai)
STABLE_FRAMES = 3      # pose itne frame same rahe tabhi action

# slide swipe: sirf tab jab saamne wali (foreground) window presentation ki ho
SLIDE_POLL = 0.5       # window title itne second mein ek baar check hota hai
SWIPE_DISTANCE = 0.18  # frame ki chaudai ka hissa
AXIS_RATIO = 2.0       # swipe seedhi left/right ho, tirchi swipe ignore
SWIPE_WINDOW = 0.7     # itne second ke andar swipe
SWIPE_COOLDOWN = 1.2
PALM_MEMORY = 0.4      # tez swipe me hatheli kuch der na dikhe to bhi chalega
RETURN_IGNORE = 2.0    # itne second tak ulta swipe (haath wapas laana) ignore


def slideshow_in_front():
    """Saamne wali window presentation ki hai to True."""
    try:
        title = actions.active_title().lower()
    except Exception:
        return False
    return any(word in title for word in actions.SLIDE_WINDOWS)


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
    def update(self, hand, pts, pose=None):
        """Engine ka diya hua `pose` ignore hota hai, kyunki ye apna pose khud pehchanta hai."""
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
                actions.move(*self.cursor_hist[0])
            actions.click(clicked)
            self.say(f"{clicked.upper()} CLICK")
        elif pose == "OPEN":
            if not self.slides:
                self.move_cursor(hand)
        elif pose == "SCROLL":
            self.scroll(hand)
        elif pose in ("VOLUME_UP", "VOLUME_DOWN"):
            if (now - self.since >= VOLUME_HOLD
                    and now - self.last_vol >= VOLUME_REPEAT):
                actions.press("volumeup" if pose == "VOLUME_UP" else "volumedown")
                self.last_vol = now
                self.say(pose)
        elif pose == "FIST":
            if not self.played and now - self.since >= FIST_HOLD:
                actions.press("playpause")
                self.played = True
                self.say("PLAY/PAUSE")
        return raw

    # ---------------- cursor / scroll ----------------
    def move_cursor(self, hand):
        target = actions.to_screen(hand[5].x, hand[5].y)
        if self.cursor is None:
            self.cursor = target
        else:
            self.cursor = tuple(c + (t - c) * SMOOTHING
                                for c, t in zip(self.cursor, target))
        self.cursor_hist.append(self.cursor)
        actions.move(*self.cursor)

    def scroll(self, hand):
        y = hand[9].y
        if self.scroll_y is None:
            self.scroll_y = y
        elif abs(self.scroll_y - y) > SCROLL_DEADZONE:
            actions.scroll(int((self.scroll_y - y) * SCROLL_SPEED))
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
        actions.press("right" if direction == "LEFT" else "left")
        self.say("NEXT SLIDE" if direction == "LEFT" else "PREV SLIDE")