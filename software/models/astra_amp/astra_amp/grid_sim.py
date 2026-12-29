"""Independent rendered observations for the same calibration code used on USB."""

import math
from pathlib import Path

import cv2
import mujoco as mj
import numpy as np

from . import cad, perception, target
from . import calibration as cal
from . import kinematics as k

# Test fixture, not a sequence of physical motions. Joint coordinates are
# initialized independently for each simulated camera exposure.
POSES = [
    (-0.16, 0.23, 1.14, 0),
    (-0.10, 0.10, 1.25, -0.50),
    (-0.32, 0.45, 1, 0.60),
    (0.10, -0.22, 1.35, 0),
    (-0.24, 0.38, 1.1, -0.45),
    (0.04, -0.15, 1.22, 0.35),
    (-0.12, 0.34, 1.00, 0.46),
    (-0.26, 0.21, 1.13, -0.25),
    (-0.02, 0.07, 1.05, 0.6),
    (-0.18, 0.27, 1.2, -0.35),
    (-0.14, 0.18, 1.11, 0.18),
    (0.03, -0.05, 1.27, -0.36),
    (-0.29, 0.24, 1.32, 0.38),
    (-0.04, 0.22, 1.05, -0.55),
    (-0.23, 0.46, 1.04, 0.35),
    (-0.15, 0.15, 1.25, 0.5),
]
OFFSETS = np.array([0.013, -0.019, 0.016, 0.0, -0.012])


def frames(seam=target.SEAM):
    _, model = cad.build("fixed", target.simulation_grid(seam), geometry="cad")
    model.vis.global_.offwidth = 960
    model.vis.global_.offheight = 720
    model.cam("wrist").pos[:] += [0.002, -0.003, 0.001]
    model.cam("front").pos[:] += [-0.002, 0.001, 0.003]
    data = mj.MjData(model)
    with mj.Renderer(model, 720, 960, max_geom=3000) as renderer:
        for q in POSES:
            data.qpos[:] = k.arm_positions((*q, k.angle(0.04)))
            mj.mj_forward(model, data)
            if (
                data.ncon
                or max(k.jaws(data.qpos)[key].x for key in ("jaw_a", "jaw_b")) > seam - 0.01
            ):
                continue

            def render(name):
                renderer.update_scene(data, camera=name)
                renderer.scene.flags[mj.mjtRndFlag.mjRND_SHADOW] = 0
                return renderer.render()

            front = render("front")
            renderer.enable_depth_rendering()
            depth = renderer.render()
            renderer.disable_depth_rendering()
            wrist = render("wrist")
            yield data.qpos[:5].copy() - OFFSETS, front, wrist, depth


def demo(out, guide=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    f = 360 / math.tan(math.radians(perception.FOV) / 2)
    lens = cal.Lens(
        (960, 720), np.array([[f, 0.0, 479.5], [0.0, f, 359.5], [0.0, 0.0, 1.0]]), np.zeros(5)
    )
    samples = []
    for i, (q, front, wrist, depth) in enumerate(frames()):
        a, b = target.detect(front), target.detect(wrist)
        if min(b.counts.values()) < 3:
            continue
        sample = cal.Sample(tuple(q), a, b, depth)
        try:
            cal.pose(b, lens, target.SEAM)
        except ValueError:
            continue
        samples.append(sample)
        if guide and len(samples) in (1, 5, 9):
            guide(samples)
        if len(samples) == 1:
            for name, img in [("front", front), ("wrist", wrist)]:
                cv2.imwrite(str(out / f"{name}.png"), img[:, :, ::-1])
    gauges = [(k.angle(gap) - OFFSETS[4], gap) for gap in (0.015, 0.03, 0.05)]
    return cal.fit(samples, lens, lens, target.SEAM, {"sim": cad.fingerprint()}, gauges)
