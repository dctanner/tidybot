"""Shared private Pi records for the first-use guide and controller pairing."""

import hashlib
import json
import socket
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "models/astra_amp"))
from astra_amp import telemetry


def checksum(state):
    return hashlib.sha256(
        json.dumps(state, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def read_record(path, default):
    try:
        with path.open("rb") as f:
            state = json.loads(f.read(telemetry.MAX_FRAME + 1))
    except FileNotFoundError:
        return default
    if not isinstance(state, dict) or state.pop("checksum", None) != checksum(state):
        raise ValueError("Damaged setup record. Keep it for inspection.")
    if state["version"] != 1 or state["robot"] != socket.gethostname():
        raise ValueError("Unknown setup record or different robot.")
    return state
