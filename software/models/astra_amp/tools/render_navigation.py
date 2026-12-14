"""Render a recorded playroom evaluation. Uses evaluator-only state, never issues motion."""

import argparse
import json
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from astra_amp.navigation import CLEAR, RADIUS, load_map
from astra_amp.sim import Sim, mj

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
BODY = ImageFont.truetype(FONT + ".ttf", 18)
HEAD = ImageFont.truetype(FONT + "-Bold.ttf", 22)
SMALL = ImageFont.truetype(FONT + "-Bold.ttf", 15)
GREEN = "#5ee6be"
GOLD = "#fdbd6c"
RED = "#ff9192"


def render(path, map_path, speed):
    r = json.loads((path / "navigation.json").read_text())
    survey = json.loads(map_path.read_text())
    if r["map_id"] != survey["id"] or not r["trace"]:
        raise ValueError("map mismatch or empty run")
    grid, _ = load_map(survey)
    with np.load(path / "physics.npz", allow_pickle=False) as recording:
        frames = recording["frames"]

    def xy(pt):
        return (round(286 + pt[0] * 208), round(395 - pt[1] * 208))

    base = Image.new("RGB", (1280, 800), "#101821")
    canvas = ImageDraw.Draw(base)
    canvas.text(
        (26, 30),
        f"TidyBot    /    Playroom navigation     ·     {speed}×",
        font=HEAD,
        fill="white",
        anchor="lm",
    )
    canvas.text(
        (1254, 30),
        "MuJoCo    /    CAD mobile    /    evaluator replay",
        font=BODY,
        fill="#bdd1de",
        anchor="rm",
    )
    visible = np.array([[23, 34, 44], [48, 79, 91], [204, 224, 232]], np.uint8)[grid.cells[::-1]]
    field = Image.fromarray(visible).resize((1461, 1461), Image.Resampling.NEAREST)
    base.paste(field.crop((460, 402, 1164, 1062)), (16, 67))
    for i in range(-6, 10):
        x, y = xy((i * 0.5, i * 0.5))
        if 16 < x < 720:
            canvas.line((x, 67, x, 727), fill="#476074")
        if 67 < y < 727:
            canvas.line((16, y, 720, y), fill="#476074")
    xmin, ymin, xmax, ymax = r["bounds"]
    canvas.rectangle([xy((xmin, ymax)), xy((xmax, ymin))], outline=GOLD, width=3)
    canvas.rectangle(
        [xy((xmin + CLEAR, ymax - CLEAR)), xy((xmax - CLEAR, ymin + CLEAR))],
        outline="#a58b68",
        width=1,
    )
    canvas.text((34, 84), "DEPTH MAP    /    0.5 m grid", font=SMALL, fill="#e8f6fa")
    for i, g in enumerate(r["goals"]):
        x, y = xy(g)
        canvas.ellipse((x - 14, y - 14, x + 14, y + 14), fill=GREEN)
        canvas.text((x, y), str(i + 1), anchor="mm", fill="#122332", font=SMALL)
    canvas.text((26, 758), "Permitted box", font=BODY, fill=GOLD)
    canvas.text((190, 758), "Scan-matched", font=BODY, fill=GREEN)
    canvas.text((357, 758), "Encoders only", font=BODY, fill=RED)
    canvas.text((524, 758), "Body envelope", font=BODY, fill="#9fd6ff")
    camera = mj.MjvCamera()
    camera.azimuth = 112
    camera.elevation = -56
    camera.distance = 1.06
    command = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x800",
        "-r",
        "25",
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(path / f"playroom-{speed}x.mp4"),
    ]
    trace = r["trace"]
    times = [s["time"] for s in trace]
    with (
        Sim("mobile", 0, "playroom-" + r["layout"], "full") as sim,
        mj.Renderer(sim.m, 360, 536) as wide,
        mj.Renderer(sim.m, 240, 320) as eye,
        subprocess.Popen(command, stdin=subprocess.PIPE) as enc,
    ):
        for row in list(frames[::speed]) + [frames[-1]] * 20:
            t = row[0]
            sim.d.qpos[:] = row[1:-3]
            sim.d.mocap_pos[0] = row[-3:]
            mj.mj_forward(sim.m, sim.d)
            step = max(0, min(len(trace) - 1, int(np.searchsorted(times, t) - 1)))
            pt = trace[step]
            im = base.copy()
            draw = ImageDraw.Draw(im)
            for key, color in [("encoders", RED), ("estimate", GREEN)]:
                points = [xy(v[key]) for v in trace[: step + 1]]
                if len(points) > 1:
                    draw.line(points, fill=color, width=4)
            # Actual body between scans; position estimates are drawn only when measured.
            mount = sim.d.body("mount")
            x, y = xy(mount.xpos)
            a = math.atan2(mount.xmat[3], mount.xmat[0])
            radius = RADIUS * 208
            draw.ellipse(
                (x - radius, y - radius, x + radius, y + radius), outline="#9fd6ff", width=2
            )
            arrow = [
                (x + length * math.cos(a + offset), y - length * math.sin(a + offset))
                for offset, length in [(0, 29), (2.35, 17), (-2.35, 17)]
            ]
            draw.polygon(arrow, fill="white", outline="#113344")
            camera.lookat[:] = [
                mount.xpos[0] + 0.10 * math.cos(a),
                mount.xpos[1] + 0.10 * math.sin(a),
                0.09,
            ]
            wide.update_scene(sim.d, camera=camera)
            eye.update_scene(sim.d, camera="front")
            im.paste(Image.fromarray(wide.render()), (728, 67))
            im.paste(Image.fromarray(eye.render()), (728, 443))
            draw.rectangle((736, 75, 893, 101), fill="#162532")
            draw.text((745, 88), "FULL CAD ROBOT", font=SMALL, fill="white", anchor="lm")
            draw.text((731, 704), "Gemini nose view  /  simulated", font=BODY, fill="#bdd1de")
            for i, (title, value) in enumerate(
                [
                    ("TIME", f"{t - frames[0, 0]:.1f} s"),
                    ("POSITION", f"{pt['estimate'][0]:.2f}, {pt['estimate'][1]:.2f} m"),
                    (
                        "FIX ERROR",
                        f"{1000 * math.dist(pt['estimate'][:2], pt['truth'][:2]):.1f} mm",
                    ),
                    ("SCAN INLIERS", str(pt["support"])),
                ]
            ):
                draw.text((1070, 450 + i * 64), title, fill="#9db4c5", font=SMALL)
                draw.text((1070, 472 + i * 64), value, fill="white", font=BODY)
            draw.text(
                (736, 758),
                r["status"].upper() if t >= frames[-1, 0] else "LOCALIZING   /   DEPTH + ENCODERS",
                font=SMALL,
                fill=GREEN,
            )
            enc.stdin.write(im.tobytes())
    if enc.returncode:
        raise SystemExit(enc.returncode)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--map", required=True, type=Path)
    parser.add_argument("--speed", type=int, choices=(1, 2, 3, 4, 5, 6), default=4)
    args = parser.parse_args()
    render(args.run, args.map, args.speed)
