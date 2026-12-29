"""Private MuJoCo simulator. Physics and feedback run independently of decisions."""

import threading
import time
import uuid

import mujoco as mj
import numpy as np

from . import cad, docking, model, perception
from .contracts import (
    CAD_CALIBRATION,
    CALIBRATION,
    FULL_CALIBRATION,
    VIEWS,
    ExecutionResult,
    Snapshot,
    Stream,
)
from .grade import Grader, fixture
from .kinematics import arm_positions
from .shapes import lane

DT = 0.02


class Sim:
    def __init__(self, profile="fixed", seed=0, scenario="block", geometry="proxy"):
        self.profile = profile
        self.retention = scenario.startswith("retain-")
        self.delivery = scenario in docking.SCENARIOS
        self.transit = scenario.startswith("lane-")
        self.mapping = scenario.startswith("playroom-")
        self.permit = None
        self.encoder_scale = 1.0
        self.mobile = profile == "mobile"
        self.episode = uuid.uuid4().hex
        self.geometry = geometry
        self.calibration = CAD_CALIBRATION if geometry == "cad" else CALIBRATION
        if geometry == "full":
            self.calibration = FULL_CALIBRATION
        self.description, self.m = cad.build(
            profile, fixture(seed, scenario, self.mobile), (1.4, 1.1, 1.6)[seed % 3], geometry
        )
        self.d = mj.MjData(self.m)
        self.arm = slice(7, 12) if self.mobile else slice(0, 5)
        self.dof = slice(6, 11) if self.mobile else slice(0, 5)
        start = self.arm.start
        self.d.qpos[start : start + 7] = arm_positions(model.HOME)
        if self.mobile:
            self.wheels = [self.m.joint(name).qposadr[0] for name in ("left", "right")]
            self.wheel_dofs = [self.m.joint(name).dofadr[0] for name in ("left", "right")]
        self.d.ctrl[:5] = model.HOME
        self.seq = 0
        self.path = None
        self.fault = None
        self.lock = threading.RLock()
        self.closed = threading.Event()
        self.late = []
        self.trace = []
        self.results = {}
        self.renderer = None
        self.thread = None
        self.deadline = float("inf")
        self.grader = None
        mj.mj_forward(self.m, self.d)
        self._step(500)
        self.grader = Grader(self.m, self.d)

    def capabilities(self):
        return VIEWS + (("odom", "reposition") if self.mobile else ())

    def _step(self, n):
        d = self.d
        # Nominal arm gravity compensation, counted against motor limits.
        d.qfrc_applied[self.dof] = d.qfrc_bias[self.dof]
        for _ in range(n):
            mj.mj_step(self.m, d)
            if self.grader:
                self.grader.sample(d)
        if self.grader and (
            self.grader.unstable or self.grader.forbidden or np.any(d.warning.number)
        ):
            self.stop("collision_or_instability")
        if max(abs(d.qpos[self.arm][:4] - d.ctrl[:4])) > 0.095:
            self.stop("following_error")
        if np.any(
            abs(d.actuator_force[:5] + d.qfrc_applied[self.dof]) > np.array(model.TORQUE) + 1e-6
        ):
            self.stop("torque_limit")

    def tick(self):
        with self.lock:
            d = self.d
            if time.monotonic() >= self.deadline:
                self.stop("timeout")
            if self.path:
                seg, frames, start = self.path
                if self.mapping:
                    try:
                        self.permit.check(seg, self.odometry(), self.q, frames[0])
                    except ValueError as exc:
                        self.stop(str(exc))
            if self.path:
                d.ctrl[:] = frames.popleft()
            # A latched fault during the substeps replaces ctrl with a hold.
            # Replay must use the command actually applied, not the next hold.
            applied = d.ctrl.copy()
            self._step(20)
            self.trace.append(
                (
                    d.time,
                    *applied,
                    *d.qpos[self.arm],
                    *(d.actuator_force[:5] + d.qfrc_applied[self.dof]),
                )
            )
            if self.path and not frames:
                if self.mobile:
                    d.ctrl[5:] = 0
                self.results[seg] = ExecutionResult(seg, "executed", self.q, d.time - start)
                self.path = None

    @property
    def q(self):
        return tuple(map(float, self.d.qpos[self.arm]))

    def _clock(self):
        due = time.monotonic()
        try:
            while not self.closed.is_set():
                lag = time.monotonic() - due
                self.late.append(lag)
                if lag > 0.15:
                    self.stop("watchdog")
                self.tick()
                due += DT
                self.closed.wait(max(0, due - time.monotonic()))
        except Exception:
            self.stop("controller_fault")
            raise

    def start(self, deadline):
        if self.thread or self.closed.is_set():
            raise ValueError("restart")
        self.deadline = deadline
        self.thread = threading.Thread(target=self._clock, daemon=True)
        self.thread.start()

    def stop(self, reason):
        with self.lock:
            if not self.fault:
                self.fault = reason
                self.path = None
                self.d.ctrl[:4] = self.q[:4]
                self.d.ctrl[4] = min(self.d.ctrl[4], self.q[4])
                self.d.ctrl[5:] = 0

    def odometry(self):
        if not self.mobile:
            return None
        l, r = self.d.qpos[self.wheels] * model.RADIUS * self.encoder_scale
        return (float((l + r) / 2), float((r - l) / model.TRACK))

    def submit(self, segment, *, permit=None):
        with self.lock:
            if self.fault or self.closed.is_set() or self.path or segment.id in self.results:
                raise ValueError(self.fault or "busy_or_repeated")
            if (
                segment.episode != self.episode
                or segment.seq != self.seq
                or time.monotonic() > segment.expires
            ):
                raise ValueError("expired")
            if len(segment.frames[0]) != self.m.nu or not np.allclose(
                segment.start, self.q, atol=0.005
            ):
                raise ValueError("start_changed")
            if self.mapping:
                if permit is None or permit.segment != segment.id:
                    raise ValueError("no_map_permit")
                self.permit = permit
            self.path = segment.id, segment.frames, self.d.time

    def poll(self, segment_id):
        with self.lock:
            if self.fault:
                raise RuntimeError(self.fault)
            return self.results.get(segment_id)

    def observe(self, required_views=VIEWS):
        if not set(required_views) <= set(self.capabilities()) - {"reposition"}:
            raise ValueError("missing_stream")
        if self.renderer is None:
            self.renderer = mj.Renderer(self.m, perception.H, perception.W)
            self.renderer.update_scene(self.d, camera="front")
            self.renderer.render()  # shader warmup before exposure
        view = mj.MjData(self.m)
        with self.lock:
            if (
                self.path
                or self.fault
                or max(abs(self.d.qvel[self.dof])) > 0.025
                or (self.mobile and max(abs(self.d.qvel[self.wheel_dofs])) > 0.035)
            ):
                raise ValueError(self.fault or "not_settled")
            capture = time.monotonic()
            view.qpos[:] = self.d.qpos
            view.mocap_pos[:] = self.d.mocap_pos
            view.mocap_quat[:] = self.d.mocap_quat
            robot_time = self.d.time
            self.seq += 1
            seq = self.seq
            q = self.q
            odom = self.odometry()
        mj.mj_forward(self.m, view)
        r = self.renderer
        r.update_scene(view, camera="front")
        front = r.render()
        r.enable_depth_rendering()
        try:
            depth = r.render()
            robot = mj.MjvOption()
            robot.geomgroup[:] = 0
            robot.geomgroup[1] = 1
            r.update_scene(view, camera="front", scene_option=robot)
            mask = r.render()
            depth[depth >= mask - 0.0005] = 0
        finally:
            r.disable_depth_rendering()
        r.update_scene(view, camera="wrist")
        wrist = r.render()
        receipt = time.monotonic()
        if self.mapping:
            dock, objects = None, ()
        elif self.delivery:
            dock, objects = docking.measure(front, depth)
        elif self.transit:
            try:
                dock = docking.measure(front, depth, approach=True)
            except ValueError:
                dock = None  # no permission to approach a tray without a verified tag
            objects = ()
        else:
            dock, objects = None, perception.detect(depth)
        if self.retention:
            objects = lane(objects)
        images = perception.mark(front, wrist, objects, q)
        views = VIEWS + (("odom",) if self.mobile else ())
        streams = tuple(Stream(v, seq, capture, receipt, robot_time) for v in views)
        snap = Snapshot(
            self.episode,
            seq,
            self.profile,
            streams,
            q,
            objects,
            *images,
            depth.tobytes(),
            odom,
            self.calibration,
            dock=dock,
        )
        snap.check(time.monotonic())
        return snap

    def close(self):
        self.closed.set()
        if self.thread:
            self.thread.join(1)
        if self.renderer:
            self.renderer.close()
            self.renderer = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
