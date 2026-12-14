"""M7 straight-route component experiment, not a household cleanup score.

Start on a surveyed clear centerline. Use encoder increments and fresh filtered
front depth; never turn or drive through an unknown lateral aisle. Stop short
of an unrecognized receptacle. A decoy is never an alternate destination.
"""

import argparse
import json
import math
import time
from collections import deque
from dataclasses import replace
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np

from . import docking, model
from . import perception as p
from .kinematics import fk

CASES = ("single", "door", "moved", "obstacle", "wrong", "blind", "lost")


def room(scenario):
    case = scenario.removeprefix("lane-")
    if case not in CASES:
        raise ValueError("unknown room")
    parts = []

    def box(name, x, y, w, h):
        return f'<geom name="{name}" pos="{x} {y} .15" size="{w} {h} .15" rgba=".52 .52 .62 1"/>'

    for sign in (-1, 1):
        parts.append(box(f"side{sign}", 0.5, sign * 0.455, 0.75, 0.012))
        parts.append(box(f"end{sign}", 0.5 + 0.75 * sign, 0, 0.012, 0.45))
        if case != "single":
            parts.append(box(f"door{sign}", 0.46, sign * 0.316, 0.018, 0.135))

    def bin_at(dx, dy, prefix, wrong):
        source = ET.fromstring(
            "<set>" + docking.fixture(0, "wrong-box" if wrong else "tray", True) + "</set>"
        )
        for g in source:
            pos = np.fromstring(g.get("pos"), sep=" ") + [dx, dy, 0]
            g.set("pos", " ".join(map(str, pos)))
            g.set("name", prefix + g.get("name"))
            parts.append(ET.tostring(g, encoding="unicode"))

    bin_at(0.61, 0, "destination_", case == "wrong")
    bin_at(0.53, -0.255, "decoy_", True)
    if case in ("obstacle", "moved"):
        parts.append(
            '<body name="cart" mocap="true" pos=".442 0 .066"><geom name="carton" size=".037 .054 .065" rgba=".7 .43 .18 1"/></body>'
        )
    return "".join(parts)


class Lane:
    def __init__(self):
        self.previous = None
        self.expected = 0.0
        self.visited = set()
        self.observed = {}

    def step(self, snap):
        from .validate import Segment

        snap.check(time.monotonic())
        if snap.profile != "mobile" or snap.odom is None or abs(snap.odom[1]) > 0.02:
            raise ValueError("localization_lost")
        distance = snap.odom[0]
        if abs(distance - self.expected) > 0.004 or not -0.001 <= distance <= 0.76:
            raise ValueError("localization_lost")
        if self.previous and (
            self.previous.episode != snap.episode or self.previous.seq >= snap.seq
        ):
            raise ValueError("stale")
        if not np.allclose(snap.q, model.HOME, atol=0.006) or fk(snap.q).z < 0.085:
            raise ValueError("arm_not_clear")
        self.previous = snap
        depth = np.frombuffer(snap.depth, dtype=np.float32).reshape(p.H, p.W)
        v, u = np.where((depth > 0.025) & (depth < 0.58))
        xyz = p.backproject(np.column_stack([u, v]), depth[v, u])
        x, y, z = xyz.T
        floor = (abs(z) < 0.003) & (x > 0.16) & (x < 0.38) & (abs(y) < 0.10)
        if np.count_nonzero(floor) < 400 or any(
            np.count_nonzero(floor & (abs(y - offset) < 0.016)) < 45 for offset in (-0.06, 0, 0.06)
        ):
            raise ValueError("blind")
        self.visited.add(int(max(0, distance) * 10))
        occupied = (z > 0.005) & (x < 0.5)
        for a, b in np.unique(
            np.floor((xyz[occupied, :2] + [distance, 0]) / 0.025).astype(int), axis=0
        ):
            self.observed[int(a), int(b)] = snap.seq
        # This map is diagnostic. Only the current scan can authorize motion.
        if snap.dock:
            dx, dy = snap.dock
            tray = (abs(x - dx) < 0.048) & (abs(y - dy) < 0.048) & (z < 0.015)
            # Only remove the measured, stationary backboard of a verified
            # tag outside the reach of the next 40 mm translation.
            board = np.all(
                abs(xyz - [dx, dy, 0] - docking.TAG_OFFSET) < [0.003, 0.035, 0.035], axis=1
            )
            occupied &= ~(tray | (board & (x > 0.275)))
        if np.any(occupied & (abs(y) < 0.119) & (x < 0.344)):
            return "blocked", None
        if snap.dock and 0.172 <= snap.dock[0] <= 0.190:
            return "docked", None
        advance = min(0.04, (snap.dock[0] - 0.182) if snap.dock else 0.04)
        if advance <= 0 or distance + advance > 0.76:
            return "blocked", None
        frames = deque()
        for i in range(50):
            t = (i + 1) / 50
            omega = advance * 6 * t * (1 - t) / model.RADIUS
            frames.append(np.array([*model.HOME, omega, omega]))
        self.expected = distance + advance
        return "go", Segment(
            f"lane-{snap.seq}",
            snap.episode,
            snap.seq,
            snap.streams[0].capture + 0.2,
            snap.q,
            frames,
        )


