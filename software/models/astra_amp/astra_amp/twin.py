"""Render a read-only calibrated CAD twin at measured encoders. No setpoints."""

import cv2
import mujoco as mj
import numpy as np

from . import cad, target
from . import calibration as cal
from .kinematics import arm_positions


def render(record, identity, q):
    corrected, F, W = cal.checked_transforms(record, identity, q)
    _, model = cad.build("fixed", target.simulation_grid(record["seam_m"]), geometry="cad")
    d = mj.MjData(model)
    d.qpos[:] = arm_positions(corrected)
    mj.mj_forward(model, d)
    if d.ncon:
        raise ValueError("measured pose intersects CAD environment")
    model.vis.global_.offwidth = 1280
    model.vis.global_.offheight = 960
    output = {}
    with mj.Renderer(model, 960, 1280, max_geom=3000) as renderer:
        for name, T in (("front", F), ("wrist", W)):
            lens = cal.Lens.load(record[name])
            w, h = lens.size
            if w * h > 4_000_000:
                raise ValueError("unsupported sensor size")
            # Render a pinhole frustum enclosing the measured lens. Inverse
            # distortion maps each real pixel to a ray in that frustum.
            pixels = np.indices((h, w), dtype=np.float32)[::-1].transpose(1, 2, 0)
            rays = cv2.undistortPoints(pixels.reshape(-1, 1, 2).copy(), lens.K, lens.D).reshape(
                h, w, 2
            )
            focal = min(637 / np.max(abs(rays[:, :, 0])), 477 / np.max(abs(rays[:, :, 1])))
            if not np.isfinite(focal) or focal < 120:
                raise ValueError("unstable lens model")
            camera = model.cam(name)
            body = d.body(int(camera.bodyid[0]))
            R = body.xmat.reshape(3, 3).T
            camera.pos[:] = R @ (T[:3, 3] - body.xpos)
            mj.mju_mat2Quat(camera.quat, (R @ T[:3, :3] @ np.diag([1, -1, -1])).ravel())
            camera.fovy[0] = np.rad2deg(2 * np.arctan(480 / focal))
            mj.mj_forward(model, d)
            renderer.update_scene(d, camera=name)
            renderer.scene.flags[mj.mjtRndFlag.mjRND_SHADOW] = 0
            image = renderer.render()
            uv = (rays * focal + [639.5, 479.5]).astype(np.float32)
            output[name] = cv2.remap(image[:, :, ::-1], uv, None, cv2.INTER_LINEAR)
    return output
