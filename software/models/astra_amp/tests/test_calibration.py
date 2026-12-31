import json
import shutil
import subprocess
from dataclasses import replace
from pathlib import Path

import cv2
import numpy as np
import pytest

from astra_amp import cad, calibrate, grid_sim, model, target
from astra_amp import calibration as cal
from astra_amp import kinematics as k


def test_print_pdf_both_pages(tmp_path):
    pdf = target.print_pdf(tmp_path / "grid.pdf")
    assert (
        pdf.read_bytes()
        == (Path(__file__).resolve().parents[1] / "calibration/TidyBot-grid-A4.pdf").read_bytes()
    )
    if not shutil.which("pdftoppm"):
        pytest.skip("requires poppler for PDF proof")
    subprocess.run(["pdftoppm", "-r", "180", "-png", str(pdf), str(tmp_path / "proof")], check=True)
    for i, face in enumerate(target.FACES, 1):
        image = cv2.imread(str(tmp_path / f"proof-{i}.png"))
        d = target.detect(image)
        assert sorted(d.ids) == list(target.marker_ids(face))
        uv = d.uv.reshape(-1, 4, 2).mean(axis=1)
        layout = np.array([target.layout(marker)[1] for marker in d.ids])
        np.testing.assert_allclose((uv + 0.5) * 0.0254 / 180, layout + [0.010, 0.058], atol=0.0003)


@pytest.fixture(scope="module")
def observations():
    f = 360 / np.tan(np.deg2rad(32.5))
    lens = cal.Lens(
        (960, 720), np.array([[f, 0.0, 479.5], [0.0, f, 359.5], [0.0, 0.0, 1.0]]), np.zeros(5)
    )
    data = []
    for q, front, wrist, depth in grid_sim.frames():
        d = target.detect(wrist)
        if min(d.counts.values()) >= 3:
            data.append(cal.Sample(tuple(q), target.detect(front), d, depth))
    return data, lens


def solve(data, lens):
    return cal.fit(
        data,
        lens,
        lens,
        0.285,
        {"sim": cad.fingerprint()},
        [(k.angle(gap) - grid_sim.OFFSETS[4], gap) for gap in (0.015, 0.030, 0.050)],
    )


def test_recover_injected_encoder_errors_and_hand_eye(observations):
    data, lens = observations
    result = solve(data, lens)
    assert result["joint_add_rad"][4] == pytest.approx(grid_sim.OFFSETS[4])
    assert not result["motion_enabled"] and result["poses"] >= 10
    assert max(result["validation_p95"].values()) < 1.5
    np.testing.assert_allclose(result["joint_add_rad"][:3], grid_sim.OFFSETS[:3], atol=0.0015)
    np.testing.assert_allclose(
        np.array(result["base_from_front"])[:3, 3], [0.055, 0.00234, 0.069], atol=0.0005
    )
    identity = {"sim": cad.fingerprint()}
    cal.checked_transforms(result, identity, data[0].q)
    with pytest.raises(ValueError, match="wrong device"):
        cal.checked_transforms(result, {"sim": "moved"}, data[0].q)
    for schema in (1, 2):
        old = {**result, "schema": schema}
        del old["sha256"]
        old["sha256"] = cal.fingerprint(old)
        with pytest.raises(ValueError, match="profile changed"):
            cal.checked_transforms(old, identity, data[0].q)
    result["joint_add_rad"][1] += 0.05
    with pytest.raises(ValueError, match="changed"):
        cal.checked_transforms(result, identity, data[0].q)


def test_validation_set_is_independent(observations):
    samples, lens = observations
    bad = [*samples[:-1], replace(samples[-1], depth=samples[-1].depth * 1.2)]
    with pytest.raises(ValueError, match="held-out"):
        solve(bad, lens)
    with pytest.raises(ValueError, match="distinct"):
        solve([samples[0]] * 12, lens)
    with pytest.raises(ValueError, match="depth"):
        solve([*samples[:-1], replace(samples[-1], depth=np.zeros_like(samples[-1].depth))], lens)
    with pytest.raises(ValueError):
        cal.jaw_offset([(0.15, 0.03), (0.2, 0.03), (0.4, 0.03)])


def test_calibrated_twin_reprojects_both_faces(observations):
    from astra_amp.twin import render

    data, lens = observations
    record = solve(data, lens)
    q = data[0].q
    identity = {"sim": cad.fingerprint()}
    views = render(record, identity, q)
    _, F, W = cal.checked_transforms(record, identity, q)
    for name, transform in (("front", F), ("wrist", W)):
        measured = target.detect(views[name])
        assert min(measured.counts.values()) > 5
        uv = lens.project(transform, measured.xyz(record["seam_m"]))
        assert cal.p95(np.linalg.norm(measured.uv - uv, axis=1)) < 1.5


def test_lens_fit_on_independently_projected_flat_panel():
    size = (1280, 720)
    K = np.array([[920.0, 0, 640], [0, 925.0, 360], [0, 0, 1]])
    d = np.array([-0.12, 0.04, 0.001, -0.001, 0])
    ids = tuple(target.marker_ids("floor"))
    xyz = np.concatenate([target.corners(i) for i in ids])
    xyz -= xyz.mean(axis=0)
    rng = np.random.default_rng(23)
    frames = []
    for _ in range(15):
        uv = cv2.projectPoints(xyz, rng.uniform(-0.55, 0.55, 3), np.array([0.0, 0.0, 0.35]), K, d)[
            0
        ].reshape(-1, 2)
        frames.append(target.Detections(ids, uv, size[::-1]))
    lens, error = cal.intrinsics(frames)
    assert error < 0.01
    np.testing.assert_allclose(lens.K, K, atol=0.1)


