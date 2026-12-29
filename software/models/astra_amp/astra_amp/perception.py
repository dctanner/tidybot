"""Pinhole RGB-D backprojection and wrist overlays; no scene identifiers."""

from io import BytesIO
from itertools import product
from math import cos, radians, sin, tan

import numpy as np
from PIL import Image, ImageDraw

from .contracts import Candidate
from .kinematics import fk, jaws
from .model import FOV, NOSE, TILT, WRIST, WRIST_YAW

W, H = 320, 240
F = H / (2 * tan(radians(FOV) / 2))
CENTER = np.array([(W - 1) / 2, (H - 1) / 2])


def ry(a):
    return np.array([[cos(a), 0, sin(a)], [0, 1, 0], [-sin(a), 0, cos(a)]])


def extrinsics(q=None):
    # Camera coordinates right, down, forward.
    axes = np.array([[0, 0, 1], [-1, 0, 0], [0, -1, 0]])
    if q is None:
        return np.array(NOSE), ry(TILT) @ axes
    x, y, z, p, r = fk(q, (0, 0))
    tool = ry(p) @ np.array([[1, 0, 0], [0, cos(r), sin(r)], [0, -sin(r), cos(r)]])
    c, s = cos(WRIST_YAW), sin(WRIST_YAW)
    yaw = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    return np.array([x, y, z]) + tool @ WRIST, tool @ yaw @ axes


def project(points, q=None):
    origin, R = extrinsics(q)
    xyz = (np.asarray(points) - origin) @ R
    return CENTER + F * xyz[..., :2] / xyz[..., 2:]


def backproject(uv, z, q=None):
    origin, R = extrinsics(q)
    rays = np.column_stack(((uv - CENTER) / F, np.ones(len(uv))))
    return origin + (rays * z[:, None]) @ R.T


NEIGHBORS = tuple(product((-1, 0, 1), repeat=3))


def detect(depth):
    v, u = np.where((depth > 0.025) & (depth < 0.55))
    uv = np.stack((u, v), axis=1)
    xyz = backproject(uv, depth[v, u])
    floor = xyz[np.abs(xyz[:, 2]) < 0.003, 2]
    if len(floor) < 100:
        raise ValueError("no_floor")
    xyz[:, 2] -= np.median(floor)
    keep = (xyz[:, 2] > 0.002) & (xyz[:, 0] > 0.084)
    xyz, uv = xyz[keep], uv[keep]
    cells = {}
    for i, key in enumerate(np.floor(xyz / 0.008).astype(int).tolist()):
        cells.setdefault(tuple(key), []).append(i)
    objects = []
    while cells:
        cell, indices = cells.popitem()
        stack = [cell]
        while stack:
            x, y, z = stack.pop()
            for a, b, c in NEIGHBORS:
                neighbor = x + a, y + b, z + c
                if neighbor in cells:
                    stack.append(neighbor)
                    indices.extend(cells.pop(neighbor))
        if len(indices) < 12:
            continue
        points, pixels = xyz[indices], uv[indices]
        vec = np.linalg.eigh(np.cov(points[:, :2].T))[1][:, -1]
        yaw = float(np.arctan2(vec[1], vec[0]))
        bbox = tuple(map(int, [*pixels.min(0), *pixels.max(0)]))
        sample = points[np.linspace(0, len(points) - 1, min(32, len(points)), dtype=int)]
        objects.append(
            Candidate(
                len(objects) + 1,
                tuple(points.min(0)),
                tuple(points.max(0)),
                tuple(map(tuple, sample.round(5).tolist())),
                bbox,
                yaw,
            )
        )
    return tuple(objects)


def png(image):
    buf = BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def mark(front, wrist, objects, q):
    front, wrist = Image.fromarray(front), Image.fromarray(wrist)
    draw = ImageDraw.Draw(front)
    for o in objects:
        draw.rectangle(o.bbox, outline="#ffdd33", width=2)
        draw.text(
            (o.bbox[0], o.bbox[1] - 14),
            str(o.id),
            fill="white",
            stroke_width=1,
            stroke_fill="black",
        )
    draw = ImageDraw.Draw(wrist)
    for key, color in [("jaw_a", "cyan"), ("jaw_b", "yellow")]:
        u, v = project(jaws(q)[key][:3], q)
        draw.ellipse((u - 4, v - 4, u + 4, v + 4), outline=color, width=2)
    return png(front), png(wrist)


def hold_evidence(snapshot, command):
    """Conservative evidence for the orange development cube, not a verdict."""
    jaw = jaws(snapshot.q)
    blocked = command < snapshot.q[4] - 0.04
    aperture = 0.026 < jaw["width"] < 0.034
    # The wide near pad obscures the top. Check the visible lower edge instead.
    raised = any(
        abs(float(np.median(np.asarray(o.points)[:, 0])) - jaw["jaw_a"].x) < 0.008
        and o.low[2] > 0.025
        and abs(o.low[2] - jaw["center"][2] + 0.015) < 0.006
        and o.high[2] < jaw["center"][2] + 0.021
        for o in snapshot.objects
    )
    rgb = np.asarray(Image.open(BytesIO(snapshot.wrist))).astype(float)
    # The ElRobot jaw obscures the middle of the cube. Check the projected
    # footprint including its edges, not a fixed-radius patch at the center.
    corners = np.array(list(product((-0.015, 0.015), repeat=3))) + jaw["center"]
    pixels = project(corners, snapshot.q)
    x0, y0 = np.maximum(0, np.floor(pixels.min(0)).astype(int))
    x1, y1 = np.maximum(0, np.ceil(pixels.max(0)).astype(int))
    orange = (rgb[:, :, 0] > 1.6 * rgb[:, :, 1]) & (rgb[:, :, 0] > 2 * rgb[:, :, 2])
    seen = np.count_nonzero(orange[y0:y1, x0:x1]) > 100
    return {
        "blocked": bool(blocked),
        "aperture": bool(aperture),
        "raised": bool(raised),
        "wrist": bool(seen),
        "likely_held": bool(blocked and aperture and raised and seen),
    }
