"""Metric corner calibration. Pure, local fit; never commands hardware."""

import hashlib
import json
from dataclasses import dataclass

import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from . import kinematics as k
from . import perception, target


def matrix(xyz, R):
    t = np.eye(4)
    t[:3, :3] = R
    t[:3, 3] = xyz
    return t


def tool(q):
    x, y, z, p, r = k.fk(q, (0, 0))
    return matrix([x, y, z], perception.ry(p) @ Rotation.from_rotvec([-r, 0, 0]).as_matrix())


def inverse(t):
    return matrix(-t[:3, :3].T @ t[:3, 3], t[:3, :3].T)


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, allow_nan=False, sort_keys=True).encode()).hexdigest()


@dataclass(frozen=True)
class Lens:
    size: tuple  # width, height
    K: np.ndarray
    D: np.ndarray

    def __post_init__(self):
        w, h = self.size
        if (
            not (w > 0 and h > 0)
            or self.K.shape != (3, 3)
            or self.D.size not in (4, 5, 8)
            or not np.isfinite(self.K).all()
            or not np.isfinite(self.D).all()
            or min(self.K[0, 0], self.K[1, 1]) < 0.2 * w
            or not np.allclose(self.K[2], [0, 0, 1])
            or not (0 < self.K[0, 2] < w and 0 < self.K[1, 2] < h)
        ):
            raise ValueError("invalid camera intrinsics")

    def record(self):
        return {"size": list(self.size), "K": self.K.tolist(), "D": self.D.tolist()}

    @classmethod
    def load(cls, data):
        return cls(tuple(data["size"]), np.array(data["K"], float), np.array(data["D"], float))

    def project(self, T, points):
        extrinsic = inverse(T)
        return cv2.projectPoints(
            np.array(points, dtype=float),
            cv2.Rodrigues(extrinsic[:3, :3])[0],
            extrinsic[:3, 3],
            self.K,
            self.D,
        )[0].reshape(-1, 2)

    def rays(self, uv):
        xy = cv2.undistortPoints(np.asarray(uv, float).reshape(-1, 1, 2), self.K, self.D).reshape(
            -1, 2
        )
        return np.column_stack((xy, np.ones(len(xy))))


def intrinsics(detections, face="floor"):
    # Each image must contain the SAME flat panel, freely moved between shots.
    if len(detections) < 12 or len({a.shape for a in detections}) != 1:
        raise ValueError("need 12+ same-resolution lens views")
    obj = []
    img = []
    for a in detections:
        keep = np.repeat([i in target.marker_ids(face) for i in a.ids], 4)
        if keep.sum() < 32:
            raise ValueError("show at least eight markers on the selected flat panel")
        xyz = a.xyz(target.SEAM)[keep]
        obj.append(
            np.column_stack(
                (xyz[:, 1], xyz[:, 0 if face == "floor" else 2], np.zeros(len(xyz)))
            ).astype(np.float32)
        )
        img.append(a.uv[keep].astype(np.float32))
    size = detections[0].shape[::-1]
    rms, K, D, rots, _ = cv2.calibrateCamera(obj, img, size, None, None, flags=cv2.CALIB_FIX_K3)
    normals = np.array([cv2.Rodrigues(v)[0][:, 2] for v in rots])
    if not rms < 1.2 or np.min(np.ptp(normals[:, :2], axis=0)) < 0.35:
        raise ValueError("poor intrinsic fit: vary tilt in both directions and focus")
    return Lens(size, K, D.ravel()), float(rms)


