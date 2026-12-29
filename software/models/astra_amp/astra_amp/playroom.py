"""MuJoCo-only playroom survey, bounded route execution and independent scoring."""

import argparse
import json
import math
import time
from collections import deque
from dataclasses import replace
from pathlib import Path

import numpy as np

from . import model
from .contracts import FULL_CALIBRATION
from .navigation import (
    AXLE,
    EYE,
    RADIUS,
    Bounds,
    Grid,
    Localizer,
    export_map,
    finite,
    load_map,
    rotation,
    scan,
    wrap,
)
from .validate import Segment

DEFAULT_BOX = (-0.96, -1.18, 1.82, 1.18)
DEFAULT_GOAL = (1.30, -0.33)
LAYOUTS = ("studio", "open", "chairs")


def fixture(layout):
    if layout not in LAYOUTS:
        raise ValueError("unknown playroom fixture")

    def box(name, x, y, w, h, z, color=".5 .56 .63"):
        return f'<geom name="{name}" pos="{x} {y} {z / 2}" size="{w / 2} {h / 2} {z / 2}" rgba="{color} 1"/>'

    parts = [
        box("west", -1.18, 0, 0.06, 2.98, 0.65),
        box("east", 2.13, 0, 0.06, 2.98, 0.65),
        box("north", 0.475, 1.46, 3.30, 0.06, 0.65),
        box("south", 0.475, -1.46, 3.30, 0.06, 0.65),
        box("bookcase", -0.68, 0.83, 0.39, 0.31, 0.46, ".75 .5 .22"),
        box("cabinet", 1.83, -1.24, 0.48, 0.36, 0.35, ".36 .55 .39"),
    ]
    if layout != "open":
        parts.append(box("table", 0.64, 0.185, 0.22, 0.26, 0.32, ".25 .57 .67"))
    if layout == "chairs":
        parts.extend(
            [
                box("seat", -0.75, -0.86, 0.25, 0.36, 0.22),
                box("chair", 0.79, 1.08, 0.23, 0.32, 0.23),
            ]
        )
    parts.append(
        '<body name="cart" mocap="true" pos="-1 -1.16 .10"><geom name="crate" size=".075 .075 .095" rgba=".8 .25 .12 1"/></body>'
    )
    return "".join(parts)


def frames(distance, yaw):
    if (
        not np.isfinite([distance, yaw]).all()
        or (distance and yaw)
        or not 0 <= distance <= 0.10
        or abs(yaw) > 0.48
    ):
        raise ValueError("motion_limit")
    n = max(12, math.ceil(50 * max(distance / 0.10, abs(yaw) / 0.65)))
    result = deque()
    for j in range(n):
        t = (j + 1) / n
        velocity = 6 * t * (1 - t) * 50 / n
        wheels = (
            velocity
            * np.array([distance - yaw * model.TRACK / 2, distance + yaw * model.TRACK / 2])
            / model.RADIUS
        )
        result.append(np.r_[model.HOME, wheels])
    return result


class Permit:
    """Second check at 50 Hz, using only arm feedback and wheel encoders."""

    def __init__(self, nav, segment):
        self.segment = segment.id
        self.bounds = nav.bounds
        self.start = nav.localization.pose.copy()
        self.heading = rotation(self.start[2])[:, 0]
        self.odom = np.asarray(nav.last.odom)
        self.travel, self.turn = nav.expected
        self.controls = frames(self.travel, self.turn)
        self.previous = np.zeros(2)

    def check(self, key, odom, q, frame):
        if (
            key != self.segment
            or not self.controls
            or not np.array_equal(frame, self.controls.popleft())
        ):
            raise ValueError("invalid_permit")
        delta = finite(odom, 2) - self.odom
        if not np.allclose(q, model.HOME, atol=0.006):
            raise ValueError("arm_not_stowed")
        if (
            abs(delta[0] - self.previous[0]) > 0.006
            or abs(delta[1] - self.previous[1]) > 0.035
            or not -0.004 <= delta[0] <= self.travel + 0.005
            or abs(delta[1]) > abs(self.turn) + 0.02
        ):
            raise ValueError("encoder_discontinuity")
        self.previous = delta
        projected = delta[0] + 0.01 * model.RADIUS * (frame[5] + frame[6])
        self.bounds.require(self.start[:2] + self.heading * projected, "boundary_stop")


