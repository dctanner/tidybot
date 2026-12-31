"""Flat-faced IMX335-B frame in the SO-101 wrist attachment frame (mm)."""
import build123d as b

from cad_common import box, xf, hull_points
from cad_shoulder import _teardrop_x
from datums import MOUNT_FROM_BOARD
from params import (WRIST_ARM_Y, WRIST_ARM_Z, WRIST_BOARD_ORIGIN, WRIST_PITCH,
                    M3_PILOT_R, WRIST_SADDLE_T, WRIST_SCREW_LAND,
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
    # Extrude the folded profile on its side; keep the full web on the bed.
    # u runs from the lens towards the arm, depth behind the PCB.
    lower = WRIST_BOARD_ORIGIN[2] - WRIST_WIDTH / 2

    def face(u, depth):
        x, y, *_ = MOUNT_FROM_BOARD @ [0, -u, -depth, 1]
        return x, y

    end = -WRIST_PITCH[1] / 2 - 2.75
    profile = [(0, 5.85), (-WRIST_SADDLE_T, 5.85), (-WRIST_SADDLE_T, -21.4), (-12, -21.4),
               face(11, 0), face(end, 0), face(end, WRIST_PLATE),
               face(12.5, WRIST_PLATE), (-11, -24.6), (0, -24.6)]
    wire = b.Wire.make_polygon([(x, y, lower) for x, y in profile], close=True)
    part = b.Solid.extrude(b.Face(wire), (0, 0, WRIST_WIDTH))
    # Keep the PCB seating edge square. Round only the opposite corner
    # at the cable end and the outside bends in the arm.
    tip = face(end, 0)[0]
    part = part.fillet(.5, [e for e in part.edges().filter_by(b.Axis.Z) if e.center().X < tip-.01])
    part = part.fillet(1, [e for e in part.edges().filter_by(b.Axis.Z) if e.center().X > tip+1])
    # Stop the mounting ear above the top screw, clear of the moving jaw.
    part -= box(-6, 1, -20, 10, 22, 35)
    part -= box(-6, 1, -4, 10, 15.9, 23)
    # Slide this integral J over the fixed follower lip from +Y. A ramp
    # builds the short return without a support in the servo clearance.
    part += box(-WRIST_SADDLE_T,0,4,6,lower,15.9)
    part += box(-WRIST_SADDLE_T,11,5.85,8.35,lower,15.9)
    part += hull_points([(x,y,z) for x in (8.3,11) for y,z in
                         [(5.85,9.9),(4.75,11.2),(4.75,15.9),(5.85,15.9)]])
    # Lighten the solid web between the screw lands and the bend.
    part -= _teardrop_x(3.25,-6,8,-15.6,12.5)
    # The open-ended channel seats both heads 1 mm deeper. Preserve
    # the full web at the hook root and form threads only in the saddle.
    part -= box(-5,-WRIST_SCREW_LAND,WRIST_ARM_Y-3.2,WRIST_ARM_Y+3.2,lower-1,23)
    for z in WRIST_ARM_Z:
        part -= _teardrop_x(M3_PILOT_R, -5, 6, WRIST_ARM_Y, z)
    part -= xf(component_cutout(), MOUNT_FROM_BOARD)
    for i in (-.5, .5):
        for j in (-.5, .5):
            x, y = i * WRIST_PITCH[0], j * WRIST_PITCH[1]
            # Pilot X -> board Z; pilot Z -> board -X (build up).
            pilot = _teardrop_x(.55, -WRIST_PLATE-1, WRIST_PLATE+2, y, -x)
            part -= xf(pilot.rotate(b.Axis.Y, -90), MOUNT_FROM_BOARD)
    return part
