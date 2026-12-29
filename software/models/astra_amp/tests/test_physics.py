"""Evaluator-only controls. No program source or object pose goes to the policy."""

import math
import threading
import time

import numpy as np
import pytest

from astra_amp import kinematics as k
from astra_amp.mock import Mock
from astra_amp.replay import replay
from astra_amp.session import trial
from astra_amp.sim import Sim, mj


def interpolate(sim, goal, ticks):
    start = sim.d.ctrl.copy()
    for u in np.linspace(0, 1, ticks):
        sim.d.ctrl[:] = start + (goal - start) * u**2 * (3 - 2 * u)
        sim.tick()
        assert not sim.fault


@pytest.mark.parametrize("profile", ["fixed", "mobile"])
def test_seated_mechanical_control_then_drop(profile):
    with Sim(profile) as sim:
        x = sim.grader.start[0]
        # Evaluator-only initialization, not a weld. Leave the object free.
        pose = k.ik(x, 0.016, math.pi / 2, 0)
        sim.d.qpos[sim.arm.start : sim.arm.start + 7] = k.arm_positions((*pose.q, k.SEAT))
        sim.d.ctrl[:5] = [*pose.q, k.angle(0.012)]
        mj.mj_forward(sim.m, sim.d)
        for _ in range(20):
            sim.tick()
        assert sim.grader.both
        goal = sim.d.ctrl.copy()
        goal[:4] = k.ik(x, 0.066, math.pi / 2, 0).q
        interpolate(sim, goal, 55)
        interpolate(sim, goal, 105)
        assert sim.grader.report().hold_s >= 2
        if sim.mobile:
            goal[5:] = [-0.35, 0.35]
            interpolate(sim, goal, 30)
            interpolate(sim, goal, 60)
            assert sim.d.qpos[6] > 0.05 and sim.odometry()[1] > 0
            assert sim.grader.both and not sim.grader.unstable
            goal[5:] = 0
        goal[4] = k.angle(k.MAX_GAP)
        interpolate(sim, goal, 30)
        assert sim.grader.report().dropped and not sim.grader.report().success


def test_empty_close_and_push_never_score():
    with Sim() as sim:
        goal = sim.d.ctrl.copy()
        goal[4] = k.angle(0.012)
        interpolate(sim, goal, 35)
        assert not sim.grader.report().lifted
        # Apply an external horizontal push, not a gripper grasp.
        sim.d.qvel[-6] = -0.7
        for _ in range(30):
            sim.tick()
        assert sim.d.body("item").xpos[0] < sim.grader.start[0] - 0.01
        verdict = sim.grader.report()
        assert not verdict.lifted and not verdict.success


def test_interrupt_latches_and_zeroes_base():
    with Sim("mobile") as sim:
        sim.d.ctrl[5:] = 0.3
        sim.start(time.monotonic() + 2)
        time.sleep(0.08)
        sim.stop("emergency")
        sim.stop("another fault")
        time.sleep(0.08)
        assert sim.fault == "emergency" and len(sim.trace) > 4
        assert not sim.d.ctrl[5:].any()


def test_fault_frame_records_applied_command_not_next_hold():
    # Inject a tracking fault below the proposal boundary. A latched stop
    # should not overwrite the command needed to reconstruct the fault.
    with Sim() as sim:
        sim.d.ctrl[0] += 0.5
        applied = sim.d.ctrl.copy()
        sim.tick()
        assert sim.fault == "following_error"
        assert sim.d.ctrl[0] != applied[0]
        np.testing.assert_equal(sim.trace[-1][1:6], applied)
        with Sim() as replay_sim:
            replay_sim.d.ctrl[:] = sim.trace[-1][1:6]
            replay_sim.tick()
            np.testing.assert_equal(replay_sim.q, sim.q)


def test_real_clock_integration_and_replay(tmp_path):
    out = tmp_path / "test"
    row = trial(Mock("block"), "fixed", "block", 0, 30, out)
    assert row["success"] and row["elapsed_s"] > 8 and row["hold_s"] >= 2
    assert row["peak_rise_m"] > 0.030 and row["first_attempt"] and not row["forbidden"]
    assert replay(out)["physical_events"]["success"]
    assert len(list(out.glob("*-front.png"))) >= 5
    assert len(list(out.glob("*-program.py"))) == 4


def test_cancel_while_waiting_for_provider(tmp_path):
    event = threading.Event()
    release = threading.Event()

    class Stalled:
        model = "test"

        def ask(self, *args):
            threading.Timer(0.15, event.set).start()
            release.wait(2)
            return "report_complete", {}

    row = trial(Stalled(), "fixed", "block", 0, 10, tmp_path / "wait", event)
    release.set()
    assert row["reason"] == "cancelled" and not row["success"]
    assert row["attempts"] == 0 and row["elapsed_s"] < 2


def test_unreachable_target(tmp_path):
    row = trial(Mock("block"), "fixed", "unreachable", 0, 5, tmp_path / "unreachable")
    assert row["reason"] == "finish:unreachable_from_here" and not row["attempts"]
