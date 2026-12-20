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


def brace_crown(face, robot_centre):
    """A short cylindrical return over a brace window, never a flat ceiling."""
    import build123d as b
    x, y, z = robot_centre
    if face.geom_type != b.GeomType.CYLINDER:
        return False
    from math import atan
    from params import LIFT_RAISE, HOUSING_Y, LIFT_Y, TOWER_LOCAL_Y
    from cad_shoulder import POCKET_Y
    # The tighter servo pocket changes the length of each cylindrical
    # window crown. Require the exact R1.5 arc through the full wall.
    wall = POCKET_Y[0]-HOUSING_Y[0]
    centre = TOWER_LOCAL_Y - (HOUSING_Y[0]+POCKET_Y[0])/2
    if abs(z-103.527-LIFT_RAISE)<.01 and abs(abs(x)-7.)<.01 and abs(abs(y-LIFT_Y)-centre)<.01:
        return (abs(face.radius-1.5)<1e-5
                and abs(face.axis_of_rotation.direction.Y)>.99999
                and face.bounding_box().size.X<2.26
                and abs(face.bounding_box().size.Y-wall)<.001
                and abs(face.area-wall*3*atan(5.25/4.8))<.001)
    if abs(face.radius-1.6)>1e-5 or not 28<z<86:
        return False
    axis=face.axis_of_rotation.direction
    size=face.bounding_box().size
    return ((abs(axis.X)>.99999 and 17<abs(x)<21 and size.Y<2.85 and face.area<12)
            or (abs(axis.Y)>.99999 and abs(x)<10 and abs(y-LIFT_Y)>13 and size.X<2.85 and face.area<23))


def robot_parts(*names):
    """Exported STEP solids placed back in the robot frame."""
    import build123d as b
    import numpy as np
    from cad_common import xf
    return {p["id"]: xf(b.import_step(ROOT / p["file"]), np.linalg.inv(p["bed_from_source"]))
            for p in manifest()["parts"] if p["id"] in names}
