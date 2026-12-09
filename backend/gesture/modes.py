"""Har mode me gesture ka kya matlab hai."""
import math
import time
from collections import deque

from . import actions
from .keyboard import KeyboardMode
from .recognizer import pinch_ratio
from .unified import UnifiedMode
from .keyboard import KeyboardMode
from .model4d import Model4DMode 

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

# zoom (MEDIA mode): dono haathon ki ungliyon ke sire jodo (shuru), phir door = zoom in,
# paas = zoom out
TOUCH_DIST = 0.5       # ungli ke sire itne (hatheli ke size ka hissa) paas hon to "touch"
TOUCH_MIN = 4          # 5 me se itni ungliyon ke sire touch hon (angutha chhut sakta hai)
TOUCH_GAP = 0.3        # touch itne second tak na dikhe to hold dobara shuru
ZOOM_STEP = 0.12       # haathon ki doori itne octave (~9%) badle to 1 zoom step
ZOOM_SMOOTH = 0.4
ZOOM_EVERY = 0.08      # itne second se jaldi dobara zoom nahi
ZOOM_MAX_STEPS = 3     # ek baar me zyada se zyada itne step
ZOOM_LEAVE = 5         # dono haath itne frame lagatar na dikhe tabhi zoom band
LOST_FRAMES = 8        # koi haath itne frame na dikhe to mode 2 ki saari state reset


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
    Dono haathon ki ungliyon ke sire jodo (0.5s) : zoom shuru.
        Phir haath door karo = zoom in, paas laao = zoom out. Ek haath hatao = band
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
        self.zoom = None        # zoom ka anchor (log2 doori)
        self.zoom_smooth = 0
        self.last_zoom = 0
        self.two_missing = 0    # zoom me dono haath na dikhne wale frame
        self.missing = 0        # koi bhi haath na dikhne wale frame
        self.touch_since = None # ungliyon ke sire kab se touch hain (zoom shuru karne ke liye)
        self.touch_seen = 0

    @staticmethod
    def _hand_size(pts):
        """Hatheli ka size pixel me. Camera ke paas aane par badhta hai.

        Kalai se beech wali ungli ki jad, aur hatheli ki chaudai, dono ka average,
        taaki haath thoda ghuma ho tab bhi size zyada na badle.
        """
        return (math.dist(pts[0], pts[9]) + math.dist(pts[5], pts[17])) / 2

    @staticmethod
    def _palm_center(pts):
        return (sum(pts[i][0] for i in (0, 5, 9, 13, 17)) / 5,
                sum(pts[i][1] for i in (0, 5, 9, 13, 17)) / 5)

    def lost(self):
        """Koi haath nahi dikha. Thodi der tak sab kuch jaisa hai waisa rakho (flicker)."""
        self.missing += 1
        if self.missing >= LOST_FRAMES:
            self.__init__()

    def _touching(self, pts_a, pts_b):
        """Dono haathon ki ungliyon ke sire (angutha + 4 ungliyan) ek doosre ke paas hain?

        Order nahi dekhte (haath aamne-saamne ho to ungliyon ka order ulta hota hai):
        har sire ke liye doosre haath ka sabse paas wala sira dekhte hain.
        """
        tips = (4, 8, 12, 16, 20)
        limit = TOUCH_DIST * (self._hand_size(pts_a) + self._hand_size(pts_b)) / 2

        def near(src, dst):
            return sum(1 for i in tips
                       if min(math.dist(src[i], dst[j]) for j in tips) < limit)

        return near(pts_a, pts_b) >= TOUCH_MIN and near(pts_b, pts_a) >= TOUCH_MIN

    def update_two(self, hands, pts_list):
        """Do haath dikhe. Zoom chal raha ho ya shuru ho raha ho to True lautao.

        Zoom tab shuru hota hai jab dono haathon ki ungliyon ke sire 0.5s touch rahein.
        Shuru hone ke baad bas dono haath dikhte rahein, pose kuch bhi ho.
        Zoom ka koi kaam na ho to False, tab engine pehle haath se normal kaam chalata hai.
        """
        now = time.monotonic()
        if self.pose != "ZOOM":
            if self.touch_since is not None and now - self.touch_seen > TOUCH_GAP:
                self.touch_since = None  # beech me touch toota tha, hold dobara
            if not self._touching(*pts_list):
                self.touch_since = None
                if self.stable == "ZOOM...":
                    self.stable = None
                return False
            self.missing = 0
            self.touch_seen = now
            if self.touch_since is None:
                self.touch_since = now
            if now - self.touch_since < HOLD_TIME:
                self.stable = "ZOOM..."   # touch pakda gaya, thoda ruko
                return True
            # zoom shuru: abhi ki doori se naapna shuru
            self.pose, self.since, self.played = "ZOOM", now, False
            self.anchor = self.zoom = None
            self.stable = None
            self.touch_since = None
        self.missing = self.two_missing = 0

        c1, c2 = (self._palm_center(p) for p in pts_list)
        gap = math.log2(max(math.dist(c1, c2), 1e-6))
        if self.zoom is None:
            self.zoom = self.zoom_smooth = gap
            self.last_zoom = now
            self.stable = "ZOOM"
        self.zoom_smooth += (gap - self.zoom_smooth) * ZOOM_SMOOTH
        steps = int((self.zoom_smooth - self.zoom) / ZOOM_STEP)  # 0 ki taraf gol
        if steps and now - self.last_zoom >= ZOOM_EVERY:
            steps = max(-ZOOM_MAX_STEPS, min(ZOOM_MAX_STEPS, steps))
            actions.zoom(steps)
            self.zoom += steps * ZOOM_STEP
            self.last_zoom = now
            self.stable = "ZOOM IN" if steps > 0 else "ZOOM OUT"
        return True

    def update(self, hand, pts, pose):
        now = time.monotonic()
        self.missing = 0
        # zoom chalte waqt ek haath ek-do frame ke liye na dikhe to zoom band mat karo
        if self.pose == "ZOOM":
            self.two_missing += 1
            if self.two_missing < ZOOM_LEAVE:
                return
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
            self.zoom = None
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


HANDLERS = {"UNIFIED": UnifiedMode, "MOUSE": MouseMode,
            "MEDIA": MediaMode, "PRESENTATION": PresentationMode,
            "KEYBOARD": KeyboardMode, "MODEL4D": Model4DMode}