"""Open twin L seats on one holder. Local +Z is forward from the camera back."""
import numpy as np
import datums as ref
from params import (CAM, M3_CLEAR_R, GEMINI_GRIP, GEMINI_SHELF, GEMINI_LIP_T,
                    GEMINI_LIP_W, GEMINI_PAD_START, GEMINI_END_R, BUTTON_LENGTH)
from build123d import Face, Solid, Wire
from cad_common import cyl, xf

CAMERA_GRIP = GEMINI_GRIP
CAMERA_HOLE_X = (-22.5,22.5)
HOLDER_ID = 'gemini_holder'


def camera_frame():
    """Camera rear origin; local Y up the face and local Z toward the lens."""
    shift = np.eye(4)
    shift[2, 3] = -CAM['d']
    return np.array(ref.CAMT) @ shift


def camera_seat(robot_x, bearing):
    """Narrow back, forward bearing pad and a sloping rib down to the base.

    The leg carries the M3 screw. Only the final 8 mm of the foot contacts
    the housing, centred under its depth. Neither upright spans the camera.
    """
    x = -robot_x  # detector X is opposite robot X
    t = camera_frame()
    lo,hi = x-GEMINI_LIP_W/2,x+GEMINI_LIP_W/2
    bottom = -CAM['h']/2
    sole = bottom-GEMINI_LIP_T
    # Rise one millimetre per millimetre of reach. The nose stops behind
    # P2; the heel climbs over the DC jack before the 3 mm upright begins.
    z0 = bearing - t[2,3]
    toe = GEMINI_SHELF - (sole-z0)
    heel = 3.25  # root at Y−52.75; clear DC1 and leave a full rib end at the bed
    profile = [(z0,heel), (z0,toe), (sole,GEMINI_SHELF),
               (bottom,GEMINI_SHELF), (bottom,GEMINI_PAD_START),
               (bottom-.6,GEMINI_PAD_START), (bottom-.6,0.),
               (GEMINI_END_R,0.), (GEMINI_END_R,-CAMERA_GRIP),
               (z0+heel+CAMERA_GRIP,-CAMERA_GRIP)]
    wire = Wire.make_polygon([(lo,y,d) for y,d in profile])
    seat = Solid.extrude(Face(wire),(hi-lo,0,0))
    return xf(seat-cyl(M3_CLEAR_R,CAMERA_GRIP+2,at=(x,0,-CAMERA_GRIP-1)),t)


def camera_head(x, radius=2.85, height=1.8):
    return xf(cyl(radius,height,at=(x,0,-CAMERA_GRIP-height)),camera_frame())


def camera_screw(x, radius=2.85, length=BUTTON_LENGTH, height=1.8):
    return camera_head(x,radius,height) + xf(cyl(1.5,length,at=(x,0,-CAMERA_GRIP)),camera_frame())


def driver(x, setback=0.):
    return xf(cyl(2.5,100,at=(x,0,-CAMERA_GRIP-1.8-setback-100)),camera_frame())