class Navigator:
    """Single authority for this mode; consumes snapshots, never MuJoCo state."""

    def __init__(self, bounds, saved=None):
        self.bounds = bounds
        bounds.require((0.0, 0.0), "start_outside_bounds")
        self.grid, reference = load_map(saved) if saved else (Grid(), None)
        self.localization = Localizer(reference)
        self.last = None
        self.expected = (0.0, 0.0)
        self.scanning = not saved
        self.path = []
        self.plans = []
        self.index = 0
        self.view = None
        self.used = set()

    def observe(self, snap):
        snap.check(time.monotonic())
        if snap.profile != "mobile" or snap.calibration != FULL_CALIBRATION or snap.odom is None:
            raise ValueError("wrong_platform")
        if self.last and (
            snap.episode != self.last.episode
            or snap.seq <= self.last.seq
            or snap.streams[0].robot_time <= self.last.streams[0].robot_time
        ):
            raise ValueError("stale")
        if not np.allclose(snap.q, model.HOME, atol=0.006):
            raise ValueError("arm_not_stowed")
        self.view = scan(snap.depth)
        pose = self.localization.update(snap.odom, self.view, self.expected, self.scanning)
        if (
            self.last is None
            and not self.scanning
            and (abs(pose[2]) > 0.04 or np.linalg.norm(pose[:2]) > 0.025)
        ):
            raise ValueError("bad_start_alignment")
        self.last = snap
        self.expected = (0.0, 0.0)
        self.bounds.require(pose[:2], "pose_outside_bounds")
        self.grid.integrate(pose, self.view)
        return pose

    def command(self, goals):
        p = self.localization.pose
        if self.scanning:
            remaining = math.tau - p[2]
            if remaining > 0.012:
                return self.authorize(0.0, min(0.445, remaining * 1.08))
            self.scanning = False
            return None
        while self.index < len(goals):
            goal = goals[self.index]
            if math.dist(p[:2], goal) < 0.022:
                self.index += 1
                self.path = []
                continue
            if self.path and math.dist(p[:2], self.path[0]) < 0.022:
                self.path.pop(0)
            if not self.path or not self.grid.sweep(p[:2], self.path[0], self.bounds):
                self.path = self.grid.plan(p[:2], goal, self.bounds)
                self.plans.append(
                    {
                        "goal": self.index,
                        "seq": self.last.seq,
                        "points": [p[:2].tolist()] + [pt.tolist() for pt in self.path],
                    }
                )
            delta = self.path[0] - p[:2]
            angle = wrap(math.atan2(delta[1], delta[0]) - p[2])
            if abs(angle) > 0.018:
                return self.authorize(0.0, max(-0.45, min(0.45, angle * 1.08)))
            return self.authorize(min(0.10, float(np.linalg.norm(delta))), 0.0)
        return None

    def authorize(self, distance, yaw):
        snap = self.last
        if snap.seq in self.used:
            raise ValueError("stale")
        p = self.localization.pose
        stop = p[:2] + distance * rotation(p[2])[:, 0]
        # Independent of A*: validation also covers initial survey turns,
        # every shortcut and the actual projected endpoint after steering.
        if not self.grid.sweep(p[:2], stop, self.bounds):
            raise ValueError("unsafe_sweep")
        if self.scanning and (distance or np.linalg.norm(p[:2]) > 0.02):
            raise ValueError("survey_drift")
        if distance and np.min(self.view.ranges[57:83]) < distance + RADIUS - EYE[0] + 0.025:
            raise ValueError("forward_obstruction")
        controls = frames(distance, yaw)
        snap.check(time.monotonic())
        self.expected = distance, yaw
        self.used.add(snap.seq)
        return Segment(
            f"play-{snap.seq}",
            snap.episode,
            snap.seq,
            snap.streams[0].capture + 0.2,
            snap.q,
            controls,
        )


