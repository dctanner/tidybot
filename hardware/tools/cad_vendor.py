"""Hash-pinned, genuine upstream STEP, in original individual-STL frames (mm)."""
import hashlib
import json
from pathlib import Path

from build123d import import_step

ROOT = Path(__file__).resolve().parents[1] / "cad/vendor/so101/step"


def load_source(name):
    record = json.loads((ROOT / "provenance.json").read_text())["sources"][Path(name).stem]
    path = ROOT / Path(record["local_path"]).name
    if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
        raise ValueError(f"Pinned STEP hash mismatch: {name}")
    if record["step_to_source_stl"] != [[1, 0, 0, 0], [0, 1, 0, 0],
                                      [0, 0, 1, 0], [0, 0, 0, 1]]:
        raise ValueError(f"Unexpected source-frame transform: {name}")
    shape = import_step(path)
    if not shape.is_valid or len(shape.solids()) != 1:
        raise ValueError(f"Invalid/disconnected upstream STEP: {name}")
    return shape
