"""Whole-assembly checks on the exported STEP files.

Reloads every export, checks it is one valid bed-placed solid that tessellates
closed, screens every pair of custom parts for overlap in the robot frame, and
checks the upper arm against the shell, front panel and shoulder insert at
seven shoulder_lift angles. Not a motion, load or physical-fit qualification.
"""
import itertools
import json
from pathlib import Path

import build123d as b
import numpy as np
import trimesh

from cad_common import xf, box
from cad_shoulder import placed_vendor
import datums as ref
from release_step import bounds, sha, placement_ok, STOCK_ROTATIONS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "cad/generated/validation/step.json"


def discard_collapsed_triangles(mesh):
    """Discard only zero-area index collapses after normal vertex welding.

    No hole filling, coordinate movement, tolerance relaxation or arbitrary
    thin-face filtering. Keep the raw closure result alongside the normalized
    result: this is diagnostic mesh bookkeeping, never a CAD/manufacturing fix.
    """
    faces = mesh.faces
    collapsed = ((faces[:, 0] == faces[:, 1]) |
                 (faces[:, 1] == faces[:, 2]) |
                 (faces[:, 2] == faces[:, 0]))
    evidence = dict(raw_watertight=bool(mesh.is_watertight),
                    collapsed_triangle_count=int(collapsed.sum()),
                    discarded_area_mm2=float(mesh.area_faces[collapsed].sum()))
    if evidence["discarded_area_mm2"] != 0:
        raise ValueError("Refusing to discard nonzero-area triangles")
    mesh.update_faces(~collapsed)
    return evidence


def tessellate(shape):
    from OCP.BRepTools import BRepTools
    attempts, best = [], None
    for tolerance in (.025, .01, .05):
        try:
            BRepTools.Clean_s(shape.wrapped)  # discard triangulation cache, not geometry
            vertices, triangles = shape.tessellate(tolerance, .1)
            result = trimesh.Trimesh(np.array([list(v) for v in vertices]), triangles, process=True)
            cleanup = discard_collapsed_triangles(result)
            counts = np.bincount(result.edges_unique_inverse)
            attempts.append(dict(
                # build123d 0.11.1 sets OCCT Relative=True, so this is NOT
                # a guaranteed millimetre deflection/Hausdorff bound.
                relative_deflection=tolerance, angular_tolerance_rad=.1,
                **cleanup, watertight=bool(result.is_watertight),
                boundary_edge_count=int((counts == 1).sum()),
                nonmanifold_edge_count=int((counts > 2).sum())))
            best = result
            if result.is_watertight:
                return result, attempts
        except (AttributeError, ValueError, RuntimeError) as error:
            attempts.append(dict(relative_deflection=tolerance, error=str(error)))
    # No hole repair. Incomplete comparison stays explicit and forces exit 2.
    return best, attempts


def overlap(a, b_):
    result = a.intersect(b_)
    if result is None:
        return 0.0
    if isinstance(result, list):
        return sum(s.volume for s in result)
    return result.volume


def arm_chassis_gap(arm, chassis):
    """Exact near-field distance with a certified lower bound for the rest.

    OCCT can classify a distant point on the arm as inside a trimmed spline
    even above the chassis bounding box. Bound the search by a horizontal
    plane. Never discard the lower portion if it could be closer.
    """
    z = ref.SERVO_FLOOR_Z
    lo, hi = bounds(chassis)
    cap = chassis & box(lo[0]-1,hi[0]+1,lo[1]-1,hi[1]+1,z,hi[2]+1)
    distance = arm.distance_to(cap)
    if distance >= bounds(arm)[0,2]-z:
        return arm.distance_to(chassis)
    return distance


def main():
    manifest = json.loads((ROOT / "cad/generated/step-manifest.json").read_text())
    solids, tessellations = {}, []
    for part in manifest["parts"]:
        name, path = part["id"], ROOT / part["file"]
        assert sha(path) == part["sha256"], name
        current = b.import_step(path)
        assert current.is_valid and len(current.solids()) == 1 and placement_ok(current), name
        if name in STOCK_ROTATIONS:
            continue   # official parts print from their official STL files
        solids[name] = xf(current, np.linalg.inv(part["bed_from_source"]))
        if part["source_frame"] == "elrobot_link":
            from cad_elrobot import COMPONENTS
            solids[name] = xf(solids[name], ref.T_ZERO[COMPONENTS[name][1]])
        if part["source_frame"] == "wrist_mount":
            solids[name] = xf(solids[name], ref.T_ZERO["gripper_link"] @ ref.WRIST_MOUNT_JOINT)
        mesh, attempts = tessellate(current)
        tessellations.append(dict(id=name, step_sha256=part["sha256"],
                                  closed=bool(mesh is not None and mesh.is_watertight), attempts=attempts))
    intersections = []
    for (an, a), (bn, b_) in itertools.combinations(solids.items(), 2):
        ab, bb = bounds(a), bounds(b_)
        volume = 0.0 if np.any(ab[1] < bb[0]) or np.any(bb[1] < ab[0]) else overlap(a, b_)
        intersections.append(dict(a=an, b=bn, overlap_mm3=volume, passed=volume <= 1e-5))
    arm_checks = []
    for angle in np.linspace(*ref.LIFT_RANGE, 7):
        pose = ref.U.fk({"shoulder_lift": angle}, base=ref.BASE)
        arm = placed_vendor("Upper_arm_SO101", "upper_arm_so101_v1", "upper_arm_link", pose)
        for name in ("body_shell", "body_front_panel", "chassis"):
            volume = overlap(arm, solids[name])
            distance = (arm_chassis_gap(arm,solids[name]) if name == "chassis"
                        else arm.distance_to(solids[name]))
            arm_checks.append(dict(shoulder_lift_rad=float(angle), against=name, overlap_mm3=volume,
                                   clearance_mm=distance, passed=volume <= 1e-5 and distance > 1))
    result = dict(
        design_revision=manifest["design_revision"],
        step_sha256={p["id"]: p["sha256"] for p in manifest["parts"]},
        tessellations=tessellations, static_intersections=intersections, upper_arm_checks=arm_checks,
        passed_tessellation=all(t["closed"] for t in tessellations),
        passed_static=all(p["passed"] for p in intersections),
        passed_arm=all(p["passed"] for p in arm_checks),
        upper_arm_min_clearance_mm={n: min(c["clearance_mm"] for c in arm_checks if c["against"] == n)
                                    for n in ("body_shell", "body_front_panel", "chassis")},
        limitations=["Static pairs only: no shell fitting path, other arm joints, tool access or purchased parts.",
                     "Tessellation is a validation aid, not a manufacturing output; no holes are filled.",
                     "No load, wiring or physical-fit test."])
    result["passed"] = result["passed_tessellation"] and result["passed_static"] and result["passed_arm"]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print("static pairs", len(intersections), "failures", sum(not p["passed"] for p in intersections))
    print("open tessellations", [t["id"] for t in tessellations if not t["closed"]])
    print("upper arm minimum clearance mm", result["upper_arm_min_clearance_mm"])
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