def test_coach_is_metadata_only_and_cannot_command(monkeypatch, observations):
    calls = []

    def reply(request, remaining):
        calls.append(request)
        assert request["images"] == []
        assert set(json.loads(request["state"])) == {"front", "wrist", "count", "joint_span_rad"}
        assert len(request["tools"]) == 1 and request["tools"][0]["name"] == "next_check"
        return {"call": {"name": "run_program", "arguments": {"code": "roll"}, "id": "x"}}

    monkeypatch.setattr(calibrate, "bridge", reply)
    with pytest.raises(ValueError, match="invalid response"):
        calibrate.Coach(True)(observations[0])
    assert len(calls) == 1


def test_folded_preview_sheet_has_all_codes_and_correct_spine(tmp_path):
    pdf = target.print_book(tmp_path / "book.pdf")
    assert (
        pdf.read_bytes()
        == (Path(__file__).resolve().parents[1] / "calibration/TidyBot-book-A4.pdf").read_bytes()
    )
    if not shutil.which("pdftoppm"):
        pytest.skip("requires poppler for PDF proof")
    subprocess.run(["pdftoppm", "-r", "254", "-gray", str(pdf), str(tmp_path / "book")], check=True)
    image = cv2.imread(str(tmp_path / "book-1.pgm"), 0)
    assert abs(image.shape[0] - round(target.BOOK_HEIGHT * 10000)) <= 1
    # A single vertical fold only: no trim guides across the top or bottom.
    for line in (100, image.shape[0] - 100):
        assert (image[line - 3 : line + 3] < 240).sum() < 50
    d = target.detect(image)
    assert sorted(d.ids) == [m for face in target.FACES for m in target.marker_ids(face)]
    origin = np.array(image.shape[::-1]) / 2
    for marker, uv in zip(d.ids, d.uv.reshape(-1, 4, 2), strict=True):
        face, center = target.layout(marker)
        u, v = (center + target.SIZE / 2 * np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])).T
        expected = (
            np.column_stack(((0 if face == "floor" else target.HEIGHT) - v, u - target.WIDTH / 2))
            * 1000
        )
        np.testing.assert_allclose((uv + 0.5 - origin) / 10, expected, atol=0.3)
    ruler = image[int(origin[1] + 895), : int(origin[0] - 300)]
    ticks = np.where(ruler < 128)[0]
    assert abs((ticks[-1] - ticks[0]) / 10 - 100) < 0.35


def test_self_moving_wrist_uses_one_fixed_book_and_two_holdouts():
    from astra_amp import book_sim

    frames = []

    def observe(m, d, number, settled):
        frames.append((number, settled, d.time, d.qpos.copy()))

    result = book_sim.demo(observe)
    assert result["poses"] == 12 and result["motion_enabled"] is False
    assert "schema" not in result and "sha256" not in result
    assert [n for n, ready, *_ in frames if ready] == list(range(1, 13))
    assert all(sum(f[0] == n and not f[1] for f in frames) >= 5 for n in range(1, 13))
    assert np.all(np.diff([f[2] for f in frames]) > 0)
    assert max(result["validation_p95"].values()) < 2.5
    np.testing.assert_allclose(result["joint_add_rad"], grid_sim.OFFSETS, atol=0.003)
    assert np.linalg.norm(np.array(result["tool_from_wrist"])[:3, 3] - model.WRIST) < 0.006


def test_automatic_wrist_rejects_repeated_pose_and_cannot_redefine_bench(monkeypatch, observations):
    from astra_amp import book_sim

    samples, lens = observations
    with pytest.raises(ValueError, match="bench seam"):
        cal.fit(samples, lens, lens, target.BOOK_DISTANCE, {"sim": "book"}, [])
    monkeypatch.setattr(book_sim, "VIEWS", (book_sim.VIEWS[0],) * 12)
    with pytest.raises(ValueError, match="distinct"):
        book_sim.demo()
    monkeypatch.setattr(book_sim, "VIEWS", ((8.0, 0, 0, 0),))
    with pytest.raises(ValueError, match="outside limits"):
        book_sim.demo()


def test_camera_session_checks_front_before_first_move_and_throughout(monkeypatch):
    from astra_amp import book_sim

    detect = book_sim.detect
    calls = 0

    def shifted(image):
        nonlocal calls
        calls += 1
        view = detect(image)
        return replace(view, uv=view.uv + [75, 0]) if calls == shift_at else view

    monkeypatch.setattr(book_sim, "detect", shifted)
    for shift_at, error in ((1, "sheet placement|corner target inconsistent"), (2, "camera moved")):
        calls = 0
        frames = []
        with pytest.raises(ValueError, match=error):
            book_sim.demo(lambda m, d, i, ready, frames=frames: frames.append(i))
        assert calls == shift_at
        assert bool(frames) == (shift_at == 2)
