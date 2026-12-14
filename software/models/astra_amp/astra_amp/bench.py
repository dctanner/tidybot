"""Bench observation only. No write-register instruction, actuator or wheel API."""

import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import serial

from .calibration import fingerprint
from .kinematics import LIMITS
from .model import NAMES


def inventory():
    def aliases(device):
        return sorted(
            str(p) for p in Path("/dev", device, "by-id").glob("*") if p.is_symlink() and p.exists()
        )

    usb = []
    for path in Path("/sys/bus/usb/devices").glob("*"):
        try:
            if (path / "idVendor").read_text().strip().lower() == "2bc5":
                usb.append(
                    {
                        "name": (path / "product").read_text().strip(),
                        "serial": (path / "serial").read_text().strip(),
                    }
                )
        except OSError:
            continue
    return {
        "backend": "bench",
        "motion_enabled": False,
        "uvc": aliases("v4l"),
        "arm_adapters": aliases("serial"),
        "orbbec": usb,
    }


def endpoints(cfg, devices, mode="pose"):
    if mode not in ("ticks", "front", "wrist", "pose"):
        raise ValueError("unsupported measurement mode")
    if mode in ("ticks", "pose") and cfg.get("arm") not in devices["arm_adapters"]:
        raise ValueError("missing or unbound stable USB alias")
    if mode in ("wrist", "pose") and cfg.get("wrist") not in devices["uvc"]:
        raise ValueError("missing or unbound wrist alias")
    matches = [
        d
        for d in devices["orbbec"]
        if d["serial"] and d["serial"] == cfg.get("gemini_serial") and "335" in d["name"]
    ]
    if mode in ("front", "pose") and len(matches) != 1:
        raise ValueError("require one bound Gemini 335")
    if mode in ("front", "wrist"):
        return
    if cfg.get("joints") != list(NAMES):
        raise ValueError("confirm servo order: IDs 1 through 5")
    if cfg.get("torque_off_confirmed") is not True:
        raise ValueError("support arm and verify torque disabled before sampling")


def read_packet(port, servo, register):
    # Direct Feetech bus. Restrict both the addresses and the opcode.
    if servo not in range(1, 6) or register not in (40, 56):
        raise ValueError("not a permitted feedback register")
    length = 1 if register == 40 else 2
    body = bytes([servo, 4, 2, register, length])
    packet = b"\xff\xff" + body + bytes([~sum(body) & 255])
    if port.write(packet) != len(packet):
        raise ValueError("feedback request incomplete")
    reply = port.read(6 + length)
    if (
        len(reply) != 6 + length
        or reply[:5] != bytes([255, 255, servo, length + 2, 0])
        or sum(reply[2:]) & 255 != 255
    ):
        raise ValueError("servo fault, checksum, identity or timeout")
    return int.from_bytes(reply[5:-1], "little")


def read_ticks(port):
    result = []
    for servo in range(1, 6):
        if read_packet(port, servo, 40) != 0:
            raise ValueError("torque enabled: abort read-only session")
        value = read_packet(port, servo, 56)
        if not 0 <= value < 4096:
            raise ValueError("invalid single-turn position")
        result.append(value)
    return result


def angles(cfg, ticks):
    zero = cfg["zero_ticks"]
    direction = cfg["directions"]
    if (
        len(zero) != 5
        or len(direction) != 5
        or not all(type(n) is int and 0 <= n < 4096 for n in zero)
        or any(type(n) is not int or abs(n) != 1 for n in direction)
    ):
        raise ValueError("independently reference all five zeros and directions")
    q = (
        (((np.asarray(ticks) - zero + 2048) % 4096) - 2048)
        * np.asarray(direction)
        * (2 * math.pi / 4096)
    )
    if not all(lo <= a <= hi for a, (lo, hi) in zip(q, LIMITS, strict=True)):
        raise ValueError("feedback outside joint limits")
    return q


def open_bus(cfg):
    path = cfg["arm"]
    if not Path(path).resolve().name.startswith(("ttyUSB", "ttyACM")):
        raise ValueError("not USB serial")
    port = serial.Serial(None, 1_000_000, timeout=0.035, write_timeout=0.035, exclusive=True)
    port.dtr = False
    port.rts = False
    port.port = path
    port.open()
    return port


def open_front(cfg):
    import pyorbbecsdk as ob

    devices = ob.Context().query_devices()
    device = devices.get_device_by_serial_number(cfg["gemini_serial"])
    info = device.get_device_info()
    if info.get_serial_number() != cfg["gemini_serial"] or "335" not in info.get_name():
        raise ValueError("wrong front camera")
    pipe = ob.Pipeline(device)
    config = ob.Config()
    config.enable_video_stream(ob.OBStreamType.COLOR_STREAM, 1280, 720, 30, ob.OBFormat.MJPG)
    config.enable_video_stream(ob.OBStreamType.DEPTH_STREAM, 640, 480, 30, ob.OBFormat.Y16)
    config.set_align_mode(ob.OBAlignMode.SW_MODE)
    pipe.enable_frame_sync()
    pipe.start(config)
    return pipe


