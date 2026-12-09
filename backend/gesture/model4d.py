"""Mode 4: 3D cube / 4D tesseract ka wireframe projection.

Ek haath, palm ko dheere-dheere move karo (rotation sirf movement ki speed se hota hai,
haath static rehne par cube bhi static rehta hai). Ek frame me sirf ek hi axis rotate
hota hai (jo bhi direction zyada move hui ho), taaki rotation circle/orbit jaisa na
lage balki clean seedha ghumav lage:
    Right taraf move   -> right rotation
    Left taraf move    -> left rotation
    Upar taraf move    -> top rotation
    Neeche taraf move  -> bottom rotation
"""
import math

import cv2
import numpy as np

ROT_SENSITIVITY = 14.0   # palm ki movement (0..1 normalized) ko kitna rotation banaye
MAX_DELTA = 0.12         # ek frame me itne se zyada movement ignore (jump/teleport na ho)
DEADZONE = 0.0015        # itne se kam movement = noise, rotation nahi

DIST_3D = 3.0            # 3D -> 2D perspective camera doori
DIST_4D = 2.2            # 4D -> 3D projection doori (w-axis se)
SCALE = 140              # fixed pixel scale (zoom filhaal nahi hai)

# Tesseract (4D hypercube) ke 16 vertices: har coordinate -1 ya +1
_TESSERACT = np.array([
    [x, y, z, w]
    for x in (-1, 1) for y in (-1, 1) for z in (-1, 1) for w in (-1, 1)
], dtype=float)

# edges: jin do vertices ke beech sirf ek coordinate alag ho, unke beech line
_EDGES = [(i, j) for i in range(16) for j in range(i + 1, 16)
          if int(sum(a != b for a, b in zip(_TESSERACT[i], _TESSERACT[j]))) == 1]


def _rotation_4d(axis_a, axis_b, angle):
    """4x4 rotation matrix: do axes (0=x,1=y,2=z,3=w) ke plane me ghumata hai."""
    m = np.eye(4)
    c, s = math.cos(angle), math.sin(angle)
    m[axis_a, axis_a], m[axis_b, axis_b] = c, c
    m[axis_a, axis_b], m[axis_b, axis_a] = -s, s
    return m


class Model4DMode:
    def __init__(self):
        self.angle_y = 0.0     # Y-axis: left-right rotation
        self.angle_x = 0.0     # X-axis: upar-neeche rotation
        self.angle_w = 0.0     # 4D w-axis: fixed rehta hai
        self.prev_center = None   # pichhle frame ka palm center
        self.stable = "MODEL4D"

    def lost(self):
        """Haath gayab: cube jahan hai wahin ruka rahe, agli baar fresh baseline se shuru."""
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
            # pehla frame: baseline set karo, abhi rotate mat karo (jump na ho)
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

        # sirf dominant axis rotate karo, taaki diagonal movement par
        # dono axes mix hoke circle/orbit jaisa na ghoome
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

    def _project(self, w, h):
        rot = (_rotation_4d(0, 1, self.angle_y)
               @ _rotation_4d(0, 2, self.angle_x)
               @ _rotation_4d(0, 3, self.angle_w))
        pts4 = _TESSERACT @ rot.T

        wcol = pts4[:, 3]
        factor4 = DIST_4D / (DIST_4D - wcol)
        pts3 = pts4[:, :3] * factor4[:, None]

        zcol = pts3[:, 2]
        factor3 = DIST_3D / (DIST_3D - zcol)
        x2 = pts3[:, 0] * factor3
        y2 = pts3[:, 1] * factor3

        cx, cy = w // 2, h // 2
        screen = np.stack([cx + x2 * SCALE, cy + y2 * SCALE], axis=1)
        depth = zcol + wcol
        return screen, depth

    def draw(self, frame):
        h, w = frame.shape[:2]
        screen, depth = self._project(w, h)

        d_min, d_max = depth.min(), depth.max()
        spread = max(d_max - d_min, 1e-6)

        for i, j in _EDGES:
            t = 1 - ((depth[i] + depth[j]) / 2 - d_min) / spread
            t = max(0.0, min(1.0, t))
            color = (int(80 + 150 * t), int(60 + 100 * (1 - t)), int(255 - 120 * t))
            p1 = (int(screen[i][0]), int(screen[i][1]))
            p2 = (int(screen[j][0]), int(screen[j][1]))
            cv2.line(frame, p1, p2, color, 1, cv2.LINE_AA)

        for x, y in screen:
            cv2.circle(frame, (int(x), int(y)), 3, (255, 255, 255), -1)