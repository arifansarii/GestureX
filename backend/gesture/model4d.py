"""Mode 4: ek folder ki image ko 3D mein ghumana (jaise ek photo card space mein spin ho).

Ek haath, palm ko dheere-dheere move karo (rotation sirf movement ki speed se hota hai,
haath static rehne par image bhi static rehti hai). Ek frame me sirf ek hi axis rotate
hota hai (jo bhi direction zyada move hui ho), taaki rotation clean lage:
    Right taraf move   -> right rotation
    Left taraf move    -> left rotation
    Upar taraf move    -> top rotation
    Neeche taraf move  -> bottom rotation

Image IMAGE_DIR folder se uthayi jati hai - pehli mili image file (.jpg/.png/etc,
naam ke hisaab se sorted) use hoti hai. Folder me jo bhi image daalo, wahi chalegi.
"""
from pathlib import Path

import cv2
import numpy as np

ROT_SENSITIVITY = 14.0   # palm ki movement (0..1 normalized) ko kitna rotation banaye
MAX_DELTA = 0.12         # ek frame me itne se zyada movement ignore (jump/teleport na ho)
DEADZONE = 0.0015        # itne se kam movement = noise, rotation nahi

DIST_3D = 3.0            # perspective camera doori
SCALE = 220              # pixel scale (image screen par kitni badi dikhe)
MAX_DIM = 500            # image itne pixels se badi ho to chhota kar lo (speed ke liye)

IMAGE_DIR = Path(r"C:\Users\arans\Pictures")
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")


def _find_image():
    """IMAGE_DIR me pehli image file dhoondta hai (naam ke hisaab se sorted). Na mile to None."""
    if not IMAGE_DIR.is_dir():
        return None
    for path in sorted(IMAGE_DIR.iterdir()):
        if path.suffix.lower() in IMAGE_EXTS:
            return path
    return None


class Model4DMode:
    def __init__(self):
        self.angle_y = 0.0     # Y-axis: left-right rotation
        self.angle_x = 0.0     # X-axis: upar-neeche rotation
        self.prev_center = None   # pichhle frame ka palm center
        self.stable = "MODEL4D"
        self.image = None
        self.corners_3d = None   # image ke 4 corner, flat plane, 3D me
        self.src_pts = None      # wahi corner, image pixel coordinates me
        self.error = None
        self._load_image()

    def _load_image(self):
        path = _find_image()
        if path is None:
            self.error = f"{IMAGE_DIR} me koi image nahi mili"
            return
        img = cv2.imread(str(path))
        if img is None:
            self.error = f"Image load nahi hui: {path.name}"
            return

        h, w = img.shape[:2]
        if max(h, w) > MAX_DIM:
            factor = MAX_DIM / max(h, w)
            img = cv2.resize(img, (int(w * factor), int(h * factor)))
            h, w = img.shape[:2]

        self.image = img
        hw, hh = (w / h, 1.0) if w >= h else (1.0, h / w)
        # corner order: top-left, top-right, bottom-right, bottom-left
        self.corners_3d = np.array([
            [-hw, -hh, 0.0],
            [hw, -hh, 0.0],
            [hw, hh, 0.0],
            [-hw, hh, 0.0],
        ])
        self.src_pts = np.array([
            [0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1],
        ], dtype=np.float32)
        self.error = None

    def lost(self):
        self.prev_center = None

    def reset_hand(self):
        self.lost()

    @staticmethod
    def _palm_center_norm(hand):
        xs = [hand[i].x for i in (0, 5, 9, 13, 17)]
        ys = [hand[i].y for i in (0, 5, 9, 13, 17)]
        return sum(xs) / 5, sum(ys) / 5

    def update(self, hand, pts, pose):
        cx, cy = self._palm_center_norm(hand)

        if self.prev_center is None:
            self.prev_center = (cx, cy)
            self.stable = "MODEL4D"
            return

        dx = max(-MAX_DELTA, min(MAX_DELTA, cx - self.prev_center[0]))
        dy = max(-MAX_DELTA, min(MAX_DELTA, cy - self.prev_center[1]))
        self.prev_center = (cx, cy)

        if abs(dx) < DEADZONE:
            dx = 0.0
        if abs(dy) < DEADZONE:
            dy = 0.0

        if abs(dx) >= abs(dy):
            dy = 0.0
        else:
            dx = 0.0

        self.angle_y += dx * ROT_SENSITIVITY
        self.angle_x += dy * ROT_SENSITIVITY

        if dx == 0 and dy == 0:
            self.stable = "MODEL4D"
        elif dx != 0:
            self.stable = "MODEL4D RIGHT" if dx > 0 else "MODEL4D LEFT"
        else:
            self.stable = "MODEL4D DOWN" if dy > 0 else "MODEL4D UP"

    def _rotated_screen_corners(self, w, h):
        cos_y, sin_y = np.cos(self.angle_y), np.sin(self.angle_y)
        cos_x, sin_x = np.cos(self.angle_x), np.sin(self.angle_x)

        rot_y = np.array([[cos_y, 0, sin_y], [0, 1, 0], [-sin_y, 0, cos_y]])
        rot_x = np.array([[1, 0, 0], [0, cos_x, -sin_x], [0, sin_x, cos_x]])

        pts3 = self.corners_3d @ rot_y.T @ rot_x.T
        z = pts3[:, 2]
        factor = DIST_3D / (DIST_3D - z)
        x2 = pts3[:, 0] * factor
        y2 = pts3[:, 1] * factor

        cx, cy = w // 2, h // 2
        return np.stack([cx + x2 * SCALE, cy + y2 * SCALE], axis=1).astype(np.float32)

    def draw(self, frame):
        if self.image is None:
            cv2.putText(frame, self.error or "Image nahi mili", (10, 70),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            return

        h, w = frame.shape[:2]
        dst_pts = self._rotated_screen_corners(w, h)

        matrix = cv2.getPerspectiveTransform(self.src_pts, dst_pts)
        warped = cv2.warpPerspective(self.image, matrix, (w, h))

        mask = np.zeros((h, w), dtype=np.uint8)
        cv2.fillConvexPoly(mask, dst_pts.astype(np.int32), 255)
        frame[mask > 0] = warped[mask > 0]