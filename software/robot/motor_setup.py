"""Private controller pairing and feedback records. Never opens a serial port."""

import fcntl
import os
import re
import socket
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

from setup_store import checksum, read_record, telemetry

FILE = telemetry.STATE_DIR / "motors.json"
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


USB_STEPS = ("usb_remove", "usb_restore")


def usb_sessions(connected):
    """Linux enumeration tokens, not tty numbers or opened motor ports."""
    sessions = {}
    for name, device in connected.items():
        alias = ALIASES / name
        tty = alias.resolve(strict=True).name
        usb = Path("/sys/class/tty") / tty / "device/.."
        serial = (usb / "serial").read_text().strip()
        if (
            name != f"usb-1a86_USB_Single_Serial_{serial}-if00"
            or alias.stat().st_rdev != device
        ):
            raise ValueError("USB changed while checking connections.")
        sessions[name] = [
            (usb / key).read_text().strip() for key in ("busnum", "devpath", "devnum")
        ]
    if devices() != connected:
        raise ValueError("Wait for USB detection to finish.")
    return sessions


def power_clear():
    # A fault veto only, never proof of isolation, USB safety or power quality.
    try:
        reading = subprocess.run(
            ["/usr/bin/vcgencmd", "get_throttled"],
            capture_output=True,
            timeout=1,
            check=True,
        )
        return reading.stdout.strip() == b"throttled=0x0"
    except (OSError, subprocess.SubprocessError):
        return False


def usb_check(state, connected):
    if not power_clear():
        raise ValueError(
            "Stop. Pi power or throttling warning, or no reliable reading. Have a technician investigate."
        )
    if (
        state["boot"] != boot_id()
        or not connected
        or not set(connected) <= set(state["candidates"])
    ):
        raise ValueError(
            "Stop. The Pi restarted or the adapter set changed unexpectedly."
        )
    before = state["sessions"]
    now = usb_sessions(connected)
    if state["step"] == "usb_remove":
        if any(now[key] != before[key] for key in now):
            raise ValueError(
                "Stop. A USB adapter restarted before removal was confirmed."
            )
    else:
        arm, wheels = state["arm"], state["wheels"]
        if now.get(wheels) != before[wheels]:
            raise ValueError("Stop. The wheel adapter did not stay connected.")
        if arm in now and (
            now[arm][:2] != before[arm][:2] or now[arm][2] == before[arm][2]
        ):
            raise ValueError(
                "Stop. Cannot confirm the arm adapter reconnected at its original socket."
            )


def load():
    return read_record(
        FILE, {"step": "new", "robot": socket.gethostname(), "version": 1, "checks": {}}
    )


@contextmanager
def locked():
    FILE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with FILE.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield load()


def check_in_progress():
    try:
        with FILE.with_suffix(".lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except BlockingIOError:
        return True
    except FileNotFoundError:
        pass
    return False


def save(state):
    telemetry.publish(FILE, dict(state, checksum=checksum(state)))


def paired(state, connected):
    return (
        state["step"] == "paired"
        and len(connected) == 2
        and set(connected)
        == {state["arm"], state["wheels"]}
        == set(state["candidates"])
    )


def boot_id():
    return Path("/proc/sys/kernel/random/boot_id").read_text().strip()


def advance(state, action, connected):
    step = state["step"]
    if step in USB_STEPS and action in ("removed", "restored"):
        usb_check(state, connected)
    elif action in ("removed", "restored") and state.get("boot") == boot_id():
        raise ValueError(
            "A new Pi boot is required after each fully powered-off cable change."
        )
    if action == "restart" or (action == "stage" and step == "new"):
        if len(connected) != 2:
            raise ValueError(
                "Connect exactly two supported controller USB cables before starting."
            )
        state.update(step="staged", candidates=sorted(connected), checks={})
        for key in ("arm", "wheels", "boot", "sessions", "electrical", "review"):
            state.pop(key, None)
    elif (
        action in ("begin", "usb")
        and step == "staged"
        and sorted(connected) == state["candidates"]
    ):
        if action == "usb":
            if len(connected) != 2 or not power_clear():
                raise ValueError(
                    "USB-only check blocked. Verify both adapters and investigate Pi power or throttling warnings."
                )
            state.update(
                step="usb_remove", boot=boot_id(), sessions=usb_sessions(connected)
            )
        else:
            state.update(step="remove", boot=boot_id())
    elif (
        action == "removed"
        and step in ("remove", "usb_remove")
        and len(connected) == 1
        and set(connected) < set(state["candidates"])
    ):
        state["wheels"] = next(iter(connected))
        state["arm"] = next(iter(set(state["candidates"]) - set(connected)))
        state.update(
            step="usb_restore" if step == "usb_remove" else "restore", boot=boot_id()
        )
    elif (
        action == "restored"
        and step in ("restore", "usb_restore")
        and sorted(connected) == state["candidates"]
    ):
        state["step"] = "paired"
        state.pop("boot", None)
        state.pop("sessions", None)
    else:
        raise ValueError(
            "Cable check did not match. Recheck status and the cable before continuing."
        )


def command(action):
    with locked() as state:
        connected = devices()
        if action == "begin" and state["step"] == "new":
            advance(state, "stage", connected)
        advance(state, action, connected)
        save(state)


PROMPT = {
    "new": "Start calibration in TidyBot Robot to identify the USB cables.",
    "staged": "Two USB adapters found. Calibration starts by identifying the arm cable.",
    "remove": "Shut down the Pi normally, then disconnect all power. Unplug only the lower arm board’s USB data cable at the Pi. Keep the wheel cable connected. Have the technician restart the approved setup with all motors still isolated. The UPS lead powers the Pi via USB-C; it is not a driver cable. Stop on any power warning.",
    "restore": "Shut down the Pi normally, then disconnect all power. Reconnect the same arm USB cable. Have the technician restart the approved setup with all motors still isolated. The UPS lead powers the Pi via USB-C; it is not a driver cable. Stop on any power warning.",
    "usb_remove": "Follow the USB-only check in calibration. Keep driver power unchanged.",
    "usb_restore": "Follow the USB-only check in calibration. Keep driver power unchanged.",
    "paired": "Cables identified. Keep the motors isolated for arm and camera checks.",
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
    if step in USB_STEPS:
        try:
            usb_check(state, connected)
        except ValueError as exc:
            step, prompt = "mismatch", str(exc)
    if step in ("remove", "restore") and not connected:
        prompt = "Neither adapter is visible. Stop and check both connections before continuing."
    elif (step, len(connected)) in (("remove", 1), ("restore", 2)) and state.get(
        "boot"
    ) == boot_id():
        prompt = "Stop. The Pi has not restarted. Shut down normally and isolate all power before changing cables."
    elif step == "remove" and len(connected) == 1:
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
        last = result.get("result", "unchecked")
        if last == "sampling":
            last = "incomplete" if not check_in_progress() else "sampling"
        return {
            "name": name,
            "id": number,
            "last": last,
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
    state.pop("review", None)
    state["checks"][target] = {"result": result, "at": time.time(), **data}
    save(state)
