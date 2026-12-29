import json
from dataclasses import replace
from urllib.parse import urlencode

import numpy as np
import pytest

from astra_amp import studio_maps
from astra_amp.navigation import (
    BLOCKED,
    FREE,
    Bounds,
    Grid,
    Localizer,
    N,
    cell,
    load_map,
    scan,
)
from astra_amp.playroom import (
    DEFAULT_BOX,
    DEFAULT_GOAL,
    Navigator,
    Permit,
    experiment,
    mission,
    validate_mission,
)
from astra_amp.sim import Sim


@pytest.fixture(scope="module")
def survey(tmp_path_factory):
    root = tmp_path_factory.mktemp("maps")
    result = experiment(root / "studio", "studio", fast=True)
    assert result["status"] == "mapped" and result["max_yaw_error_deg"] < 1
    assert result["body_radius_m"] < 0.280 and result["physics_checks"] > 10000
    return root, json.loads((root / "studio/map.json").read_text())


def test_hardware_free_map_senses_walls_and_occlusion(survey):
    _, record = survey
    grid, ref = load_map(record)
    assert len(ref) > 1000
    assert grid.cells[cell((0, 0))[::-1]] == FREE
    assert grid.cells[cell((1.1, 0.27))[::-1]] == 0  # occluded behind the low table
    assert np.any(grid.cells == BLOCKED)
    # Compare depth-derived map to four independent fixture wall datums.
    for wall in [(-1.15, 0), (2.10, -0.5), (0, 1.43), (0, -1.43)]:
        i, j = cell(wall)
        assert (grid.cells[j - 1 : j + 2, i - 1 : i + 2] == BLOCKED).any()


def test_roundtrip_uses_actual_wheels_and_fresh_scans(survey):
    root, saved = survey
    goals = [DEFAULT_GOAL, [0.0, 0.0]]
    req = mission(saved, DEFAULT_BOX, goals)
    run = experiment(root / "roundtrip", "studio", saved=saved, request=req, fast=True)
    assert run["status"] == "arrived" and run["segments"] > 25
    assert len(run["goal_errors_m"]) == 2 and max(run["goal_errors_m"]) < 0.05
    assert run["encoder_only_max_error_m"] > 0.15 and run["max_error_m"] < 0.02
    assert run["min_body_margin_m"] > 0 and not run["forbidden"] and run["stopped"]
    assert len(run["plans"][0]["points"]) >= 3
    assert run["physics_checks"] > 30000


@pytest.mark.parametrize(
    "bounds",
    [
        (0, -1, -1, 1),
        (-0.1, -1, 0.1, 1),
        (-4, -1, 1, 1),
        (False, -1, 1, 1),
        (-1, -1, float("nan"), 1),
    ],
)
def test_bad_boxes(bounds):
    with pytest.raises(ValueError):
        Bounds(*bounds)


def test_unknown_and_occupied_are_not_shortcuts():
    bounds = Bounds(-1, -1, 1, 1)
    cells = np.full((N, N), FREE, dtype=np.uint8)
    for state in (0, BLOCKED):
        cells[:, N // 2] = state
        grid = Grid(cells)
        assert not grid.sweep([-0.6, 0], [0.6, 0], bounds)
        with pytest.raises(ValueError, match="no_safe_route"):
            grid.plan([-0.6, 0], [0.6, 0], bounds)
        assert not grid.sweep([-0.6, 0], [-0.9, 0], bounds)


def test_goal_and_binding_validation_before_motion(survey):
    _, saved = survey
    req = mission(saved, DEFAULT_BOX, [DEFAULT_GOAL])
    for bad in (
        {"map_id": "other"},
        {"goals": [[1.0, 0.0], [2.0, 0.0]]},
        {"goals": [[float("nan"), 0.1]]},
        {"goals": []},
        {"unexpected": True},
        {"bounds": [0, 1, 2, 3]},
    ):
        with pytest.raises(ValueError):
            validate_mission(saved, {**req, **bad})
    with pytest.raises(ValueError, match="map_mismatch"):
        load_map({**saved, "cell_m": 0.1})
    with pytest.raises(ValueError, match="goal_outside_bounds"):
        validate_mission(saved, mission(saved, [-0.70, -1, 1.4, 1], [DEFAULT_GOAL]))


def test_studio_preview_is_the_same_planner(survey):
    root, saved = survey
    cat = studio_maps.catalog(root)
    assert cat["maps"][0]["id"] == saved["id"]
    assert "reference" not in studio_maps.read(root, "studio", "")
    req = mission(saved, DEFAULT_BOX, [DEFAULT_GOAL])
    response = studio_maps.read(root, "studio", urlencode({"preview": json.dumps(req)}))
    assert response["points"][0] == [0.0, 0.0] and response["points"][-1] == list(DEFAULT_GOAL)
    assert len(response["points"]) >= 3
    req["bounds"][2] = 1.4
    assert (
        studio_maps.read(root, "studio", urlencode({"preview": json.dumps(req)}))["error"]
        == "goal_outside_bounds"
    )
    with pytest.raises(ValueError):
        studio_maps.read(root, "../studio", "")


def test_whole_arm_swept_guard_and_encoder_stop(survey):
    _, saved = survey
    with Sim("mobile", 0, "playroom-studio", "full") as sim:
        nav = Navigator(Bounds(*DEFAULT_BOX), saved)
        a = sim.observe()
        nav.observe(a)
        with pytest.raises(ValueError, match="stale"):
            nav.observe(a)
        segment = nav.command([DEFAULT_GOAL])
        permit = Permit(nav, segment)
        with pytest.raises(ValueError, match="no_map_permit"):
            sim.submit(segment)
        sim.submit(segment, permit=permit)
        sim.tick()
        sim.d.qpos[sim.wheels] += 1.0
        sim.tick()
        assert sim.fault == "encoder_discontinuity" and not sim.d.ctrl[5:].any()


def test_inset_cannot_be_bypassed_by_changing_a_frame(survey):
    _, saved = survey
    with Sim("mobile", 0, "playroom-studio", "full") as sim:
        nav = Navigator(Bounds(*DEFAULT_BOX), saved)
        nav.observe(sim.observe())
        segment = nav.command([DEFAULT_GOAL])
        permit = Permit(nav, segment)
        segment.frames[0][5:] = 10
        sim.submit(segment, permit=permit)
        sim.tick()
        assert sim.fault == "invalid_permit" and not sim.d.ctrl[5:].any()


def test_no_fix_without_depth_or_correspondences():
    with Sim("mobile", 0, "playroom-studio", "full") as sim:
        snap = sim.observe()
        with pytest.raises(ValueError, match="depth_lost"):
            scan(bytes(len(snap.depth)))
        with pytest.raises(ValueError, match="localization_lost"):
            Localizer([[5, 5, 1, 0]]).update((0.0, 0.0), scan(snap.depth))
        with pytest.raises(ValueError, match="arm_not_stowed"):
            Navigator(Bounds(*DEFAULT_BOX)).observe(replace(snap, q=(0.0,) * 5))
