import math
import time
from dataclasses import replace

import numpy as np
import pytest

from astra_amp import kinematics as k
from astra_amp import perception as p
from astra_amp.grade import PLACEMENTS
from astra_amp.sim import Sim, mj


@pytest.mark.parametrize("roll", [-1.2, 0, 0.7, 2.1])
def test_analytic_vs_simulated_jaw_faces(roll):
    with Sim() as sim:
        for width in (0.0, 0.012, 0.030, 0.054):
            q = (0.27, 0.15, 1.1, roll, k.angle(width))
            sim.d.qpos[:7] = k.arm_positions(q)
            mj.mj_forward(sim.m, sim.d)
            jaw = k.jaws(q)
            assert jaw["width"] == pytest.approx(width)
            assert jaw["center"] == k.fk(q)[:3]
            assert math.dist(jaw["jaw_a"][:3], jaw["jaw_b"][:3]) == pytest.approx(width)
            for name, sign in [("jaw_a", 1), ("jaw_b", -1)]:
                g = sim.d.geom(name + "_pad")
                axes = g.xmat.reshape(3, 3)
                point = g.xpos + axes @ [0.0105, 0, sign * 0.00275]
                np.testing.assert_allclose(point, jaw[name][:3], atol=1e-7)
            pose = k.fk(q)
            result = k.ik(pose.x, pose.z, pose.pitch, roll, y=pose.y)
            assert result.feasible and result.residual < 1e-8
            np.testing.assert_allclose(q[:4], result.q, atol=1e-7)
            assert k.ik(pose.x, pose.z, pose.pitch, roll, y=0.08).reason == "reposition_required"
    assert not k.ik(0.8, 0, 0, 0).feasible


def test_rack_travel_and_command_limits():
    assert k.LIMITS[3] == pytest.approx(np.deg2rad([-100, 130]))
    assert k.LIMITS[4] == pytest.approx((0, 27 * math.tau / (4.15 * 18)))
    assert k.angle(0) == 0 and k.angle(0.054) == k.LIMITS[4][1]
    for width in (-0.001, 0.0541, math.nan):
        with pytest.raises(ValueError, match="aperture_limit"):
            k.angle(width)
    with Sim() as sim:
        assert sim.m.nu == 5 and sim.m.neq == 2
        for width in (0.030, 0.0, 0.054):
            sim.d.ctrl[4] = k.angle(width)
            for _ in range(40):
                sim.tick()
            assert not sim.fault
            for name in ("jaw_a_slide", "jaw_b_slide"):
                assert sim.d.joint(name).qpos[0] == pytest.approx(width / 2, abs=5e-6)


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
