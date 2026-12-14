"""Shared test helpers. CAD tests need .venv-cad; others run anywhere."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
HAS_CAD = importlib.util.find_spec("build123d") is not None
MANIFEST = ROOT / "cad/generated/step-manifest.json"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def manifest():
    return json.loads(MANIFEST.read_text())


def validation(name):
    return json.loads((ROOT / "cad/generated/validation" / f"{name}.json").read_text())


def robot_parts(*names):
    """Exported STEP solids placed back in the robot frame."""
    import build123d as b
    import numpy as np
    from cad_common import xf
    return {p["id"]: xf(b.import_step(ROOT / p["file"]), np.linalg.inv(p["bed_from_source"]))
            for p in manifest()["parts"] if p["id"] in names}
