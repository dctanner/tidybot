"""Audit all ten saved development trials (does not contact a model)."""

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from astra_amp.cad import fingerprint
from astra_amp.kinematics import fk
from astra_amp.replay import replay
from astra_amp.session import digest


def load(path):
    return json.loads(path.read_text())


def audit(folder):
    card = load(folder / "scorecard.json")
    if card["planned"] != 10 or [r["seed"] for r in card["rows"]] != list(range(10)):
        raise ValueError("incomplete campaign")
    package = Path(__file__).resolve().parents[1]
    ages = []
    lag = []
    torques = []
    trials = []
    latency = []
    rejections = Counter()
    versions = set()
    for row in card["rows"]:
        path = folder / str(row["seed"])
        manifest = load(path / "manifest.json")
        versions.add(
            tuple(
                manifest.get(key)
                for key in (
                    "prompt",
                    "model",
                    "transport",
                    "calibration",
                    "cad_hash",
                    "bridge",
                    "seconds",
                )
            )
        )
        if len(versions) != 1:
            raise ValueError("mixed versions or prompts")
        if manifest.get("geometry") == "cad" and fingerprint() != manifest["cad_hash"]:
            raise ValueError("hardware export changed")
        if manifest.get("transport") == "chatgpt-subscription" and manifest.get("bridge") != digest(
            (package / "astra_amp/subscription.mjs").read_bytes()
        ):
            raise ValueError("subscription bridge changed")
        if manifest["lockfile"] != digest((package / "uv.lock").read_bytes()) or manifest[
            "code"
        ] != {p.name: digest(p.read_bytes()) for p in (package / "astra_amp").glob("*.py")}:
            raise ValueError("package changed")
        ev = load(path / "evaluator.json")
        replay_error = None
        try:
            replayed = replay(path)
        except ValueError as exc:
            # Retain failed trials in the denominator even if their terminal
            # stop frame cannot be reconstructed. Never exempt a scored pass.
            if row["success"] or str(exc) != "trajectory_mismatch":
                raise
            replay_error = str(exc)
            replayed = None
        if (
            (row["success"] and not replayed["physical_events"]["success"])
            or row != load(path / "summary.json")
            or row["success"] != ev["verdict"]["success"]
        ):
            raise ValueError("result mismatch")
        for request in load(path / "tools.json"):
            if "latency" in request:
                latency.append(request["latency"])
            rejected = request.get("result", {}).get("rejected")
            if rejected:
                rejections[rejected.split(":")[0]] += 1
        measurements = [load(file) for file in sorted(path.glob("*-measurement.json"))]
        ages.extend(m["age_s"] for m in measurements)
        observed = measurements[0]["objects"][0]
        trajectory = np.loadtxt(path / "trajectory.csv", skiprows=1, delimiter=",", ndmin=2)
        lag.extend(np.max(abs(trajectory[:, 1:5] - trajectory[:, 6:10]), axis=1))
        torques.extend(abs(trajectory[:, 11:16]))
        x, y, _ = ev["initial"]
        # First contact approach: use the measured pose just before the first close.
        closures = np.flatnonzero(trajectory[:, 5] < 0.198)
        contact = fk(trajectory[closures[0], 6:11]) if len(closures) else None
        trials.append(
            {
                "seed": row["seed"],
                "x_mm": x * 1000,
                "y_mm": y * 1000,
                "depth_x_error_mm": abs(observed["low"][0] + 0.015 - x) * 1000,
                "depth_y_error_mm": abs((observed["low"][1] + observed["high"][1]) / 2 - y) * 1000,
                "contact_error_mm": abs(contact.y - y) * 1000 if contact else None,
                "landing_y_error_mm": abs(ev["final"][1]) * 1000 if row["in_zone"] else None,
                "max_replay_error": replayed["max_joint_error"] if replayed else None,
                "replay_failure": replay_error,
                "rise_mm": row["peak_rise_m"] * 1000,
                "hold_s": row["hold_s"],
                "reason": row["reason"],
                "rejected": row["rejected"],
                "attempts": row["attempts"],
                "success": row["success"],
            }
        )
    return {
        "trials": trials,
        "planned": card["planned"],
        "first_attempt": sum(r["first_attempt"] for r in card["rows"]),
        "success": sum(r["success"] for r in card["rows"]),
        "failed_safety": sum(bool(r["forbidden"] or r["unstable"]) for r in card["rows"]),
        "missed_ticks": sum(r["missed"] for r in card["rows"]),
        "elapsed_s": sum(r["elapsed_s"] for r in card["rows"]),
        "rejections": rejections,
        "turns": sum(r["turns"] for r in card["rows"]),
        "latency_s_p50_p95": np.percentile(latency, [50, 95]).tolist() if latency else [],
        "tokens_in_out": [
            sum(pair[i] for r in card["rows"] for pair in r["tokens"]) for i in (0, 1)
        ],
        "p95": {
            key: np.percentile([t[key] for t in trials if t[key] is not None], 95)
            for key in (
                "depth_x_error_mm",
                "depth_y_error_mm",
                "contact_error_mm",
                "landing_y_error_mm",
            )
            if any(t[key] is not None for t in trials)
        },
        "age_ms_p50_p95_max": (np.percentile(ages, [50, 95, 100]) * 1000).tolist(),
        "lag_rad_p50_p95_max": np.percentile(lag, [50, 95, 100]).tolist(),
        "max_torque_Nm": np.max(torques, axis=0).tolist(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    print(json.dumps(audit(parser.parse_args().folder), indent=2))
