"""Loopback-only read-only web debugger. No command endpoint, network discovery or shell."""

import argparse
import json
import re
import time
from http.client import HTTPConnection, HTTPException
from http.server import ThreadingHTTPServer
from pathlib import Path

from . import kinematics
from . import telemetry as t
from .sim import Sim
from .studio_data import DEFAULT_RUNS, PACKAGE, VENDOR, WEB, Library, binary

STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/studio.css": ("studio.css", "text/css"),
    **{
        f"/{name}.js": (name + ".js", "text/javascript")
        for name in ("studio", "viewer", "setup", "icons", "playroom")
    },
}


def remote(port):
    if not port:
        return {"state": "unconfigured"}
    conn = HTTPConnection("127.0.0.1", port, timeout=1.25)
    try:
        conn.request("GET", "/state")
        res = conn.getresponse()
        if res.status != 200:
            return {"state": "offline"}
        raw = json.loads(res.read(t.MAX_FRAME + 16000))
        if not isinstance(raw, dict) or not isinstance(raw.get("host"), dict):
            return {"state": "invalid"}
        data = {"host": raw["host"], "state": "idle"}
        if raw.get("state") == "live":
            data.update(t.clean(raw, time.time()))
        elif raw.get("state") in ("stale", "invalid"):
            data["state"] = raw["state"]
        return data
    except (HTTPException, OSError):
        return {"state": "offline"}
    except (TypeError, ValueError, KeyError, RecursionError):
        return {"state": "invalid"}
    finally:
        conn.close()


def simulation():
    file = t.STATE_DIR / "sim.json"
    if not file.is_file():
        return {"state": "idle"}
    raw = json.loads(binary(file, t.MAX_FRAME))
    data = t.clean(raw, time.time())
    if data["state"] == "live":
        data.update(meta=raw["meta"], qpos=raw["qpos"], image_time=raw.get("image_time"))
    return data


class Controller(t.LocalHandler):
    def local_frame(self):
        # Only the HTML shell may be navigated to by a local launcher. CSP
        # checks the actual parent even when it suppresses the Referer.
        return (
            self.server.local_frame_port is not None
            and self.path == "/"
            and self.local_host()
            and "Origin" not in self.headers
            and self.headers.get("Sec-Fetch-Mode") == "navigate"
            and self.headers.get("Sec-Fetch-Dest") == "iframe"
        )

    def do_GET(self):
        if not self.allowed() and not self.local_frame():
            return self.respond({"error": "local access only"}, status=403)
        try:
            self.route(self.path.split("?", 1)[0])
        except (
            OSError,
            ValueError,
            KeyError,
            TypeError,
            IndexError,
            RuntimeError,
            AttributeError,
            OverflowError,
            RecursionError,
        ):
            self.respond(
                {"error": "Data unavailable or incompatible with this checkout."}, status=422
            )

    def pi_sample(self):
        return remote(self.server.pi_port)

    def route(self, path):
        lib = self.server.library
        if path == "/api/maps" or path.startswith("/api/maps/"):
            from . import studio_maps

            if path == "/api/maps":
                return self.respond(studio_maps.catalog(lib.root))
            return self.respond(
                studio_maps.read(lib.root, path[len("/api/maps/") :], self.path.partition("?")[2])
            )
        if path in STATIC:
            file, mime = STATIC[path]
            if self.local_frame():
                port = self.server.local_frame_port
                ancestors = f"'self' http://127.0.0.1:{port} http://localhost:{port}"
                return self.respond(binary(WEB / file), mime, ancestors=ancestors)
            return self.respond(binary(WEB / file), mime)
        if path in ("/three.module.min.js", "/OrbitControls.js", "/LICENSE-three.txt"):
            content = binary(VENDOR / path[1:])
            if path == "/OrbitControls.js":
                content = content.replace(b"from 'three'", b"from './three.module.min.js'")
            return self.respond(
                content, "text/plain" if path.endswith(".txt") else "text/javascript"
            )
        if path in ("/TidyBot-grid-A4.pdf", "/bench.example.json"):
            return self.respond(
                binary(PACKAGE.parent / "calibration" / path[1:]),
                "application/pdf" if path.endswith("pdf") else "application/octet-stream",
            )
        if path == "/api/index":
            result = lib.index()
            result["piPort"] = self.server.pi_port
            return self.respond(result)
        if path in ("/api/state/pi", "/api/state/usb", "/api/state/sim"):
            if path.endswith("/pi"):
                sample = self.pi_sample()
            elif path.endswith("/usb"):
                sample = t.state(t.STATE_DIR / "usb.json")
            else:
                sample = simulation()
            if "q" in sample:
                sample["aperture"] = kinematics.width(sample["q"][4]) * 1000
            return self.respond(sample)
        match = re.fullmatch(r"/api/depth/([0-9a-f]{20})/([0-9]{3})", path)
        if match:
            with lib.mutex:
                frame = lib.depth(*match.groups())
            return self.respond(frame, "image/jpeg")
        match = re.fullmatch(r"/api/frame/([0-9a-f]{20})/([0-9]{3}-(?:front|wrist)\.png)", path)
        if match:
            return self.respond(lib.image(*match.groups()), "image/png")
        match = re.fullmatch("/api/mesh/([0-9a-f]{24})", path)
        if match:
            return self.respond(lib.meshes[match[1]], "application/octet-stream")
        match = re.fullmatch("/api/run/([0-9a-f]{20})", path)
        if match:
            with lib.mutex:
                result = lib.episode(match[1])
            return self.respond(result)
        if path in ("/api/reference/usb", "/api/reference/pi", "/api/reference/sim"):
            with lib.mutex:
                result = lib.reference(path.rsplit("/", 1)[1])
            return self.respond(result)
        if path == "/api/live-scene":
            with lib.mutex:
                conf = simulation()["meta"]
                with Sim(conf["profile"], conf["seed"], conf["scenario"], conf["geometry"]) as sim:
                    result = {"scene": lib.scene(sim.m), "id": conf["id"]}
            return self.respond(result)
        self.respond({"error": "not found"}, status=404)


