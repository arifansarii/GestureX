"""Computer par asli kaam: mouse, keys, window focus, brightness."""
import threading
import time

import pyautogui
import pygetwindow as gw

try:
    import screen_brightness_control as sbc
except ImportError:  # pip install screen_brightness_control
    sbc = None

MARGIN = 0.2
SLIDE_WINDOWS = ("slide show", "slideshow", "powerpoint", "google slides", ".pdf")

pyautogui.PAUSE = 0
screen_w, screen_h = pyautogui.size()


def _scale(value, size):
    scaled = (value - MARGIN) / (1 - 2 * MARGIN)
    return min(max(scaled, 0), 1) * (size - 3) + 1


def to_screen(x, y):
    """Camera ke point (0 se 1) ko screen ke pixel me badalta hai."""
    return _scale(x, screen_w), _scale(y, screen_h)


def move(x, y):
    pyautogui.moveTo(x, y)


def click(button):
    pyautogui.click(button=button)


def scroll(amount):
    pyautogui.scroll(amount)


def press(key):
    pyautogui.press(key)


def type_char(char, upper=False):
    """Ek akshar type karta hai (virtual keyboard ke liye). upper=True to Shift ke saath."""
    if upper:
        pyautogui.keyDown("shift")
        try:
            pyautogui.press(char)
        finally:
            pyautogui.keyUp("shift")  # press fail ho tab bhi Shift na atke
    else:
        pyautogui.press(char)


def zoom(steps):
    """Ctrl + scroll. steps > 0 zoom in, steps < 0 zoom out (1 step = 1 mouse-wheel notch).

    Zoom us window par hota hai jis par mouse cursor khada ho.
    """
    pyautogui.keyDown("ctrl")
    try:
        pyautogui.scroll(120 * steps)
    finally:
        pyautogui.keyUp("ctrl")  # scroll fail ho tab bhi Ctrl na atke


def active_title():
    return pyautogui.getActiveWindowTitle() or ""


def focus_slideshow():
    """Slideshow window ko saamne laata hai. Safal ho to True."""
    active = active_title().lower()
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


# ---------------- brightness ----------------
_warned = set()


def _warn(key, text):
    """Har tarah ka warning sirf ek baar chhapta hai, taaki terminal na bhare."""
    if key not in _warned:
        _warned.add(key)
        print(text)


def get_brightness():
    """Pehli screen ki brightness (0 se 100). Na mile to None."""
    if sbc is None:
        _warn("missing", "Brightness ke liye: pip install screen_brightness_control")
        return None
    try:
        value = sbc.get_brightness()
        return int(value[0] if isinstance(value, (list, tuple)) else value)
    except Exception as error:  # DDC/CI na ho, ya desktop monitor
        _warn("get", f"Brightness padh nahi paye: {error}")
        return None


# set_brightness slow ho sakta hai (monitor se baat karta hai), isliye alag thread me
# chalta hai aur camera loop nahi ruka. Sirf sabse naya value lagta hai.
_cond = threading.Condition()
_target = None
_worker = None


def _apply_loop():
    global _target
    while True:
        with _cond:
            while _target is None:
                _cond.wait()
            value, _target = _target, None
        try:
            sbc.set_brightness(value)
        except Exception as error:
            _warn("set", f"Brightness set nahi hui: {error}")


def set_brightness(percent):
    """Brightness (0 se 100) background me lagata hai. Chalu ho sake to True."""
    global _target, _worker
    if sbc is None:
        _warn("missing", "Brightness ke liye: pip install screen_brightness_control")
        return False
    with _cond:
        if _worker is None:
            _worker = threading.Thread(target=_apply_loop, daemon=True)
            _worker.start()
        _target = max(0, min(100, int(percent)))
        _cond.notify()
    return True