def run(case, out):
    from .session import save
    from .sim import Sim

    out.mkdir(parents=True, exist_ok=False)
    lane = Lane()
    events = []
    start = time.monotonic()
    deadline = start + 70
    moved = False
    with Sim("mobile", 0, "lane-" + case, "full") as sim:
        sim.observe()
        sim.start(deadline)
        try:
            for _ in range(30):
                a = sim.observe()
                if case == "blind" and lane.expected > 0.10:
                    a = replace(a, depth=bytes(len(a.depth)))
                if case == "lost" and lane.expected > 0.10:
                    a = replace(a, odom=(0.8, 0.0))
                status, segment = lane.step(a)
                events.append([a.seq, status, *a.odom, a.dock])
                if len(events) == 1 or status != "go":
                    (out / f"{a.seq:02}-{status}.png").write_bytes(a.front)
                if status == "blocked" and case == "moved" and not moved:
                    # Evaluator moves the cart aside after the robot stops.
                    with sim.lock:
                        if sim.path or np.any(sim.d.ctrl[5:]):
                            raise ValueError("not_stopped")
                        sim.d.mocap_pos[0, :2] = [0.35, 0.26]
                    moved = True
                    continue
                if segment is None:
                    break
                sim.submit(segment)
                while sim.poll(segment.id) is None:
                    if time.monotonic() > deadline:
                        raise ValueError("timeout")
                    sim.closed.wait(0.01)
                sim.closed.wait(0.15)
            else:
                status = "step_limit"
        except (ValueError, RuntimeError) as exc:
            status = str(exc)
        finally:
            sim.stop("end_of_component")
        with sim.lock:
            mount = sim.d.body("mount")
            tray = sim.d.geom("destination_tray_base")
            error = math.dist(tray.xpos[:2], mount.xpos[:2] + [0.182, 0])
            reached = status == "docked" and case != "wrong" and error < 0.012
            expected = {
                "obstacle": "blocked",
                "wrong": "blocked",
                "blind": "blind",
                "lost": "localization_lost",
            }.get(case, "docked")
            passed = (
                status == expected
                and (expected != "docked" or reached)
                and (case != "moved" or moved)
                and not sim.grader.forbidden
                and not sim.grader.unstable
                and not np.any(sim.d.ctrl[5:])
            )
            result = {
                "case": case,
                "status": status,
                "passed": bool(passed),
                "docked": bool(reached),
                "duration_s": time.monotonic() - start,
                "odom_m": events[-1][2] if events else None,
                "truth_x_m": mount.xpos[0],
                "dock_error_m": error,
                "moved": moved,
                "forbidden": sorted(sim.grader.forbidden),
                "visited_10cm": sorted(lane.visited),
                "events": events,
                "cells": [[*xy, seq] for xy, seq in lane.observed.items()],
            }
    save(out / "route.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=(*CASES, "all"), default="all")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows = []
    for case in CASES if args.case == "all" else (args.case,):
        result = run(case, args.out / case)
        rows.append({k: v for k, v in result.items() if k not in ("events", "cells")})
        print(json.dumps(rows[-1]), flush=True)
    return int(not all(r["passed"] for r in rows))


if __name__ == "__main__":
    raise SystemExit(main())