def create_server(port, runs, pi_port=None, *, local_frame_port=None):
    if local_frame_port is not None and not 1 <= local_frame_port <= 65535:
        raise ValueError("Invalid local frame port")
    server = ThreadingHTTPServer(("127.0.0.1", port), Controller)
    server.local_frame_port = local_frame_port
    server.library = Library(runs)
    server.pi_port = pi_port
    return server


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", default=8740, type=int)
    p.add_argument(
        "--local-frame-port", type=int, help="Allow framing by an HTTP loopback UI on this port"
    )
    p.add_argument(
        "--roam",
        action="store_true",
        help="Serve the owner-only Roam workbench via a private Unix socket instead of HTTP",
    )
    p.add_argument("--runs", type=Path, default=DEFAULT_RUNS)
    p.add_argument(
        "--pi-port",
        type=int,
        help="Port of an explicit local SSH forward to the Pi relay (same number at both ends)",
    )
    args = p.parse_args()
    if args.pi_port is not None and (
        args.pi_port == args.port or not 1024 <= args.pi_port <= 65535
    ):
        p.error("use a separate high port for the Pi relay")
    if args.roam:
        if args.local_frame_port or args.port != 8740:
            p.error("--roam uses only a private socket, not an HTTP or frame port")
        from . import studio_roam

        with studio_roam.create_server(args.runs, args.pi_port) as server:
            print("TidyBot Studio · Roam workbench · observation only", flush=True)
            server.serve_forever()
        return
    with create_server(
        args.port, args.runs, args.pi_port, local_frame_port=args.local_frame_port
    ) as server:
        index = server.library.index()
        if index["runs"]:
            key = index["runs"][0]["key"]

            def warm():
                try:
                    with server.library.mutex:
                        server.library.episode(key)
                except (OSError, ValueError, KeyError, TypeError, IndexError, RuntimeError):
                    pass

            import threading

            threading.Thread(target=warm, daemon=True).start()
        print(
            f"TidyBot Studio · http://127.0.0.1:{server.server_port} · observation only", flush=True
        )
        server.serve_forever()
