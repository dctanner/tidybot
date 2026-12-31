"""Pi session's first-use guide. No device APIs. Studio only sees describe()."""

import fcntl
import json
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
# Only these steps can be performed in chat. The wrist stays pending after
# local qualification: no physical multi-pose controller is available yet.
PARTS = ("cables", "arm", "front")
BOOK_METHOD = "upright_a4_v2"
ARM_REFERENCE = motor_setup.ARM_REFERENCE
BURST = 4  # Fresh front frames. Last frame is for validation.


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
        or any(p not in (*PARTS, "wrist") for p in state["todo"])
    ):
        raise ValueError("Unknown calibration record. Keep it for inspection.")
    # Retire the legacy still-wrist job, not the existing record. Never let
    # its old paired scan token auto-advance or stand in for hand-eye data.
    if "wrist" in state["todo"]:
        if state["todo"][0] == "wrist":
            state.update(
                checking=False,
                run=None,
                work={},
                hint="",
            )
        state["todo"] = [p for p in state["todo"] if p != "wrist"]
    # A front job queued under the old ordering must not skip a missing
    # prerequisite or resume an already running, pre-review scan.
    if state["todo"] == ["front"] and not state.get("work", {}).get("session"):
        state["run"] = None
    if state["todo"][:1] == ["cables"] and motor_setup.report()["step"] == "paired":
        # Pairing and queue commits are separate. A restart between them
        # must not prompt the person to handle an already identified cable.
        state["todo"].pop(0)
        state.update(motor_isolation_at=0, cable_check=False, usb_approved=False)
    if state.pop("stand_paused", False):
        state["paused"] = True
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
    part = state["todo"][0]
    if part == "cables":
        # Only cable handling uses this clearance. A visual match never grants it.
        fresh = (
            not state.get("paused")
            and state.get("boot") == motor_setup.boot_id()
            and 0 <= now - state.get("motor_isolation_at", 0) < 900
        )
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
    if state.get("paused"):
        return "paused"
    if part == "arm":
        return "pose"
    return (
        "scanning"
        if state.get("run")
        and part == "front"
        and state["work"].get("session") is True
        and state.get("boot") == motor_setup.boot_id()
        and 0 <= now - state["started"] < 20
        else "paper"
    )


