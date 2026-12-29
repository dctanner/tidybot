"""Private controller pairing and feedback records. Never opens a serial port."""

import fcntl
import os
import re
import socket
import time
from contextlib import contextmanager
from pathlib import Path

import setup_guide as guide

FILE = guide.telemetry.STATE_DIR / "motors.json"
ALIASES = Path("/dev/serial/by-id")
BRIDGE = re.compile(r"usb-1a86_USB_Single_Serial_([0-9A-Fa-f]+)-if00")
ARM = ("shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper")
WHEELS = ("left", "right")


def devices():
    """Reject duplicate USB serials (udev can hide one behind a single link)."""
    found = {}
    for tty in Path("/sys/class/tty").glob("ttyACM*"):
        usb = tty / "device/.."
        if (
            (usb / "idVendor").read_text().strip(),
            (usb / "idProduct").read_text().strip(),
        ) != ("1a86", "55d3"):
            continue
        serial = (usb / "serial").read_text().strip()
        name = f"usb-1a86_USB_Single_Serial_{serial}-if00"
        alias = ALIASES / name
        if (
            not BRIDGE.fullmatch(name)
            or name in found
            or not alias.is_symlink()
            or alias.resolve(strict=True) != Path("/dev") / tty.name
            or not alias.is_char_device()
            or not os.access(alias, os.R_OK | os.W_OK)
        ):
            raise ValueError(
                "Ambiguous USB controller or missing access. Check the cables and dialout group."
            )
        found[name] = alias.stat().st_rdev
    return found


def load():
    return guide.read_record(
        FILE, {"step": "new", "robot": socket.gethostname(), "version": 1, "checks": {}}
    )


@contextmanager
def locked():
    FILE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with FILE.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield load()


def save(state):
    guide.telemetry.publish(FILE, dict(state, checksum=guide.checksum(state)))


def paired(state, connected):
    return (
        state["step"] == "paired"
        and len(connected) == 2
        and set(connected)
        == {state["arm"], state["wheels"]}
        == set(state["candidates"])
    )


def advance(state, action, connected):
    step = state["step"]
    if action == "restart" or (action == "stage" and step == "new"):
        if len(connected) != 2:
            raise ValueError(
                "Connect exactly two supported controller USB cables before starting."
            )
        state.update(step="staged", candidates=sorted(connected), checks={})
        for key in ("arm", "wheels"):
            state.pop(key, None)
    elif (
        action == "begin"
        and step == "staged"
        and sorted(connected) == state["candidates"]
    ):
        state["step"] = "remove"
    elif (
        action == "removed"
        and step == "remove"
        and len(connected) == 1
        and set(connected) < set(state["candidates"])
    ):
        state["wheels"] = next(iter(connected))
        state["arm"] = next(iter(set(state["candidates"]) - set(connected)))
        state["step"] = "restore"
    elif (
        action == "restored"
        and step == "restore"
        and sorted(connected) == state["candidates"]
    ):
        state["step"] = "paired"
    else:
        raise ValueError(
            "Cable check did not match. Recheck status and the cable before continuing."
        )


def command(action):
    with locked() as state:
        advance(state, action, devices())
        save(state)


PROMPT = {
    "new": "Ask TidyBot Robot to set up the motor cables.",
    "staged": "Two USB adapters found. Ask TidyBot Robot to identify the arm cable. No motors have been tested.",
    "remove": "With all power off, disconnect only the lower arm board’s USB data cable at the Pi. Keep the wheel cable connected. Restart on Pi-only power and tell chat.",
    "restore": "With all power off, reconnect the same arm USB cable. Restart on Pi-only power and tell chat.",
    "paired": "Cables identified. A qualified person can now check feedback on the stand. This does not enable movement.",
    "mismatch": "Expected USB adapters not present. Stop and check the cables. Do not guess which is which.",
    "error": "Cannot verify controller identities. Check the USB connections and saved record.",
}


def describe(state, connected):
    step = state["step"]
    if (step == "paired" and not paired(state, connected)) or (
        step == "staged" and sorted(connected) != state["candidates"]
    ):
        step = "mismatch"
    if step in ("remove", "restore") and not set(connected) <= set(state["candidates"]):
        step = "mismatch"
    prompt = PROMPT[step]
    if step == "remove" and len(connected) == 1:
        prompt = "One adapter left. Tell chat if you removed only the lower arm board’s USB cable."
    elif step == "restore" and len(connected) == 2:
        prompt = (
            "Both adapters are back. Confirm in chat that you restored the same cable."
        )
    results = state["checks"] if step == "paired" else {}
    if step == "paired" and all(
        results.get(key, {}).get("result") == "checked" for key in ("arm", *WHEELS)
    ):
        prompt = "All seven motors have previous feedback checks. Calibration and motion clearance are separate."

    def row(name, number, key):
        result = results.get(key, {})
        return {
            "name": name,
            "id": number,
            "last": result.get("result", "unchecked"),
            "at": result.get("at"),
        }

    return {
        "step": step,
        "prompt": prompt,
        "connected": len(connected),
        "arm": [row(name, i, "arm") for i, name in enumerate(ARM, 1)],
        "wheels": [row(name, i, name) for i, name in enumerate(WHEELS, 1)],
    }


def report():
    try:
        return describe(load(), devices())
    except (OSError, ValueError, TypeError, KeyError, RecursionError, RuntimeError):
        return {"step": "error", "prompt": PROMPT["error"]}


def record(state, target, result, **data):
    state["checks"][target] = {"result": result, "at": time.time(), **data}
    save(state)