class Audit:
    """Private continuous physics observer. Never consulted by the navigator."""

    def __init__(self, sim, bounds):
        self.bounds = bounds
        self.minimum = math.inf
        self.radius = 0.0
        self.samples = 0
        self.robot = np.array(
            [
                i
                for i in range(sim.m.ngeom)
                if sim.m.geom_bodyid[i] and sim.m.body(int(sim.m.geom_bodyid[i])).name != "cart"
            ]
        )
        self.radii = sim.m.geom_rbound[self.robot]
        self.wheel_ids = [sim.m.joint(name).id for name in ("left", "right")]
        self.max_error = self.max_yaw = self.raw_max = 0.0
        self.trace = []
        self.frames = []

    @staticmethod
    def truth(d):
        mount = d.body("mount")
        yaw = math.atan2(mount.xmat[3], mount.xmat[0])
        return np.r_[mount.xpos[:2] + rotation(yaw) @ AXLE - AXLE, yaw]

    def __call__(self, d):
        # Bounding spheres of every CAD/physics geometry, not just center or wheels.
        pts = d.geom_xpos[self.robot, :2] - AXLE
        b = self.bounds
        gaps = np.minimum(pts - [b.xmin, b.ymin], [b.xmax, b.ymax] - pts) - self.radii[:, None]
        self.minimum = min(self.minimum, float(gaps.min()))
        center = d.xanchor[self.wheel_ids, :2].mean(axis=0)
        dist = d.geom_xpos[self.robot, :2] - center
        self.radius = max(
            self.radius, float((np.sqrt((dist * dist).sum(axis=1)) + self.radii).max())
        )
        self.samples += 1
        if self.samples % 40 == 1:
            self.frames.append((d.time, *d.qpos, *d.mocap_pos[0]))

    def record(self, sim, nav):
        with sim.lock:
            actual = self.truth(sim.d)
        est = nav.localization.pose
        raw = nav.localization.raw
        self.max_error = max(self.max_error, math.dist(actual[:2], est[:2]))
        self.raw_max = max(self.raw_max, math.dist(actual[:2], raw[:2]))
        self.max_yaw = max(self.max_yaw, abs(wrap(actual[2] - est[2])))
        self.trace.append(
            {
                "seq": nav.last.seq,
                "time": nav.last.streams[0].robot_time,
                "estimate": est.tolist(),
                "truth": actual.tolist(),
                "encoders": raw.tolist(),
                "support": nav.localization.support,
                "residual_m": nav.localization.residual,
            }
        )


class Experiment:
    def __init__(self, sim, bounds, fast=False, fault=None):
        self.sim = sim
        self.fast = fast
        self.fault = fault
        self.triggered = False
        self.rng = np.random.default_rng(8057)
        if fault == "noise":
            self.sim.encoder_scale = 1.01
            self.triggered = True
        self.audit = Audit(sim, bounds)
        self.sim.grader.motion_observer = self.audit
        self.deadline = time.monotonic() + 240
        self.segments = 0
        self.goal_errors = []
        self.progress = None
        self.sim.observe()
        if not fast:
            self.sim.start(self.deadline)

    def sensor(self):
        if self.segments == 2 and not self.triggered and self.fault == "moved":
            with self.sim.lock:
                self.sim.d.mocap_pos[0, :2] = [0.88, 0.0]
            self.triggered = True
        snap = self.sim.observe()
        if self.fault == "noise":
            # Deliberate simulation stress, not a calibrated Gemini noise model.
            depth = np.frombuffer(snap.depth, dtype=np.float32).copy()
            depth *= self.rng.normal(1, 0.004, size=len(depth))
            depth[self.rng.random(len(depth)) < 0.03] = 0
            snap = replace(snap, depth=depth.tobytes())
        if self.segments == 2 and self.fault in ("blind", "lost", "stale"):
            self.triggered = True
            if self.fault == "blind":
                return replace(snap, depth=bytes(len(snap.depth)))
            if self.fault == "lost":
                return replace(snap, odom=(snap.odom[0] + 0.7, snap.odom[1]))
            return replace(
                snap, streams=tuple(replace(v, capture=v.capture - 1) for v in snap.streams)
            )
        return snap

    def run(self, nav, goals):
        for _ in range(150):
            if time.monotonic() > self.deadline:
                raise ValueError("timeout")
            snap = self.sensor()
            nav.observe(snap)
            self.audit.record(self.sim, nav)
            previous = nav.index
            segment = nav.command(goals)
            for target in goals[previous : nav.index]:
                self.goal_errors.append(math.dist(target, self.audit.trace[-1]["truth"][:2]))
            if segment is None:
                return
            self.sim.submit(segment, permit=Permit(nav, segment))
            self.segments += 1
            if self.progress:
                self.progress()
            while self.sim.poll(segment.id) is None:
                if time.monotonic() > self.deadline:
                    raise ValueError("timeout")
                if self.fast:
                    self.sim.tick()
                else:
                    self.sim.closed.wait(0.01)
            if self.fast:
                for _ in range(6):
                    self.sim.tick()
            else:
                self.sim.closed.wait(0.12)
        raise ValueError("step_limit")


