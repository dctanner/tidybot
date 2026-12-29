"""NormaCore pgripper analytic solids. Source frame = respective link at zero."""
from pathlib import Path

import build123d as b
import numpy as np

from cad_common import cyl, xf
from datums import GRIPPER_FROM_EL, U, _tr, axis_rot
from params import (EL_HORN, EL_MM_PER_RAD, EL_REFERENCE_MM, EL_ROOT_R,
                    EL_TOOTH_R, EL_ROOT_HALF, EL_TIP_HALF, EL_PHASE_MM,
                    EL_RAIL_CORNER, EL_RAIL_LAND_LEG, EL_RAIL_TILT,
                    EL_HEEL_CORNER, EL_HEEL_LAND_LEG, EL_HEEL_TILT)

SOURCE = Path(__file__).resolve().parents[1] / 'cad/sources/normacore/STEP'
ASSEMBLY = SOURCE / 'Gripper.stp'
GEAR = SOURCE / 'individual/Gripper_Gear.stp'
# Stable IDs distinguish the two copies of each repeated print in the guide.
COMPONENTS = {
    'ElRobot_Base': (0, 'gripper_link'),
    'ElRobot_Shield_A': (4, 'gripper_link'),
    'ElRobot_Shield_B': (5, 'gripper_link'),
    'ElRobot_Bracket': (7, 'gripper_link'),
    'ElRobot_Gear': (1, 'pinion'),
    'ElRobot_Jaw_A': (3, 'jaw_a'),
    'ElRobot_Jaw_B': (2, 'jaw_b'),
}

# Only the small parts retain the upstream no-camera print layout.
BED = {
    1: np.diag([1,-1,-1]),
    4: np.array([[0,0,1],[-1,0,0],[0,-1,0]]),
    5: np.array([[0,0,1],[1,0,0],[0,1,0]]),
    7: np.array([[0,1,0],[0,0,-1],[-1,0,0]]),
}

# A single plane sets both the cut and the build direction. Lay the long
# rail parallel to bed motion; grow rack and finger out from the heel,
# rather than printing the entire horizontal rack above the fingertips.
_rail_up = np.array([0., np.cos(EL_RAIL_TILT), np.sin(EL_RAIL_TILT)])
_heel_up = np.array([np.cos(EL_HEEL_TILT), 0., -np.sin(EL_HEEL_TILT)])
_rail_land = np.add(EL_RAIL_CORNER, [0., EL_RAIL_LAND_LEG, 0.])
_heel_land = np.add(EL_HEEL_CORNER, [EL_HEEL_LAND_LEG, 0., 0.])
_opposite = np.diag([-1.,-1.,1.])
# (point on bed, build direction, bed +Y) in each moving link at zero.
LANDS = {
    'ElRobot_Base': (_rail_land, _rail_up, [1,0,0]),
    'ElRobot_Jaw_A': (_heel_land, _heel_up, [0,1,0]),
    'ElRobot_Jaw_B': (_opposite @ _heel_land, _opposite @ _heel_up, [0,-1,0]),
}


def link_from_assembly(name):
    # Remove the upstream reference opening, not the wrist rotation.
    link = COMPONENTS[name][1]
    pose = U.fk({'gripper': EL_REFERENCE_MM/EL_MM_PER_RAD}, root='gripper_link')
    return np.linalg.inv(pose[link]) @ GRIPPER_FROM_EL


def bed_rotation(name):
    if name in LANDS:
        _, up, along = LANDS[name]
        return np.array([np.cross(along, up), along, up])
    return BED[COMPONENTS[name][0]] @ link_from_assembly(name)[:3,:3].T


def clearance_pinion():
    """Retain NormaCore's 6 mm hub and all counterbores, relieve the 18 teeth.

    The stock root R11.75 cuts into both rack tips at R11.50 even when
    correctly timed. Rebuild the outer ring, not the servo interface.
    """
    standalone = xf(b.import_step(GEAR), axis_rot([0,1,0], np.pi/2) @ _tr([-58,0,0]))
    hub = standalone & cyl(EL_ROOT_R, 8, at=(0,0,-7))
    # Lead-ins for the rack, as on the original. Extend each tooth into the hub.
    x0 = EL_ROOT_R - .25
    points = [(x0,-EL_ROOT_HALF), (EL_TOOTH_R,-EL_TIP_HALF),
              (EL_TOOTH_R,EL_TIP_HALF), (x0,EL_ROOT_HALF)]
    face = b.Face(b.Wire.make_polygon([(x,y,-6) for x,y in points]))
    tooth = b.Solid.extrude(face,(0,0,6))
    ends = [e for e in tooth.edges().filter_by(b.Axis.Y) if e.center().X > EL_ROOT_R]
    tooth = tooth.chamfer(.65, .6, ends, next(f for f in tooth.faces() if f.center().X > EL_TOOTH_R-.01))
    # At reference opening the rack tooth centre is +0.475 from the axis
    # at -X. Put a valley there, indexing the mating horn with the pinion.
    phase = -np.degrees(EL_PHASE_MM / EL_MM_PER_RAD)
    pinion = hub.fuse(*(tooth.rotate(b.Axis.Z,10+20*i) for i in range(18)))
    return pinion.rotate(b.Axis.Z, phase).translate(np.array(EL_HORN) + [0,0,-45.45])


def build_gripper():
    parts = b.import_step(ASSEMBLY).solids()
    gear = clearance_pinion()
    result = {name: xf(gear if i == 1 else parts[i], link_from_assembly(name))
              for name, (i, _) in COMPONENTS.items()}
    # The enlarged terminal tooth fouls the pinion before full travel.
    # Continue the rack pitch on its working flank only; retain the stop.
    outline = [(31.5,9), (36,9), (36,10.85), (33.4,10.85), (32.65,13.75), (31.5,13.75)]
    face = b.Face(b.Wire.make_polygon([(x,y,-55) for x,y in outline]))
    trim = b.Solid.extrude(face,(0,0,10))
    result['ElRobot_Jaw_A'] -= trim
    result['ElRobot_Jaw_B'] -= trim.rotate(b.Axis.Z,180)
    # Clip the outside corner only. Keep the guide shoulders, rack flanks,
    # motor seats, stop, and contact faces in their original link frames.
    for name, (point, up, _) in LANDS.items():
        plane = b.Plane(origin=tuple(point), z_dir=tuple(up))
        result[name] = result[name].split(plane, keep=b.Keep.TOP)
    return result
