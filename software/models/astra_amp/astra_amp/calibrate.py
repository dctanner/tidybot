"""Interactive manual calibration; Astra may only choose a measurement prompt."""

import argparse
import json
import os
import subprocess
from pathlib import Path

import cv2
import numpy as np

from . import bench, grid_sim, target
from . import calibration as cal
from . import kinematics as k
from .session import save
from .subscription import bridge

PROMPTS = {
    "visibility": "Check both grids are flat, well lit and visible in both cameras.",
    "geometry": "Check the seam centering, measured distance and right angle. Retake a bad frame.",
    "focus": "Check focus and exposure. If focus changed, redo lens calibration.",
    "coverage": "Check an unused, independently supported arm pose for joint coverage.",
    "roll": "Check whether you have measured different supported wrist-roll orientations.",
    "validation": "Reserve two new, distinct measurements for validation.",
}


class Coach:
    def __init__(self, live=False):
        self.live = live
        self.log = []
        self.prior = []

    def __call__(self, samples):
        recent = samples[-1]
        state = {
            "count": len(samples),
            "front": recent.front.counts,
            "wrist": recent.wrist.counts,
            "joint_span_rad": np.ptp([a.q for a in samples], axis=0).round(3).tolist(),
        }
        code = "coverage" if len(samples) < 8 else "validation"
        if self.live:
            if len(self.log) >= 20:
                raise ValueError("coach call limit")
            req = {
                "brief": "You are Astra assisting a human with a disarmed fixed arm. Select exactly one next_check from the allowed list. Only measurement quality; never command motion. Require three markers per panel, eight varied poses plus two validation poses. Span goals for joints 1-4: .22, .28, .20, .55 radians. "
                + json.dumps(PROMPTS),
                "images": [],
                "state": json.dumps(state),
                "prior": self.prior,
                "tools": [
                    {
                        "name": "next_check",
                        "description": "Choose the next calibration check.",
                        "parameters": {
                            "type": "object",
                            "properties": {"code": {"type": "string", "enum": list(PROMPTS)}},
                            "additionalProperties": False,
                            "required": ["code"],
                        },
                    }
                ],
            }
            response = bridge(req, 25)
            call = response.get("call", {})
            code = call.get("arguments", {}).get("code")
            if (
                call.get("name") != "next_check"
                or code not in PROMPTS
                or not call.get("id")
                or any(p["call"]["id"] == call["id"] for p in self.prior)
            ):
                raise ValueError("Astra coach unavailable or invalid response")
            self.prior.append(
                {
                    "state": req["state"],
                    "call": call,
                    "result": {"shown": code},
                    "usage": response["usage"],
                }
            )
        self.log.append({"state": state, "check": code})
        print(("Astra" if self.live else "Local") + ": " + PROMPTS[code], flush=True)


def config(path):
    cfg = json.loads(path.read_text())
    if (
        not all(type(cfg.get(k)) in (int, float) for k in ("seam_m", "scale_mm"))
        or not 0.22 <= cfg["seam_m"] <= 0.40
        or not 99.5 <= cfg["scale_mm"] <= 100.5
        or not cfg.get("square_checked") is True
    ):
        raise ValueError("measure seam and 100 mm scale; verify a right angle first")
    return cfg


def read_capture(path, cfg, stage):
    with np.load(path, allow_pickle=False) as a:
        if a["identity"].item() != bench.binding(cfg, stage) or a["mode"].item() != stage:
            raise ValueError("mixed device or capture binding")
        if stage in ("front", "wrist"):
            d = target.detect(a[stage])
            if d.counts["floor"] < 8:
                raise ValueError("need eight floor-sheet markers in view")
            return d
        f, w = target.detect(a["front"]), target.detect(a["wrist"])
        if min(*f.counts.values(), *w.counts.values()) < 3:
            raise ValueError(f"need both faces: front {f.counts}, wrist {w.counts}")
        return cal.Sample(tuple(a["q"]), f, w, a["depth"])


def load_stage(folder, cfg, stage):
    return [
        read_capture(file, cfg, stage) for file in sorted((folder / stage).glob("*/sample.npz"))
    ]


