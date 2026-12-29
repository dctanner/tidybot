"""One explicitly bound, preview-only camera. No serial devices or recordings."""

import argparse
import hashlib
import math
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "models/astra_amp"))
from astra_amp import telemetry, watch

WIDTH, HEIGHT = 640, 480
INTERVAL = 0.20


def publish(view, stamp, frame, depth=None):
    if frame is None or frame.shape != (HEIGHT, WIDTH, 3):
        raise ValueError("unexpected camera profile")
    sample = {"version": 1, "timestamp": stamp, "seq": int(stamp * 1e6)}
    # Bind the preview lens result to the actual producer, not a config file
    # that may already have been edited since the camera was opened.
    key = "GEMINI_SERIAL" if view == "front" else "WRIST_CAMERA"
    if key in os.environ:
        source = f"v1:{view}:{os.environ[key]}:{WIDTH}x{HEIGHT}:MJPG"
        sample["source"] = hashlib.sha256(source.encode()).hexdigest()
    sample[view] = watch.image(frame)
    if depth is not None:
        sample["depth"] = watch.depth_image(depth)
    if not 0 <= time.time() - stamp < 0.5:
        # The wall clock can step on boot. Discard just this exposure.
        return False
    telemetry.publish(Path(os.environ["RUNTIME_DIRECTORY"]) / "preview.json", sample)
    return True


def front(serial):
    import cv2
    import numpy as np
    import pyorbbecsdk as ob

    # Keep the native context alive for the entire capture session.
    ctx = ob.Context()
    device = ctx.query_devices().get_device_by_serial_number(serial)
    info = device.get_device_info()
    if info.get_serial_number() != serial or "Gemini 335" not in info.get_name():
        raise ValueError("wrong front camera")
    pipe = ob.Pipeline(device)
    config = ob.Config()
    config.enable_video_stream(
        ob.OBStreamType.COLOR_STREAM, WIDTH, HEIGHT, 15, ob.OBFormat.MJPG
    )
    config.enable_video_stream(
        ob.OBStreamType.DEPTH_STREAM, WIDTH, HEIGHT, 15, ob.OBFormat.Y16
    )
    config.set_align_mode(ob.OBAlignMode.SW_MODE)
    pipe.enable_frame_sync()
    # Passive stereo only. Do not raise the board's USB current limit.
    laser = ob.OBPropertyID.OB_PROP_LASER_CONTROL_INT
    device.set_int_property(laser, 0)
    if device.get_int_property(laser) != 0:
        raise RuntimeError("could not select passive depth")
    pipe.start(config)
    try:
        previous = 0
        last = time.monotonic()
        while time.monotonic() - last < 5:
            frames = pipe.wait_for_frames(400)
            if not frames:
                continue
            rgb, z = frames.get_color_frame(), frames.get_depth_frame()
            if not rgb or time.monotonic() - last < INTERVAL:
                continue
            stamp = rgb.get_system_timestamp_us() / 1e6
            if (
                not 0 <= time.time() - stamp < 0.35
                or rgb.get_timestamp_us() <= previous
            ):
                continue
            previous = rgb.get_timestamp_us()
            frame = cv2.imdecode(
                np.frombuffer(rgb.get_data(), np.uint8), cv2.IMREAD_COLOR
            )
            depth = None
            if (
                z
                and abs(z.get_timestamp_us() - previous) < 30000
                and (z.get_width(), z.get_height()) == (WIDTH, HEIGHT)
            ):
                scale = z.get_depth_scale() / 1000
                raw = np.frombuffer(z.get_data(), np.uint16).reshape(HEIGHT, WIDTH)
                if math.isfinite(scale) and scale > 0 and 0 < raw.max() * scale <= 200:
                    depth = raw.astype(np.float32) * scale
                    stamp = min(stamp, z.get_system_timestamp_us() / 1e6)
            if publish("front", stamp, frame, depth):
                last = time.monotonic()
        raise TimeoutError("no fresh front frames")
    finally:
        pipe.stop()


def wrist(alias):
    import cv2

    path = Path(alias)
    if (
        path.parent != Path("/dev/v4l/by-id")
        or not path.name.endswith("-video-index0")
        or not path.is_symlink()
        or not path.resolve().name.startswith("video")
        or path.resolve().parent != Path("/dev")
        or not path.is_char_device()
    ):
        raise ValueError("bind a stable wrist camera video alias")
    camera = cv2.VideoCapture(str(path), cv2.CAP_V4L2)
    try:
        if not camera.isOpened():
            raise ValueError("wrist camera unavailable")
        camera.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)
        camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        last = time.monotonic()
        while time.monotonic() - last < 5:
            # Drain continuously so the next preview is not a queued old exposure.
            stamp = time.time()
            if not camera.grab():
                raise ValueError("wrist capture failed")
            if time.monotonic() - last >= INTERVAL:
                ok, frame = camera.retrieve()
                if not ok:
                    raise ValueError("wrist decode failed")
                if publish("wrist", stamp, frame):
                    last = time.monotonic()
        raise TimeoutError("no fresh wrist frames")
    finally:
        camera.release()


if __name__ == "__main__":
    import cv2

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("view", choices=["front", "wrist"])
    view = parser.parse_args().view
    cv2.setNumThreads(1)
    if view == "front":
        front(os.environ["GEMINI_SERIAL"])
    else:
        wrist(os.environ["WRIST_CAMERA"])
