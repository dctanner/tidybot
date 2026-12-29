import numpy as np
import pytest

from astra_amp import cad, docking, shapes
from astra_amp.mock import Mock
from astra_amp.replay import replay
from astra_amp.session import trial
from astra_amp.sim import Sim, mj


@pytest.mark.parametrize("name", shapes.NAMES)
def test_six_sensed_fixtures(name):
    with Sim("fixed", 200, "retain-" + name, "cad") as s:
        snap = s.observe()
        assert snap.objects[0].low[1] < 0 < snap.objects[0].high[1]
        assert len(snap.objects) >= 3 and s.grader.retention
        if name == "ring":
            assert len(s.grader.item) == 16
        assert not s.fault


@pytest.mark.parametrize(
    "scenario,reason", [("obstructed", "obstructed_route"), ("wrong-box", "missing_designated_tag")]
)
def test_stop_before_wrong_tag_or_obstacle(scenario, reason, tmp_path):
    out = tmp_path / scenario
    r = trial(Mock("tray"), "mobile", scenario, 0, 10, out, geometry="full")
    assert r["reason"] == reason and not r["success"] and r["turns"] == 0 and r["attempts"] == 0


def test_actual_wheels_and_shell_against_cad():
    native = mj.MjModel.from_xml_path(str(cad.export_dir() / "mechanism.xml"))
    ref = mj.MjData(native)
    ref.qpos[:7] = [*cad.ORIGIN, *cad.ROTATION]
    with Sim("mobile", geometry="full") as s:
        assert s.m.nmesh == native.nmesh + 8  # guide, face and two rims per jaw
        s.d.qpos[:7] = [0, 0, 0, 1, 0, 0, 0]
        for angle in (0.0, 0.47):
            # The native axle maps to -Y after the frame rotation.
            s.d.qpos[s.wheels] = angle
            ref.joint("wheel_left").qpos[0] = ref.joint("wheel_right").qpos[0] = -angle
            mj.mj_forward(s.m, s.d)
            mj.mj_forward(native, ref)
            for name in (
                "chassis",
                "body_shell",
                "body_front_panel",
                "ddsm210_left",
                "ddsm210_right",
            ):
                world = []
                for m, d in ((native, ref), (s.m, s.d)):
                    g = d.geom(name)
                    i = m.geom(name).dataid[0]
                    start = m.mesh_vertadr[i]
                    v = m.mesh_vert[start : start + m.mesh_vertnum[i]]
                    world.append(v @ g.xmat.reshape(3, 3).T + g.xpos)
                np.testing.assert_allclose(*world, atol=2e-6)


def test_tag_pose_and_depth_loss():
    with Sim("mobile", 0, "tray", "full") as s:
        a = s.observe()
        np.testing.assert_allclose(a.dock, s.d.geom("tray_base").xpos[:2], atol=0.002)
        s.renderer.update_scene(s.d, camera="front")
        with pytest.raises(ValueError, match="depth"):
            docking.measure(s.renderer.render(), np.zeros((240, 320)))


def test_pick_drive_deliver_verified_and_replay(tmp_path):
    out = tmp_path / "mobile"
    result = trial(Mock("tray"), "mobile", "tray", 0, 45, out, geometry="full")
    assert result["success"] and result["in_zone"] and result["hold_s"] > 2 and result["turns"] >= 7
    trace = np.loadtxt(out / "trajectory.csv", delimiter=",", skiprows=1)
    assert np.count_nonzero(trace[:, 6] > 0.1) > 90
    assert replay(out)["physical_events"]["success"]


def test_lane_stops_then_requires_a_new_clear_observation():
    from astra_amp.corridor import Lane

    with Sim("mobile", 0, "lane-moved", "full") as s:
        with s.lock:
            # Place the evaluator's cart inside the protected corridor.
            s.d.mocap_pos[0, 0] = 0.30
        lane = Lane()
        a = s.observe()
        assert lane.step(a) == ("blocked", None)
        with pytest.raises(ValueError, match="stale"):
            lane.step(a)
        s.d.mocap_pos[0, :2] = [0.30, 0.26]
        status, segment = lane.step(s.observe())
        assert status == "go" and len(segment.frames) == 50


def test_lane_injected_sensor_loss_cannot_command_motion():
    from dataclasses import replace

    from astra_amp.corridor import Lane

    with Sim("mobile", 0, "lane-door", "full") as s:
        a = s.observe()
        with pytest.raises(ValueError, match="blind"):
            Lane().step(replace(a, depth=bytes(len(a.depth))))
        with pytest.raises(ValueError, match="localization_lost"):
            Lane().step(replace(a, odom=(0.5, 0)))
        assert s.path is None
