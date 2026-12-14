"""Opt-in disarmed sensor producer for Studio. The web server cannot start it."""

import argparse
import base64
import fcntl
import json
import os
import time
from contextlib import ExitStack
from pathlib import Path

from .telemetry import STATE_DIR, publish


def image(frame):
    import cv2

    h, w = frame.shape[:2]
    if w > 800:
        frame = cv2.resize(frame, (800, round(800 * h / w)), interpolation=cv2.INTER_AREA)
    ok, data = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 86])
    if not ok:
        raise ValueError("image encoding failed")
    return base64.b64encode(data).decode()


def depth_image(depth):
    import cv2
    import numpy as np

    valid = np.isfinite(depth) & (depth > 0)
    scaled = np.where(valid, np.clip(1 - depth / 1.5, 0, 1), 0)
    result = cv2.applyColorMap(np.uint8(255 * scaled), cv2.COLORMAP_TURBO)
    result[~valid] = 0
    return image(result)


def watch(cfg, source, file, candidate=None):
    from . import bench, calibration

    bench.endpoints(cfg, bench.inventory(), source)
    with ExitStack() as resources:
        bus = front = wrist = None
        if source in ("ticks", "pose"):
            bus = resources.enter_context(bench.open_bus(cfg))
            bench.read_ticks(bus)
        if source in ("wrist", "pose"):
            wrist = bench.open_wrist(cfg)
            resources.callback(wrist.release)
        if source in ("front", "pose"):
            front = bench.open_front(cfg)
            resources.callback(front.stop)
        print(
            "Observation only. Keep the arm supported and torque off. Ctrl-C stops the feed.",
            flush=True,
        )
        seq = 0
        previous = None
        while True:
            seq += 1
            start = time.monotonic()
            data = {"version": 1, "timestamp": time.time(), "seq": seq}
            if bus is not None:
                ticks = bench.read_ticks(bus)
                data["ticks"] = ticks
                if source == "pose" or all(type(n) is int for n in cfg.get("zero_ticks", [None])):
                    q = bench.angles(cfg, ticks)
                    if candidate is not None:
                        q, _, _ = calibration.checked_transforms(candidate, cfg, q)
                        data["calibrated"] = True
                    data["q"] = q.tolist()
            if front is not None:
                rgb, depth, stamp = bench.rgbd(front)
                if previous and any(a <= b for a, b in zip(stamp, previous)):
                    raise ValueError("front timestamp did not advance")
                previous = stamp
                data["front"] = image(rgb)
                data["depth"] = depth_image(depth)
            if wrist is not None:
                data["wrist"] = image(bench.wrist_image(wrist))
            if time.monotonic() - start > 0.5:
                raise ValueError("monitoring source timed out")
            publish(file, data)
            time.sleep(max(0, 0.1 - (time.monotonic() - start)))


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", required=True, type=Path)
    p.add_argument("--source", required=True, choices=["ticks", "front", "wrist", "pose"])
    p.add_argument("--candidate", type=Path)
    p.add_argument("--target", choices=["usb", "robot"], default="usb")
    args = p.parse_args()
    file = STATE_DIR / (args.target + ".json")
    cfg = json.loads(args.config.read_text())
    candidate = json.loads(args.candidate.read_text()) if args.candidate else None
    file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with file.with_suffix(".lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            p.error("watcher already running")
        if file.is_symlink() or (
            file.exists() and (not file.is_file() or time.time() - file.stat().st_mtime < 2)
        ):
            p.error("feed in use or invalid output")
        try:
            watch(cfg, args.source, file, candidate)
        except KeyboardInterrupt:
            pass
        finally:
            # A normal stop should not retain the last USB images.
            file.unlink(missing_ok=True)
