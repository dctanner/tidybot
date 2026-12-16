"""Export bed-oriented STEP files and write the manifest.

    PYTHONPATH=tools .venv-cad/bin/python tools/release_step.py
    PYTHONPATH=tools .venv-cad/bin/python tools/release_step.py --parts body_shell chassis

Without --parts nothing is exported: every part built from source must match
its existing STEP file, and the manifest is rewritten with current hashes. A
part whose geometry changed must be named in --parts. A valid, bed-fitting
solid is not a print approval; run check_step.py and the validators next.
"""
import argparse
import hashlib
import json
from pathlib import Path

import build123d as b
import numpy as np

from datums import P2R
from cad_common import xf
from cad_vendor import load_source
from cad_wheels import PRINTABLE_IDS as WHEEL_IDS, WHEEL_RADIUS, WHEEL_CENTER_X, GROUND_Z, VENDOR_PROVENANCE
from cad_front_panel import FRONT_ID, face_down_rotation
from cad_shell import envelopes, build_shell_parts
from cad_custom import build_parts
from cad_wrist import build_wrist_mount
from params import AXLE_Z

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "cad/step"
MANIFEST = ROOT / "cad/generated/step-manifest.json"
REVISION = "tidybot-v1-ddsm210"
WRIST_MOUNT = "wrist_camera_mount"
CHALK = {"body_shell", FRONT_ID, "chassis"}
RX90 = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])
RXM90 = RX90.T
RY90 = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]])
RYM90 = RY90.T
# Bed orientations of the analytic copies of the official SO-101 parts. The
# print deliverables for these are the unchanged official STL files.
STOCK_ROTATIONS = {
    "Motor_holder_SO101_Wrist": RY90,
    "Upper_arm_SO101": RX90,
    "Under_arm_SO101": RXM90,
    "Wrist_Roll_Pitch_SO101": RY90,
    "Wrist_Roll_Follower_SO101": RYM90,
    "Moving_Jaw_SO101": np.array([[0, 0, 1],
        [.105371376262488, .994432940456293, 0],
        [-.994432940456293, .105371376262488, 0]]),
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bounds(shape):
    bb = shape.bounding_box()
    return np.array([list(bb.min), list(bb.max)])


def rotation(name):
    if name.startswith('pcb_clip_'):
        return RYM90
    if name == 'battery_stop':
        return RXM90
    if name == 'battery_hatch':
        return np.array([[1,0,0],[0,0,-1],[0,1,0]])  # exterior face down
    if name in STOCK_ROTATIONS:
        return STOCK_ROTATIONS[name]
    if name == FRONT_ID:
        return face_down_rotation()
    if name in WHEEL_IDS:
        return RYM90 if name.endswith("right") else RY90  # inboard face down, stops up
    if name == "body_shell":
        return np.linalg.inv(P2R())[:3, :3]
    if name == "caster_mount":   # top face down
        return np.diag([1, -1, -1])
    return np.eye(3)


def orient(name, shape):
    transform = np.eye(4)
    transform[:3, :3] = rotation(name)
    lo, hi = bounds(xf(shape, transform))
    transform[:3, 3] = [90 - (lo[0] + hi[0]) / 2, 90 - (lo[1] + hi[1]) / 2, -lo[2]]
    return xf(shape, transform), transform


def placement_ok(shape):
    lo, hi = bounds(shape)
    return bool(abs(lo[2]) < 1e-3 and hi[2] <= 175.001
                and np.all(lo[:2] >= 4.999) and np.all(hi[:2] <= 175.001)
                and np.allclose((lo[:2] + hi[:2]) / 2, [90, 90], atol=1e-3))


def build_all():
    parts = build_parts(envelopes)
    parts.update(build_shell_parts())
    from cad_hatch import build_door
    parts['battery_hatch']=build_door()
    parts[WRIST_MOUNT] = build_wrist_mount()
    parts.update({name: load_source(name) for name in STOCK_ROTATIONS})
    return parts


def part_path(name):
    if not name.replace("_", "").replace("-", "").isalnum():
        raise ValueError(f"Unsafe part name: {name}")
    return OUT / ("so101" if name in STOCK_ROTATIONS else "") / f"{name}.step"


def manifest_part_path(entry):
    """Reject traversal, unexpected names and symlink escapes."""
    expected = part_path(entry["id"])
    path = ROOT / entry["file"]
    if Path(entry["file"]).is_absolute() or path != expected or path.resolve() != expected.absolute():
        raise ValueError(f"Unsafe/unexpected manifest path: {entry['file']}")
    return path


def integrated_volume(shape):
    """Adaptive quadrature for curved, trimmed surfaces in a STEP round trip."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    props = GProp_GProps()
    error = BRepGProp.VolumeProperties_s(shape.wrapped, props, 1e-9)
    if not 0 <= error < 1e-6:
        raise ValueError(f"Volume integration did not converge: {error}")
    return props.Mass()


def same_geometry(candidate, actual, exact=True):
    """Does a solid built from source match the STEP file on disk?

    Bounds and volume always. For our own solids, also the Boolean symmetric
    difference. OCCT cannot always Boolean a solid against its own STEP round
    trip (the shoulder insert, with its vendor spline faces, is one); when the
    Boolean is implausible the check falls back to surface area and centre of
    mass, which is weaker and is reported.
    """
    if not np.allclose(bounds(candidate), bounds(actual), atol=.01, rtol=0):
        return False
    # Vendor spline solids shift by up to ~1e-5 of their volume in a STEP round trip.
    # Fixed-order integration of spline trims can change with the STEP
    # parametrisation. Compare both solids at the same precision; keep
    # the original tolerance and independent Boolean difference below.
    measure = integrated_volume if exact else lambda shape: shape.volume
    if not np.isclose(measure(candidate), measure(actual), rtol=1e-6 if exact else 1e-4, atol=1e-4):
        return False
    if not exact:   # vendor solids: bounds and volume only
        return True
    def volume(s):
        return sum(x.volume for x in s) if isinstance(s, b.ShapeList) else s.volume
    difference = volume(candidate - actual) + volume(actual - candidate)
    if difference <= max(.02, actual.volume * 2e-4):
        return True
    if difference < actual.volume:      # a real, measurable difference
        return False
    print("   note: Boolean comparison unusable for this solid; compared area and centre of mass instead", flush=True)
    return bool(abs(candidate.area - actual.area) < .05 and
                (candidate.center() - actual.center()).length < 1e-4)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--parts", nargs="+", default=[], help="Parts to (re-)export")
    args = parser.parse_args()
    parts = build_all()
    if set(args.parts) - set(parts):
        parser.error(f"Unknown parts: {sorted(set(args.parts) - set(parts))}")
    entries, exported = [], []
    for name, shape in parts.items():
        if not shape.is_valid or len(shape.solids()) != 1 or shape.volume <= 0:
            raise ValueError(f"{name}: invalid/disconnected geometry")
        stock = name in STOCK_ROTATIONS
        oriented, transform = orient(name, shape)
        if not placement_ok(oriented):
            raise ValueError(f"{name}: bed placement failed")
        target = part_path(name)
        if name in args.parts or not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            oriented.label = name
            b.export_step(oriented, target)
            exported.append(name)
        actual = b.import_step(target)
        if not actual.is_valid or len(actual.solids()) != 1 or not placement_ok(actual):
            raise ValueError(f"{name}: STEP file is not one valid bed-placed solid")
        if not same_geometry(oriented, actual, exact=not stock):
            raise ValueError(f"{name}: source geometry differs from {target.relative_to(ROOT)}; pass --parts {name}")
        lo, hi = bounds(actual)
        entries.append(dict(
            id=name, file=str(target.relative_to(ROOT)), sha256=sha(target), qty=1,
            material="pla" if stock else "petg",
            material_label="PLA+, chalk" if stock else "PETG, chalk" if name in CHALK else "PETG, graphite",
            bounds_mm=[lo.tolist(), hi.tolist()], bed_extents_xyz_mm=(hi - lo).tolist(),
            min_xy_margin_mm=float(min(*lo[:2], *(180 - hi[:2]))),
            volume_mm3=actual.volume, bed_from_source=transform.tolist(),
            source_frame="vendor_individual" if stock else "wrist_mount" if name == WRIST_MOUNT else "robot"))
        print(name, "exported" if name in exported else "matches file", np.round(hi - lo, 3).tolist(), flush=True)
    stale = {p.name for p in OUT.rglob("*.step")} - {Path(e["file"]).name for e in entries}
    if stale:
        raise ValueError(f"STEP files not in the inventory: {sorted(stale)}")
    sources = sorted((ROOT / "tools").glob("cad_*.py")) + [ROOT / "tools" / n for n in ("datums.py", "params.py", "release_step.py")]
    manifest = {
        "format": "STEP", "units": "mm", "printer": "bambu_a1_mini",
        "bed_mm": [180, 180, 180], "up": [0, 0, 1], "part_limit_mm": [170, 170, 175],
        "design_revision": REVISION,
        "scope": "One centred part per bed, in its print orientation; not a combined plate. Supports and slicer settings are not embedded.",
        "print_readiness": "NOT_CERTIFIED: inspect the print-check findings and slice before printing.",
        "stock_note": "Files under cad/step/so101 are analytic copies of the official SO-101 parts for assembly checks; print the official STL files in cad/print/so101.",
        "purchased_wheels": {"product": "Waveshare DDSM210 (2025 drawing)", "radius_mm": WHEEL_RADIUS, "track_mm": 2 * WHEEL_CENTER_X,
                             "axle_z_mm": AXLE_Z, "ground_z_mm": GROUND_Z, "caster_spacers_mm": 0,
                             "provenance": str(VENDOR_PROVENANCE.relative_to(ROOT))},
        "selected_wrist_mount": {"id": WRIST_MOUNT, "selection": "cad/wrist-camera-selection.json"},
        "parts": entries,
        "generator_sources_sha256": {str(p.relative_to(ROOT)): sha(p) for p in sources},
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Inventory: {len(entries)} STEP parts; exported {len(exported)}: {exported}")


if __name__ == "__main__":
    main()
