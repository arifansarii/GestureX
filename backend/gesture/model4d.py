"""Mode 4: folder se images aur .obj models ka 3D wireframe/projection.

Khula haath (PALM), dheere-dheere move karo -> rotation (movement ki speed se):
    Right taraf move   -> right rotation
    Left taraf move    -> left rotation
    Upar taraf move    -> top rotation
    Neeche taraf move  -> bottom rotation
Haath static rehne par bhi static rehta hai model.

Ek ungli (ONE) utha kar quick swipe karo -> gallery switch:
    Left swipe  -> agla item
    Right swipe -> pichla item
Swipe fast hone par pose ek-do frame flicker ho sakta hai (motion blur), isliye
ONE dikhne ke baad POINT_MEMORY second tak "pointing" maana jata hai taaki swipe
chhoote nahi.

MODEL_DIR folder se items uthaye jaate hain: images (.jpg/.png/etc, flat plane ki
tarah rotate hoti hain) aur .obj files (asli 3D mesh, wireframe ki tarah render hoti hain).
Naam ke hisaab se sorted order mein.
"""
import time
from collections import deque
from pathlib import Path

import cv2
import numpy as np

ROT_SENSITIVITY = 14.0   # palm ki movement (0..1 normalized) ko kitna rotation banaye
MAX_DELTA = 0.12         # ek frame me itne se zyada movement ignore (jump/teleport na ho)
DEADZONE = 0.0015        # itne se kam movement = noise, rotation nahi

POINT_MEMORY = 0.4       # ONE dikhne ke baad itni der tak "pointing" maana jata hai (flicker-proof)
SWIPE_WINDOW = 0.6       # itne second ke andar ungli ki movement count hoti hai
SWIPE_DISTANCE = 0.16    # frame ki chaudai ka itna hissa move ho to swipe mana jata hai
SWIPE_COOLDOWN = 0.8     # ek switch ke baad itni der doosra switch nahi

DIST_3D = 3.0            # perspective camera doori
SCALE = 220              # pixel scale (item screen par kitna bada dikhe)
MAX_DIM = 500            # image itne pixels se badi ho to chhota kar lo (speed ke liye)

MODEL_DIR = Path(r"C:\Users\arans\Pictures")
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
MODEL_EXT = ".obj"


def _load_image_item(path):
    img = cv2.imread(str(path))
    if img is None:
        return None
    h, w = img.shape[:2]
    if max(h, w) > MAX_DIM:
        factor = MAX_DIM / max(h, w)
        img = cv2.resize(img, (int(w * factor), int(h * factor)))
        h, w = img.shape[:2]
    hw, hh = (w / h, 1.0) if w >= h else (1.0, h / w)
    corners_3d = np.array([
        [-hw, -hh, 0.0], [hw, -hh, 0.0], [hw, hh, 0.0], [-hw, hh, 0.0],
    ])
    src_pts = np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], dtype=np.float32)
    return {"type": "image", "name": path.name, "image": img,
            "corners_3d": corners_3d, "src_pts": src_pts}


def _load_obj_item(path):
    """Simple OBJ parser: sirf 'v' (vertex) aur 'f' (face) lines chahiye."""
    vertices = []
    edges = set()
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as file:
            for line in file:
                parts = line.split()
                if not parts:
                    continue
                if parts[0] == "v" and len(parts) >= 4:
                    vertices.append([float(parts[1]), float(parts[2]), float(parts[3])])
                elif parts[0] == "f":
                    idx = [int(p.split("/")[0]) - 1 for p in parts[1:]]
                    n = len(idx)
                    for i in range(n):
                        a, b = idx[i], idx[(i + 1) % n]
                        edges.add((min(a, b), max(a, b)))
    except (OSError, ValueError):
        return None
    if not vertices:
        return None

    verts = np.array(vertices, dtype=float)
    verts -= verts.mean(axis=0)
    scale = np.max(np.linalg.norm(verts, axis=1))
    if scale > 1e-6:
        verts /= scale
    return {"type": "model", "name": path.name, "vertices": verts,
            "edges": sorted(edges)}


def _load_items():
    items = []
    if not MODEL_DIR.is_dir():
        return items
    for path in sorted(MODEL_DIR.iterdir()):
        ext = path.suffix.lower()
        item = None
        if ext in IMAGE_EXTS:
            item = _load_image_item(path)
        elif ext == MODEL_EXT:
            item = _load_obj_item(path)
        if item:
            items.append(item)
    return items