def rgbd(pipe):
    frames = pipe.wait_for_frames(300)
    if frames is None:
        raise ValueError("missing Gemini frames")
    color, depth = frames.get_color_frame(), frames.get_depth_frame()
    if color is None or depth is None:
        raise ValueError("missing RGB or aligned depth")
    timestamps = (color.get_timestamp_us(), depth.get_timestamp_us())
    if min(timestamps) <= 0 or abs(timestamps[0] - timestamps[1]) > 100_000:
        raise ValueError("front clock or skew")
    image = cv2.imdecode(np.frombuffer(color.get_data(), np.uint8), cv2.IMREAD_COLOR)
    z = np.frombuffer(depth.get_data(), np.uint16).reshape(depth.get_height(), depth.get_width())
    if image is None or image.shape != (720, 1280, 3) or z.shape != image.shape[:2]:
        raise ValueError("wrong or unaligned Gemini profile")
    depth_m = z.astype(np.float32) * float(depth.get_depth_scale()) * 0.001
    if not np.isfinite(depth_m).all() or not np.count_nonzero(depth_m) or depth_m.max() > 200:
        raise ValueError("invalid depth units")
    return image, depth_m, timestamps


def open_wrist(cfg):
    wrist = cv2.VideoCapture(cfg["wrist"], cv2.CAP_V4L2)
    try:
        if not wrist.isOpened():
            raise ValueError("wrist camera unavailable")
        for key, val in [
            (cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG")),
            (cv2.CAP_PROP_FRAME_WIDTH, 1920),
            (cv2.CAP_PROP_FRAME_HEIGHT, 1080),
            (cv2.CAP_PROP_FPS, 30),
            (cv2.CAP_PROP_BUFFERSIZE, 1),
        ]:
            wrist.set(key, val)
        return wrist
    except (ValueError, cv2.error):
        wrist.release()
        raise


def wrist_image(wrist):
    ok, hand = wrist.read()
    if not ok or hand.shape != (1080, 1920, 3):
        raise ValueError("missing or wrong wrist view")
    return hand


def binding(cfg, mode):
    if mode == "wrist":
        return fingerprint([mode, cfg["wrist"]])
    if mode == "front":
        return fingerprint([mode, cfg["gemini_serial"]])
    return fingerprint(cfg)


def capture(cfg, directory, mode):
    endpoints(cfg, inventory(), mode)
    if mode in ("front", "wrist"):
        stream = open_front(cfg) if mode == "front" else open_wrist(cfg)
        try:
            for _ in range(18):
                image = rgbd(stream)[0] if mode == "front" else wrist_image(stream)
            np.savez_compressed(
                directory / "sample.npz", mode=mode, identity=binding(cfg, mode), **{mode: image}
            )
        finally:
            if mode == "front":
                stream.stop()
            else:
                stream.release()
        return
    with open_bus(cfg) as port:
        ticks = read_ticks(port)
        if mode == "ticks":
            (directory / "ticks.json").write_text(json.dumps(ticks))
            return
        if mode == "pose":
            angles(cfg, ticks)
        wrist = open_wrist(cfg)
        pipe = None
        try:
            pipe = open_front(cfg)
            last = None
            timing = []
            for i in range(18):
                start = time.monotonic()
                if i == 17:
                    before = read_ticks(port)
                front, depth, stamp = rgbd(pipe)
                ft = time.monotonic()
                hand = wrist_image(wrist)
                wt = time.monotonic()
                if last and any(a <= b for a, b in zip(stamp, last)):
                    raise ValueError("repeated Gemini exposure")
                last = stamp
                timing.append([start, ft, wt, *stamp])
            after = read_ticks(port)
            if max(abs(np.array(before) - after)) > 2 or max(abs(np.array(ticks) - after)) > 3:
                raise ValueError("arm moved during capture")
            if time.monotonic() - start > 0.2 or wt - ft > 0.1:
                raise ValueError("capture latency out of bounds")
            q = angles(cfg, after) if mode == "pose" else np.zeros(5)
            np.savez_compressed(
                directory / "sample.npz",
                mode=mode,
                front=front,
                wrist=hand,
                depth=depth,
                q=q,
                ticks=after,
                timing=timing,
                identity=fingerprint(cfg),
            )
        finally:
            wrist.release()
            if pipe is not None:
                pipe.stop()


def snapshot(config, directory, mode="pose"):
    # Bound native SDK/OpenCV calls including open, disconnect and shutdown.
    cfg = json.loads(config.read_text())
    endpoints(cfg, inventory(), mode)
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    subprocess.run(
        [sys.executable, "-m", "astra_amp.bench", str(directory.resolve()), mode],
        input=json.dumps(cfg),
        text=True,
        env={k: os.environ[k] for k in ("PATH", "HOME")},
        check=True,
        timeout=14,
        cwd=directory,
    )
    return directory / ("ticks.json" if mode == "ticks" else "sample.npz")


if __name__ == "__main__":
    os.umask(0o077)
    capture(json.loads(sys.stdin.read()), Path(sys.argv[1]), sys.argv[2])
