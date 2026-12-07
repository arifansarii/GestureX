"""Mode 3: virtual keyboard.

Index ungli ki nok jis key par ho wo highlight hoti hai.
Angutha + index ungli ka pinch = key dabana.
"""
import time

import cv2

from . import actions
from .recognizer import pinch_ratio

PINCH_ON = 0.25         # itne se kam gap = pinch (key dabao)
PINCH_OFF = 0.40        # itne se zyada gap = pinch chhoda
FREEZE = 0.5            # pinch banate waqt pointer ruk jata hai, taaki key na khisak jaye
POINTER_SMOOTH = 0.5    # 0 se 1, kam = zyada smooth
PRESS_COOLDOWN = 0.35   # ek key ke baad itni der doosri key nahi
FLASH_TIME = 0.2        # dabi hui key itni der hari dikhti hai
LOST_FRAMES = 8         # haath itne frame na dikhe to pointer reset

# Ungli frame ke is hisse (0 se 1) me ghume to poora keyboard cover ho jata hai.
# Isse haath ko frame ke neeche/kinare tak nahi le jana padta, wahan tracking toot jati hai.
ZONE_X = (0.15, 0.85)   # frame ki chaudai ka hissa (left, right)
ZONE_Y = (0.15, 0.65)   # frame ki unchai ka hissa (upar, neeche). Neeche wali keys tak pahunchne
                        # me dikkat ho to neeche wala number (0.65) kam karo

FONT = cv2.FONT_HERSHEY_SIMPLEX
ROWS = ["1234567890", "QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"]
BOTTOM = (("SHIFT", 1.5), ("CAPS", 1.5), ("SPACE", 4), ("BKSP", 1.5), ("ENTER", 1.5))


class KeyboardMode:
    """Virtual keyboard. Brightness, zoom, fist yahan band hain, sirf typing chalti hai."""

    def __init__(self):
        self.w = self.h = 0
        self.keys = []          # (label, x1, y1, x2, y2) pixel me
        self.rect = (0, 0, 0, 0)  # poore keyboard ka dabba (x1, y1, x2, y2)
        self.pointer = None     # smooth kiya hua pointer (keyboard par)
        self.hover = None       # abhi kaun si key ke upar hai
        self.pinched = False
        self.last_press = 0
        self.flash = None       # (label, time) abhi dabi hui key dikhane ke liye
        self.shift = False      # ek akshar ke liye
        self.caps = False       # jab tak band na karo
        self.stable = "KEYBOARD"
        self.missing = 0

    # ---------------- layout ----------------
    def resize(self, w, h):
        """Frame ka size badle (ya pehli baar) to keyboard dobara banao."""
        if (w, h) != (self.w, self.h):
            self.w, self.h = w, h
            self._build(w, h)

    def _build(self, w, h):
        margin = int(w * 0.03)
        unit = (w - 2 * margin) / 10
        key_h = int(h * 0.1)
        top = h - 5 * key_h - int(h * 0.02)
        keys = []
        for r, row in enumerate(ROWS):
            y1 = top + r * key_h
            x = margin + (10 - len(row)) / 2 * unit
            for ch in row:
                keys.append((ch, int(x), y1, int(x + unit), y1 + key_h))
                x += unit
        y1 = top + 4 * key_h
        x = margin
        for label, units in BOTTOM:
            keys.append((label, int(x), y1, int(x + units * unit), y1 + key_h))
            x += units * unit
        self.keys = keys
        self.rect = (margin, top, w - margin, top + 5 * key_h)

    def _map(self, tip):
        """Ungli ki nok (frame pixel) ko keyboard ke point me badalta hai (mouse jaisa)."""
        x1, y1, x2, y2 = self.rect
        nx = (tip[0] / self.w - ZONE_X[0]) / (ZONE_X[1] - ZONE_X[0])
        ny = (tip[1] / self.h - ZONE_Y[0]) / (ZONE_Y[1] - ZONE_Y[0])
        nx = min(max(nx, 0), 1)
        ny = min(max(ny, 0), 1)
        return x1 + nx * (x2 - x1 - 1), y1 + ny * (y2 - y1 - 1)

    def _key_at(self, x, y):
        for label, x1, y1, x2, y2 in self.keys:
            if x1 <= x < x2 and y1 <= y < y2:
                return label
        return None

    # ---------------- gesture ----------------
    def lost(self):
        """Haath nahi dikha. Thodi der flicker maaf, phir pointer reset (shift/caps rahenge)."""
        self.missing += 1
        if self.missing >= LOST_FRAMES:
            self.pointer = None
            self.hover = None
            self.pinched = False
            self.stable = "KEYBOARD"

    def update(self, hand, pts, pose):
        now = time.monotonic()
        self.missing = 0
        ratio = pinch_ratio(pts, 8)   # angutha aur index ke sire ki doori

        # pinch banate waqt ungli hilti hai, isliye tab pointer ko roke rakho
        if ratio > FREEZE:
            tip = self._map(pts[8])
            if self.pointer is None:
                self.pointer = tip
            else:
                self.pointer = tuple(p + (t - p) * POINTER_SMOOTH
                                     for p, t in zip(self.pointer, tip))
            self.hover = self._key_at(*self.pointer)

        if not self.pinched and ratio < PINCH_ON:
            self.pinched = True
            if self.hover and now - self.last_press >= PRESS_COOLDOWN:
                self._press(self.hover, now)
        elif ratio > PINCH_OFF:
            self.pinched = False

        self.stable = f"KEY {self.hover}" if self.hover else "KEYBOARD"

    def _press(self, label, now):
        self.last_press = now
        self.flash = (label, now)
        if label == "SHIFT":
            self.shift = not self.shift
        elif label == "CAPS":
            self.caps = not self.caps
        elif label == "SPACE":
            actions.press("space")
        elif label == "BKSP":
            actions.press("backspace")
        elif label == "ENTER":
            actions.press("enter")
        else:
            upper = label.isalpha() and (self.shift != self.caps)
            actions.type_char(label.lower(), upper)
            self.shift = False

    # ---------------- drawing ----------------
    def draw(self, frame):
        now = time.monotonic()
        overlay = frame.copy()
        for label, x1, y1, x2, y2 in self.keys:
            if self.flash and self.flash[0] == label and now - self.flash[1] < FLASH_TIME:
                color = (0, 200, 0)
            elif label == self.hover:
                color = (0, 200, 255)
            elif (label == "SHIFT" and self.shift) or (label == "CAPS" and self.caps):
                color = (200, 120, 0)
            else:
                color = (70, 70, 70)
            cv2.rectangle(overlay, (x1 + 2, y1 + 2), (x2 - 2, y2 - 2), color, -1)
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

        for label, x1, y1, x2, y2 in self.keys:
            scale = 0.5 if len(label) == 1 else 0.4
            (tw, th), _ = cv2.getTextSize(label, FONT, scale, 1)
            cv2.putText(frame, label, (x1 + (x2 - x1 - tw) // 2, y1 + (y2 - y1 + th) // 2),
                        FONT, scale, (255, 255, 255), 1, cv2.LINE_AA)

        # patla dabba: ungli is hisse me ghumao to poora keyboard cover hota hai
        cv2.rectangle(frame, (int(ZONE_X[0] * self.w), int(ZONE_Y[0] * self.h)),
                      (int(ZONE_X[1] * self.w), int(ZONE_Y[1] * self.h)), (120, 120, 120), 1)

        if self.pointer is not None:
            color = (0, 0, 255) if self.pinched else (255, 255, 255)
            cv2.circle(frame, (int(self.pointer[0]), int(self.pointer[1])), 8, color, 2)