def pose(d, lens, seam):
    if d.shape != lens.size[::-1] or min(d.counts.values()) < 3:
        raise ValueError("need at least three markers per panel at calibrated resolution")
    xyz = d.xyz(seam)
    ok, r, t, idx = cv2.solvePnPRansac(
        xyz, d.uv, lens.K, lens.D, iterationsCount=250, reprojectionError=2.5, confidence=0.999
    )
    if not ok or len(idx) < 0.85 * len(xyz):
        raise ValueError("corner target inconsistent or out of focus")
    idx = idx.ravel()
    r, t = cv2.solvePnPRefineLM(xyz[idx], d.uv[idx], lens.K, lens.D, r, t)
    transform = inverse(matrix(t.ravel(), cv2.Rodrigues(r)[0]))
    if np.min((xyz - transform[:3, 3]) @ transform[:3, 2]) <= 0:
        raise ValueError("corner behind camera")
    return transform, idx


@dataclass(frozen=True)
class Sample:
    q: tuple
    front: target.Detections
    wrist: target.Detections
    depth: np.ndarray


def p95(x):
    return float(np.percentile(x, 95))


def jaw_offset(measurements):
    # Manual caliper readings, not a command to squeeze a reference object.
    m = np.asarray(measurements, float)
    if (
        m.ndim != 2
        or m.shape[1] != 2
        or len(m) < 3
        or not np.isfinite(m).all()
        or np.ptp(m[:, 1]) < 0.025
    ):
        raise ValueError("need three angle/gap pairs spanning at least 25 mm")
    offset = np.median([k.angle(gap) - q for q, gap in m])
    error = max(abs(k.width(q + offset) - gap) for q, gap in m)
    if abs(offset) > 0.15 or error > 0.002:
        raise ValueError("jaw geometry/zero inconsistent")
    return float(offset), float(error * 1000)


