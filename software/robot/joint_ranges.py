"""Read-only range observations for TidyBot's five STS3215s, not motion limits."""

from collections import deque
from statistics import median

from motor_setup import ARM

# Noise/continuity rejection, NOT recommended travel or physical safety limits.
MIN_SIDE = 64
MAX_DELTA = 256


def ticks_ok(row):
    return (
        isinstance(row, list)
        and len(row) == len(ARM)
        and all(type(v) is int and 0 <= v < 4096 for v in row)
    )


def midpoints(row):
    # For an odd span choose the lower of the two middle encoder ticks.
    return [(a + b) // 2 for a, b in zip(row["low"], row["high"], strict=True)]


def coverage(row):
    if not all(ticks_ok(row.get(key)) for key in ("low", "center", "high")):
        return []
    if "start" in row and (
        not ticks_ok(row["start"])
        or row["center"] != midpoints(row)
        or any(
            not a <= b <= c
            for a, b, c in zip(row["low"], row["start"], row["high"], strict=True)
        )
    ):
        return []
    return [
        name
        for name, lo, mid, hi in zip(
            ARM, row["low"], row["center"], row["high"], strict=True
        )
        if MIN_SIDE <= mid - lo <= 2047
        and MIN_SIDE <= hi - mid <= 2047
        and 0 < lo < hi < 4095
    ]


def complete(row):
    return (
        type(row.get("samples")) is int
        and row["samples"] >= 12
        and coverage(row) == list(ARM)
    )


class Recorder:
    """Like LeRobot's record_ranges_of_motion, but filter spikes, reject
    wrap and never grant wrist roll an assumed full revolution."""

    def __init__(self, center, *, from_pose=False):
        if not ticks_ok(center):
            raise ValueError("Missing joint reference.")
        self.row = {
            "center": center.copy(),
            "low": center.copy(),
            "high": center.copy(),
            "samples": 0,
        }
        if from_pose:
            # The stationary L pose is a reference, not necessarily mid-travel.
            # For example, the open fingers can start at an endpoint.
            self.row["start"] = center.copy()
        self.window = deque([center.copy()], maxlen=3)

    def add(self, values):
        if not ticks_ok(values) or any(
            abs(a - b) > MAX_DELTA for a, b in zip(values, self.window[-1], strict=True)
        ):
            raise ValueError("Invalid position, jump or encoder wrap. Stop the check.")
        self.window.append(values.copy())
        self.row["samples"] += 1
        if len(self.window) < 3:
            return
        for i, samples in enumerate(zip(*self.window, strict=True)):
            value = median(samples)
            self.row["low"][i] = min(value, self.row["low"][i])
            self.row["high"][i] = max(value, self.row["high"][i])
        if "start" in self.row:
            self.row["center"] = midpoints(self.row)