PROMPTS = {
    "paused": "Your place is saved. Say “continue” when you’re ready.",
    "safety": (
        "Leave both driver boards powered and the cables in place. Cable handling requires a stable, level surface, blocked wheels, "
        "a supported arm and a separate physical cutoff for the motors. Pause if a power warning is unresolved. "
        "Has your setup been approved for this cable check?"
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
    "pose": (
        "Leave the robot and books as they are. Look from the side without touching anything. "
        "In the picture, the wheels rest on a level surface and the books support the forearm. "
        "The SO-101 has one fixed finger and one hinged jaw. "
        "Do the arm and open gripper already match the picture in Studio?"
    ),
    "paper": (
        "Print Studio’s landscape A4 sheet at 100%. Check the bar is 99.5–100.5 mm. No cutting. "
        "Fold once to 90° with the codes inside. Stand it on the same surface facing the robot, "
        "fold centred 600 mm ahead of the shoulder. Stay outside the robot’s reach. "
        "Is the folded sheet in place?"
    ),
    "scanning": "Leave the sheet still while I check the front camera. I’ll take four frames automatically.",
    "wrist_wait": (
        "The front check is saved. The hand camera still needs views from several arm positions. "
        "Automatic arm movement is available only in simulation. Leave the arm alone. "
        "Setup is on hold; no movement is enabled."
    ),
}


def arm_reference(row):
    if row.get("reference") != ARM_REFERENCE:
        # Preserve the record for review, but a ruler measurement or a
        # visual match from an unidentified hand cannot authorize a batch.
        return "recheck"
    if row.get("method") == "visual":
        return "visual"
    # Tagged ruler records only: nominal model span is a plausibility
    # check, never a conversion from encoder ticks to aperture.
    mm = row.get("mm", {})
    if all(
        type(mm.get(k)) in (int, float) and lo <= mm[k] <= hi
        for k, lo, hi in (("reach", 23, 33), ("rise", 0, 10), ("gap", 6, 85))
    ):
        return "measured"
    return "recheck"


def saved_parts(todo, saved, sources, motors):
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
            parts[part] = arm_reference(saved[part])
        elif not sources.get(part):
            parts[part] = "offline"
        elif sources[part] != saved[part]["source"]:
            parts[part] = "changed"
        else:
            # A legacy lens is usable for a new book check, but does not
            # document alignment to the current uncut target by itself.
            parts[part] = (
                "aligned"
                if (
                    saved[part].get("method") == BOOK_METHOD
                    and "book_from_camera" in saved[part]
                    and type(saved[part].get("tags")) is int
                    and 16 <= saved[part]["tags"] <= 96
                    and type(saved[part].get("withheld")) is int
                    and 0 < saved[part]["withheld"] < saved[part]["tags"]
                    and type(saved[part].get("check_px")) in (int, float)
                    and 0 <= saved[part]["check_px"] <= 2.5
                )
                else "recheck"
            )
    parts["wrist"] = "pending" if sources.get("wrist") else "offline"
    return parts


def preflight_issue(motors, part, online, power):
    if not power:
        return "The Pi reported a power warning or couldn’t check power. Stop here. Leave everything connected and get qualified help."
    if motors["step"] in ("error", "mismatch"):
        return motors["prompt"]
    if motors["step"] in ("new", "staged") and motors.get("connected") != 2:
        return "I can’t identify two USB controllers. Leave the cables alone and get help checking the connections."
    # Never interrupt a cable recovery prompt for a dropped preview.
    if len(online) != 2 and part != "cables":
        missing = (
            "front and hand cameras"
            if not online
            else "front camera"
            if "front" not in online
            else "hand camera"
        )
        return f"No fresh preview from the {missing}. Stay clear. Restore the preview before continuing. Don’t move the arm."
    return ""


def describe(state, sources, motors=None):
    motors = motors or motor_setup.report()
    todo, saved, work = state["todo"], state["saved"], state["work"]
    parts = saved_parts(todo, saved, sources, motors)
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
    if current == "safety" and motors["step"] in ("new", "staged"):
        prompt = (
            "I can see two USB connections, but I can’t tell which one controls the arm. "
            "Leave both cables connected. With just the books and a level surface, stop here. "
            "Don’t unplug a cable to find out."
        )
    if current == "top_check" and motors["step"] in motor_setup.TOP_USB:
        prompt = "Leave the cables as they are. If a power warning is unresolved, pause here. Is the top board’s USB-C check still cleared to continue with power on?"
    if current == "usb_check" and motors["step"] in motor_setup.ARM_USB:
        prompt = "Do not change any connections yet. Has this setup been cleared again for USB changes with the boards powered?"
    if current == "usb_remove" and motors["connected"] == 1:
        prompt = "One USB adapter left. Was it only the lower arm board’s USB cable you removed? Leave it out until asked."
    if current == "usb_restore" and motors["connected"] == 2:
        prompt = "Both original adapters detected. Did you reconnect the same arm USB lead in its original socket?"
    # Resolve the visible stage from live evidence, not the historical order
    # in the draft. An old front job stays queued behind the stand review.
    part = todo[0] if todo else None
    online = [name for name in ("front", "wrist") if sources.get(name)]
    power = motor_setup.power_clear()
    paired = parts["cables"] == "paired"
    issue = preflight_issue(motors, part, online, power)
    stand = None
    powered = review = "pending"
    stage = "robot"
    if issue:
        current, part, prompt = "preflight", None, issue
    elif paired and part != "cables":
        stage = "motors"
        if parts["arm"] in ("visual", "measured"):
            stand = qualification.progress(saved["arm"])
            phase = stand["stage"]
            if phase in ("review", "reviewed"):
                powered = "verified"
            if phase == "reviewed":
                review = "reviewed"
                stage = "cameras"
                if parts["front"] == "aligned":
                    current, part = "wrist_wait", "wrist"
                else:
                    part = "front"
                    if current != "scanning" or any(
                        work.get(p + "_source") != sources.get(p)
                        for p in ("front", "wrist")
                    ):
                        current = "paper"
                prompt = PROMPTS[current]
            else:
                current = "stand"
                part = "qualification" if phase == "review" else "powered"
                prompt = stand["prompt"]
        elif part != "arm":
            current, part, prompt = (
                "idle",
                None,
                "Let’s check your arm and wheels next.",
            )
    elif part != "cables":
        current, part, prompt = (
            "idle",
            None,
            "Leave everything plugged in. I’ll check which USB connections I can identify.",
        )
    if state.get("paused"):
        if current == "stand" and stand["stage"] not in ("sampling", "hold"):
            prompt = "Your place is saved. Say “continue” to resume. Pausing doesn’t cut motor power."
            stand = dict(stand, prompt=prompt)
        elif current not in ("preflight", "stand", "safety"):
            current, prompt = "paused", PROMPTS["paused"]
    parts.update(powered=powered, qualification=review)
    needs = [
        p
        for p in ("cables", "arm", "powered", "qualification", "front", "wrist")
        if parts[p] in ("missing", "changed", "pending", "recheck", "offline")
    ]
    front = saved.get("front", {})
    return {
        "stage": stage,
        "preflight": {"power_clear": power, "previews": online},
        "alignment": {k: front[k] for k in ("tags", "withheld", "check_px")}
        if parts["front"] == "aligned"
        else None,
        "parts": parts,
        "stand": stand,
        "part": part,
        "top_detached": motors["step"] in motor_setup.TOP_USB
        and motors["connected"] == 1,
        "step": current,
        "prompt": prompt,
        "count": work.get("stable", 0) if current == "scanning" else 0,
        "total": BURST,
        "seen": work.get("seen", [0, 0]) if current == "scanning" else [0, 0],
        "dots": work.get("dots", [])
        if current == "scanning"
        and sources.get(part)
        and sources.get(part) == work.get("front_source")
        and 0 <= time.time() - work.get("at", 0) < 1.25
        else [],
        "hint": "The front camera changed. This scan will fit the replacement."
        if current == "paper" and parts["front"] == "changed"
        else state.get("hint", "")
        if current in ("paper", "scanning", "wrist_wait")
        else "",
        "needs": needs,
        "paused": state.get("paused", False),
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


def update(state, action, arg=None):
    if action == "pause":
        state.update(
            motor_isolation_at=0, run=None, paused=True, hint="", usb_approved=False
        )
        return
    sources = {p: preview(p).get("source") for p in ("front", "wrist")}
    status = describe(state, sources)
    current = status["step"]
    if current == "preflight":
        raise ValueError(status["prompt"])
    if action == "resume" and status["paused"] and current in ("paused", "stand"):
        state["paused"] = False
        return
    if action in ("begin", "check"):
        if status["paused"] and arg == "needed":
            raise ValueError(
                "Resume your saved guide rather than replacing the current step."
            )
        checking = action == "check"
        if arg == "wrist":
            raise ValueError(
                "Hand-camera calibration requires automatic arm motion. Do not position the arm by hand."
            )
        if checking and (arg != "front" or arg not in state["saved"]):
            raise ValueError("Choose the saved front camera.")
        if arg == "arm" and status["stage"] == "robot":
            raise ValueError("Identify the controllers first.")
        if arg == "front" and status["stage"] != "cameras":
            raise ValueError(
                "Finish the arm and wheel checks and review before setting up the sheet."
            )
        if arg == "needed":
            todo = [part for part in status["needs"] if part in PARTS]
            if current in ("stand", "wrist_wait"):
                return
            if not todo:
                raise ValueError(status["prompt"] or "Check camera status first.")
        elif arg in (*PARTS, "all"):
            todo = list(PARTS) if arg == "all" else [arg]
            if "cables" in todo and motor_setup.report()["step"] == "paired":
                todo.remove("cables")
                if not todo:
                    raise ValueError(
                        "Cables already identified. Restart pairing only if the wiring changed."
                    )
        else:
            raise ValueError("Choose needed, all, cables, arm or front.")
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
    elif action == "match" and current == "pose" and arg is None:
        # One user observation, not an encoder reading or a motion permit.
        # Existing mm records remain valid until an explicit replacement.
        finish(state, reference=ARM_REFERENCE, method="visual")
    elif action == "scan" and current == "paper":
        if arg != "front" or state["todo"] not in ([], ["front"]):
            raise ValueError("Only a confirmed camera session is available.")
        if (
            state.get("checking")
            and sources["front"] != state["saved"]["front"]["source"]
        ):
            raise ValueError("Different camera. Redo this lens instead of checking it.")
        state["todo"] = ["front"]
        state["work"] = {
            "front_source": sources["front"],
            "wrist_source": sources["wrist"],
            "session": True,
        }
        state.update(
            run=secrets.token_hex(12),
            boot=motor_setup.boot_id(),
            started=time.time(),
            hint="Looking for codes on both pages…",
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
                    "RuntimeMaxSec=55",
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