def wizard(folder, cfg, stage, coach):
    settings = config(cfg)
    samples = load_stage(folder, settings, stage)
    root = folder / stage
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    print(
        "No motion. Support the arm. Confirm torque OFF. Local RGB-D and wrist frames will be saved."
    )
    if stage == "pose":
        print(
            "Both panels fixed at 90 degrees. Use 10+ diverse, stable, independently supported poses. Final two are validation only."
        )
    else:
        print(
            "Show just the flat FLOOR sheet to the "
            + stage
            + " lens. Collect 12+ views at different angles, distances and positions."
        )
    for _ in range(50):
        action = input(f"{len(samples)} accepted. Type capture, finish or quit: ").strip()
        if action == "quit":
            return
        if action == "finish":
            if stage != "pose":
                lens, rms = cal.intrinsics(samples)
                print("Intrinsic RMS, pixels:", rms)
                save(root / "lens.json", lens.record())
            else:
                solve(folder, settings)
            return
        if action != "capture":
            continue
        if config(cfg) != settings:
            raise ValueError("configuration changed during session")
        i = (
            max([int(p.name) for p in root.iterdir() if p.is_dir() and p.name.isdigit()], default=0)
            + 1
        )
        path = bench.snapshot(cfg, root / f"{i:04d}", stage)
        try:
            sample = read_capture(path, settings, stage)
            if (
                stage == "pose"
                and samples
                and min(np.linalg.norm(np.subtract(s.q[:4], sample.q[:4])) for s in samples) < 0.05
            ):
                raise ValueError("duplicate pose")
        except ValueError as exc:
            path.rename(path.with_name("rejected.npz"))
            print("Rejected:", exc)
            continue
        samples.append(sample)
        if stage == "pose":
            print("Visible tags:", sample.front.counts, sample.wrist.counts)
            with np.load(path, allow_pickle=False) as record:
                timing = record["timing"]
                print(
                    f"Paired receipt FPS {1 / np.mean(np.diff(timing[:, 2])):.1f}; p95 RGB-D device skew {np.percentile(abs(timing[:, 4] - timing[:, 3]), 95) / 1000:.1f} ms; wrist receipt lag {np.percentile(timing[:, 2] - timing[:, 1], 95) * 1000:.1f} ms"
                )
            coach(samples)
            save(root / "guidance.json", coach.log)
        else:
            print("Visible floor tags:", sample.counts["floor"])


def solve(folder, cfg):
    front, _ = cal.intrinsics(load_stage(folder, cfg, "front"))
    wrist, _ = cal.intrinsics(load_stage(folder, cfg, "wrist"))
    record = cal.fit(
        load_stage(folder, cfg, "pose"), front, wrist, cfg["seam_m"], cfg, cfg["jaw_samples"]
    )
    # Versioned candidate, never applied to a motion path.
    output = folder / ("candidate-" + record["sha256"][:12] + ".json")
    save(output, record)
    print(output, record["validation_p95"])


def overlay(cfg, record, frame, out):
    # Offline check of a subsequently captured arm pose, never send images.
    from .twin import render

    sample = read_capture(frame, cfg, "pose")
    q, F, W = cal.checked_transforms(record, cfg, sample.q)
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    predicted = render(record, cfg, sample.q)
    with np.load(frame, allow_pickle=False) as data:
        for name, T, d in [("front", F, sample.front), ("wrist", W, sample.wrist)]:
            lens = cal.Lens.load(record[name])
            if d.shape != lens.size[::-1]:
                raise ValueError("stream profile changed")
            im = data[name]
            uv = lens.project(T, d.xyz(record["seam_m"]))
            err = cal.p95(np.linalg.norm(uv - d.uv, axis=1))
            for p in uv:
                cv2.circle(im, tuple(p.round().astype(int)), 3, (0, 255, 0), 1)
            for key, color in [("fixed", (255, 255, 0)), ("moving", (0, 255, 255))]:
                p = lens.project(T, [k.jaws(q)[key][:3]])[0]
                cv2.drawMarker(im, tuple(p.round().astype(int)), color, markerSize=22, thickness=2)
            cv2.imwrite(str(out / (name + ".png")), im)
            cv2.imwrite(str(out / (name + "-twin.png")), predicted[name])
            print(name, "p95 px", err)
            if not err <= 2.5:
                raise ValueError("reprojection drift")


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["board", "demo", "ticks", "guide", "solve", "check"])
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--config", type=Path)
    p.add_argument("--stage", choices=["front", "wrist", "pose"])
    p.add_argument("--coach", choices=["local", "subscription"], default="local")
    p.add_argument("--candidate", type=Path)
    args = p.parse_args()
    out = args.out
    coach = Coach(args.coach == "subscription")
    try:
        if args.action == "board":
            if out.exists():
                raise ValueError("choose a new output path")
            print(target.print_pdf(out))
        elif args.action == "demo":
            result = grid_sim.demo(out, coach)
            save(out / "sim-profile.json", result)
            save(out / "guidance.json", coach.log)
            print(result["poses"], "poses;", result["validation_p95"])
        elif not args.config:
            p.error("--config required for USB data")
        elif args.action == "ticks":
            ticks = json.loads(bench.snapshot(args.config, out, "ticks").read_text())
            print("IDs 1-5, raw ticks:", ticks)
            cfg = json.loads(args.config.read_text())
            if all(isinstance(n, int) for n in cfg.get("zero_ticks", [None])):
                print("Nominal joint radians:", bench.angles(cfg, ticks).tolist())
        elif args.action == "guide" and args.stage:
            wizard(out, args.config, args.stage, coach)
        elif args.action == "solve":
            solve(out, config(args.config))
        elif args.action == "check" and args.candidate:
            cfg = config(args.config)
            record = json.loads(args.candidate.read_text())
            if cal.fingerprint(cfg) != record["device_hash"]:
                raise ValueError("wrong device binding")
            frame = bench.snapshot(args.config, out, "pose")
            overlay(cfg, record, frame, out / "overlays")
        else:
            p.error("provide --stage for guide or --candidate for check")
    except (
        ValueError,
        KeyError,
        TypeError,
        OSError,
        subprocess.SubprocessError,
        RuntimeError,
        cv2.error,
    ) as exc:
        p.error(str(exc))
