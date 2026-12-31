"""Read-only preview alignment with one stationary two-page target. No photos saved."""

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
        raise ValueError(
            "Show just one pair of pages. Check for reflections."
        ) from None
    return dict(zip(d.ids, d.uv.reshape(-1, 4, 2), strict=True))


def observe(state, frames, shot, stamp):
    import cv2

    import fixed_book as book

    work = state["work"]
    part = state["todo"][0]
    work.update(
        seen=[sum(int(m // 100) == side for m in shot) for side in (0, 1)],
        at=stamp,
        dots=[
            [int(m // 100), *[round(float(x)) for x in points.mean(axis=0)]]
            for m, points in shot.items()
        ],
    )
    try:
        book.shared([*frames, shot])
    except ValueError as exc:
        frames.clear()
        if part == "wrist" and min(work["seen"]) < book.MIN_TAGS:
            work["placement_retry"] = True
        work["stable"] = 0
        state["hint"] = str(exc)
        return
    frames.append(shot)
    work["stable"] = len(frames)
    state["hint"] = "Both pages visible. Leave them in place."
    if len(frames) < guide.BURST:
        return
    saved = state["saved"][part] if state.get("checking") else None
    try:
        result = book.solve(frames, part, saved)
    except (ValueError, cv2.error) as exc:
        state.update(
            run=None,
            hint=str(exc)
            if isinstance(exc, ValueError)
            else "I couldn’t align both pages. Check the fold and try again.",
        )
        if saved is not None:
            saved["suspect"] = True
        return
    if saved is not None:
        saved["suspect"] = False
        state["todo"].pop(0)
        state.update(
            work={},
            run=None,
            checking=False,
            hint="The check codes agree with your saved camera model.",
        )
        return
    run, wrist = state["run"], work.get("next_source")
    guide.finish(state, source=work["source"], **result)
    if part == "front" and wrist and state["todo"][:1] == ["wrist"]:
        state.update(
            work={"source": wrist},
            run=run,
            started=time.time(),
            hint="Front saved. Checking the hand camera with the same book.",
        )
    else:
        state["hint"] = (
            f"{result['tags']} codes aligned. Check error: {result['check_px']:.1f} px."
        )


def scan(run):
    import cv2

    cv2.setNumThreads(1)
    part = None
    frames = []
    stamp = 0
    while True:
        state = guide.load()
        if state.get("run") != run or guide.step(state) != "scanning":
            return
        status = robotctl.summary()
        if status["busy"] is not False or status["wheel_permit"] is not False:
            raise RuntimeError("busy")
        if state["todo"][0] != part:
            part = state["todo"][0]
            frames.clear()
            stamp = state["started"]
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
                shot = None
                hint = str(exc)
            if len(frames) == guide.BURST - 1:
                status = robotctl.summary()
                if (
                    status["busy"] is not False
                    or status["wheel_permit"] is not False
                    or guide.preview(part).get("source") != frame["source"]
                ):
                    return
            with guide.edit() as state:
                if (
                    state.get("run") != run
                    or guide.step(state) != "scanning"
                    or state["todo"][0] != part
                ):
                    return
                if shot is not None:
                    observe(state, frames, shot, stamp)
                else:
                    frames.clear()
                    state.update(hint=hint)
                    state["work"].update(stable=0, seen=[0, 0], dots=[])
        time.sleep(0.35)


def main(run):
    try:
        scan(run)
    finally:
        with guide.edit() as state:
            if state.get("run") == run:
                hint = state.get("hint", "")
                if not state["work"].get("seen") or state["work"].get("stable"):
                    hint = "Scan paused. Check the live picture, then say “continue” in the robot chat."
                state.update(run=None, hint=hint)
                state["work"].update(dots=[], stable=0)


if __name__ == "__main__":
    main(sys.argv[1])
