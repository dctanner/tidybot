"""ElRobot idler foot, slim folded arm and unchanged Waveshare 26719 seat (mm)."""
import build123d as b
import numpy as np

from cad_elrobot import ASSEMBLY
from cad_common import box, xf
from cad_shoulder import _teardrop_x
from datums import GRIPPER_FROM_EL, MOUNT_FROM_BOARD, WRIST_MOUNT_JOINT
from params import (WRIST_PITCH, WRIST_PLATE, WRIST_POCKET, WRIST_WINDOW,
                    WRIST_WIDTH, WRIST_ROOT_X, WRIST_SEAT_X, WRIST_NECK_STATIONS,
                    WRIST_NECK_WIDTH, WRIST_NECK_DEPTH)


def component_cutout():
    """Open the PCB seat towards the cable, with a full-depth lens screw slot."""
    width, depth, reach = WRIST_POCKET
    half = width/2
    # Preserve the sloped pocket wall; both rails and the arm end
    # remain one planar face regardless of the print orientation.
    profile = [(-half, 1), (-half, 0), (-half+depth+.3, -depth),
               (half, -depth), (half, 1)]
    wire = b.Wire.make_polygon([(x, -reach, z) for x,z in profile])
    pocket = b.Solid.extrude(b.Face(wire), (0, reach+WRIST_PITCH[1]/2+4, 0))
    a, c = (d/2 for d in WRIST_WINDOW)
    return pocket + box(-a,a,-c,c,-WRIST_PLATE-1,1)


def camera_seat():
    """Keep the original profile, pocket, slot, edge round and pilot geometry."""
    def face(u, depth):
        x, y, *_ = MOUNT_FROM_BOARD @ [0, -u, -depth, 1]
        return x, y

    end = -WRIST_PITCH[1] / 2 - 2.75
    profile = [(-10,-4), face(11, 0), face(end, 0), face(end, WRIST_PLATE),
               face(12.5, WRIST_PLATE), (-10,-8.5)]
    wire = b.Wire.make_polygon([(x, y, -WRIST_WIDTH/2) for x, y in profile])
    part = b.Solid.extrude(b.Face(wire), (0, 0, WRIST_WIDTH))
    tip = face(end, 0)[0]
    part = part.fillet(.5, [e for e in part.edges().filter_by(b.Axis.Z) if e.center().X < tip-.01])
    part = part.split(b.Plane((WRIST_SEAT_X,0,0),z_dir=(-1,0,0)), keep=b.Keep.TOP)
    part -= xf(component_cutout(), MOUNT_FROM_BOARD)
    for i in (-.5, .5):
        for j in (-.5, .5):
            x, y = i * WRIST_PITCH[0], j * WRIST_PITCH[1]
            # Pilot X -> board Z; pilot Z -> board -X.
            pilot = _teardrop_x(.55, -WRIST_PLATE-1, WRIST_PLATE+2, y, -x)
            part -= xf(pilot.rotate(b.Axis.Y, -90), MOUNT_FROM_BOARD)
    return part


def idler_foot():
    """The installed CameraMount_square_34mm in NormaCore's pinned assembly."""
    donor = b.import_step(ASSEMBLY).solids()[6]
    mounted = xf(donor, np.linalg.inv(WRIST_MOUNT_JOINT) @ GRIPPER_FROM_EL)
    return mounted.split(b.Plane((WRIST_ROOT_X,0,0),z_dir=(1,0,0)), keep=b.Keep.TOP)


def bed_rotation():
    """Rear face of both camera rails on the bed, mounting pilots vertical."""
    return MOUNT_FROM_BOARD[:3,:3].T


def _section(x, half):
    """Folded section in Y,Z; start in the valley and walk towards +Z."""
    points = half + [(y,-z) for y,z in reversed(half[1:])]
    return b.Wire.make_polygon([(x,y,z) for y,z in points])


def build_wrist_mount():
    foot, seat = idler_foot(), camera_seat()
    root = min(foot.faces(), key=lambda f:f.center().X).outer_wire()
    pts = [e.position_at(0) for e in root.order_edges()]
    # Corresponding corners must stay aligned even if STEP edge order changes.
    if len(pts) != 15:
        raise ValueError('Unexpected NormaCore V section')
    i = min(range(len(pts)), key=lambda j:abs(pts[j].Z))
    if abs(pts[i].Z) > 1e-5 or abs(pts[i].Y + 4.75) > 1e-4:
        raise ValueError('Missing idler foot centre valley')
    step = 1 if pts[(i+1)%len(pts)].Z > 0 else -1
    wires = [b.Wire.make_polygon([pts[(i+j*step)%len(pts)] for j in range(len(pts))])]
    # Normalized half-section carries the donor's fold through the neck.
    h, w = WRIST_NECK_DEPTH/2, WRIST_NECK_WIDTH/2
    half = [(-.35,0), (-.95,.62), (-1,.73), (-1,.87),
            (-.76,1), (-.25,1), (.12,.92), (1,.1)]
    for x, center in WRIST_NECK_STATIONS:
        wires.append(_section(x, [(center+h*y,w*z) for y,z in half]))
    # Flare into the full width without cutting into the camera frame.
    bb = max(seat.faces(), key=lambda f:f.center().X).bounding_box()
    low, high, w = bb.min.Y, bb.max.Y, WRIST_WIDTH/2
    wires.append(_section(WRIST_SEAT_X, [(low,0), (low,.6*w), (low,.8*w), (low,w),
                          (low+1,w), (high-1,w), (high,w), (high,.1*w)]))
    arm = b.Solid.make_loft(wires, ruled=True)
    return foot.fuse(arm, seat)
