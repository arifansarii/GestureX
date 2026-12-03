"""Points se pose aur pinch pehchanna."""
import math

POSES = {
    (False, False, False, False): "FIST",
    (True, False, False, False): "ONE",
    (True, True, False, False): "TWO",
    (True, True, True, True): "PALM",
}


def finger_up(pts, tip):
    return math.dist(pts[tip], pts[0]) > math.dist(pts[tip - 2], pts[0])


def get_pose(pts):
    up = tuple(finger_up(pts, t) for t in (8, 12, 16, 20))
    return POSES.get(up, "OTHER")


def pinch_ratio(pts, tip):
    """Angutha aur ungli ki doori, hatheli ke size ke hisaab se."""
    palm = math.dist(pts[0], pts[9]) or 1
    return math.dist(pts[4], pts[tip]) / palm
