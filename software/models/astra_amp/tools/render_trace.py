"""Optional evaluator view. Requires ffmpeg and DejaVu Sans on the test desktop."""

import argparse
import csv
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from astra_amp.replay import replay
from astra_amp.sim import Sim, mj

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
TITLE = ImageFont.truetype(FONT + "-Bold.ttf", 23)
BODY = ImageFont.truetype(FONT + ".ttf", 18)
SMALL = ImageFont.truetype(FONT + "-Bold.ttf", 14)


def render(path, speed=1):
    replay(path)
    config = json.loads((path / "manifest.json").read_text())
    camera = mj.MjvCamera()
    camera.lookat[:] = [0.105, 0, 0.127]
    camera.distance = 0.475
    camera.azimuth = 110
    camera.elevation = -18
    if config["scenario"] == "tray" and config["profile"] == "mobile":
        camera.lookat[:] = [0.146, 0, 0.116]
        camera.distance = 0.64
        camera.azimuth = 111
        camera.elevation = -23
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
        "960x608",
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
        str(path / ("replay.mp4" if speed == 1 else f"replay-{speed}x.mp4")),
    ]
    with (
        Sim(
            config["profile"], config["seed"], config["scenario"], config.get("geometry", "proxy")
        ) as sim,
        (path / "trajectory.csv").open() as f,
        mj.Renderer(sim.m, 480, 640) as wide,
        mj.Renderer(sim.m, 240, 320) as sensor,
        subprocess.Popen(command, stdin=subprocess.PIPE) as encoder,
    ):
        for i, row in enumerate(csv.DictReader(f)):
            sim.d.ctrl[:] = [float(row[f"command{j}"]) for j in range(sim.m.nu)]
            sim.tick()
            if i % (2 * speed):
                continue
            image = Image.new("RGB", (960, 608), "#0f1e2c")
            wide.update_scene(sim.d, camera=camera)
            image.paste(Image.fromarray(wide.render()), (0, 64))
            for name, y in [("front", 64), ("wrist", 304)]:
                sensor.update_scene(sim.d, camera=name)
                image.paste(Image.fromarray(sensor.render()), (640, y))
            draw = ImageDraw.Draw(image)
            draw.rectangle((638, 64, 641, 544), fill="#0f1e2c")
            draw.rectangle((640, 302, 960, 305), fill="#0f1e2c")
            for label, x, y in [("EVALUATOR", 14, 78), ("FRONT", 656, 78), ("WRIST", 656, 318)]:
                draw.rounded_rectangle((x, y, x + 110, y + 27), 4, fill="#0f1e2c")
                draw.text((x + 55, y + 14), label, font=SMALL, anchor="mm", fill="#e5f1ff")
            label = {"cad": "CAD arm", "full": "CAD mobile"}.get(config.get("geometry"), "proxy")
            draw.text(
                (22, 32),
                f"TidyBot  /  MuJoCo  /  {label}  ·  {speed}×",
                font=TITLE,
                anchor="lm",
                fill="white",
            )
            draw.text(
                (936, 32),
                f"{config['profile']}    /    {config['model']}    /    seed {config['seed']}",
                font=BODY,
                anchor="rm",
                fill="#afc8e4",
            )
            g = sim.grader
            lift = (sim.d.body("item").xpos[2] - g.start[2]) * 1000
            status = (
                ("In tray" if config["scenario"] == "tray" else "In zone")
                if g.in_zone
                else "Released"
                if g.released
                else "Held"
                if g.both
                else "No grasp"
            )
            for x, text in [
                (24, f"Time   {i * 0.02:5.2f} s"),
                (236, f"Rise   {max(0, lift):4.1f} mm"),
                (462, f"Hold ≥ 30 mm   {g.hold:4.2f} s"),
                (790, status),
            ]:
                draw.text(
                    (x, 576), text, font=BODY, anchor="lm", fill="#6de4bd" if x == 790 else "white"
                )
            encoder.stdin.write(image.tobytes())
    if encoder.returncode:
        raise SystemExit(encoder.returncode)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--speed", type=int, choices=(1, 2, 3, 4), default=1)
    args = parser.parse_args()
    render(args.path, args.speed)
