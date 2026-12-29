"""Bounded local commands for a remote Roam session. No device or model APIs."""

import argparse
import json
import socket
import subprocess
from pathlib import Path


def call(op):
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(3)
        client.connect(str(Path.home() / ".local/state/tidybot/server.sock"))
        client.sendall(json.dumps({"op": op}).encode() + b"\n")
        with client.makefile("rb") as f:
            return json.loads(f.readline(3200001))


def summary():
    data = call("status")
    if data.get("version") != 1 or not data.get("robot"):
        raise ValueError("No robot acknowledgement")
    host = data.get("host", {})
    return {
        "robot": data["robot"],
        "state": data.get("state"),
        "age_s": data.get("age"),
        "previews": [k for k in ("front", "wrist", "depth") if data.get(k)],
        "temperature_c": host.get("temperature"),
        "load": host.get("load"),
        "serial_adapter_count": len(host.get("adapters", [])),
        "measured_joints_rad": data.get("q"),
        "ticks": data.get("ticks"),
        "wheel_permit": bool(data.get("stand")),
        "busy": data.get("busy"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("status", "stop", "preview"))
    parser.add_argument("camera", nargs="?", choices=("front", "wrist"))
    parser.add_argument("action", nargs="?", choices=("start", "stop", "restart"))
    args = parser.parse_args()
    if args.operation == "preview":
        if not args.action:
            parser.error("preview requires front|wrist and start|stop|restart")
        before = summary()
        if before["busy"] or before["wheel_permit"]:
            parser.error("Finish the test and close its permit first.")
        subprocess.run(
            [
                "systemctl",
                "--user",
                args.action,
                "tidybot-camera@" + args.camera + ".service",
            ],
            check=True,
            timeout=20,
        )
    elif args.camera:
        parser.error("only preview takes arguments")
    if args.operation == "stop":
        print(call("stop")["text"])
    else:
        print(json.dumps(summary(), allow_nan=False))


if __name__ == "__main__":
    main()
