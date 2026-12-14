"""Evaluator fixtures for the instrumented, single-target retention lane."""

import math
from dataclasses import replace

import numpy as np

NAMES = ("block", "car", "ball", "ring", "brick", "duck")


def fixture(shape, seed):
    if shape not in NAMES:
        raise ValueError("unknown grasp fixture")
    rng = np.random.default_rng(71000 + seed)
    x, y, yaw = rng.uniform(0.175, 0.201), rng.uniform(-0.003, 0.003), rng.uniform(-0.27, 0.27)
    scale = rng.uniform(0.97, 1.03)
    parts = []

    def geom(kind, size, pos=(0, 0, 0), angle=0, color=".98 .33 .06"):
        def values(mm):
            return " ".join(f"{n * 0.001 * scale:.7f}" for n in mm)

        parts.append(
            f'<geom name="item_{len(parts)}" type="{kind}" pos="{values(pos)}" size="{values(size)}" euler="0 0 {angle}" density="850" rgba="{color} 1"/>'
        )

    if shape == "block":
        geom("box", (15, 15, 15))
    elif shape == "ball":
        geom("sphere", (15,))
    elif shape == "brick":
        geom("box", (14, 21, 12))
        for i in (-7, 7):
            for j in (-14, 0, 14):
                geom("cylinder", (3, 1.5), (i, j, 13.5))
    elif shape == "car":
        geom("box", (14, 20, 8), (0, 0, -2))
        geom("box", (11, 11, 4), (0, 0, 10))
        for i in (-12, 12):
            for j in (-13, 13):
                geom("sphere", (6,), (i, j, -9), color=".12 .14 .18")
    elif shape == "duck":
        geom("ellipsoid", (15, 19, 12), (0, 0, -2))
        # Flat foot on the toy: the rounded belly alone rolls continuously
        # under the off-axis head mass. Still a free body with no anchors.
        geom("cylinder", (9, 1.8), (0, 1, -13.25))
        geom("sphere", (8,), (0, 9, 10))
        geom("box", (5, 4, 2), (0, 17, 10), color=".95 .7 .09")
    else:
        # Independently colliding segments preserve the central hole.
        for j in range(16):
            a = 2 * math.pi * j / 16
            geom("box", (4, 2.65, 11), (12 * math.cos(a), 12 * math.sin(a), 0), a)
    side = (-1) ** seed
    return f'''<body name="item" pos="{x} {y} .018" euler="0 0 {yaw}"><freejoint/>{"".join(parts)}</body>
    <geom name="neighbor" pos="{x + 0.012} {side * 0.066} .018" size=".014 .014 .018" rgba=".1 .35 .72 1"/>
    <geom name="wall" pos=".26 {-side * 0.15} .045" size=".126 .006 .045" rgba=".7 .7 .7 1"/>'''


def lane(objects):
    # Only the designated central test lane is eligible. Never infer a toy
    # category from this convention in a household scene.
    candidates = [o for o in objects if abs((o.low[1] + o.high[1]) / 2) < 0.025]
    if len(candidates) != 1:
        raise ValueError("ambiguous_target")
    ordered = candidates + sorted(
        (o for o in objects if o.id != candidates[0].id), key=lambda x: x.low[1]
    )
    return tuple(replace(o, id=i) for i, o in enumerate(ordered, 1))
