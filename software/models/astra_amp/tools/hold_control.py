"""Evaluator-only physical control: start seated, raise, translate and hold.

No provider, program API or policy. Accelerated component test, never a scorecard.
Uses a free cube and contact dynamics, not an attachment constraint.
"""

import argparse
import json
import math

import numpy as np

from astra_amp import kinematics as k
from astra_amp.grade import PLACEMENTS
from astra_amp.model import ZONE
from astra_amp.sim import Sim, mj


def pose(x, z):
    result = k.ik(x, z, math.pi / 2, 0)
    if not result.feasible:
        raise ValueError(result.reason)
    return result.q


def move(sim, goal, ticks):
    start = sim.d.ctrl[:4].copy()
    for t in np.linspace(0, 1, ticks):
        sim.d.ctrl[:4] = start + (goal - start) * t * t * (3 - 2 * t)
        sim.tick()
        if sim.fault:
            return


def control(geometry, seed):
    with Sim(seed=seed, geometry=geometry) as sim:
        # Initialize only the joints before the control. The cube has already
        # settled on the floor. Never write its pose, forces or velocity.
        x = sim.grader.start[0] - 0.015
        initial = pose(x, 0.017)
        sim.d.qpos[sim.arm] = [*initial, k.SEAT]
        sim.d.ctrl[:5] = [*initial, k.angle(0.022)]
        mj.mj_forward(sim.m, sim.d)
        move(sim, initial, 20)
        seated = sim.grader.both
        move(sim, pose(x, 0.061), 60)
        move(sim, pose(ZONE[0] - 0.015, 0.052), 75)
        for _ in range(25):
            sim.tick()
        at_start = sim.d.body("item").xpos.copy()
        ten = None
        for i in range(1000):
            sim.tick()
            if i == 499:
                ten = sim.d.body("item").xpos.copy()
        at_end = sim.d.body("item").xpos.copy()
        g = sim.grader
        good = seated and g.both and g.airborne and not g.dropped and g.hold >= 20 and not sim.fault
        return {
            "geometry": geometry,
            "seed": seed,
            "seated": seated,
            "retained": good,
            "fault": sim.fault,
            "mass_g": 1000 * sim.m.body("item").mass[0],
            "friction": sim.m.geom("fixed_pad").friction[0],
            "slip_10s_mm": 1000 * (at_start[2] - ten[2]),
            "slip_20s_mm": 1000 * (at_start[2] - at_end[2]),
            "lateral_drift_mm": 1000 * (at_end[1] - at_start[1]),
            "peak_jaw_torque_Nm": max(abs(frame[-1]) for frame in sim.trace),
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, choices=range(len(PLACEMENTS)))
    args = parser.parse_args()
    seeds = range(len(PLACEMENTS)) if args.seed is None else [args.seed]
    print(
        json.dumps(
            [control(geometry, seed) for seed in seeds for geometry in ("proxy", "cad")], indent=2
        )
    )
