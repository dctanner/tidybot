"""Single-floor navigation. This module receives only camera and encoder measurements."""

import hashlib
import heapq
import json
import math
from dataclasses import dataclass

import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree

from . import model
from . import perception as camera
from .contracts import FULL_CALIBRATION

CELL = 0.025
N = 281
ZERO = N // 2
RADIUS = 0.280  # full CAD HOME envelope about wheel axle (including fingers)
MARGIN = 0.050  # registration, stopping and grid allowances
CLEAR = RADIUS + MARGIN
START_DISC = 0.365
FREE, UNKNOWN, BLOCKED = 1, 0, 2
MAX_RANGE = 3.0
# The calibration origin is the shoulder projection, not the axle midpoint.
AXLE = np.array(model.AXLE)
origin, basis = camera.extrinsics()
EYE = origin[:2] - AXLE
V, U = np.mgrid[: camera.H : 2, : camera.W : 2]
RAYS = (
    np.dstack(
        ((U - camera.CENTER[0]) / camera.F, (V - camera.CENTER[1]) / camera.F, np.ones_like(V))
    )
    @ basis.T
)
BINS = 140
HALF_FOV = 0.69


def rotation(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s], [s, c]])


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def finite(values, n):
    if (
        not isinstance(values, (tuple, list, np.ndarray))
        or np.shape(values) != (n,)
        or any(isinstance(v, (str, bool)) for v in values)
    ):
        raise ValueError("invalid_coordinates")
    result = np.asarray(values, dtype=float)
    if not np.isfinite(result).all():
        raise ValueError("invalid_coordinates")
    return result


@dataclass(frozen=True)
class Bounds:
    xmin: float
    ymin: float
    xmax: float
    ymax: float

    def __post_init__(self):
        box = finite(self.values(), 4)
        if np.max(abs(box)) > ZERO * CELL or np.any(box[2:] - box[:2] <= 2 * CLEAR):
            raise ValueError("invalid_bounds")

    def values(self):
        return [self.xmin, self.ymin, self.xmax, self.ymax]

    def clearance(self, point):
        x, y = point
        return min(x - self.xmin, self.xmax - x, y - self.ymin, self.ymax - y)

    def require(self, point, reason="boundary"):
        if not self.clearance(point) >= CLEAR:
            raise ValueError(reason)


@dataclass
class Scan:
    ranges: np.ndarray
    hits: np.ndarray
    structure: np.ndarray
    normals: np.ndarray
    obstacles: np.ndarray


def scan(depth):
    """Virtual horizontal scan plus low-obstacle guard from aligned metric depth."""
    z = np.frombuffer(depth, dtype=np.float32).reshape(camera.H, camera.W)[::2, ::2]
    valid = np.isfinite(z) & (z >= 0.10) & (z <= MAX_RANGE)
    xyz = RAYS * np.where(valid, z, 0)[:, :, None] + origin
    xyz[:, :, :2] -= AXLE
    x, _, h = xyz.transpose(2, 0, 1)
    floor = valid & (abs(h) < 0.005) & (x > 0.17) & (x < 0.60)
    if valid.mean() < 0.15 or np.count_nonzero(floor) < 100:
        raise ValueError("depth_lost")
    # Match vertical structure at roughly camera height, not movable floor clutter.
    band = valid & (h > 0.045) & (h < 0.225)
    rows = np.where(band, abs(h - 0.080), np.inf).argmin(axis=0)
    points = xyz[rows, np.arange(len(rows)), :2]
    tangent = points[2:] - points[:-2]
    lengths = np.linalg.norm(tangent, axis=1)
    ok = band.any(axis=0)
    keep = ok[:-2] & ok[1:-1] & ok[2:] & (lengths > 0.002) & (lengths < 0.13)
    normals = tangent[keep, ::-1] * [1, -1] / lengths[keep, None]
    points = points[1:-1][keep]
    if len(points) < 30:
        raise ValueError("insufficient_structure")
    # First above-floor return per azimuth. Missing rays do not clear space.
    obstacle = valid & (h > 0.006) & (h < 0.36)
    rays = xyz[:, :, :2] - EYE
    az = np.arctan2(rays[:, :, 1], rays[:, :, 0])
    dist = np.linalg.norm(rays, axis=2)
    bin_id = np.floor((az + HALF_FOV) * BINS / (2 * HALF_FOV)).astype(int)
    inside = (bin_id >= 0) & (bin_id < BINS)
    near = np.full(BINS, np.inf)
    far = np.zeros(BINS)
    obs = obstacle & inside
    np.minimum.at(near, bin_id[obs], dist[obs])
    visible = valid & inside & (abs(h) < 0.005)
    np.maximum.at(far, bin_id[visible], dist[visible])
    hit = near < MAX_RANGE
    ranges = np.where(hit, near, far)
    if np.count_nonzero(ranges) < 0.8 * BINS:
        raise ValueError("depth_lost")
    return Scan(ranges, hit, points, normals, xyz[obstacle, :2])


