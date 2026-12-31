"""Static, two-plane preview registration. No hardware or actuator interfaces.

The same two marker grids as the bench corner, on one folded landscape A4.
Coordinates: metres from the base of the full A4 fold. +x away from the opening, +y toward panel 1. This is not the base frame.
One placement constrains a *local* pinhole approximation, not a distortion
profile, hand-eye transform, encoder offsets or a verified base frame.
"""

import cv2
import numpy as np
from astra_amp import target

METHOD = "upright_a4_v2"
MIN_TAGS = 8


def corners(marker):
    face, center = target.layout(marker)
    u, v = (center + target.SIZE / 2 * np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])).T
    left = face == "floor"
    depth = (v if left else target.HEIGHT - v) / np.sqrt(2)
    # The 190 mm grid is centred on the 210 mm sheet: 10 mm below and above.
    z = (target.BOOK_HEIGHT + target.WIDTH) / 2 - u
    return np.column_stack((-depth, depth if left else -depth, z))


def shared(frames):
    ids = sorted(set.intersection(*(set(f) for f in frames)))
    if (
        min(sum(m in target.marker_ids(face) for m in ids) for face in target.FACES)
        < MIN_TAGS
    ):
        raise ValueError(
            "Keep both pages visible. I need eight clear codes on each side."
        )
    uv = np.array([[f[m] for m in ids] for f in frames], dtype=float)
    if (
        not np.isfinite(uv).all()
        or np.percentile(np.linalg.norm(uv - uv[0], axis=-1), 95) > 1.5
    ):
        raise ValueError("The pattern shifted. Leave the book still for a moment.")
    return ids, uv


def solve(frames, part, saved=None):
    """Reserve whole tags on both panels and a fresh frame for validation."""
    ids, uv = shared(frames)
    xyz = np.array([corners(m) for m in ids])
    held = np.zeros(len(ids), bool)
    for face in target.FACES:
        group = np.array([i for i, m in enumerate(ids) if m in target.marker_ids(face)])
        held[group[1::4]] = True
        span = np.ptp(xyz[group[~held[group]]].reshape(-1, 3), axis=0)
        if span[0] < 0.035 or span[2] < 0.075:
            raise ValueError(
                "I need codes spread across each page. Check for glare or blocked corners."
            )
    x = xyz[~held].reshape(-1, 3)
    y = np.median(uv[:-1, ~held], axis=0).reshape(-1, 2)
    if saved is None:
        # Two perpendicular planes constrain focal length and pose. Do not try
        # to estimate free principal point or lens distortion from one view.
        K = np.array([[400.0, 0, 319.5], [0, 400.0, 239.5], [0, 0, 1.0]])
        flags = (
            cv2.CALIB_USE_INTRINSIC_GUESS
            | cv2.CALIB_FIX_PRINCIPAL_POINT
            | cv2.CALIB_FIX_ASPECT_RATIO
            | cv2.CALIB_ZERO_TANGENT_DIST
            | cv2.CALIB_FIX_K1
            | cv2.CALIB_FIX_K2
            | cv2.CALIB_FIX_K3
        )
        rms, K, D, rs, ts, sigma, _, _ = cv2.calibrateCameraExtended(
            [x.astype("f")], [y.astype("f")], (640, 480), K, None, flags=flags
        )
        r, t = rs[0], ts[0]
        if not (
            128 < K[0, 0] < 2000 and 0 <= sigma[1, 0] < 0.05 * K[0, 0] and rms < 1.2
        ):
            raise ValueError(
                "The fit is uncertain. Check the 90° fold, print size and lighting."
            )
    else:
        K, D = (
            np.asarray(saved.get("K"), float),
            np.asarray(saved.get("D"), float).ravel(),
        )
        if not (
            K.shape == (3, 3)
            and D.size in (4, 5, 8, 12, 14)
            and np.isfinite(K).all()
            and np.isfinite(D).all()
            and 128 <= min(K[0, 0], K[1, 1]) <= max(K[0, 0], K[1, 1]) <= 2000
        ):
            raise ValueError("Missing or invalid camera model. Redo this camera.")
        ok, r, t = cv2.solvePnP(x, y, K, D)
        if not ok:
            raise ValueError("I can’t check this view. Check both pages and the fold.")
    R = cv2.Rodrigues(r)[0]
    pos = (-R.T @ t).ravel()
    if not (
        np.isfinite(pos).all()
        and -pos[0] > abs(pos[1])
        and (xyz @ R[2] + t[2, 0] > 0).all()
    ):
        raise ValueError(
            "Face the open book toward the camera. Check the left and right pages."
        )
    if part == "front" and not (
        0.42 < -pos[0] < 0.65 and abs(pos[1]) < 0.08 and 0.005 < pos[2] < 0.22
    ):
        raise ValueError(
            "Check the spine is centred 600 mm ahead of the shoulder, on the same surface."
        )
    predicted = cv2.projectPoints(xyz.reshape(-1, 3), r, t, K, D)[0].reshape(-1, 4, 2)
    error = np.linalg.norm(predicted - uv[-1], axis=-1)
    checks = [
        float(np.percentile(error[held & (np.array(ids) // 100 == side)], 95))
        for side in (0, 1)
    ]
    if (
        not np.isfinite(error).all()
        or max(checks) > 2.5
        or np.percentile(error, 95) > 2.5
    ):
        raise ValueError(
            "The check codes didn’t line up. Check the print and the square corner before retrying."
        )
    return {
        "method": METHOD,
        "size": [640, 480],
        "K": K.tolist(),
        "D": D.ravel().tolist(),
        "book_from_camera": {"rotation": R.T.tolist(), "position_m": pos.tolist()},
        "tags": len(ids),
        "withheld": int(held.sum()),
        "check_px": max(checks),
    }
