"""Exercise Unix-socket isolation and the read-only status projection without any hardware."""

import json
import socket
import threading
import time
from http.client import HTTPResponse

import pytest

from astra_amp import studio_roam
from astra_amp import telemetry as t


def read(path, route):
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(5)
        s.connect(str(path))
        s.sendall(f"GET {route} HTTP/1.0\r\nHost: localhost:0\r\n\r\n".encode())
        with HTTPResponse(s) as reply:
            reply.begin()
            return reply.status, reply.read()


def test_private_studio_socket(tmp_path, monkeypatch):
    monkeypatch.setattr(t, "STATE_DIR", tmp_path / "state")
    path = t.STATE_DIR / "studio.sock"
    with studio_roam.create_server(tmp_path / "runs") as server:
        thread = threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True)
        thread.start()
        try:
            assert path.stat().st_mode & 0o777 == 0o600
            with (
                pytest.raises(RuntimeError, match="already running"),
                studio_roam.create_server(tmp_path / "runs"),
            ):
                pytest.fail("A second reader must not replace an active socket")
            status, body = read(path, "/workbench")
            assert status == 200 and b"studio:studio.js" in body and b"tidybot:ready" in body
            assert json.loads(read(path, "/api/index")[1])["runs"] == []
            assert read(path, "/api/confirm")[0] == 404
            assert json.loads(read(path, "/api/state/pi")[1])["state"] == "offline"
        finally:
            server.shutdown()
            thread.join(2)
    assert not path.exists()
    t.STATE_DIR.chmod(0o755)
    with pytest.raises(PermissionError), studio_roam.create_server(tmp_path / "runs"):
        pytest.fail("Shared directory accepted")


def test_workbench_never_exposes_robot_approvals(tmp_path, monkeypatch):
    monkeypatch.setattr(t, "STATE_DIR", tmp_path)
    requests = []
    with socket.socket(socket.AF_UNIX) as server:
        server.bind(str(tmp_path / "roam.sock"))
        server.listen(1)
        server.settimeout(3)

        def reply():
            with server.accept()[0] as s:
                requests.append(json.loads(s.recv(500)))
                frame = {
                    "version": 1,
                    "state": "live",
                    "host": {"temperature": 36},
                    "seq": 2,
                    "timestamp": time.time(),
                    "q": [0] * 5,
                    "stand": {"ticket": "not for studio"},
                    "approval": "private",
                }
                s.sendall((json.dumps(frame) + "\n").encode())

        thread = threading.Thread(target=reply, daemon=True)
        thread.start()
        status = studio_roam.robot()
        thread.join(3)
    assert requests == [{"op": "status"}]
    assert status["q"] == [0] * 5 and status["host"]["temperature"] == 36
    assert "stand" not in status and "approval" not in status
