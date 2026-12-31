"""Time-limited local preview lens calibration. Persist corners, never pictures."""

import base64
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import robotctl
import setup_guide as guide


def detect(encoded):
    import cv2
    import numpy as np
    from astra_amp import target

    frame = cv2.imdecode(
        np.frombuffer(base64.b64decode(encoded), np.uint8), cv2.IMREAD_GRAYSCALE
    )
    if frame is None or frame.shape != (480, 640):
        raise ValueError("Unexpected picture size. Check the camera service.")
    try:
        d = target.detect(frame)
    except ValueError:
        raise ValueError("Show just one flat FLOOR page.") from None
    if d.counts["upright"]:
        raise ValueError("Use page 1 marked FLOOR, not the second page.")
    if len(d.ids) < 8:
        raise ValueError(
            "I see too few squares. Face the print toward the lens in good light. Stay outside the robot’s reach."
        )
    # Compare the same four locations even when different markers are visible.
    xyz = d.xyz(target.SEAM)
    H, _ = cv2.findHomography(xyz[:, :2], d.uv, cv2.RANSAC, 3)
    if H is None:
        raise ValueError("Keep the paper flat and still.")
    outline = np.array([target.corners(i)[j, :2] for j, i in enumerate((0, 7, 47, 40))])
    box = cv2.perspectiveTransform(outline[None], H)[0]
    if not np.isfinite(box).all() or cv2.contourArea(box.astype("float32")) < 18000:
        raise ValueError(
            "The pattern looks small. If a larger view would put the sheet within the robot’s reach, pause."
        )
    if (box < 2).any() or (box > [638, 478]).any():
        raise ValueError("Move the page back a little. Keep all four corners in view.")
    return {"ids": d.ids, "uv": d.uv.tolist(), "box": box.tolist()}


def distance(a, b):
    import numpy as np

    return np.linalg.norm(np.subtract(a["box"], b["box"]), axis=1).mean()


def fit(samples):
    import numpy as np
    from astra_amp import target

    detections = [
        target.Detections(s["ids"], np.array(s["uv"]), (480, 640)) for s in samples
    ]
    size, K, D, rms = target.fit_lens(detections[:-1])
    if not (
        128 <= min(K[0, 0], K[1, 1])
        and max(K[0, 0], K[1, 1]) <= 2000
        and 0 < K[0, 2] < 640
        and 0 < K[1, 2] < 480
        and np.isfinite(D).all()
    ):
        raise ValueError("implausible lens")
    # Last view was not used to estimate the lens.
    error = check_view(detections[-1], K, D)
    if error > 2.5:
        raise ValueError("check failed")
    return {
        "size": size,
        "K": K.tolist(),
        "D": D.tolist(),
        "rms": rms,
        "check_px": error,
    }


def check_view(check, K, D):
    import cv2
    import numpy as np
    from astra_amp import target

    xyz = check.xyz(target.SEAM)
    ok, r, t = cv2.solvePnP(xyz, check.uv, K, D)
    if not ok:
        raise ValueError("no check pose")
    projected = cv2.projectPoints(xyz, r, t, K, D)[0].reshape(-1, 2)
    error = float(np.percentile(np.linalg.norm(projected - check.uv, axis=1), 95))
    if not np.isfinite(error):
        raise ValueError("invalid check")
    return error


def verify(state, shot):
    import cv2
    import numpy as np
    from astra_amp import target

    part = state["todo"].pop(0)
    saved = state["saved"][part]
    try:
        view = target.Detections(shot["ids"], np.array(shot["uv"]), (480, 640))
        error = check_view(view, np.array(saved["K"]), np.array(saved["D"]))
        saved["suspect"] = error > 2.5
    except (ValueError, cv2.error):
        saved["suspect"] = True
    hint = (
        "This picture did not match. Check the sheet is flat, then recheck or redo the lens."
        if saved["suspect"]
        else "This picture agrees with the saved lens."
    )
    state.update(
        work={}, run=None, checking=False, hint=part.capitalize() + ": " + hint
    )


def accept(state, shot, previous):
    samples = state["work"]["samples"]
    if previous is None or distance(shot, previous) > 4:
        state["hint"] = "Hold still for a moment…"
    elif state.get("checking"):
        verify(state, shot)
    elif any(distance(s, shot) < 24 for s in samples):
        state["hint"] = (
            "Already seen. Move the sheet a hand-width or tilt it a little more."
        )
    else:
        samples.append(shot)
        state["hint"] = "Got it! Try the next position."
        if len(samples) == guide.VIEWS:
            import cv2

            try:
                result = fit(samples)
            except (ValueError, cv2.error):
                state.update(
                    run=None,
                    work={},
                    hint="The pictures did not agree. Try this camera again with better light and more tilt in both directions.",
                )
                return
            guide.finish(state, source=state["work"]["source"], **result)


def scan(run):
    import cv2

    cv2.setNumThreads(1)
    previous = None
    stamp = 0
    while True:
        state = guide.load()
        if state.get("run") != run or guide.step(state) != "scanning":
            return
        status = robotctl.summary()
        if status["busy"] or status["wheel_permit"]:
            raise RuntimeError("busy")
        part = state["todo"][0]
        frame = guide.preview(part)
        if (
            not frame
            or frame.get("source") != state["work"]["source"]
            or part not in status["previews"]
        ):
            return
        if frame["timestamp"] > stamp:
            stamp = frame["timestamp"]
            try:
                shot = detect(frame[part])
                hint = ""
            except ValueError as exc:
                shot, hint = None, str(exc)
            with guide.edit() as state:
                if state.get("run") != run or guide.step(state) != "scanning":
                    return
                if shot:
                    accept(state, shot, previous)
                else:
                    state["hint"] = hint
                previous = shot
        time.sleep(0.35)


def main(run):
    try:
        scan(run)
    finally:
        with guide.edit() as state:
            if state.get("run") == run:
                state.update(
                    run=None,
                    hint="Scan paused. Check the live picture, then say “continue” in the robot chat.",
                )


if __name__ == "__main__":
    main(sys.argv[1])
