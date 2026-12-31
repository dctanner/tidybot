"""Use Studio's existing bounded, read-only sample validation without importing MuJoCo."""

import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motor_setup
from setup_guide import preview, report, telemetry


def status(feed, runtime):
    # Never mix asynchronous previews with a calibrated/arm observation.
    result = telemetry.state(feed)
    result["motors"] = motor_setup.report()
    if result["state"] not in ("idle", "stale"):
        return dict(result, calibration=report({}, result["motors"]))
    sources = {}
    images = {}
    stamps = []
    for view in ("front", "wrist"):
        sample = preview(view, runtime)
        if not sample:
            continue
        sources[view] = sample.get("source")
        stamps.append(sample["timestamp"])
        images[view] = sample[view]
        if view == "front" and sample.get("depth"):
            images["depth"] = sample["depth"]
    if not stamps:
        return dict(result, calibration=report({}, result["motors"]))
    # Overlay points travel with the images, never inside the status exposed
    # to either the onboard model or the remote operator.
    calibration = report(sources, result["motors"])
    if dots := calibration.pop("dots", None):
        images["preview_dots"] = dots
    # Use the oldest included capture for expiry; refresh on either camera.
    return dict(
        host=result["host"],
        motors=result["motors"],
        calibration=calibration,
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
