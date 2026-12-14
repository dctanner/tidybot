"""Pure calculations shared with the disposable interpreter. SI, +pitch down."""

import math as m
from typing import NamedTuple

LIMITS = (
    (-0.5, 0.8),
    (-1.69, 1.69),
    (-1.65806, 1.65806),
    (-2.74385, 2.84121),
    (-0.174533, 1.74533),
)
H = 0.128748036
U = (0.028, 0.1125701)
L = (0.1349, 0.0052)
FIXED = (0.154, -0.008)
PIVOT = (0.0845, 0.02109)
# Pad is tangent to the block at nominal seating angle.
SEAT = 0.198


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


def moving(angle):
    x, z = rotate(0.154 - PIVOT[0], 0.022 - PIVOT[1], SEAT - angle)
    return x + PIVOT[0], z + PIVOT[1]


def width(angle):
    return moving(angle)[1] - FIXED[1]


def angle(width_m):
    if not 0.006 <= width_m <= 0.085:
        raise ValueError("aperture_limit")
    lo, hi = -0.16, 1.3
    for _ in range(40):
        mid = (lo + hi) / 2
        if width(mid) < width_m:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def offset(x, z, pitch, roll):
    dx, dz = rotate(x, z * m.cos(roll), pitch)
    return dx, z * m.sin(roll), dz


def fk(q, face=FIXED):
    a, b, c, r = q[:4]
    x, z = rotate(*U, a)
    u, v = rotate(*L, a + b)
    p = a + b + c
    dx, y, dz = offset(*face, p, r)
    return Pose(x + u + dx, y, H + z + v + dz, p, r)


def jaws(q):
    fixed = fk(q)
    mobile = fk(q, moving(q[4]))
    return {
        "fixed": fixed,
        "moving": mobile,
        "center": tuple((a + b) / 2 for a, b in zip(fixed[:3], mobile[:3])),
        "width": width(q[4]),
    }


def ik(x, z, pitch, roll, y=None):
    dx, dy, dz = offset(*FIXED, pitch, roll)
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