def mission(saved, box, targets):
    return {
        "schema": 1,
        "map_id": saved["id"],
        "bounds": list(box),
        "goals": [list(v) for v in targets],
    }


def validate_mission(saved, request):
    if (
        not isinstance(request, dict)
        or set(request) != {"schema", "map_id", "bounds", "goals"}
        or request["schema"] != 1
        or request["map_id"] != saved.get("id")
    ):
        raise ValueError("mission_mismatch")
    bounds = Bounds(*finite(request["bounds"], 4))
    bounds.require((0.0, 0.0), "start_outside_bounds")
    if not isinstance(request["goals"], list) or not 1 <= len(request["goals"]) <= 12:
        raise ValueError("invalid_goals")
    targets = [finite(g, 2) for g in request["goals"]]
    grid, _ = load_map(saved)
    start = np.zeros(2)
    for goal in targets:
        grid.plan(start, goal, bounds)
        start = goal
    return bounds, targets


def write_progress(out, record):
    """A reader sees one complete update. No command input is read from this file."""
    tmp = out / "navigation.tmp"
    tmp.write_text(json.dumps(record, allow_nan=False, separators=(",", ":")))
    tmp.replace(out / "navigation.json")


def experiment(
    out, layout, box=DEFAULT_BOX, saved=None, request=None, fault=None, fast=False, extend=None
):
    from .session import save
    from .sim import Sim

    out.mkdir(parents=True, exist_ok=False)
    survey = saved is None
    started = time.monotonic()
    try:
        if survey:
            bounds = Bounds(*finite(box, 4))
            goals = []
        else:
            bounds, goals = validate_mission(saved, request)
        nav = Navigator(bounds, saved)
    except ValueError as exc:
        result = {"status": str(exc), "segments": 0, "reached": False, "stopped": True}
        save(out / "navigation.json", result)
        return result
    with Sim("mobile", 0, "playroom-" + layout, "full") as sim:
        test = Experiment(sim, bounds, fast, fault)
        if not survey and not fast:

            def progress():
                write_progress(
                    out,
                    {
                        "schema": 1,
                        "layout": layout,
                        "map_id": saved["id"],
                        "status": "running",
                        "bounds": bounds.values(),
                        "goals": request["goals"],
                        "segments": test.segments,
                        "plans": nav.plans,
                        "trace": test.audit.trace,
                    },
                )

            test.progress = progress
        try:
            test.run(nav, goals)
            status = "mapped" if survey else "arrived"
        except (RuntimeError, ValueError, KeyboardInterrupt) as exc:
            status = str(exc) or "interrupted"
        finally:
            sim.stop("end_navigation")
            sim.close()
        audit = test.audit
        if sim.fault != "end_navigation":
            status = sim.fault
        safe = (
            audit.minimum >= 0
            and audit.radius <= RADIUS
            and not sim.grader.unstable
            and not sim.grader.forbidden
            and not sim.d.ctrl[5:].any()
        )
        if not safe:
            status = "audit_failed"
        if audit.max_error > 0.05 or any(error > 0.05 for error in test.goal_errors):
            status = "pose_error"
        if survey and status == "mapped":
            saved = export_map(nav.grid, nav.localization.reference)
            save(out / "map.json", saved)
        if not survey:
            save(out / "mission.json", request)
        if audit.frames:
            np.savez_compressed(out / "physics.npz", frames=audit.frames)
        result = {
            "schema": 1,
            "status": status,
            "mode": "component" if fast else "real-time",
            "layout": layout,
            "fault_test": fault,
            "triggered": test.triggered,
            "map_id": saved["id"] if saved else None,
            "bounds": bounds.values(),
            "goals": [pt.tolist() for pt in goals],
            "reached": status == "arrived",
            "segments": test.segments,
            "goal_errors_m": test.goal_errors,
            "stopped": not sim.d.ctrl[5:].any(),
            "duration_s": time.monotonic() - started,
            "max_error_m": audit.max_error,
            "encoder_only_max_error_m": audit.raw_max,
            "max_yaw_error_deg": math.degrees(audit.max_yaw),
            "min_body_margin_m": audit.minimum if audit.samples else None,
            "body_radius_m": audit.radius,
            "physics_checks": audit.samples,
            "forbidden": sorted(sim.grader.forbidden),
            "unstable": sim.grader.unstable,
            "missed": sum(v > 0.020 for v in sim.late),
            "plans": nav.plans,
            "trace": audit.trace,
        }
        if not survey:
            # Save map updates for review, never silently replace the approved reference.
            result["observed_rows"] = ["".join(map(str, row.tolist())) for row in nav.grid.cells]
            if extend and status == "arrived":
                extend.mkdir(parents=True, exist_ok=False)
                expanded = export_map(nav.grid, nav.localization.reference)
                save(extend / "map.json", expanded)
                save(
                    extend / "navigation.json",
                    {
                        "schema": 1,
                        "status": "mapped",
                        "layout": layout,
                        "bounds": bounds.values(),
                        "map_id": expanded["id"],
                        "derived_from": saved["id"],
                    },
                )
                result["expanded_map_id"] = expanded["id"]
        write_progress(out, result)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("survey", "go"))
    parser.add_argument("--layout", choices=LAYOUTS, default="studio")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--map", type=Path)
    parser.add_argument(
        "--extend", type=Path, help="Save a separate expanded survey after successful navigation"
    )
    parser.add_argument("--mission", type=Path)
    parser.add_argument("--bounds", type=float, nargs=4, metavar=("XMIN", "YMIN", "XMAX", "YMAX"))
    parser.add_argument("--goal", nargs=2, type=float, action="append", metavar=("X", "Y"))
    parser.add_argument("--fault", choices=("blind", "stale", "lost", "moved", "noise"))
    parser.add_argument("--component", action="store_true", help="accelerate component tests only")
    a = parser.parse_args()
    if a.out.exists() or (
        a.extend and (a.extend.exists() or a.extend.resolve() == a.out.resolve())
    ):
        parser.error("choose a new output directory")
    try:
        if a.action == "survey":
            if a.map or a.mission or a.goal or a.extend or a.fault not in (None, "noise"):
                parser.error("survey accepts bounds and optional noise only")
            row = experiment(
                a.out, a.layout, box=a.bounds or DEFAULT_BOX, fast=a.component, fault=a.fault
            )
        else:
            if (
                not a.map
                or not (a.mission or (a.goal and a.bounds))
                or (a.mission and (a.goal or a.bounds))
            ):
                parser.error("go requires --map plus either --mission or both --bounds and --goal")
            saved = json.loads(a.map.read_text())
            request = (
                json.loads(a.mission.read_text()) if a.mission else mission(saved, a.bounds, a.goal)
            )
            row = experiment(
                a.out,
                a.layout,
                saved=saved,
                request=request,
                fault=a.fault,
                fast=a.component,
                extend=a.extend,
            )
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as exc:
        parser.error(str(exc))
    print(
        json.dumps(
            {k: v for k, v in row.items() if k not in ("trace", "plans", "observed_rows")}, indent=2
        )
    )
    return int(row["status"] not in ("arrived", "mapped"))


if __name__ == "__main__":
    raise SystemExit(main())
