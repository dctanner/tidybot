"""Run headless MuJoCo navigation acceptance cases. Does not open hardware or call a provider."""

import argparse
import json
import multiprocessing
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from astra_amp.playroom import DEFAULT_BOX, DEFAULT_GOAL, experiment, mission
from astra_amp.session import save

SURVEYS = {
    name: ("open" if name == "noisy" else name, None if name != "noisy" else "noise")
    for name in ("studio", "open", "chairs", "noisy")
}
ORIGIN = (0.0, 0.0)
ROUTES = {
    "detour": ("studio", DEFAULT_BOX, [DEFAULT_GOAL, ORIGIN], None, "arrived"),
    "furniture": ("chairs", DEFAULT_BOX, [DEFAULT_GOAL, ORIGIN], None, "arrived"),
    "loop": (
        "open",
        (-0.94, -1.16, 1.82, 1.18),
        [(0.83, 0.69), (-0.36, 0.26), (-0.45, -0.70), ORIGIN],
        None,
        "arrived",
    ),
    "edge": ("open", (-0.41, -0.65, 1.36, 0.41), [(1.0, 0.0), ORIGIN], None, "arrived"),
    "moved": ("open", (-0.65, -0.95, 1.68, 0.99), [(1.3, 0), ORIGIN], "moved", "arrived"),
    "noise": ("noisy", (-0.80, -1.0, 1.80, 1.16), [(1.3, 0), ORIGIN], "noise", "arrived"),
    "blind": ("open", DEFAULT_BOX, [(1.0, 0.0)], "blind", "depth_lost"),
    "stale": ("open", DEFAULT_BOX, [(1.0, 0.0)], "stale", "stale"),
    "lost": ("open", DEFAULT_BOX, [(1.0, 0.0)], "lost", "encoder_discontinuity"),
    "start": ("studio", (-0.2, -1.0, 1.8, 1.0), [DEFAULT_GOAL], None, "start_outside_bounds"),
    "outside": ("studio", (-0.5, -1.0, 1.2, 0.9), [DEFAULT_GOAL], None, "goal_outside_bounds"),
    "overhang": ("studio", (-0.5, -1.0, 1.4, 0.9), [DEFAULT_GOAL], None, "goal_outside_bounds"),
    "unsafe-second": (
        "studio",
        DEFAULT_BOX,
        [(-0.2, 0.0), (2.0, 0.0)],
        None,
        "goal_outside_bounds",
    ),
    "narrow": ("studio", (-0.5, -0.64, 1.7, 0.5), [(1.3, -0.30)], None, "no_safe_route"),
    "unknown": ("studio", DEFAULT_BOX, [(1.2, 0.35)], None, "unknown_or_blocked_goal"),
    "obstacle": ("studio", DEFAULT_BOX, [(0.60, 0.15)], None, "unknown_or_blocked_goal"),
}


def check(case):
    name, root, prefix, component = case
    path = root / (prefix + "-" + name)
    if name in SURVEYS:
        layout, fault = SURVEYS[name]
        result = experiment(path, layout, fast=component, fault=fault)
        expected = "mapped"
    else:
        survey, box, goals, fault, expected = ROUTES[name]
        saved = json.loads((root / (prefix + "-" + survey) / "map.json").read_text())
        result = experiment(
            path,
            SURVEYS[survey][0],
            saved=saved,
            request=mission(saved, box, goals),
            fault=fault,
            fast=component,
        )
    ok = (
        result["status"] == expected
        and result["stopped"]
        and not result.get("forbidden")
        and not result.get("unstable")
    )
    if result["segments"]:
        ok &= result["physics_checks"] > 0 and result["min_body_margin_m"] >= 0
    if expected == "arrived":
        ok &= len(result["goal_errors_m"]) == len(goals) and all(
            e <= 0.05 for e in result["goal_errors_m"]
        )
    if name == "moved":
        ok &= result["triggered"] and sum(plan["goal"] == 0 for plan in result["plans"]) >= 2
    if name == "detour":
        ok &= len(result["plans"][0]["points"]) >= 3
    if expected not in ("arrived", "mapped"):
        ok &= result["segments"] == (2 if fault else 0)
    fields = (
        "status",
        "segments",
        "duration_s",
        "goal_errors_m",
        "encoder_only_max_error_m",
        "max_error_m",
        "max_yaw_error_deg",
        "min_body_margin_m",
        "physics_checks",
        "missed",
        "stopped",
        "forbidden",
        "unstable",
    )
    return {
        "case": name,
        "pass": bool(ok),
        "expected": expected,
        **{k: result.get(k) for k in fields},
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runs", type=Path, default=Path("../../runs/astra_amp"))
    p.add_argument("--prefix", default="verify-playroom")
    p.add_argument("--jobs", type=int, choices=range(1, 5), default=3)
    p.add_argument("--component", action="store_true")
    args = p.parse_args()
    if not re.fullmatch("[a-zA-Z0-9_-]{1,60}", args.prefix) or any(
        args.runs.glob(args.prefix + "-*")
    ):
        p.error("use a new simple prefix")
    rows = []
    with ProcessPoolExecutor(args.jobs, mp_context=multiprocessing.get_context("spawn")) as workers:
        for group in (SURVEYS, ROUTES):
            for result in workers.map(
                check, [(name, args.runs, args.prefix, args.component) for name in group]
            ):
                print(result["case"], result["pass"], result["status"], flush=True)
                rows.append(result)
                save(
                    args.runs / (args.prefix + "-checks.json"),
                    {
                        "component": args.component,
                        "planned": len(SURVEYS) + len(ROUTES),
                        "passed": sum(r["pass"] for r in rows),
                        "results": rows,
                    },
                )
    return int(not all(r["pass"] for r in rows))


if __name__ == "__main__":
    raise SystemExit(main())
