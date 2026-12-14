"""Single straight, surveyed lane only. The designated tray bears tag 220."""

import cv2
import numpy as np

from . import perception as p
from .target import DICT

TAG = 220
TAG_OFFSET = np.array([0.100, 0.080, 0.065])
HALF = (0.042, 0.042)
RIM = 0.013
SCENARIOS = ("tray", "wrong-box", "obstructed")


def tray(x, y):
    result = ""
    for name, dx, dy, w, h, height in [
        ("base", 0, 0, 0.045, 0.045, 0.001),
        ("near", -0.0435, 0, 0.0015, 0.045, RIM),
        ("far", 0.0435, 0, 0.0015, 0.045, RIM),
        ("left", 0, 0.0435, 0.042, 0.0015, RIM),
        ("right", 0, -0.0435, 0.042, 0.0015, RIM),
    ]:
        result += f'<geom name="tray_{name}" pos="{x + dx} {y + dy} {height / 2}" size="{w} {h} {height / 2}" rgba=".08 .57 .45 1"/>'
    return result


def fixture(seed, scenario, mobile):
    rng = np.random.default_rng(35000 + seed)
    x = (0.298 if mobile else 0.124) + rng.uniform(-0.003, 0.003)
    y = rng.uniform(-0.001, 0.001)
    tag = TAG if scenario != "wrong-box" else TAG + 1
    pattern = cv2.aruco.generateImageMarker(DICT, tag, 6)
    bx, by, bz = TAG_OFFSET + [x, y, 0]
    result = (
        tray(x, y)
        + f'<geom name="tag_board" pos="{bx + 0.001} {by} {bz}" size=".001 .032 .032" rgba="1 1 1 1"/>'
    )
    for j, i in zip(*np.where(pattern == 0)):
        result += f'<geom name="tag_{j}_{i}" pos="{bx - 0.0001} {by + (0.5 - i / 6 - 1 / 12) * 0.048} {bz + (0.5 - j / 6 - 1 / 12) * 0.048}" size=".0001 .004 .004" rgba="0 0 0 1" contype="0" conaffinity="0"/>'
    if scenario == "obstructed":
        result += '<geom name="obstacle" pos=".227 -.051 .043" size=".012 .02 .043"/>'
    return result


def measure(front, depth, *, approach=False):
    # Marker orientation identifies the box. Actual range comes from depth,
    # never a seed or a configured world pose.
    corners, ids, _ = cv2.aruco.ArucoDetector(DICT).detectMarkers(front)
    if ids is None or ids.ravel().tolist().count(TAG) != 1:
        raise ValueError("missing_designated_tag")
    pts = corners[ids.ravel().tolist().index(TAG)][0].astype(float)
    center = pts.mean(0)
    uv = center + (pts - center) * 0.65
    u, v = np.rint(uv).astype(int).T
    z = depth[v, u]
    if not np.all((z > 0.04) & (z < 0.5)):
        raise ValueError("invalid_tag_depth")
    xyz = p.backproject(uv, z)
    x, y, h = xyz.mean(0) - TAG_OFFSET
    if (
        abs(h) > 0.004
        or np.ptp(xyz[:, 0]) > 0.003
        or not 0.115 < x < (0.405 if approach else 0.34)
        or abs(y) > 0.005
    ):
        raise ValueError("dock_alignment")
    if not 0.025 < np.ptp(xyz[:, 1]) < 0.038:
        raise ValueError("tag_scale")
    # Exclude only the observed tray and its support from the object cloud.
    # Unexplained points in the route are a stop, not a plan around an unseen obstacle.
    clean = depth.copy()
    v, u = np.where((depth > 0.02) & (depth < 0.5))
    points = p.backproject(np.column_stack((u, v)), depth[v, u])
    dx, dy, dz = (points - [x, y, 0]).T
    base = (abs(dx) < 0.048) & (abs(dy) < 0.048) & (dz < 0.015)
    board = np.all(np.abs(points - [x, y, 0] - TAG_OFFSET) < [0.003, 0.035, 0.035], axis=1)
    rim = base & (dz > 0.006)
    if np.count_nonzero(rim) < 10 or not 0.010 < np.percentile(dz[rim], 95) < 0.015:
        raise ValueError("rim_not_verified")
    if approach:
        return float(x), float(y)
    clean[v[base | board], u[base | board]] = 0
    objects = p.detect(clean)
    if len(objects) != 1 or abs((objects[0].low[1] + objects[0].high[1]) / 2) > 0.012:
        raise ValueError("obstructed_route")
    return (float(x), float(y)), objects