class Localizer:
    """Axle dead reckoning and robust point-to-line registration in SE(2)."""

    def __init__(self, reference=None):
        self.pose = np.zeros(3)
        self.raw = np.zeros(3)
        self.last = None
        self.reference = [] if reference is None else [np.asarray(reference, float)]
        self.tree = None
        self.residual = 0.0
        self.support = 0

    def match(self, view):
        if self.tree is None:
            self.cloud = np.concatenate(self.reference)
            self.tree = cKDTree(self.cloud[:, :2])
        initial = self.pose.copy()
        for _ in range(9):
            R = rotation(self.pose[2])
            v = view.structure @ R.T
            p = v + self.pose[:2]
            dist, idx = self.tree.query(p)
            n = self.cloud[idx, 2:]
            mask = (dist < 0.115) & (abs(np.sum(n * (view.normals @ R.T), axis=1)) > 0.94)
            if mask.sum() < max(20, 0.24 * len(p)):
                raise ValueError("localization_lost")
            err = ((p - self.cloud[idx, :2]) * n).sum(axis=1)[mask]
            J = np.column_stack((n, n[:, 1] * v[:, 0] - n[:, 0] * v[:, 1]))[mask]
            weights = 1 / np.maximum(1, abs(err) / 0.012)
            # A single long wall does not constrain tangential translation.
            # Regularize unobservable directions towards encoder prediction.
            prior = np.diag([4.0, 4.0, 0.16])
            A = J.T * weights
            delta = np.linalg.solve(A @ J + prior, prior @ (initial - self.pose) - A @ err)
            self.pose += delta
            if np.linalg.norm(delta) < 0.00001:
                break
        self.residual = float(np.median(abs(err)))
        self.support = int(np.count_nonzero(abs(err) < 0.025))
        if (
            self.residual > 0.014
            or self.support < max(20, 0.28 * len(p))
            or np.linalg.norm((self.pose - initial)[:2]) > 0.036
            or abs(self.pose[2] - initial[2]) > 0.105
        ):
            raise ValueError("localization_lost")

    def update(self, odom, view, expected=(0.0, 0.0), survey=False):
        reading = finite(odom, 2)
        delta = reading if self.last is None else reading - self.last
        if abs(delta[0] - expected[0]) > 0.009 or abs(delta[1] - expected[1]) > 0.023:
            raise ValueError("encoder_discontinuity")
        self.last = reading
        for pose in (self.pose, self.raw):
            pose[:2] += rotation(pose[2] + delta[1] / 2)[:, 0] * delta[0]
            pose[2] += delta[1]
        if self.reference:
            self.match(view)
        elif not survey:
            raise ValueError("missing_reference")
        if survey:
            R = rotation(self.pose[2])
            self.reference.append(
                np.column_stack((view.structure @ R.T + self.pose[:2], view.normals @ R.T))
            )
            self.tree = None
        return self.pose.copy()


def cell(point):
    return tuple(np.rint(np.asarray(point) / CELL).astype(int) + ZERO)


def metric(index):
    return (np.asarray(index) - ZERO) * CELL


