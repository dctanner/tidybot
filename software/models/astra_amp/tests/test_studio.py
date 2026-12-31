"""Exercise the real local HTTP paths with synthetic frames. No robot or subscription."""

import base64
import http.client
import json
import threading
import time
from contextlib import contextmanager

import numpy as np
import pytest

from astra_amp import bench, model, sim_monitor, studio, watch
from astra_amp import telemetry as t
from astra_amp.contracts import CAD_CALIBRATION, CALIBRATION
from astra_amp.mock import Mock
from astra_amp.provider import MODEL
from astra_amp.session import trial
from astra_amp.sim import Sim


@contextmanager
def serving(server):
    with server:
        thread = threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True)
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join(2)


def get(server, path, expected=200, method="GET", **headers):
    conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=6)
    try:
        conn.request(method, path, headers=headers)
        res = conn.getresponse()
        data = res.read()
        assert res.status == expected, (path, res.status, data[:100])
        assert not res.getheader("Access-Control-Allow-Origin")
        if res.getheader("Content-Type") == "application/json":
            return json.loads(data)
        return data
    finally:
        conn.close()


def test_http_local_read_only_and_serve_only_known_files(tmp_path):
    (tmp_path / "secret.txt").write_text("not a run")
    with serving(studio.create_server(0, tmp_path)) as server:
        assert b"TidyBot Studio" in get(server, "/")
        assert b"./three.module.min.js" in get(server, "/OrbitControls.js")
        assert get(server, "/TidyBot-grid-A4.pdf").startswith(b"%PDF")
        assert json.loads(get(server, "/bench.example.json"))["torque_off_confirmed"] is False
        index = get(server, "/api/index")
        assert index["runs"] == [] and index["model"] == MODEL == "gpt-6.3-astra"
        get(server, "/", 403, Host="example.org")
        get(server, "/api/index", 403, Origin="https://example.org")
        get(server, "/api/index", 403, **{"Sec-Fetch-Site": "cross-site"})
        get(server, "/api/state/usb", 501, method="POST")
        for path in [
            "/secret.txt",
            "/../secret.txt",
            "/api/frame/../../secret.txt",
            "/api/state/robot",
            "/api/run/../../secret.txt",
            "/api/move",
        ]:
            get(server, path, 404)
        assert get(server, "/api/state/pi")["state"] == "unconfigured"


def test_local_framing_opt_in_only_for_html(tmp_path):
    nav = {"Sec-Fetch-Site": "same-site", "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Dest": "iframe"}
    with serving(studio.create_server(0, tmp_path)) as server:
        get(server, "/", 403, **nav)
    with serving(studio.create_server(0, tmp_path, local_frame_port=5173)) as server:
        conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=6)
        try:
            conn.request("GET", "/", headers=nav)
            res = conn.getresponse()
            assert res.status == 200
            assert res.getheader("Content-Security-Policy").endswith(
                "frame-ancestors 'self' http://127.0.0.1:5173 http://localhost:5173"
            )
        finally:
            conn.close()
        get(server, "/", 403, Host="example.org", **nav)
        get(server, "/", 403, Origin="https://example.org", **nav)
        get(server, "/api/index", 403, **nav)
        get(server, "/api/state/usb", 403, **nav)
        get(server, "/studio.js", 403, **nav)


def packet(**kwargs):
    return dict(
        {
            "version": 1,
            "seq": 17,
            "timestamp": time.time(),
            "q": list(model.HOME),
            "ticks": [0, 1000, 2100, 3020, 4095],
        },
        **kwargs,
    )


def test_relay_separates_local_remote_and_expires_on_loss(tmp_path, monkeypatch):
    monkeypatch.setattr(t, "STATE_DIR", tmp_path)
    with serving(t.ThreadingHTTPServer(("127.0.0.1", 0), t.LocalHandler)) as relay:
        relay.feed = tmp_path / "robot.json"
        with serving(studio.create_server(0, tmp_path, relay.server_port)) as server:
            img = watch.image(np.zeros((12, 12, 3), np.uint8))
            t.publish(relay.feed, packet(wrist=img, other="ignore"))
            t.publish(tmp_path / "usb.json", packet(seq=4))
            remote = get(server, "/api/state/pi")
            assert remote["seq"] == 17 and remote["state"] == "live" and remote["wrist"] == img
            assert remote["aperture"] == pytest.approx(50) and "other" not in remote
            assert get(server, "/api/state/usb")["seq"] == 4
            t.publish(relay.feed, packet(timestamp=time.time() - 3, wrist=img))
            lost = get(server, "/api/state/pi")
            assert lost["state"] == "stale" and "q" not in lost and "wrist" not in lost
            t.publish(relay.feed, packet(ticks=[-1] * 5))
            assert get(server, "/api/state/pi")["state"] == "invalid"
            relay.feed.unlink()
            assert get(server, "/api/state/pi")["state"] == "idle"
    assert studio.remote(relay.server_port)["state"] == "offline"


