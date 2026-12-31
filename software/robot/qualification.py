"""Stand evidence for first use. Never an actuator permit or a motion qualification."""

import re
import time
from pathlib import Path

import joint_ranges
import motor_setup as motors
from setup_store import checksum

BATCH_SECONDS = 24 * 60 * 60
TARGETS = ("arm", "ranges", "left", "right")
# You must cite an actual reviewed report for each scope, not just tick a box.
ELECTRICAL = {
    "supply": "Electrical approval: UPS 5 V to Pi USB-C, two USB links, GPIO unmated, no backfeed, polarity, isolation and current limits",
    "travel": "Approved supported, independently torque-free range procedure, reference positions and travel bounds for all five joints",
    "stand": "Stand approval: restraints, independent power cut and recovery procedure tested",
}
REVIEW = {
    "arm": "All five motors: identity, direction, zero references, travel limits and SO-101 hinged jaw gap versus angle",
    "wheels": "Both wheels: side, direction, scale, braking and stability",
    "stops": "Independent cutoff, watchdog and host-loss stopping tests",
}
# Describe the next action, not a test that might not even have started.
# No chat answer can qualify the hardware. Only assess() advances the stage.
PROMPTS = {
    "electrical": (
        "Your visual arm check is saved. Leave the robot, books and cables as they are. "
        "Next is one recording of the starting position and travel of all five joints. "
        "It hasn’t started. The books alone can’t keep the arm from dropping during the range check."
    ),
    "arm": (
        "Use your approved stand procedure to check that all five arm motors respond without moving. "
        "The Pi compares two readings per motor. Look for “Responded” next to all five in Studio."
    ),
    "ranges": (
        "Find the middle position and both travel limits for each joint in your approved measurements. "
        "Use the approved stand procedure to compare those values with the Pi’s readings. "
        "The L-shaped picture doesn’t give you these limits."
    ),
    "left": (
        "Identify the left wheel from the robot’s point of view, facing forward. "
        "Use your approved single-wheel procedure for the left wheel only. "
        "The Pi checks ID 1, speed, temperature and faults. Look for “Verified” beside Left wheel."
    ),
    "right": (
        "Identify the right wheel from the robot’s point of view, facing forward. "
        "Use your approved single-wheel procedure for the right wheel only. "
        "The Pi checks ID 2, speed, temperature and faults. Look for “Verified” beside Right wheel."
    ),
    "hold": (
        "Stop here. A check failed, was interrupted or expired. Follow your stand’s isolation procedure. "
        "Check the last result on the Pi and resolve the cause before you retry."
    ),
    "sampling": (
        "Keep your hands away from the robot. Follow the prompts on the Pi. "
        "Confirm isolation there only after you’ve physically isolated motor power."
    ),
    "review": (
        "Compare the arm, wheel and emergency-stop test reports with this exact build. "
        "If you’re authorised to review them, record the passing report references on the Pi with motor power isolated. "
        "If any test is missing or failed, stop here."
    ),
    "reviewed": "You’ve saved the motor checks and safety review. This doesn’t enable movement.",
}


def reference(value):
    return (
        isinstance(value, str)
        and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{2,79}", value))
        and value.lower() not in ("yes", "none", "unknown", "n/a", "pass", "tbd")
    )


def documented(entry, scopes):
    reports = entry.get("reports", {})
    return reference(entry.get("reviewer")) and all(
        reference(reports.get(key)) for key in scopes
    )


def binding(state, arm):
    # A new physical arm reference or different controllers require a fresh batch.
    return checksum([state["robot"], state["arm"], state["wheels"], arm])


def valid_sample(target, row):
    if row.get("result") != "checked" or row.get("isolated") is not True:
        return False
    if target == "ranges":
        return joint_ranges.complete(row) and row.get("endpoints_confirmed") is True
    if target == "arm":
        ticks = row.get("ticks")
        return (
            isinstance(ticks, list)
            and len(ticks) == 5
            and all(type(t) is int and 0 <= t < 4096 for t in ticks)
        )
    return (
        type(row.get("id")) is int
        and row["id"] == motors.WHEELS.index(target) + 1
        and type(row.get("speed")) is int
        and row["speed"] == 0
        and type(row.get("temperature_c")) is int
        and 0 <= row["temperature_c"] < 50
        and type(row.get("fault")) is int
        and row["fault"] == 0
    )


def single_session(state):
    return state.get("electrical", {}).get("single_session") is True


