"""Private read-only Studio service for the Pi Roam owner console (no TCP listener)."""

import json
import os
import re
import socket
import stat
from base64 import b64encode
from contextlib import contextmanager
from socketserver import ThreadingUnixStreamServer

from . import telemetry as t
from .studio import Controller
from .studio_data import PACKAGE, VENDOR, WEB, Library, binary


def document():
    """Use the same HTML, CSS and ES modules, including the vendored Three.js build.

    An opaque sandbox cannot fetch scripts, even from the embedding Roam server.
    Resolve sibling imports through an import map instead. Never include run data.
    """
    imports = {}
    for name in (
        "icons",
        "setup",
        "viewer",
        "playroom",
        "studio",
        "OrbitControls",
        "three.module.min",
    ):
        folder = VENDOR if name in ("OrbitControls", "three.module.min") else WEB
        source = binary(folder / f"{name}.js")
        source = source.replace(b"from 'three'", b"from 'studio:three.module.min.js'")
        source = re.sub(rb"from '\./([\w.-]+)'", rb"from 'studio:\1'", source)
        imports[f"studio:{name}.js"] = "data:text/javascript;base64," + b64encode(source).decode()
    assets = {}
    for name, mime in [
        ("TidyBot-grid-A4.pdf", "application/pdf"),
        ("bench.example.json", "application/json"),
        ("LICENSE-three.txt", "text/plain"),
    ]:
        folder = VENDOR if name.endswith("txt") else PACKAGE.parent / "calibration"
        assets["/" + name] = "data:" + mime + ";base64," + b64encode(binary(folder / name)).decode()
    shell = binary(WEB / "index.html").decode()
    shell = shell.replace(
        '<link rel="stylesheet" href="/studio.css" />',
        "<style>" + binary(WEB / "studio.css").decode() + "</style>",
    )
    return shell.replace(
        '<script type="module" src="/studio.js"></script>',
        '<script type="importmap">' + json.dumps({"imports": imports}) + "</script>"
        "<script>const downloads="
        + json.dumps(assets)
        + ";\n"
        + binary(WEB / "roam.js").decode()
        + "</script>",
    ).encode()


def robot():
    """Project status only: never send stand tickets, approvals or command endpoints."""
    import time

    try:
        with socket.socket(socket.AF_UNIX) as sock:
            sock.settimeout(1.35)
            sock.connect(str(t.STATE_DIR / "roam.sock"))
            sock.sendall(b'{"op":"status"}\n')
            with sock.makefile("rb") as pipe:
                raw = json.loads(pipe.readline(3_200_001))
        if raw.get("version") != 1 or not isinstance(raw.get("host"), dict):
            return {"state": "invalid"}
        result = {"host": raw["host"], "state": "idle"}
        if raw.get("state") == "live":
            result.update(t.clean(raw, time.time()))
        elif raw.get("state") in ("invalid", "stale"):
            result["state"] = raw["state"]
        return result
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        return {"state": "offline"}


class RoamController(Controller):
    def route(self, path):
        if path == "/workbench":
            return self.respond(document(), "text/html; charset=utf-8")
        return super().route(path)

    def pi_sample(self):
        return super().pi_sample() if self.server.pi_port else robot()


@contextmanager
def create_server(runs, pi_port=None):
    path = t.STATE_DIR / "studio.sock"
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = path.parent.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise PermissionError("Use a private ~/.local/state/tidybot directory (mode 700)")
    if path.exists() and stat.S_ISSOCK(path.lstat().st_mode):
        with socket.socket(socket.AF_UNIX) as probe:
            try:
                probe.connect(str(path))
            except ConnectionRefusedError:
                path.unlink()
            else:
                raise RuntimeError("Roam Studio service already running")
    with ThreadingUnixStreamServer(str(path), RoamController) as server:
        try:
            path.chmod(0o600)
            server.server_port = 0  # Host: localhost:0 for the socket-only transport
            server.local_frame_port = None
            server.library = Library(runs)
            server.pi_port = pi_port
            yield server
        finally:
            path.unlink(missing_ok=True)
