"""Use Studio's existing bounded, read-only sample validation without importing MuJoCo."""

import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "models/astra_amp/astra_amp")
)
import telemetry


def status(feed, runtime):
    # Never mix asynchronous previews with a calibrated/arm observation.
    result = telemetry.state(feed)
    if result["state"] not in ("idle", "stale"):
        return result
    images = {}
    stamps = []
    for view in ("front", "wrist"):
        sample = telemetry.state(runtime / ("tidybot-" + view) / "preview.json")
        if sample["state"] != "live" or sample["age"] > 0.8 or not sample.get(view):
            continue
        stamps.append(sample["timestamp"])
        images[view] = sample[view]
        if view == "front" and sample.get("depth"):
            images["depth"] = sample["depth"]
    if not stamps:
        return result
    # Use the oldest included capture for expiry; refresh on either camera.
    return dict(
        host=result["host"],
        version=1,
        state="live",
        timestamp=min(stamps),
        age=round(max(0, time.time() - min(stamps)), 3),
        seq=int(max(stamps) * 1e6),
        **images,
    )


if __name__ == "__main__":
    print(
        json.dumps(
            status(
                telemetry.STATE_DIR / "robot.json", Path("/run/user") / str(os.getuid())
            ),
            allow_nan=False,
        )
    )
