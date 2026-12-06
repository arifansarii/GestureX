"""Sab hisson ko jodta hai: start, stop, mode badalna."""
import threading

import cv2

from .camera import Camera
from .modes import HANDLERS
from .recognizer import get_pose
from .tracker import HandTracker

TITLE = "Nexora - GestureX (1 = unified, 2 = naye features, q = band)"
# camera window ki keys: 1 = roz ka unified mode, 2 = naye features (brightness...)
MODE_KEYS = {ord("1"): "UNIFIED", ord("2"): "MEDIA"}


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

        hand = tracker.detect(frame)
        h, w = frame.shape[:2]
        pose = "NO HAND"

        if hand:
            pts = [(p.x * w, p.y * h) for p in hand]
            pose = get_pose(pts)
            self._handler.update(hand, pts, pose)
            # UNIFIED aur MEDIA (brightness) apna pose khud batate hain, wahi dikhao
            pose = getattr(self._handler, "stable", None) or pose
            for x, y in pts:
                cv2.circle(frame, (int(x), int(y)), 5, (0, 255, 0), -1)
        elif self.mode == "UNIFIED":
            self._handler.reset_hand()  # haath hata to state reset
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