class Grid:
    """Array indexed [y,x], axes increasing upwards and to the right on screen."""

    def __init__(self, cells=None):
        if cells is None:
            self.cells = np.zeros((N, N), dtype=np.uint8)
            iy, ix = np.ogrid[:N, :N]
            self.cells[np.hypot(ix - ZERO, iy - ZERO) * CELL <= START_DISC] = FREE
        else:
            self.cells = cells.copy()
        self.clearance = None

    def integrate(self, pose, view):
        R = rotation(pose[2])
        eye = R @ EYE + pose[:2]
        # Trace narrow cones conservatively: do not join foreground and
        # background across a silhouette, or overwrite a known obstacle.
        angles = np.linspace(-HALF_FOV, HALF_FOV, BINS * 4, endpoint=False) + HALF_FOV / (BINS * 4)
        directions = np.column_stack((np.cos(angles), np.sin(angles))) @ R.T
        r = np.arange(0.10, MAX_RANGE, CELL / 2)
        values = np.repeat(view.ranges, 4)
        a, b = np.nonzero(r[None, :] < values[:, None] - CELL * 0.45)
        xy = np.rint((eye + directions[a] * r[b, None]) / CELL).astype(int) + ZERO
        xy = xy[((xy >= 0) & (xy < N)).all(axis=1)]
        i, j = xy.T
        self.cells[j, i] = np.maximum(self.cells[j, i], FREE)
        pts = view.obstacles @ R.T + pose[:2]
        xy = np.rint(pts / CELL).astype(int) + ZERO
        xy = xy[((xy >= 0) & (xy < N)).all(axis=1)]
        self.cells[xy[:, 1], xy[:, 0]] = BLOCKED
        self.clearance = None

    def costs(self):
        if self.clearance is None:
            self.clearance = distance_transform_edt(self.cells == FREE) * CELL
        return self.clearance

    def clear(self, point, bounds):
        if not bounds.clearance(point) >= CLEAR:
            return False
        i, j = cell(point)
        return self.costs()[j, i] >= CLEAR + CELL * 0.71

    def sweep(self, start, end, bounds, padding=0.0):
        # Containment of the complete centre segment in an inset rectangle
        # follows from convexity. Obstacle clearance is checked every 8 mm.
        if min(bounds.clearance(start), bounds.clearance(end)) < CLEAR:
            return False
        pts = np.linspace(start, end, 2 + int(math.dist(start, end) / 0.008))
        indices = np.rint(pts / CELL).astype(int) + ZERO
        return bool(
            np.all(self.costs()[indices[:, 1], indices[:, 0]] >= CLEAR + CELL * 0.71 + padding)
        )

    def plan(self, start, goal, bounds):
        start, goal = finite(start, 2), finite(goal, 2)
        bounds.require(start, "start_outside_bounds")
        bounds.require(goal, "goal_outside_bounds")
        if not self.clear(start, bounds):
            raise ValueError("start_not_clear")
        if not self.clear(goal, bounds):
            raise ValueError("unknown_or_blocked_goal")
        # Prefer a full cell beyond the hard guard so tracking error does
        # not turn corner smoothing into a near miss.
        padding = max(
            0.0,
            min(
                CELL, *(self.costs()[cell(pt)[::-1]] - CLEAR - CELL * 0.71 for pt in (start, goal))
            ),
        )
        if self.sweep(start, goal, bounds, padding):
            return [goal]
        x = metric(np.arange(N))
        y = x[:, None]
        valid = (
            (self.costs() >= CLEAR + CELL * 0.71 + padding)
            & (x >= bounds.xmin + CLEAR)
            & (x <= bounds.xmax - CLEAR)
            & (y >= bounds.ymin + CLEAR)
            & (y <= bounds.ymax - CLEAR)
        )
        first, end = cell(start), cell(goal)
        queue = [(0.0, 0.0, first)]
        parent = {first: None}
        g = {first: 0.0}
        while queue:
            _, cost, node = heapq.heappop(queue)
            if cost > g[node]:
                continue
            if node == end:
                break
            i, j = node
            for di, dj in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                a, b = i + di, j + dj
                if not (valid[b, a] and valid[j, a] and valid[b, i]):
                    continue
                step = math.hypot(di, dj) * (1 + max(0, 0.48 - self.costs()[b, a]) * 3)
                next_cost = cost + step
                if next_cost < g.get((a, b), math.inf):
                    g[a, b] = next_cost
                    parent[a, b] = node
                    heapq.heappush(queue, (next_cost + math.dist((a, b), end), next_cost, (a, b)))
        if end not in parent:
            raise ValueError("no_safe_route")
        route = [goal]
        node = parent[end]
        while node is not None and node != first:
            route.append(metric(node))
            node = parent[node]
        # Shortcut only through an independently checked free sweep.
        result = []
        now = start
        while route:
            for i, point in enumerate(route):
                if self.sweep(now, point, bounds, padding):
                    result.append(point)
                    now = point
                    route = route[:i]
                    break
            else:
                raise ValueError("no_safe_route")
        return result


def digest(data):
    return hashlib.sha256(
        json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
    ).hexdigest()


def export_map(grid, reference):
    data = {
        "schema": 1,
        "frame": "start-axle",
        "calibration": FULL_CALIBRATION,
        "cell_m": CELL,
        "origin": ZERO,
        "clearance_m": CLEAR,
        "rows": ["".join(map(str, row.tolist())) for row in grid.cells],
        "reference": np.concatenate(reference).round(6).tolist(),
    }
    return {**data, "id": digest(data)}


def load_map(record):
    data = dict(record)
    key = data.pop("id", None)
    if (
        digest(data) != key
        or data.get("schema") != 1
        or data.get("frame") != "start-axle"
        or data.get("calibration") != FULL_CALIBRATION
        or data.get("cell_m") != CELL
        or data.get("origin") != ZERO
        or data.get("clearance_m") != CLEAR
    ):
        raise ValueError("map_mismatch")
    rows = data["rows"]
    ref = np.asarray(data["reference"], float)
    if (
        len(rows) != N
        or any(len(r) != N or set(r) - set("012") for r in rows)
        or ref.ndim != 2
        or ref.shape[1] != 4
        or not 80 <= len(ref) <= 8000
        or not np.isfinite(ref).all()
    ):
        raise ValueError("invalid_map")
    return Grid(np.array([list(row) for row in rows], np.uint8)), ref
