"""Pi session's first-use guide. No device APIs. Studio only sees describe()."""

import fcntl
import json
import math
import os
import re
import secrets
import socket
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

import motor_setup
import qualification
from setup_store import checksum, read_record, telemetry

FILE = telemetry.STATE_DIR / "first-use.json"
RUNTIME = Path("/run/user") / str(os.getuid())
PARTS = ("cables", "arm", "front", "wrist")
MEASURES = ("reach", "rise", "gap")
VIEWS = 13  # 12 for fitting, one independent check


def preview(view, runtime=RUNTIME):
    """Only the bound camera service, never robot.json or a simulated feed."""
    path = runtime / ("tidybot-" + view) / "preview.json"
    try:
        if path.is_symlink() or not path.is_file():
            return {}
        with path.open("rb") as f:
            raw = json.loads(f.read(telemetry.MAX_FRAME + 1))
        if raw.get("timestamp", 0) > time.time():
            return {}
        sample = telemetry.clean(raw, time.time())
        if sample["state"] == "live" and sample["age"] <= 0.8 and sample.get(view):
            if isinstance(raw.get("source"), str) and re.fullmatch(
                "[0-9a-f]{64}", raw["source"]
            ):
                sample["source"] = raw["source"]
            return sample
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        RecursionError,
        OverflowError,
    ):
        pass
    return {}


def empty():
    return {
        "version": 1,
        "robot": socket.gethostname(),
        "saved": {},
        "todo": [],
        "work": {},
    }


def load():
    state = read_record(FILE, empty())
    if (
        not isinstance(state["saved"], dict)
        or not isinstance(state["work"], dict)
        or not isinstance(state["todo"], list)
        or any(p not in PARTS for p in state["todo"])
    ):
        raise ValueError("Unknown calibration record. Keep it for inspection.")
    return state


@contextmanager
def edit():
    FILE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with FILE.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = load()
        yield state
        telemetry.publish(FILE, dict(state, checksum=checksum(state)))


def step(state, motors=None):
    if not state["todo"]:
        return "idle"
    now = time.time()
    # Ask once under the clarified board-vs-motor wording. An older generic
    # "confirmed" is not evidence of a separate motor cutoff. Keep drafts.
    fresh = (
        not state.get("paused")
        and state.get("boot") == motor_setup.boot_id()
        and 0 <= now - state.get("motor_isolation_at", 0) < 900
    )
    if state["todo"][0] == "cables":
        report = motors or motor_setup.report()
        phase = report["step"]
        if phase in motor_setup.COLD_STEPS and not state.get("paused"):
            if report["confirm_leads"]:
                return "confirm_out" if phase == "power_out" else "confirm_back"
            return phase
        if phase in ("remove", "restore") and not state.get("paused"):
            return phase
        if fresh and state.get("cable_check"):
            if phase in motor_setup.USB_STEPS and state.get("usb_approved"):
                if phase == "top_remove" and report["connected"] == 1:
                    return "top_unplugged"
                if phase == "top_restore" and report["connected"] == 2:
                    return "top_reconnected"
                return phase
            if phase == "staged" and state.get("cold_option"):
                return "cold_check"
            if phase in ("staged", *motor_setup.TOP_USB):
                return "top_check"
            if phase in motor_setup.ARM_USB:
                return "usb_check"
        return "safety"
    if not fresh:
        return "safety"
    part = state["todo"][0]
    if part == "arm":
        return next(key for key in MEASURES if key not in state["work"])
    return (
        "scanning"
        if state.get("run") and 0 <= now - state["started"] < 180
        else "paper"
    )


