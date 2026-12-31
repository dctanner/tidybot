"""Versioned immutable records. Host timestamps are monotonic seconds."""

import math
from dataclasses import dataclass

CALIBRATION = "so101-proxy-v1"
CAD_CALIBRATION = "so101-cad-v1"
FULL_CALIBRATION = "so101-full-v1"
CALIBRATION_BY_GEOMETRY = {
    "proxy": CALIBRATION,
    "cad": CAD_CALIBRATION,
    "full": FULL_CALIBRATION,
}
VIEWS = ("front", "depth", "wrist", "joint")


@dataclass(frozen=True)
class Stream:
    view: str
    seq: int
    capture: float
    receipt: float
    robot_time: float


@dataclass(frozen=True)
class Candidate:
    id: int
    low: tuple
    high: tuple
    points: tuple
    bbox: tuple
    yaw: float


@dataclass(frozen=True)
class Snapshot:
    episode: str
    seq: int
    profile: str
    streams: tuple[Stream, ...]
    q: tuple
    objects: tuple[Candidate, ...]
    front: bytes
    wrist: bytes
    depth: bytes
    odom: tuple | None = None
    calibration: str = CALIBRATION
    schema: int = 1
    dock: tuple | None = None

    def check(self, now):
        required = VIEWS + (("odom",) if self.profile == "mobile" else ())
        if self.schema != 1 or self.calibration not in CALIBRATION_BY_GEOMETRY.values():
            raise ValueError("uncalibrated")
        if self.profile not in ("fixed", "mobile") or (self.odom is None) != (
            self.profile == "fixed"
        ):
            raise ValueError("profile")
        if (
            tuple(s.view for s in self.streams) != required
            or not all((self.front, self.wrist, self.depth))
            or len(self.depth) != 320 * 240 * 4
        ):
            raise ValueError("missing_stream")
        if len(self.q) != 5 or not all(map(math.isfinite, self.q + (self.odom or ()))):
            raise ValueError("invalid_feedback")
        for s in self.streams:
            if not (
                s.seq == self.seq
                and now - 0.2 <= s.capture <= s.receipt <= now
                and math.isfinite(s.robot_time)
            ):
                raise ValueError("stale")
        if abs(self.streams[0].capture - self.streams[1].capture) > 0.1:
            raise ValueError("skew")


@dataclass(frozen=True)
class Binding:
    episode: str
    profile: str
    task: str
    target: int
    snapshot: int
    segment: str
    calibration: str
    start: tuple


@dataclass(frozen=True)
class Proposal:
    binding: Binding
    steps: tuple
    end: tuple
    schema: int = 1


@dataclass(frozen=True)
class ExecutionResult:
    segment: str
    status: str
    measured: tuple
    elapsed: float
    schema: int = 1
