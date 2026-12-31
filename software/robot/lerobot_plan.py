"""Offline only: compare a verified five-joint LeRobot file to stand evidence.

Requires LeRobot 0.7.0 on a separate workstation. No port, connection,
configuration or writes. Output is a review envelope, NOT a loadable profile.
"""

import argparse
import json
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path

import motor_setup as motors
import qualification
from setup_store import checksum


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate field in calibration file.")
    return dict(pairs)


def plan(record, profile, guide):
    if not isinstance(profile, dict) or set(profile) != set(motors.ARM):
        raise ValueError(
            "Expected TidyBot’s five channels, not a six-axis SO-101 profile."
        )
    fields = {"id", "drive_mode", "homing_offset", "range_min", "range_max"}
    for i, name in enumerate(motors.ARM, 1):
        p = profile[name]
        if not (
            isinstance(p, dict)
            and set(p) == fields
            and all(type(v) is int for v in p.values())
            and p["id"] == i
            and p["drive_mode"] in (0, 1)
            and -2047 <= p["homing_offset"] <= 2047
            and 0 <= p["range_min"] < p["range_max"] < 4096
        ):
            raise ValueError("Incompatible joint record: " + name)
    if not (
        record.get("version") == guide.get("version") == 1
        and record["robot"] == guide["robot"]
        and record["step"] == "paired"
        and record["arm"] != record["wheels"]
        and set(record["candidates"]) == {record["arm"], record["wheels"]}
        and qualification.assess(record, guide["saved"]["arm"])[0]
        in ("left", "right", "review", "reviewed")
    ):
        raise ValueError(
            "Missing or stale stand ranges, or mismatched robot and arm reference."
        )
    row = record["checks"]["ranges"]
    if version("lerobot") != "0.7.0":
        raise ValueError("Use LeRobot 0.7.0 for this adapter.")
    from lerobot.motors import Motor, MotorCalibration, MotorNormMode, SerialMotorsBus

    # SOFollower normally configures six channels and writes calibration. Use
    # only the pinned bus model definitions and its pure homing/normalization
    # calculations, with no serial transport or Robot.connect().
    joints = {
        name: Motor(
            i,
            "sts3215",
            MotorNormMode.RANGE_0_100
            if name == "gripper"
            else MotorNormMode.RANGE_M100_100,
        )
        for i, name in enumerate(motors.ARM, 1)
    }
    prior = {name: MotorCalibration(**p) for name, p in profile.items()}
    model = SerialMotorsBus(port="", motors=joints, calibration=prior)
    signs = {name: model._definition(name).homing_offset_sign for name in joints}
    if set(signs.values()) != {-1}:
        raise ValueError("Unexpected STS signs.")
    raw = {}
    for i, name in enumerate(joints):
        old = prior[name]
        low, center, high = (row[key][i] for key in ("low", "center", "high"))
        if not (
            old.range_min <= low < center < high <= old.range_max
            and 0 <= low + old.homing_offset
            and high + old.homing_offset < 4096
        ):
            raise ValueError("Range crosses current limits or wraps: " + name)
        raw[name] = center + old.homing_offset
    offsets = model._get_half_turn_homings(raw, signs)
    candidate = {}
    for i, name in enumerate(joints):
        shift = prior[name].homing_offset - offsets[name]
        lo, hi = row["low"][i] + shift, row["high"][i] + shift
        if not 0 < lo < 2047 < hi < 4095:
            raise ValueError("Re-centred range wraps: " + name)
        candidate[name] = MotorCalibration(
            id=i + 1,
            drive_mode=prior[name].drive_mode,
            homing_offset=offsets[name],
            range_min=lo,
            range_max=hi,
        )
    # Keep the actual observed pose separate from LeRobot's half-turn origin.
    start = row.get("start", row["center"])
    return {
        "review_only": True,
        "hardware_written": False,
        "arm_reference": motors.ARM_REFERENCE,
        "robot": record["robot"],
        "evidence": checksum([record["arm"], record["electrical"], row, profile]),
        "reference_in_prior_units": model._normalize(dict(enumerate(start, 1))),
        "observed_ticks_relative_to_reference": {
            name: {"low": row["low"][i] - start[i], "high": row["high"][i] - start[i]}
            for i, name in enumerate(joints)
        },
        "observed_candidate": {name: asdict(c) for name, c in candidate.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stand_record", type=Path)
    parser.add_argument("first_use_record", type=Path)
    parser.add_argument("verified_current_profile", type=Path)
    args = parser.parse_args()

    def record(path):
        data = json.loads(path.read_text(), object_pairs_hook=unique)
        if data.pop("checksum", None) != checksum(data):
            parser.error("Damaged stand or guide record.")
        return data

    profile = json.loads(
        args.verified_current_profile.read_text(), object_pairs_hook=unique
    )
    try:
        print(
            json.dumps(
                plan(record(args.stand_record), profile, record(args.first_use_record)),
                indent=2,
            )
        )
    except (KeyError, TypeError, ValueError) as exc:
        parser.error(f"Cannot make a settings plan: {exc}")


if __name__ == "__main__":
    main()
