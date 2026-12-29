"""CAD regression: compare to the independent, unmodified hardware MJCF."""

import json
import math
from dataclasses import replace

import numpy as np
import pytest

from astra_amp import cad, model, perception
from astra_amp import kinematics as k
from astra_amp.contracts import Proposal
from astra_amp.mock import Mock
from astra_amp.replay import replay
from astra_amp.session import trial
from astra_amp.sim import Sim, mj
from astra_amp.validate import bind, payload_pixels, preview, unchanged, validate


@pytest.mark.parametrize("profile", ["fixed", "mobile"])
def test_import_matches_original_export(profile):
    native = mj.MjModel.from_xml_path(str(cad.export_dir() / "mechanism.xml"))
    ref = mj.MjData(native)
    # Express the untouched assembly in the experiment's world frame.
    ref.qpos[:7] = (*cad.ORIGIN, *cad.ROTATION)
    with Sim(profile, geometry="cad") as sim:
        assert [sim.m.joint(i).name for i in range(int(sim.mobile), 5 + int(sim.mobile))] == list(
            model.NAMES
        )
        for name in (*model.PAD_NAMES, "jaw_a_link", "jaw_b_link"):
            geom = sim.m.geom(name)
            assert geom.type[0] == mj.mjtGeom.mjGEOM_MESH and geom.contype[0]
            assert sim.m.mesh_vertnum[geom.dataid[0]] >= 4
        for q in (
            model.HOME,
            (-0.4, 1.3, -1.2, -0.5, 1),
            (0.2, 0.7, -0.8, 0.3, 0.4),
            (0.3, 0.15, 1.1, 1.4, k.SEAT),
        ):
            ref.qpos[7:14] = k.arm_positions(q)
            sim.d.qpos[sim.arm.start : sim.arm.start + 7] = k.arm_positions(q)
            if sim.mobile:
                sim.d.qpos[:7] = (0, 0, 0, 1, 0, 0, 0)
            for model_, data in ((native, ref), (sim.m, sim.d)):
                mj.mj_forward(model_, data)
            for name in (*model.NAMES, "jaw_a_slide", "jaw_b_slide"):
                for field in ("xanchor", "xaxis"):
                    np.testing.assert_allclose(
                        getattr(ref.joint(name), field),
                        getattr(sim.d.joint(name), field),
                        atol=1e-8,
                    )
            jaws = k.jaws(q)
            for jaw in model.JAWS:
                direction = np.subtract(jaws[jaw][:3], jaws["center"]) / (jaws["width"] / 2)
                np.testing.assert_allclose(sim.d.joint(jaw + "_slide").xaxis, direction, atol=3e-5)
            # MuJoCo recenters meshes around their inertia frames. Compare
            # actual world vertices, not those compiler-dependent frame origins.
            for name in cad.MASSES:
                world = []
                for m, d in ((native, ref), (sim.m, sim.d)):
                    g = d.geom(name)
                    i = m.geom(name).dataid[0]
                    start = m.mesh_vertadr[i]
                    v = m.mesh_vert[start : start + m.mesh_vertnum[i]]
                    world.append(v @ g.xmat.reshape(3, 3).T + g.xpos)
                np.testing.assert_allclose(*world, atol=1e-7)
            # Nominal analytic hand-eye calibration is shared with the proxy.
            origin, basis = perception.extrinsics(q)
            camera = sim.d.cam("wrist")
            np.testing.assert_allclose(camera.xpos, origin, atol=5e-6)
            np.testing.assert_allclose(
                camera.xmat.reshape(3, 3) @ np.diag([1, -1, -1]), basis, atol=3e-5
            )


def test_tip_envelope_and_aperture():
    with Sim(geometry="cad") as sim:
        for angle in (0.0, k.SEAT, 0.35, k.angle(0.054)):
            sim.d.qpos[:7] = k.arm_positions((0, 0, 0, 0, angle))
            mj.mj_forward(sim.m, sim.d)
            tips = []
            for name in ("jaw_a_rim_left", "jaw_b_rim_left", "jaw_a_pad", "jaw_b_pad"):
                geom = sim.d.geom(name)
                mesh = sim.m.geom(name).dataid[0]
                start = sim.m.mesh_vertadr[mesh]
                vertices = sim.m.mesh_vert[start : start + sim.m.mesh_vertnum[mesh]]
                world = vertices @ geom.xmat.reshape(3, 3).T + geom.xpos
                tips.append(world - sim.d.body("wrist").xpos)
            for tip in tips:
                assert tip[:, 0].max() == pytest.approx(0.16455, abs=1e-5)
            for a, b, recess in ((0, 1, 0), (2, 3, 0.0015)):
                assert tips[a][:, 2].max() == pytest.approx(-k.width(angle) / 2 - recess, abs=1e-5)
                assert tips[b][:, 2].min() == pytest.approx(k.width(angle) / 2 + recess, abs=1e-5)


