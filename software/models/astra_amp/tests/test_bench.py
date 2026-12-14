import json
import os
import pty
import threading
from types import SimpleNamespace

import cv2
import numpy as np
import pytest
import serial

from astra_amp import bench


def test_direct_bus_read_only_via_pty():
    master, slave = pty.openpty()
    packets = []

    def fake_adapter():
        for _ in range(10):
            req = os.read(master, 8)
            packets.append(req)
            _, _, i, _, _, reg, n, _ = req
            payload = (2048 + i if reg == 56 else 0).to_bytes(n, "little")
            body = bytes([i, n + 2, 0]) + payload
            os.write(master, b"\xff\xff" + body + bytes([~sum(body) & 255]))

    try:
        with serial.Serial(os.ttyname(slave), 1000000, timeout=0.2) as port:
            t = threading.Thread(target=fake_adapter, daemon=True)
            t.start()
            assert bench.read_ticks(port) == list(range(2049, 2054))
            t.join(1)
        assert len(packets) == 10
        assert all(
            p[:2] == b"\xff\xff" and p[4] == 2 and p[5] in (40, 56) and sum(p[2:]) % 256 == 255
            for p in packets
        )
    finally:
        os.close(master)
        os.close(slave)


@pytest.mark.parametrize(
    "reply", [b"", b"\xff\xff\x01\x03\x00\x01\xfa", b"\xff\xff\x01\x03\x00\x01\x00"]
)
def test_disconnect_torque_or_checksum_aborts(reply):
    fake = SimpleNamespace(write=len, read=lambda n: reply)
    with pytest.raises(ValueError):
        bench.read_ticks(fake)
    with pytest.raises(ValueError):
        bench.read_packet(fake, 1, 42)
    with pytest.raises(ValueError):
        bench.read_packet(fake, 6, 56)


def test_require_exact_id_and_independent_zeros(tmp_path):
    devices = {
        "arm_adapters": ["bound"],
        "orbbec": [{"name": "Gemini 335", "serial": "002"}],
        "uvc": ["capture"],
    }
    cfg = {
        "arm": "bound",
        "wrist": "capture",
        "joints": list(bench.NAMES),
        "gemini_serial": "002",
        "torque_off_confirmed": True,
    }
    bench.endpoints(cfg, devices)
    for bad in (
        {"gemini_serial": "other"},
        {"arm": "/dev/ttyUSB0"},
        {"wrist": "0"},
        {"torque_off_confirmed": False},
    ):
        with pytest.raises(ValueError):
            bench.endpoints({**cfg, **bad}, devices)
    with pytest.raises(ValueError):
        bench.angles({"zero_ticks": [None] * 5, "directions": [1] * 5}, [100] * 5)
    q = bench.angles({"zero_ticks": [4095] * 5, "directions": [1, -1, 1, 1, 1]}, [0] * 5)
    assert q[0] > 0 and q[1] < 0
    config = tmp_path / "bench.json"
    config.write_text(json.dumps(cfg))
    with pytest.raises(ValueError):
        bench.snapshot(config, tmp_path / "unused")
    assert not (tmp_path / "unused").exists()


def test_rgbd_alignment_scale_and_skew():
    jpg = cv2.imencode(".jpg", np.zeros((720, 1280, 3), np.uint8))[1]
    color = SimpleNamespace(get_data=lambda: jpg, get_timestamp_us=lambda: 300000)
    depth = SimpleNamespace(
        get_data=lambda: np.full((720, 1280), 475, np.uint16),
        get_height=lambda: 720,
        get_width=lambda: 1280,
        get_depth_scale=lambda: 0.5,
        get_timestamp_us=lambda: 300003,
    )
    frames = SimpleNamespace(get_color_frame=lambda: color, get_depth_frame=lambda: depth)
    pipe = SimpleNamespace(wait_for_frames=lambda _: frames)
    im, z, _ = bench.rgbd(pipe)
    assert z.shape == im.shape[:2] and z[0, 0] == pytest.approx(0.2375)
    depth.get_timestamp_us = lambda: 10000
    with pytest.raises(ValueError, match="skew"):
        bench.rgbd(pipe)
