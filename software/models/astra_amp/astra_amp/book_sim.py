"""Automatic wrist calibration experiment, strictly inside fixed-base MuJoCo.

No device backend, Pi record, controller export or hardware trajectory. Run with
MUJOCO_GL=egl .venv/bin/python -m astra_amp.book_sim on the workstation.
"""

import math

import mujoco as mj
import numpy as np

from . import cad, model, target
from . import calibration as cal
from . import kinematics as k
from .grid_sim import OFFSETS

# Simulated motor targets only; never a recipe for physical servos. The last
# two views are reserved for validation, not part of fitting the transform.
VIEWS = (
    (-0.18, 0.18, 0.38, 0),
    (-0.32, 0.34, 0.32, 0.34),
    (-0.24, 0.12, 0.22, 0.62),
    (-0.09, 0.06, 0.21, 0.78),
    (0.06, -0.12, 0.32, 0.51),
    (0.13, 0.03, 0.14, 0.23),
    (0.02, 0.27, 0.12, -0.07),
    (-0.11, 0.35, 0.27, -0.38),
    (-0.27, 0.22, 0.65, -0.56),
    (-0.32, 0.04, 0.91, -0.25),
    (-0.16, 0.05, 0.49, 0.14),
    (-0.08, 0.23, 0.22, 0.45),
)


def fixture():
    """Render PDF ink and two full A4 halves independently of the detector."""
    parts = []
    for side, face in zip((1, -1), target.FACES, strict=True):

        def box(x, y, w, h, color, ofs, side=side):
            d = (y + h / 2 if side == 1 else target.HEIGHT - y - h / 2) / math.sqrt(2)
            pos = [target.BOOK_DISTANCE - d - ofs, side * (d - ofs), 0.20 - x - w / 2]
            parts.append(
                f'<geom type="box" pos="{cad.numbers(pos)}" euler="0 0 {-side * math.pi / 4}" size="{h / 2} .00001 {w / 2}" rgba="{color} {color} {color} 1" contype="0" conaffinity="0"/>'
            )

        box(-0.01, 0 if side == 1 else -0.0045, 0.210, 0.1485, 1, 0)
        for (a, b), w, h in target.ink(face):
            box(a, b, w, h, 0, 0.00005)
    return "".join(parts)


def move(m, d, goal, preview=None):
    """Integrate every transition and stop on contact, tracking or settling faults."""
    if not all(lo <= v <= hi for (lo, hi), v in zip(k.LIMITS, goal, strict=True)):
        raise ValueError("simulation joint target outside limits")
    start = d.ctrl.copy()
    steps = math.ceil(max(0.6, 2 * np.max(abs(goal - start))) / m.opt.timestep)
    for i in range(1, steps + 501):
        u = min(1.0, i / steps)
        d.ctrl[:] = start + (goal - start) * (u * u * (3 - 2 * u))
        d.qfrc_applied[:5] = d.qfrc_bias[:5]
        mj.mj_step(m, d)
        if (
            d.ncon
            or np.any(d.warning.number)
            or not np.isfinite(d.qpos).all()
            or max(abs(d.qpos[:4] - d.ctrl[:4])) > 0.095
            or np.any(
                abs(d.actuator_force[:5] + d.qfrc_applied[:5]) > np.array(model.TORQUE) + 1e-6
            )
        ):
            raise ValueError("simulation contact or tracking fault")
        if preview and i % 100 == 0 and i <= steps:
            preview()
    if max(abs(d.qvel)) > 0.025 or max(abs(d.qpos[:5] - goal)) > 0.003:
        raise ValueError("simulation did not settle")
    mj.mj_forward(m, d)


def detect(image):
    d = target.detect(image)
    if min(d.counts.values()) < 8:
        raise ValueError("insufficient codes on both sides of fixed sheet")
    return target.BookDetections(d.ids, d.uv, d.shape)


def demo(preview=None):
    _, m = cad.build("fixed", fixture(), geometry="cad")
    m.vis.global_.offwidth = 960
    m.vis.global_.offheight = 720
    m.cam("wrist").pos[:] += [0.002, -0.003, 0.001]
    m.cam("front").pos[:] += [-0.002, 0.001, 0.003]
    d = mj.MjData(m)
    gap = k.angle(0.04)
    d.ctrl[:] = [-0.18, 0.18, 0, 0, gap]
    d.qpos[:] = k.arm_positions(d.ctrl)
    mj.mj_forward(m, d)
    f = 360 / math.tan(math.radians(model.FOV) / 2)
    lens = cal.Lens((960, 720), np.array([[f, 0, 479.5], [0, f, 359.5], [0, 0, 1]]), np.zeros(5))
    samples = []
    with mj.Renderer(m, 720, 960, max_geom=3000) as renderer:

        def render(name):
            renderer.update_scene(d, camera=name)
            renderer.scene.flags[mj.mjtRndFlag.mjRND_SHADOW] = 0
            return renderer.render()

        # The fixture stays where it was detected before the first transition.
        # Check the nominal camera location, never seed the estimate from truth.
        first = detect(render("front"))
        base_from_front, _ = cal.pose(first, lens, target.BOOK_DISTANCE)
        if np.linalg.norm(base_from_front[:3, 3] - model.NOSE) > 0.025:
            raise ValueError("check the simulated sheet placement and front mount")
        for index, q in enumerate(VIEWS, 1):

            def record_frame(index=index):
                preview(m, d, index, False)

            move(m, d, np.array((*q, gap)), record_frame if preview else None)
            a = detect(render("front"))
            expected = lens.project(base_from_front, a.xyz(target.BOOK_DISTANCE))
            if cal.p95(np.linalg.norm(expected - a.uv, axis=1)) > 2.5:
                raise ValueError("simulated sheet or front camera moved")
            renderer.enable_depth_rendering()
            depth = renderer.render()
            renderer.disable_depth_rendering()
            b = detect(render("wrist"))
            samples.append(cal.Sample(tuple(d.qpos[:5] - OFFSETS), a, b, depth))
            if preview:
                preview(m, d, index, True)
    gauges = [(k.angle(g) - OFFSETS[4], g) for g in (0.015, 0.03, 0.05)]
    # Reuse the bench solver's coverage, joint/hand-eye and held-out metrics.
    # No bench profile, identity or verifiable record leaves this simulator.
    fit = cal._fit(
        samples, lens, lens, target.BOOK_DISTANCE, {"simulation": cad.fingerprint()}, gauges
    )
    return {
        name: fit[name]
        for name in (
            "poses",
            "motion_enabled",
            "joint_add_rad",
            "validation_p95",
            "tool_from_wrist",
        )
    }


if __name__ == "__main__":
    print(demo())
