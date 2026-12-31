"""Stand evidence for first use. Never an actuator permit or a motion qualification."""

import re
import time
from pathlib import Path

import motor_setup as motors
from setup_store import checksum

BATCH_SECONDS = 24 * 60 * 60
TARGETS = ("arm", "left", "right")
# The technician must cite an actual reviewed report for each scope, not just tick a box.
ELECTRICAL = {
    "supply": "Electrical approval: UPS 5 V to Pi USB-C, two USB links, GPIO unmated, no backfeed, polarity, isolation and current limits",
    "stand": "Stand approval: restraints, independent power cut and recovery procedure tested",
}
REVIEW = {
    "arm": "All five motors: identity, direction, zero references, travel limits and gripper gap",
    "wheels": "Both wheels: side, direction, scale, braking and stability",
    "stops": "Independent cutoff, watchdog and host-loss stopping tests",
}
PROMPTS = {
    "electrical": "Stop here and keep motor power disconnected. A qualified technician at the robot must review the electrical supply, stand and emergency cutoff before the powered checks.",
    "arm": "Technician only: waiting for stationary readings from all five supported arm motors. Keep clear of the stand.",
    "left": "Technician only: waiting for a stationary check of the left wheel alone. Keep clear of the stand.",
    "right": "Technician only: waiting for a stationary check of the right wheel alone. Keep clear of the stand.",
    "hold": "A check was interrupted, failed or expired. Stop and have the technician isolate power, investigate and repeat the electrical review.",
    "sampling": "Technician check in progress. Keep clear. Waiting for feedback and confirmation that motor power is disconnected again.",
    "review": "All seven motors returned stationary feedback. A qualified reviewer must now document the arm, wheel and stop tests. Feedback alone is not qualification.",
    "reviewed": "Powered checks and technician qualification review recorded. This is not permission to move the robot.",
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
        return ("hold" if now - start > BATCH_SECONDS else "review"), 3
    if (
        not documented(review, REVIEW)
        or not last <= review["at"] <= min(now, start + BATCH_SECONDS)
        or review.get("evidence") != checksum([electrical, state["checks"]])
    ):
        return "hold", 0
    return "reviewed", 3


def progress(arm):
    state = motors.load()
    if not motors.paired(state, motors.devices()):
        raise ValueError("Controllers changed during qualification.")
    stage, count = assess(state, arm)
    return {"stage": stage, "verified": list(TARGETS[:count]), "prompt": PROMPTS[stage]}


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
