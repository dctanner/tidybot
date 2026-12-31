"""Build Studio's simulation-only contact sheet. From software/models/astra_amp:
MUJOCO_GL=egl .venv/bin/python -m tools.render_camera_session
"""

from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image

from astra_amp import book_sim


def main():
    renderer = None
    frames = []
    camera = mj.MjvCamera()
    mj.mjv_defaultCamera(camera)
    camera.lookat[:] = (0.267, 0, 0.13)
    camera.distance = 0.91
    camera.elevation = -25
    camera.azimuth = 52

    def capture(m, d, index, settled):
        nonlocal renderer
        if not settled:
            return
        if renderer is None:
            renderer = mj.Renderer(m, 360, 480, max_geom=3000)
        views = []
        for view in (camera, "front", "wrist"):
            renderer.update_scene(d, camera=view)
            renderer.scene.flags[mj.mjtRndFlag.mjRND_SHADOW] = 0
            views.append(renderer.render().copy())
        frames.append(np.hstack(views))

    try:
        result = book_sim.demo(capture)
    finally:
        if renderer:
            renderer.close()
    if len(frames) != 12 or result["motion_enabled"] is not False:
        raise ValueError("Unexpected demonstration")
    print(result["validation_p95"])
    image = Image.fromarray(np.vstack(frames))
    image.resize((1152, 3456), Image.Resampling.LANCZOS).save(
        Path("../../roam/tidybot-studio/camera-session.webp"), quality=83
    )


if __name__ == "__main__":
    main()