def assess(state, arm):
    """Return only a stage and count; reviewer names, reports and ticks stay private."""
    if arm.get("reference") != motors.ARM_REFERENCE:
        return "electrical", 0
    electrical = state.get("electrical", {})
    if not documented(electrical, ELECTRICAL) or electrical.get("binding") != binding(
        state, arm
    ):
        return "electrical", 0
    now = time.time()
    start = last = electrical["at"]
    if not 0 < start <= now:
        return "hold", 0
    for index, target in enumerate(TARGETS):
        row = state["checks"].get(target)
        if (
            target in ("arm", "ranges")
            and row is not None
            and row.get("reference") != motors.ARM_REFERENCE
        ):
            return "hold", index
        if target == "ranges" and single_session(state):
            # A combined capture commits both records together, never just a pose.
            pose = state["checks"]["arm"]
            if (
                not row
                or row.get("start") != pose["ticks"]
                or row.get("at") != pose["at"]
            ):
                return "hold", index
        if row is None:
            return ("hold" if now - start > BATCH_SECONDS else target), index
        if (
            now - start <= BATCH_SECONDS
            and row.get("result") == "sampling"
            and row.get("boot") == motors.boot_id()
            and type(row.get("pid")) is int
            and Path("/proc", str(row["pid"])).is_dir()
            and motors.check_in_progress()
        ):
            return "sampling", index
        if not valid_sample(target, row) or not last <= row["at"] <= min(
            now, start + BATCH_SECONDS
        ):
            return "hold", index
        last = row["at"]
    review = state.get("review")
    if review is None:
        return ("hold" if now - start > BATCH_SECONDS else "review"), len(TARGETS)
    if (
        not documented(review, REVIEW)
        or not last <= review["at"] <= min(now, start + BATCH_SECONDS)
        or review.get("evidence") != checksum([electrical, state["checks"]])
    ):
        return "hold", 0
    return "reviewed", len(TARGETS)


def progress(arm):
    state = motors.load()
    if not motors.paired(state, motors.devices()):
        raise ValueError("Controllers changed during qualification.")
    stage, count = assess(state, arm)
    result = {
        "stage": stage,
        "verified": list(TARGETS[:count]),
        "target": TARGETS[count]
        if count < len(TARGETS)
        and stage in ("sampling", "hold")
        and state["checks"].get(TARGETS[count], {}).get("result")
        in ("sampling", "incomplete")
        else None,
        "prompt": PROMPTS[stage],
    }
    if single_session(state) and (
        stage == "arm" or (stage == "sampling" and result["target"] == "arm")
    ):
        row = state["checks"].get("arm", {})
        result["session"] = "ready" if stage == "arm" else "reference"
        if stage == "arm":
            result["prompt"] = (
                "One recording covers all five joints. The Pi first reads the supported L position, then tracks the lowest and highest readings for each joint in any order. Use only the approved local procedure."
            )
        elif row.get("finished"):
            result["session"] = "compare"
            result["prompt"] = (
                "Keep clear. After physical motor isolation, compare each starting position, low, calculated middle and high reading with the approved measurements at the Pi."
            )
        elif "observed" in row:
            result["session"] = "recording"
            result["prompt"] = (
                "The five starting positions are recorded. The Pi is tracking all five joints together. Keep clear and follow the local procedure. A detected span does not prove full travel."
            )
        if "observed" in row:
            result["ranges"] = [name for name in motors.ARM if name in row["observed"]]
        return result
    row = state["checks"].get("ranges", {})
    if stage == "sampling" and row.get("result") == "sampling":
        result["ranges"] = [
            name for name in motors.ARM if name in row.get("observed", [])
        ]
        result["prompt"] = (
            "After physical motor isolation, compare the low, middle and high readings for all five joints with the approved measurements on your stand. Confirm only if they match."
            if row.get("finished")
            else "Watch the five joint rows in Studio. Each needs readings on both sides of its middle position. Keep your hands clear and never go beyond the approved limits."
        )
    return result


def sign(state, arm, stage, reviewer, reports):
    if arm.get("reference") != motors.ARM_REFERENCE:
        raise ValueError("A fresh SO-101 arm reference is required.")
    now = time.time()
    entry = {"at": now, "reviewer": reviewer, "reports": reports}
    if stage == "electrical" and documented(entry, ELECTRICAL):
        if arm.get("method") == "visual":
            entry["single_session"] = True
        state.update(electrical=dict(entry, binding=binding(state, arm)), checks={})
        state.pop("review", None)
    elif (
        stage == "review"
        and documented(entry, REVIEW)
        and assess(state, arm)[0] == "review"
    ):
        state["review"] = dict(
            entry, evidence=checksum([state["electrical"], state["checks"]])
        )
    else:
        raise ValueError("Incomplete qualification evidence or wrong stage.")
    motors.save(state)