PROMPTS = {
    "safety": (
        "Leave both driver boards powered. Don’t unplug any leads. "
        "Keep the robot on a stable surface, wheels blocked and empty arm supported in a resting position. "
        "Pause if the supply hasn’t been checked, a power warning is unresolved or you’re unsure. "
        "Is power to the five arm motors and both wheel motors physically cut off separately from the boards?"
    ),
    "top_check": (
        "Leave everything connected for now. We’ll use only the top wheel board’s USB-C cable. "
        "If a power warning is unresolved or you’re unsure, pause here. "
        "Has this robot already been cleared for unplugging and reconnecting that cable while it’s on?"
    ),
    "top_remove": (
        "Find the USB-C cable that runs from the top wheel board to the Pi. "
        "Unplug only the USB-C end at the top board. Leave both power leads and the middle arm board alone. "
        "Keep the cable out and tell me when it’s unplugged."
    ),
    "top_unplugged": "One board is still connected. Did you unplug only the USB-C cable at the top wheel board, leaving both power leads and the middle board untouched?",
    "top_reconnected": "Both boards are back. Did you reconnect the same USB-C cable to its original socket on the top wheel board?",
    "top_restore": (
        "Plug the same USB-C cable back into its original socket on the top wheel board. "
        "Leave both power leads and the middle arm board alone. Tell me when it’s back in."
    ),
    "cold_check": "Leave the cables as they are. If a power warning is still unexplained, pause here. Find the arm board just above the Pi. Can you see its USB cable and its separate power lead?",
    "usb_check": "Leave the cables in place. USB can carry power. Has this exact setup been cleared for unplugging and reconnecting the arm USB cable with both boards powered, without sending power back to the Pi or moving a motor?",
    "usb_remove": "Leave both boards powered. Trace the lower arm board’s USB cable. Unplug only its USB-A end at the Pi. Leave the UPS, wheel USB and all power leads alone. Tell chat when done.",
    "usb_restore": "Plug the same arm USB-A lead back into the same Pi socket. Do not change any power connections. Tell chat when done.",
    "reach": "Leave both boards powered. Look from the side with the front camera facing right. Match the drawing only if motor power is cut off and the supported arm moves freely. How far ahead of the bottom circle is the elbow centre, in mm?",
    "rise": "Keep the arm supported. The long section should be nearly level. How much higher is the circle by the hand than the elbow? Compare their centres in mm.",
    "gap": "The hand should point straight ahead with one finger above the other. Without putting anything between them, read the inside gap at the tips in mm. Leave the opening as it is.",
    "paper": "Print page 1 (FLOOR) on A4 at actual size. Check the bottom line measures 100 mm. Keep the page flat on stiff card. Ready for the camera?",
    "scanning": "Move only the paper. Follow the outline in the live picture and hold still at each stop. Keep all the squares visible.",
}


def describe(state, sources, motors=None):
    motors = motors or motor_setup.report()
    todo, saved, work = state["todo"], state["saved"], state["work"]
    parts = {}
    for part in PARTS:
        if part == "cables":
            phase = motors["step"]
            if phase in ("error", "mismatch"):
                parts[part] = "recheck"
            elif phase == "paired":
                parts[part] = "paired"
            else:
                parts[part] = (
                    "pending"
                    if part in todo or phase in ("remove", "restore")
                    else "missing"
                )
        elif part in todo:
            parts[part] = "pending"
        elif part not in saved:
            parts[part] = "missing"
        elif saved[part].get("suspect"):
            parts[part] = "recheck"
        elif part == "arm":
            parts[part] = "measured"
        elif not sources.get(part):
            parts[part] = "offline"
        elif sources[part] != saved[part]["source"]:
            parts[part] = "changed"
        else:
            parts[part] = "fitted"
    current = step(state, motors)
    prompt = PROMPTS.get(current, "")
    if (
        current
        in ("remove", "restore", *motor_setup.COLD_STEPS, "confirm_out", "confirm_back")
        or todo
        and todo[0] == "cables"
        and motors["step"] in ("error", "mismatch")
    ):
        prompt = motors["prompt"]
    if current == "top_check" and motors["step"] in motor_setup.TOP_USB:
        prompt = "Leave the cables as they are. If a power warning is unresolved, pause here. Is the top board’s USB-C check still cleared to continue with power on?"
    if current == "usb_check" and motors["step"] in motor_setup.ARM_USB:
        prompt = "Do not change any connections yet. Has this setup been cleared again for USB changes with the boards powered?"
    if current == "usb_remove" and motors["connected"] == 1:
        prompt = "One USB adapter left. Was it only the lower arm board’s USB cable you removed? Leave it out until asked."
    if current == "usb_restore" and motors["connected"] == 2:
        prompt = "Both original adapters detected. Did you reconnect the same arm USB lead in its original socket?"
    # Derive the final two stages from live prerequisites and persisted stand
    # evidence. Old first-use queues also flow into them without a migration.
    needs = [
        p for p in PARTS if parts[p] in ("missing", "changed", "pending", "recheck")
    ]
    part = todo[0] if todo else None
    stand = None
    powered = review = "pending"
    if not todo and not needs and "offline" not in parts.values():
        stand = qualification.progress(saved["arm"])
        phase = stand["stage"]
        if phase in ("review", "reviewed"):
            powered = "verified"
        if phase == "reviewed":
            review = "reviewed"
        else:
            current = "stand"
            part = "qualification" if phase == "review" else "powered"
            prompt = stand["prompt"]
    parts.update(powered=powered, qualification=review)
    needs.extend(p for p in ("powered", "qualification") if parts[p] == "pending")
    return {
        "parts": parts,
        "stand": stand,
        "part": part,
        "top_detached": motors["step"] in motor_setup.TOP_USB
        and motors["connected"] == 1,
        "step": current,
        "prompt": prompt,
        "count": len(work.get("samples", [])),
        "total": 1 if state.get("checking") else VIEWS,
        "hint": state.get("hint", "") if current != "safety" else "",
        "needs": needs,
        "paused": state.get("stand_paused", False)
        if current == "stand"
        else state.get("paused", False),
    }


