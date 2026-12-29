"""Side-printed Waveshare 26719 holder for the ElRobot idler horn (mm)."""
import build123d as b

from cad_common import box, xf
from cad_shoulder import _teardrop_x
from datums import MOUNT_FROM_BOARD
from params import (WRIST_ARM_Y, WRIST_ARM_Z, WRIST_PITCH, WRIST_SCREW_LAND,
                    WRIST_PLATE, WRIST_POCKET, WRIST_WINDOW, WRIST_WIDTH)


def component_cutout():
    """Open the PCB seat towards the cable, with a full-depth lens screw slot."""
    width, depth, reach = WRIST_POCKET
    half = width/2
    # Build up in board -X. Chamfer the pocket ceiling instead of leaving
    # a cantilever; the two side rails and arm end remain one planar face.
    profile = [(-half, 1), (-half, 0), (-half+depth+.3, -depth),
               (half, -depth), (half, 1)]
    wire = b.Wire.make_polygon([(x, -reach, z) for x,z in profile])
    pocket = b.Solid.extrude(b.Face(wire), (0, reach+WRIST_PITCH[1]/2+4, 0))
    a, c = (d/2 for d in WRIST_WINDOW)
    return pocket + box(-a,a,-c,c,-WRIST_PLATE-1,1)


def build_wrist_mount():
    def face(u, depth):
        x, y, *_ = MOUNT_FROM_BOARD @ [0, -u, -depth, 1]
        return x, y

    # The locating flange enters the opening around the idler. Keep a clear
    # straight driver path parallel to the arm of the bracket, below the web.
    end = -WRIST_PITCH[1] / 2 - 2.75
    profile = [(0, 2.6), (-WRIST_SCREW_LAND, 2.6), (-WRIST_SCREW_LAND, -4),
               (-10,-4), face(11, 0), face(end, 0), face(end, WRIST_PLATE),
               face(12.5, WRIST_PLATE), (-10,-8.5), (0,-8.5)]
    wire = b.Wire.make_polygon([(x, y, -WRIST_WIDTH/2) for x, y in profile])
    part = b.Solid.extrude(b.Face(wire), (0, 0, WRIST_WIDTH))
    tip = face(end, 0)[0]
    part = part.fillet(.5, [e for e in part.edges().filter_by(b.Axis.Z) if e.center().X < tip-.01])
    # Flange clears the 21 mm slot. Ramp back out to the full bed width.
    for sign in (-1, 1):
        edge = [(1,9.9),(-3,9.9),(-8,14.9),(1,14.9)]
        cut = b.Face(b.Wire.make_polygon([(x,-12,sign*z) for x,z in edge]))
        part -= b.Solid.extrude(cut,(0,16,0))
        # Relieve the tapered sides of the 1.5 mm high idler lip.
        relief = [(-10,7.75),(4,10.15),(4,11),(-10,11)]
        cut = b.Face(b.Wire.make_polygon([(-1.85,y,sign*z) for y,z in relief]))
        part -= b.Solid.extrude(cut,(3,0,0))
    for z in WRIST_ARM_Z:
        part -= _teardrop_x(1.65, -4, 5, WRIST_ARM_Y, z)
    part -= xf(component_cutout(), MOUNT_FROM_BOARD)
    for i in (-.5, .5):
        for j in (-.5, .5):
            x, y = i * WRIST_PITCH[0], j * WRIST_PITCH[1]
            # Pilot X -> board Z; pilot Z -> board -X (build up).
            pilot = _teardrop_x(.55, -WRIST_PLATE-1, WRIST_PLATE+2, y, -x)
            part -= xf(pilot.rotate(b.Axis.Y, -90), MOUNT_FROM_BOARD)
    return part
