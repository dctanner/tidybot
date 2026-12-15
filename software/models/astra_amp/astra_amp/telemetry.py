"""Portable loopback telemetry relay. Stdlib only; no command or device endpoints.

The standalone file can run on a Pi without the simulation dependencies.
A separate, explicitly started producer owns any sensors.
"""

import argparse
import base64
import json
import math
import os
import tempfile
import time
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MAX_FRAME = 3_000_000
STATE_DIR = Path.home() / ".local/state/tidybot"


def inventory():
    return _inventory(int(time.monotonic()))


@lru_cache(maxsize=1)
def _inventory(_second):
    def links(name):
        return sorted(
            p.name for p in Path("/dev", name, "by-id").glob("*") if p.is_symlink() and p.exists()
        )

    orbbec = []
    for path in Path("/sys/bus/usb/devices").glob("*"):
        try:
            if (path / "idVendor").read_text().strip().lower() == "2bc5":
                orbbec.append((path / "product").read_text().strip())
        except OSError:
            continue
    temp = None
    try:
        temp = round(float(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000, 1)
    except (OSError, ValueError):
        pass
    return {
        "uvc": links("v4l"),
        "adapters": links("serial"),
        "orbbec": orbbec,
        "temperature": temp,
        "load": round(os.getloadavg()[0], 2),
    }


def publish(file, sample):
    file.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    encoded = json.dumps(sample, allow_nan=False, separators=(",", ":")).encode()
    if len(encoded) > MAX_FRAME:
        raise ValueError("oversize sample")
    with tempfile.NamedTemporaryFile(dir=file.parent, delete=False) as f:
        f.write(encoded)
    try:
        os.replace(f.name, file)
    finally:
        Path(f.name).unlink(missing_ok=True)


def clean(raw, now):
    if raw.get("version") != 1 or type(raw.get("seq")) is not int or raw["seq"] < 0:
        raise ValueError("unsupported sample")
    stamp = raw["timestamp"]
    if type(stamp) not in (int, float) or not math.isfinite(stamp) or stamp > now + 0.5:
        raise ValueError("clock mismatch")
    age = max(0, now - stamp)
    result = {
        "version": 1,
        "seq": raw["seq"],
        "timestamp": stamp,
        "age": round(age, 3),
        "state": "stale" if age > 2 else "live",
    }
    if age > 2:
        return result
    for key, n, bound in [
        ("q", 5, math.pi),
        ("ticks", 5, 4095),
        ("command", 5, math.pi),
        ("torque", 5, 50),
        ("odom", 2, 10000),
    ]:
        if raw.get(key) is None:
            continue
        values = raw[key]
        if (
            not isinstance(values, list)
            or len(values) != n
            or not all(type(x) in (float, int) and abs(x) <= bound for x in values)
        ):
            raise ValueError("invalid " + key)
        if key == "ticks" and any(type(x) is not int or x < 0 for x in values):
            raise ValueError("invalid ticks")
        result[key] = values
    for view in ("front", "wrist", "depth"):
        if raw.get(view) is None:
            continue
        image = raw[view]
        if (
            not isinstance(image, str)
            or len(image) > 1_000_000
            or not base64.b64decode(image, validate=True).startswith(
                (b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n")
            )
        ):
            raise ValueError("invalid image")
        result[view] = image
    if not any(x in result for x in ("front", "wrist", "depth", "ticks", "q", "odom")):
        raise ValueError("empty sample")
    if raw.get("calibrated") is True:
        result["calibrated"] = True
    return result


def state(file):
    status = {"host": inventory(), "state": "idle"}
    try:
        if file.is_symlink() or not file.is_file():
            return status
        with file.open("rb") as f:
            data = f.read(MAX_FRAME + 1)
        if len(data) > MAX_FRAME:
            raise ValueError("oversize sample")
        status.update(clean(json.loads(data), time.time()))
    except (
        OSError,
        TypeError,
        ValueError,
        KeyError,
        AttributeError,
        OverflowError,
        RecursionError,
    ):
        status["state"] = "invalid"
    return status


class LocalHandler(BaseHTTPRequestHandler):
    def local_host(self):
        port = self.server.server_port
        host = self.headers.get("Host")
        return host in (f"127.0.0.1:{port}", f"localhost:{port}")

    def allowed(self):
        if not self.local_host():
            return False
        host = self.headers["Host"]
        return self.headers.get(
            "Origin", f"http://{host}"
        ) == f"http://{host}" and self.headers.get("Sec-Fetch-Site", "none") in (
            "same-origin",
            "none",
        )

    def respond(self, data, mime="application/json", status=200, *, ancestors="'self'"):
        if mime == "application/json":
            data = json.dumps(data, allow_nan=False, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; connect-src 'self'; "
            "style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; "
            f"frame-ancestors {ancestors}",
        )
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass

    def do_GET(self):
        if not self.allowed() or self.path != "/state":
            return self.respond({"error": "not available"}, status=404)
        self.respond(state(self.server.feed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8741)
    parser.add_argument("--feed", type=Path, default=STATE_DIR / "robot.json")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), LocalHandler) as server:
        server.feed = args.feed
        print(f"Read-only relay on 127.0.0.1:{server.server_port}; feed {server.feed}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