def fit(samples, front, wrist, seam, identity, gauges):
    """Fit front and wrist transforms and the first three encoder offsets.

    Roll index is independently referenced: its zero and a rotation of the
    wrist mount are a gauge freedom. The last two poses are always held out.
    """
    if not 0.22 <= seam <= 0.40 or len(samples) < 10 or not identity:
        raise ValueError("need surveyed seam, device binding, 8 training and 2 validation poses")
    q = np.array([s.q for s in samples], float)
    if (
        q.shape != (len(samples), 5)
        or not np.isfinite(q).all()
        or np.any(q < np.array(k.LIMITS)[:, 0])
        or np.any(q > np.array(k.LIMITS)[:, 1])
    ):
        raise ValueError("invalid joint state")
    if np.any(np.ptp(q[:-2, :4], axis=0) < [0.22, 0.28, 0.2, 0.55]) or any(
        min(np.linalg.norm(v[:4] - a[:4]) for a in q[:i]) < 0.05 for i, v in enumerate(q) if i
    ):
        raise ValueError("insufficient distinct arm poses or joint coverage")
    jaw, jaw_err = jaw_offset(gauges)
    train, test = samples[:-2], samples[-2:]
    views = []
    fixed = []
    for s in train:
        front_pose, _ = pose(s.front, front, seam)
        fixed.append(front_pose)
        camera, idx = pose(s.wrist, wrist, seam)
        views.append((s.q, s.wrist.xyz(seam)[idx], s.wrist.uv[idx], inverse(tool(s.q)) @ camera))
    F = matrix(
        np.median([v[:3, 3] for v in fixed], axis=0),
        Rotation.from_matrix([v[:3, :3] for v in fixed]).mean().as_matrix(),
    )

    def unpack(p):
        return matrix(p[:3], Rotation.from_rotvec(p[3:6]).as_matrix()), np.r_[p[6:], 0, jaw]

    def residual(p):
        C, offset = unpack(p)
        return np.concatenate(
            [
                (wrist.project(tool(np.array(a) + offset) @ C, xyz) - uv).flatten()
                for a, xyz, uv, _ in views
            ]
        )

    guess = views[0][3]
    x0 = np.r_[guess[:3, 3], Rotation.from_matrix(guess[:3, :3]).as_rotvec(), 0.0, 0.0, 0.0]
    fit = least_squares(residual, x0, loss="soft_l1", f_scale=0.8, max_nfev=150, x_scale="jac")
    C, offset = unpack(fit.x)
    condition = float(np.linalg.cond(fit.jac))
    if (
        not fit.success
        or not condition < 3000
        or max(abs(offset[:3])) > 0.12
        or np.linalg.norm(C[:3, 3]) > 0.18
        or not 0.01 < F[2, 3] < 0.35
        or np.linalg.norm(F[:3, 3]) > 0.45
    ):
        raise ValueError("unstable fit or implausible mounting/zero correction")
    errors = {key: [] for key in ("front_px", "wrist_px", "depth_mm", "wrist_plane_mm")}
    for s in test:
        W = tool(np.array(s.q) + offset) @ C
        for d, lens, T, key in [(s.front, front, F, "front_px"), (s.wrist, wrist, W, "wrist_px")]:
            pose(d, lens, seam)  # require a complete independent detection
            xyz = d.xyz(seam)
            errors[key].extend(np.linalg.norm(lens.project(T, xyz) - d.uv, axis=1))
        if s.depth.shape != s.front.shape:
            raise ValueError("unaligned depth")
        # Compare independent RGB-D points with the surveyed 3-D target.
        uv = s.front.uv
        u, v = np.rint(uv).astype(int).T
        z = s.depth[v, u]
        good = np.isfinite(z) & (z > 0) & (z < 1)
        for marker_face in target.FACES:
            on_face = np.repeat([i in target.marker_ids(marker_face) for i in s.front.ids], 4)
            if (good & on_face).sum() < max(10, 0.5 * on_face.sum()):
                raise ValueError("insufficient valid depth on " + marker_face)
        world = front.rays(uv[good]) * z[good, None] @ F[:3, :3].T + F[:3, 3]
        errors["depth_mm"].extend(1000 * np.linalg.norm(world - s.front.xyz(seam)[good], axis=1))
        # No wrist depth: only intersect known marker rays with their own plane.
        xyz = s.wrist.xyz(seam)
        rays = wrist.rays(s.wrist.uv) @ W[:3, :3].T
        axis = np.where(xyz[:, 2] == 0, 2, 0)
        indices = (np.arange(len(xyz)), axis)
        denom = rays[indices]
        if np.min(abs(denom)) < 0.04:
            raise ValueError("grazing wrist rays")
        length = (xyz[indices] - W[axis, 3]) / denom
        hit = W[:3, 3] + rays * length[:, None]
        errors["wrist_plane_mm"].extend(1000 * np.linalg.norm(hit - xyz, axis=1))
    metrics = {key: p95(values) for key, values in errors.items()}
    if any(not value <= (5 if name.endswith("mm") else 2.5) for name, value in metrics.items()):
        raise ValueError(f"held-out residuals failed: {metrics}")
    record = {
        "schema": 1,
        "device_hash": fingerprint(identity),
        "seam_m": seam,
        "front": front.record(),
        "wrist": wrist.record(),
        "base_from_front": F.tolist(),
        "tool_from_wrist": C.tolist(),
        "joint_add_rad": offset.tolist(),
        "validation_p95": metrics,
        "jaw_max_mm": jaw_err,
        "condition": condition,
        "poses": len(samples),
        "motion_enabled": False,
    }
    return {**record, "sha256": fingerprint(record)}


def checked_transforms(record, identity, q):
    data = dict(record)
    if (
        data.pop("sha256", None) != fingerprint(data)
        or data["device_hash"] != fingerprint(identity)
        or data["schema"] != 1
    ):
        raise ValueError("profile changed or wrong device")
    corrected = np.array(q) + data["joint_add_rad"]
    if not all(lo <= v <= hi for v, (lo, hi) in zip(corrected, k.LIMITS, strict=True)):
        raise ValueError("corrected pose outside limits")
    return corrected, np.array(data["base_from_front"]), tool(corrected) @ data["tool_from_wrist"]
