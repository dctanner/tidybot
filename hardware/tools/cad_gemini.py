"""Gemini 335 arm features and screw envelopes.

Camera screws are M3x6 button heads on flat seats, no washers: nominal thread entry
2.4 mm against Orbbec's 3 mm limit. Hardware profiles are ideal envelopes, not
vendor CAD.
"""
import numpy as np
import datums as ref
from params import CAM
from cad_common import cyl, hull_points, xf, box, intersect

GEMINI_IDS = ("gemini_bracket_left", "gemini_bracket_right")
CAMERA_GRIP = 3.6  # camera mating plane to under-head bearing plane
CAMERA_HOLE_X = (-22.5, 22.5)


def camera_frame():
    shift = np.eye(4)
    shift[2, 3] = -CAM["d"]
    return np.array(ref.CAMT) @ shift


def _roof_points(x, sign, levels):
    return [(x + sign*dx, dy, z) for r, z in levels
            for dx, dy in [(r/2**.5, -r/2**.5), (r/2**.5, r/2**.5),
                           (r*2**.5, 0)]]


def teardrop(r, h, x, y, z, sign):
    roof = hull_points(_roof_points(x, sign, [(r, z), (r, z+h)]))
    return cyl(r, h, "z", (x, y, z)) + roof.translate((0, y, 0))


def split_arms(shape):
    return {name: intersect(shape, box(x0, x1, -200, 200, -100, 300))
            for name, x0, x1 in [(GEMINI_IDS[0], -31, -16),
                                  (GEMINI_IDS[1], 16, 31)]}


def camera_head(x, radius=2.85, height=1.8):
    """Conservative full cylinder around a measured-fit button head, not vendor CAD."""
    return xf(cyl(radius, height, at=(x, 0, -CAMERA_GRIP-height)), camera_frame())


def camera_screw(x, radius=2.85, length=6.0, height=1.8):
    return camera_head(x, radius, height) + xf(
        cyl(1.5, length, at=(x, 0, -CAMERA_GRIP)), camera_frame())
