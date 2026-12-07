"""Sab hisson ko jodta hai: start, stop, mode badalna."""
import threading

import cv2

from .camera import Camera
from .modes import HANDLERS
from .recognizer import get_pose
from .tracker import HandTracker

TITLE = "Nexora - GestureX (1 = unified, 2 = naye features, 3 = keyboard, q = band)"
# camera window ki keys: 1 = roz ka unified mode, 2 = naye features (brightness...),
# 3 = virtual keyboard
MODE_KEYS = {ord("1"): "UNIFIED", ord("2"): "MEDIA", ord("3"): "KEYBOARD"}


class Engine:
    def __init__(self):
        self.mode = "UNIFIED"
        self.pose = "NO HAND"
        self.running = False
        self.error = None
        self._handler = None
        self._thread = None
        self._stop = threading.Event()
        self._ready = threading.Event()

    def set_mode(self, mode):
        if mode not in HANDLERS:
            raise ValueError(f"Galat mode: {mode}")
        self.mode = mode
        self._handler = HANDLERS[mode]()
        print("Mode:", mode)

    def status(self):
        return {"running": self.running, "mode": self.mode,
                "pose": self.pose, "error": self.error,
                "slideshow": bool(getattr(self._handler, "slides", False))}

    def start(self):
        """Engine ko background me chalata hai (FastAPI ke liye)."""
        if self._thread and self._thread.is_alive():
            return True
        self._stop.clear()
        self._ready.clear()
        self._thread = threading.Thread(target=self._run_safely, daemon=True)
        self._thread.start()
        self._ready.wait(timeout=15)
        return self.running

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)

    def _run_safely(self):
        try:
            self.run()
        except Exception as error:  # status() me dikhane ke liye
            print("Engine error:", error)
        finally:
            self._ready.set()

    def run(self):
        """Camera loop. q dabane ya stop() par band hota hai."""
        camera = tracker = None
        self.error = None
        try:
            camera = Camera()
            tracker = HandTracker()
            self._handler = HANDLERS[self.mode]()
            cv2.namedWindow(TITLE)
            cv2.setWindowProperty(TITLE, cv2.WND_PROP_TOPMOST, 1)
            self.running = True
            self._ready.set()
            while not self._stop.is_set():
                if not self._step(camera, tracker):
                    break
        except Exception as error:
            self.error = str(error)
            raise
        finally:
            self.running = False
            self.pose = "NO HAND"
            if tracker:
                tracker.close()
            if camera:
                camera.release()
            cv2.destroyAllWindows()

    def _step(self, camera, tracker):
        """Ek frame process karta hai. Band karna ho to False."""
        frame = camera.read()
        if frame is None:
            return False

        # mode 2 (MEDIA) me zoom ke liye do haath, baaki modes me pehle jaisa ek haath
        tracker.set_num_hands(2 if self.mode == "MEDIA" else 1)
        hands = tracker.detect_all(frame)
        hand = hands[0] if hands else None
        h, w = frame.shape[:2]
        pose = "NO HAND"

        # keyboard pehle draw hota hai, taaki haath ke points uske upar dikhein
        if self.mode == "KEYBOARD":
            self._handler.resize(w, h)
            self._handler.draw(frame)

        def to_pixels(landmarks):
            return [(p.x * w, p.y * h) for p in landmarks]

        if len(hands) >= 2 and hasattr(self._handler, "update_two") \
                and self._handler.update_two(hands[:2], [to_pixels(x) for x in hands[:2]]):
            pose = self._handler.stable or "ZOOM"   # dono haath zoom me
            for landmarks in hands[:2]:
                for x, y in to_pixels(landmarks):
                    cv2.circle(frame, (int(x), int(y)), 5, (0, 255, 0), -1)
        elif hand:
            pts = to_pixels(hand)
            pose = get_pose(pts)
            self._handler.update(hand, pts, pose)
            # UNIFIED aur MEDIA (brightness) apna pose khud batate hain, wahi dikhao
            pose = getattr(self._handler, "stable", None) or pose
            for x, y in pts:
                cv2.circle(frame, (int(x), int(y)), 5, (0, 255, 0), -1)
        elif self.mode == "UNIFIED":
            self._handler.reset_hand()  # haath hata to state reset
        elif self.mode == "MEDIA":
            self._handler.lost()  # thodi der flicker maaf, phir state reset
        elif self.mode == "KEYBOARD":
            self._handler.lost()  # haath hata to pointer reset (Shift/Caps bachte hain)
        elif self.mode != "PRESENTATION":
            self._handler = HANDLERS[self.mode]()  # haath hata to state reset

        self.pose = pose
        tag = " [SLIDESHOW]" if getattr(self._handler, "slides", False) else ""
        cv2.putText(frame, f"{self.mode}{tag} | {pose}", (10, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)
        cv2.imshow(TITLE, frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            return False
        if key in MODE_KEYS:
            self.set_mode(MODE_KEYS[key])
        return True