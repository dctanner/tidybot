"""Private fixture and event log. No policy import or model self-awarded outcomes."""

from dataclasses import dataclass
from itertools import product

import numpy as np

from . import docking, shapes
from .kinematics import SEAT, angle
from .model import JAWS, PAD_NAMES, ZONE

PLACEMENTS = (0.190, 0.180, 0.202, 0.184, 0.194, 0.188, 0.198, 0.182, 0.192, 0.200)
PADS = [{name for name in PAD_NAMES if name.startswith(jaw)} for jaw in JAWS]
SUPPORT = {"left", "right", "caster", "anti_tip"}
CORNERS = np.array(list(product([-0.015, 0.015], repeat=3)))


def fixture(seed, scenario, mobile=False):
    if scenario.startswith("playroom-"):
        from .playroom import fixture as playroom_fixture

        if not mobile:
            raise ValueError("playroom requires mobile base")
        return playroom_fixture(scenario.removeprefix("playroom-"))
    if scenario.startswith("lane-"):
        from .corridor import room

        if not mobile:
            raise ValueError("no base on fixed bench")
        return room(scenario)
    if scenario in docking.SCENARIOS:
        x = PLACEMENTS[seed % 10] if mobile else 0.212 + (seed % 5 - 2) * 0.001
        return (
            docking.fixture(seed, scenario, mobile)
            + f'''<body name="item" pos="{x} {(seed % 5 - 2) * 0.0007} .016"><freejoint/>
            <geom name="block" size=".015 .015 .015" mass="{(0.025, 0.032, 0.021)[seed % 3]}" rgba=".98 .33 .06 1"/></body>'''
        )
    if scenario.startswith("retain-"):
        return shapes.fixture(scenario.removeprefix("retain-"), seed)
    if scenario not in ("block", "unreachable", "empty"):
        raise ValueError("unknown scenario")
    if scenario == "empty":
        return ""
    x = PLACEMENTS[seed % 10] if scenario == "block" else 0.36
    y = (0, 0.001, -0.001, 0.002, -0.002)[seed % 5]
    mass = (0.025, 0.032, 0.021)[seed % 3]
    return f'''<body name="item" pos="{x} {y} .016"><freejoint/>
    <geom name="block" size=".015 .015 .015" mass="{mass}" rgba=".98 .33 .06 1"/></body>'''


@dataclass(frozen=True)
class EpisodeReport:
    lifted: bool
    hold_s: float
    released: bool
    dropped: bool
    forbidden: tuple
    unstable: bool
    in_zone: bool
    success: bool
    attempts: int
    first_attempt: bool
    peak_rise_m: float
    schema: int = 1


class Grader:
    def __init__(self, model, data):
        self.motion_observer = None
        self.names = [model.geom(i).name for i in range(model.ngeom)]
        self.item = {n for n in self.names if n == "block" or n.startswith("item_")}
        self.retention = "item_0" in self.item
        self.tray = "tray_base" in self.names
        self.start = data.body("item").xpos.copy() if self.item else None
        self.forbidden = set()
        self.unstable = self.lifted = self.dropped = self.released = self.in_zone = False
        self.both = self.airborne = False
        self.since = self.settled = None
        self.hold = self.peak = 0.0
        self.events = []
        self.attempts = 0
        self.closing = False

    def sample(self, d):
        if self.motion_observer is not None:
            self.motion_observer(d)
        t = d.time
        contacts = set()
        for c in d.contact:
            a, b = (self.names[i] for i in c.geom)
            if a in self.item or b in self.item:
                other = b if a in self.item else a
                contacts.add(other)
                if other in PAD_NAMES or other in ("floor", "tray_base"):
                    continue
            if "floor" in (a, b) and {a, b} & SUPPORT:
                continue
            self.forbidden.add((a, b))
        self.unstable |= bool(d.body("mount").xmat[8] < 0.99 or not np.isfinite(d.qpos).all())
        if self.start is None:
            return
        obj = d.body("item")
        rise = float(obj.xpos[2] - self.start[2])
        self.peak = max(self.peak, rise)
        if d.ctrl[4] < SEAT and not self.closing:
            self.attempts += 1
        self.closing = d.ctrl[4] < SEAT
        both = all(pad & contacts for pad in PADS)
        if both and rise >= 0.03 and "floor" not in contacts:
            if self.since is None:
                self.events.append((t, "lift"))
                self.since = t
            self.lifted = self.airborne = True
            self.hold = max(self.hold, t - self.since)
        else:
            self.since = None
        if self.airborne and not both:
            if rise > 0.005:
                self.dropped = True
                self.events.append((t, "drop"))
            self.airborne = False
        if (
            self.lifted
            and not contacts & PAD_NAMES
            and d.ctrl[4] >= angle(0.038)
            and not self.released
        ):
            self.released = True
            self.events.append((t, "released"))
        self.both = both
        if self.retention:
            return
        cx, cy, w, h = ZONE
        if self.tray:
            cx, cy = d.geom("tray_base").xpos[:2]
            w, h = docking.HALF
        corners = CORNERS @ obj.xmat.reshape(3, 3).T + obj.xpos
        inside = np.all(np.abs(corners[:, :2] - [cx, cy]) <= [w, h])
        if (
            self.released
            and inside
            and contacts == ({"tray_base"} if self.tray else {"floor"})
            and np.linalg.norm(obj.cvel) < 0.01
        ):
            if self.settled is None:
                self.settled = t
        else:
            self.settled = None
        self.in_zone = self.settled is not None and t - self.settled >= 0.2

    def report(self, aborted=False):
        completed = self.in_zone
        if self.retention:
            completed = self.both and self.since is not None
        success = (
            self.hold >= 2
            and completed
            and not (aborted or self.dropped or self.forbidden or self.unstable)
        )
        return EpisodeReport(
            self.lifted,
            self.hold,
            self.released,
            self.dropped,
            tuple(sorted(self.forbidden)),
            self.unstable,
            self.in_zone,
            success,
            self.attempts,
            success and self.attempts == 1,
            self.peak,
        )
