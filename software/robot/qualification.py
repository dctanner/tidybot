"""Stand evidence for first use. Never an actuator permit or a motion qualification."""

import re
import time
from pathlib import Path

import joint_ranges
import motor_setup as motors
from setup_store import checksum

BATCH_SECONDS = 24 * 60 * 60
TARGETS = ("arm", "ranges", "left", "right")
# The technician must cite an actual reviewed report for each scope, not just tick a box.
ELECTRICAL = {
    "supply": "Electrical approval: UPS 5 V to Pi USB-C, two USB links, GPIO unmated, no backfeed, polarity, isolation and current limits",
    "travel": "Approved supported, independently torque-free range procedure, reference positions and travel bounds for all five joints",
    "stand": "Stand approval: restraints, independent power cut and recovery procedure tested",
}
REVIEW = {
    "arm": "All five motors: identity, direction, zero references, travel limits and gripper gap",
    "wheels": "Both wheels: side, direction, scale, braking and stability",
    "stops": "Independent cutoff, watchdog and host-loss stopping tests",
}
PROMPTS = {
    "electrical": "Your arm reference is saved. Stay clear while a qualified operator checks the power supply and test stand. You don’t need the sheet yet.",
    "arm": "Next we’ll check that all five arm motors respond while the arm rests on its support. Stay clear of the stand.",
    "ranges": "Joint ranges are next. The local stand records the middle and both ends of each joint’s approved travel. No settings are written.",
    "left": "Next up is the left wheel on its own. Stay clear while the wheel is checked.",
    "right": "The right wheel is next. Stay clear while it’s checked on its own.",
    "hold": "This check didn’t finish or has expired. Stay clear. Motor power must be isolated and the cause resolved before another test.",
    "sampling": "Please stay clear. Waiting for the readings and confirmation that motor power is off again.",
    "review": "All seven motors responded and the five joint ranges are recorded. The arm, wheel and stopping test reports still need a qualified review.",
    "reviewed": "The motor checks and safety review are saved. This doesn’t enable movement.",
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


def assess(state, arm):
    """Return only a stage and count; reviewer names, reports and ticks stay private."""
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
    row = state["checks"].get("ranges", {})
    if stage == "sampling" and row.get("result") == "sampling":
        result["ranges"] = [
            name for name in motors.ARM if name in row.get("observed", [])
        ]
        result["prompt"] = (
            "All five joints were observed in both directions. Stay clear while the stand confirms isolation and checks the endpoints."
            if row.get("finished")
            else "Recording joint ranges at the stand. Stay clear. Both directions must be observed for each joint."
        )
    return result


def sign(state, arm, stage, reviewer, reports):
    now = time.time()
    entry = {"at": now, "reviewer": reviewer, "reports": reports}
    if stage == "electrical" and documented(entry, ELECTRICAL):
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
