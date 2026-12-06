"""Har mode me gesture ka kya matlab hai."""
import math
import time
from collections import deque

from . import actions
from .recognizer import pinch_ratio
from .unified import UnifiedMode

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

# brightness (MEDIA mode): khula haath camera ke paas = zyada, door = kam
BRIGHTNESS_RANGE = 1.0 # hatheli ka size itni baar double (ya aadha) ho to brightness 0 se 100
BRIGHTNESS_SMOOTH = 0.3
BRIGHTNESS_STEP = 2    # itna badlav ho tabhi brightness lagao
BRIGHTNESS_EVERY = 0.1 # itne second se jaldi dobara nahi
BRIGHTNESS_MIN = 5     # screen poori kaali na ho jaye
BRIGHTNESS_LEAVE = 4   # palm itne frame lagatar na dikhe tabhi brightness band (flicker bachao)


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
    """Volume, play/pause aur brightness.

    Ek ungli      : volume up
    Do ungli      : volume down
    Mutthi (fist) : play/pause
    Khula haath   : brightness. Haath camera ke paas laao = badhe, door le jao = ghate
    """

    def __init__(self):
        self.pose = None
        self.since = 0
        self.last = 0
        self.played = False
        self.stable = None      # engine ko dikhane ke liye ("BRIGHTNESS 63%")
        self.leaving = 0
        self.anchor = None      # (shuru ka log2(size), shuru ki brightness)
        self.smooth = 0
        self.level = 0
        self.last_set = 0
        self.disabled = False   # brightness padhi na ja sake to dobara na try karo

    @staticmethod
    def _hand_size(pts):
        """Hatheli ka size pixel me. Camera ke paas aane par badhta hai.

        Kalai se beech wali ungli ki jad, aur hatheli ki chaudai, dono ka average,
        taaki haath thoda ghuma ho tab bhi size zyada na badle.
        """
        return (math.dist(pts[0], pts[9]) + math.dist(pts[5], pts[17])) / 2

    def update(self, hand, pts, pose):
        now = time.monotonic()
        # brightness chalte waqt palm ek-do frame ke liye bigde to band mat karo
        if self.pose == "PALM" and pose != "PALM":
            self.leaving += 1
            if self.leaving < BRIGHTNESS_LEAVE:
                return
        else:
            self.leaving = 0
        if pose != self.pose:
            self.pose, self.since, self.played = pose, now, False
            self.anchor = None
            self.stable = None
        if now - self.since < HOLD_TIME:
            return

        if pose == "PALM":
            self._brightness(pts, now)
        elif pose in ("ONE", "TWO") and now - self.last >= VOLUME_REPEAT:
            actions.press("volumeup" if pose == "ONE" else "volumedown")
            self.last = now
        elif pose == "FIST" and not self.played:
            actions.press("playpause")
            self.played = True

    def _brightness(self, pts, now):
        if self.disabled:
            return
        size = math.log2(max(self._hand_size(pts), 1e-6))
        if self.anchor is None:
            # pose shuru hote hi brightness jump na kare: abhi ki brightness se shuru
            start = actions.get_brightness()
            if start is None:
                self.disabled = True
                return
            self.anchor = (size, start)
            self.smooth, self.level, self.last_set = size, start, now
        self.smooth += (size - self.smooth) * BRIGHTNESS_SMOOTH
        base_size, base_level = self.anchor
        # size double = +1 octave. Paas aao (size badhe) = brightness badhe
        level = base_level + (self.smooth - base_size) * 100 / BRIGHTNESS_RANGE
        level = round(max(BRIGHTNESS_MIN, min(100, level)))
        if (abs(level - self.level) >= BRIGHTNESS_STEP
                and now - self.last_set >= BRIGHTNESS_EVERY):
            if actions.set_brightness(level):
                self.level, self.last_set = level, now
        self.stable = f"BRIGHTNESS {self.level}%"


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


# UNIFIED = teeno ek saath (naya, default). Purane teeno mode bhi bache hue hain.
HANDLERS = {"UNIFIED": UnifiedMode, "MOUSE": MouseMode,
            "MEDIA": MediaMode, "PRESENTATION": PresentationMode}