@pytest.mark.parametrize("geometry", ["proxy", "cad"])
def test_guide_contact_cannot_count_as_pad_contact(geometry):
    with Sim(geometry=geometry) as sim:
        a = sim.observe()
        o = a.objects[0]
        tall = replace(o, high=(*o.high[:2], 0.052))
        check = preview(replace(a, objects=(tall,)), held=False)
        q = k.ik(o.low[0] + 0.015, 0.017, math.pi / 2, 0).q
        with pytest.raises(ValueError, match="jaw_link_clearance"):
            check((*q, k.angle(0.020)), False, closing=True)


@pytest.mark.parametrize("seed", [6, 8])
def test_cad_floor_and_off_center_closure_rejected_before_motion(seed):
    with Sim(seed=seed, geometry="cad") as sim:
        x = sim.observe().objects[0].low[0] + 0.015

        def wp(height, duration):
            return ("arm", k.ik(x, height, math.pi / 2, 0).q, duration)

        sim.d.qpos[:4] = sim.d.ctrl[:4] = wp(0.053, 1)[1]
        for _ in range(20):
            sim.tick()
        a = sim.observe()
        binding = bind(a)

        def proposal(z):
            return Proposal(
                binding,
                (wp(0.034, 0.55), wp(z, 0.55), ("jaw", 0.022), wp(0.060, 1.0)),
                ("reobserve", "front"),
            )

        before = sim.d.ctrl.copy()
        with pytest.raises(ValueError, match="floor_or_unknown"):
            validate(proposal(0.012), binding, a, sim.observe(), before, 1e10)
        with pytest.raises(ValueError, match="off_center"):
            validate(proposal(0.023), binding, a, sim.observe(), before, 1e10)
        assert not sim.path
        np.testing.assert_equal(sim.d.ctrl, before)
        segment = validate(proposal(0.018), binding, a, sim.observe(), before, 1e10)
        sim.submit(segment)
        while not sim.poll(segment.id):
            sim.tick()
        assert not sim.grader.forbidden and sim.grader.lifted


def test_real_time_cad_grasp_and_trace(tmp_path):
    out = tmp_path / "arm"
    result = trial(Mock("block"), "fixed", "block", 0, 30, out, geometry="cad")
    assert result["success"] and result["hold_s"] >= 2
    assert json.loads((out / "manifest.json").read_text())["cad_hash"] == cad.fingerprint()
    assert replay(out)["max_joint_error"] < 1e-7
    assert all(
        row["result"]["evidence"]["likely_held"]
        for row in json.loads((out / "tools.json").read_text())[1:3]
    )


def test_delayed_held_view_checks_both_payload_and_surroundings():
    # Deterministic component control captures a cube that slowly creeps
    # through the jaws during a long model wait near the front camera.
    from tools.hold_control import move, pose

    with Sim(seed=1, geometry="cad") as sim:
        initial = pose(sim.grader.start[0], 0.017)
        sim.d.qpos[:7] = k.arm_positions((*initial, k.SEAT))
        sim.d.ctrl[:5] = [*initial, k.angle(0.022)]
        mj.mj_forward(sim.m, sim.d)
        move(sim, initial, 20)
        move(sim, pose(0.165, 0.061), 60)
        move(sim, pose(0.131, 0.052), 75)
        for _ in range(25):
            sim.tick()
        a = sim.observe()
        for _ in range(500):
            sim.tick()
        b = sim.observe()
        assert sim.grader.both
        assert perception.hold_evidence(b, sim.d.ctrl[4])["likely_held"]
        # Real silhouette changes are allowed only when supported by a
        # consistent measured pose. This is not a global depth tolerance.
        unchanged(a, b, held=True)
        obj = b.objects[0]
        shifted = replace(obj, points=tuple((x + 0.004, y, z) for x, y, z in obj.points))
        with pytest.raises(ValueError, match="target_changed"):
            unchanged(a, replace(b, objects=(shifted,)), held=True)
        depth = np.frombuffer(a.depth, dtype=np.float32).reshape(perception.H, perception.W).copy()
        y, x = np.argwhere(payload_pixels(a, depth))[0]
        depth[y, x] *= 0.5
        with pytest.raises(ValueError, match="payload_occluded"):
            unchanged(a, replace(a, seq=b.seq, depth=depth.tobytes()), held=True)
        depth = np.frombuffer(b.depth, dtype=np.float32).reshape(perception.H, perception.W).copy()
        depth[150:180, 20:50] = 0.04
        with pytest.raises(ValueError, match="depth_changed"):
            unchanged(a, replace(b, depth=depth.tobytes()), held=True)
