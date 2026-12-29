"""Use Studio's existing bounded, read-only sample validation without importing MuJoCo."""

import json
import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "models/astra_amp/astra_amp")
)
import telemetry

print(json.dumps(telemetry.state(telemetry.STATE_DIR / "robot.json"), allow_nan=False))
