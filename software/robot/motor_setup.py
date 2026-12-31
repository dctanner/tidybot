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
# The same controllers and servo IDs can be used with a different hand.
# A USB match is not evidence of the gripper geometry or horn indexing.
ARM_REFERENCE = "so101_hinged_side_L_v1"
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


# Persist the target in the phase. Never reinterpret an older arm-board
# check as a wheel-board check: it would swap the two bus identities.
TOP_USB = ("top_remove", "top_restore")
ARM_USB = ("usb_remove", "usb_restore")
USB_STEPS = (*TOP_USB, *ARM_USB)
COLD_STEPS = ("power_out", "power_back")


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
            "Stop here. The Pi reported a warning or couldn’t check its power. Leave the cables alone and get help."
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
    if state["step"] in ("usb_remove", "top_remove"):
        if any(now[key] != before[key] for key in now):
            raise ValueError(
                "Stop. A USB adapter restarted before removal was confirmed."
            )
    else:
        fixed, plug = (
            ("arm", "wheels") if state["step"] == "top_restore" else ("wheels", "arm")
        )
        kept, returning = state[fixed], state[plug]
        if now.get(kept) != before[kept]:
            raise ValueError("Stop. The other board did not stay connected.")
        if returning in now and (
            now[returning][:2] != before[returning][:2]
            or now[returning][2] == before[returning][2]
        ):
            raise ValueError(
                "Stop. I can’t verify a fresh USB connection at the original socket."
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


def cold_ready(state, connected):
    """Check USB evidence only. The owner confirms the separate supply lead."""
    if not power_clear():
        raise ValueError(
            "Stop here. The Pi reported a warning or couldn’t check its power. Leave the cables alone and get help."
        )
    if state["step"] == "staged":
        if len(connected) != 2 or sorted(connected) != state["candidates"]:
            raise ValueError(
                "We need both original USB cables connected before we start."
            )
        return False
    restarted = state["boot"] != boot_id()
    # Before each shutdown the adapter set must still match the previous boot.
    # On return, never direct another cable change if the expected set is wrong.
    # Remove: two before, one after. Restore: one before, two after.
    want_pair = not restarted if state["step"] == "power_out" else restarted
    if want_pair:
        matches = len(connected) == 2 and sorted(connected) == state["candidates"]
    elif restarted:
        matches = len(connected) == 1 and set(connected) < set(state["candidates"])
    else:
        matches = set(connected) == {state["wheels"]}
    if not matches:
        raise ValueError(
            "Stop here. The USB connections don’t match this step. Leave the cables alone and ask for help in TidyBot Robot."
        )
    return restarted


def advance(state, action, connected):
    if action == "cold" and state["step"] == "staged":
        cold_ready(state, connected)
        state.update(step="power_out", boot=boot_id())
        return
    if state["step"] in COLD_STEPS and action != "restart":
        if not cold_ready(state, connected):
            raise ValueError(
                "Wait for the Pi to restart before confirming the two leads."
            )
        if state["step"] == "power_out" and action == "both_out":
            state["wheels"] = next(iter(connected))
            state["arm"] = next(iter(set(state["candidates"]) - set(connected)))
            state.update(step="power_back", boot=boot_id())
        elif state["step"] == "power_back" and action == "both_back":
            state["step"] = "paired"
            state.pop("boot")
        else:
            raise ValueError(
                "Confirm both the USB and power leads for the current step."
            )
        return
    step = state["step"]
    if step in USB_STEPS and action != "restart":
        if step in TOP_USB:
            action = {"top_removed": "removed", "top_restored": "restored"}.get(action)
        if action not in ("removed", "restored"):
            raise ValueError("Check which board is being identified first.")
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
        action in ("begin", "top_usb")
        and step == "staged"
        and sorted(connected) == state["candidates"]
    ):
        if action == "top_usb":
            if len(connected) != 2 or not power_clear():
                raise ValueError(
                    "USB-only check blocked. Verify both adapters and investigate Pi power or throttling warnings."
                )
            state.update(
                step="top_remove", boot=boot_id(), sessions=usb_sessions(connected)
            )
        else:
            state.update(step="remove", boot=boot_id())
    elif (
        action == "removed"
        and step in ("remove", "usb_remove", "top_remove")
        and len(connected) == 1
        and set(connected) < set(state["candidates"])
    ):
        fixed, plug = ("arm", "wheels") if step == "top_remove" else ("wheels", "arm")
        state[fixed] = next(iter(connected))
        state[plug] = next(iter(set(state["candidates"]) - set(connected)))
        state.update(step=step.replace("remove", "restore"), boot=boot_id())
    elif (
        action == "restored"
        and step in ("restore", "usb_restore", "top_restore")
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
    "staged": "Two USB adapters found. Calibration starts with the top wheel board.",
    "power_out": "Shut down the Pi normally. Disconnect all power, including the UPS output and any charger. Only when everything is off, unplug the lower arm board’s USB cable at the Pi and its separate power lead at the board. Leave the wheel board’s cables in place. Cover the loose power plug so it can’t touch anything. Keep the motors disconnected from power. Come back to chat after the Pi restarts.",
    "power_back": "Shut down the Pi normally and disconnect all power again, including the UPS output and any charger. Only when everything is off, put the arm board’s power lead and USB cable back in their original sockets. Keep the motors disconnected from power. Come back to chat after the Pi restarts.",
    "remove": "Shut down the Pi normally, then disconnect all power. Unplug only the lower arm board’s USB data cable at the Pi. Keep the wheel cable connected. Keep motor power disconnected when the Pi restarts. The UPS lead powers the Pi via USB-C; it is not a driver cable. Stop on any power warning.",
    "restore": "Shut down the Pi normally, then disconnect all power. Reconnect the same arm USB cable. Keep motor power disconnected when the Pi restarts. The UPS lead powers the Pi via USB-C; it is not a driver cable. Stop on any power warning.",
    "top_remove": "Follow the top board USB-C check in calibration. Leave both power leads and the middle board alone.",
    "top_restore": "Follow the top board USB-C check in calibration. Leave both power leads and the middle board alone.",
    "usb_remove": "Follow the USB-only check in calibration. Keep driver power unchanged.",
    "usb_restore": "Follow the USB-only check in calibration. Keep driver power unchanged.",
    "paired": "Cables identified. Leave both boards connected. The arm reference is visual only.",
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
    ready = False
    if step in COLD_STEPS:
        try:
            ready = cold_ready(state, connected)
        except ValueError as exc:
            step, prompt = "mismatch", str(exc)
        if ready:
            prompt = (
                "Welcome back! I can see one driver board. Did you unplug both the USB cable and the power lead for just the lower arm board while everything was off?"
                if step == "power_out"
                else "Welcome back! I can see both original driver boards. Did you reconnect both arm board leads while everything was off?"
            )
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
    if results.get("arm", {}).get("reference") != ARM_REFERENCE:
        results = {key: row for key, row in results.items() if key in WHEELS}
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
        "confirm_leads": ready,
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
    if target in ("arm", "ranges"):
        data["reference"] = ARM_REFERENCE
    state["checks"][target] = {"result": result, "at": time.time(), **data}
    save(state)
