import math
import time
from dataclasses import replace

import numpy as np
import pytest

from astra_amp import kinematics as k
from astra_amp import perception as p
from astra_amp.grade import PLACEMENTS
from astra_amp.sim import Sim, mj


@pytest.mark.parametrize("roll", [-1.2, 0, 0.7, 2.5])
def test_analytic_vs_simulated_jaw_faces(roll):
    with Sim() as sim:
        for width in (0.012, 0.030, 0.052, 0.080):
            q = (0.27, 0.15, 1.1, roll, k.angle(width))
            sim.d.qpos[:5] = q
            mj.mj_forward(sim.m, sim.d)
            jaw = k.jaws(q)
            assert jaw["width"] == pytest.approx(width)
            for name, sign in [("fixed", 1), ("moving", -1)]:
                g = sim.d.geom(name + "_pad")
                point = g.xpos + sign * 0.0035 * g.xmat.reshape(3, 3)[:, 2]
                np.testing.assert_allclose(point, jaw[name][:3], atol=1e-7)
            pose = k.fk(q)
            result = k.ik(pose.x, pose.z, pose.pitch, roll, y=pose.y)
            assert result.feasible and result.residual < 1e-8
            np.testing.assert_allclose(q[:4], result.q, atol=1e-7)
            assert k.ik(pose.x, pose.z, pose.pitch, roll, y=0.08).reason == "reposition_required"
    assert not k.ik(0.8, 0, 0, 0).feasible


def test_hinged_gripper_limits_and_pinch_center():
    assert k.LIMITS[3:] == ((-2.74385, 2.84121), (-0.174533, 1.74533))
    with Sim(scenario="empty") as sim:
        assert sim.m.nu == sim.m.nq == 5 and sim.m.neq == 0
        fixed = k.fk(sim.q)
        for width in (0.006, 0.030, 0.085):
            start, goal = sim.d.ctrl[4], k.angle(width)
            for u in np.linspace(0, 1, 50):
                sim.d.ctrl[4] = start + (goal - start) * u**2 * (3 - 2 * u)
                sim.tick()
            for _ in range(10):
                sim.tick()
            assert not sim.fault
            jaw = k.jaws(sim.q)
            assert jaw["width"] == pytest.approx(width, abs=5e-6)
            np.testing.assert_allclose(jaw["fixed"], fixed, atol=5e-6)
            np.testing.assert_allclose(
                jaw["center"], np.mean([fixed[:3], jaw["moving"][:3]], axis=0), atol=5e-6
            )
    for width in (0.0059, 0.0851, math.nan):
        with pytest.raises(ValueError, match="aperture_limit"):
            k.angle(width)


def test_board_projection_against_mujoco():
    with Sim() as sim:
        for q in ((0.12, 0.09, 1.3, 0.4), (-0.2, 0.4, 1.25, -0.35), (0.05, 0.1, 1.42, 0)):
            sim.d.qpos[:4] = q
            mj.mj_forward(sim.m, sim.d)
            for camera, angles in [("front", None), ("wrist", q)]:
                cam = sim.d.cam(camera)
                basis = cam.xmat.reshape(3, 3) @ np.diag([1, -1, -1])
                focal = p.H / (2 * math.tan(math.radians(sim.m.cam(camera).fovy[0]) / 2))
                board = np.array([[-0.03, 0.02, 0.15], [0.025, 0.014, 0.19], [0.013, -0.04, 0.135]])
                points = board @ basis.T + cam.xpos
                pixels = p.project(points, angles)
                np.testing.assert_allclose(
                    pixels, p.CENTER + board[:, :2] / board[:, 2:] * focal, atol=0.001
                )
                np.testing.assert_allclose(
                    p.backproject(pixels, board[:, 2], angles), points, atol=1e-7
                )


def test_all_depth_placements():
    errors = []
    for seed, x in enumerate(PLACEMENTS):
        with Sim(seed=seed) as sim:
            snap = sim.observe()
            assert snap.odom is None and len(snap.objects) == 1
            o = snap.objects[0]
            assert abs(o.low[0] + 0.015 - x) < 0.001
            assert abs(o.high[2] - 0.030) < 0.001
            errors.append(abs((o.low[1] + o.high[1]) / 2 - sim.grader.start[1]))
    assert np.percentile(errors, 95) < 0.005


def test_capture_contract():
    with Sim() as sim:
        a = sim.observe()
        with pytest.raises(ValueError, match="missing"):
            sim.observe(["odom"])
        now = time.monotonic()
        a.check(now)
        for bad in (
            replace(a, wrist=b""),
            replace(a, calibration="unknown"),
            replace(a, streams=a.streams[:-1]),
            replace(a, streams=(replace(a.streams[0], capture=now - 0.16), *a.streams[1:])),
            replace(a, odom=(0, 0)),
        ):
            with pytest.raises(ValueError):
                bad.check(now)
        with pytest.raises(ValueError, match="stale"):
            a.check(now + 0.21)
        with pytest.raises(AttributeError):
            a.profile = "mobile"
