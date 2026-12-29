"""Pure calculations shared with the disposable interpreter. SI, +pitch down."""

import math as m
from typing import NamedTuple

# ElRobot: one 18-tooth pinion advances each rack by 4.15 mm per tooth.
RACK_M_PER_RAD = 0.00415 * 18 / (2 * m.pi)
MAX_GAP = 0.054
LIMITS = (
    (-0.5, 0.8),
    (-1.69, 1.69),
    (-1.65806, 1.65806),
    (m.radians(-100), m.radians(130)),
    (0.0, MAX_GAP / (2 * RACK_M_PER_RAD)),
)
H = 0.141199954
U = (0.028, 0.1125701)
L = (0.1349, 0.0052)
ROLL_X = 0.0611
TIP_X = ROLL_X + 0.10345
# Pinch datum for floor-level objects, 11 mm back along the 43 mm pads.
PINCH = (TIP_X - 0.011, 0.0)


class Pose(NamedTuple):
    x: float
    y: float
    z: float
    pitch: float
    roll: float


class Solution(NamedTuple):
    feasible: bool
    q: tuple
    achieved: Pose | None
    residual: float
    reason: str


def rotate(x, z, angle):
    c, s = m.cos(angle), m.sin(angle)
    return c * x + s * z, c * z - s * x


def width(angle):
    return 2 * RACK_M_PER_RAD * angle


def angle(width_m):
    if not 0 <= width_m <= MAX_GAP:
        raise ValueError("aperture_limit")
    return width_m / (2 * RACK_M_PER_RAD)


SEAT = angle(0.030)  # nominal seating on the development cube


def arm_positions(q):
    """MuJoCo positions for direct initialization or preview, including passive slides."""
    travel = RACK_M_PER_RAD * q[4]
    return (*q, travel, travel)


def offset(x, z, pitch, roll):
    dx, dz = rotate(x, z * m.cos(roll), pitch)
    return dx, z * m.sin(roll), dz


def fk(q, face=PINCH):
    a, b, c, r = q[:4]
    x, z = rotate(*U, a)
    u, v = rotate(*L, a + b)
    p = a + b + c
    dx, y, dz = offset(*face, p, r)
    return Pose(x + u + dx, y, H + z + v + dz, p, r)


def jaws(q):
    gap = width(q[4])
    return {
        "jaw_a": fk(q, (PINCH[0], -gap / 2)),
        "jaw_b": fk(q, (PINCH[0], gap / 2)),
        "center": fk(q)[:3],
        "width": gap,
    }


def ik(x, z, pitch, roll, y=None):
    dx, dy, dz = offset(*PINCH, pitch, roll)
    xw, zw = x - dx, z - H - dz
    a, b = m.hypot(*U), m.hypot(*L)
    cosine = (xw * xw + zw * zw - a * a - b * b) / (2 * a * b)
    if not -1 <= cosine <= 1:
        return Solution(False, (), None, m.hypot(xw, zw), "out_of_reach")
    for rel in (m.acos(cosine), -m.acos(cosine)):
        u = m.atan2(xw, zw) - m.atan2(b * m.sin(rel), a + b * m.cos(rel)) - m.atan2(*U)
        v = rel + m.atan2(*U) - m.atan2(*L)
        q = (u, v, pitch - u - v, roll)
        pos = fk(q)
        err = m.dist(pos[:4], (x, dy if y is None else y, z, pitch))
        if all(lo + 0.005 <= j <= hi - 0.005 for j, (lo, hi) in zip(q, LIMITS)):
            return Solution(
                err < 0.002, q, pos, err, "ok" if err < 0.002 else "reposition_required"
            )
    return Solution(False, q, pos, err, "joint_limit")
