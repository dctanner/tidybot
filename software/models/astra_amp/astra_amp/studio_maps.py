"""Read-only navigation artifact browser and dry-run planner. No simulator submission."""

import json
import re
import time
from urllib.parse import parse_qs

import numpy as np

from .navigation import load_map
from .playroom import LAYOUTS, validate_mission
from .studio_data import load


def read_status(file):
    info = load(file)
    if info.get("status") == "running" and time.time() - file.stat().st_mtime > 5:
        info["status"] = "interrupted"
    return info


def catalog(root):
    maps = []
    runs = []
    for f in root.glob("*/navigation.json"):
        try:
            if f.resolve() != f or not re.fullmatch("[a-zA-Z0-9_-]{1,96}", f.parent.name):
                continue
            info = read_status(f)
            if (
                info.get("schema") != 1
                or info.get("layout") not in LAYOUTS
                or not info.get("map_id")
            ):
                continue
            entry = {
                "name": f.parent.name,
                "id": info["map_id"],
                "date": f.stat().st_mtime,
                "layout": info["layout"],
                "status": info["status"],
            }
            if info["status"] == "mapped" and (f.parent / "map.json").is_file():
                maps.append(entry)
            elif info.get("goals"):
                runs.append(entry)
        except (OSError, ValueError, TypeError, AttributeError, KeyError):
            continue
    return {
        "maps": sorted(maps, key=lambda r: r["date"], reverse=True),
        "runs": sorted(runs, key=lambda r: r["date"], reverse=True),
    }


def read(root, name, query):
    if not re.fullmatch("[a-zA-Z0-9_-]{1,96}", name) or (root / name).resolve() != root / name:
        raise ValueError("unknown map")
    folder = root / name
    info = read_status(folder / "navigation.json")
    if info.get("schema") != 1 or info.get("layout") not in LAYOUTS:
        raise ValueError("bad artifact")
    fields = (
        "status",
        "layout",
        "map_id",
        "bounds",
        "goals",
        "goal_errors_m",
        "segments",
        "plans",
        "trace",
        "observed_rows",
        "max_error_m",
        "min_body_margin_m",
        "duration_s",
        "encoder_only_max_error_m",
    )
    if info["status"] != "mapped":
        return {k: info.get(k) for k in fields}
    saved = load(folder / "map.json")
    if saved["id"] != info["map_id"]:
        raise ValueError("map_id")
    if query:
        if len(query) > 4096:
            raise ValueError("mission too large")
        request = json.loads(parse_qs(query, max_num_fields=1)["preview"][0])
        try:
            bounds, goals = validate_mission(saved, request)
        except ValueError as exc:
            return {"error": str(exc)}
        grid, _ = load_map(saved)
        path = [np.zeros(2)]
        for goal in goals:
            path.extend(grid.plan(path[-1], goal, bounds))
        return {"points": [pt.tolist() for pt in path]}
    load_map(saved)
    return {
        **{k: v for k, v in saved.items() if k != "reference"},
        "bounds": info["bounds"],
        "layout": info["layout"],
    }
