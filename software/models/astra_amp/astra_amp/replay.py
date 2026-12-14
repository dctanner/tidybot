"""Offline deterministic countercheck of the recorded simulation, never program replay."""

import csv
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np

from .session import digest
from .sim import Sim, mj


def replay(path):
    path = Path(path)
    config = json.loads((path / "manifest.json").read_text())
    if config["backend"] != "sim" or config["mujoco"] != mj.__version__:
        raise ValueError("replay_version")
    error = 0.0
    with Sim(
        config["profile"], config["seed"], config["scenario"], config.get("geometry", "proxy")
    ) as sim:
        if digest(sim.description.encode()) != config["robot"]:
            raise ValueError("robot_or_fixture_changed")
        with (path / "trajectory.csv").open() as f:
            for row in csv.DictReader(f):
                ctrl = [float(row[f"command{i}"]) for i in range(sim.m.nu)]
                if not np.isfinite(ctrl).all():
                    raise ValueError("bad_recording")
                sim.d.ctrl[:] = ctrl
                sim.tick()
                error = max(error, *[abs(sim.q[i] - float(row[f"q{i}"])) for i in range(5)])
        if not sim.trace or error > 1e-6:
            raise ValueError("trajectory_mismatch")
        return {"max_joint_error": error, "physical_events": asdict(sim.grader.report())}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    print(json.dumps(replay(parser.parse_args().path)))