def report(sources, motors=None):
    try:
        return describe(load(), sources, motors)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        RecursionError,
        StopIteration,
    ):
        return {"step": "error"}


def finish(state, **result):
    part = state["todo"].pop(0)
    state["saved"][part] = dict(at=time.time(), **result)
    state.update(work={}, hint="", run=None, checking=False)


def measure(state, key, value):
    # Approximate side-view checks against kinematics.U/L and the ElRobot rim gap.
    # These are human measurements, never servo zero offsets or motion limits.
    low, high, help_text = {
        "reach": (
            23,
            33,
            "Look from the side. The elbow centre should be about 28 mm ahead of the bottom circle.",
        ),
        "rise": (
            0,
            10,
            "Compare the two top circles. The one by the hand should be about 5 mm higher.",
        ),
        "gap": (
            0,
            54,
            "Use millimetres between the inside edges at the tips. Do not force the fingers.",
        ),
    }[key]
    if not math.isfinite(value) or not low <= value <= high:
        state["hint"] = "That reading looks off. " + help_text
        return
    state["work"][key] = value
    state["hint"] = ""
    if key == "gap":
        finish(state, mm=state["work"])


def update(state, action, arg=None):
    current = step(state)
    if action in ("begin", "check"):
        checking = action == "check"
        if checking and (arg not in ("front", "wrist") or arg not in state["saved"]):
            raise ValueError("Choose a previously fitted front or wrist camera.")
        if arg == "needed":
            sources = {p: preview(p).get("source") for p in ("front", "wrist")}
            status = describe(state, sources)
            todo = [part for part in status["needs"] if part in PARTS]
            if status["step"] == "stand":
                state["stand_paused"] = False
                return
            if not todo:
                raise ValueError("Nothing missing. Choose which part to redo.")
        elif arg in (*PARTS, "all"):
            todo = list(PARTS) if arg == "all" else [arg]
            if "cables" in todo and motor_setup.report()["step"] == "paired":
                todo.remove("cables")
                if not todo:
                    raise ValueError(
                        "Cables already identified. Restart pairing only if the wiring changed."
                    )
        else:
            raise ValueError("Choose needed, all, cables, arm, front or wrist.")
        # Starting over replaces the active draft. Keep prior results until success.
        state.update(
            todo=todo,
            cable_check=False,
            cold_option=False,
            usb_approved=False,
            checking=checking,
            work={},
            motor_isolation_at=0,
            run=None,
            hint="",
            paused=False,
        )
    elif action in ("pause", "resume") and current == "idle":
        # The stand has no chat-driven advance or sign-off action.
        state["stand_paused"] = action == "pause"
    elif action == "pause" and current != "idle":
        state.update(
            motor_isolation_at=0, run=None, paused=True, hint="", usb_approved=False
        )
    elif action == "safe" and current == "safety" and state["todo"][0] == "cables":
        phase = motor_setup.report()["step"]
        if phase == "new":
            motor_setup.command("stage")
            phase = "staged"
        if phase == "paired":
            state["todo"].pop(0)
            state.update(motor_isolation_at=0, paused=False)
        elif phase in ("staged", *motor_setup.USB_STEPS):
            state.update(
                cable_check=True,
                cold_option=False,
                usb_approved=False,
                motor_isolation_at=time.time(),
                boot=motor_setup.boot_id(),
                paused=False,
            )
        elif phase in ("remove", "restore", *motor_setup.COLD_STEPS):
            state.update(motor_isolation_at=0, paused=False)
        else:
            raise ValueError(
                "Cannot verify the USB controllers or Pi power. Stop and get help."
            )
    elif (
        current == "top_check"
        and action == "cold_option"
        and motor_setup.report()["step"] == "staged"
    ):
        state["cold_option"] = True
    elif current == "cold_check" and action == "cold":
        motor_setup.command("cold")
    elif current == "top_check" and action == "top_usb":
        phase = motor_setup.report()["step"]
        if phase == "staged":
            motor_setup.command("top_usb")
        elif phase not in motor_setup.TOP_USB:
            raise ValueError("Cannot switch methods during a cable check.")
        state["usb_approved"] = True
    elif current == "usb_check" and action == "usb":
        # Resume only a pre-existing arm USB session.
        state["usb_approved"] = True
    elif (current, action) in (
        ("top_unplugged", "top_removed"),
        ("top_reconnected", "top_restored"),
        ("confirm_out", "both_out"),
        ("confirm_back", "both_back"),
        ("remove", "removed"),
        ("restore", "restored"),
        ("usb_remove", "removed"),
        ("usb_restore", "restored"),
    ):
        motor_setup.command(action)
        if action in ("restored", "both_back", "top_restored"):
            state["todo"].pop(0)
            state.update(
                motor_isolation_at=0,
                paused=False,
                cable_check=False,
                usb_approved=False,
            )
    elif action == "safe" and current == "safety":
        state.update(
            boot=motor_setup.boot_id(),
            motor_isolation_at=time.time(),
            paused=False,
            run=None,
            hint="",
        )
    elif action in MEASURES and action == current:
        measure(state, action, float(arg))
    elif action == "scan" and current == "paper":
        part = state["todo"][0]
        source = preview(part).get("source")
        if not source:
            raise ValueError(
                "No fresh bound " + part + " view. Check the camera service first."
            )
        if state.get("checking") and source != state["saved"][part]["source"]:
            raise ValueError("Different camera. Redo this lens instead of checking it.")
        if state["work"].get("source") != source:
            state["work"] = {"source": source, "samples": []}
        state.update(
            run=secrets.token_hex(12), started=time.time(), hint="Hold the sheet still."
        )
    else:
        raise ValueError("Check status first. Current step: " + current)


def command(action, arg):
    with edit() as state:
        if action not in ("pause", "resume") and motor_setup.check_in_progress():
            raise ValueError(
                "Wait until the test is finished and motor power is disconnected."
            )
        update(state, action, arg)
        run = state.get("run")
    if action == "scan":
        # Independent of SSH turn lifetime. A pause or new guide revokes this run.
        try:
            subprocess.run(
                [
                    "systemd-run",
                    "--user",
                    "--collect",
                    "--quiet",
                    "-p",
                    "RuntimeMaxSec=190",
                    "-p",
                    "NoNewPrivileges=yes",
                    "-E",
                    "OPENBLAS_NUM_THREADS=1",
                    str(Path.home() / ".local/cameras/bin/python"),
                    "-I",
                    str(Path(__file__).with_name("lens_scan.py")),
                    run,
                ],
                timeout=8,
                check=True,
            )
        except (OSError, subprocess.SubprocessError):
            with edit() as state:
                if state.get("run") == run:
                    state.update(
                        run=None, hint="Could not start. Check the camera installation."
                    )
            raise ValueError("Could not start the camera check.") from None