class Model4DMode:
    def __init__(self):
        self.items = _load_items()
        self.index = 0
        self.angle_y = 0.0
        self.angle_x = 0.0
        self.prev_center = None
        self.swipe_trail = deque()
        self.one_seen = 0.0
        self.last_switch = 0.0
        self.stable = "MODEL4D"
        self.error = None if self.items else f"{MODEL_DIR} me koi image ya .obj model nahi mila"

    def lost(self):
        self.prev_center = None
        self.swipe_trail.clear()

    def reset_hand(self):
        self.lost()

    @staticmethod
    def _palm_center_norm(hand):
        xs = [hand[i].x for i in (0, 5, 9, 13, 17)]
        ys = [hand[i].y for i in (0, 5, 9, 13, 17)]
        return sum(xs) / 5, sum(ys) / 5

    def _switch(self, direction):
        self.index = (self.index + direction) % len(self.items)
        self.angle_y = self.angle_x = 0.0
        name = self.items[self.index]["name"]
        self.stable = f"MODEL4D [{self.index + 1}/{len(self.items)}] {name}"

    def update(self, hand, pts, pose):
        if not self.items:
            return
        now = time.monotonic()

        if pose == "ONE":
            self.one_seen = now
        # ONE dikhne ke POINT_MEMORY second baad tak bhi "pointing" maano,
        # taaki fast swipe ke beech ka ek-do flicker frame swipe na tod de
        pointing = pose != "FIST" and now - self.one_seen <= POINT_MEMORY

        if pointing:
            self.prev_center = None  # rotation baseline reset, jab tak pointing hai
            if now - self.last_switch < SWIPE_COOLDOWN:
                self.swipe_trail.clear()
                self.stable = "MODEL4D POINT"
                return

            self.swipe_trail.append((now, hand[8].x))
            while now - self.swipe_trail[0][0] > SWIPE_WINDOW:
                self.swipe_trail.popleft()

            self.stable = "MODEL4D POINT"
            if len(self.swipe_trail) >= 2:
                moved = hand[8].x - self.swipe_trail[0][1]
                if abs(moved) > SWIPE_DISTANCE:
                    self._switch(-1 if moved > 0 else 1)
                    self.swipe_trail.clear()
                    self.last_switch = now
            return

        self.swipe_trail.clear()

        if pose != "PALM":
            self.prev_center = None
            self.stable = "MODEL4D"
            return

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

    def _project(self, points3d, w, h):
        cos_y, sin_y = np.cos(self.angle_y), np.sin(self.angle_y)
        cos_x, sin_x = np.cos(self.angle_x), np.sin(self.angle_x)
        rot_y = np.array([[cos_y, 0, sin_y], [0, 1, 0], [-sin_y, 0, cos_y]])
        rot_x = np.array([[1, 0, 0], [0, cos_x, -sin_x], [0, sin_x, cos_x]])

        pts3 = points3d @ rot_y.T @ rot_x.T
        z = pts3[:, 2]
        factor = DIST_3D / (DIST_3D - z)
        x2 = pts3[:, 0] * factor
        y2 = pts3[:, 1] * factor

        cx, cy = w // 2, h // 2
        screen = np.stack([cx + x2 * SCALE, cy + y2 * SCALE], axis=1)
        return screen, z

    def _draw_image(self, frame, item, w, h):
        screen, _ = self._project(item["corners_3d"], w, h)
        dst_pts = screen.astype(np.float32)
        matrix = cv2.getPerspectiveTransform(item["src_pts"], dst_pts)
        warped = cv2.warpPerspective(item["image"], matrix, (w, h))
        mask = np.zeros((h, w), dtype=np.uint8)
        cv2.fillConvexPoly(mask, dst_pts.astype(np.int32), 255)
        frame[mask > 0] = warped[mask > 0]

    def _draw_model(self, frame, item, w, h):
        screen, depth = self._project(item["vertices"], w, h)
        d_min, d_max = depth.min(), depth.max()
        spread = max(d_max - d_min, 1e-6)

        for i, j in item["edges"]:
            t = 1 - ((depth[i] + depth[j]) / 2 - d_min) / spread
            t = max(0.0, min(1.0, t))
            color = (int(80 + 150 * t), int(60 + 100 * (1 - t)), int(255 - 120 * t))
            p1 = (int(screen[i][0]), int(screen[i][1]))
            p2 = (int(screen[j][0]), int(screen[j][1]))
            cv2.line(frame, p1, p2, color, 1, cv2.LINE_AA)

        for x, y in screen:
            cv2.circle(frame, (int(x), int(y)), 2, (255, 255, 255), -1)

    def draw(self, frame):
        h, w = frame.shape[:2]
        if not self.items:
            cv2.putText(frame, self.error, (10, 70),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            return

        item = self.items[self.index]
        if item["type"] == "image":
            self._draw_image(frame, item, w, h)
        else:
            self._draw_model(frame, item, w, h)

        label = f"[{self.index + 1}/{len(self.items)}] {item['name']}"
        cv2.putText(frame, label, (10, h - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)