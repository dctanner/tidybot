"""Bounded local commands for a remote Roam session. No device or model APIs."""

import argparse
import json
import socket
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motor_setup
import setup_guide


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
    # Only Studio uses live overlay points; keep them out of chat replies.
    guide = data.get("calibration")
    if guide:
        guide.pop("dots", None)
    return {
        "robot": data["robot"],
        "state": data.get("state"),
        "age_s": data.get("age"),
        "calibration": guide,
        "motors": data.get("motors"),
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
    ops = parser.add_subparsers(dest="operation", required=True)
    ops.add_parser("status")
    ops.add_parser("stop")
    preview = ops.add_parser("preview")
    preview.add_argument("camera", choices=("front", "wrist"))
    preview.add_argument("action", choices=("start", "stop", "restart"))
    motors = ops.add_parser("motors")
    motors.add_argument(
        "action", choices=("stage", "begin", "removed", "restored", "restart")
    )
    guide = ops.add_parser("calibrate")
    guide.add_argument(
        "action",
        choices=(
            "begin",
            "check",
            "safe",
            "usb",
            "cold",
            "both_out",
            "both_back",
            "cold_option",
            "top_usb",
            "top_removed",
            "top_restored",
            "removed",
            "restored",
            "pause",
            "resume",
            "scan",
            "scan_pair",
            "match",
        ),
    )
    guide.add_argument("value", nargs="?")
    args = parser.parse_args()
    if args.operation == "motors":
        before = summary()
        if (
            before["busy"]
            or before["wheel_permit"]
            or not before.get("motors")
            or not before.get("calibration")
            or before["motors"]["step"]
            in (*motor_setup.USB_STEPS, *motor_setup.COLD_STEPS)
            or before["calibration"]["step"] not in ("idle", "safety")
        ):
            parser.error(
                "Pause calibration and finish any tests before identifying cables."
            )
        try:
            motor_setup.command(args.action)
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
    elif args.operation == "calibrate":
        if (args.action in ("begin", "check")) != (args.value is not None):
            parser.error(
                "begin needs needed|all|cables|arm|front|wrist; check needs front|wrist"
            )
        if args.action != "pause":
            before = summary()
            cable_phase = (before.get("motors") or {}).get("step")
            if cable_phase in motor_setup.COLD_STEPS and args.action not in (
                "safe",
                "both_out",
                "both_back",
            ):
                parser.error("Finish the two-lead check before changing setup.")
            if cable_phase in motor_setup.USB_STEPS and args.action not in (
                "safe",
                "usb",
                "top_usb",
                "top_removed",
                "top_restored",
                "removed",
                "restored",
            ):
                parser.error("Finish USB pairing first.")
            if (
                cable_phase in ("remove", "restore")
                and args.action not in ("removed", "restored", "safe")
                and not (
                    args.action == "begin" and args.value in ("needed", "all", "cables")
                )
            ):
                parser.error("Finish identifying controller cables first.")
            if (
                before["busy"]
                or before["wheel_permit"]
                or not before.get("calibration")
                or before["calibration"].get("step") == "error"
            ):
                parser.error(
                    "Setup unavailable. Check the monitor and finish any tests first."
                )
        try:
            setup_guide.command(args.action, args.value)
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
    elif args.operation == "preview":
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
    if args.operation == "stop":
        print(call("stop")["text"])
    else:
        print(json.dumps(summary(), allow_nan=False))


if __name__ == "__main__":
    main()
