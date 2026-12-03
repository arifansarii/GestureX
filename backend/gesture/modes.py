"""Har mode me gesture ka kya matlab hai."""
import time
from collections import deque

from . import actions
from .recognizer import pinch_ratio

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
                actions.scroll(int((self.scroll_y - y) * SCROLL_SPEED))
                self.scroll_y = y
            return

        self.scroll_y = None
        if pose == "FIST":
            self.cursor = None
            return

        target = actions.to_screen(hand[5].x, hand[5].y)
        if self.cursor is None:
            self.cursor = target
        else:
            self.cursor = tuple(c + (t - c) * SMOOTHING
                                for c, t in zip(self.cursor, target))
        actions.move(*self.cursor)

        for button, tip in (("left", 8), ("right", 12)):
            gap = pinch_ratio(pts, tip)
            if not self.pinched[button] and gap < PINCH_ON:
                actions.click(button)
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
            actions.press("volumeup" if pose == "ONE" else "volumedown")
            self.last = now
        elif pose == "PALM" and not self.played:
            actions.press("playpause")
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
            if actions.focus_slideshow():
                actions.press(key)
                print("SWIPE mila:", key, "| window:", actions.active_title())
            self.last = now
            self.last_key = key


HANDLERS = {"MOUSE": MouseMode, "MEDIA": MediaMode, "PRESENTATION": PresentationMode}