@pytest.mark.parametrize(
    "data",
    [
        {"q": [True] * 5},
        {"torque": [0] * 4},
        {"q": [float("nan")] * 5},
        {"ticks": [1.2] * 5},
        {"front": "text"},
        {"timestamp": time.time() + 120},
        {"version": 2},
    ],
)
def test_reject_invalid_stream(data):
    with pytest.raises(ValueError):
        t.clean(packet(**data), time.time())


def test_library_excludes_incompatible_grippers_without_modifying_runs(tmp_path):
    library = studio.Library(tmp_path)
    config = {"backend": "sim", "profile": "fixed", "geometry": "cad", "episode": "fixture"}

    def manifest(name, calibration):
        folder = tmp_path / name
        folder.mkdir(exist_ok=True)
        (folder / "summary.json").write_text("{}")
        path = folder / "manifest.json"
        path.write_text(json.dumps({**config, "calibration": calibration}))
        return path

    legacy = manifest("previous", "legacy-cad-v1")
    original = legacy.read_bytes()
    manifest("unbound", None)
    manifest("wrong-geometry", CALIBRATION)
    assert library.index()["runs"] == []
    manifest("current", CAD_CALIBRATION)
    runs = library.index()["runs"]
    assert [run["name"] for run in runs] == ["current"]
    assert legacy.read_bytes() == original
    manifest("current", "legacy-cad-v1")
    with pytest.raises(ValueError, match="incompatible simulation profile"):
        library.episode(runs[0]["key"])


def test_real_sim_stream_replay_and_depth(tmp_path, monkeypatch):
    monkeypatch.setattr(t, "STATE_DIR", tmp_path)
    monkeypatch.setattr(sim_monitor, "STATE_DIR", tmp_path)
    folder = tmp_path / "run"
    with serving(studio.create_server(0, tmp_path)) as server:
        with Sim("mobile", 0, "tray", "full") as sim:
            stream = sim_monitor.Monitor(sim, "tray", 0)
            stream.observe(sim.observe())
            end = time.monotonic() + 1
            while not (tmp_path / "sim.json").exists() and time.monotonic() < end:
                sim.closed.wait(0.01)
            state = get(server, "/api/state/sim")
            assert state["state"] == "live" and state["meta"]["id"] == sim.episode
            assert len(state["qpos"]) == sim.m.nq and state["q"] == list(sim.q)
            scene = get(server, "/api/live-scene")["scene"]
            assert len(scene["meshes"]) == sim.m.nmesh
            jaw = next(b for b in scene["bodies"] if b.get("joint") == "gripper")
            assert jaw["name"] == "moving_jaw" and jaw["axis"] == [0, 0, 1]
        stream.thread.join(1)
        trial(Mock("hover"), "fixed", "block", 0, 15, folder, geometry="cad")
        key = get(server, "/api/index")["runs"][0]["key"]
        run = get(server, "/api/run/" + key)
        trace = run["trace"]
        assert trace["verified"]
        values = np.frombuffer(base64.b64decode(trace["values"]), dtype="<f4").reshape(
            -1, trace["stride"]
        )
        assert values.shape[0] == trace["count"] and not np.allclose(
            values[0, 1:5], values[-1, 1:5]
        )
        assert run["calls"][0]["args"]["source"] and run["views"][0]["seq"] == "002"
        assert len(get(server, "/api/mesh/" + run["scene"]["meshId"])) > 10000
        assert get(server, "/api/depth/" + key + "/002").startswith(b"\xff\xd8")
        url = "/api/frame/" + key + "/002-wrist.png"
        assert get(server, url).startswith(b"\x89PNG")
        (folder / "002-wrist.png").unlink()
        (folder / "002-wrist.png").symlink_to(folder / "002-front.png")
        get(server, url, 422)


def test_feedback_only_watcher_closes_on_failed_read(tmp_path, monkeypatch):
    class Camera:
        closed = False

        def release(self):
            self.closed = True

    camera = Camera()
    monkeypatch.setattr(bench, "inventory", lambda: {"uvc": ["pinned"], "orbbec": []})
    monkeypatch.setattr(bench, "open_wrist", lambda cfg: camera)
    frames = iter([np.zeros((18, 30, 3), np.uint8)])
    monkeypatch.setattr(bench, "wrist_image", lambda handle: next(frames))
    dest = tmp_path / "usb.json"
    with pytest.raises(StopIteration):
        watch.watch({"wrist": "pinned"}, "wrist", dest)
    assert camera.closed and t.state(dest)["wrist"]
    assert dest.stat().st_mode & 0o077 == 0
